"""Talks to AI Gateway devices on the home network, as a family member of the home.

No Home Assistant imports here (only aiohttp), so it is tested on its own against a device that
runs the real firmware's logic.

The owner's phone app makes Home Assistant a member of the home (People -> Home Assistant): one
32-byte key `km` and an 8-hex-digit member id, handed over as one code. Each device has its own
key for the member, HMAC(km, the device's MAC as 12 lowercase hex digits), written to the device
by the app. Signing in:

    GET  /api/nonce                        -> {"nonce"}
    POST /api/session {"nonce", "sig", "member": id}, sig = hex(HMAC(device key, "session|" + nonce))
                                           -> {"token", "ttl": 1800, "member": true}

Firmware 0.11.0 binds the sign-in to the address: its nonce answer says "bind" and "you" (the
address it sees us at); we sign "session@<our address>|" + nonce and send "bind": true. Someone in
between (a false mDNS announcement) can pass our signature on but can't use it: the device checks
it against their address. Once a device has bound, we never sign it the old way again.

then `Authorization: Session <token>`: GET /api/state (the channels shared with the member, the
others as {"hidden": true}; the sensors' readings since firmware 0.11.0) and POST /api/ch. The
session is tied to this computer's address and lasts 30 minutes after its last use.
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import re
import socket
from collections.abc import Callable
from typing import Any

import aiohttp

CODE_PREFIX = "aigw1."
TIMEOUT = aiohttp.ClientTimeout(total=8)
_HEX = re.compile(r"^[0-9a-f]+$")


class CodeError(ValueError):
    """Not a code from the app."""


class AuthError(Exception):
    """The device doesn't take this member's key (not shared with Home Assistant, or removed)."""


class DeviceError(Exception):
    """The device answered with an error."""


class NotTheDeviceError(AuthError):
    """Something between Home Assistant and the device (or a false announcement): not signed."""


def _hexlen(s: Any, n: int) -> bool:
    return isinstance(s, str) and len(s) == n and bool(_HEX.match(s))


def make_code(member_id: str, km: str, home: str, devices: list[dict]) -> str:
    """The code the app shows (also for tests): "aigw1." + base64url(JSON), no padding."""
    body = {"v": 1, "id": member_id, "km": km, "home": home, "devices": devices}
    raw = json.dumps(body, separators=(",", ":")).encode()
    return CODE_PREFIX + base64.urlsafe_b64encode(raw).decode().rstrip("=")


def parse_code(text: str) -> dict:
    """The code pasted from the app -> {"id", "km", "home", "devices": [{"mac", "name", "host"?, "port"?}]}."""
    t = "".join((text or "").split())             # copied across lines or with spaces
    if not t.startswith(CODE_PREFIX):
        raise CodeError("not a code")
    b = t[len(CODE_PREFIX):]
    try:
        body = json.loads(base64.urlsafe_b64decode(b + "=" * (-len(b) % 4)))
    except (ValueError, TypeError) as e:
        raise CodeError("damaged") from e
    if not isinstance(body, dict) or body.get("v") != 1 or not _hexlen(body.get("id"), 8) or not _hexlen(body.get("km"), 64):
        raise CodeError("damaged")
    devices = []
    for d in body.get("devices") or []:
        if not isinstance(d, dict) or not _hexlen(str(d.get("mac", "")).lower(), 12):
            continue
        out = {"mac": d["mac"].lower(), "name": str(d.get("name") or d["mac"])[:64]}
        if isinstance(d.get("host"), str) and d["host"]:
            out["host"] = d["host"][:64]
            out["port"] = int(d.get("port") or 80)
        devices.append(out)
    if not devices:
        raise CodeError("no devices")
    return {"id": body["id"], "km": body["km"], "home": str(body.get("home") or "Home")[:64], "devices": devices}


def device_key(km_hex: str, mac: str) -> str:
    """This device's key for the member: hex(HMAC(km, mac)), the same as the app works it out."""
    return hmac.new(bytes.fromhex(km_hex), mac.lower().encode(), hashlib.sha256).hexdigest()


def sign(key_hex: str, purpose: str, nonce: str) -> str:
    return hmac.new(bytes.fromhex(key_hex), f"{purpose}|{nonce.lower()}".encode(), hashlib.sha256).hexdigest()


class Device:
    """One device, reached at host:port, signed in as the member."""

    def __init__(self, session: aiohttp.ClientSession, host: str, port: int, mac: str, member_id: str, km: str,
                 bound: bool = False, on_bound: Callable[[str], None] | None = None) -> None:
        self._http = session
        self.host, self.port, self.mac = host, int(port), mac.lower()
        self._member = member_id
        self._key = device_key(km, self.mac)
        self._token = ""
        self._lock = asyncio.Lock()
        self.state: dict | None = None            # the last full state
        self.bound = bound                        # this device binds its sign-in (firmware 0.11.0): always bind
        self._on_bound = on_bound                 # remembers that across restarts

    @property
    def base(self) -> str:
        return f"http://{self.host}:{self.port}"

    async def _call(self, method: str, path: str, body: dict | None = None, auth: bool = True) -> tuple[int, dict]:
        headers = {"Authorization": f"Session {self._token}"} if auth and self._token else {}
        async with self._http.request(method, self.base + path, json=body, headers=headers, timeout=TIMEOUT) as r:
            try:
                j = await r.json(content_type=None)
            except (ValueError, aiohttp.ContentTypeError):
                j = {}
            return r.status, j if isinstance(j, dict) else {}

    async def info(self) -> dict:
        """GET /api/info (open to anyone): name, model, chip, version, mac."""
        code, j = await self._call("GET", "/api/info", auth=False)
        if code != 200:
            raise DeviceError(j.get("error") or f"HTTP {code}")
        return j

    def _own_address(self) -> str:
        """The address this computer reaches the device from: what the OS routes from (a UDP
        "connect" sends nothing)."""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect((self.host, self.port))
                return s.getsockname()[0]
        except OSError:
            return ""

    async def sign_in(self) -> None:
        code, j = await self._call("GET", "/api/nonce", auth=False)
        if code != 200 or not j.get("nonce"):
            raise DeviceError(j.get("error") or f"HTTP {code}")
        purpose, bind = "session", bool(j.get("bind"))
        if self.bound and not bind:
            raise NotTheDeviceError(f"The device at {self.host} doesn't check addresses any more, as this device "
                                    "did before: it may not be the real device. Not signed in.")
        if bind:
            me = await asyncio.get_running_loop().run_in_executor(None, self._own_address)
            if not me or j.get("you") != me:
                raise NotTheDeviceError(f"The device sees Home Assistant at {j.get('you') or '?'}, but Home Assistant is at "
                                        f"{me or '?'}: something sits between them (a false device, or NAT such as Docker's "
                                        "bridge network; use host networking). Not signed in.")
            purpose = f"session@{me}"
        body = {"nonce": j["nonce"], "sig": sign(self._key, purpose, j["nonce"]), "member": self._member}
        if bind:
            body["bind"] = True
        code, j = await self._call("POST", "/api/session", body, auth=False)
        if code in (401, 403, 409):
            raise AuthError(j.get("error") or "This device isn't shared with Home Assistant.")
        if code != 200 or not j.get("token"):
            raise DeviceError(j.get("error") or f"HTTP {code}")
        self._token = j["token"]
        if bind and not self.bound:
            self.bound = True
            if self._on_bound:
                self._on_bound(self.mac)

    async def _signed(self, method: str, path: str, body: dict | None = None) -> dict:
        """A request in the member's session: signs in first, and again once when it has ended."""
        async with self._lock:
            if not self._token:
                await self.sign_in()
            code, j = await self._call(method, path, body)
            if code == 401:                       # the session ended (30 minutes, a restart, new members)
                self._token = ""
                await self.sign_in()
                code, j = await self._call(method, path, body)
        if code == 403:
            raise AuthError(j.get("error") or "That isn't shared with Home Assistant.")
        if code != 200:
            raise DeviceError(j.get("error") or f"HTTP {code}")
        return j

    async def refresh(self) -> dict:
        """The state, asking only "anything new since?" when there is one already (a tiny answer)."""
        path = f"/api/state?since={self.state['rev']}" if self.state and "rev" in self.state else "/api/state"
        j = await self._signed("GET", path)
        if j.get("same") and self.state:
            return self.state
        self.state = j
        return j

    async def switch(self, ch: int, on: bool) -> dict:
        self.state = await self._signed("POST", "/api/ch", {"ch": ch, "do": "on" if on else "off"})
        return self.state

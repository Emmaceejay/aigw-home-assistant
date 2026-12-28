"""Setting up: paste the code from the owner's app once per home.

- A device found by mDNS (`_aigw._tcp`, every device announces itself) that the home's code
  already covers only updates its address: nothing to click.
- A device no code covers opens "Discovered: <name>", which asks for the code (People → Home
  Assistant in the app). Pasting a newer code of the same home updates the devices it covers.
"""
from __future__ import annotations

import re
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .api import CodeError, parse_code
from .const import DOMAIN

try:                                    # Home Assistant 2025.1 and later
    from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
except ImportError:                     # pragma: no cover - older Home Assistant
    from homeassistant.components.zeroconf import ZeroconfServiceInfo

MAC = re.compile(r"^[0-9a-f]{12}$")


class AigwConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._found: dict[str, str] = {}     # mac -> "host:port", from mDNS
        self._name = ""

    async def async_step_zeroconf(self, discovery_info: ZeroconfServiceInfo) -> ConfigFlowResult:
        props = discovery_info.properties or {}
        mac = str(props.get("mac", "")).lower()
        if not MAC.match(mac):
            return self.async_abort(reason="not_device")
        if props.get("claimed") == "no":
            return self.async_abort(reason="not_set_up")          # set it up in the app first
        where = f"{discovery_info.ip_address}:{discovery_info.port or 80}"
        for entry in self._async_current_entries(include_ignore=False):
            if any(d["mac"] == mac for d in entry.data.get("devices", [])):
                hosts = dict(entry.data.get("hosts") or {})
                if hosts.get(mac) != where:                           # moved (DHCP): keep up, reload
                    hosts[mac] = where
                    self.hass.config_entries.async_update_entry(entry, data={**entry.data, "hosts": hosts})
                return self.async_abort(reason="already_configured")
        await self.async_set_unique_id(f"device-{mac}")             # one discovery card per device
        self._abort_if_unique_id_configured()
        self._found = {mac: where}
        self._name = str(props.get("name") or mac)
        self.context["title_placeholders"] = {"name": self._name}
        return await self.async_step_user()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                code = parse_code(user_input["code"])
            except CodeError:
                errors["code"] = "bad_code"
            else:
                if self._found and not any(d["mac"] in self._found for d in code["devices"]):
                    errors["code"] = "not_in_code"
                else:
                    data = {"member": code["id"], "km": code["km"], "home": code["home"], "devices": code["devices"]}
                    await self.async_set_unique_id(code["id"], raise_on_progress=False)
                    for entry in self._async_current_entries(include_ignore=False):
                        if entry.unique_id == code["id"]:            # the same home, a newer code: its devices
                            hosts = {**(entry.data.get("hosts") or {}), **self._found}
                            self.hass.config_entries.async_update_entry(entry, data={**data, "hosts": hosts})
                            return self.async_abort(reason="updated")
                    return self.async_create_entry(title=code["home"], data={**data, "hosts": self._found})
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema({vol.Required("code"): str}), errors=errors,
            description_placeholders={"found": f"Found {self._name} on your network. " if self._name else ""})

"""Shared entity pieces: the device card, and adding entities once a device first answers."""
from __future__ import annotations

from collections.abc import Callable, Iterable

from homeassistant.core import callback
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo, format_mac
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER
from .coordinator import AigwCoordinator


class AigwEntity(CoordinatorEntity[AigwCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: AigwCoordinator, key: str, name: str | None) -> None:
        super().__init__(coordinator)
        mac = coordinator.device.mac
        info = coordinator.info
        self._attr_unique_id = f"{mac}_{key}"
        self._attr_name = name
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, mac)}, connections={(CONNECTION_NETWORK_MAC, format_mac(mac))},
            name=(coordinator.data or {}).get("name") or coordinator.device_name, manufacturer=MANUFACTURER,
            model=info.get("model") or info.get("chip"), sw_version=info.get("version"),
            configuration_url=None)       # its page is the owner's (signed in through the app)


def channels(data: dict | None) -> list[tuple[int, dict]]:
    """The channels shared with Home Assistant, with the device's own numbers."""
    return [(i, c) for i, c in enumerate((data or {}).get("channels") or []) if not c.get("hidden")]


def add_when_ready(coordinators: Iterable[AigwCoordinator], build: Callable[[AigwCoordinator], list[Entity]],
                   async_add_entities) -> None:
    """Entities for each device from its state; a device that was off at start-up gets them when it
    first answers."""
    for c in coordinators:
        if c.data is not None:
            async_add_entities(build(c))
            continue

        done = [False]                     # this platform's entities for this device, added once

        def first(c=c, done=done) -> None:
            if c.data is None or done[0]:
                return
            done[0] = True
            async_add_entities(build(c))

        c.async_add_listener(callback(first))


def fan_groups(data: dict | None) -> dict[int, list[int]]:
    """Speed relays: channels in one interlock group (only one on at a time) of which one powers a
    fan become one fan with that many speeds, the lowest speed first."""
    groups: dict[int, list[int]] = {}
    for i, c in channels(data):
        if c.get("group"):
            groups.setdefault(c["group"], []).append(i)
    chans = (data or {}).get("channels") or []
    return {g: ix for g, ix in groups.items() if len(ix) > 1 and any(chans[i].get("kind") == "fan" for i in ix)}


def platform_of(data: dict | None, i: int) -> str:
    """Which entity a channel becomes: "fan_group" (part of a speed fan), "fan", "light" or "switch"."""
    if any(i in ix for ix in fan_groups(data).values()):
        return "fan_group"
    kind = ((data or {}).get("channels") or [{}] * (i + 1))[i].get("kind", "")
    return kind if kind in ("fan", "light") else "switch"

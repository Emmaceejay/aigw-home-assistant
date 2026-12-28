"""Channels that are neither a light nor a fan: sockets, pumps, heaters, gates..."""
from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.core import HomeAssistant

from .entity import AigwEntity, add_when_ready, channels, platform_of


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities) -> None:
    def build(c):
        return [AigwSwitch(c, i, ch) for i, ch in channels(c.data) if platform_of(c.data, i) == "switch"]
    add_when_ready(entry.runtime_data.values(), build, async_add_entities)


class AigwSwitch(AigwEntity, SwitchEntity):
    def __init__(self, coordinator, ch: int, c: dict) -> None:
        super().__init__(coordinator, f"ch{ch}", c["name"])
        self._ch = ch
        self._attr_device_class = SwitchDeviceClass.OUTLET if c.get("kind") == "socket" else SwitchDeviceClass.SWITCH

    @property
    def _c(self) -> dict:
        return ((self.coordinator.data or {}).get("channels") or [{}] * (self._ch + 1))[self._ch]

    @property
    def available(self) -> bool:
        return super().available and not self._c.get("hidden")

    @property
    def is_on(self) -> bool:
        return bool(self._c.get("on"))

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.switch(self._ch, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.switch(self._ch, False)

"""Channels that power a light."""
from __future__ import annotations

from typing import Any

from homeassistant.components.light import ColorMode, LightEntity
from homeassistant.core import HomeAssistant

from .entity import AigwEntity, add_when_ready, channels, platform_of


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities) -> None:
    def build(c):
        return [AigwLight(c, i, ch["name"]) for i, ch in channels(c.data) if platform_of(c.data, i) == "light"]
    add_when_ready(entry.runtime_data.values(), build, async_add_entities)


class AigwLight(AigwEntity, LightEntity):
    _attr_color_mode = ColorMode.ONOFF
    _attr_supported_color_modes = {ColorMode.ONOFF}

    def __init__(self, coordinator, ch: int, name: str) -> None:
        super().__init__(coordinator, f"ch{ch}", name)
        self._ch = ch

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

"""Fans: a channel that powers a fan (on and off), or speed relays in one interlock group (one fan
with that many speeds; the device itself keeps only one relay of the group on)."""
from __future__ import annotations

import math
from typing import Any

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.core import HomeAssistant

from .entity import AigwEntity, add_when_ready, channels, fan_groups, platform_of


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities) -> None:
    def build(c):
        out: list = [AigwFan(c, [i], ch["name"]) for i, ch in channels(c.data) if platform_of(c.data, i) == "fan"]
        chans = c.data["channels"]
        for ix in fan_groups(c.data).values():
            first = next((chans[i] for i in ix if chans[i].get("kind") == "fan"), chans[ix[0]])
            out.append(AigwFan(c, ix, _common_name(first["name"], [chans[i]["name"] for i in ix])))
        return out
    add_when_ready(entry.runtime_data.values(), build, async_add_entities)


def _common_name(first: str, names: list[str]) -> str:
    """ "Ceiling fan 1", "Ceiling fan 2"... -> "Ceiling fan"."""
    stem = first.rstrip("0123456789 ").strip()
    return stem if stem and all(n.startswith(stem) for n in names) else first


class AigwFan(AigwEntity, FanEntity):
    def __init__(self, coordinator, chs: list[int], name: str) -> None:
        super().__init__(coordinator, f"ch{chs[0]}" if len(chs) == 1 else f"fan{'-'.join(map(str, chs))}", name)
        self._chs = chs
        features = FanEntityFeature.TURN_ON | FanEntityFeature.TURN_OFF
        if len(chs) > 1:
            features |= FanEntityFeature.SET_SPEED
            self._attr_speed_count = len(chs)
        self._attr_supported_features = features

    def _on(self, i: int) -> bool:
        chans = (self.coordinator.data or {}).get("channels") or []
        return i < len(chans) and bool(chans[i].get("on"))

    @property
    def available(self) -> bool:
        chans = (self.coordinator.data or {}).get("channels") or []
        return super().available and all(i < len(chans) and not chans[i].get("hidden") for i in self._chs)

    @property
    def is_on(self) -> bool:
        return any(self._on(i) for i in self._chs)

    @property
    def percentage(self) -> int | None:
        if len(self._chs) == 1:
            return None
        on = [k for k, i in enumerate(self._chs) if self._on(i)]
        return 0 if not on else round((on[-1] + 1) * 100 / len(self._chs))

    async def async_set_percentage(self, percentage: int) -> None:
        if percentage <= 0:
            await self.async_turn_off()
            return
        speed = min(len(self._chs), max(1, math.ceil(percentage * len(self._chs) / 100)))
        await self.coordinator.switch(self._chs[speed - 1], True)

    async def async_turn_on(self, percentage: int | None = None, preset_mode: str | None = None, **kwargs: Any) -> None:
        if percentage is not None and len(self._chs) > 1:
            await self.async_set_percentage(percentage)
            return
        if not self.is_on:
            await self.coordinator.switch(self._chs[0], True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        for i in self._chs:
            if self._on(i):
                await self.coordinator.switch(i, False)

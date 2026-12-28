"""Sensors that are on or off: motion, presence, a door, a leak, vibration, flame, rain."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant

from .entity import AigwEntity, add_when_ready
from .sensor import readings

CLASSES = {"motion": BinarySensorDeviceClass.MOTION, "presence": BinarySensorDeviceClass.OCCUPANCY,
           "ld2410": BinarySensorDeviceClass.OCCUPANCY, "door": BinarySensorDeviceClass.DOOR,
           "leak": BinarySensorDeviceClass.MOISTURE, "vibration": BinarySensorDeviceClass.VIBRATION,
           "flame": BinarySensorDeviceClass.HEAT, "rain": BinarySensorDeviceClass.MOISTURE}


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities) -> None:
    def build(c):
        return [AigwState(c, i, s.get("name") or f"Sensor {i + 1}", s.get("type", "")) for i, s, keys in readings(c) if "state" in keys]
    add_when_ready(entry.runtime_data.values(), build, async_add_entities)


class AigwState(AigwEntity, BinarySensorEntity):
    def __init__(self, coordinator, i: int, name: str, kind: str) -> None:
        super().__init__(coordinator, f"s{i}_state", name)
        self._i = i
        self._attr_device_class = CLASSES.get(kind)

    @property
    def _s(self) -> dict:
        sns = (self.coordinator.data or {}).get("sensors") or []
        return sns[self._i] if self._i < len(sns) else {}

    @property
    def available(self) -> bool:
        return super().available and bool(self._s.get("ok")) and "state" in self._s

    @property
    def is_on(self) -> bool:
        return bool(self._s.get("state"))

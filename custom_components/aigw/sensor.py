"""The sensors' readings (firmware 0.11.0 shows them to members)."""
from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import (CONCENTRATION_MICROGRAMS_PER_CUBIC_METER, CONCENTRATION_PARTS_PER_MILLION, LIGHT_LUX,
                                 PERCENTAGE, UnitOfElectricCurrent, UnitOfElectricPotential, UnitOfEnergy, UnitOfLength,
                                 UnitOfPower, UnitOfPressure, UnitOfTemperature)
from homeassistant.core import HomeAssistant

from .const import SENSOR_READS
from .entity import AigwEntity, add_when_ready

M, T = SensorStateClass.MEASUREMENT, SensorStateClass.TOTAL_INCREASING
# value key -> (label when a sensor has several, device class, unit, state class)
VALUES = {
    "t": ("Temperature", SensorDeviceClass.TEMPERATURE, UnitOfTemperature.CELSIUS, M),
    "h": ("Humidity", SensorDeviceClass.HUMIDITY, PERCENTAGE, M),
    "p": ("Pressure", SensorDeviceClass.PRESSURE, UnitOfPressure.HPA, M),
    "lux": ("Light", SensorDeviceClass.ILLUMINANCE, LIGHT_LUX, M),
    "cm": ("Distance", SensorDeviceClass.DISTANCE, UnitOfLength.CENTIMETERS, M),
    "level": ("Level", None, PERCENTAGE, M),
    "a": ("Current", SensorDeviceClass.CURRENT, UnitOfElectricCurrent.AMPERE, M),
    "v": ("Voltage", SensorDeviceClass.VOLTAGE, UnitOfElectricPotential.VOLT, M),
    "w": ("Power", SensorDeviceClass.POWER, UnitOfPower.WATT, M),
    "kwh": ("Energy", SensorDeviceClass.ENERGY, UnitOfEnergy.KILO_WATT_HOUR, T),
    "today": ("Energy today", SensorDeviceClass.ENERGY, UnitOfEnergy.KILO_WATT_HOUR, T),   # back to 0 at midnight: a new cycle
    "co2": ("CO2", SensorDeviceClass.CO2, CONCENTRATION_PARTS_PER_MILLION, M),
    "pm1": ("PM1", SensorDeviceClass.PM1, CONCENTRATION_MICROGRAMS_PER_CUBIC_METER, M),
    "pm25": ("PM2.5", SensorDeviceClass.PM25, CONCENTRATION_MICROGRAMS_PER_CUBIC_METER, M),
    "pm10": ("PM10", SensorDeviceClass.PM10, CONCENTRATION_MICROGRAMS_PER_CUBIC_METER, M),
}
LEVEL_CLASS = {"soil": SensorDeviceClass.MOISTURE}    # tank, LDR and gas: a plain percentage


def readings(c) -> list[tuple[int, dict, list[str]]]:
    """(index, sensor, the value keys it gives) for each sensor of the device."""
    out = []
    for i, s in enumerate((c.data or {}).get("sensors") or []):
        keys = list(SENSOR_READS.get(s.get("type", ""), ())) or [k for k in s if k in VALUES or k == "state"]
        out.append((i, s, keys))
    return out


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities) -> None:
    def build(c):
        ents = []
        for i, s, keys in readings(c):
            nums = [k for k in keys if k in VALUES]
            for k in nums:
                label = VALUES[k][0]
                ents.append(AigwReading(c, i, k, s.get("name") if len(nums) == 1 and "state" not in keys else f"{s.get('name')} {label.lower()}",
                                        s.get("type", "")))
        return ents
    add_when_ready(entry.runtime_data.values(), build, async_add_entities)


class AigwReading(AigwEntity, SensorEntity):
    def __init__(self, coordinator, i: int, key: str, name: str, kind: str) -> None:
        super().__init__(coordinator, f"s{i}_{key}", name)
        self._i, self._k = i, key
        _, cls, unit, state = VALUES[key]
        self._attr_device_class = LEVEL_CLASS.get(kind, cls) if key == "level" else cls
        self._attr_native_unit_of_measurement = unit
        self._attr_state_class = state

    @property
    def _s(self) -> dict:
        sns = (self.coordinator.data or {}).get("sensors") or []
        return sns[self._i] if self._i < len(sns) else {}

    @property
    def available(self) -> bool:
        return super().available and bool(self._s.get("ok")) and self._k in self._s

    @property
    def native_value(self):
        return self._s.get(self._k)

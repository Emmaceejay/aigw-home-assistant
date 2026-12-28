"""Constants of the AI Gateway devices integration."""
from __future__ import annotations

DOMAIN = "aigw"
MANUFACTURER = "DSGV Tech Solutions"
POLL_SECONDS = 2          # a "nothing new since?" answer is a few bytes (GET /api/state?since=)

# What each sensor type measures (the firmware's sensor catalogue), so its entities
# exist even while it has no reading.
SENSOR_READS: dict[str, tuple[str, ...]] = {
    "dht11": ("t", "h"), "dht22": ("t", "h"), "dht21": ("t", "h"), "ds18b20": ("t",),
    "aht": ("t", "h"), "sht3x": ("t", "h"), "htu21": ("t", "h"), "bme280": ("t", "h", "p"), "bmp280": ("t", "p"),
    "bh1750": ("lux",),
    "motion": ("state",), "presence": ("state",), "door": ("state",), "leak": ("state",), "vibration": ("state",),
    "flame": ("state",), "rain": ("state",),
    "tank": ("level", "cm"), "soil": ("level",), "ldr": ("level",), "gas": ("level",), "current": ("a",),
    "pzem": ("w", "v", "a", "kwh", "today"), "cse7766": ("w", "v", "a", "kwh", "today"),
    "hlw8012": ("w", "v", "a", "kwh", "today"), "bl0937": ("w", "v", "a", "kwh", "today"),
    "ld2410": ("state", "cm"), "mhz19": ("co2",), "pms5003": ("pm25", "pm10", "pm1"),
}

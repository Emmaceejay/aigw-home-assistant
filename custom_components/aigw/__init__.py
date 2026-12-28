"""AI Gateway devices: our switches, lights, fans and sensors in Home Assistant, on the home
network, with no broker and no cloud.

One config entry per home: the code from the owner's app (People → Home Assistant) makes Home
Assistant a family member of the home. Each device is found by mDNS (`_aigw._tcp`, the config
flow keeps its address up to date) and reached over its local API (api.py).
"""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store

from .api import Device
from .const import DOMAIN
from .coordinator import AigwCoordinator

PLATFORMS = [Platform.LIGHT, Platform.SWITCH, Platform.FAN, Platform.SENSOR, Platform.BINARY_SENSOR]

type AigwConfigEntry = ConfigEntry[dict[str, AigwCoordinator]]


def device_address(entry: ConfigEntry, dev: dict) -> tuple[str, int] | None:
    """Where a device is: last found by mDNS, else the address the app knew."""
    found = (entry.data.get("hosts") or {}).get(dev["mac"])
    if found:
        host, _, port = found.rpartition(":")
        return host, int(port or 80)
    if dev.get("host"):
        return dev["host"], int(dev.get("port") or 80)
    return None


async def async_setup_entry(hass: HomeAssistant, entry: AigwConfigEntry) -> bool:
    http = async_get_clientsession(hass)
    # Devices that bind their sign-in to the address (firmware 0.11.0, api.py): kept apart from the
    # entry (saving it would reload the entry), so a false device can't make us sign the old way.
    store: Store[dict] = Store(hass, 1, f"{DOMAIN}.bound.{entry.entry_id}")
    bound: set[str] = set((await store.async_load() or {}).get("macs", []))

    def remember(mac: str) -> None:
        bound.add(mac)
        store.async_delay_save(lambda: {"macs": sorted(bound)}, 1)

    coordinators: dict[str, AigwCoordinator] = {}
    for dev in entry.data["devices"]:
        where = device_address(entry, dev)
        if not where:
            continue                       # not found on the network yet: mDNS adds it (the entry reloads)
        device = Device(http, where[0], where[1], dev["mac"], entry.data["member"], entry.data["km"],
                        bound=dev["mac"] in bound, on_bound=remember)
        c = AigwCoordinator(hass, entry, device, dev["name"])
        await c.async_refresh()            # one device off doesn't stop the others; its entities come when it answers
        coordinators[dev["mac"]] = c
    entry.runtime_data = coordinators
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass: HomeAssistant, entry: AigwConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: AigwConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: AigwConfigEntry) -> None:
    await Store(hass, 1, f"{DOMAIN}.bound.{entry.entry_id}").async_remove()

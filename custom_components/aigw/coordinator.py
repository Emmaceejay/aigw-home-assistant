"""One coordinator per device: its state every few seconds, straight from the device."""
from __future__ import annotations

import asyncio
import logging
from datetime import timedelta

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import AuthError, Device, DeviceError, NotTheDeviceError
from .const import DOMAIN, POLL_SECONDS

LOGGER = logging.getLogger(__package__)


class AigwCoordinator(DataUpdateCoordinator[dict]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, device: Device, name: str) -> None:
        super().__init__(hass, LOGGER, config_entry=entry, name=f"{DOMAIN} {device.mac}",
                         update_interval=timedelta(seconds=POLL_SECONDS))
        self.device = device
        self.device_name = name
        self.info: dict = {}          # /api/info: model, chip, firmware version (read once it answers)

    async def _async_update_data(self) -> dict:
        try:
            if not self.info:
                self.info = await self.device.info()
            return await self.device.refresh()
        except NotTheDeviceError as e:
            raise UpdateFailed(str(e)) from e
        except AuthError as e:
            raise UpdateFailed(f"{self.device_name} isn't shared with Home Assistant any more ({e}). "
                               "Share it again in the AI Gateway app: People → Home Assistant.") from e
        except (aiohttp.ClientError, asyncio.TimeoutError, DeviceError) as e:
            raise UpdateFailed(f"{self.device_name} doesn't answer at {self.device.host}: {e}") from e

    async def switch(self, ch: int, on: bool) -> None:
        try:
            data = await self.device.switch(ch, on)
        except AuthError as e:
            raise UpdateFailed(str(e)) from e
        self.async_set_updated_data(data)

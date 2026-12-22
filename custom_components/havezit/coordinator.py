"""Polls HAVEZiT every few minutes; entities read from here."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import HavezitApi, HavezitAuthError, HavezitError
from .const import DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)

type HavezitConfigEntry = ConfigEntry[HavezitCoordinator]


class HavezitCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Holds the latest summary. While HAVEZiT is offline, entities show as unavailable."""

    config_entry: HavezitConfigEntry

    def __init__(self, hass: HomeAssistant, entry: HavezitConfigEntry, api: HavezitApi) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=SCAN_INTERVAL)
        self.api = api

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.api.summary()
        except HavezitAuthError as err:
            # Starts Home Assistant's "re-authenticate" flow so a new key can be entered.
            raise ConfigEntryAuthFailed("The HAVEZiT connection key was refused") from err
        except HavezitError as err:
            raise UpdateFailed(f"HAVEZiT could not be reached: {err}") from err

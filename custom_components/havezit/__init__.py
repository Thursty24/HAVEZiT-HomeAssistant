"""HAVEZiT: the household's meal plan and stock figures in Home Assistant (read-only)."""

from __future__ import annotations

from homeassistant.const import CONF_URL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import HavezitApi
from .const import CONF_KEY
from .coordinator import HavezitConfigEntry, HavezitCoordinator

PLATFORMS = [Platform.CALENDAR, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: HavezitConfigEntry) -> bool:
    api = HavezitApi(async_get_clientsession(hass), entry.data[CONF_URL], entry.data[CONF_KEY])
    coordinator = HavezitCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: HavezitConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

"""Shared device info: every HAVEZiT entity belongs to one HAVEZiT device."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import HavezitCoordinator


class HavezitEntity(CoordinatorEntity[HavezitCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: HavezitCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id or entry.entry_id)},
            name="HAVEZiT",
            manufacturer="Tazger",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=entry.data["url"],
        )

"""Sensors: today's dinner, the next meal, and household counts."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import HavezitConfigEntry, HavezitCoordinator
from .entity import HavezitEntity
from .meals import next_meal, parse_meals


@dataclass(frozen=True, kw_only=True)
class CountDescription(SensorEntityDescription):
    field: str


COUNTS = [
    CountDescription(key="shopping_items", translation_key="shopping_items", field="shoppingItems", icon="mdi:cart"),
    CountDescription(key="running_low", translation_key="running_low", field="runningLow", icon="mdi:package-down"),
    CountDescription(key="out_of_stock", translation_key="out_of_stock", field="outOfStock", icon="mdi:package-variant-remove"),
    CountDescription(key="expiring_soon", translation_key="expiring_soon", field="expiringSoon", icon="mdi:calendar-alert"),
    # Needs HAVEZiT 1.1.0 or newer; older servers leave it unknown.
    CountDescription(key="items_at_home", translation_key="items_at_home", field="itemsAtHome", icon="mdi:home-variant"),
]


async def async_setup_entry(hass: HomeAssistant, entry: HavezitConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    c = entry.runtime_data
    add([TodaysDinner(c), NextMeal(c), *(CountSensor(c, d) for d in COUNTS)])


class CountSensor(HavezitEntity, SensorEntity):
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "items"
    entity_description: CountDescription

    def __init__(self, coordinator: HavezitCoordinator, description: CountDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> int | None:
        return self.coordinator.data["counts"].get(self.entity_description.field)


class _MealSensor(HavezitEntity, SensorEntity):
    _attr_icon = "mdi:silverware-fork-knife"

    def _meal(self):
        raise NotImplementedError

    @property
    def native_value(self) -> str | None:
        meal = self._meal()
        return meal.name[:255] if meal else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        meal = self._meal()
        return meal.attributes() if meal else None


class TodaysDinner(_MealSensor):
    """Named so the entity becomes sensor.havezit_todays_dinner (doc 07 §5)."""

    _attr_translation_key = "todays_dinner"

    def __init__(self, coordinator: HavezitCoordinator) -> None:
        super().__init__(coordinator, "todays_dinner")
        self.entity_id = "sensor.havezit_todays_dinner"

    def _meal(self):
        today = self.coordinator.data.get("today")
        dinners = [m for m in parse_meals(self.coordinator.data) if m.meal_type == "dinner" and m.day.isoformat() == today]
        if not dinners:
            return None
        if len(dinners) > 1:
            # Several dinners: show them together.
            first = dinners[0]
            first.raw = {**first.raw, "name": " and ".join(d.name for d in dinners)}
        return dinners[0]


class NextMeal(_MealSensor):
    _attr_translation_key = "next_meal"

    def __init__(self, coordinator: HavezitCoordinator) -> None:
        super().__init__(coordinator, "next_meal")
        self.entity_id = "sensor.havezit_next_meal"

    def _meal(self):
        return next_meal(parse_meals(self.coordinator.data), dt_util.now())

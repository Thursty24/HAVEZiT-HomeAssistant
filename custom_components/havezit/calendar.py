"""The meal plan as a Home Assistant calendar. Meals without a time are all-day events."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import MEAL_TYPES
from .coordinator import HavezitConfigEntry
from .entity import HavezitEntity
from .meals import Meal, parse_meals


async def async_setup_entry(hass: HomeAssistant, entry: HavezitConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    add([HavezitMealCalendar(entry.runtime_data)])


def _event(meal: Meal) -> CalendarEvent:
    kind = MEAL_TYPES.get(meal.meal_type, meal.meal_type)
    if meal.start is not None and meal.end is not None:
        return CalendarEvent(start=meal.start, end=meal.end, summary=f"{kind}: {meal.name}", uid=meal.raw["id"])
    return CalendarEvent(start=meal.day, end=meal.day + timedelta(days=1), summary=f"{kind}: {meal.name}", uid=meal.raw["id"])


class HavezitMealCalendar(HavezitEntity, CalendarEntity):
    _attr_translation_key = "meals"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "meals")

    def _events(self) -> list[CalendarEvent]:
        return [_event(m) for m in parse_meals(self.coordinator.data)]

    @property
    def event(self) -> CalendarEvent | None:
        """The current or next event, as Home Assistant expects."""
        now = dt_util.now()
        upcoming = [e for e in self._events() if e.end_datetime_local > now]
        return min(upcoming, key=lambda e: e.start_datetime_local, default=None)

    async def async_get_events(self, hass: HomeAssistant, start_date: datetime, end_date: datetime) -> list[CalendarEvent]:
        return [e for e in self._events() if e.end_datetime_local > start_date and e.start_datetime_local < end_date]

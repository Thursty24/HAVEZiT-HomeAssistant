"""Turns HAVEZiT meals into times in the household's time zone."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from .const import MEAL_TYPES

# Meals without a time still need a place in the day for "next meal": typical meal times.
USUAL_TIME = {"breakfast": time(7, 0), "lunch": time(12, 30), "dinner": time(18, 0), "snack": time(15, 0)}


@dataclass
class Meal:
    raw: dict[str, Any]
    day: date
    start: datetime | None   # None when the meal has no time
    end: datetime | None

    @property
    def name(self) -> str:
        return self.raw["name"]

    @property
    def meal_type(self) -> str:
        return self.raw["mealType"]

    @property
    def sort_time(self) -> datetime:
        """When the meal happens, or its usual time when none was set."""
        return self.start or datetime.combine(self.day, USUAL_TIME.get(self.meal_type, time(12, 0)), self.start_zone)

    start_zone: ZoneInfo = ZoneInfo("UTC")

    def attributes(self) -> dict[str, Any]:
        return {
            "meal_type": MEAL_TYPES.get(self.meal_type, self.meal_type),
            "date": self.day.isoformat(),
            "start_time": self.raw.get("startTime"),
            "end_time": self.raw.get("endTime"),
            "status": self.raw.get("status"),
        }


def parse_meals(summary: dict[str, Any]) -> list[Meal]:
    zone = ZoneInfo(summary.get("timeZone") or "UTC")
    out: list[Meal] = []
    for m in summary.get("meals", []):
        day = date.fromisoformat(m["date"])
        start = end = None
        if m.get("startTime"):
            start = datetime.combine(day, time.fromisoformat(m["startTime"]), zone)
            if m.get("endTime"):
                end = datetime.combine(day, time.fromisoformat(m["endTime"]), zone)
                if end <= start:
                    end += timedelta(days=1)
            else:
                end = start + timedelta(minutes=m.get("durationMinutes") or 60)
        meal = Meal(m, day, start, end)
        meal.start_zone = zone
        out.append(meal)
    return out


def next_meal(meals: list[Meal], now: datetime) -> Meal | None:
    """The meal still to come: timed meals until they end, untimed ones until the day is over."""
    for meal in sorted(meals, key=lambda x: x.sort_time):
        if meal.raw.get("status") == "cooked":
            continue
        if meal.end is not None:
            if meal.end > now:
                return meal
        elif meal.day >= now.astimezone(meal.start_zone).date() and meal.sort_time + timedelta(hours=2) > now:
            return meal
    return None

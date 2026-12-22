"""Constants for the HAVEZiT integration."""

from datetime import timedelta

DOMAIN = "havezit"
CONF_KEY = "key"
SCAN_INTERVAL = timedelta(minutes=5)
SUMMARY_PATH = "/api/v1/home-assistant/summary"
MEAL_TYPES = {"breakfast": "Breakfast", "lunch": "Lunch", "dinner": "Dinner", "snack": "Snack"}

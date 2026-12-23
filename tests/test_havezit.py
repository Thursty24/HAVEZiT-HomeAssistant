"""HAVEZiT integration: setup screen, entities, and how meals become calendar events and sensors."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from freezegun import freeze_time
from homeassistant import config_entries
from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.havezit.const import DOMAIN, SUMMARY_PATH
from custom_components.havezit.meals import next_meal, parse_meals

URL = "http://192.168.1.20:9200"
TZ = "Africa/Johannesburg"


def summary(today="2026-12-22"):
    return {
        "household": "The Rivers home", "timeZone": TZ, "today": today,
        "meals": [
            {"id": "a", "name": "Toast", "mealType": "breakfast", "date": today, "startTime": None, "endTime": None, "durationMinutes": None, "status": "cooked"},
            {"id": "b", "name": "Chicken curry", "mealType": "dinner", "date": today, "startTime": "18:30", "endTime": "19:30", "durationMinutes": None, "status": "planned"},
            {"id": "c", "name": "Braai", "mealType": "lunch", "date": "2026-12-23", "startTime": None, "endTime": None, "durationMinutes": None, "status": "planned"},
        ],
        "counts": {"shoppingItems": 7, "runningLow": 2, "outOfStock": 1, "expiringSoon": 3, "itemsAtHome": 42},
    }


async def test_setup_screen_connects_with_address_and_key(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(URL + SUMMARY_PATH, json=summary())
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: "192.168.1.20:9200/", "key": " hz_ha_abc "})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "The Rivers home"
    assert result["data"] == {CONF_URL: URL, "key": "hz_ha_abc"}
    assert aioclient_mock.mock_calls[0][3]["Authorization"] == "Bearer hz_ha_abc"


async def test_setup_screen_explains_a_wrong_key_or_unreachable_server(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(URL + SUMMARY_PATH, status=401)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: URL, "key": "wrong"})
    assert result["errors"] == {"base": "invalid_auth"}
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL + SUMMARY_PATH, exc=TimeoutError())
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: URL, "key": "hz_ha_abc"})
    assert result["errors"] == {"base": "cannot_connect"}


@freeze_time("2026-12-22T14:00:00+02:00")
async def test_entities_show_dinner_next_meal_counts_and_calendar(hass: HomeAssistant, aioclient_mock):
    await hass.config.async_set_time_zone(TZ)
    aioclient_mock.get(URL + SUMMARY_PATH, json=summary())
    entry = MockConfigEntry(domain=DOMAIN, unique_id=URL, data={CONF_URL: URL, "key": "hz_ha_abc"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    dinner = hass.states.get("sensor.havezit_todays_dinner")
    assert dinner.state == "Chicken curry"
    assert dinner.attributes["start_time"] == "18:30"
    assert dinner.attributes["meal_type"] == "Dinner"
    assert hass.states.get("sensor.havezit_next_meal").state == "Chicken curry"
    assert hass.states.get("sensor.havezit_shopping_list_items").state == "7"
    assert hass.states.get("sensor.havezit_running_low").state == "2"
    assert hass.states.get("sensor.havezit_out_of_stock").state == "1"
    assert hass.states.get("sensor.havezit_expiring_soon").state == "3"
    assert hass.states.get("sensor.havezit_items_at_home").state == "42"

    calendar = hass.states.get("calendar.havezit_meals")
    # An untimed meal is an all-day event, so it is the calendar's current event all day.
    assert calendar.attributes["message"] == "Breakfast: Toast"
    assert calendar.state == "on"
    events = await hass.services.async_call(
        "calendar", "get_events",
        {"entity_id": "calendar.havezit_meals", "start_date_time": "2026-12-22T00:00:00+02:00", "end_date_time": "2026-12-24T00:00:00+02:00"},
        blocking=True, return_response=True,
    )
    got = events["calendar.havezit_meals"]["events"]
    assert [e["summary"] for e in got] == ["Breakfast: Toast", "Dinner: Chicken curry", "Lunch: Braai"]
    assert got[2]["start"] == "2026-12-23"   # no time: an all-day event


async def test_an_offline_server_makes_entities_unavailable_and_they_come_back(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(URL + SUMMARY_PATH, json=summary())
    entry = MockConfigEntry(domain=DOMAIN, unique_id=URL, data={CONF_URL: URL, "key": "hz_ha_abc"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    coordinator = entry.runtime_data

    aioclient_mock.clear_requests()
    aioclient_mock.get(URL + SUMMARY_PATH, exc=TimeoutError())
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get("sensor.havezit_out_of_stock").state == "unavailable"

    aioclient_mock.clear_requests()
    aioclient_mock.get(URL + SUMMARY_PATH, json=summary())
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get("sensor.havezit_out_of_stock").state == "1"


async def test_a_disconnected_key_asks_for_a_new_one(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(URL + SUMMARY_PATH, status=401)
    entry = MockConfigEntry(domain=DOMAIN, unique_id=URL, data={CONF_URL: URL, "key": "old"})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    flows = hass.config_entries.flow.async_progress()
    assert [f["context"]["source"] for f in flows] == ["reauth"]


def test_next_meal_skips_cooked_and_finished_meals():
    zone = ZoneInfo(TZ)
    meals = parse_meals(summary())
    assert next_meal(meals, datetime(2026, 12, 22, 6, 0, tzinfo=zone)).name == "Chicken curry"   # Toast is cooked
    assert next_meal(meals, datetime(2026, 12, 22, 19, 0, tzinfo=zone)).name == "Chicken curry"  # still eating
    assert next_meal(meals, datetime(2026, 12, 22, 20, 0, tzinfo=zone)).name == "Braai"
    assert next_meal(meals, datetime(2026, 12, 23, 15, 0, tzinfo=zone)) is None
    assert meals[1].end - meals[1].start == timedelta(hours=1)

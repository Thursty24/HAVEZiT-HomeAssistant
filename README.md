# HAVEZiT for Home Assistant

Shows your household's HAVEZiT meal plan and stock figures in Home Assistant. It only reads:
nothing in HAVEZiT can be changed from Home Assistant. It talks straight to your own HAVEZiT
server on your network, with no cloud service in between.

## What you get

| Entity | Shows |
| --- | --- |
| `calendar.havezit_meals` | The next 14 days of meals. Meals with a time appear at that time; meals without one are all-day. Skipped meals are left out. |
| `sensor.havezit_todays_dinner` | Today's dinner, with its meal type, date, start and end time. |
| `sensor.havezit_next_meal` | The next meal still to come (cooked meals are passed over). |
| `sensor.havezit_shopping_list_items` | Items still to buy on all shopping lists. |
| `sensor.havezit_running_low` | Products running low. |
| `sensor.havezit_out_of_stock` | Products out of stock. |
| `sensor.havezit_expiring_soon` | Products with something expiring soon. |
| `sensor.havezit_items_at_home` | Things on the shelves, as on HAVEZiT's Home screen (needs HAVEZiT 1.1.0 or newer). |

Home Assistant checks HAVEZiT every 5 minutes. If HAVEZiT is offline, the entities show as
unavailable and come back on their own.

## Install

You need a HAVEZiT server (see [HAVEZiT-App](https://github.com/Thursty24/HAVEZiT-App)) and Home Assistant 2025.1 or newer.

1. In HACS, open the menu (⋮) → **Custom repositories**, add
   `https://github.com/Thursty24/HAVEZiT-HomeAssistant` as an **Integration**, then install
   **HAVEZiT** and restart Home Assistant.
   (Without HACS: copy `custom_components/havezit` into your Home Assistant `config/custom_components/` folder and restart.)
2. In HAVEZiT, the Owner opens **Settings → Home Assistant** and chooses **Create connection key**.
   Copy the key: it is shown only once.
3. In Home Assistant, go to **Settings → Devices & services → Add integration**, choose **HAVEZiT**,
   and enter your HAVEZiT address (as in your browser, e.g. `http://192.168.1.20:9283`) and the key.

If the key is replaced or disconnected in HAVEZiT, Home Assistant asks for the new one.

## Tests

```
docker run --rm -v "$PWD:/ha" -w /ha python:3.13-slim sh -c "pip install -r requirements_test.txt && python -m pytest -q"
```

## Licence

Free for personal and household use. See [LICENSE](LICENSE).

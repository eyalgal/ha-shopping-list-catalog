"""Store order learned from the order products are checked off."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.shopping_list_catalog.walk import learn_walk_order

from .test_history import LIST, _settle, _setup_catalog, _setup_shopping_list

CATALOG = {
    "Vegetables": [{"title": "Broccoli"}, {"title": "Carrots"}, {"title": "Kale"}],
    "Fruits": [{"title": "Apple", "types": ["Gala", "Fuji"]}, {"title": "Banana"}, {"title": "Pear"}],
    "Dairy and Eggs": [{"title": "Milk"}, {"title": "Eggs"}, {"title": "Yogurt", "subtitle": "Greek"}],
    "Herbs": [{"title": "Cilantro"}, {"title": "Salt"}, {"title": "Pepper"}],
}
# Fresh cilantro is picked up with the vegetables, the rest of Herbs at the end.
WALK = ["Broccoli", "Carrots", "Kale", "Cilantro", "Apple - Gala", "Banana", "Pear 2"]
WALK += ["Milk (2)", "Eggs", "Yogurt - Greek", "Salt", "Pepper"]
START = datetime(2026, 11, 2, 10, 0)


def trip(names: list[str], day: int, list_id: str = LIST) -> list[dict]:
    when = dt_util.as_utc(START.replace(tzinfo=dt_util.get_default_time_zone())) + timedelta(days=day)
    return [
        {"time": (when + timedelta(minutes=index)).isoformat(), "list": list_id, "uid": f"{day}{name}", "name": name}
        for index, name in enumerate(names)
    ]


def test_categories_follow_the_check_off_order_and_far_products_get_their_own_place() -> None:
    purchases = [row for day in range(5) for row in trip(WALK, day * 7)]
    assert learn_walk_order(purchases, CATALOG) == {
        "order": ["Vegetables", "Cilantro", "Fruits", "Dairy and Eggs", "Herbs"],
        "trips": 5,
    }


def test_top_ups_and_one_unusual_trip_do_not_change_the_order() -> None:
    dairy_first = WALK[7:10] + WALK[:7] + WALK[10:]
    purchases = [row for day in range(4) for row in trip(WALK, day * 7)]
    purchases += trip(dairy_first, 28) + trip(["Pepper", "Broccoli"], 30)
    assert learn_walk_order(purchases, CATALOG)["order"] == [
        "Vegetables",
        "Cilantro",
        "Fruits",
        "Dairy and Eggs",
        "Herbs",
    ]


def test_nothing_is_learned_from_too_few_trips_or_without_a_catalog() -> None:
    purchases = [row for day in range(2) for row in trip(WALK, day * 7)]
    assert learn_walk_order(purchases, CATALOG) is None
    assert learn_walk_order([row for day in range(5) for row in trip(WALK, day * 7)], None) is None


def test_a_single_category_catalog_learns_its_product_order_from_small_trips() -> None:
    warehouse = {"Costco": [{"title": title} for title in ["Diapers", "Paper towels", "Tissues", "Water", "Coffee"]]}
    purchases = trip(["Water", "Coffee", "Paper towels", "Diapers"], 0)
    purchases += trip(["Coffee", "Water", "Paper towels"], 7) + trip(["Water", "Paper towels", "Diapers"], 14)
    purchases += trip(["Tissues", "Coffee"], 21)
    assert learn_walk_order(purchases, warehouse) == {
        "order": ["Water", "Coffee", "Paper towels", "Diapers"],
        "trips": 3,
    }


async def test_the_catalog_sensor_exposes_the_learned_order(hass: HomeAssistant, config_dir: Path) -> None:
    await _setup_shopping_list(hass)
    entry = await _setup_catalog(hass, config_dir, [LIST])
    assert "walk_order" not in hass.states.get("sensor.shopping_catalog_supermarket").attributes
    history = entry.runtime_data.history
    names = ["Milk - Lactose-free", "Banana", "Apple - Gala"]
    history.purchases.extend(row for day in range(3) for row in trip(names, day * 7))
    history._notify()
    await _settle(hass)

    order = hass.states.get("sensor.shopping_catalog_supermarket").attributes["walk_order"]
    assert order == {"order": ["Dairy", "Fruits"], "trips": 3}

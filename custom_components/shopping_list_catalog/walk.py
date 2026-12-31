"""Learn the order of a store from the order products are checked off."""

from __future__ import annotations

import statistics
from collections import defaultdict
from datetime import timedelta
from typing import Any

from homeassistant.util import dt as dt_util

from .matching import _variants, match_key, split_quantity

# Checked off more than this long after the previous item starts a new trip.
TRIP_GAP = timedelta(minutes=30)
# Smaller trips are top-ups and say little about the walk through the store. A small catalog, like a warehouse
# store's, makes small trips, so it needs a quarter of its products, but never fewer than 3.
MIN_TRIP_PRODUCTS = 8
SMALL_TRIP_PRODUCTS = 3
MIN_TRIPS = 3
# With a single category the products themselves are ordered, each once it is seen in this many trips.
ITEM_MIN_TRIPS = 2
# Backtested on real shopping history: a product gets its own place only when it is seen in enough trips and
# is checked off well away from the rest of its category, like fresh herbs kept with the vegetables.
SPLIT_MIN_TRIPS = 5
SPLIT_DISTANCE = 0.4


def _products(catalog: dict[str, Any] | None) -> dict[str, tuple[str, str]]:
    """Map the match keys of every name a product is checked off under to its category and title."""
    found: dict[str, tuple[str, str]] = {}
    bare: dict[str, tuple[str, str]] = {}
    for category, entries in (catalog or {}).items():
        for entry in entries if isinstance(entries, list) else []:
            title = entry.get("title") if isinstance(entry, dict) else None
            if not isinstance(title, str) or not title.strip():
                continue
            title = title.strip()
            prefix = entry.get("list_prefix") if isinstance(entry.get("list_prefix"), str) else ""
            subtitle = entry.get("subtitle") if isinstance(entry.get("subtitle"), str) else ""
            names = [f"{title} - {subtitle}" if subtitle else title]
            names += [f"{title} - {variant}" for variant in _variants(entry.get("types"))]
            for name in names:
                for full in {name, f"{prefix} - {name}" if prefix else name}:
                    found.setdefault(match_key(full), (category, title))
            for full in {title, f"{prefix} - {title}" if prefix else title}:
                bare.setdefault(match_key(full), (category, title))
    return {**bare, **found}


def _trips(purchases: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Group check-offs into trips per list, in the order they were checked off."""
    by_list: dict[str, list[tuple[Any, int, dict[str, Any]]]] = defaultdict(list)
    for index, purchase in enumerate(purchases):
        if (when := dt_util.parse_datetime(purchase["time"])) is not None:
            by_list[purchase.get("list", "")].append((when, index, purchase))
    trips = []
    for rows in by_list.values():
        rows.sort(key=lambda row: (row[0], row[1]))
        trip: list[dict[str, Any]] = []
        last = None
        for when, _index, purchase in rows:
            if last is not None and when - last > TRIP_GAP:
                trips.append(trip)
                trip = []
            trip.append(purchase)
            last = when
        trips.append(trip)
    return trips


def learn_walk_order(purchases: list[dict[str, Any]], catalog: dict[str, Any] | None) -> dict[str, Any] | None:
    """Return the learned store order for Shopping List Card's store_order, or None without enough trips.

    Each trip places its products between 0 (first checked off) and 1 (last). Categories are ordered by their
    median place across trips, which one unusual trip can't move, and a product checked off far from the rest
    of its category is listed on its own at its median place. A catalog with a single category orders its
    products instead.
    """
    products = _products(catalog)
    if not products:
        return None
    distinct = set(products.values())
    minimum = min(MIN_TRIP_PRODUCTS, max(SMALL_TRIP_PRODUCTS, len(distinct) // 4))
    walks = []
    for trip in _trips(purchases):
        seen: list[tuple[str, str]] = []
        for purchase in trip:
            name, _quantity = split_quantity(purchase["name"], products)
            product = products.get(match_key(name)) or products.get(match_key(name.split(" - ", 1)[0]))
            if product and product not in seen:
                seen.append(product)
        if len(seen) >= minimum:
            walks.append({product: index / (len(seen) - 1) for index, product in enumerate(seen)})
    if len(walks) < MIN_TRIPS:
        return None

    def category_places(skip: set[tuple[str, str]]) -> dict[str, float]:
        places: dict[str, list[float]] = defaultdict(list)
        for walk in walks:
            per_trip: dict[str, list[float]] = defaultdict(list)
            for (category, title), place in walk.items():
                if (category, title) not in skip:
                    per_trip[category].append(place)
            for category, values in per_trip.items():
                places[category].append(statistics.median(values))
        return {category: statistics.median(values) for category, values in places.items()}

    product_places: dict[tuple[str, str], list[float]] = defaultdict(list)
    for walk in walks:
        for product, place in walk.items():
            product_places[product].append(place)
    if len({category for category, _title in distinct}) == 1:
        # One category says nothing about the walk, so order the products; unseen ones follow in catalog order.
        ordered = sorted(
            (statistics.median(places), title.lower(), title)
            for (_category, title), places in product_places.items()
            if len(places) >= ITEM_MIN_TRIPS
        )
        return {"order": [title for _place, _key, title in ordered], "trips": len(walks)} if ordered else None
    overall = category_places(set())
    split = {
        product: statistics.median(places)
        for product, places in product_places.items()
        if len(places) >= SPLIT_MIN_TRIPS and abs(statistics.median(places) - overall[product[0]]) >= SPLIT_DISTANCE
    }
    categories = category_places(set(split))
    entries = [(place, category) for category, place in categories.items()]
    entries += [(place, title) for (_category, title), place in split.items()]
    entries.sort(key=lambda entry: (entry[0], entry[1].lower()))
    return {"order": [name for _place, name in entries], "trips": len(walks)}

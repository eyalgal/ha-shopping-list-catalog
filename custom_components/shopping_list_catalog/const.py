"""Constants for Shopping List Catalog."""

from datetime import timedelta

DOMAIN = "shopping_list_catalog"

CONF_PATH = "path"
CONF_SOURCE = "source"
CONF_TODO_LISTS = "todo_lists"

SOURCE_STARTER = "starter"
SOURCE_EMPTY = "empty"
SOURCE_EXISTING = "existing"
SOURCE_COPY = "copy"

CATALOG_DIR = "shopping_catalogs"
DEFAULT_EXISTING_PATH = "shopping_items.json"
ATTR_CATALOG = "catalog"
ATTR_PURCHASES = "purchases_logged"
ATTR_SUGGESTIONS = "suggestions"
ATTR_MISSING = "missing_products"
ATTR_WALK_ORDER = "walk_order"

SCAN_INTERVAL = timedelta(seconds=30)
MAX_CATALOG_BYTES = 1_000_000

# Product names are stored as written, so a new catalog starts in the language of Home Assistant.
STARTER_CATALOGS = {
    "en": {
        "Fruits": [{"title": "Apple", "types": ["Gala", "Granny Smith"]}, {"title": "Banana"}],
        "Dairy and Eggs": [{"title": "Milk"}, {"title": "Milk", "subtitle": "Lactose-free"}, {"title": "Eggs"}],
    },
    "de": {
        "Obst": [{"title": "Apfel", "types": ["Gala", "Granny Smith"]}, {"title": "Banane"}],
        "Milchprodukte und Eier": [
            {"title": "Milch"},
            {"title": "Milch", "subtitle": "Laktosefrei"},
            {"title": "Eier"},
        ],
    },
    "es": {
        "Frutas": [{"title": "Manzana", "types": ["Gala", "Granny Smith"]}, {"title": "Plátano"}],
        "Lácteos y huevos": [{"title": "Leche"}, {"title": "Leche", "subtitle": "Sin lactosa"}, {"title": "Huevos"}],
    },
    "fr": {
        "Fruits": [{"title": "Pomme", "types": ["Gala", "Granny Smith"]}, {"title": "Banane"}],
        "Produits laitiers et œufs": [
            {"title": "Lait"},
            {"title": "Lait", "subtitle": "Sans lactose"},
            {"title": "Œufs"},
        ],
    },
    "nl": {
        "Fruit": [{"title": "Appel", "types": ["Gala", "Granny Smith"]}, {"title": "Banaan"}],
        "Zuivel en eieren": [{"title": "Melk"}, {"title": "Melk", "subtitle": "Lactosevrij"}, {"title": "Eieren"}],
    },
    "sv": {
        "Frukt": [{"title": "Äpple", "types": ["Gala", "Granny Smith"]}, {"title": "Banan"}],
        "Mejeri och ägg": [{"title": "Mjölk"}, {"title": "Mjölk", "subtitle": "Laktosfri"}, {"title": "Ägg"}],
    },
}


def starter_catalog(language: str | None) -> dict:
    """The starter products in a language, or its base language such as nl for nl-BE, else English."""
    code = (language or "").lower().replace("_", "-")
    return STARTER_CATALOGS.get(code) or STARTER_CATALOGS.get(code.split("-")[0]) or STARTER_CATALOGS["en"]

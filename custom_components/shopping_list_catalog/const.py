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
# Keyed by lowercase language code.
STARTER_CATALOGS = {
    "en": {
        "Fruits": [{"title": "Apple", "types": ["Gala", "Granny Smith"]}, {"title": "Banana"}],
        "Dairy and Eggs": [{"title": "Milk"}, {"title": "Milk", "subtitle": "Lactose-free"}, {"title": "Eggs"}],
    },
    "da": {
        "Frugt": [{"title": "Æble", "types": ["Gala", "Granny Smith"]}, {"title": "Banan"}],
        "Mejeri og æg": [{"title": "Mælk"}, {"title": "Mælk", "subtitle": "Laktosefri"}, {"title": "Æg"}],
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
    "he": {
        "פירות": [{"title": "תפוח", "types": ["גאלה", "גרני סמית"]}, {"title": "בננה"}],
        "מוצרי חלב וביצים": [{"title": "חלב"}, {"title": "חלב", "subtitle": "ללא לקטוז"}, {"title": "ביצים"}],
    },
    "it": {
        "Frutta": [{"title": "Mela", "types": ["Gala", "Granny Smith"]}, {"title": "Banana"}],
        "Latticini e uova": [{"title": "Latte"}, {"title": "Latte", "subtitle": "Senza lattosio"}, {"title": "Uova"}],
    },
    "nl": {
        "Fruit": [{"title": "Appel", "types": ["Gala", "Granny Smith"]}, {"title": "Banaan"}],
        "Zuivel en eieren": [{"title": "Melk"}, {"title": "Melk", "subtitle": "Lactosevrij"}, {"title": "Eieren"}],
    },
    "pl": {
        "Owoce": [{"title": "Jabłko", "types": ["Gala", "Granny Smith"]}, {"title": "Banan"}],
        "Nabiał i jajka": [{"title": "Mleko"}, {"title": "Mleko", "subtitle": "Bez laktozy"}, {"title": "Jajka"}],
    },
    "pt": {
        "Fruta": [{"title": "Maçã", "types": ["Gala", "Granny Smith"]}, {"title": "Banana"}],
        "Laticínios e ovos": [{"title": "Leite"}, {"title": "Leite", "subtitle": "Sem lactose"}, {"title": "Ovos"}],
    },
    "pt-br": {
        "Frutas": [{"title": "Maçã", "types": ["Gala", "Granny Smith"]}, {"title": "Banana"}],
        "Laticínios e ovos": [{"title": "Leite"}, {"title": "Leite", "subtitle": "Sem lactose"}, {"title": "Ovos"}],
    },
    "sv": {
        "Frukt": [{"title": "Äpple", "types": ["Gala", "Granny Smith"]}, {"title": "Banan"}],
        "Mejeri och ägg": [{"title": "Mjölk"}, {"title": "Mjölk", "subtitle": "Laktosfri"}, {"title": "Ägg"}],
    },
    "zh-hans": {
        "水果": [{"title": "苹果", "types": ["嘎啦", "青苹果"]}, {"title": "香蕉"}],
        "乳制品和鸡蛋": [{"title": "牛奶"}, {"title": "牛奶", "subtitle": "无乳糖"}, {"title": "鸡蛋"}],
    },
    "zh-hant": {
        "水果": [{"title": "蘋果", "types": ["加拉", "青蘋果"]}, {"title": "香蕉"}],
        "乳製品和雞蛋": [{"title": "牛奶"}, {"title": "牛奶", "subtitle": "無乳糖"}, {"title": "雞蛋"}],
    },
}


def starter_catalog(language: str | None) -> dict:
    """The starter products in a language, or its base language such as nl for nl-BE, else English."""
    code = (language or "").lower().replace("_", "-")
    return STARTER_CATALOGS.get(code) or STARTER_CATALOGS.get(code.split("-")[0]) or STARTER_CATALOGS["en"]

"""Config flow."""

from __future__ import annotations

import json
import re
from pathlib import Path

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.shopping_list_catalog.catalog import count_products, read_starter_catalog, validate_catalog
from custom_components.shopping_list_catalog.const import DOMAIN
from custom_components.shopping_list_catalog.matching import catalog_index

from .conftest import CATALOG, write_json


async def _start(hass: HomeAssistant, name: str, source: str):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    return await hass.config_entries.flow.async_configure(result["flow_id"], {"name": name, "source": source})


def _sources(result) -> list[str]:
    return result["data_schema"].schema["source"].config["options"]


async def test_starter_catalog(hass: HomeAssistant, config_dir: Path) -> None:
    form = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    # Copying is only offered once there is a catalog to copy.
    assert _sources(form) == ["starter", "empty", "existing"]
    assert form["data_schema"].schema["source"].config["translation_key"] == "source"
    result = await hass.config_entries.flow.async_configure(
        form["flow_id"], {"name": "Trader Joe's", "source": "starter"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Trader Joe's"
    assert result["data"] == {"path": "shopping_catalogs/trader_joes.json"}
    assert json.loads((config_dir / "shopping_catalogs" / "trader_joes.json").read_text()) == read_starter_catalog("en")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.shopping_catalog_trader_joes").state == "78"


async def test_empty_catalog(hass: HomeAssistant, config_dir: Path) -> None:
    result = await _start(hass, "Costco", "empty")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert hass.states.get("sensor.shopping_catalog_costco").state == "0"


async def test_starter_products_follow_the_home_assistant_language(hass: HomeAssistant, config_dir: Path) -> None:
    hass.config.language = "nl"
    result = await _start(hass, "Albert Heijn", "starter")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    saved = json.loads((config_dir / "shopping_catalogs" / "albert_heijn.json").read_text())
    assert saved == read_starter_catalog("nl")
    assert "Fruit" in saved
    assert read_starter_catalog("es-MX") == read_starter_catalog("es")
    assert read_starter_catalog("pt-BR") != read_starter_catalog("pt")
    assert "水果" in read_starter_catalog("zh-Hant")
    assert read_starter_catalog("ja") == read_starter_catalog("en")


def test_every_language_has_a_complete_starter_catalog() -> None:
    root = Path(__file__).parent.parent / "custom_components" / DOMAIN
    languages = {path.stem for path in (root / "translations").glob("*.json")}
    assert {path.stem for path in (root / "starters").glob("*.json")} == languages
    english = read_starter_catalog("en")
    for language in languages:
        catalog = read_starter_catalog(language)
        validate_catalog(catalog)
        assert len(catalog) == len(english), language
        assert count_products(catalog) >= count_products(english), language
        # Every product and variant can be told apart on the list.
        names, _products = catalog_index(catalog)
        variants = sum(len(entry.get("types", [])) for entries in catalog.values() for entry in entries)
        bare = {entry["title"] for entries in catalog.values() for entry in entries if "types" in entry}
        assert len(names) == count_products(catalog) + variants, (language, bare)


async def test_copy_from_another_catalog(hass: HomeAssistant, loaded_entry: MockConfigEntry, config_dir: Path) -> None:
    result = await _start(hass, "Ralphs", "copy")
    assert result["step_id"] == "copy"
    options = result["data_schema"].schema["catalog"].config["options"]
    assert options == [{"value": loaded_entry.entry_id, "label": loaded_entry.title}]
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"catalog": loaded_entry.entry_id})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert json.loads((config_dir / "shopping_catalogs" / "ralphs.json").read_text()) == CATALOG


async def test_new_catalog_does_not_overwrite_a_file(hass: HomeAssistant, config_dir: Path) -> None:
    write_json(config_dir / "shopping_catalogs" / "costco.json", {"Mine": []})
    result = await _start(hass, "Costco", "starter")
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "file_exists"}
    assert result["description_placeholders"]["path"] == "shopping_catalogs/costco.json"
    assert json.loads((config_dir / "shopping_catalogs" / "costco.json").read_text()) == {"Mine": []}


async def test_name_needs_letters(hass: HomeAssistant, config_dir: Path) -> None:
    result = await _start(hass, "!!!", "starter")
    assert result["errors"] == {"name": "invalid_name"}


async def test_existing_file(hass: HomeAssistant, config_dir: Path) -> None:
    write_json(config_dir / "shopping_items.json", CATALOG)
    original = (config_dir / "shopping_items.json").read_text()
    result = await _start(hass, "Groceries", "existing")
    assert result["step_id"] == "existing"

    for path, error in (
        ("../outside.json", "invalid_path"),
        ("missing.json", "file_not_found"),
    ):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"path": path})
        assert result["errors"] == {"path": error}

    (config_dir / "broken.json").write_text('{"A": [{}]}')
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"path": "broken.json"})
    assert result["errors"] == {"path": "invalid_catalog"}
    assert "needs a title" in result["description_placeholders"]["error"]

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"path": "shopping_items.json"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"path": "shopping_items.json"}
    await hass.async_block_till_done()
    assert (config_dir / "shopping_items.json").read_text() == original
    assert hass.states.get("sensor.shopping_catalog_groceries").attributes["catalog"] == CATALOG


async def test_same_file_cannot_be_added_twice(hass: HomeAssistant, loaded_entry: MockConfigEntry) -> None:
    result = await _start(hass, "Other name", "existing")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"path": "shopping_catalogs/trader_joes.json"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


def test_every_translation_has_the_texts_of_strings_json() -> None:
    root = Path(__file__).parent.parent / "custom_components" / DOMAIN

    def leaves(data: dict, prefix: str = "") -> dict[str, str]:
        found = {}
        for key, value in data.items():
            path = f"{prefix}.{key}" if prefix else key
            found.update(leaves(value, path) if isinstance(value, dict) else {path: value})
        return found

    strings = leaves(json.loads((root / "strings.json").read_text()))
    assert leaves(json.loads((root / "translations" / "en.json").read_text())) == strings
    placeholders = {key: sorted(re.findall(r"\{(\w+)\}", text)) for key, text in strings.items()}
    for path in (root / "translations").glob("*.json"):
        texts = leaves(json.loads(path.read_text()))
        assert texts.keys() == strings.keys(), path.name
        assert {key: sorted(re.findall(r"\{(\w+)\}", text)) for key, text in texts.items()} == placeholders, path.name

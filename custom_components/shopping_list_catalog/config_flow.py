"""Config flow: one entry per catalog file."""

from __future__ import annotations

import copy
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigEntryState, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from .catalog import (
    CatalogError,
    CatalogPathError,
    encode_catalog,
    read_catalog_file,
    read_starter_catalog,
    relative_catalog_path,
    resolve_catalog_path,
    write_catalog_file,
)
from .const import (
    CATALOG_DIR,
    CONF_PATH,
    CONF_SOURCE,
    CONF_TODO_LISTS,
    DEFAULT_EXISTING_PATH,
    DOMAIN,
    SOURCE_COPY,
    SOURCE_EMPTY,
    SOURCE_EXISTING,
    SOURCE_STARTER,
)
from .sensor import catalog_object_id

CONF_NAME = "name"
CONF_CATALOG = "catalog"


def _validate_existing_file(config_dir: str, value: str) -> str:
    """Check that value is a readable catalog and return its stored path. Runs in the executor."""
    path = resolve_catalog_path(config_dir, value)
    read_catalog_file(path)
    return relative_catalog_path(config_dir, path)


class CatalogConfigFlow(ConfigFlow, domain=DOMAIN):
    """Create a catalog from a starter, an empty file, an existing file, or another catalog."""

    VERSION = 1

    def __init__(self) -> None:
        self._name = ""

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> CatalogOptionsFlow:
        """Choose the to-do lists this catalog learns purchases from."""
        return CatalogOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Name the catalog and choose where its products come from."""
        errors: dict[str, str] = {}
        placeholders = {"path": ""}
        if user_input is not None:
            self._name = user_input[CONF_NAME].strip()
            source = user_input[CONF_SOURCE]
            if catalog_object_id(self._name) == "shopping_catalog":
                errors[CONF_NAME] = "invalid_name"
            elif source == SOURCE_EXISTING:
                return await self.async_step_existing()
            elif source == SOURCE_COPY:
                return await self.async_step_copy()
            else:
                data = {}
                if source == SOURCE_STARTER:
                    data = await self.hass.async_add_executor_job(read_starter_catalog, self.hass.config.language)
                if result := await self._async_create_new(data, errors, placeholders):
                    return result

        # The labels come from the translations; values are keys under selector.source.options.
        sources = [SOURCE_STARTER, SOURCE_EMPTY, SOURCE_EXISTING, *([SOURCE_COPY] if self._copyable() else [])]
        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=self._name): TextSelector(),
                vol.Required(CONF_SOURCE, default=SOURCE_STARTER): SelectSelector(
                    SelectSelectorConfig(options=sources, mode=SelectSelectorMode.LIST, translation_key=CONF_SOURCE)
                ),
            }
        )
        return self.async_show_form(
            step_id="user", data_schema=schema, errors=errors, description_placeholders=placeholders
        )

    async def async_step_existing(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Use a JSON file that already exists in the config directory."""
        errors: dict[str, str] = {}
        placeholders = {"error": ""}
        if user_input is not None:
            try:
                relative = await self.hass.async_add_executor_job(
                    _validate_existing_file, self.hass.config.config_dir, user_input[CONF_PATH]
                )
            except CatalogPathError:
                errors[CONF_PATH] = "invalid_path"
            except FileNotFoundError:
                errors[CONF_PATH] = "file_not_found"
            except OSError:
                errors[CONF_PATH] = "cannot_read"
            except CatalogError as err:
                errors[CONF_PATH] = "invalid_catalog"
                placeholders["error"] = str(err)
            else:
                await self.async_set_unique_id(relative)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=self._name, data={CONF_PATH: relative})

        schema = vol.Schema(
            {vol.Required(CONF_PATH, default=(user_input or {}).get(CONF_PATH, DEFAULT_EXISTING_PATH)): TextSelector()}
        )
        return self.async_show_form(
            step_id="existing", data_schema=schema, errors=errors, description_placeholders=placeholders
        )

    async def async_step_copy(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Start with the products of a catalog that is already set up."""
        errors: dict[str, str] = {}
        placeholders = {"path": ""}
        if user_input is not None:
            entry = next((entry for entry in self._copyable() if entry.entry_id == user_input[CONF_CATALOG]), None)
            if entry is None:
                errors[CONF_CATALOG] = "copy_unavailable"
            elif result := await self._async_create_new(
                copy.deepcopy(entry.runtime_data.catalog.data), errors, placeholders
            ):
                return result
        options = [SelectOptionDict(value=entry.entry_id, label=entry.title) for entry in self._copyable()]
        schema = vol.Schema(
            {
                vol.Required(CONF_CATALOG, default=options[0]["value"] if options else vol.UNDEFINED): SelectSelector(
                    SelectSelectorConfig(options=options, mode=SelectSelectorMode.LIST)
                )
            }
        )
        return self.async_show_form(
            step_id="copy", data_schema=schema, errors=errors, description_placeholders=placeholders
        )

    def _copyable(self) -> list[ConfigEntry]:
        return [
            entry
            for entry in self._async_current_entries(include_ignore=False)
            if entry.state is ConfigEntryState.LOADED and entry.runtime_data.catalog.data is not None
        ]

    async def _async_create_new(
        self, data: dict[str, Any], errors: dict[str, str], placeholders: dict[str, str]
    ) -> ConfigFlowResult | None:
        """Write a new catalog file named after the catalog, unless a file is already there."""
        relative = f"{CATALOG_DIR}/{catalog_object_id(self._name).removeprefix('shopping_catalog_')}.json"
        await self.async_set_unique_id(relative)
        self._abort_if_unique_id_configured()
        path = await self.hass.async_add_executor_job(resolve_catalog_path, self.hass.config.config_dir, relative)
        if await self.hass.async_add_executor_job(path.exists):
            errors["base"] = "file_exists"
            placeholders["path"] = relative
            return None
        await self.hass.async_add_executor_job(write_catalog_file, path, encode_catalog(data))
        return self.async_create_entry(title=self._name, data={CONF_PATH: relative})


class CatalogOptionsFlow(OptionsFlow):
    """Pick the shopping to-do lists whose check-offs are logged as purchases."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Show the list picker."""
        if user_input is not None:
            return self.async_create_entry(data={CONF_TODO_LISTS: user_input.get(CONF_TODO_LISTS, [])})
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_TODO_LISTS, default=self.config_entry.options.get(CONF_TODO_LISTS, [])
                ): EntitySelector(EntitySelectorConfig(domain="todo", multiple=True)),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)

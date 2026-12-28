"""Set up a person, then choose what the AI may do."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlowWithReload
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CATEGORIES, CONF_AI_TASK_ENTITY, CONF_BEDROOM_HUMIDITY, CONF_BEDROOM_SENSOR, CONF_CATEGORIES, CONF_GARMIN_DEVICE, CONF_INSIGHTS, CONF_MORNING_TIME,
    CONF_NOTIFY_ENTITY, CONF_REMINDER_ENTITY, CONF_REMINDER_TIME, CONF_REPORTS, CONF_WITHINGS_DEVICE,
    DEFAULT_CATEGORIES, DEFAULT_MORNING_TIME, DEFAULT_REMINDER_TIME, DOMAIN, REPORTS,
)
from .coordinator import HygieConfigEntry
from .sources import GARMIN, WITHINGS


def _device(integration: str) -> selector.DeviceSelector:
    return selector.DeviceSelector(selector.DeviceSelectorConfig(integration=integration))


SOURCES = {
    vol.Optional(CONF_GARMIN_DEVICE): _device(GARMIN),
    vol.Optional(CONF_WITHINGS_DEVICE): _device(WITHINGS),
}
USER_SCHEMA = vol.Schema({vol.Required(CONF_NAME): selector.TextSelector(), **SOURCES})
SOURCES_SCHEMA = vol.Schema(SOURCES)


def _choices(options: list[str], key: str) -> selector.SelectSelector:
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=options, multiple=True, translation_key=key, mode=selector.SelectSelectorMode.LIST
        )
    )


OPTIONS_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_BEDROOM_SENSOR): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="sensor", device_class="temperature")
        ),
        vol.Optional(CONF_BEDROOM_HUMIDITY): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="sensor", device_class="humidity")
        ),
        vol.Optional(CONF_AI_TASK_ENTITY): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="ai_task")
        ),
        vol.Required(CONF_CATEGORIES, default=DEFAULT_CATEGORIES): _choices(list(CATEGORIES), "categories"),
        vol.Required(CONF_INSIGHTS, default=True): selector.BooleanSelector(),
        vol.Required(CONF_REPORTS, default=REPORTS): _choices(REPORTS, "reports"),
        vol.Required(CONF_MORNING_TIME, default=DEFAULT_MORNING_TIME): selector.TimeSelector(),
        vol.Optional(CONF_NOTIFY_ENTITY): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="notify")
        ),
        vol.Optional(CONF_REMINDER_ENTITY): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="notify")
        ),
        vol.Required(CONF_REMINDER_TIME, default=DEFAULT_REMINDER_TIME): selector.TimeSelector(),
    }
)


class HygieConfigFlow(ConfigFlow, domain=DOMAIN):
    """One entry per person."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: HygieConfigEntry) -> HygieOptionsFlow:
        """Return the options flow."""
        return HygieOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Name the person and pick their devices."""
        errors = {}
        if user_input is not None:
            name = user_input[CONF_NAME].strip()
            data = {key: value for key, value in user_input.items() if key != CONF_NAME}
            if not name:
                errors[CONF_NAME] = "no_name"
            elif not data:
                errors["base"] = "no_source"
            else:
                return self.async_create_entry(title=name, data=data)
        return self.async_show_form(
            step_id="user", errors=errors,
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, user_input or {}),
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Change the devices, for example to add a scale."""
        entry = self._get_reconfigure_entry()
        errors = {}
        if user_input is not None:
            if user_input:
                return self.async_update_reload_and_abort(entry, data=user_input)
            errors["base"] = "no_source"
        return self.async_show_form(
            step_id="reconfigure", errors=errors,
            data_schema=self.add_suggested_values_to_schema(SOURCES_SCHEMA, user_input or entry.data),
        )


class HygieOptionsFlow(OptionsFlowWithReload):
    """AI and reports."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Show the options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(OPTIONS_SCHEMA, self.config_entry.options),
        )

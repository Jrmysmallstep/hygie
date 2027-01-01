"""Set up a person, then choose what the AI may do."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlowWithReload
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import selector

from .const import (
    CATEGORIES, CONF_AI_TASK_ENTITY, CONF_BEDROOM_HUMIDITY, CONF_BEDROOM_SENSOR, CONF_CATEGORIES, CONF_EVENING_TIME,
    CONF_GARMIN_DEVICE, CONF_GOAL, CONF_INSIGHTS, CONF_MIDDAY_TIME, CONF_MORNING_MODE, CONF_MORNING_TIME, CONF_NOTIFY_ENTITY,
    CONF_NOTIFY_REPORTS, CONF_OUTING, CONF_OUTING_AI, CONF_REMINDER_ENTITY, CONF_REMINDER_TIME, CONF_REPORTS, CONF_SPORTS,
    CONF_SPORTS_KNOWN, CONF_SYNC_NUDGE, CONF_TONE, CONF_WAKE_DELAY, CONF_WEATHER, CONF_WITHINGS_DEVICE, DEFAULT_CATEGORIES, DEFAULT_EVENING_TIME, DEFAULT_MIDDAY_TIME, DEFAULT_MORNING_TIME,
    DEFAULT_REMINDER_TIME, DEFAULT_REPORTS, DEFAULT_WAKE_DELAY, DOMAIN, EVENING_RANGE, GOAL_NONE, GOALS,
    MIDDAY_RANGE, MODE_FIXED, MORNING_MODES, NOTIFIED, REPORTS, TONE_NEUTRAL, TONES,
)
from .coordinator import HygieConfigEntry
from .sources import GARMIN, WITHINGS
from .sports import SPORTS, clean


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


def _one(options: list[str], key: str) -> selector.SelectSelector:
    return selector.SelectSelector(
        selector.SelectSelectorConfig(options=options, translation_key=key, mode=selector.SelectSelectorMode.LIST)
    )


def _entity(domain: str, device_class: str | None = None) -> selector.EntitySelector:
    config = selector.EntitySelectorConfig(domain=domain)
    if device_class:
        config["device_class"] = device_class
    return selector.EntitySelector(config)


# Grouped on screen, but saved flat: see HygieOptionsFlow.
SECTIONS = {
    "ai": {
        vol.Optional(CONF_AI_TASK_ENTITY): _entity("ai_task"),
        vol.Required(CONF_CATEGORIES, default=DEFAULT_CATEGORIES): _choices(list(CATEGORIES), "categories"),
        vol.Required(CONF_INSIGHTS, default=True): selector.BooleanSelector(),
    },
    "coach": {
        vol.Required(CONF_TONE, default=TONE_NEUTRAL): _one(TONES, "tone"),
        vol.Required(CONF_GOAL, default=GOAL_NONE): _one(GOALS, "goal"),
        vol.Optional(CONF_SPORTS, default=[]): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=list(SPORTS), multiple=True, custom_value=True, translation_key="sports",
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        ),
        vol.Optional(CONF_WEATHER): _entity("weather"),
    },
    "outing": {
        vol.Required(CONF_OUTING, default=False): selector.BooleanSelector(),
        vol.Required(CONF_OUTING_AI, default=False): selector.BooleanSelector(),
    },
    "schedule": {
        vol.Required(CONF_REPORTS, default=DEFAULT_REPORTS): _choices(REPORTS, "reports"),
        vol.Required(CONF_MORNING_MODE, default=MODE_FIXED): _one(MORNING_MODES, "morning_mode"),
        vol.Required(CONF_MORNING_TIME, default=DEFAULT_MORNING_TIME): selector.TimeSelector(),
        vol.Required(CONF_WAKE_DELAY, default=DEFAULT_WAKE_DELAY): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=0, max=60, step=5, unit_of_measurement="min", mode=selector.NumberSelectorMode.SLIDER
            )
        ),
        vol.Required(CONF_MIDDAY_TIME, default=DEFAULT_MIDDAY_TIME): selector.TimeSelector(),
        vol.Required(CONF_EVENING_TIME, default=DEFAULT_EVENING_TIME): selector.TimeSelector(),
    },
    "phone": {
        vol.Optional(CONF_NOTIFY_ENTITY): _entity("notify"),
        vol.Required(CONF_NOTIFY_REPORTS, default=NOTIFIED): _choices(NOTIFIED, "reports"),
        vol.Required(CONF_SYNC_NUDGE, default=False): selector.BooleanSelector(),
        vol.Optional(CONF_REMINDER_ENTITY): _entity("notify"),
        vol.Required(CONF_REMINDER_TIME, default=DEFAULT_REMINDER_TIME): selector.TimeSelector(),
    },
    "bedroom": {
        vol.Optional(CONF_BEDROOM_SENSOR): _entity("sensor", "temperature"),
        vol.Optional(CONF_BEDROOM_HUMIDITY): _entity("sensor", "humidity"),
    },
}
OPTIONS_SCHEMA = vol.Schema(
    {
        vol.Required(name): section(vol.Schema(fields), {"collapsed": name == "bedroom"})
        for name, fields in SECTIONS.items()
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
        errors, options = {}, dict(self.config_entry.options)
        # The sports seen in the sessions are ticked, except those removed earlier.
        seen = list(coordinator.sports) if (coordinator := getattr(self.config_entry, "runtime_data", None)) else []
        known, chosen = options.get(CONF_SPORTS_KNOWN, []), options.get(CONF_SPORTS, [])
        options[CONF_SPORTS] = chosen + [sport for sport in seen if sport not in chosen and sport not in known]
        if user_input is not None:
            options = {key: value for fields in user_input.values() for key, value in fields.items()}
            options[CONF_SPORTS] = clean(options.get(CONF_SPORTS, []))
            options[CONF_SPORTS_KNOWN] = list(dict.fromkeys([*known, *seen]))
            if not MIDDAY_RANGE[0] <= options[CONF_MIDDAY_TIME] <= MIDDAY_RANGE[1]:
                errors["base"] = "midday_range"
            elif not EVENING_RANGE[0] <= options[CONF_EVENING_TIME] <= EVENING_RANGE[1]:
                errors["base"] = "evening_range"
            elif options[CONF_SYNC_NUDGE] and not (
                options.get(CONF_NOTIFY_ENTITY) or options.get(CONF_REMINDER_ENTITY)
            ):
                errors["base"] = "no_phone"
            else:
                return self.async_create_entry(data=options)
        return self.async_show_form(
            step_id="init", errors=errors,
            data_schema=self.add_suggested_values_to_schema(OPTIONS_SCHEMA, dict.fromkeys(SECTIONS, options)),
        )

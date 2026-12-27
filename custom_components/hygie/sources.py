"""Find the health sensors other integrations already provide.

Hygie never talks to a watch vendor itself. Each adapter maps the entities of one
integration to Hygie's common keys, so adding a brand means adding an adapter.
"""

from __future__ import annotations

from collections.abc import Callable

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

GARMIN = "garmin_connect"
WITHINGS = "withings"


def _garmin_key(entry: er.RegistryEntry) -> str | None:
    """Garmin Connect translation keys are Hygie's common keys."""
    if entry.translation_key == "functional_threshold_power":
        # One entity per sport shares this translation key.
        sport = next((x for x in ("cycling", "running") if entry.unique_id.lower().endswith(x)), None)
        return f"ftp_{sport}" if sport else None
    return entry.translation_key


# Only what a watch does not measure. Steps, sleep, pulse and goals exist on both
# sides: the watch is worn all day, so Garmin always wins there.
_WITHINGS_KEYS = {
    "_weight_kg": "weight",
    "_fat_ratio_pct": "fat_ratio",
    "_muscle_mass_kg": "muscle_mass",
    "_bone_mass_kg": "bone_mass",
    "_fat_free_mass_kg": "fat_free_mass",
    "_pulse_wave_velocity": "pulse_wave_velocity",
    "_vascular_age": "vascular_age",
    "_systolic_blood_pressure_mmhg": "systolic_blood_pressure",
    "_diastolic_blood_pressure_mmhg": "diastolic_blood_pressure",
}


def _withings_key(entry: er.RegistryEntry) -> str | None:
    """Only take the scale's measurements."""
    return next(
        (key for end, key in _WITHINGS_KEYS.items() if entry.unique_id.endswith(end)), None
    )


ADAPTERS: dict[str, Callable[[er.RegistryEntry], str | None]] = {
    GARMIN: _garmin_key,
    WITHINGS: _withings_key,
}
_RENAMED = {
    "body_fat": "fat_ratio",
    "bp_systolic": "systolic_blood_pressure",
    "bp_diastolic": "diastolic_blood_pressure",
}


def find_sources(hass: HomeAssistant, devices: dict[str, str | None]) -> dict[str, str]:
    """Return {common key: entity_id}. Later platforms in `devices` take priority."""
    registry, device_registry = er.async_get(hass), dr.async_get(hass)
    found: dict[str, str] = {}
    for platform, device_id in devices.items():
        if not device_id:
            continue
        # One account can have several devices (person, scale, blood pressure monitor).
        # Any of them leads to the account, so picking "the wrong one" still works.
        if (device := device_registry.async_get(device_id)) is None:
            continue
        account = getattr(device, "config_entry_id", None) or next(iter(device.config_entries))
        for entry in er.async_entries_for_config_entry(registry, account):
            if entry.platform != platform or entry.domain != "sensor":
                continue
            if key := ADAPTERS[platform](entry):
                key = _RENAMED.get(key, key)
                if platform != GARMIN and not _has_value(hass, entry.entity_id):
                    continue
                found[key] = entry.entity_id
    return found


def _has_value(hass: HomeAssistant, entity_id: str) -> bool:
    state = hass.states.get(entity_id)
    return state is not None and state.state not in ("unknown", "unavailable", "")

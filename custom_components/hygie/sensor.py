"""Hygie sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass,
)
from homeassistant.const import UnitOfMass, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .analysis import LEVELS
from .const import VERSION
from .coordinator import HygieConfigEntry, HygieData
from .entity import HygieEntity


@dataclass(frozen=True, kw_only=True)
class HygieSensorDescription(SensorEntityDescription):
    """A number worked out from the sources."""

    value_fn: Callable[[HygieData], float | None]


NUMBERS = (
    HygieSensorDescription(
        key="sessions_7d", state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.day.sessions_7d,
    ),
    HygieSensorDescription(
        key="minutes_7d", device_class=SensorDeviceClass.DURATION, state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.MINUTES, value_fn=lambda d: d.day.minutes_7d,
    ),
    HygieSensorDescription(
        key="load_7d", state_class=SensorStateClass.MEASUREMENT, value_fn=lambda d: d.day.load_7d,
    ),
    HygieSensorDescription(
        key="days_since_session", state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.DAYS, value_fn=lambda d: d.day.days_since_session,
    ),
    HygieSensorDescription(
        key="weight_trend", state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfMass.KILOGRAMS, suggested_display_precision=1,
        value_fn=lambda d: d.weight_trend,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: HygieConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [FormSensor(coordinator, "form"), ReportSensor(coordinator, "report")]
        + [NumberSensor(coordinator, description) for description in NUMBERS]
    )


class FormSensor(HygieEntity, SensorEntity):
    """Suggested effort for the day. Also tells the card where the data is."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = list(LEVELS)
    _unrecorded_attributes = frozenset({"reasons", "sources", "training_load", "history", "events", "usual", "regularity", "bedroom", "battery", "stages", "outing", "version"})

    @property
    def native_value(self) -> str | None:
        return self.coordinator.data.day.level

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        return {
            "reasons": data.day.reasons, "sources": data.sources, "training_load": data.load,
            "history": data.history, "events": data.events, "usual": data.usual,
            "regularity": data.regularity, "bedroom": data.bedroom,
            "battery": data.battery, "stages": data.stages,
            "outing": data.outing and {**data.outing, "analysis": self.coordinator.outing_analysis}, "version": VERSION,
        }


class ReportSensor(HygieEntity, SensorEntity):
    """When the last AI report was written, with its text."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _unrecorded_attributes = frozenset({"text", "kind", "insights", "writing"})

    @property
    def native_value(self) -> datetime | None:
        report = self.coordinator.report
        return dt_util.parse_datetime(report["at"]) if report else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        report = self.coordinator.report or {}
        return {
            "text": report.get("text"), "kind": report.get("kind"), "insights": report.get("insights", {}),
            "writing": self.coordinator.generating,
        }


class NumberSensor(HygieEntity, SensorEntity):
    """One number."""

    entity_description: HygieSensorDescription

    def __init__(self, coordinator: Any, description: HygieSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | None:
        return self.entity_description.value_fn(self.coordinator.data)

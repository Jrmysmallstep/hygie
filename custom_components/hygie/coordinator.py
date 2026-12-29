"""Read the sources, analyse the day and ask for reports."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .analysis import Day, Session, analyse, parse_sessions, training_load
from .const import (
    CONF_AI_TASK_ENTITY, CONF_BEDROOM_HUMIDITY, CONF_BEDROOM_SENSOR, CONF_CATEGORIES, CONF_GARMIN_DEVICE, CONF_INSIGHTS, CONF_MORNING_TIME,
    CONF_NOTIFY_ENTITY, CONF_REMINDER_ENTITY, CONF_REMINDER_TIME, CONF_REPORTS, CONF_WITHINGS_DEVICE,
    DEFAULT_CATEGORIES, DEFAULT_MORNING_TIME, DEFAULT_REMINDER_TIME, DOMAIN, REPORT_ACTIVITY, REPORT_MANUAL, REPORT_MORNING,
    REPORT_WEEKLY, REPORTS,
)
from .history import (
    BEDROOM, DAY_VERSION, HISTORY_DAYS, USUAL, bedroom, compared_with_usual, missing_days, night_averages,
    has_event, parse_day, public_history, recent_events, regularity, trends, with_sessions,
)
from .report import build_data, build_instructions, build_structure, parse_answer
from .sources import GARMIN, WITHINGS, find_sources

_LOGGER = logging.getLogger(__name__)

type HygieConfigEntry = ConfigEntry[HygieCoordinator]

RETRY_DELAY = timedelta(minutes=30)
REMINDER_WINDOW = timedelta(hours=4)
_REMINDERS = {
    "fr": "Votre nuit n'est pas encore synchronisée : ouvrez Garmin Connect près de votre montre.",
    "en": "Last night has not synced yet: open Garmin Connect near your watch.",
}
AI_TIMEOUT = 90  # seconds; an AI service can leave a request unanswered for ever
MORNING_WINDOW = timedelta(hours=8)  # no morning report later than this
MORNING_PATIENCE = timedelta(hours=6)  # then write without the night (watch not worn)
WEEKLY_HOUR = 19
STALE_WEIGHT = timedelta(days=14)
DAY_PAUSE = 3  # seconds between two past days, to stay well under Garmin's limits
_MINUTES = {"s": 1 / 60, "min": 1, "h": 60, "d": 1440}


@dataclass(slots=True)
class HygieData:
    """Everything the entities show."""

    sources: dict[str, str] = field(default_factory=dict)
    day: Day = field(default_factory=Day)
    weight_trend: float | None = None
    load: dict[str, Any] = field(default_factory=dict)
    history: list[dict[str, Any]] = field(default_factory=list)
    events: list[dict[str, Any]] = field(default_factory=list)
    usual: dict[str, Any] = field(default_factory=dict)
    regularity: dict[str, Any] = field(default_factory=dict)
    bedroom: dict[str, Any] | None = None


class HygieCoordinator(DataUpdateCoordinator[HygieData]):
    """One person's health."""

    config_entry: HygieConfigEntry

    def __init__(self, hass: HomeAssistant, entry: HygieConfigEntry) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=entry.title,
            update_interval=timedelta(minutes=5), always_update=False,
        )
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}", private=True)
        self.memory: dict[str, Any] = {}
        self.generating = False
        self._values: dict[str, Any] = {}
        self._units: dict[str, str | None] = {}
        self._watched: frozenset[str] = frozenset()
        self._unwatch: Any = None
        self._trend: tuple[datetime, str, float | None] | None = None
        self._ai_retry_at: datetime | None = None
        self._reading_days = False
        self._days_retry_at: datetime | None = None
        self._room_read_at: datetime | None = None

    # --- lifecycle -------------------------------------------------------

    async def async_load(self) -> None:
        """Restore the AI switch, the last report and what was already handled."""
        self.memory = await self._store.async_load() or {}

    async def async_shutdown(self) -> None:
        if self._unwatch:
            self._unwatch()
            self._unwatch = None
        await super().async_shutdown()

    @callback
    def _save(self) -> None:
        self._store.async_delay_save(lambda: self.memory, 1)

    async def async_flush(self) -> None:
        """Write pending changes before the entry reloads."""
        await self._store.async_save(self.memory)

    async def async_remove_store(self) -> None:
        await self._store.async_remove()

    # --- reading ---------------------------------------------------------

    def _read(self, sources: dict[str, str]) -> None:
        self._values, self._units = {}, {}
        for key, entity_id in sources.items():
            state = self.hass.states.get(entity_id)
            if state is None or state.state in ("unknown", "unavailable", ""):
                continue
            value: Any = state.state
            unit = state.attributes.get("unit_of_measurement")
            try:
                number = float(value)
            except ValueError:
                pass
            else:
                if state.attributes.get("device_class") == "duration" and unit in _MINUTES:
                    number, unit = number * _MINUTES[unit], "min"
                value = round(number, 1)
            self._values[key], self._units[key] = value, unit
        self._drop_stale_weight(sources)

    def _drop_stale_weight(self, sources: dict[str, str]) -> None:
        """Garmin keeps the last weigh-in for ever; an old one is not today's weight."""
        state = self.hass.states.get(sources.get("weight", ""))
        measured = state and state.attributes.get("measurement_time")
        if isinstance(measured, str):
            measured = dt_util.parse_datetime(measured)
        if isinstance(measured, datetime) and dt_util.utcnow() - measured > STALE_WEIGHT:
            self._values.pop("weight", None)

    def _sessions(self, sources: dict[str, str]) -> list[Session] | None:
        state = self.hass.states.get(sources.get("last_activities", ""))
        if state is None or "last_activities" not in state.attributes:
            return None
        return parse_sessions(state.attributes["last_activities"], dt_util.get_default_time_zone())

    def _load(self, sources: dict[str, str]) -> dict[str, Any]:
        state = self.hass.states.get(sources.get("training_status", ""))
        return training_load(state.attributes) if state else {}

    async def _async_update_data(self) -> HygieData:
        conf = self.config_entry.data
        sources = find_sources(
            self.hass, {GARMIN: conf.get(CONF_GARMIN_DEVICE), WITHINGS: conf.get(CONF_WITHINGS_DEVICE)}
        )
        self._watch(frozenset(sources.values()))
        self._read(sources)
        day = analyse(self._values, self._sessions(sources), dt_util.now())
        data = HygieData(sources, day, await self._async_weight_trend(sources.get("weight")), self._load(sources))
        self._remember_today()
        await self._async_read_bedroom()
        self._fill_history(data)
        self._read_days(sources)
        self._remind(sources)
        self._schedule_reports(data)
        return data

    @callback
    def _watch(self, entity_ids: frozenset[str]) -> None:
        if entity_ids == self._watched:
            return
        if self._unwatch:
            self._unwatch()
        self._watched = entity_ids
        self._unwatch = (
            async_track_state_change_event(self.hass, entity_ids, self._source_changed) if entity_ids else None
        )

    @callback
    def _source_changed(self, event: Event) -> None:
        self.config_entry.async_create_task(self.hass, self.async_request_refresh())

    # --- past days -------------------------------------------------------

    @property
    def _days(self) -> dict[str, dict[str, Any]]:
        return self.memory.setdefault("days", {})

    def _fill_history(self, data: HygieData) -> None:
        """Everything worked out from the past days."""
        days, today = self._days, dt_util.now().date()
        data.history = public_history(days, today)
        data.events = with_sessions(recent_events(days, today), data.day.sessions, dt_util.now())
        data.usual = compared_with_usual(days, today)
        data.regularity = regularity(days, today, dt_util.get_default_time_zone())
        data.bedroom = self._bedroom()

    @property
    def _bedroom_sensors(self) -> dict[str, str]:
        """Only what the person chose: neither, one or both."""
        options = self.config_entry.options
        chosen = {
            "temperature": options.get(CONF_BEDROOM_SENSOR), "humidity": options.get(CONF_BEDROOM_HUMIDITY),
        }
        return {name: entity_id for name, entity_id in chosen.items() if entity_id}

    def _bedroom(self, *compared: str) -> dict[str, Any] | None:
        today = dt_util.now().date()
        compared = compared or ("sleep", "gain", "skin")
        return {name: bedroom(self._days, today, name, compared) for name in self._bedroom_sensors} or None

    async def _async_read_bedroom(self, force: bool = False) -> None:
        """Optional: bedroom readings of each night, from Home Assistant's own statistics."""
        sensors, now = self._bedroom_sensors, dt_util.utcnow()
        before = self.memory.get("bedroom_sensors", {})
        if before != sensors:
            self.memory["bedroom_sensors"] = sensors
            for name, (field_name, _) in BEDROOM.items():
                if before.get(name) != sensors.get(name):
                    for day in self._days.values():
                        day.pop(field_name, None)
            self._save()
            force = True
        if not sensors or "recorder" not in self.hass.config.components:
            return
        if not force and self._room_read_at and now - self._room_read_at < timedelta(hours=1):
            return
        self._room_read_at = now
        if not any(
            d.get("bed") and BEDROOM[name][0] not in d for d in self._days.values() for name in sensors
        ):
            return
        from homeassistant.components.recorder import get_instance  # noqa: PLC0415
        from homeassistant.components.recorder.statistics import (  # noqa: PLC0415
            statistics_during_period,
        )

        try:
            stats = await get_instance(self.hass).async_add_executor_job(
                statistics_during_period, self.hass, now - timedelta(days=2 * HISTORY_DAYS), None,
                set(sensors.values()), "hour", {"temperature": "°C"}, {"mean"},
            )
        except Exception:  # noqa: BLE001 - optional extra
            _LOGGER.debug("Bedroom history unavailable", exc_info=True)
            return
        for name, sensor in sensors.items():
            hours = [
                (dt_util.utc_from_timestamp(row["start"]), row["mean"])
                for row in stats.get(sensor, []) if row.get("mean") is not None
            ]
            field_name = BEDROOM[name][0]
            for key, value in night_averages(self._days, hours, field_name).items():
                self._days[key][field_name] = value
        self._save()

    @callback
    def _remember_today(self) -> None:
        """Keep what Garmin's daily summary lacks (score, HRV) or lists late (the night)."""
        now = dt_util.now()
        woke = dt_util.parse_datetime(str(self._values.get("wake_time", "")))
        if woke is None or dt_util.as_local(woke).date() != now.date():
            return
        found = {
            name: round(value)
            for key, name in (("sleep_score", "sleep_score"), ("hrv_last_night_avg", "hrv"))
            if isinstance(value := self._values.get(key), int | float)
        }
        day = self._days.setdefault(now.date().isoformat(), {})
        slept = dt_util.parse_datetime(str(self._values.get("bedtime", "")))
        if slept and timedelta(0) < woke - slept < timedelta(hours=20) and not has_event(day, "sleep"):
            found |= {
                "bed": dt_util.as_utc(slept).isoformat(), "wake": dt_util.as_utc(woke).isoformat(),
                "sleep": round((woke - slept).total_seconds() / 60),
            }
            if isinstance(gain := self._values.get("sleep_body_battery_change"), int | float):
                found["gain"] = round(gain)
            if day.get("wake") != found["wake"]:
                day.pop("read", None)  # the watch has just synced: read today's summary again now
        # Garmin gives the skin temperature for last night only: keep each one.
        if isinstance(skin := self._values.get("skin_temp_change"), int | float):
            fahrenheit = self._units.get("skin_temp_change") == "°F"
            found["skin"] = round(skin / 1.8 if fahrenheit else skin, 1)
        nap = self._values.get("nap_time")
        if isinstance(nap, int | float) and nap > 0 and not has_event(day, "nap"):
            found["nap"] = round(nap)
            if day.get("nap") != found["nap"]:
                day.pop("read", None)
        if any(day.get(key) != value for key, value in found.items()):
            day.update(found)
            self._save()

    @callback
    def _read_days(self, sources: dict[str, str]) -> None:
        """Fill in missing days in the background, gently."""
        now = dt_util.now()
        entity_id = sources.get("total_steps") or sources.get("body_battery_most_recent")
        if (
            self._reading_days or entity_id is None
            or (self._days_retry_at and now < self._days_retry_at)
            or not self.hass.services.has_service(GARMIN, "get_day_summary")
            or not (wanted := missing_days(self._days, now.date(), now))
        ):
            return
        self._reading_days = True
        self.config_entry.async_create_background_task(
            self.hass, self._async_read_days(entity_id, wanted), "hygie past days"
        )

    async def _async_read_days(self, entity_id: str, wanted: list[Any]) -> None:
        try:
            for index, day in enumerate(wanted):
                if index:
                    await asyncio.sleep(DAY_PAUSE)
                answer = await self.hass.services.async_call(
                    GARMIN, "get_day_summary", {"date": day.isoformat(), "entity_id": entity_id},
                    blocking=True, return_response=True,
                )
                kept = self._days.setdefault(day.isoformat(), {})
                kept.update(parse_day(answer), read=dt_util.now().isoformat(), v=DAY_VERSION)
        except Exception as err:  # noqa: BLE001 - graphs can wait
            self._days_retry_at = dt_util.now() + timedelta(hours=1)
            _LOGGER.info("Past days are not available yet, trying again in an hour: %s", err)
        else:
            self._days_retry_at = None
        finally:
            self._reading_days = False
            oldest = (dt_util.now().date() - timedelta(days=2 * HISTORY_DAYS)).isoformat()
            for key in [key for key in self._days if key < oldest]:
                del self._days[key]
            self._save()
        if self.data:
            await self._async_read_bedroom(force=True)
            self._fill_history(self.data)
            self.async_update_listeners()

    async def _async_weight_trend(self, entity_id: str | None) -> float | None:
        """Change between the first and the last weigh-in of the past 30 days."""
        if entity_id is None or "weight" not in self._values or "recorder" not in self.hass.config.components:
            return None
        now = dt_util.utcnow()
        if self._trend and self._trend[1] == entity_id and now - self._trend[0] < timedelta(hours=1):
            return self._trend[2]
        from homeassistant.components.recorder import get_instance  # noqa: PLC0415
        from homeassistant.components.recorder.statistics import (  # noqa: PLC0415
            statistics_during_period,
        )

        try:
            stats = await get_instance(self.hass).async_add_executor_job(
                statistics_during_period, self.hass, now - timedelta(days=30), None,
                {entity_id}, "day", {"mass": "kg"}, {"mean"},
            )
        except Exception:  # noqa: BLE001 - a trend is a bonus, never a reason to fail
            _LOGGER.debug("Weight history unavailable", exc_info=True)
            return None
        rows = [row for row in stats.get(entity_id, []) if row.get("mean") is not None]
        # Two days of history say nothing about a month.
        enough = rows and rows[-1]["start"] - rows[0]["start"] >= 7 * 86400
        trend = round(rows[-1]["mean"] - rows[0]["mean"], 1) if enough else None
        self._trend = (now, entity_id, trend)
        return trend

    # --- AI --------------------------------------------------------------

    @property
    def ai_enabled(self) -> bool:
        return bool(self.memory.get("ai_enabled", False))

    @callback
    def set_ai_enabled(self, enabled: bool) -> None:
        self.memory["ai_enabled"] = enabled
        self._save()
        self.async_update_listeners()

    @property
    def report(self) -> dict[str, Any] | None:
        return self.memory.get("report")

    def _last_activity(self, sources: dict[str, str]) -> tuple[Any, datetime | None]:
        """Return the id and start of the latest session."""
        state = self.hass.states.get(sources.get("last_activity", ""))
        if state is None:
            return None, None
        parsed = parse_sessions([state.attributes], dt_util.get_default_time_zone())
        return state.attributes.get("activityId"), parsed[0].start if parsed else None

    @callback
    def _schedule_reports(self, data: HygieData) -> None:
        """Start at most one due report."""
        now = dt_util.now()
        wanted = self.config_entry.options.get(CONF_REPORTS, REPORTS)

        activity, started = self._last_activity(data.sources)
        new_activity = False
        if activity is not None and activity != self.memory.get("activity"):
            recent = started is not None and now - started < timedelta(hours=24)
            new_activity = "activity" in self.memory and recent
            if not new_activity or not self.ai_enabled or REPORT_ACTIVITY not in wanted:
                self.memory["activity"] = activity
                self._save()
                new_activity = False

        if not self.ai_enabled or self.generating or data.day.level is None:
            return
        if self._ai_retry_at and now < self._ai_retry_at:
            return

        if new_activity:
            # The session list updates a moment after the latest session; wait for it.
            if not data.day.sessions or data.day.sessions[0].start < started:
                return
            self._start(REPORT_ACTIVITY, {"activity": activity}, data)
        elif REPORT_MORNING in wanted and self._morning_due(now):
            self._start(REPORT_MORNING, {"morning": now.date().isoformat()}, data)
        elif REPORT_WEEKLY in wanted and now.weekday() == 6 and now.hour >= WEEKLY_HOUR:
            if self.memory.get("weekly") != now.date().isoformat():
                self._start(REPORT_WEEKLY, {"weekly": now.date().isoformat()}, data)

    def _night_synced(self, now: datetime) -> bool:
        woke = dt_util.parse_datetime(str(self._values.get("wake_time", "")))
        return woke is not None and dt_util.as_local(woke).date() == now.date()

    @callback
    def _remind(self, sources: dict[str, str]) -> None:
        """Optional: say once a day that last night is still on the watch."""
        options, now = self.config_entry.options, dt_util.now()
        today = now.date()
        if (
            not (entity_id := options.get(CONF_REMINDER_ENTITY)) or "wake_time" not in sources
            or self.memory.get("reminded") == today.isoformat() or self._night_synced(now)
        ):
            return
        wanted = time.fromisoformat(options.get(CONF_REMINDER_TIME, DEFAULT_REMINDER_TIME))
        start = now.replace(hour=wanted.hour, minute=wanted.minute, second=0, microsecond=0)
        # Quiet when the watch was not worn on the last two nights either.
        worn = any(self._days.get((today - timedelta(days=b)).isoformat(), {}).get("bed") for b in (1, 2))
        if not worn or not start <= now <= start + REMINDER_WINDOW:
            return
        self.memory["reminded"] = today.isoformat()
        self._save()
        text = _REMINDERS["fr" if self.hass.config.language.startswith("fr") else "en"]
        self.config_entry.async_create_background_task(
            self.hass, self._async_send(entity_id, text), "hygie sync reminder"
        )

    def _morning_due(self, now: datetime) -> bool:
        if self.memory.get("morning") == now.date().isoformat():
            return False
        wanted = time.fromisoformat(self.config_entry.options.get(CONF_MORNING_TIME, DEFAULT_MORNING_TIME))
        start = now.replace(hour=wanted.hour, minute=wanted.minute, second=0, microsecond=0)
        if not start <= now <= start + MORNING_WINDOW:
            return False
        return self._night_synced(now) or now >= start + MORNING_PATIENCE

    @callback
    def _start(self, kind: str, done: dict[str, Any], data: HygieData) -> None:
        # The task runs at once, before this refresh has filled self.data: hand the readings over.
        self.generating = True
        self.async_update_listeners()
        self.config_entry.async_create_background_task(
            self.hass, self._async_automatic(kind, done, data), f"hygie report {kind}"
        )

    async def _async_automatic(self, kind: str, done: dict[str, Any], data: HygieData) -> None:
        try:
            await self._async_generate(kind, data)
        except HomeAssistantError as err:
            self._ai_retry_at = dt_util.now() + RETRY_DELAY
            _LOGGER.warning("The %s report could not be written, retrying later: %s", kind, err)
        else:
            self._ai_retry_at = None
            self.memory.update(done)
            self._save()
        finally:
            self.generating = False
            self.async_update_listeners()

    async def async_generate_now(self) -> None:
        """Write a report on demand."""
        if not self.ai_enabled:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="ai_disabled")
        if self.generating:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="already_running")
        if self.data.day.level is None:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_data")
        self.generating = True
        self.async_update_listeners()
        try:
            await self._async_generate(REPORT_MANUAL, self.data)
        finally:
            self.generating = False
            self.async_update_listeners()

    async def _async_generate(self, kind: str, data: HygieData) -> None:
        options = self.config_entry.options
        now = dt_util.now()
        sources = data.sources
        self._read(sources)
        day = analyse(self._values, self._sessions(sources), now)
        payload = build_data(
            self._values, self._units, day, options.get(CONF_CATEGORIES, DEFAULT_CATEGORIES),
            data.weight_trend, self._load(sources), now,
        )
        allowed = set(options.get(CONF_CATEGORIES, DEFAULT_CATEGORIES))
        extras = {
            "trends": trends(self._days, now.date(), allowed),
            "compared_with_usual_range": {
                key: found
                for key, found in compared_with_usual(self._days, now.date()).items()
                if USUAL[key][0] in allowed
            },
            "sleep_regularity_minutes": "sleep" in allowed
            and regularity(self._days, now.date(), dt_util.get_default_time_zone()),
            "bedroom_and_sleep": "bedroom" in allowed and self._bedroom("sleep", "gain"),
        }
        if "sleep" in allowed and (score := self.hass.states.get(sources.get("sleep_score", ""))):
            # The number of restless moments means little: use Garmin's rating.
            extras["night_calm_rated_by_garmin"] = score.attributes.get("restlessness_qualifier")
        payload |= {key: value for key, value in extras.items() if value}
        insights = options.get(CONF_INSIGHTS, True)
        call: dict[str, Any] = {
            "task_name": f"Hygie {kind}",
            "instructions": build_instructions(
                kind, payload, self.hass.config.language, insights
            ),
        }
        if insights:
            call["structure"] = build_structure(payload)
        if entity_id := options.get(CONF_AI_TASK_ENTITY):
            call["entity_id"] = entity_id
        try:
            async with asyncio.timeout(AI_TIMEOUT):
                answer = await self.hass.services.async_call(
                    "ai_task", "generate_data", call, blocking=True, return_response=True
                )
        except TimeoutError as err:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="ai_timeout") from err
        except HomeAssistantError as err:
            if "entity_id" not in call and "preferred entity" in str(err):
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="no_model"
                ) from err
            raise
        except Exception as err:
            raise HomeAssistantError(f"AI error: {err}") from err
        text, sentences = parse_answer((answer or {}).get("data"))
        if not text:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="empty_answer")
        self.memory["report"] = {
            "text": text, "kind": kind, "at": dt_util.utcnow().isoformat(), "insights": sentences,
        }
        self._save()
        self.async_update_listeners()
        await self._async_notify(text)

    async def _async_notify(self, text: str) -> None:
        if entity_id := self.config_entry.options.get(CONF_NOTIFY_ENTITY):
            await self._async_send(entity_id, text)

    async def _async_send(self, entity_id: str, text: str) -> None:
        try:
            await self.hass.services.async_call(
                "notify", "send_message", {"entity_id": entity_id, "message": text}, blocking=True
            )
        except Exception as err:  # noqa: BLE001 - never a reason to stop
            _LOGGER.warning("The message could not be sent to %s: %s", entity_id, err)

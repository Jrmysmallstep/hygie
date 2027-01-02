"""Read the sources, analyse the day and ask for reports."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util, slugify

from .analysis import Day, Session, allowed_reasons, analyse, parse_sessions, training_load
from .const import (
    CATEGORIES, CONF_AI_TASK_ENTITY, CONF_BEDROOM_HUMIDITY, CONF_BEDROOM_SENSOR, CONF_CATEGORIES, CONF_EVENING_TIME,
    CONF_GARMIN_DEVICE, CONF_GOAL, CONF_INSIGHTS, CONF_MIDDAY_TIME, CONF_MORNING_MODE, CONF_MORNING_TIME, CONF_NOTIFY_ENTITY,
    CONF_NOTIFY_REPORTS, CONF_OUTING, CONF_OUTING_AI, CONF_REMINDER_ENTITY, CONF_REMINDER_TIME, CONF_REPORTS, CONF_SPORTS,
    CONF_SPORTS_KNOWN, CONF_SYNC_NUDGE, CONF_TONE, CONF_WAKE_DELAY, CONF_WEATHER, CONF_WITHINGS_DEVICE, DEFAULT_CATEGORIES, DEFAULT_EVENING_TIME, DEFAULT_MIDDAY_TIME, DEFAULT_MORNING_TIME,
    DEFAULT_REMINDER_TIME, DEFAULT_REPORTS, DEFAULT_WAKE_DELAY, DOMAIN, GOAL_NONE, MODE_WAKE, NOTIFIED, REPORT_ACTIVITY,
    REPORT_EVENING, REPORT_MANUAL, REPORT_MIDDAY, REPORT_MORNING, REPORT_OUTING, REPORT_WEEKLY, TONE_COACH, TONE_NEUTRAL,
)
from .history import (
    BEDROOM, DAY_VERSION, HISTORY_DAYS, USUAL, add_battery, announced_night, bedroom, compared_with_usual, find_night,
    has_event, merge_day, missing_days, night_averages, night_minutes, parse_day, parse_stages, public_history,
    recent_events, records, regularity, set_night, settle_sleep, time_slept, trends, with_sessions,
)
from .outing import describe, for_ai, latest, parse_outings, remember, route_of
from .report import build_data, build_instructions, build_structure, forecast, parse_answer, parse_outing
from .sources import GARMIN, WITHINGS, find_sources
from .sports import favourites, seen_sports

_LOGGER = logging.getLogger(__name__)

type HygieConfigEntry = ConfigEntry[HygieCoordinator]

RETRY_DELAY = timedelta(minutes=30)
REMINDER_WINDOW = timedelta(hours=4)
_REMINDERS = {
    "fr": {
        "night": "Votre nuit n'est pas encore synchronisée : ouvrez Garmin Connect près de votre montre.",
        REPORT_MIDDAY: "Votre rapport de midi attend des données récentes : ouvrez Garmin Connect près de votre montre.",
        REPORT_EVENING: "Votre rapport du soir attend des données récentes : ouvrez Garmin Connect près de votre montre.",
    },
    "en": {
        "night": "Last night has not synced yet: open Garmin Connect near your watch.",
        REPORT_MIDDAY: "Your midday report is waiting for recent data: open Garmin Connect near your watch.",
        REPORT_EVENING: "Your evening report is waiting for recent data: open Garmin Connect near your watch.",
    },
}
# What a tap on the reminder opens, by phone.
_GARMIN_APP = {
    "android": {"clickAction": "app://com.garmin.android.apps.connectmobile"}, "ios": {"url": "gcm-ciq://"},
}
WEATHER_HOURLY = 2  # WeatherEntityFeature.FORECAST_HOURLY
WEATHER_TIMEOUT = 15
AI_TIMEOUT = 90  # seconds; an AI service can leave a request unanswered for ever
MORNING_WINDOW = timedelta(hours=8)  # no morning report later than this
MORNING_PATIENCE = timedelta(hours=6)  # then write without the night (watch not worn)
WEEKLY_HOUR = 19
FRESH = timedelta(hours=1)  # the midday and evening reports never use older readings
WAITS = {REPORT_MIDDAY: timedelta(hours=1), REPORT_EVENING: timedelta(hours=2)}  # for a sync, then give up
AFTER_MORNING = timedelta(hours=3)  # no midday report this soon after the morning one
SHORTEST_NIGHT = timedelta(hours=2)
AWAKE_STEPS = 500  # more than anyone walks in their sleep
STALE_WEIGHT = timedelta(days=14)
DAY_PAUSE = 3  # seconds between two past days, to stay well under Garmin's limits
SENSOR_DAYS = 15  # how far back Home Assistant may still remember the sleep sensors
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
    battery: list[list[int]] = field(default_factory=list)
    stages: list[list[Any]] = field(default_factory=list)
    outing: dict[str, Any] | None = None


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
        self._reading_night = False
        self._night_retry_at: datetime | None = None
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
        # Garmin's "sleep duration" starts at midnight: only the total holds the whole night.
        slept = self._values.get("total_sleep_duration") or sum(
            value for key in ("deep_sleep", "light_sleep", "rem_sleep")
            if isinstance(value := self._values.get(key), int | float)
        )
        self._values.pop("sleep_duration", None)
        if isinstance(slept, int | float) and slept > 0:
            self._values["sleep_duration"], self._units["sleep_duration"] = slept, "min"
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
        self._remember_sports(day)
        self._remember_outings(sources)
        self._read_battery(sources)
        self._read_night(sources)
        await self._async_read_bedroom()
        self._fill_history(data)
        self._read_days(sources)
        self._remind(sources)
        self._schedule_reports(data)
        return data

    def _remember_sports(self, day: Day) -> None:
        known = self.memory.get("sports", {})
        if (seen := seen_sports(known, day.sessions, dt_util.get_default_time_zone())) != known:
            self.memory["sports"] = seen
            self._save()

    def _remember_outings(self, sources: dict[str, str]) -> None:
        """Keep each outing, for the comparisons. The route is kept only if the person wants to see it."""
        tz, known = dt_util.get_default_time_zone(), self.memory.get("outings", {})
        states = {key: self.hass.states.get(sources.get(key, "")) for key in ("last_activities", "last_activity", "last_activity_route")}
        listed = states["last_activities"].attributes.get("last_activities") if states["last_activities"] else None
        activity = dict(states["last_activity"].attributes) if states["last_activity"] else {}
        found = parse_outings([*(listed if isinstance(listed, list) else []), activity], tz)
        if (outings := remember(known, found, dt_util.now().date())) != known:
            self.memory["outings"] = outings
            self._save()
        if not self.config_entry.options.get(CONF_OUTING):
            if {"route", "outing_ai"} & self.memory.keys():
                self.memory.pop("route", None)
                self.memory.pop("outing_ai", None)
                self._save()
            return
        # Garmin gives the route of the very latest activity only: keep it while indoor sessions follow.
        ident = str(activity.get("activityId"))
        if ident in outings and (state := states["last_activity_route"]):
            line = route_of(activity, state.attributes.get("polyline"))
            if line and self.memory.get("route") != (route := {"id": ident, "line": line}):
                self.memory["route"] = route
                self._save()

    def _outing(self, sources: dict[str, str]) -> dict[str, Any] | None:
        outings = self.memory.get("outings", {})
        if not self.config_entry.options.get(CONF_OUTING) or not (shown := describe(outings)):
            return None
        route = self.memory.get("route", {})
        shown["route"] = route.get("line") if route.get("id") == latest(outings) else []
        shown["route_possible"] = "last_activity_route" in sources
        return shown

    @property
    def outing_analysis(self) -> str | None:
        """What the AI wrote about the outing on screen."""
        written = self.memory.get("outing_ai", {})
        return written.get("text") if self._comments_outings and written.get("id") == latest(self.memory.get("outings", {})) else None

    @property
    def _comments_outings(self) -> bool:
        options = self.config_entry.options
        return bool(
            self.ai_enabled and options.get(CONF_OUTING) and options.get(CONF_OUTING_AI)
            and "training" in options.get(CONF_CATEGORIES, DEFAULT_CATEGORIES)
        )

    @property
    def sports(self) -> dict[str, str]:
        """Every sport practised so far, with its latest day."""
        return self.memory.get("sports", {})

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
        data.battery = self.memory.get("battery", [])
        data.stages = self.memory.get("stages", {}).get("list", [])
        data.outing = self._outing(data.sources)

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
        if (woke := self._woke(now)) is None:
            return
        found = {
            name: round(value)
            for key, name in (("sleep_score", "sleep_score"), ("hrv_last_night_avg", "hrv"))
            if isinstance(value := self._values.get(key), int | float)
        }
        day = self._days.setdefault(now.date().isoformat(), {})
        slept = dt_util.parse_datetime(str(self._values.get("bedtime", "")))
        length = (woke - slept).total_seconds() / 60 if slept else 0
        # A doze announced later in the day never replaces the night.
        if 0 < length < 20 * 60 and length >= night_minutes(day) / 2 and not has_event(day, "sleep"):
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
        before = dict(day)
        day.update(found)
        if slept and (minutes := self._values.get("sleep_duration")):
            heard = {**day, "slept": [dt_util.as_utc(slept).isoformat(), minutes]}
            settle_sleep(heard)
            if heard.get("sleep") == round(minutes):
                day |= {"sleep": heard["sleep"], "slept": heard["slept"]}
        if day != before:
            self._save()

    @callback
    def _read_battery(self, sources: dict[str, str]) -> None:
        """Garmin Connect 3.3 gives every sample of the day, not only the latest level."""
        state = self.hass.states.get(sources.get("body_battery_most_recent", ""))
        if state is None or not state.attributes.get("timeline"):
            return
        known = self.memory.get("battery", [])
        battery = add_battery(known, state.attributes["timeline"], dt_util.utcnow())
        if battery != known:
            self.memory["battery"] = battery
            self._save()

    @staticmethod
    def _garmin_entity(sources: dict[str, str]) -> str | None:
        return sources.get("total_steps") or sources.get("body_battery_most_recent")

    async def _async_sleep_data(self, entity_id: str, day: str) -> Any:
        return await self.hass.services.async_call(
            GARMIN, "get_sleep_data", {"date": day, "entity_id": entity_id}, blocking=True, return_response=True
        )

    @callback
    def _read_night(self, sources: dict[str, str]) -> None:
        """Ask once for the sleep stages of the latest night (Garmin Connect 3.3)."""
        now, entity_id = dt_util.now(), self._garmin_entity(sources)
        today = now.date().isoformat()
        known = self._days.get(today, {})
        night = [known.get("bed"), known.get("wake")]
        if (
            self._reading_night or entity_id is None or None in night
            or self.memory.get("stages", {}).get("night") == night
            or (self._night_retry_at and now < self._night_retry_at)
            or not self.hass.services.has_service(GARMIN, "get_sleep_data")
        ):
            return
        self._reading_night = True
        self.config_entry.async_create_background_task(
            self.hass, self._async_read_night(entity_id, today, night), "hygie sleep stages"
        )

    async def _async_read_night(self, entity_id: str, day: str, night: list[Any]) -> None:
        stages: list[list[Any]] = []
        try:
            stages = parse_stages(await self._async_sleep_data(entity_id, day))
        except Exception as err:  # noqa: BLE001 - the totals are still shown
            _LOGGER.info("Sleep stages are not available yet, trying again in an hour: %s", err)
        finally:
            self._reading_night = False
        if not stages:
            self._night_retry_at = dt_util.now() + timedelta(hours=1)
            return
        self._night_retry_at = None
        self.memory["stages"] = {"night": night, "list": stages}
        self._save()
        if self.data:
            self._fill_history(self.data)
            self.async_update_listeners()

    @callback
    def _read_days(self, sources: dict[str, str]) -> None:
        """Fill in missing days in the background, gently."""
        now = dt_util.now()
        entity_id = self._garmin_entity(sources)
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
                merge_day(kept, parse_day(answer))
                kept.update(read=dt_util.now().isoformat(), v=DAY_VERSION)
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
            await self._async_restore_nights(self.data.sources)
            await self._async_read_bedroom(force=True)
            self._fill_history(self.data)
            self.async_update_listeners()

    async def _async_restore_nights(self, sources: dict[str, str]) -> None:
        """Find lost bed and wake times again, and the time really slept.

        Garmin gives them since 3.3; before that, the sleep sensors said the times once.
        """
        today, tz = dt_util.now().date(), dt_util.get_default_time_zone()
        by_date = self.hass.services.has_service(GARMIN, "get_sleep_data")
        level = 3 if by_date else 1
        lost = [
            day for back in range(1, HISTORY_DAYS if by_date else SENSOR_DAYS)
            if (known := self._days.get((day := today - timedelta(days=back)).isoformat()))
            and (known.get("asleep") if "bed" not in known else by_date and "slept" not in known)
            and known.get("asked", 0) < level
        ]
        if not lost:
            return

        def keep(day: date, night: tuple[datetime, datetime] | None) -> None:
            if night:
                set_night(self._days[day.isoformat()], *night)

        answered = [] if by_date else lost
        if by_date and (entity_id := self._garmin_entity(sources)):
            try:
                for index, day in enumerate(lost):
                    if index:
                        await asyncio.sleep(DAY_PAUSE)
                    answer, known = await self._async_sleep_data(entity_id, day.isoformat()), self._days[day.isoformat()]
                    beds, wakes = announced_night(answer)
                    if "bed" not in known:
                        keep(day, find_night(beds, wakes, day, known["asleep"], tz))
                    if beds and (minutes := time_slept(parse_stages(answer))):
                        known["slept"] = [dt_util.as_utc(beds[0]).isoformat(), minutes]
                        settle_sleep(known)
                    answered.append(day)
            except Exception as err:  # noqa: BLE001 - asked again with the next reading
                _LOGGER.info("Past nights are not available yet: %s", err)
        if missing := [
            day for day in lost if "bed" not in self._days[day.isoformat()] and (today - day).days < SENSOR_DAYS
        ]:
            if (times := await self._async_announced_times(sources, min(missing))) is None:
                answered = answered if by_date else []
            else:
                for day in missing:
                    keep(day, find_night(*times, day, self._days[day.isoformat()]["asleep"], tz))
        for day in answered:
            self._days[day.isoformat()]["asked"] = level
        self._save()

    async def _async_announced_times(self, sources: dict[str, str], first: date) -> list[list[datetime]] | None:
        """Every bed and wake time the sleep sensors have shown since a day."""
        sensors = [sources.get("bedtime"), sources.get("wake_time")]
        if None in sensors or "recorder" not in self.hass.config.components:
            return None
        from homeassistant.components.recorder import get_instance  # noqa: PLC0415
        from homeassistant.components.recorder.history import (  # noqa: PLC0415
            state_changes_during_period,
        )

        start = dt_util.as_utc(dt_util.start_of_local_day(first))
        times: list[list[datetime]] = []
        try:
            for sensor in sensors:
                states = await get_instance(self.hass).async_add_executor_job(
                    state_changes_during_period, self.hass, start, None, sensor, True
                )
                times.append([at for s in states.get(sensor, []) if (at := dt_util.parse_datetime(s.state)) and at.tzinfo])
        except Exception:  # noqa: BLE001 - optional extra
            _LOGGER.debug("Sleep history unavailable", exc_info=True)
            return None
        return times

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
        wanted = self.config_entry.options.get(CONF_REPORTS, DEFAULT_REPORTS)

        activity, started = self._last_activity(data.sources)
        new_activity = False
        report = REPORT_ACTIVITY in wanted
        comment = self._comments_outings and str(activity) == latest(self.memory.get("outings", {}))
        if activity is not None and activity != self.memory.get("activity"):
            recent = started is not None and now - started < timedelta(hours=24)
            new_activity = "activity" in self.memory and recent
            if not new_activity or not self.ai_enabled or not (report or comment):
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
            self._start(REPORT_ACTIVITY if report else REPORT_OUTING, {"activity": activity}, data)
        elif REPORT_MORNING in wanted and self._morning_due(now):
            self._start(REPORT_MORNING, {"morning": now.date().isoformat(), "morning_at": now.isoformat()}, data)
        elif REPORT_MIDDAY in wanted and self._midday_due(now, data.sources):
            self._start(REPORT_MIDDAY, {"midday": now.date().isoformat()}, data)
        elif REPORT_WEEKLY in wanted and now.weekday() == 6:  # on Sunday, it takes the place of the evening report
            if self._weekly_due(now, REPORT_EVENING in wanted, data.sources):
                self._start(REPORT_WEEKLY, {"weekly": now.date().isoformat()}, data)
        elif REPORT_EVENING in wanted and self._waited_due(REPORT_EVENING, now, data.sources):
            self._start(REPORT_EVENING, {"evening": now.date().isoformat()}, data)

    def _woke(self, now: datetime) -> datetime | None:
        """When the person got up today. Garmin sometimes announces a wake-up that is still to come."""
        woke = dt_util.parse_datetime(str(self._values.get("wake_time", "")))
        if woke is None or woke > now or dt_util.as_local(woke).date() != now.date():
            return None
        return dt_util.as_local(woke)

    def _night_synced(self, now: datetime) -> bool:
        return self._woke(now) is not None

    def _synced_at(self, sources: dict[str, str]) -> datetime | None:
        """When the watch last sent its readings."""
        if "last_synced" in sources:
            return dt_util.parse_datetime(str(self._values.get("last_synced", "")))
        states = [self.hass.states.get(sources.get(key, "")) for key in ("total_steps", "body_battery_most_recent")]
        return max((state.last_changed for state in states if state), default=None)

    def _fresh(self, now: datetime, sources: dict[str, str]) -> bool:
        synced = self._synced_at(sources)
        return synced is not None and now - synced < FRESH

    def _at(self, now: datetime, option: str, default: str) -> datetime:
        wanted = time.fromisoformat(self.config_entry.options.get(option, default))
        return now.replace(hour=wanted.hour, minute=wanted.minute, second=0, microsecond=0)

    def _waited_due(self, kind: str, now: datetime, sources: dict[str, str]) -> bool:
        """At its time, with readings less than an hour old. Otherwise wait for a sync, then give up."""
        if self.memory.get(kind) == now.date().isoformat():
            return False
        start = (
            self._at(now, CONF_MIDDAY_TIME, DEFAULT_MIDDAY_TIME) if kind == REPORT_MIDDAY
            else self._at(now, CONF_EVENING_TIME, DEFAULT_EVENING_TIME)
        )
        if not start <= now <= start + WAITS[kind]:
            return False
        if self._fresh(now, sources):
            return True
        self._nudge(kind, now)
        return False

    def _midday_due(self, now: datetime, sources: dict[str, str]) -> bool:
        """Never while the person sleeps in, nor right after the morning report."""
        woke = self._woke(now)
        steps = self._values.get("total_steps")
        up = woke or "wake_time" not in sources or (isinstance(steps, int | float) and steps >= AWAKE_STEPS)
        if not up or (self._after_waking and woke and now < woke + self._wake_delay
                      and self.memory.get("morning") != now.date().isoformat()):
            return False
        sent = dt_util.parse_datetime(str(self.memory.get("morning_at", "")))
        start = self._at(now, CONF_MIDDAY_TIME, DEFAULT_MIDDAY_TIME)
        if sent and start - sent < AFTER_MORNING:
            return False
        return self._waited_due(REPORT_MIDDAY, now, sources)

    def _weekly_due(self, now: datetime, evening: bool, sources: dict[str, str]) -> bool:
        if self.memory.get("weekly") == now.date().isoformat():
            return False
        if not evening:
            return now.hour >= WEEKLY_HOUR
        # Same time as the evening report, but it only comes once a week: never give it up.
        start = self._at(now, CONF_EVENING_TIME, DEFAULT_EVENING_TIME)
        last = min(start + WAITS[REPORT_EVENING], now.replace(hour=23, minute=30, second=0, microsecond=0))
        return now >= start and (now >= last or self._fresh(now, sources))

    @callback
    def _nudge(self, kind: str, now: datetime) -> None:
        """Optional: ask for a sync, once, when a report waits for it."""
        options, today = self.config_entry.options, now.date().isoformat()
        phone = options.get(CONF_NOTIFY_ENTITY) or options.get(CONF_REMINDER_ENTITY)
        if not phone or not options.get(CONF_SYNC_NUDGE) or self.memory.get(f"{kind}_nudged") == today:
            return
        self.memory[f"{kind}_nudged"] = today
        self._save()
        self._ask_for_sync(phone, kind)

    @callback
    def _ask_for_sync(self, entity_id: str, reason: str) -> None:
        text = _REMINDERS["fr" if self.hass.config.language.startswith("fr") else "en"][reason]
        self.config_entry.async_create_background_task(
            self.hass, self._async_send(entity_id, text, open_garmin=True), "hygie sync reminder"
        )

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
        self._ask_for_sync(entity_id, "night")

    @property
    def _after_waking(self) -> bool:
        return self.config_entry.options.get(CONF_MORNING_MODE) == MODE_WAKE

    @property
    def _wake_delay(self) -> timedelta:
        return timedelta(minutes=self.config_entry.options.get(CONF_WAKE_DELAY, DEFAULT_WAKE_DELAY))

    def _morning_due(self, now: datetime) -> bool:
        if self.memory.get("morning") == now.date().isoformat():
            return False
        if self._after_waking:
            if (woke := self._woke(now)) is None:
                return False
            slept = dt_util.parse_datetime(str(self._values.get("bedtime", "")))
            if slept and timedelta(0) < woke - slept < SHORTEST_NIGHT:
                return False
            return woke + self._wake_delay <= now <= woke + MORNING_WINDOW
        start = self._at(now, CONF_MORNING_TIME, DEFAULT_MORNING_TIME)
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
        tone, goal = options.get(CONF_TONE, TONE_NEUTRAL), options.get(CONF_GOAL, GOAL_NONE)
        advice: dict[str, Any] = {
            "why_this_effort": allowed_reasons(day.reasons, allowed),
            "goal": goal != GOAL_NONE and goal,
            "favourite_sports": favourites(
                options.get(CONF_SPORTS), options.get(CONF_SPORTS_KNOWN, []), self.sports, now.date(),
                "training" in allowed,
            ),
            "weather": (entity_id := options.get(CONF_WEATHER)) and await self._async_weather(entity_id, kind, now),
        }
        if tone == TONE_COACH:
            if kind in (REPORT_MORNING, REPORT_MANUAL):
                advice["records_in_days"] = records(self._days, now.date(), allowed)
            # Only to avoid starting the same way, and only if it held nothing that is no longer allowed.
            if (last := self.memory.get("report")) and set(last.get("from") or CATEGORIES) <= allowed:
                advice["previous_opening"] = last["text"][:120]
        payload |= {key: value for key, value in advice.items() if value}
        outings = self.memory.get("outings", {})
        # In the same call as the report. The button also catches up with an outing that has no comment yet.
        commented = (
            latest(outings) if self._comments_outings and (
                kind in (REPORT_ACTIVITY, REPORT_OUTING) or (kind == REPORT_MANUAL and self.outing_analysis is None)
            ) else None
        )
        if kind == REPORT_ACTIVITY and str(self._last_activity(sources)[0]) != commented:
            commented = None
        if commented:
            payload["outing"] = for_ai(outings, dt_util.get_default_time_zone())
        insights = options.get(CONF_INSIGHTS, True) and kind != REPORT_OUTING
        call: dict[str, Any] = {
            "task_name": f"Hygie {kind}",
            "instructions": build_instructions(
                kind, payload, self.hass.config.language, insights, tone
            ),
        }
        if insights or (commented and kind != REPORT_OUTING):
            call["structure"] = build_structure(payload, insights)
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
        written = (answer or {}).get("data")
        text, sentences = parse_answer(written)
        if not text:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="empty_answer")
        if commented and (comment := text if kind == REPORT_OUTING else parse_outing(written)):
            self.memory["outing_ai"] = {"id": commented, "text": comment}
        if kind == REPORT_OUTING:
            self._save()
            self.async_update_listeners()
            return
        self.memory["report"] = {
            "text": text, "kind": kind, "at": dt_util.utcnow().isoformat(), "insights": sentences,
            "from": sorted(allowed),
        }
        self._save()
        self.async_update_listeners()
        if (entity_id := options.get(CONF_NOTIFY_ENTITY)) and kind in options.get(CONF_NOTIFY_REPORTS, NOTIFIED):
            await self._async_send(entity_id, text)

    async def _async_weather(self, entity_id: str, kind: str, now: datetime) -> dict[str, Any] | None:
        """The forecast that matters for this report. The name of the place never goes in."""
        state = self.hass.states.get(entity_id)
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return None
        hourly = state.attributes.get("supported_features", 0) & WEATHER_HOURLY and kind != REPORT_WEEKLY
        try:
            async with asyncio.timeout(WEATHER_TIMEOUT):
                answer = await self.hass.services.async_call(
                    "weather", "get_forecasts", {"entity_id": entity_id, "type": "hourly" if hourly else "daily"},
                    blocking=True, return_response=True,
                )
            found = forecast(
                (answer or {}).get(entity_id, {}).get("forecast"), state.attributes, now,
                hourly=bool(hourly), days=7 if kind == REPORT_WEEKLY else 2,
            )
        except Exception:  # noqa: BLE001 - a report without the weather is still a report
            _LOGGER.debug("Weather unavailable", exc_info=True)
            return None
        sun = self.hass.states.get("sun.sun")
        if found and sun and (sets := dt_util.parse_datetime(str(sun.attributes.get("next_setting")))):
            # To the nearest half hour: enough to plan, too vague to tell where the person lives.
            at = dt_util.as_local(sets) + timedelta(minutes=15)
            found["dark_from_about"] = at.replace(minute=at.minute // 30 * 30).strftime("%H:%M")
        return found

    def _phone(self, entity_id: str) -> tuple[str, dict[str, str]] | None:
        """The phone's own notify action, the only one that accepts a link, and the link to Garmin Connect."""
        registered = er.async_get(self.hass).async_get(entity_id)
        if registered is None or registered.platform != "mobile_app" or not registered.config_entry_id:
            return None
        entry = self.hass.config_entries.async_get_entry(registered.config_entry_id)
        action = slugify(f"mobile_app_{entry.data.get('device_name')}") if entry else ""
        link = _GARMIN_APP.get(str(entry.data.get("os_name")).lower()) if entry else None
        return (action, link) if link and self.hass.services.has_service("notify", action) else None

    async def _async_send(self, entity_id: str, text: str, open_garmin: bool = False) -> None:
        action, data = "send_message", {"entity_id": entity_id, "message": text}
        if open_garmin and (phone := self._phone(entity_id)):
            action, data = phone[0], {"message": text, "data": {**phone[1], "tag": "hygie-sync"}}
        try:
            await self.hass.services.async_call("notify", action, data, blocking=True)
        except Exception as err:  # noqa: BLE001 - never a reason to stop
            _LOGGER.warning("The message could not be sent to %s: %s", entity_id, err)

"""Hygie inside Home Assistant."""

import re
from datetime import timedelta
from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import SupportsResponse
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.hygie.const import DOMAIN

SECRET = "Ville Secrète"


@pytest.fixture(autouse=True)
def _web():
    """The card needs the web server, which these tests do not start."""
    with patch("custom_components.hygie.async_setup", return_value=True), patch(
        "homeassistant.setup._async_process_dependencies", return_value=[]
    ):
        yield


def activity(ident, hours, **extra):
    return {"activityId": ident, "activityName": f"{SECRET} VTT", "locationName": SECRET, "startLatitude": 48.123,
            "activityType": "mountain_biking", "startTime": (dt_util.utcnow() - timedelta(hours=hours)).isoformat(),
            "movingDuration": 5400, "distance": 25000, "averageHR": 150, "activityTrainingLoad": 120, **extra}


@pytest.fixture
async def person(hass):
    """A watch and a scale."""
    registry, devices, ids = er.async_get(hass), dr.async_get(hass), {}
    for platform, sensors in {
        "garmin_connect": {"training_readiness": 80, "sleep_score": 82, "body_battery_most_recent": 55,
                           "total_steps": 4000,
                           "recovery_time": (1.5, {"device_class": "duration", "unit_of_measurement": "h"}),
                           "weight": (70, {"measurement_time": "2020-01-01T00:00:00+00:00"}),
                           "last_activity": ("x", activity(1, 60)),
                           "last_activities": (1, {"last_activities": [activity(1, 60)]})},
        "withings": {"u_weight_kg": 71.2, "u_fat_ratio_pct": 18},
    }.items():
        entry = MockConfigEntry(domain=platform)
        entry.add_to_hass(hass)
        device = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={(platform, "1")})
        ids[platform] = device.id
        for key, value in sensors.items():
            value, attributes = value if isinstance(value, tuple) else (value, {})
            reg = registry.async_get_or_create("sensor", platform, key, suggested_object_id=f"{platform}_{key}",
                config_entry=entry, device_id=device.id, translation_key=key if platform != "withings" else None)
            hass.states.async_set(reg.entity_id, value, attributes)
    return ids


async def setup(hass, ids, **options):
    entry = MockConfigEntry(domain=DOMAIN, title="Alex", options=options,
        data={"garmin_device": ids["garmin_connect"], "withings_device": ids["withings"]})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    return entry


@pytest.fixture
def ai(hass):
    calls = []

    async def generate(call):
        calls.append(call.data)
        if hass.data.get("ai_fails"):
            raise HomeAssistantError("quota")
        if "structure" in call.data:
            return {"data": {"report": "Bonne nuit, séance modérée possible.", "sleep": "Nuit réparatrice.", "x": "non"}}
        return {"data": "Bonne nuit, séance modérée possible."}

    hass.services.async_register("ai_task", "generate_data", generate, supports_response=SupportsResponse.ONLY)
    return calls


async def test_sources_and_scale_priority(hass, person):
    entry = await setup(hass, person)
    form = hass.states.get("sensor.hygie_alex_form_of_the_day")
    assert form.state == "sustained"
    assert form.attributes["sources"]["weight"] == "sensor.withings_u_weight_kg"
    assert entry.runtime_data._values["recovery_time"] == 90
    assert hass.states.get("switch.hygie_alex_ai_analysis").state == "off"
    hass.states.async_set("sensor.garmin_connect_training_readiness", 30)
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=15))
    await hass.async_block_till_done()
    assert hass.states.get("sensor.hygie_alex_form_of_the_day").state == "light"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_stale_garmin_weight_is_ignored(hass, person):
    entry = await setup(hass, {**person, "withings": None})
    assert "weight" not in entry.runtime_data._values


async def test_ai_off_sends_nothing(hass, person, ai):
    entry = await setup(hass, person, morning_time="00:00:00")
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call("button", "press", {"entity_id": "button.hygie_alex_write_a_report"}, blocking=True)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert ai == []


async def test_manual_report_is_private_and_saved(hass, person, ai):
    entry = await setup(hass, person, reports=[], ai_task_entity="ai_task.test")
    entry.runtime_data.set_ai_enabled(True)
    await hass.services.async_call("button", "press", {"entity_id": "button.hygie_alex_write_a_report"}, blocking=True)
    prompt = ai[0]["instructions"]
    assert ai[0]["entity_id"] == "ai_task.test"
    assert SECRET not in prompt and "48.123" not in prompt and "Alex" not in prompt
    assert "71.2" not in prompt and "mountain_biking" in prompt
    assert "séance modérée" in hass.states.get("sensor.hygie_alex_ai_report").attributes["text"]
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert entry.runtime_data.ai_enabled and entry.runtime_data.report["kind"] == "manual"


async def test_report_after_a_new_session_only_once(hass, person, ai):
    entry = await setup(hass, person, reports=["activity"])
    entry.runtime_data.set_ai_enabled(True)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert ai == []
    hass.states.async_set("sensor.garmin_connect_last_activity", "x", activity(2, 2))
    hass.states.async_set("sensor.garmin_connect_last_activities", 2, {"last_activities": [activity(2, 2), activity(1, 60)]})
    hass.data["ai_fails"] = True
    for expected in (1, 1):  # a failure waits before trying again
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
        assert len(ai) == expected
    hass.data["ai_fails"] = False
    entry.runtime_data._ai_retry_at = None
    for _ in range(2):
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
    assert len(ai) == 2
    assert entry.runtime_data.report["kind"] == "activity"


async def test_morning_waits_for_the_night(hass, person, ai, freezer):
    await hass.config.async_set_time_zone("Europe/Paris")
    freezer.move_to("2026-05-12 05:30:00+00:00")
    entry = await setup(hass, person, reports=["morning"], morning_time="08:00:00")
    coordinator = entry.runtime_data
    coordinator.set_ai_enabled(True)
    for moment, count in (("06:10", 0), ("10:30", 0), ("12:05", 1), ("12:30", 1)):
        freezer.move_to(f"2026-05-12 {moment}:00+00:00")
        await coordinator.async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
        assert len(ai) == count, moment


async def test_config_flow(hass, person):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"name": "Alex"})
    assert result["errors"] == {"base": "no_source"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Alex", "garmin_device": person["garmin_connect"]})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    options = await hass.config_entries.options.async_init(result["result"].entry_id)
    done = await hass.config_entries.options.async_configure(options["flow_id"],
        {"ai": {"categories": ["sleep"]}, "schedule": {"reports": ["weekly"], "morning_time": "07:30:00"},
         "phone": {}, "bedroom": {}, "coach": {}, "outing": {}})
    assert done["type"] is FlowResultType.CREATE_ENTRY
    assert done["data"]["reports"] == ["weekly"] and done["data"]["morning_time"] == "07:30:00"
    assert done["data"]["morning_mode"] == "fixed" and done["data"]["wake_delay"] == 15


async def test_any_device_of_the_account_works(hass, person):
    """Withings lists the scale next to the person; both must lead to the weight."""
    devices = dr.async_get(hass)
    account = hass.config_entries.async_entries("withings")[0].entry_id
    scale = devices.async_get_or_create(config_entry_id=account, identifiers={("withings", "scale")})
    entry = await setup(hass, {**person, "withings": scale.id})
    assert entry.runtime_data.data.sources["weight"] == "sensor.withings_u_weight_kg"


async def test_missing_model_is_explained(hass, person):
    async def generate(call):
        raise HomeAssistantError("No entity_id provided and no preferred entity set")

    hass.services.async_register("ai_task", "generate_data", generate, supports_response=SupportsResponse.ONLY)
    entry = await setup(hass, person, reports=[])
    entry.runtime_data.set_ai_enabled(True)
    with pytest.raises(ServiceValidationError) as error:
        await entry.runtime_data.async_generate_now()
    assert error.value.translation_key == "no_model"


def test_durations_are_readable():
    from custom_components.hygie.report import _readable

    assert _readable(552.0, "min") == "9 h 12"
    assert _readable(45.0, "min") == "45 min"
    assert _readable("balanced", None) == "balanced"


async def test_insights_follow_allowed_data(hass, person, ai):
    entry = await setup(hass, person, reports=[])
    entry.runtime_data.set_ai_enabled(True)
    await entry.runtime_data.async_generate_now()
    assert "sleep" in ai[0]["structure"] and "body" not in ai[0]["structure"]
    state = hass.states.get("sensor.hygie_alex_ai_report")
    assert state.attributes["insights"] == {"sleep": "Nuit réparatrice."}


async def test_insights_can_be_turned_off(hass, person, ai):
    entry = await setup(hass, person, reports=[], insights=False)
    entry.runtime_data.set_ai_enabled(True)
    await entry.runtime_data.async_generate_now()
    assert "structure" not in ai[0]
    assert entry.runtime_data.report["text"].startswith("Bonne nuit")


def test_garmin_load_is_read_defensively():
    from custom_components.hygie.analysis import training_load

    assert training_load({}) == {} == training_load({"mostRecentTrainingStatus": None})
    assert training_load({
        "mostRecentTrainingStatus": {"latestTrainingStatusData": {"1": {"acuteTrainingLoadDTO": {
            "dailyTrainingLoadAcute": 100, "minTrainingLoadChronic": 80.4, "maxTrainingLoadChronic": 150}}}},
        "mostRecentTrainingLoadBalance": {"metricsTrainingLoadBalanceDTOMap": {"1": {
            "trainingBalanceFeedbackPhrase": "AEROBIC_LOW_SHORTAGE"}}},
    }) == {"acute": 100, "range_low": 80, "range_high": 150, "focus": "aerobic_low_shortage"}


def test_cycling_power_is_not_mixed_with_other_sports():
    from types import SimpleNamespace

    from custom_components.hygie.sources import _garmin_key

    def key(sport):
        return _garmin_key(SimpleNamespace(translation_key="functional_threshold_power", unique_id=f"abc_ftp_{sport}"))

    assert (key("cycling"), key("running"), key("cross_country_skiing")) == ("ftp_cycling", "ftp_running", None)


def summary(day, **extra):
    return {"raw": {"totalSteps": 9000, "dailyStepGoal": 8000, "restingHeartRate": 55, "averageStressLevel": 30,
        "moderateIntensityMinutes": 10, "vigorousIntensityMinutes": 20, "bodyBatteryActivityEventList": [
            {"eventType": "SLEEP", "eventStartTimeGmt": f"{day}T00:30:00.0", "durationInMilliseconds": 25200000,
             "bodyBatteryImpact": 40, "activityName": SECRET}, {"eventType": "?"}, None], **extra}}


async def test_past_days_are_read_once(hass, person, ai):
    asked = []

    async def day_summary(call):
        asked.append(call.data["date"])
        return summary(call.data["date"])

    hass.services.async_register("garmin_connect", "get_day_summary", day_summary, supports_response=SupportsResponse.ONLY)
    with patch("custom_components.hygie.coordinator.DAY_PAUSE", 0):
        entry = await setup(hass, person, reports=[])
        assert len(asked) == len(set(asked)) == 28
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
        assert len(asked) == 28
    attributes = hass.states.get("sensor.hygie_alex_form_of_the_day").attributes
    assert len(attributes["history"]) == 28
    assert attributes["history"][-2]["sleep"] == 420 and attributes["history"][-2]["intensity"] == 50
    assert attributes["events"][-1]["impact"] == 40 and SECRET not in str(attributes["events"])
    entry.runtime_data.set_ai_enabled(True)
    await entry.runtime_data.async_generate_now()
    assert "previous_3_weeks_average" in ai[0]["instructions"]


async def test_past_days_failure_waits(hass, person):
    asked = []

    async def day_summary(call):
        asked.append(1)
        raise HomeAssistantError("429")

    hass.services.async_register("garmin_connect", "get_day_summary", day_summary, supports_response=SupportsResponse.ONLY)
    entry = await setup(hass, person)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(asked) == 1 and hass.states.get("sensor.hygie_alex_form_of_the_day").state == "sustained"


def test_empty_day():
    from custom_components.hygie.history import parse_day

    assert parse_day(None) == {} == parse_day({"raw": None})
    assert parse_day({"raw": {"totalSteps": None}}) == {"events": []}


async def test_garmin_alone_provides_a_recent_weight(hass, person, ai):
    hass.states.async_set("sensor.garmin_connect_weight", 70.4, {
        "unit_of_measurement": "kg", "measurement_time": dt_util.utcnow().isoformat()})
    entry = await setup(hass, {**person, "withings": None}, reports=[], categories=["body"])
    assert entry.runtime_data.data.sources["weight"] == "sensor.garmin_connect_weight"
    entry.runtime_data.set_ai_enabled(True)
    await entry.runtime_data.async_generate_now()
    assert "70.4 kg" in ai[0]["instructions"]


async def test_garmin_weight_is_kept_until_the_scale_has_one(hass, person):
    hass.states.async_set("sensor.withings_u_weight_kg", "unknown")
    entry = await setup(hass, person)
    assert entry.runtime_data.data.sources["weight"] == "sensor.garmin_connect_weight"
    hass.states.async_set("sensor.withings_u_weight_kg", 71.2)
    await entry.runtime_data.async_refresh()
    assert entry.runtime_data.data.sources["weight"] == "sensor.withings_u_weight_kg"


def nights(count, room=None, **fixed):
    from datetime import date

    first, days = date(2026, 5, 31), {}
    for b in range(count):
        day = first - timedelta(days=b)
        days[day.isoformat()] = {"rhr": 55 + b % 2, "sleep": 440 + b % 3 * 10, "gain": 50 + b % 3, "stress": 30 + b % 2,
            "bed": f"{day - timedelta(days=1)}T{'21:30' if b % 2 else '22:30'}:00+00:00", "wake": f"{day}T05:30:00+00:00",
            **({"room": room(b)} if room else {}), **fixed}
    return first, days


def test_compared_with_usual():
    from custom_components.hygie.history import compared_with_usual

    today, days = nights(28)
    assert {x["status"] for x in compared_with_usual(days, today).values()} == {"usual"}
    days[today.isoformat()]["rhr"] = 66
    assert compared_with_usual(days, today)["rhr"]["status"] == "high"
    assert compared_with_usual(dict(list(days.items())[:10]), today) == {}


def test_regularity_across_midnight():
    from zoneinfo import ZoneInfo

    from custom_components.hygie.history import regularity

    today, days = nights(7)
    found = regularity(days, today, ZoneInfo("Europe/Paris"))
    assert found["bed"] == "00:04" and 25 <= found["bed_varies_by"] <= 35 and found["wake_varies_by"] == 0


def test_bedroom_needs_enough_nights_and_a_real_gap():
    from custom_components.hygie.history import bedroom

    today, days = nights(10, lambda b: 17 + b % 4)
    assert "low" not in bedroom(days, today)
    today, days = nights(28, lambda b: 20.1)
    assert "low" not in bedroom(days, today)
    today, days = nights(28, lambda b: 17 + b % 4)
    assert "clear" not in bedroom(days, today)
    for day in days.values():
        day["gain"] += 12 if day["room"] < 19 else 0
    found = bedroom(days, today)
    assert found["clear"] == ["gain"] and found["low"]["gain"] > found["high"]["gain"]


def test_night_temperature_only_counts_the_night():
    from datetime import datetime

    from custom_components.hygie.history import night_averages

    _, days = nights(1)
    start = datetime.fromisoformat("2026-05-30T12:00:00+00:00")
    hours = [(start + timedelta(hours=h), 18.0 if 10 <= h <= 16 else 25.0) for h in range(24)]
    assert night_averages(days, hours, "room") == {"2026-05-31": 18.0}


async def test_bedroom_is_optional(hass, person, ai):
    entry = await setup(hass, person, reports=[], categories=["sleep", "bedroom"])
    assert hass.states.get("sensor.hygie_alex_form_of_the_day").attributes["bedroom"] is None
    entry.runtime_data.set_ai_enabled(True)
    await entry.runtime_data.async_generate_now()
    assert "bedroom_and_sleep" not in ai[0]["instructions"]


async def test_changing_the_bedroom_sensor_forgets_old_temperatures(hass, person):
    entry = await setup(hass, person, bedroom_sensor="sensor.room")
    coordinator = entry.runtime_data
    coordinator._days["2026-05-31"] = {"room": 18.0, "humid": 50}
    coordinator.memory["bedroom_sensors"] = {"temperature": "sensor.other"}
    await coordinator.async_refresh()
    assert "room" not in coordinator._days["2026-05-31"]
    assert coordinator.data.bedroom == {"temperature": {"nights": 0}}


async def test_humidity_works_without_temperature(hass, person):
    entry = await setup(hass, person, bedroom_humidity="sensor.humidity")
    assert entry.runtime_data.data.bedroom == {"humidity": {"nights": 0}}


def test_humidity_comparison():
    from custom_components.hygie.history import bedroom

    today, days = nights(28)
    for index, day in enumerate(days.values()):
        day["humid"] = 40 + index % 4 * 5
        day["sleep"] += 45 if day["humid"] < 50 else 0
    found = bedroom(days, today, "humidity")
    assert found["clear"] == ["sleep"] and found["low"]["average"] < found["high"]["average"]


async def test_last_night_shows_before_garmin_lists_it(hass, person, freezer):
    """The watch syncs in the morning: the timeline must not wait for the next summary."""
    await hass.config.async_set_time_zone("Europe/Paris")
    freezer.move_to("2026-05-12 05:00:00+00:00")
    asked = []

    async def day_summary(call):
        asked.append(day := call.data["date"])
        return summary(day, bodyBatteryActivityEventList=[]) if day == "2026-05-12" else summary(day)

    hass.services.async_register("garmin_connect", "get_day_summary", day_summary, supports_response=SupportsResponse.ONLY)
    with patch("custom_components.hygie.coordinator.DAY_PAUSE", 0):
        entry = await setup(hass, person, reports=[])
        registry, garmin = er.async_get(hass), hass.config_entries.async_entries("garmin_connect")[0]
        asked.clear()
        freezer.move_to("2026-05-12 05:10:00+00:00")
        for key, value in {"bedtime": "2026-05-11T22:44:00+00:00", "wake_time": "2026-05-12T05:01:00+00:00",
                           "sleep_body_battery_change": 53}.items():
            reg = registry.async_get_or_create("sensor", "garmin_connect", key, config_entry=garmin,
                device_id=person["garmin_connect"], translation_key=key)
            hass.states.async_set(reg.entity_id, value)
        for _ in range(2):
            await entry.runtime_data.async_refresh()
            await hass.async_block_till_done(wait_background_tasks=True)
    assert asked == ["2026-05-12"]  # read again once, not at each refresh
    assert entry.runtime_data.data.events[-1] == {
        "type": "sleep", "start": "2026-05-11T22:44:00+00:00", "minutes": 377, "impact": 53,
    }
    assert entry.runtime_data.data.history[-1]["sleep"] == 377


def test_garmin_night_replaces_the_sensors():
    from datetime import date

    from custom_components.hygie.history import recent_events

    night = {"type": "sleep", "start": "2026-05-11T22:40:00+00:00", "minutes": 380}
    day = {"bed": "2026-05-11T22:44:00+00:00", "wake": "2026-05-12T05:01:00+00:00", "events": [night]}
    assert recent_events({"2026-05-12": day}, date(2026, 5, 12)) == [night]


async def test_late_riser_gets_the_report_on_waking(hass, person, ai, freezer):
    await hass.config.async_set_time_zone("Europe/Paris")
    freezer.move_to("2026-05-12 05:30:00+00:00")
    entry = await setup(hass, person, reports=["morning"], morning_time="08:00:00")
    entry.runtime_data.set_ai_enabled(True)
    freezer.move_to("2026-05-12 08:45:00+00:00")
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert not ai
    garmin = hass.config_entries.async_entries("garmin_connect")[0]
    reg = er.async_get(hass).async_get_or_create("sensor", "garmin_connect", "wake_time", config_entry=garmin,
        device_id=person["garmin_connect"], translation_key="wake_time")
    hass.states.async_set(reg.entity_id, "2026-05-12T08:40:00+00:00")
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(ai) == 1


def test_bedroom_with_similar_nights_concludes_nothing():
    from custom_components.hygie.history import bedroom

    today, days = nights(28, lambda b: 19 if b == 3 else 20 + b % 2 * 0.5)
    for day in days.values():
        day["gain"] += 12 if day["room"] < 20.2 else 0
    found = bedroom(days, today)
    assert found["alike"] and "clear" not in found


async def test_silent_ai_does_not_block_the_next_report(hass, person):
    import asyncio

    writing = []

    async def generate(call):
        writing.append(hass.states.get("sensor.hygie_alex_ai_report").attributes["writing"])
        await asyncio.sleep(30)

    hass.services.async_register("ai_task", "generate_data", generate, supports_response=SupportsResponse.ONLY)
    entry = await setup(hass, person, reports=[])
    entry.runtime_data.set_ai_enabled(True)
    with patch("custom_components.hygie.coordinator.AI_TIMEOUT", 0.05):
        for _ in range(2):
            with pytest.raises(HomeAssistantError) as error:
                await entry.runtime_data.async_generate_now()
            assert error.value.translation_key == "ai_timeout"
    assert writing == [True, True]
    assert hass.states.get("sensor.hygie_alex_ai_report").attributes["writing"] is False


async def test_skin_and_nap_are_kept(hass, person, ai, freezer):
    await hass.config.async_set_time_zone("Europe/Paris")
    freezer.move_to("2026-05-12 14:00:00+00:00")
    registry, garmin = er.async_get(hass), hass.config_entries.async_entries("garmin_connect")[0]
    for key, value, unit in (("wake_time", "2026-05-12T05:01:00+00:00", None), ("nap_time", 35, "min"),
                             ("skin_temp_change", 0.9, "°F"),
                             ("sleep_restless_moments", 40, None), ("hrv_last_night_5min_high", 60, "ms")):
        reg = registry.async_get_or_create("sensor", "garmin_connect", key, config_entry=garmin,
            device_id=person["garmin_connect"], translation_key=key)
        hass.states.async_set(reg.entity_id, value, {"unit_of_measurement": unit})
    hass.states.async_set("sensor.garmin_connect_sleep_score", 82, {"restlessness_qualifier": "excellent"})
    entry = await setup(hass, person, reports=[], categories=["sleep", "bedroom"])
    today = entry.runtime_data.data.history[-1]
    assert (today["nap"], today["skin"]) == (35, 0.5)
    entry.runtime_data.set_ai_enabled(True)
    await entry.runtime_data.async_generate_now()
    assert '"night_calm_rated_by_garmin": "excellent"' in ai[0]["instructions"]
    assert "hrv_last_night_5min_high" not in ai[0]["instructions"]  # recovery is not ticked
    assert "nap_time" in ai[0]["instructions"] and '"skin' not in ai[0]["instructions"]


def test_naps_and_skin_in_the_past():
    from custom_components.hygie.history import bedroom, parse_day

    nap = {"eventType": "NAP", "eventStartTimeGmt": "2026-05-11T12:00:00.0", "durationInMilliseconds": 1800000}
    assert parse_day({"raw": {"bodyBatteryActivityEventList": [nap, nap]}})["nap"] == 60
    today, days = nights(28, lambda b: 17 + b % 4)
    for day in days.values():
        day["skin"] = 0.4 if day["room"] >= 19 else -0.2
    found = bedroom(days, today)
    assert (found["low"]["skin"], found["high"]["skin"]) == (-0.2, 0.4)
    assert "skin" not in bedroom(days, today, compared=("sleep", "gain"))["low"]


async def test_sync_reminder_once_and_only_if_worn(hass, person, freezer):
    await hass.config.async_set_time_zone("Europe/Paris")
    freezer.move_to("2026-05-12 07:00:00+00:00")
    registry, garmin = er.async_get(hass), hass.config_entries.async_entries("garmin_connect")[0]
    reg = registry.async_get_or_create("sensor", "garmin_connect", "wake_time", config_entry=garmin,
        device_id=person["garmin_connect"], translation_key="wake_time")
    hass.states.async_set(reg.entity_id, "2026-05-11T05:00:00+00:00")
    sent = []

    async def send(call):
        sent.append(call.data["entity_id"])

    hass.services.async_register("notify", "send_message", send)
    entry = await setup(hass, person, reports=[], reminder_entity="notify.phone", reminder_time="10:00:00")
    coordinator = entry.runtime_data

    async def at(moment):
        freezer.move_to(f"2026-05-{moment}:00+00:00")
        await coordinator.async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
        return len(sent)

    assert await at("12 08:05") == 0  # not worn lately
    coordinator._days["2026-05-11"] = {"bed": "x"}
    assert [await at(m) for m in ("12 07:55", "12 08:05", "12 09:00")] == [0, 1, 1]
    hass.states.async_set(reg.entity_id, "2026-05-13T05:00:00+00:00")
    assert await at("13 08:05") == 1  # the night is there


def test_intensity_and_sedentary_time_are_kept():
    from custom_components.hygie.history import parse_day, trends

    day = parse_day(summary("2026-05-11", sedentarySeconds=32220))
    assert (day["intensity"], day["vigorous"], day["sedentary_minutes"]) == (50, 20, 537)
    today, days = nights(28)
    for d in days.values():
        d["sedentary_minutes"] = 540
    assert trends(days, today, {"activity"})["sedentary_minutes"]["last_7_days_average"] == 540


def test_regularity_for_shift_workers():
    """Reported by a tester: waking at 11:50 and 12:10 averaged to midnight."""
    from datetime import UTC, date, datetime, timedelta

    from custom_components.hygie.history import regularity

    today = date(2026, 5, 28)

    def week(wakes):
        days = {}
        for back, (hour, minute) in enumerate(wakes):
            day = today - timedelta(days=back)
            wake = datetime(day.year, day.month, day.day, hour, minute, tzinfo=UTC)
            days[day.isoformat()] = {"wake": wake.isoformat(), "bed": (wake - timedelta(hours=7)).isoformat()}
        return regularity(days, today, UTC)

    noon = week([(11, 50), (12, 10)] * 3)
    assert (noon["wake"], noon["wake_varies_by"], noon["bed"]) == ("12:00", 10, "05:00")
    midnight = week([(23, 50), (0, 10)] * 3)
    assert (midnight["wake"], midnight["wake_varies_by"]) == ("00:00", 10)
    assert week([(7, 0), (19, 0)] * 3) == {}  # opposite hours have no meaningful average


@pytest.mark.parametrize("restart", [False, True])
async def test_report_due_during_setup_has_todays_readings(hass, person, ai, freezer, restart):
    """A report started by the very first refresh must not be written from nothing."""
    await hass.config.async_set_time_zone("Europe/Paris")
    freezer.move_to("2026-05-12 05:00:00+00:00")
    entry = await setup(hass, person, reports=["morning"], morning_time="08:00:00")
    entry.runtime_data.set_ai_enabled(True)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert ai == []
    freezer.move_to("2026-05-12 12:05:00+00:00")
    if restart:
        assert await hass.config_entries.async_unload(entry.entry_id)
        assert await hass.config_entries.async_setup(entry.entry_id)
    else:
        assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(ai) == 1
    form = hass.states.get("sensor.hygie_alex_form_of_the_day").state
    prompt = ai[0]["instructions"]
    assert '"training_readiness"' in prompt and '"sleep_score"' in prompt
    assert re.search(rf'"suggested_effort": ?"{form}"', prompt)
    assert entry.runtime_data._values["training_readiness"] == 80
    assert entry.runtime_data.memory["morning"] == "2026-05-12"


async def test_options_are_checked_and_keep_saved_values(hass, person):
    entry = await setup(hass, person, reports=["evening"], notify_entity="notify.phone")

    async def save(**schedule):
        flow = await hass.config_entries.options.async_init(entry.entry_id)
        fields = flow["data_schema"].schema["schedule"].schema.schema
        assert next(k for k in fields if k == "reports").description == {"suggested_value": ["evening"]}
        return await hass.config_entries.options.async_configure(flow["flow_id"], {
            "ai": {}, "schedule": {"reports": ["evening"], **schedule},
            "phone": {"sync_nudge": schedule.get("midday_time") is None}, "bedroom": {}, "coach": {}, "outing": {}})

    assert (await save(midday_time="10:59:00"))["errors"] == {"base": "midday_range"}
    assert (await save(midday_time="12:30:00", evening_time="22:30:00"))["errors"] == {"base": "evening_range"}
    assert (await save())["errors"] == {"base": "no_phone"}
    assert (await save(midday_time="11:00:00", evening_time="22:00:00"))["type"] is FlowResultType.CREATE_ENTRY
    assert "notify_entity" not in entry.options


@pytest.fixture
async def clock(hass, person, ai, freezer):
    """A watch that syncs, and a day that goes by. Times are local (Paris, UTC+2)."""
    await hass.config.async_set_time_zone("Europe/Paris")
    freezer.move_to("2026-05-12 00:00:00+00:00")
    registry, garmin = er.async_get(hass), hass.config_entries.async_entries("garmin_connect")[0]
    ids = {}
    for key in ("wake_time", "bedtime", "last_synced"):
        ids[key] = registry.async_get_or_create("sensor", "garmin_connect", key, config_entry=garmin,
            device_id=person["garmin_connect"], translation_key=key).entity_id
        hass.states.async_set(ids[key], "unknown")
    hass.states.async_set("sensor.garmin_connect_total_steps", 0)

    class Clock:
        day = 12
        entry = None
        seen = 0

        def stamp(self, moment):
            day, moment = moment.split(" ") if " " in moment else (self.day, moment)
            return f"2026-05-{int(day):02d}T{moment}:00+02:00"

        async def start(self, **options):
            self.entry = await setup(hass, person, **options)
            self.entry.runtime_data.set_ai_enabled(True)

        def sync(self, moment, wake=None, bed=None, steps=None):
            freezer.move_to(self.stamp(moment))
            hass.states.async_set(ids["last_synced"], self.stamp(moment))
            if wake:
                hass.states.async_set(ids["wake_time"], self.stamp(wake))
            if bed:
                hass.states.async_set(ids["bedtime"], self.stamp(bed))
            if steps is not None:
                hass.states.async_set("sensor.garmin_connect_total_steps", steps)

        async def at(self, moment):
            """What was written since the last look, if anything."""
            freezer.move_to(self.stamp(moment))
            await self.entry.runtime_data.async_refresh()
            await hass.async_block_till_done(wait_background_tasks=True)
            new, self.seen = len(ai) - self.seen, len(ai)
            assert new <= 1
            return self.entry.runtime_data.report["kind"] if new else None

    return Clock()


async def test_morning_report_after_waking(clock):
    await clock.start(reports=["morning"], morning_mode="wake")
    clock.sync("00:04", wake="22:56")  # seen on a real watch: a wake-up still to come
    assert await clock.at("00:05") is None
    clock.sync("04:06", wake="04:00", bed="11 21:30")
    assert [await clock.at(m) for m in ("04:10", "04:15", "08:00")] == [None, "morning", None]
    clock.day = 13  # the watch syncs long after waking up: sent at once
    assert await clock.at("08:00") is None
    clock.sync("09:00", wake="07:00", bed="12 23:00")
    assert await clock.at("09:02") == "morning"
    clock.day = 14  # dozing off for an hour is not a night
    clock.sync("05:05", wake="05:00", bed="04:00")
    assert await clock.at("05:30") is None


@pytest.mark.parametrize(("delay", "early", "due"), [(5, "07:03", "07:04"), (60, "07:58", "07:59")])
async def test_wake_delay_can_be_changed(clock, delay, early, due):
    await clock.start(reports=["morning"], morning_mode="wake", wake_delay=delay)
    clock.sync("06:59", wake="06:59", bed="11 23:00")
    assert [await clock.at(early), await clock.at(due)] == [None, "morning"]


async def test_three_reports_a_day_from_fresh_readings(clock):
    """The syncs of a real day: 11:06, 15:06, 18:08, 20:45."""
    await clock.start(reports=["morning", "midday", "evening"], morning_mode="wake")
    clock.sync("08:07", wake="08:02", bed="11 23:45", steps=20)
    assert await clock.at("08:20") == "morning"
    clock.sync("11:06", steps=2500)
    assert [await clock.at(m) for m in ("11:59", "12:00", "12:30")] == [None, "midday", None]
    clock.sync("18:08")
    assert [await clock.at(m) for m in ("19:59", "20:00", "20:44")] == [None, None, None]
    clock.sync("20:45")
    assert [await clock.at(m) for m in ("20:47", "21:30")] == ["evening", None]


async def test_old_readings_are_never_used(clock):
    await clock.start(reports=["midday", "evening"])
    clock.sync("10:30", wake="07:00", bed="11 23:00", steps=3000)
    assert [await clock.at(m) for m in ("12:00", "12:59")] == [None, None]
    clock.sync("13:05")
    assert await clock.at("13:06") is None  # too late for midday
    assert [await clock.at(m) for m in ("20:00", "21:59")] == [None, None]
    clock.sync("22:05")
    assert await clock.at("22:06") is None


async def test_getting_up_around_noon_gives_two_reports(clock):
    await clock.start(reports=["morning", "midday", "evening"], morning_mode="wake")
    clock.sync("11:40", steps=12)  # the watch syncs while the person still sleeps
    assert await clock.at("12:00") is None
    clock.sync("12:22", wake="12:20", bed="03:30", steps=60)
    assert [await clock.at(m) for m in ("12:25", "12:35", "12:55")] == [None, "morning", None]
    clock.sync("19:50", steps=5000)
    assert await clock.at("20:00") == "evening"


async def test_midday_without_wearing_the_watch_at_night(clock):
    await clock.start(reports=["morning", "midday"], morning_mode="wake")
    clock.sync("11:30", steps=3000)
    assert await clock.at("12:00") == "midday"


async def test_weekly_review_replaces_the_sunday_evening_report(clock):
    clock.day = 17  # a Sunday
    await clock.start(reports=["evening", "weekly"])
    clock.sync("18:30", wake="08:00", steps=4000)
    assert [await clock.at(m) for m in ("19:05", "20:00", "21:55")] == [None, None, None]
    assert [await clock.at(m) for m in ("22:00", "22:30")] == ["weekly", None]  # once a week: never dropped


async def test_weekly_review_alone_stays_at_seven(clock):
    clock.day = 17
    await clock.start(reports=["weekly"])
    assert [await clock.at(m) for m in ("18:55", "19:00")] == [None, "weekly"]


@pytest.fixture
async def phone(hass):
    """A phone with the Home Assistant app, and all it receives."""
    received, ids = [], {}

    async def send(call):
        received.append((call.service, dict(call.data)))

    for name, system in (("Pixel d'Alex", "Android"), ("iPhone", "iOS")):
        app = MockConfigEntry(domain="mobile_app", data={"device_name": name, "os_name": system})
        app.add_to_hass(hass)
        ids[system] = er.async_get(hass).async_get_or_create("notify", "mobile_app", name, config_entry=app).entity_id
    for service in ("send_message", "mobile_app_pixel_d_alex", "mobile_app_iphone"):
        hass.services.async_register("notify", service, send)
    return received, ids


@pytest.mark.parametrize(("system", "service", "link"), [
    ("Android", "mobile_app_pixel_d_alex", {"clickAction": "app://com.garmin.android.apps.connectmobile"}),
    ("iOS", "mobile_app_iphone", {"url": "gcm-ciq://"}),
])
async def test_waiting_report_asks_for_a_sync_once(clock, phone, system, service, link):
    received, ids = phone
    await clock.start(reports=["midday"], notify_entity=ids[system], sync_nudge=True)
    clock.sync("09:00", wake="07:00", steps=3000)
    assert [await clock.at(m) for m in ("12:00", "12:10")] == [None, None]
    assert len(received) == 1 and received[0][0] == service
    assert received[0][1]["data"] == {**link, "tag": "hygie-sync"}
    clock.sync("12:12")
    assert await clock.at("12:13") == "midday"
    assert received[1][0] == "send_message" and "séance" in received[1][1]["message"]


async def test_no_request_unless_asked_and_other_notifiers_get_plain_text(hass, clock, phone):
    received, ids = phone
    await clock.start(reports=["midday"], notify_entity=ids["Android"])
    clock.sync("09:00", wake="07:00", steps=3000)
    await clock.at("12:00")
    assert received == []
    await clock.entry.runtime_data._async_send("notify.telegram", "x", open_garmin=True)
    assert received == [("send_message", {"entity_id": "notify.telegram", "message": "x"})]


async def test_choose_which_reports_reach_the_phone(clock, phone):
    received, ids = phone
    await clock.start(reports=["midday", "evening"], notify_entity=ids["Android"], notify_reports=["evening"])
    clock.sync("11:30", wake="07:00", steps=3000)
    assert await clock.at("12:00") == "midday" and received == []
    clock.sync("19:30")
    assert await clock.at("20:00") == "evening" and len(received) == 1


def test_texts_match_in_both_languages():
    import json
    from pathlib import Path

    from custom_components.hygie.config_flow import SECTIONS
    from custom_components.hygie.const import NOTIFIED
    from custom_components.hygie.report import _TASK

    for lang in ("fr", "en"):
        text = json.loads(Path(f"custom_components/hygie/translations/{lang}.json").read_text(encoding="utf-8"))
        shown = text["options"]["step"]["init"]["sections"]
        assert {name: list(part["data"]) for name, part in shown.items()} == {
            name: [str(key) for key in fields] for name, fields in SECTIONS.items()}
        assert set(text["selector"]["reports"]["options"]) == set(NOTIFIED) == set(_TASK[lang]) - {"outing"}


# Invented nights: 22:40 to 06:10 (450 minutes), then a 50-minute doze the same evening.
BED, WAKE = "2026-05-09T22:40:00+00:00", "2026-05-10T06:10:00+00:00"


def sleep_event(start, minutes, impact):
    return {"eventType": "SLEEP", "eventStartTimeGmt": start, "durationInMilliseconds": minutes * 60000,
            "bodyBatteryImpact": impact}


def doze_only():
    """A day whose night Garmin only gives as a total, next to an evening doze."""
    return {"raw": {"totalSteps": 5000, "sleepingSeconds": 27000, "bodyBatteryDuringSleep": 45,
                    "bodyBatteryActivityEventList": [sleep_event("2026-05-10T19:00:00", 50, 3)]}}


def test_a_doze_is_not_the_night():
    from custom_components.hygie.history import parse_day

    day = parse_day(doze_only())
    assert day["asleep"] == 450 and day["gain"] == 45 and not {"bed", "sleep"} & set(day) and day["events"] == []
    # Both listed: the night stays, the doze goes, the nap stays.
    day = parse_day({"raw": {"sleepingSeconds": 27000, "bodyBatteryActivityEventList": [
        sleep_event("2026-05-09T22:40:00", 450, 45), sleep_event("2026-05-10T19:00:00", 50, 3),
        {**sleep_event("2026-05-10T12:00:00", 25, 4), "eventType": "NAP"}]}})
    assert day["sleep"] == 450 and day["bed"] == BED and day["wake"] == WAKE and day["nap"] == 25
    assert [e["type"] for e in day["events"]] == ["sleep", "nap"]
    # A night in two parts, and a night that really was short, are kept.
    split = parse_day({"raw": {"sleepingSeconds": 21600, "bodyBatteryActivityEventList": [
        sleep_event("2026-05-09T22:00:00", 260, 20), sleep_event("2026-05-10T04:00:00", 100, 9)]}})
    assert split["sleep"] == 360 and len(split["events"]) == 2
    short = parse_day({"raw": {"sleepingSeconds": 3000, "bodyBatteryActivityEventList": [
        sleep_event("2026-05-10T03:00:00", 50, 3)]}})
    assert short["sleep"] == 50 and short["bed"].startswith("2026-05-10T03:00")


def test_a_wrong_night_is_dropped_and_a_good_one_kept():
    from custom_components.hygie.history import merge_day, parse_day

    wrong = {"bed": "2026-05-10T19:00:00+00:00", "wake": "2026-05-10T19:50:00+00:00", "sleep": 50, "gain": 3, "room": 19.0,
             "sleep_score": 75}
    merge_day(wrong, parse_day(doze_only()))
    assert "bed" not in wrong and "wake" not in wrong and "room" not in wrong
    assert "sleep" not in wrong and wrong["gain"] == 45 and wrong["sleep_score"] == 75
    good = {"bed": BED, "wake": WAKE, "sleep": 450, "room": 19.0}
    merge_day(good, parse_day(doze_only()))
    assert good["bed"] == BED and good["room"] == 19.0


async def test_a_lost_night_comes_back_from_the_recorder(recorder_mock, hass, person, freezer):
    from pytest_homeassistant_custom_component.components.recorder.common import async_wait_recording_done

    await hass.config.async_set_time_zone("UTC")
    registry = er.async_get(hass)
    garmin = er.async_entries_for_device(registry, person["garmin_connect"])[0]
    for key in ("bedtime", "wake_time"):
        registry.async_get_or_create("sensor", "garmin_connect", key, suggested_object_id=f"garmin_connect_{key}",
            config_entry=hass.config_entries.async_get_entry(garmin.config_entry_id), device_id=garmin.device_id,
            translation_key=key)
    for at, bed, wake in (
        ("2026-05-10T13:30:00+00:00", BED, WAKE),
        # The doze, announced with tomorrow's date, then the next night.
        ("2026-05-11T07:05:00+00:00", "2026-05-11T19:00:00+00:00", "2026-05-11T19:50:00+00:00"),
        ("2026-05-11T13:20:00+00:00", "2026-05-10T23:00:00+00:00", "2026-05-11T06:00:00+00:00"),
    ):
        freezer.move_to(at)
        hass.states.async_set("sensor.garmin_connect_bedtime", bed)
        hass.states.async_set("sensor.garmin_connect_wake_time", wake)
        await async_wait_recording_done(hass)
    freezer.move_to("2026-05-11T20:00:00+00:00")

    async def day_summary(call):
        return doze_only() if str(call.data["date"]) == "2026-05-10" else {"raw": {"totalSteps": 1}}

    hass.services.async_register("garmin_connect", "get_day_summary", day_summary, supports_response=SupportsResponse.ONLY)
    with patch("custom_components.hygie.coordinator.DAY_PAUSE", 0):
        await setup(hass, person, reports=[])
        await hass.async_block_till_done(wait_background_tasks=True)
    attributes = hass.states.get("sensor.hygie_alex_form_of_the_day").attributes
    night = next(day for day in attributes["history"] if day["d"] == "2026-05-10")
    assert (night["bed"], night["wake"], night["sleep"]) == (BED, WAKE, 450) and "asked" not in night
    assert [(e["type"], e["minutes"]) for e in attributes["events"]] == [("sleep", 450), ("sleep", 420)]


async def test_an_evening_doze_does_not_replace_the_morning_night(hass, person):
    entry = await setup(hass, person, reports=[])
    coordinator, now = entry.runtime_data, dt_util.now()
    night = {"bed": (now - timedelta(hours=15)).isoformat(), "wake": (now - timedelta(hours=7)).isoformat(), "sleep": 480}
    coordinator._days[now.date().isoformat()] = dict(night)
    doze = {"bedtime": (now - timedelta(minutes=2)).isoformat(), "wake_time": (now - timedelta(minutes=1)).isoformat()}
    coordinator._values |= doze
    coordinator._remember_today()
    assert coordinator._days[now.date().isoformat()]["sleep"] == 480


def samples(start, *levels):
    first = dt_util.parse_datetime(start)
    return [{"time": first + timedelta(minutes=3 * i), "value": level} for i, level in enumerate(levels)]


def test_battery_keeps_yesterday_and_drops_flat_stretches():
    from custom_components.hygie.history import add_battery

    now = dt_util.parse_datetime("2026-05-10T23:00:00+00:00")
    evening = add_battery([], samples("2026-05-10T20:00:00+00:00", 40, 40, 40, 39, 38), now)
    assert [level for _, level in evening] == [40, 40, 39, 38]
    later = now + timedelta(hours=10)
    both = add_battery(evening, samples("2026-05-11T00:00:00+00:00", 30, 31), later)
    assert [level for _, level in both] == [40, 40, 39, 38, 30, 31] and both == sorted(both)
    # A new reading of the same day replaces it, a day later the first one is gone, and nonsense is ignored.
    assert add_battery(both, samples("2026-05-11T00:00:00+00:00", 30, 31), later) == both
    assert [v for _, v in add_battery(both, samples("2026-05-11T22:00:00+00:00", 50), now + timedelta(hours=24))] == [30, 31, 50]
    assert add_battery([], [{"time": "x", "value": 3}, {"time": now, "value": None}, None, {"time": now, "value": 300}], now) == []


NIGHT = {"sleep_start": BED, "sleep_end": WAKE, "stages": [
    {"start": "2026-05-10T00:00:00+00:00", "end": WAKE, "stage": "light"},
    {"start": BED, "end": "2026-05-10T00:00:00+00:00", "stage": "deep"},
    {"start": BED, "end": BED, "stage": "rem"}, {"start": BED, "end": WAKE, "stage": SECRET}, None]}


async def test_stages_are_asked_once_per_night(hass, person, freezer):
    await hass.config.async_set_time_zone("UTC")
    freezer.move_to("2026-05-10T08:00:00+00:00")
    asked, answers = [], [HomeAssistantError("429"), {}, NIGHT]

    async def sleep_data(call):
        asked.append(str(call.data["date"]))
        if isinstance(answer := answers[min(len(asked), 3) - 1], Exception):
            raise answer
        return answer

    hass.services.async_register("garmin_connect", "get_sleep_data", sleep_data, supports_response=SupportsResponse.ONLY)
    hass.states.async_set("sensor.garmin_connect_body_battery_most_recent", 55,
        {"timeline": samples("2026-05-10T07:00:00+00:00", 56, 55)})
    entry = await setup(hass, person, reports=[])
    coordinator = entry.runtime_data

    async def refresh():
        coordinator._days["2026-05-10"] = {"bed": BED, "wake": WAKE, "sleep": 450}
        await coordinator.async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)
        return hass.states.get("sensor.hygie_alex_form_of_the_day").attributes

    assert (await refresh())["stages"] == [] and len(asked) == 1
    await refresh()
    assert len(asked) == 1  # an hour between two tries
    for _ in range(2):
        freezer.tick(timedelta(hours=1, minutes=1))
        attributes = await refresh()
    assert [stage for _, _, stage in attributes["stages"]] == ["deep", "light"] and SECRET not in str(attributes["stages"])
    assert [level for _, level in attributes["battery"]] == [56, 55]
    freezer.tick(timedelta(hours=2))
    await refresh()
    assert asked == ["2026-05-10"] * 3


async def test_a_lost_night_is_asked_to_garmin(hass, person, freezer):
    await hass.config.async_set_time_zone("UTC")
    freezer.move_to("2026-05-11T20:00:00+00:00")
    asked = []

    async def sleep_data(call):
        asked.append(str(call.data["date"]))
        return NIGHT

    async def day_summary(call):
        return doze_only() if str(call.data["date"]) in ("2026-05-10", "2026-04-20") else {"raw": {"totalSteps": 1}}

    hass.services.async_register("garmin_connect", "get_sleep_data", sleep_data, supports_response=SupportsResponse.ONLY)
    hass.services.async_register("garmin_connect", "get_day_summary", day_summary, supports_response=SupportsResponse.ONLY)
    with patch("custom_components.hygie.coordinator.DAY_PAUSE", 0):
        entry = await setup(hass, person, reports=[])
        await hass.async_block_till_done(wait_background_tasks=True)
        days = {day["d"]: day for day in hass.states.get("sensor.hygie_alex_form_of_the_day").attributes["history"]}
        assert (days["2026-05-10"]["bed"], days["2026-05-10"]["wake"]) == (BED, WAKE)
        assert not {"bed", "sleep"} & set(days["2026-04-20"])  # the answer was for another night
        assert days["2026-05-10"]["sleep"] == 450
        await entry.runtime_data._async_restore_nights(entry.runtime_data.data.sources)
    assert "2026-04-20" in asked and "2026-05-10" in asked


async def test_the_start_of_the_next_night_is_not_a_night(hass, person, freezer):
    """Garmin's total runs from midnight to midnight: put on in the afternoon, the watch saw 20 minutes before midnight."""
    from custom_components.hygie.history import merge_day, parse_day

    await hass.config.async_set_time_zone("UTC")
    freezer.move_to("2026-05-11T20:00:00+00:00")
    evening = {"raw": {"totalSteps": 3000, "sleepingSeconds": 1200, "bodyBatteryActivityEventList": []}}
    # What 1.2.1 had written is cleaned.
    known = {"sleep": 20, "steps": 3000}
    merge_day(known, parse_day(evening))
    assert "sleep" not in known and known["steps"] == 3000
    asked = []

    async def sleep_data(call):
        asked.append(str(call.data["date"]))
        return {"sleep_start": None, "sleep_end": None, "stages": []}

    async def day_summary(call):
        return evening if str(call.data["date"]) == "2026-05-09" else {"raw": {"totalSteps": 1}}

    hass.services.async_register("garmin_connect", "get_sleep_data", sleep_data, supports_response=SupportsResponse.ONLY)
    hass.services.async_register("garmin_connect", "get_day_summary", day_summary, supports_response=SupportsResponse.ONLY)
    with patch("custom_components.hygie.coordinator.DAY_PAUSE", 0):
        entry = await setup(hass, person, reports=[])
        await hass.async_block_till_done(wait_background_tasks=True)
        await entry.runtime_data._async_restore_nights(entry.runtime_data.data.sources)
    day = next(d for d in hass.states.get("sensor.hygie_alex_form_of_the_day").attributes["history"] if d["d"] == "2026-05-09")
    assert not {"sleep", "bed", "asleep"} & set(day) and asked == ["2026-05-09"]


def test_a_night_found_again_has_its_own_length():
    from custom_components.hygie.history import find_night, set_night

    # To bed at 22:00, up at 6:00: Garmin's day holds six hours, plus whatever comes before the next midnight.
    bed, wake = (dt_util.parse_datetime(at) for at in ("2026-05-09T22:00:00+00:00", "2026-05-10T06:00:00+00:00"))
    for total in (360, 480, 600):
        day = {}
        set_night(day, *find_night([bed], [wake], wake.date(), total, dt_util.UTC))
        assert day == {"bed": bed.isoformat(), "wake": wake.isoformat(), "sleep": 480}


def test_garmin_types_lead_to_the_right_sport():
    from custom_components.hygie.sports import SPORTS, sport_of

    for garmin, sport in {
        "mountain_biking": "mountain_biking", "e_bike_mountain": "e_mountain_bike", "e_bike_fitness": "e_bike",
        "road_biking": "road_cycling", "cycling": "road_cycling", "virtual_ride": "indoor_cycling",
        "gravel_cycling": "gravel_cycling", "street_running": "running", "treadmill_running": "running",
        "trail_running": "trail_running", "casual_walking": "walking", "hiking": "hiking", "snow_shoe_ws": "snowshoeing",
        "strength_training": "strength_training", "lap_swimming": "swimming", "stand_up_paddleboarding_v2": "paddleboarding",
        "windsurfing_v2": "windsurfing", "surfing_v2": "surfing", "kiteboarding_v2": "kitesurfing",
        "resort_skiing": "alpine_skiing", "resort_snowboarding": "snowboarding", "skate_skiing_ws": "cross_country_skiing",
        "backcountry_skiing": "ski_touring", "skating_ws": "ice_skating", "inline_skating": "skating",
        "tennis_v2": "tennis", "table_tennis": "table_tennis", "padel": "padel", "indoor_climbing": "climbing",
        "indoor_rowing": "indoor_rowing", "stair_climbing": "stair_climbing",
    }.items():
        assert sport_of(garmin) == sport, garmin
        assert sport in SPORTS
    for unknown in ("breathwork", "meditation", "hand_cycling", "motorcycling", "other", "pickleball", "racquetball"):
        assert sport_of(unknown) is None, unknown


def test_intensity_is_never_guessed():
    from custom_components.hygie.analysis import Session

    def rate(**known):
        return Session("x", dt_util.utcnow(), 60, **known).intensity

    assert rate() is None
    assert [rate(aerobic_effect=e) for e in (1.5, 2.4, 3.2, 4.1)] == ["easy", "moderate", "demanding", "very demanding"]
    assert rate(aerobic_effect=1.0, anaerobic_effect=3.5) == "demanding" and rate(load=220, aerobic_effect=2) == "very demanding"
    assert [rate(load=value) for value in (20, 80, 150)] == ["easy", "moderate", "demanding"]


def test_records_are_true_and_allowed():
    from datetime import date

    from custom_components.hygie.history import records

    today = date(2026, 5, 31)

    def days(now, *past):
        values = [now, *past]
        return {(today - timedelta(days=i)).isoformat(): {"sleep": v} for i, v in enumerate(values) if v is not None}

    assert records(days(480, *[420] * 11, 500), today, {"sleep"}) == {"longest_night": 12}
    assert records(days(480, *[420] * 5, 500, *[420] * 9), today, {"sleep"}) == {}  # beaten six days ago
    assert records(days(300, *[420] * 9), today, {"sleep"}) == {"shortest_night": 9}
    assert records(days(480, *[420] * 6), today, {"sleep"}) == {}  # too few nights
    assert records(days(480, *[None] * 20, 420), today, {"sleep"}) == {}  # unknown nights are not beaten
    assert records(days(480, *[420] * 11), today, {"heart"}) == {} and records({}, today, {"sleep"}) == {}


def test_forecast_keeps_useful_hours_and_known_fields():
    from custom_components.hygie.report import forecast

    units = {"temperature_unit": "°C", "precipitation_unit": "mm", "wind_speed_unit": "km/h", "friendly_name": SECRET}
    start = dt_util.parse_datetime("2026-05-10T00:00:00+00:00")
    hours = [{"datetime": (start + timedelta(hours=i)).isoformat(), "condition": "rainy", "temperature": 8.0,
              "precipitation_probability": 60, "wind_speed": 20, "place": SECRET} for i in range(48)]
    morning = forecast(hours, units, start + timedelta(hours=9, minutes=20), hourly=True, days=2)
    assert [line["at"] for line in morning["today"]] == ["10:00", "12:00", "14:00", "16:00", "18:00", "20:00"]
    assert morning["today"][0] == {"at": "10:00", "sky": "rainy", "temperature": "8 °C", "chance_of_rain": "60 %", "wind": "20 km/h"}
    assert list(forecast(hours, units, start + timedelta(hours=20), hourly=True, days=2)) == ["tomorrow"]
    daily = [{"datetime": (start + timedelta(days=i)).isoformat(), "temperature": 20, "templow": 9} for i in range(10)]
    assert [line["day"] for line in forecast(daily, units, start, hourly=False, days=2)["days"]] == ["Sunday", "Monday"]
    for nonsense in (None, [], "x", [None, {}, {"datetime": "x"}]):
        assert forecast(nonsense, units, start, hourly=True, days=2) is None


@pytest.fixture
def weather(hass):
    """An hourly forecast whose name tells where the person lives."""
    hass.states.async_set("weather.home", "rainy", {"friendly_name": SECRET, "supported_features": 2, "temperature_unit": "°C"})
    hass.states.async_set("sun.sun", "above_horizon", {"next_setting": (dt_util.utcnow() + timedelta(hours=5)).isoformat()})
    asked = []

    async def forecasts(call):
        asked.append(call.data["type"])
        if hass.data.get("weather_fails"):
            raise HomeAssistantError("offline")
        now = dt_util.utcnow()
        return {"weather.home": {"forecast": [
            {"datetime": (now + timedelta(hours=i)).isoformat(), "condition": "pouring", "temperature": 7} for i in range(48)]}}

    hass.services.async_register("weather", "get_forecasts", forecasts, supports_response=SupportsResponse.ONLY)
    return asked


async def write(hass, person, ai, **options):
    entry = await setup(hass, person, reports=[], **options)
    entry.runtime_data.set_ai_enabled(True)
    await entry.runtime_data.async_generate_now()
    return entry, ai[-1]["instructions"]


async def test_coach_gets_sports_goal_and_weather(hass, person, ai, weather, freezer):
    freezer.move_to("2026-05-10T17:00:00+00:00")
    entry, prompt = await write(hass, person, ai, tone="coach", goal="improve", weather="weather.home", sports=["yoga", "Apnée"])
    for wanted in ("warm", "goal is to improve", "why_this_effort", "high_readiness", '"yoga"', '"Apnée"', '"mountain_biking"',
                   "days_since_last_time", "outdoor", "pouring", "dark_from_about"):
        assert wanted in prompt, wanted
    assert SECRET not in prompt and "no superlatives" not in prompt and "previous_opening\"" not in prompt
    await entry.runtime_data.async_generate_now()
    assert '"previous_opening": "Bonne nuit' in ai[-1]["instructions"]


async def test_neutral_stays_the_default_and_weather_never_blocks(hass, person, ai, weather):
    hass.data["weather_fails"] = True
    _, prompt = await write(hass, person, ai, weather="weather.home")
    assert "no superlatives" in prompt and "warm" not in prompt and "pouring" not in prompt and weather
    assert "records_in_days" not in prompt and '"goal"' not in prompt


async def test_sports_and_reasons_follow_the_allowed_data(hass, person, ai):
    _, prompt = await write(hass, person, ai, categories=["sleep"], sports=["yoga"], sports_known=["mountain_biking"], tone="coach")
    assert '"yoga"' in prompt and "mountain_biking" not in prompt and "high_readiness" not in prompt
    assert "days_since_last_time" not in prompt


async def test_sports_are_ticked_and_stay_removed(hass, person):
    def ticked(form):
        fields = form["data_schema"].schema["coach"].schema.schema
        return next(key.description["suggested_value"] for key in fields if key == "sports")

    entry = await setup(hass, person, reports=[])
    flow = hass.config_entries.options
    form = await flow.async_init(entry.entry_id)
    assert ticked(form) == ["mountain_biking"]
    parts = {"ai": {}, "outing": {}, "schedule": {}, "phone": {}, "bedroom": {}}
    done = await flow.async_configure(form["flow_id"], {**parts, "coach": {"sports": ["yoga", "  Ski   nautique ", "yoga"]}})
    assert done["data"]["sports"] == ["yoga", "Ski nautique"] and done["data"]["sports_known"] == ["mountain_biking"]
    await hass.async_block_till_done(wait_background_tasks=True)
    assert ticked(await flow.async_init(entry.entry_id)) == ["yoga", "Ski nautique"]
    # A sport started later is added, the removed one is not.
    hass.states.async_set("sensor.garmin_connect_last_activities", 2,
        {"last_activities": [activity(1, 60), activity(2, 3, activityType="lap_swimming")]})
    await entry.runtime_data.async_refresh()
    assert ticked(await flow.async_init(entry.entry_id)) == ["yoga", "Ski nautique", "swimming"]


def test_every_choice_has_a_name():
    import json
    from pathlib import Path

    from custom_components.hygie.const import GOALS, TONES
    from custom_components.hygie.report import _GOAL, _TONE
    from custom_components.hygie.sports import SPORTS

    for lang in ("fr", "en"):
        chosen = json.loads(Path(f"custom_components/hygie/translations/{lang}.json").read_text(encoding="utf-8"))["selector"]
        assert list(chosen["sports"]["options"]) == list(SPORTS) and len(SPORTS) == 42
        assert list(chosen["goal"]["options"]) == GOALS == ["none", *_GOAL[lang]]
        assert list(chosen["tone"]["options"]) == TONES == list(_TONE[lang])


def test_instructions_follow_the_settings():
    """The weather must never set the time of an indoor session, and the examples belong to the coach."""
    from custom_components.hygie.report import build_instructions

    rain = {"weather": {"today": [{"at": "14:00", "sky": "rainy"}]}}
    for lang, indoor, minutes, example in (
        ("fr", "ne gêne jamais une séance en intérieur", "durée en minutes", "Exemple 1"),
        ("en", "never gets in the way of an indoor session", "duration in minutes", "Example 1"),
    ):
        coach, neutral = (build_instructions("morning", rain, lang, True, tone) for tone in ("coach", "neutral"))
        assert indoor in coach and indoor in neutral and indoor not in build_instructions("morning", {}, lang)
        assert minutes in coach and minutes in neutral and example in coach and example not in neutral


# --- the latest outing. Invented rides, in the middle of the ocean. ---

def ride(ident, days, km, climb, minutes, hr, **extra):
    return {"activityId": ident, "activityName": f"{SECRET} VTT", "locationName": SECRET, "activityType": "mountain_biking",
            "startTime": (dt_util.utcnow() - timedelta(days=days)).isoformat(), "startLatitude": 10.5, "startLongitude": -140.5,
            "distance": km * 1000, "elevationGain": climb, "movingDuration": minutes * 60, "averageHR": hr,
            "activityTrainingLoad": 150, "hrTimeInZone_2": 1200, "hrTimeInZone_3": 1800, **extra}


def compared(*rides):
    from custom_components.hygie.outing import describe, parse_outings, remember

    return describe(remember({}, parse_outings(list(rides), dt_util.UTC), dt_util.utcnow().date()))["comparison"]


def test_outings_are_compared_only_with_similar_ones():
    last = ride(9, 1, 25, 500, 90, 148)
    found = compared(last, ride(1, 10, 24, 460, 96, 154), ride(2, 20, 26, 540, 99, 152), ride(3, 5, 25, 60, 50, 170),
                     ride(4, 6, 25, 500, 60, 120, activityType="e_bike_mountain"), ride(5, 7, 50, 1000, 200, 150))
    assert found["kind"] == "similar" and found["count"] == 2
    assert found["rows"] == {"speed": [16.67, 15.38], "hr": [148, 153], "climbing": [333, 307]}
    # One fifth of a small climb means nothing: 20 m and 50 m are both flat, and climbing speed is left out.
    flat = compared(ride(9, 1, 25, 20, 60, 140), ride(1, 9, 25, 50, 62, 141))
    assert flat["kind"] == "similar" and "climbing" not in flat["rows"]


def test_a_big_outing_is_not_a_decline():
    earlier = [ride(1, 30, 20, 400, 60, 165), ride(2, 40, 22, 200, 62, 163), ride(3, 50, 24, 90, 55, 170)]
    found = compared(ride(9, 1, 48, 1000, 170, 150), *earlier)
    assert found["kind"] == "usual" and "speed" not in found["rows"]
    assert found["size"] == 2.18 and found["longest_in_days"] == 49
    assert found["rows"]["climbing"] == [353, 297]  # the flat ride does not count
    assert compared(ride(9, 1, 48, 1000, 170, 150), *earlier[:2]) is None
    # A longer one three days earlier: no record.
    assert "longest_in_days" not in compared(ride(9, 1, 48, 1000, 170, 150), *earlier, ride(4, 4, 80, 1500, 300, 150))


def test_only_gps_activities_are_outings_and_nothing_personal_is_kept():
    from custom_components.hygie.outing import for_ai, parse_outings, remember

    raw = [ride(1, 3, 20, 300, 60, 150), ride(2, 2, 20, 300, 60, 150, startLatitude=None),
           ride(3, 2, 0.1, 0, 5, 90), ride(4, 2, 20, 300, 0, 90), {"activityId": 5}, None, "x"]
    found = parse_outings(raw, dt_util.UTC)
    assert list(found) == ["1"]
    assert SECRET not in str(found) and "140.5" not in str(found) and "10.5" not in str(found)
    assert for_ai(found, dt_util.UTC)["comparison"] == "no comparable outing yet"
    assert parse_outings("no", dt_util.UTC) == {} and for_ai({}, dt_util.UTC) is None
    skiing = parse_outings([ride(6, 1, 30, 4000, 200, 120, activityType="resort_skiing")], dt_util.UTC)
    assert skiing["6"]["climb"] is None
    assert remember({"old": {"start": "2001-01-01T00:00:00+00:00"}}, found, dt_util.utcnow().date()) == found


def test_route_is_light_and_belongs_to_the_outing():
    import math

    from custom_components.hygie.outing import ROUTE_POINTS, route_of, simplify

    loop = [{"lat": 10.5 + math.sin(i / 800) / 20 + math.sin(i) / 900, "lon": -140.5 + (math.cos(i / 800) - 1) / 20} for i in range(5000)]
    line = simplify(loop)
    assert 20 < len(line) <= ROUTE_POINTS and line[0] == [10.5, -140.5]
    assert route_of(ride(1, 1, 20, 0, 60, 120), loop) == line
    assert route_of(ride(1, 1, 20, 0, 60, 120, startLatitude=12), loop) == []
    assert simplify([{"lat": "x"}, None, {"lat": 1, "lon": 1}]) == [] and simplify(None) == []
    assert len(simplify([{"lat": 10.5, "lon": -140.5}] * 50)) == 2


ROUTE = [{"lat": 10.5, "lon": -140.5}, {"lat": 10.55, "lon": -140.45}, {"lat": 10.5, "lon": -140.4}]


@pytest.fixture
def show(hass, person):
    """Garmin announces activities, newest first, with the route of the latest."""
    registry, garmin = er.async_get(hass), hass.config_entries.async_entries("garmin_connect")[0]
    route = registry.async_get_or_create("sensor", "garmin_connect", "last_activity_route", config_entry=garmin,
                                         translation_key="last_activity_route").entity_id

    def announce(*activities, points=ROUTE):
        hass.states.async_set("sensor.garmin_connect_last_activity", "x", activities[0])
        hass.states.async_set("sensor.garmin_connect_last_activities", 1, {"last_activities": list(activities)})
        hass.states.async_set(route, len(points), {"polyline": points})
    return announce


def outing(hass):
    return hass.states.get("sensor.hygie_alex_form_of_the_day").attributes["outing"]


async def refresh(hass, entry):
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_outing_is_off_by_default_and_its_route_survives_an_indoor_session(hass, person, show):
    show(ride(1, 1, 20, 300, 60, 150))
    entry = await setup(hass, person)
    assert outing(hass) is None and "route" not in entry.runtime_data.memory
    assert "1" in entry.runtime_data.memory["outings"]
    hass.config_entries.async_update_entry(entry, options={"outing": True, "reports": []})
    await refresh(hass, entry)
    assert outing(hass)["km"] == 20 and outing(hass)["route"][0] == [10.5, -140.5] and outing(hass)["analysis"] is None
    gym = {**ride(2, 0, 0, 0, 40, 110), "activityType": "strength_training", "startLatitude": None, "distance": None}
    show(gym, ride(1, 1, 20, 300, 60, 150), points=[])
    await refresh(hass, entry)
    assert outing(hass)["km"] == 20 and len(outing(hass)["route"]) == 3
    hass.config_entries.async_update_entry(entry, options={})
    await refresh(hass, entry)
    assert outing(hass) is None and "route" not in entry.runtime_data.memory


@pytest.mark.parametrize("reports", [["activity"], []])
async def test_outing_analysis_takes_one_call(hass, person, show, reports):
    calls = []

    async def generate(call):
        calls.append(call.data)
        return {"data": {"report": "Rapport.", "outing": "Belle sortie."} if "structure" in call.data else "Belle sortie."}

    hass.services.async_register("ai_task", "generate_data", generate, supports_response=SupportsResponse.ONLY)
    show(ride(1, 8, 20, 300, 60, 150))
    entry = await setup(hass, person, reports=reports, insights=False, outing=True, outing_ai=True, notify_entity="notify.phone")
    entry.runtime_data.set_ai_enabled(True)
    await refresh(hass, entry)
    assert calls == []
    show(ride(2, 0.1, 20, 310, 55, 145), ride(1, 8, 20, 300, 60, 150))
    for _ in range(3):
        await refresh(hass, entry)
    assert len(calls) == 1 and outing(hass)["analysis"] == "Belle sortie."
    prompt = calls[0]["instructions"]
    assert "similar distance and climb" in prompt and SECRET not in prompt and "140.5" not in prompt and "140.4" not in prompt
    report = entry.runtime_data.report
    assert (report and report["text"]) == ("Rapport." if reports else None)
    assert ("structure" in calls[0]) is bool(reports)
    # Without permission to send the sessions, nothing is shown nor asked.
    hass.config_entries.async_update_entry(entry, options={**entry.options, "categories": ["sleep"]})
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert outing(hass)["analysis"] is None


async def test_the_button_catches_up_once_and_an_indoor_session_is_not_an_outing(hass, person, ai, show):
    show(ride(1, 8, 20, 300, 60, 150))
    entry = await setup(hass, person, reports=["activity"], outing=True, outing_ai=True)
    entry.runtime_data.set_ai_enabled(True)
    await refresh(hass, entry)
    await hass.services.async_call("button", "press", {"entity_id": "button.hygie_alex_write_a_report"}, blocking=True)
    assert "outing" in ai[0]["structure"]
    entry.runtime_data.memory["outing_ai"] = {"id": "1", "text": "Belle sortie."}
    await hass.services.async_call("button", "press", {"entity_id": "button.hygie_alex_write_a_report"}, blocking=True)
    assert "outing" not in ai[1]["structure"]
    gym = {**ride(2, 0.1, 0, 0, 40, 110), "activityType": "strength_training", "startLatitude": None, "distance": None}
    show(gym, ride(1, 8, 20, 300, 60, 150), points=[])
    await refresh(hass, entry)
    assert len(ai) == 3 and "outing" not in ai[2]["structure"] and outing(hass)["analysis"] == "Belle sortie."


# --- time slept, as Garmin counts it ---

async def test_a_night_started_before_midnight_counts_whole(hass, person, ai, freezer):
    """Garmin's "sleep duration" starts at midnight; invented night, 22:00 to 04:00 with 15 minutes awake."""
    await hass.config.async_set_time_zone("UTC")
    freezer.move_to("2026-05-10T06:00:00+00:00")
    registry, garmin = er.async_get(hass), hass.config_entries.async_entries("garmin_connect")[0]
    for key, value in {"bedtime": "2026-05-09T22:00:00+00:00", "wake_time": "2026-05-10T04:00:00+00:00",
                       "sleep_duration": 232, "total_sleep_duration": 345, "deep_sleep": 100, "light_sleep": 200,
                       "rem_sleep": 45, "awake_sleep": 15}.items():
        reg = registry.async_get_or_create("sensor", "garmin_connect", key, suggested_object_id=f"garmin_connect_{key}",
                                           config_entry=garmin, translation_key=key)
        number = {"device_class": "duration", "unit_of_measurement": "min"} if isinstance(value, int) else {}
        hass.states.async_set(reg.entity_id, value, number)
    entry = await setup(hass, person, reports=[])
    coordinator = entry.runtime_data
    today = next(d for d in hass.states.get("sensor.hygie_alex_form_of_the_day").attributes["history"] if d["d"] == "2026-05-10")
    assert today["sleep"] == 345 and "slept" not in today
    coordinator.set_ai_enabled(True)
    await hass.services.async_call("button", "press", {"entity_id": "button.hygie_alex_write_a_report"}, blocking=True)
    assert "5 h 45" in ai[0]["instructions"] and "3 h 52" not in ai[0]["instructions"]
    # Garmin's own list of the day, read later, counts the time in bed: the time slept stays.
    from custom_components.hygie.history import merge_day

    day = coordinator._days["2026-05-10"]
    merge_day(day, {"bed": today["bed"], "wake": today["wake"], "sleep": 360, "events": []})
    assert day["sleep"] == 345
    # Without the total, the stages make it.
    hass.states.async_set("sensor.garmin_connect_total_sleep_duration", "unknown")
    hass.states.async_set("sensor.garmin_connect_rem_sleep", 40, {"device_class": "duration", "unit_of_measurement": "min"})
    await refresh(hass, entry)
    assert coordinator._values["sleep_duration"] == 340


async def test_past_nights_are_read_once_for_the_time_slept(hass, person, freezer):
    await hass.config.async_set_time_zone("UTC")
    freezer.move_to("2026-05-11T20:00:00+00:00")
    asked, awake = [], {"start": "2026-05-10T01:00:00+00:00", "end": "2026-05-10T01:20:00+00:00", "stage": "awake"}
    night = {"sleep_start": BED, "sleep_end": WAKE, "stages": [
        {"start": BED, "end": awake["start"], "stage": "deep"}, awake, {"start": awake["end"], "end": WAKE, "stage": "light"}]}

    async def sleep_data(call):
        asked.append(str(call.data["date"]))
        return night

    hass.services.async_register("garmin_connect", "get_sleep_data", sleep_data, supports_response=SupportsResponse.ONLY)
    entry = await setup(hass, person, reports=[])
    coordinator = entry.runtime_data
    coordinator._days.update({
        "2026-05-10": {"bed": BED, "wake": WAKE, "sleep": 450},
        "2026-05-09": {"bed": "2026-05-08T23:00:00+00:00", "wake": "2026-05-09T06:00:00+00:00", "sleep": 420},
    })
    with patch("custom_components.hygie.coordinator.DAY_PAUSE", 0):
        for _ in range(2):
            await coordinator._async_restore_nights(coordinator.data.sources)
    assert coordinator._days["2026-05-10"]["sleep"] == 430
    assert coordinator._days["2026-05-09"]["sleep"] == 420  # the answer was for another night
    assert sorted(asked) == ["2026-05-09", "2026-05-10"]

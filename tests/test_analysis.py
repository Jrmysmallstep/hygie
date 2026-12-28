"""The local analysis, without Home Assistant."""

from datetime import UTC, datetime, timedelta

import pytest

from custom_components.hygie.analysis import analyse, parse_sessions

NOW = datetime(2026, 5, 10, 9, 0, tzinfo=UTC)


def session(hours_ago, **extra):
    return {"activityType": "cycling", "startTime": (NOW - timedelta(hours=hours_ago)).isoformat(),
            "movingDuration": 3600, "distance": 20000, **extra}


@pytest.mark.parametrize(("values", "raw", "level", "reason"), [
    ({"training_readiness": 90}, [session(60)], "sustained", "high_readiness"),
    ({"training_readiness": 90}, [session(5, activityTrainingLoad=250)], "light", "hard_session_24h"),
    ({"training_readiness": 90}, [session(30, aerobicTrainingEffect=4.5)], "moderate", "hard_session_48h"),
    ({"training_readiness": 90}, [session(24 * 12)], "moderate", "long_break"),
    ({"training_readiness": 90, "sleep_score": 40}, [], "light", "short_sleep"),
    ({"training_readiness": 90, "hrv_status": "low"}, None, "light", "low_hrv"),
    ({"training_readiness": 60, "recovery_time": 1800}, None, "light", "recovery_time"),
    ({"body_battery_most_recent": 10}, None, "rest", "low_battery"),
    ({"sleep_score": 80}, None, "sustained", "high_sleep"),
])
def test_level(values, raw, level, reason):
    day = analyse(values, None if raw is None else parse_sessions(raw, UTC), NOW)
    assert day.level == level
    assert reason in day.reasons


def test_no_data():
    assert analyse({}, None, NOW).level is None


def test_week_and_bad_entries():
    raw = [session(10, activityTrainingLoad=50), session(100), session(200), {"startTime": "?"}, None]
    day = analyse({"sleep_score": 70}, parse_sessions(raw, UTC), NOW)
    assert (day.sessions_7d, day.minutes_7d, day.load_7d, day.days_since_session) == (2, 120, 50, 1)  # yesterday evening

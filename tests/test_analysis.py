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


def test_a_few_minutes_do_not_end_a_long_break():
    short = session(1, movingDuration=114, duration=330, distance=0, activityTrainingLoad=0.3)
    before = session(13 * 24, activityTrainingLoad=309)
    ready = {"training_readiness": 98}
    day = analyse(ready, parse_sessions([short, before], UTC), NOW)
    assert (day.level, day.reasons[-1], day.days_since_session) == ("moderate", "long_break", 0)
    assert day.sessions[0].minutes == 5.5  # the rest between sets counts
    first = session(20, activityTrainingLoad=80)
    assert analyse(ready, parse_sessions([first, before], UTC), NOW).level == "moderate"
    assert analyse(ready, parse_sessions([first, session(70), before], UTC), NOW).level == "sustained"


def test_sessions_reach_the_timeline_at_once():
    from custom_components.hygie.history import with_sessions

    sessions = parse_sessions([session(1), session(3), session(80)], UTC)
    listed = {"type": "activity", "start": (NOW - timedelta(hours=3)).isoformat(), "minutes": 60, "impact": -9}
    events = with_sessions([listed], sessions, NOW)
    assert [e.get("impact") for e in events] == [-9, None] and events[1]["sport"] == "cycling"

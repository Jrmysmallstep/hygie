"""Past days: what the graphs, the timeline and the AI trends are made of."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, date, datetime, timedelta
from typing import Any

HISTORY_DAYS = 28
EVENT_TYPES = {
    "SLEEP": "sleep", "NAP": "nap", "ACTIVITY": "activity", "RECOVERY": "recovery", "STRESS": "stress",
}
# Common name -> AI category it belongs to.
TRENDS = {"steps": "activity", "sleep": "sleep", "rhr": "heart", "stress": "stress"}


def _number(value: Any) -> int | None:
    return round(value) if isinstance(value, int | float) and not isinstance(value, bool) and value >= 0 else None


def parse_events(raw: Any) -> list[dict[str, Any]]:
    """Garmin's Body Battery events, without activity names."""
    events = []
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, Mapping) or (kind := EVENT_TYPES.get(item.get("eventType"))) is None:
            continue
        try:
            start = datetime.fromisoformat(str(item["eventStartTimeGmt"]).split(".")[0]).replace(tzinfo=UTC)
            minutes = round(item["durationInMilliseconds"] / 60000)
        except (KeyError, TypeError, ValueError):
            continue
        if minutes <= 0:
            continue
        impact = item.get("bodyBatteryImpact")
        event = {"type": kind, "start": start.isoformat(), "minutes": minutes}
        if isinstance(impact, int):
            event["impact"] = impact
        if kind == "activity" and isinstance(item.get("activityType"), str):
            event["sport"] = item["activityType"]
        events.append(event)
    return sorted(events, key=lambda e: e["start"])


def parse_day(answer: Any) -> dict[str, Any]:
    """Keep the few figures the card draws. Garmin returns nulls for days without a watch."""
    raw = answer.get("raw") if isinstance(answer, Mapping) else None
    if not isinstance(raw, Mapping):
        return {}
    events = parse_events(raw.get("bodyBatteryActivityEventList"))
    moderate, vigorous = _number(raw.get("moderateIntensityMinutes")), _number(raw.get("vigorousIntensityMinutes"))
    day = {
        "steps": _number(raw.get("totalSteps")),
        "steps_goal": _number(raw.get("dailyStepGoal")),
        "rhr": _number(raw.get("restingHeartRate")),
        "stress": _number(raw.get("averageStressLevel")),
        "bb_high": _number(raw.get("bodyBatteryHighestValue")),
        "bb_low": _number(raw.get("bodyBatteryLowestValue")),
        # Garmin counts a vigorous minute twice towards the weekly goal.
        "intensity": None if moderate is None and vigorous is None else (moderate or 0) + 2 * (vigorous or 0),
        "sleep": sum(e["minutes"] for e in events if e["type"] == "sleep") or None,
    }
    return {key: value for key, value in day.items() if value is not None} | {"events": events}


def missing_days(days: Mapping[str, Any], today: date, now: datetime) -> list[date]:
    """Days still to fetch, latest first. A day is final once read after the next noon."""
    wanted = []
    for back in range(HISTORY_DAYS):
        day = today - timedelta(days=back)
        read = days.get(day.isoformat(), {}).get("read")
        if read is None:
            wanted.append(day)
            continue
        read_at = datetime.fromisoformat(read)
        if back == 0:
            if now - read_at >= timedelta(minutes=30):
                wanted.append(day)
        elif back == 1:
            noon = now.replace(hour=12, minute=0, second=0, microsecond=0)
            if read_at < noon <= now:
                wanted.append(day)
        elif back == 2 and read_at.astimezone(now.tzinfo).date() <= day:
            wanted.append(day)
    return wanted


def public_history(days: Mapping[str, Any], today: date) -> list[dict[str, Any]]:
    """The last four weeks, oldest first, for the card."""
    first = (today - timedelta(days=HISTORY_DAYS - 1)).isoformat()
    hidden = ("events", "read")
    return [
        {"d": key, **{k: v for k, v in days[key].items() if k not in hidden}}
        for key in sorted(days)
        if first <= key <= today.isoformat()
    ]


def recent_events(days: Mapping[str, Any], today: date) -> list[dict[str, Any]]:
    """Events of yesterday and today; a night can be listed on both days."""
    seen: dict[str, dict[str, Any]] = {}
    for back in (1, 0):
        for event in days.get((today - timedelta(days=back)).isoformat(), {}).get("events", []):
            seen[event["start"]] = event
    return [seen[key] for key in sorted(seen)]


def trends(days: Mapping[str, Any], today: date, allowed: set[str]) -> dict[str, Any]:
    """Average of the last 7 full days against the 21 before."""
    result = {}
    for key, category in TRENDS.items():
        if category not in allowed:
            continue
        values = [days.get((today - timedelta(days=b)).isoformat(), {}).get(key) for b in range(1, HISTORY_DAYS)]
        recent, before = ([v for v in part if v is not None] for part in (values[:7], values[7:]))
        if len(recent) >= 4 and len(before) >= 7:
            result[key] = {
                "last_7_days_average": round(sum(recent) / len(recent)),
                "previous_3_weeks_average": round(sum(before) / len(before)),
            }
    return result

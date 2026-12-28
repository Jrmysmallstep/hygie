"""Local, deterministic reading of the day. No AI and no Home Assistant here."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

LEVELS = ("rest", "light", "moderate", "sustained")

HARD_LOAD = 200
HARD_AEROBIC_EFFECT = 4.0
LONG_BREAK_DAYS = 10


@dataclass(slots=True)
class Session:
    """One sport session, without its name or location."""

    type: str
    start: datetime
    minutes: float
    distance_km: float | None = None
    average_hr: float | None = None
    load: float | None = None
    aerobic_effect: float | None = None

    @property
    def hard(self) -> bool:
        return (self.load or 0) >= HARD_LOAD or (self.aerobic_effect or 0) >= HARD_AEROBIC_EFFECT


@dataclass(slots=True)
class Day:
    """What Hygie concludes from the sources."""

    level: str | None = None
    reasons: list[str] = field(default_factory=list)
    sessions: list[Session] = field(default_factory=list)
    sessions_7d: int | None = None
    minutes_7d: int | None = None
    load_7d: int | None = None
    days_since_session: int | None = None


def _number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number and abs(number) != float("inf") else None


def parse_sessions(raw: Any, tz: Any) -> list[Session]:
    """Read Garmin's activity list, newest first. Bad entries are skipped."""
    sessions = []
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, Mapping):
            continue
        try:
            start = datetime.fromisoformat(str(item.get("startTime") or item.get("startTimeLocal")))
        except ValueError:
            continue
        if start.tzinfo is None:
            start = start.replace(tzinfo=tz)
        distance = _number(item.get("distance"))
        seconds = _number(item.get("movingDuration")) or _number(item.get("duration")) or 0
        sessions.append(
            Session(
                type=str(item.get("activityType") or "other"),
                start=start,
                minutes=round(seconds / 60, 1),
                distance_km=round(distance / 1000, 1) if distance else None,
                average_hr=_number(item.get("averageHR")),
                load=_number(item.get("activityTrainingLoad")),
                aerobic_effect=_number(item.get("aerobicTrainingEffect")),
            )
        )
    return sorted(sessions, key=lambda s: s.start, reverse=True)


def analyse(
    values: Mapping[str, Any], sessions: list[Session] | None, now: datetime
) -> Day:
    """Turn readings into a suggested effort level, with the reasons for it."""
    day = Day(sessions=sessions or [])
    if sessions is not None:
        week = [s for s in sessions if timedelta(0) <= now - s.start <= timedelta(days=7)]
        day.sessions_7d = len(week)
        day.minutes_7d = round(sum(s.minutes for s in week))
        day.load_7d = round(sum(s.load or 0 for s in week))
        if sessions:
            # Calendar days, as people count them.
            last = sessions[0].start.astimezone(now.tzinfo).date()
            day.days_since_session = max(0, (now.date() - last).days)

    base = next(
        (
            (key, number)
            for key in ("training_readiness", "morning_training_readiness",
                        "body_battery_most_recent", "sleep_score")
            if (number := _number(values.get(key))) is not None
        ),
        None,
    )
    if base is None:
        return day

    level = 3 if base[1] >= 75 else 2 if base[1] >= 50 else 1 if base[1] >= 25 else 0
    day.reasons.append(f"{'high' if level == 3 else 'medium' if level == 2 else 'low'}_{_family(base[0])}")

    def cap(limit: int, reason: str) -> None:
        nonlocal level
        if level > limit:
            level = limit
        day.reasons.append(reason)

    recovery = _number(values.get("recovery_time"))  # minutes
    if recovery is not None and recovery > 24 * 60:
        cap(1, "recovery_time")
    elif recovery is not None and recovery > 12 * 60:
        cap(2, "recovery_time")

    hard = next((s for s in day.sessions if s.hard and s.start <= now), None)
    if hard and now - hard.start <= timedelta(hours=24):
        cap(1, "hard_session_24h")
    elif hard and now - hard.start <= timedelta(hours=48):
        cap(2, "hard_session_48h")

    sleep = _number(values.get("sleep_score"))
    if sleep is not None and sleep < 50:
        cap(1, "short_sleep")
    elif sleep is not None and sleep < 60:
        cap(2, "short_sleep")

    hrv = values.get("hrv_status")
    if hrv in ("low", "poor"):
        cap(1, "low_hrv")
    elif hrv == "unbalanced":
        cap(2, "low_hrv")

    if values.get("training_status") in ("overreaching", "strained"):
        cap(1, "overload")

    battery = _number(values.get("body_battery_most_recent"))
    if battery is not None and battery < 20 and base[0] != "body_battery_most_recent":
        cap(1, "empty_battery")

    if day.days_since_session is not None and day.days_since_session >= LONG_BREAK_DAYS:
        cap(2, "long_break")

    day.level = LEVELS[level]
    return day


def _family(key: str) -> str:
    return {"body_battery_most_recent": "battery", "sleep_score": "sleep"}.get(key, "readiness")


def training_load(attributes: Mapping[str, Any]) -> dict[str, Any]:
    """Garmin's short-term load, its usual range and the load focus.

    The app shows these, but Garmin Connect for Home Assistant only has them deep in
    the training status attributes. Anything unexpected is left out.
    """

    def first(*path: str) -> Mapping[str, Any]:
        node: Any = attributes
        for key in path:
            node = node.get(key) if isinstance(node, Mapping) else None
        devices = [d for d in node.values() if isinstance(d, Mapping)] if isinstance(node, Mapping) else []
        return next((d for d in devices if d.get("primaryTrainingDevice")), devices[0] if devices else {})

    status = first("mostRecentTrainingStatus", "latestTrainingStatusData")
    acute = status.get("acuteTrainingLoadDTO")
    acute = acute if isinstance(acute, Mapping) else {}
    balance = first("mostRecentTrainingLoadBalance", "metricsTrainingLoadBalanceDTOMap")
    result = {
        "acute": _number(acute.get("dailyTrainingLoadAcute")),
        "range_low": _number(acute.get("minTrainingLoadChronic")),
        "range_high": _number(acute.get("maxTrainingLoadChronic")),
    }
    found: dict[str, Any] = {key: round(value) for key, value in result.items() if value is not None}
    if isinstance(focus := balance.get("trainingBalanceFeedbackPhrase"), str):
        found["focus"] = focus.lower()
    return found

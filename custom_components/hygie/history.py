"""Past days: what the graphs, the timeline and the AI trends are made of."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import UTC, date, datetime, timedelta, tzinfo
from math import atan2, cos, hypot, sin, tau
from statistics import mean, stdev
from typing import Any

HISTORY_DAYS = 28
DAY_VERSION = 6  # raise it to read the past days again when parse_day keeps more
EVENT_TYPES = {
    "SLEEP": "sleep", "NAP": "nap", "ACTIVITY": "activity", "RECOVERY": "recovery", "STRESS": "stress",
}
SLEEP_STAGES = ("deep", "light", "rem", "awake")
# Common name -> AI category it belongs to.
TRENDS = {"steps": "activity", "sleep": "sleep", "rhr": "heart", "stress": "stress", "sedentary_minutes": "activity"}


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


def _official_sleep(events: list[dict[str, Any]], official: int | None) -> list[dict[str, Any]]:
    """Drop the dozes Garmin lists as sleep but leaves out of the night it announces.

    The official total runs from midnight to midnight: it tells a doze from a night, but it is
    not the length of the night, since the start of the next one may be in it.
    """
    slept = sum(e["minutes"] for e in events if e["type"] == "sleep")
    if not official or abs(slept - official) <= 10:
        return events
    return [e for e in events if e["type"] != "sleep" or e["minutes"] >= official / 2]


def night_minutes(day: Mapping[str, Any]) -> int:
    """Length of the night known for a day, 0 without one."""
    if not day.get("bed") or not day.get("wake"):
        return 0
    return round((datetime.fromisoformat(day["wake"]) - datetime.fromisoformat(day["bed"])).total_seconds() / 60)


def parse_day(answer: Any) -> dict[str, Any]:
    """Keep the few figures the card draws. Garmin returns nulls for days without a watch."""
    raw = answer.get("raw") if isinstance(answer, Mapping) else None
    if not isinstance(raw, Mapping):
        return {}
    official = round((_number(raw.get("sleepingSeconds")) or 0) / 60) or None
    events = _official_sleep(parse_events(raw.get("bodyBatteryActivityEventList")), official)
    moderate, vigorous = _number(raw.get("moderateIntensityMinutes")), _number(raw.get("vigorousIntensityMinutes"))
    sedentary = _number(raw.get("sedentarySeconds"))
    day = {
        "steps": _number(raw.get("totalSteps")),
        "steps_goal": _number(raw.get("dailyStepGoal")),
        "rhr": _number(raw.get("restingHeartRate")),
        "stress": _number(raw.get("averageStressLevel")),
        "bb_high": _number(raw.get("bodyBatteryHighestValue")),
        "bb_low": _number(raw.get("bodyBatteryLowestValue")),
        # Garmin counts a vigorous minute twice towards the weekly goal.
        "intensity": None if moderate is None and vigorous is None else (moderate or 0) + 2 * (vigorous or 0),
        "vigorous": vigorous,
        "sedentary_minutes": None if sedentary is None else round(sedentary / 60),
        "spo2": _number(raw.get("averageSpo2")),
        "resp": _number(raw.get("avgWakingRespirationValue")),
        "sleep": sum(e["minutes"] for e in events if e["type"] == "sleep") or None,
        "nap": sum(e["minutes"] for e in events if e["type"] == "nap") or None,
    }
    if night := max((e for e in events if e["type"] == "sleep"), key=lambda e: e["minutes"], default=None):
        day["bed"] = night["start"]
        day["wake"] = (datetime.fromisoformat(night["start"]) + timedelta(minutes=night["minutes"])).isoformat()
        day["gain"] = night.get("impact")
    elif official:
        day["asleep"] = official
        day["gain"] = _number(raw.get("bodyBatteryDuringSleep"))
    return {key: value for key, value in day.items() if value is not None} | {"events": events}


def merge_day(known: dict[str, Any], new: Mapping[str, Any]) -> None:
    """Add a fresh summary to a day. A night far shorter than the time slept that day was only a doze."""
    known.pop("asleep", None)
    if "bed" not in new and night_minutes(known) <= new.get("asleep", 0) / 2:
        for key in ("bed", "wake", "sleep", "gain", "room", "humid"):
            known.pop(key, None)
    known.update(new)
    settle_sleep(known)


def set_night(day: dict[str, Any], bed: datetime, wake: datetime) -> None:
    """A night found again."""
    day["bed"], day["wake"] = bed.astimezone(UTC).isoformat(), wake.astimezone(UTC).isoformat()
    day["sleep"] = night_minutes(day)


def settle_sleep(day: dict[str, Any]) -> None:
    """Count the time slept, as Garmin does, and not the time in bed, once it is known for this very night."""
    if not (slept := day.get("slept")) or not (length := night_minutes(day)):
        return
    bed, minutes = slept
    apart = abs((datetime.fromisoformat(bed) - datetime.fromisoformat(day["bed"])).total_seconds())
    if apart <= 1800 and length / 2 <= minutes <= length + 5:
        day["sleep"] = round(minutes)


def time_slept(stages: Iterable[list[Any]]) -> int:
    """Minutes asleep in the stages of a night."""
    return round(sum(end - start for start, end, stage in stages if stage != "awake") / 60)


def find_night(
    beds: Iterable[datetime], wakes: Iterable[datetime], day: date, minutes: int, tz: tzinfo
) -> tuple[datetime, datetime] | None:
    """Bed and wake times once announced for a day, if they roughly fit the time slept that day."""
    beds = list(beds)
    fitting = [
        (abs(length - minutes), bed, wake)
        for wake in wakes if wake.astimezone(tz).date() == day
        for bed in beds if minutes / 2 < (length := (wake - bed).total_seconds() / 60) <= minutes + 300
    ]
    return min(fitting)[1:] if fitting else None


def _instant(value: Any) -> datetime | None:
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            return None
    return value if isinstance(value, datetime) and value.tzinfo else None


def add_battery(known: Iterable[list[int]], samples: Any, now: datetime) -> list[list[int]]:
    """Body Battery of the last day, as [time, level]. Garmin only gives today: yesterday is kept from before."""
    new: list[list[int]] = sorted(
        [round(at.timestamp()), level]
        for item in (samples if isinstance(samples, list) else [])
        if isinstance(item, Mapping)
        and (at := _instant(item.get("time"))) and (level := _number(item.get("value"))) is not None and level <= 100
    )
    # On a flat stretch, only both ends matter.
    new = [
        point for i, point in enumerate(new)
        if i in (0, len(new) - 1) or not new[i - 1][1] == point[1] == new[i + 1][1]
    ]
    first, oldest = new[0][0] if new else float("inf"), now.timestamp() - 25 * 3600
    return [point for point in known if oldest <= point[0] < first] + [point for point in new if point[0] >= oldest]


def parse_stages(answer: Any) -> list[list[Any]]:
    """Sleep stages of one night, as [start, end, stage]."""
    raw = answer.get("stages") if isinstance(answer, Mapping) else None
    return sorted(
        [round(start.timestamp()), round(end.timestamp()), item["stage"]]
        for item in (raw if isinstance(raw, list) else [])
        if isinstance(item, Mapping) and item.get("stage") in SLEEP_STAGES
        and (start := _instant(item.get("start"))) and (end := _instant(item.get("end"))) and end > start
    )


def announced_night(answer: Any) -> tuple[list[datetime], list[datetime]]:
    """Bed and wake times Garmin gives for one night."""
    if not isinstance(answer, Mapping):
        return [], []
    bed, wake = (_instant(answer.get(key)) for key in ("sleep_start", "sleep_end"))
    return ([bed], [wake]) if bed and wake else ([], [])


def missing_days(days: Mapping[str, Any], today: date, now: datetime) -> list[date]:
    """Days still to fetch, latest first. A day is final once read after the next noon."""
    wanted = []
    for back in range(HISTORY_DAYS):
        day = today - timedelta(days=back)
        known = days.get(day.isoformat(), {})
        read = known.get("read")
        if read is None or known.get("v") != DAY_VERSION:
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


# key: (what a high value means, what a low value means, AI category)
_RECORDS = {
    "sleep": ("longest_night", "shortest_night", "sleep"),
    "sleep_score": ("best_sleep_score", "worst_sleep_score", "sleep"),
    "hrv": ("highest_hrv", "lowest_hrv", "recovery"),
    "rhr": ("highest_resting_heart_rate", "lowest_resting_heart_rate", "heart"),
}
RECORD_DAYS = 7


def records(days: Mapping[str, Any], today: date, allowed: set[str]) -> dict[str, int]:
    """What last night beat, and for how many days: an AI would make it up."""
    result = {}
    now = days.get(today.isoformat(), {})
    for key, (high, low, category) in _RECORDS.items():
        if category not in allowed or (value := now.get(key)) is None:
            continue
        past = [
            (back, other) for back in range(1, HISTORY_DAYS)
            if (other := days.get((today - timedelta(days=back)).isoformat(), {}).get(key)) is not None
        ]
        for name, reached in ((high, lambda other, v=value: other >= v), (low, lambda other, v=value: other <= v)):
            before = next((i for i, (_, other) in enumerate(past) if reached(other)), len(past))
            # Counted on nights that are really known, told in calendar days.
            if before >= RECORD_DAYS:
                result[name] = past[before][0] if before < len(past) else past[-1][0]
    return result


def public_history(days: Mapping[str, Any], today: date) -> list[dict[str, Any]]:
    """The last four weeks, oldest first, for the card."""
    first = (today - timedelta(days=HISTORY_DAYS - 1)).isoformat()
    hidden = ("events", "read", "v", "asked", "asleep", "slept")
    return [
        {"d": key, **{k: v for k, v in days[key].items() if k not in hidden}}
        for key in sorted(days)
        if first <= key <= today.isoformat()
    ]


def has_event(day: Mapping[str, Any], kind: str) -> bool:
    return any(event["type"] == kind for event in day.get("events", []))


def recent_events(days: Mapping[str, Any], today: date) -> list[dict[str, Any]]:
    """Events of yesterday and today; a night can be listed on both days."""
    seen: dict[str, dict[str, Any]] = {}
    for back in (1, 0):
        day = days.get((today - timedelta(days=back)).isoformat(), {})
        for event in day.get("events", []):
            seen[event["start"]] = event
        # The night is known from the sleep sensors before Garmin lists it as an event.
        if day.get("bed") and day.get("wake") and not has_event(day, "sleep"):
            seen[day["bed"]] = {"type": "sleep", "start": day["bed"], "minutes": night_minutes(day)} | (
                {"impact": day["gain"]} if day.get("gain") is not None else {}
            )
    return [seen[key] for key in sorted(seen)]


def with_sessions(events: list[dict[str, Any]], sessions: Iterable[Any], now: datetime) -> list[dict[str, Any]]:
    """Add the sessions Garmin has not placed on its own timeline yet."""
    placed = [datetime.fromisoformat(e["start"]) for e in events if e["type"] == "activity"]
    added = [
        {
            "type": "activity", "start": s.start.astimezone(UTC).isoformat(),
            "minutes": max(1, round(s.minutes)), "sport": s.type,
        }
        for s in sessions
        if timedelta(0) <= now - s.start <= timedelta(days=2)
        and not any(abs(s.start - start) <= timedelta(minutes=5) for start in placed)
    ]
    return sorted(events + added, key=lambda e: e["start"])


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


# --- compared with usual -------------------------------------------------

# key: (AI category, smallest half-width of the usual range, use yesterday's full day)
USUAL = {
    "rhr": ("heart", 2, False),
    "hrv": ("recovery", 4, False),
    "resp": ("heart", 1, True),
    "spo2": ("heart", 1, True),
    "sleep": ("sleep", 30, False),
    "stress": ("stress", 4, True),
}
USUAL_MIN_DAYS = 14


def compared_with_usual(days: Mapping[str, Any], today: date) -> dict[str, dict[str, Any]]:
    """Place the latest reading in the range of the previous weeks.

    The range is the mean plus or minus 1.5 standard deviations: about one day in
    seven falls outside by chance, so this is a pointer and not an alert.
    """
    result = {}
    for key, (_, floor, full_day) in USUAL.items():
        shift = 1 if full_day else 0
        value = days.get((today - timedelta(days=shift)).isoformat(), {}).get(key)
        before = [
            v for b in range(1 + shift, HISTORY_DAYS)
            if (v := days.get((today - timedelta(days=b)).isoformat(), {}).get(key)) is not None
        ]
        if value is None or len(before) < USUAL_MIN_DAYS:
            continue
        half = max(1.5 * stdev(before), floor)
        low, high = round(mean(before) - half), round(mean(before) + half)
        result[key] = {
            "value": value, "low": low, "high": high,
            "status": "low" if value < low else "high" if value > high else "usual",
        }
    return result


# --- nights --------------------------------------------------------------


def _clock(moment: str, tz: tzinfo) -> int:
    local = datetime.fromisoformat(moment).astimezone(tz)
    return local.hour * 60 + local.minute


def _average_clock(clocks: list[int]) -> tuple[float, float] | None:
    """Average time of day and how much it moves, in minutes.

    Times are points on a dial: an ordinary mean breaks wherever the count restarts,
    at midnight for most people and at noon for those who sleep in the morning.
    """
    angles = [clock / 1440 * tau for clock in clocks]
    x, y = mean(cos(a) for a in angles), mean(sin(a) for a in angles)
    if hypot(x, y) < 0.5:  # hours too scattered around the dial to have an average
        return None
    middle = atan2(y, x) / tau * 1440 % 1440
    return middle, mean(abs((clock - middle + 720) % 1440 - 720) for clock in clocks)


def regularity(days: Mapping[str, Any], today: date, tz: tzinfo) -> dict[str, Any]:
    """Usual bed and wake times of the last 7 nights, and how much they move."""
    nights = [
        n for b in range(7)
        if (n := days.get((today - timedelta(days=b)).isoformat(), {})).get("bed") and n.get("wake")
    ]
    if len(nights) < 4:
        return {}
    result = {}
    for key in ("bed", "wake"):
        if (average := _average_clock([_clock(n[key], tz) for n in nights])) is None:
            return {}
        usual = round(average[0]) % 1440
        result[key] = f"{usual // 60:02d}:{usual % 60:02d}"
        result[f"{key}_varies_by"] = round(average[1])
    return result


# name: (key kept for each night, smallest spread worth comparing)
BEDROOM = {"temperature": ("room", 1), "humidity": ("humid", 5)}
BEDROOM_MIN_NIGHTS = 14


def night_averages(
    days: Mapping[str, Any], hours: list[tuple[datetime, float]], field: str
) -> dict[str, float]:
    """Average bedroom reading of each night that has none yet."""
    found = {}
    for key, day in days.items():
        if field in day or not day.get("bed") or not day.get("wake"):
            continue
        bed, wake = (datetime.fromisoformat(day[k]) for k in ("bed", "wake"))
        inside = [value for start, value in hours if bed <= start + timedelta(minutes=30) < wake]
        if len(inside) >= 3:
            found[key] = round(mean(inside), 1)
    return found


def bedroom(
    days: Mapping[str, Any], today: date, name: str = "temperature",
    compared: tuple[str, ...] = ("sleep", "gain", "skin"),
) -> dict[str, Any]:
    """Compare the lower half of the nights with the higher half. No cause implied."""
    field, spread = BEDROOM[name]
    first = (today - timedelta(days=2 * HISTORY_DAYS)).isoformat()
    nights = sorted(
        (d for key, d in days.items() if key >= first and d.get(field) is not None and d.get("sleep")),
        key=lambda d: d[field],
    )
    result: dict[str, Any] = {"nights": len(nights)}
    if not nights:
        return result
    result |= {"lowest": nights[0][field], "highest": nights[-1][field]}
    if len(nights) < BEDROOM_MIN_NIGHTS or nights[-1][field] - nights[0][field] < spread:
        return result
    half = len(nights) // 2
    groups = {"low": nights[:half], "high": nights[-half:]}
    for group_name, group in groups.items():
        result[group_name] = {"average": round(mean(d[field] for d in group), 1)}
    # The extremes can differ while most nights are alike: then the halves prove nothing.
    alike = result["high"]["average"] - result["low"]["average"] < spread
    if alike:
        result["alike"] = True
    for key in compared:
        low, high = ([d[key] for d in g if d.get(key) is not None] for g in groups.values())
        if min(len(low), len(high)) < 6:
            continue
        digits = 1 if key == "skin" else None
        result["low"][key], result["high"][key] = round(mean(low), digits), round(mean(high), digits)
        error = (stdev(low) ** 2 / len(low) + stdev(high) ** 2 / len(high)) ** 0.5
        # Two standard errors: below that, the gap is likely noise.
        if not alike and error and abs(mean(low) - mean(high)) >= 2 * error:
            result.setdefault("clear", []).append(key)
    return result

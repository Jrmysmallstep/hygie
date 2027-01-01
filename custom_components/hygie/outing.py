"""The latest outing, and how it compares with earlier ones. No AI and no Home Assistant here."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import date, datetime, timedelta
from statistics import fmean, median
from typing import Any

from .analysis import _number, parse_sessions
from .sports import sport_of

KEPT_DAYS = 400
KEPT = 300
COMPARED_DAYS = 365
LATEST = 5  # similar outings compared with, the most recent ones
ENOUGH = 3  # outings of the same sport before saying what is usual
SHORTEST_KM = 0.5
DISTANCE_GAP = 0.15
CLIMB_GAP = 0.2
CLIMB_MARGIN = 40  # metres; a fifth of a small climb means nothing
HILLY = 8  # metres climbed per kilometre; below, climbing speed means nothing
RECORD_DAYS = 14
ROUTE_POINTS = 300
NEAR_START = 0.02  # degrees; a route that starts elsewhere belongs to another activity
# Lifts do the climbing there.
_LIFTED = ("alpine_skiing", "snowboarding")


def parse_outings(raw: Any, tz: Any) -> dict[str, dict[str, Any]]:
    """The activities recorded with GPS, by id. Neither their name nor their place is kept."""
    found = {}
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, Mapping) or item.get("activityId") is None or _number(item.get("startLatitude")) is None:
            continue
        if not (sessions := parse_sessions([item], tz)):
            continue
        session, metres = sessions[0], _number(item.get("distance")) or 0
        if metres < SHORTEST_KM * 1000 or session.minutes <= 0:
            continue
        sport = sport_of(session.type)
        zones = [round((_number(item.get(f"hrTimeInZone_{n}")) or 0) / 60, 1) for n in range(1, 6)]
        climb = None if sport in _LIFTED else _number(item.get("elevationGain"))
        found[str(item["activityId"])] = {
            "type": session.type, "sport": sport or session.type, "start": session.start.isoformat(),
            "minutes": session.minutes, "km": round(metres / 1000, 2),
            "climb": None if climb is None else round(climb),
            "hr": session.average_hr and round(session.average_hr), "load": session.load and round(session.load),
            "intensity": session.intensity, "zones": zones if any(zones) else None,
        }
    return found


def remember(known: Mapping[str, Any], found: Mapping[str, Any], today: date) -> dict[str, Any]:
    """Garmin only lists the last ten activities: keep each outing for later comparisons."""
    oldest = (today - timedelta(days=KEPT_DAYS)).isoformat()
    kept = [(key, one) for key, one in {**known, **found}.items() if one["start"][:10] >= oldest]
    return dict(sorted(kept, key=lambda pair: datetime.fromisoformat(pair[1]["start"]))[-KEPT:])


def _speed(one: Mapping[str, Any]) -> float:
    return one["km"] / one["minutes"] * 60


def _climbing(one: Mapping[str, Any]) -> float | None:
    """Metres climbed per hour, where the ground is hilly enough for it to mean something."""
    climb = one["climb"]
    return climb / one["minutes"] * 60 if climb and climb / one["km"] >= HILLY else None


def _similar(one: Mapping[str, Any], other: Mapping[str, Any]) -> bool:
    if abs(other["km"] - one["km"]) > DISTANCE_GAP * one["km"]:
        return False
    if one["climb"] is None or other["climb"] is None:
        return one["climb"] is other["climb"]
    return abs(other["climb"] - one["climb"]) <= max(CLIMB_GAP * one["climb"], CLIMB_MARGIN)


def compare(one: Mapping[str, Any], others: list[Mapping[str, Any]]) -> dict[str, Any] | None:
    """Similar outings tell about progress. Failing that, only say how this one differs from the usual."""
    start = datetime.fromisoformat(one["start"])
    since = [
        (start - datetime.fromisoformat(other["start"]), other) for other in others if other["sport"] == one["sport"]
    ]
    past = sorted(
        (pair for pair in since if timedelta(0) < pair[0] <= timedelta(days=COMPARED_DAYS)), key=lambda pair: pair[0]
    )
    similar = [other for _, other in past if _similar(one, other)][:LATEST]
    if not similar and len(past) < ENOUGH:
        return None
    against = similar or [other for _, other in past]

    def row(read: Callable[[Mapping[str, Any]], float | None], digits: int = 0) -> list[float] | None:
        now, before = read(one), [value for other in against if (value := read(other))]
        return [round(now, digits), round(fmean(before), digits)] if now and before else None

    rows = {"hr": row(lambda o: o["hr"]), "climbing": row(_climbing)}
    if similar:
        rows = {"speed": row(_speed, 2), **rows}
    result: dict[str, Any] = {
        "kind": "similar" if similar else "usual", "count": len(against),
        "rows": {key: value for key, value in rows.items() if value},
    }
    if not similar:
        result["size"] = round(one["km"] / median(other["km"] for other in against), 2)
        longer = next((gap.days for gap, other in past if other["km"] >= one["km"]), None)
        days = longer if longer is not None else past[-1][0].days
        if days >= RECORD_DAYS:
            result["longest_in_days"] = days
    return result


def simplify(points: Any) -> list[list[float]]:
    """A route light enough for the card: the points that give it its shape."""
    line = []
    for point in points if isinstance(points, list) else []:
        if not isinstance(point, Mapping):
            continue
        lat, lon = _number(point.get("lat")), _number(point.get("lon"))
        if lat is not None and lon is not None and -85 < lat < 85 and -180 <= lon <= 180 and (lat or lon):
            line.append([round(lat, 5), round(lon, 5)])
    if len(line) < 2:
        return []
    size = max(max(p[i] for p in line) - min(p[i] for p in line) for i in (0, 1))
    gap = size / 1000
    kept = line
    while len(kept := _keep(line, gap)) > ROUTE_POINTS:
        gap *= 1.5
    return kept


def _keep(line: list[list[float]], gap: float) -> list[list[float]]:
    """Douglas-Peucker, without recursion: a track can have thousands of points."""
    wanted, stack = {0, len(line) - 1}, [(0, len(line) - 1)]
    while stack:
        first, last = stack.pop()
        (ay, ax), (by, bx) = line[first], line[last]
        dy, dx = by - ay, bx - ax
        length = dy * dy + dx * dx
        far, at = gap * gap, None
        for index in range(first + 1, last):
            py, px = line[index][0] - ay, line[index][1] - ax
            along = min(1, max(0, (py * dy + px * dx) / length)) if length else 0
            distance = (py - along * dy) ** 2 + (px - along * dx) ** 2
            if distance > far:
                far, at = distance, index
        if at is not None:
            wanted.add(at)
            stack += [(first, at), (at, last)]
    return [line[index] for index in sorted(wanted)]


def route_of(activity: Mapping[str, Any], points: Any) -> list[list[float]]:
    """The route, unless it still is the one of another activity."""
    line = simplify(points)
    lat, lon = _number(activity.get("startLatitude")), _number(activity.get("startLongitude"))
    if line and lat is not None and lon is not None and (
        abs(line[0][0] - lat) > NEAR_START or abs(line[0][1] - lon) > NEAR_START
    ):
        return []
    return line


def latest(outings: Mapping[str, Any]) -> str | None:
    """The id of the most recent outing."""
    return next(reversed(outings), None) if outings else None


def describe(outings: Mapping[str, Any]) -> dict[str, Any] | None:
    """What the card shows."""
    if (key := latest(outings)) is None:
        return None
    one = outings[key]
    return {
        **{name: one[name] for name in ("type", "sport", "start", "minutes", "km", "climb", "hr", "load", "zones")},
        "speed": round(_speed(one), 2),
        "comparison": compare(one, [other for other_key, other in outings.items() if other_key != key]),
    }


def for_ai(outings: Mapping[str, Any], tz: Any) -> dict[str, Any] | None:
    """The same facts in words. No name, no place, no route."""
    if (shown := describe(outings)) is None:
        return None
    minutes, climb = round(shown["minutes"]), shown["climb"]
    hilly = bool(climb and climb / shown["km"] >= HILLY)
    facts: dict[str, Any] = {
        "sport": shown["sport"],
        "date": datetime.fromisoformat(shown["start"]).astimezone(tz).strftime("%A %Y-%m-%d %H:%M"),
        "distance": f"{shown['km']:.1f} km",
        "duration": f"{minutes // 60} h {minutes % 60:02d}" if minutes >= 60 else f"{minutes} min",
        "climb": None if climb is None else f"{climb} m", "ground": "hilly" if hilly else "flat or rolling",
        "average_speed": f"{shown['speed']:.1f} km/h",
        "average_heart_rate": shown["hr"] and f"{shown['hr']} bpm",
        "training_load": shown["load"], "intensity": outings[latest(outings)]["intensity"],
        "minutes_in_heart_rate_zones_1_to_5": shown["zones"] and [round(zone) for zone in shown["zones"]],
    }
    found = shown["comparison"]
    if found is None:
        facts["comparison"] = "no comparable outing yet"
    else:
        names = {"speed": ("average_speed", "km/h", 1), "hr": ("average_heart_rate", "bpm", 0),
                 "climbing": ("metres_climbed_per_hour", "m/h", 0)}
        similar = found["kind"] == "similar"
        facts["comparison"] = {
            "with": f"{found['count']} earlier outings of the same sport, "
            + ("of similar distance and climb" if similar else "but of different distance or climb: no progress can be concluded"),
            **{
                names[key][0]: f"{now:.{names[key][2]}f} {names[key][1]} now, {before:.{names[key][2]}f} on average before"
                for key, (now, before) in found["rows"].items()
            },
        }
        if not similar:
            facts["comparison"]["distance_compared_with_usual"] = f"{found['size']:g} times"
            if "longest_in_days" in found:
                facts["comparison"]["longest_outing_in_days"] = found["longest_in_days"]
    return {key: value for key, value in facts.items() if value is not None}

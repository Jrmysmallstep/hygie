"""The sports Hygie may suggest, and how Garmin names them. No Home Assistant here."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import date
import re
from typing import Any

OUTDOOR, INDOOR, EITHER = "outdoor", "indoor", "indoor or outdoor"

# In the order of the list. What may be suggested when it rains depends on the place.
SPORTS = {
    "walking": OUTDOOR, "hiking": OUTDOOR, "running": OUTDOOR, "trail_running": OUTDOOR,
    "road_cycling": OUTDOOR, "mountain_biking": OUTDOOR, "gravel_cycling": OUTDOOR, "e_bike": OUTDOOR,
    "e_mountain_bike": OUTDOOR, "indoor_cycling": INDOOR,
    "strength_training": INDOOR, "hiit": INDOOR, "crossfit": INDOOR, "elliptical": INDOOR, "stair_climbing": INDOOR,
    "indoor_rowing": INDOOR, "yoga": INDOOR, "pilates": INDOOR, "dance": INDOOR,
    "swimming": EITHER, "paddleboarding": OUTDOOR, "surfing": OUTDOOR, "kitesurfing": OUTDOOR,
    "windsurfing": OUTDOOR, "sailing": OUTDOOR,
    "alpine_skiing": OUTDOOR, "cross_country_skiing": OUTDOOR, "ski_touring": OUTDOOR, "snowboarding": OUTDOOR,
    "snowshoeing": OUTDOOR, "ice_skating": EITHER,
    "tennis": EITHER, "padel": EITHER, "badminton": INDOOR, "squash": INDOOR, "table_tennis": INDOOR,
    "soccer": OUTDOOR, "basketball": EITHER, "volleyball": EITHER, "climbing": EITHER, "golf": OUTDOOR,
    "skating": OUTDOOR,
}

# The first match wins. A type that is not here is left out rather than guessed.
_GARMIN = [
    (re.compile(pattern), sport)
    for pattern, sport in (
        (r"e_?bike.*mountain|e_?mtb|mountain.*e_?bike", "e_mountain_bike"), (r"e_?bik", "e_bike"),
        (r"mountain_bik|downhill_bik|enduro|mtb", "mountain_biking"), (r"gravel|cyclocross", "gravel_cycling"),
        (r"indoor_cycling|virtual_ride|spin", "indoor_cycling"), (r"hand_?cycl|motor", ""),
        (r"cycling|biking|bmx", "road_cycling"),
        (r"trail_run|ultra_run", "trail_running"), (r"run", "running"),
        (r"snow_?shoe", "snowshoeing"), (r"hik", "hiking"), (r"walk", "walking"),
        (r"strength", "strength_training"), (r"hiit", "hiit"), (r"crossfit", "crossfit"),
        (r"elliptical", "elliptical"), (r"stair|floor_climb", "stair_climbing"), (r"indoor_row", "indoor_rowing"),
        (r"yoga", "yoga"), (r"pilates", "pilates"), (r"danc", "dance"),
        (r"swim", "swimming"), (r"paddleboard", "paddleboarding"), (r"kite", "kitesurfing"),
        (r"windsurf", "windsurfing"), (r"surf", "surfing"), (r"sail", "sailing"),
        (r"cross_country_ski|skate_ski", "cross_country_skiing"), (r"backcountry", "ski_touring"),
        (r"resort_ski|alpine|downhill_ski", "alpine_skiing"), (r"snowboard", "snowboarding"),
        (r"inline|roller|skateboard", "skating"), (r"skat", "ice_skating"),
        (r"table_tennis", "table_tennis"), (r"padd?el(?!_?ball)", "padel"), (r"tennis", "tennis"),
        (r"badminton", "badminton"), (r"squash", "squash"), (r"soccer", "soccer"), (r"basketball", "basketball"),
        (r"volleyball", "volleyball"), (r"climb|boulder", "climbing"), (r"golf", "golf"),
    )
]


def sport_of(garmin_type: str) -> str | None:
    """The sport of the list a Garmin activity belongs to."""
    return next((sport for pattern, sport in _GARMIN if pattern.search(garmin_type.lower())), None) or None


def seen_sports(known: Mapping[str, str], sessions: Iterable[Any], tz: Any) -> dict[str, str]:
    """Every sport practised so far, with its latest day. Garmin only lists the last ten sessions."""
    seen = dict(known)
    for session in sessions:
        if sport := sport_of(session.type):
            day = session.start.astimezone(tz).date().isoformat()
            seen[sport] = max(day, seen.get(sport, day))
    return seen


def clean(chosen: Iterable[Any]) -> list[str]:
    """A typed sport is free text: keep it short, and once."""
    names = (" ".join(str(name).split())[:40] for name in chosen)
    return list(dict.fromkeys(name for name in names if name))[:30]


def favourites(
    chosen: Iterable[str] | None, known: Iterable[str], seen: Mapping[str, str], today: date, dates: bool
) -> list[dict[str, Any]]:
    """What may be suggested: the chosen sports, and those started since the choice was made.

    Without permission to send the sessions, only what the person typed or picked is used.
    """
    names = list(chosen or [])
    if dates:
        names += [sport for sport in seen if sport not in names and sport not in known]
    result = []
    for name in names:
        item: dict[str, Any] = {"sport": name}
        if name in SPORTS:
            item["where"] = SPORTS[name]
        if dates and name in seen:
            item["days_since_last_time"] = max(0, (today - date.fromisoformat(seen[name])).days)
        result.append(item)
    return result

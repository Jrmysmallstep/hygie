"""Build the request sent to the AI. Only what the user allowed goes in."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime
import json
from typing import Any

from .analysis import Day
from .const import CATEGORIES, REPORT_ACTIVITY, REPORT_WEEKLY

_TASK = {
    "fr": {
        "morning": "Rédige le rapport du matin : la nuit, la récupération, puis une suggestion de séance pour aujourd'hui.",
        "activity": "Une séance vient de se terminer. Commente-la au regard des séances précédentes et de la récupération, puis conseille pour les prochaines 24 à 48 heures.",
        "weekly": "Rédige le bilan de la semaine : sport, récupération et tendances, puis deux ou trois conseils concrets pour la semaine suivante.",
        "manual": "Fais le point sur la forme actuelle et propose quoi faire dans les prochaines heures.",
    },
    "en": {
        "morning": "Write the morning report: the night, recovery, then a suggested session for today.",
        "activity": "A session has just ended. Comment on it given earlier sessions and recovery, then advise for the next 24 to 48 hours.",
        "weekly": "Write the weekly review: sport, recovery and trends, then two or three concrete tips for next week.",
        "manual": "Summarise current form and suggest what to do in the next few hours.",
    },
}
_RULES = {
    "fr": (
        "Réponds en français, en tutoyant, en {words} mots au maximum, en texte simple sans titre ni mise en forme. "
        "Utilise uniquement les données ci-dessous : n'invente aucun chiffre et signale ce qui manque si c'est important. "
        "Ne pose aucun diagnostic, ne parle ni de maladie ni de traitement. "
        "Une mesure isolée de montre peut être fausse : ne dramatise pas. "
        "Ta suggestion ne doit pas être plus intense que « suggested_effort »."
    ),
    "en": (
        "Answer in English, in at most {words} words, as plain text without headings or formatting. "
        "Use only the data below: never invent a number, and mention what is missing if it matters. "
        "Give no diagnosis and do not mention illness or treatment. "
        "A single watch reading can be wrong: do not dramatise. "
        "Your suggestion must not be more intense than suggested_effort."
    ),
}


def build_data(
    values: Mapping[str, Any],
    units: Mapping[str, str | None],
    day: Day,
    categories: Iterable[str],
    weight_trend: float | None,
    now: datetime,
) -> dict[str, Any]:
    """Collect the allowed readings. Names, places and GPS never go in."""
    allowed = set(categories)
    data: dict[str, Any] = {"now": now.strftime("%A %Y-%m-%d %H:%M"), "suggested_effort": day.level}
    for category, keys in CATEGORIES.items():
        if category not in allowed:
            continue
        block = {}
        for key in keys:
            if (value := values.get(key)) is not None:
                unit = units.get(key)
                block[key] = f"{value} {unit}" if unit else value
        if category == "body" and weight_trend is not None:
            block["weight_change_30_days"] = f"{weight_trend:+.1f} kg"
        if block:
            data[category] = block
    if "training" in allowed:
        data["last_7_days"] = {
            "sessions": day.sessions_7d, "minutes": day.minutes_7d, "training_load": day.load_7d,
        }
        data["days_since_last_session"] = day.days_since_session
        data["recent_sessions"] = [
            {
                "type": s.type,
                "date": s.start.astimezone(now.tzinfo).strftime("%Y-%m-%d %H:%M"),
                "minutes": round(s.minutes),
                "distance_km": s.distance_km,
                "average_hr": s.average_hr,
                "training_load": round(s.load) if s.load else None,
                "aerobic_effect_out_of_5": round(s.aerobic_effect, 1) if s.aerobic_effect else None,
            }
            for s in day.sessions[:5]
        ]
    return data


def build_instructions(kind: str, data: Mapping[str, Any], language: str) -> str:
    """Write the full prompt."""
    lang = "fr" if language.startswith("fr") else "en"
    words = 180 if kind == REPORT_WEEKLY else 90 if kind == REPORT_ACTIVITY else 120
    return (
        f"{_TASK[lang][kind]}\n{_RULES[lang].format(words=words)}\n\n"
        f"{json.dumps(data, ensure_ascii=False, indent=1)}"
    )

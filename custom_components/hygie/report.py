"""Build the request sent to the AI. Only what the user allowed goes in."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime
import json
from typing import Any

from .analysis import Day
from .const import CATEGORIES, INSIGHTS, REPORT_ACTIVITY, REPORT_MIDDAY, REPORT_WEEKLY

_TASK = {
    "fr": {
        "morning": "Rédige le rapport du matin : la nuit, la récupération, puis une suggestion de séance pour aujourd'hui.",
        "midday": "Rédige le point de la mi-journée : l'énergie qui reste et l'activité depuis ce matin, puis un conseil pour l'après-midi. Ne raconte pas la nuit à nouveau.",
        "evening": "Rédige le bilan du soir : ce que la journée a demandé, l'activité et le stress, puis un conseil pour la soirée et le coucher. Ne propose pas de séance pour ce soir.",
        "activity": "Une séance vient de se terminer. Commente-la au regard des séances précédentes et de la récupération, puis conseille pour les prochaines 24 à 48 heures.",
        "weekly": "Rédige le bilan de la semaine : sport, récupération et tendances, puis deux ou trois conseils concrets pour la semaine suivante.",
        "manual": "Fais le point sur la forme actuelle et propose quoi faire dans les prochaines heures.",
    },
    "en": {
        "morning": "Write the morning report: the night, recovery, then a suggested session for today.",
        "midday": "Write the midday update: the energy left and the activity since this morning, then one tip for the afternoon. Do not describe the night again.",
        "evening": "Write the evening review: what the day demanded, activity and stress, then one tip for the evening and bedtime. Do not suggest a session for tonight.",
        "activity": "A session has just ended. Comment on it given earlier sessions and recovery, then advise for the next 24 to 48 hours.",
        "weekly": "Write the weekly review: sport, recovery and trends, then two or three concrete tips for next week.",
        "manual": "Summarise current form and suggest what to do in the next few hours.",
    },
}
_RULES = {
    "fr": (
        "Réponds en français, en tutoyant, en {words} mots au maximum, en texte simple sans titre ni mise en forme. "
        "Utilise uniquement les données ci-dessous, sans inventer de chiffre ni réclamer de données absentes. "
        "Ne récite pas les chiffres : retiens les deux ou trois qui comptent et explique ce qu'ils changent pour la suite. "
        "« compared_with_usual_range » compare à la plage habituelle de la personne : un écart isolé est banal. "
        "Une comparaison entre l'air de la chambre et le sommeil n'est pas une preuve : reste prudent, et n'en tire rien si « alike » est vrai. "
        "Écris les durées en heures et minutes, et garde le terme « Body Battery ». Une sieste (nap_time) compte dans le repos du jour. "
        "Tiens compte de l'heure : après 20 h, conseille pour la soirée et le lendemain, jamais une séance le soir même. "
        "Reste factuel et mesuré : pas de superlatif, et pas de conclusion générale sur la santé à partir d'une seule mesure. Ne pose aucun diagnostic. Face à une mesure inhabituelle, ne l'interprète pas, n'alarme pas et ne rassure pas non plus. "
        "Ta suggestion ne doit pas être plus intense que « suggested_effort »."
    ),
    "en": (
        "Answer in English, in at most {words} words, as plain text without headings or formatting. "
        "Use only the data below, without inventing numbers or asking for missing data. "
        "Do not recite the figures: pick the two or three that matter and explain what they change. "
        "compared_with_usual_range compares with the person's own usual range: a single deviation is common. "
        "A link between bedroom air and sleep proves nothing: stay cautious, and conclude nothing from it when alike is true. "
        "Write durations in hours and minutes, and keep the term Body Battery. A nap (nap_time) counts towards the day's rest. "
        "Mind the time: after 8 pm, advise for the evening and the next day, never a session that same evening. "
        "Stay factual and measured: no superlatives, and no general conclusion about health from a single reading. Give no diagnosis. If a reading is unusual, do not interpret it, and neither alarm nor reassure. "
        "Your suggestion must not be more intense than suggested_effort."
    ),
}


def _readable(value: Any, unit: str | None) -> Any:
    """Write durations the way people read them."""
    if unit == "min" and isinstance(value, int | float) and value >= 60:
        return f"{int(value // 60)} h {round(value % 60):02d}"
    return f"{value:g} {unit}" if unit and isinstance(value, int | float) else value


def build_data(
    values: Mapping[str, Any],
    units: Mapping[str, str | None],
    day: Day,
    categories: Iterable[str],
    weight_trend: float | None,
    load: Mapping[str, Any],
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
                block[key] = _readable(value, units.get(key))
        if category == "body" and weight_trend is not None:
            block["weight_change_30_days"] = f"{weight_trend:+.1f} kg"
        if block:
            data[category] = block
    if "training" in allowed:
        data["last_7_days"] = {
            "sessions": day.sessions_7d, "minutes": day.minutes_7d, "training_load": day.load_7d,
        }
        if load:
            data["garmin_training_load"] = dict(load)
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


_INSIGHT = {
    "fr": (
        "Remplis aussi les champs demandés pour chaque thème : une seule phrase de 18 mots au plus, "
        "qui dit ce que la mesure implique, sans répéter le rapport ni énumérer des chiffres."
    ),
    "en": (
        "Also fill in the field requested for each topic: a single sentence of at most 18 words "
        "saying what the reading implies, without repeating the report or listing figures."
    ),
}


def build_structure(data: Mapping[str, Any]) -> dict[str, Any]:
    """Ask for the report and one sentence per topic that has data, in one call."""
    text = {"selector": {"text": {"multiline": True}}}
    return {"report": {**text, "description": "The full report", "required": True}} | {
        topic: {**text, "description": f"One sentence about {topic}", "required": False}
        for topic in INSIGHTS
        if topic in data
    }


def parse_answer(answer: Any) -> tuple[str, dict[str, str]]:
    """Return the report and the sentences. Plain text is accepted too."""
    if not isinstance(answer, Mapping):
        return str(answer or "").strip(), {}
    insights = {
        topic: text.strip()[:240]
        for topic in INSIGHTS
        if isinstance(text := answer.get(topic), str) and text.strip()
    }
    return str(answer.get("report") or "").strip(), insights


def build_instructions(
    kind: str, data: Mapping[str, Any], language: str, insights: bool = False
) -> str:
    """Write the full prompt."""
    lang = "fr" if language.startswith("fr") else "en"
    words = 180 if kind == REPORT_WEEKLY else 90 if kind in (REPORT_ACTIVITY, REPORT_MIDDAY) else 120
    return (
        f"{_TASK[lang][kind]}\n{_RULES[lang].format(words=words)}\n"
        f"{_INSIGHT[lang] if insights else ''}\n\n"
        f"{json.dumps(data, ensure_ascii=False, indent=1)}"
    )

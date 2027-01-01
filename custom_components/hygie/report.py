"""Build the request sent to the AI. Only what the user allowed goes in."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime, timedelta
import json
from typing import Any

from .analysis import Day
from .const import CATEGORIES, INSIGHTS, REPORT_ACTIVITY, REPORT_MIDDAY, REPORT_OUTING, REPORT_WEEKLY, TONE_COACH, TONE_NEUTRAL

_TASK = {
    "fr": {
        "morning": "Rédige le rapport du matin : la nuit, la récupération, puis une suggestion de séance pour aujourd'hui.",
        "midday": "Rédige le point de la mi-journée : l'énergie qui reste et l'activité depuis ce matin, puis un conseil pour l'après-midi. Ne raconte pas la nuit à nouveau.",
        "evening": "Rédige le bilan du soir : ce que la journée a demandé, l'activité et le stress, puis un conseil pour la soirée et le coucher. Ne propose pas de séance pour ce soir.",
        "activity": "Une séance vient de se terminer. Commente-la au regard des séances précédentes et de la récupération, puis conseille pour les prochaines 24 à 48 heures.",
        "weekly": "Rédige le bilan de la semaine : sport, récupération et tendances, puis deux ou trois conseils concrets pour la semaine suivante.",
        "manual": "Fais le point sur la forme actuelle et propose quoi faire dans les prochaines heures.",
        "outing": "Analyse la sortie décrite dans « outing ».",
    },
    "en": {
        "morning": "Write the morning report: the night, recovery, then a suggested session for today.",
        "midday": "Write the midday update: the energy left and the activity since this morning, then one tip for the afternoon. Do not describe the night again.",
        "evening": "Write the evening review: what the day demanded, activity and stress, then one tip for the evening and bedtime. Do not suggest a session for tonight.",
        "activity": "A session has just ended. Comment on it given earlier sessions and recovery, then advise for the next 24 to 48 hours.",
        "weekly": "Write the weekly review: sport, recovery and trends, then two or three concrete tips for next week.",
        "manual": "Summarise current form and suggest what to do in the next few hours.",
        "outing": "Analyse the outing described in the outing data.",
    },
}
_RULES = {
    "fr": (
        "Réponds en français, en tutoyant, en {words} mots au maximum, en texte simple sans titre ni mise en forme. "
        "Utilise uniquement les données ci-dessous, sans inventer de chiffre ni réclamer de données absentes. "
        "Ne récite pas les chiffres : retiens les deux ou trois qui comptent et explique ce qu'ils changent pour la suite. "
        "« compared_with_usual_range » compare à la plage habituelle de la personne : un écart isolé est banal. "
        "Une comparaison entre l'air de la chambre et le sommeil n'est pas une preuve : reste prudent, et n'en tire rien si « alike » est vrai. "
        "Écris les durées en heures et minutes, garde le terme « Body Battery », et appelle « training_readiness » la « préparation à l'entraînement », jamais la disponibilité. Une sieste (nap_time) compte dans le repos du jour. "
        "Tiens compte de l'heure : après 20 h, conseille pour la soirée et le lendemain, jamais une séance le soir même. "
        "Ne tire pas de conclusion générale sur la santé à partir d'une seule mesure. Ne pose aucun diagnostic. Face à une mesure inhabituelle, ne l'interprète pas, n'alarme pas et ne rassure pas non plus. "
        "Ta suggestion ne doit pas être plus intense que « suggested_effort ». Toute séance proposée a une durée en minutes."
    ),
    "en": (
        "Answer in English, in at most {words} words, as plain text without headings or formatting. "
        "Use only the data below, without inventing numbers or asking for missing data. "
        "Do not recite the figures: pick the two or three that matter and explain what they change. "
        "compared_with_usual_range compares with the person's own usual range: a single deviation is common. "
        "A link between bedroom air and sleep proves nothing: stay cautious, and conclude nothing from it when alike is true. "
        "Write durations in hours and minutes, and keep the term Body Battery. A nap (nap_time) counts towards the day's rest. "
        "Mind the time: after 8 pm, advise for the evening and the next day, never a session that same evening. "
        "Draw no general conclusion about health from a single reading. Give no diagnosis. If a reading is unusual, do not interpret it, and neither alarm nor reassure. "
        "Your suggestion must not be more intense than suggested_effort. Every session you suggest has a duration in minutes."
    ),
}

_TONE = {
    "fr": {
        TONE_NEUTRAL: "Reste factuel et mesuré : pas de superlatif.",
        TONE_COACH: (
            "Adopte le ton d'un coach qui connaît bien la personne : direct, chaleureux, vivant. "
            "Ouvre sur ton avis, clair et tranché, jamais sur une salutation ni sur une liste de mesures. "
            "Chaque conseil est précis : quoi faire, combien de temps, à quel moment, et pourquoi, d'après « why_this_effort ». "
            "Félicite quand c'est mérité, et dis franchement quand il vaut mieux lever le pied. "
            "« records_in_days » contient les seuls records vrais, avec leur nombre de jours : n'en annonce aucun autre, et garde les superlatifs pour eux ou pour une récupération vraiment haute. "
            "Un point d'exclamation au plus. Commence autrement que « previous_opening ». "
            "Ce ton s'arrête devant une mesure inhabituelle : là, reste sobre. "
            "Deux exemples pour le ton seulement, aux faits inventés : n'en reprends ni les faits ni les phrases. "
            "Exemple 1 : « Nuit courte : aujourd'hui, on bouge sans forcer. Sors marcher 40 minutes ce matin, avant la pluie. Et ce soir, au lit plus tôt : c'est le sommeil qui te manque, pas l'entraînement. » "
            "Exemple 2 : « Feu vert ! Tes jambes ont eu deux jours pour récupérer, c'est le moment d'en profiter : 1 h de vélo à bon rythme cet après-midi. Garde quand même une marge, la semaine n'est pas finie. »"
        ),
    },
    "en": {
        TONE_NEUTRAL: "Stay factual and measured: no superlatives.",
        TONE_COACH: (
            "Take the tone of a coach who knows the person well: direct, warm, lively. "
            "Open with your opinion, clear and decided, never with a greeting or a list of readings. "
            "Every tip is specific: what to do, for how long, when, and why, from why_this_effort. "
            "Praise when it is deserved, and say frankly when it is better to ease off. "
            "records_in_days holds the only true records, with their number of days: announce no other, and keep superlatives for them or for a truly high recovery. "
            "One exclamation mark at most. Start differently from previous_opening. "
            "This tone stops at an unusual reading: there, stay sober. "
            "Two examples for the tone only, with invented facts: reuse neither the facts nor the sentences. "
            "Example 1: 'Short night, so today we move without pushing. Go for a 40-minute walk this morning, before the rain. And get to bed earlier tonight: it is sleep you are missing, not training.' "
            "Example 2: 'Green light! Your legs have had two days to recover, so make the most of it: 1 hour on the bike at a good pace this afternoon. Keep something in reserve, the week is not over.'"
        ),
    },
}
_GOAL = {
    "fr": {
        "stay_active": "Son objectif est de rester actif : privilégie la régularité et le plaisir, sans chercher la performance.",
        "improve": "Son objectif est de progresser : aide à doser et à varier les intensités sur la semaine, sans dépasser l'effort conseillé.",
        "ease_back": "Son objectif est de reprendre en douceur : des séances courtes et faciles, et une progression lente.",
    },
    "en": {
        "stay_active": "Their goal is to stay active: favour regularity and enjoyment, not performance.",
        "improve": "Their goal is to improve: help balance and vary intensity over the week, without exceeding the suggested effort.",
        "ease_back": "Their goal is to ease back into sport: short, easy sessions and slow progress.",
    },
}
_SPORTS = {
    "fr": (
        "Si tu proposes une séance, choisis le sport dans « favourite_sports », selon l'effort conseillé et les dernières séances, et nomme-le en français courant. "
        "De temps en temps, propose un de ces sports qui n'a pas été pratiqué depuis longtemps. "
        "Ne propose un sport de neige ou de mer que si la saison s'y prête, sans supposer que la neige ou la mer est à portée."
    ),
    "en": (
        "If you suggest a session, pick the sport from favourite_sports, given the suggested effort and recent sessions, and name it in plain English. "
        "Now and then, suggest one of these sports that has not been done for a long time. "
        "Suggest a snow or sea sport only in season, without assuming that snow or the sea is within reach."
    ),
}
_WEATHER = {
    "fr": (
        "« weather » et la tombée de la nuit ne servent qu'à décider entre dehors et dedans, puis à choisir l'heure d'une sortie. "
        "S'il reste un bon créneau dehors, propose-le pour un sport d'extérieur (« where »). Sinon, avec de la pluie, du vent fort, du gel ou une forte chaleur, propose un sport d'intérieur. "
        "La météo ne gêne jamais une séance en intérieur : ne lui fixe pas d'heure à cause de la pluie ou du vent. N'en parle que si cela change ton conseil."
    ),
    "en": (
        "Weather and nightfall only serve to decide between outdoors and indoors, then to choose the time of an outing. "
        "If a good outdoor slot is left, suggest it for an outdoor sport (see where). Otherwise, with rain, strong wind, frost or great heat, suggest an indoor sport. "
        "The weather never gets in the way of an indoor session: do not set its time because of rain or wind. Mention it only if it changes your advice."
    ),
}


# Hygie does the sums; the AI only puts them into words.
_OUTING = {
    "fr": (
        "Pour « outing » : dis ce que cette sortie a demandé, ce que montre la comparaison, puis quoi faire ensuite. "
        "La comparaison est calculée : n'en fais aucune autre, et n'y ajoute aucun chiffre. "
        "Si « with » annonce des sorties proches, une vitesse plus haute avec un pouls égal ou plus bas est un bon signe, jamais une preuve : le terrain, le vent et la chaleur comptent aussi. "
        "Si les sorties sont de distance ou de dénivelé différents, ne parle ni de progrès ni de baisse : situe seulement la sortie, et pour une grande sortie, parle d'endurance et de récupération. "
        "Une vitesse plus basse sur une sortie plus longue ou plus pentue est normale. Sans sortie comparable, dis-le en quelques mots."
    ),
    "en": (
        "For the outing: say what it demanded, what the comparison shows, then what to do next. "
        "The comparison is already worked out: make no other, and add no figure to it. "
        "If 'with' announces similar outings, a higher speed at an equal or lower heart rate is a good sign, never a proof: ground, wind and heat matter too. "
        "If the outings differ in distance or climb, speak neither of progress nor of decline: only put the outing in context, and for a big one, speak of endurance and recovery. "
        "A lower speed on a longer or steeper outing is normal. Without a comparable outing, say so in a few words."
    ),
}
_OUTING_FIELD = {
    "fr": "Écris cette analyse dans le champ « outing », en 70 mots au plus, et ne la répète pas dans le rapport.",
    "en": "Write this analysis in the outing field, in at most 70 words, and do not repeat it in the report.",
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
                "intensity": s.intensity,
                "aerobic_effect_out_of_5": round(s.aerobic_effect, 1) if s.aerobic_effect else None,
            }
            for s in day.sessions[:5]
        ]
    return data


def forecast(
    items: Any, attributes: Mapping[str, Any], now: datetime, *, hourly: bool, days: int
) -> dict[str, Any] | None:
    """Keep the hours one may go out, or a line per day. Only known fields go in."""
    units = {
        "temperature": attributes.get("temperature_unit"), "templow": attributes.get("temperature_unit"),
        "precipitation": attributes.get("precipitation_unit"), "precipitation_probability": "%",
        "wind_speed": attributes.get("wind_speed_unit"),
    }
    names = {"templow": "lowest_temperature", "precipitation_probability": "chance_of_rain", "wind_speed": "wind"}
    # In the evening, the next session is tomorrow's.
    day = now.date() + timedelta(days=now.hour >= 18)
    kept = []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, Mapping):
            continue
        try:
            at = datetime.fromisoformat(str(item.get("datetime")))
        except ValueError:
            continue
        at = at.astimezone(now.tzinfo) if at.tzinfo else at.replace(tzinfo=now.tzinfo)
        if hourly:
            if at.date() != day or not 6 <= at.hour <= 21 or at < now - timedelta(hours=1) or at.hour % 2:
                continue
            line = {"at": at.strftime("%H:%M")}
        elif not 0 <= (at.date() - now.date()).days < days:
            continue
        else:
            line = {"day": at.strftime("%A")}
        if isinstance(condition := item.get("condition"), str):
            line["sky"] = condition[:20]
        for key, unit in units.items():
            value = item.get(key)
            if isinstance(value, int | float) and not isinstance(value, bool):
                line[names.get(key, key)] = f"{value:g} {unit or ''}".strip()
        kept.append(line)
    if not kept:
        return None
    return {("today" if day == now.date() else "tomorrow") if hourly else "days": kept}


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


def build_structure(data: Mapping[str, Any], insights: bool = True) -> dict[str, Any]:
    """Ask for the report, the outing and one sentence per topic that has data, in one call."""
    text = {"selector": {"text": {"multiline": True}}}
    fields = {"report": {**text, "description": "The full report", "required": True}}
    if "outing" in data:
        fields["outing"] = {**text, "description": "The analysis of the outing", "required": False}
    return fields | {
        topic: {**text, "description": f"One sentence about {topic}", "required": False}
        for topic in INSIGHTS
        if insights and topic in data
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


def parse_outing(answer: Any) -> str:
    """The analysis of the outing, if the model wrote it."""
    text = answer.get("outing") if isinstance(answer, Mapping) else None
    return text.strip()[:900] if isinstance(text, str) else ""


def build_instructions(
    kind: str, data: Mapping[str, Any], language: str, insights: bool = False, tone: str = TONE_NEUTRAL
) -> str:
    """Write the full prompt."""
    lang = "fr" if language.startswith("fr") else "en"
    words = 180 if kind == REPORT_WEEKLY else 90 if kind in (REPORT_ACTIVITY, REPORT_MIDDAY) else 70 if kind == REPORT_OUTING else 120
    style = [_TONE[lang].get(tone, _TONE[lang][TONE_NEUTRAL])]
    if goal := _GOAL[lang].get(data.get("goal")):
        style.append(goal)
    style += [text[lang] for key, text in (("favourite_sports", _SPORTS), ("weather", _WEATHER)) if data.get(key)]
    if "outing" in data:
        style.append(_OUTING[lang])
        if kind != REPORT_OUTING:
            style.append(_OUTING_FIELD[lang])
    return (
        f"{_TASK[lang][kind]}\n{_RULES[lang].format(words=words)}\n{' '.join(style)}\n"
        f"{_INSIGHT[lang] if insights else ''}\n\n"
        f"{json.dumps(data, ensure_ascii=False, indent=1)}"
    )

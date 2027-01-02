"""Constants for Hygie."""

from homeassistant.const import Platform

DOMAIN = "hygie"
VERSION = "1.4.1"
PLATFORMS = [Platform.BUTTON, Platform.SENSOR, Platform.SWITCH]

CONF_GARMIN_DEVICE = "garmin_device"
CONF_WITHINGS_DEVICE = "withings_device"
CONF_AI_TASK_ENTITY = "ai_task_entity"
CONF_BEDROOM_SENSOR = "bedroom_sensor"
CONF_BEDROOM_HUMIDITY = "bedroom_humidity"
CONF_CATEGORIES = "categories"
CONF_INSIGHTS = "insights"
CONF_TONE = "tone"
CONF_GOAL = "goal"
CONF_SPORTS = "sports"
CONF_SPORTS_KNOWN = "sports_known"  # already seen when the list was saved, so a removed sport stays removed
CONF_WEATHER = "weather"
CONF_OUTING = "outing"
CONF_OUTING_AI = "outing_ai"
CONF_REPORTS = "reports"
CONF_MORNING_TIME = "morning_time"
CONF_MORNING_MODE = "morning_mode"
CONF_WAKE_DELAY = "wake_delay"
CONF_MIDDAY_TIME = "midday_time"
CONF_EVENING_TIME = "evening_time"
CONF_NOTIFY_ENTITY = "notify_entity"
CONF_NOTIFY_REPORTS = "notify_reports"
CONF_SYNC_NUDGE = "sync_nudge"
CONF_REMINDER_ENTITY = "reminder_entity"
CONF_REMINDER_TIME = "reminder_time"

REPORT_MORNING = "morning"
REPORT_MIDDAY = "midday"
REPORT_EVENING = "evening"
REPORT_ACTIVITY = "activity"
REPORT_WEEKLY = "weekly"
REPORT_MANUAL = "manual"
REPORT_OUTING = "outing"  # written in the block of the latest outing, never a report of its own
REPORTS = [REPORT_MORNING, REPORT_MIDDAY, REPORT_EVENING, REPORT_ACTIVITY, REPORT_WEEKLY]
DEFAULT_REPORTS = [REPORT_MORNING, REPORT_ACTIVITY, REPORT_WEEKLY]
NOTIFIED = [*REPORTS, REPORT_MANUAL]

TONE_NEUTRAL = "neutral"
TONE_COACH = "coach"
TONES = [TONE_NEUTRAL, TONE_COACH]
GOAL_NONE = "none"
GOALS = [GOAL_NONE, "stay_active", "improve", "ease_back"]

MODE_FIXED = "fixed"
MODE_WAKE = "wake"
MORNING_MODES = [MODE_FIXED, MODE_WAKE]

DEFAULT_MORNING_TIME = "08:00:00"
DEFAULT_WAKE_DELAY = 15  # minutes
DEFAULT_MIDDAY_TIME = "12:00:00"
DEFAULT_EVENING_TIME = "20:00:00"
MIDDAY_RANGE = ("11:00:00", "13:00:00")
EVENING_RANGE = ("18:00:00", "22:00:00")
DEFAULT_REMINDER_TIME = "10:00:00"

# What may be sent to the AI, by category. Body data is opt-in.
CATEGORIES: dict[str, tuple[str, ...]] = {
    "sleep": (
        "sleep_score", "sleep_duration", "sleep_need", "deep_sleep", "light_sleep",
        "rem_sleep", "awake_sleep", "sleep_body_battery_change", "nap_time",
    ),
    "recovery": (
        "training_readiness", "body_battery_most_recent", "body_battery_highest",
        "body_battery_lowest", "recovery_time", "hrv_status", "hrv_last_night_avg",
        "hrv_last_night_5min_high", "hrv_weekly_avg",
    ),
    "heart": (
        "resting_heart_rate", "last_7_days_avg_resting_heart_rate", "avg_spo2",
        "avg_sleep_respiration",
    ),
    "stress": ("avg_stress_level", "stress_qualifier", "high_stress_duration"),
    "activity": (
        "total_steps", "daily_step_goal", "weekly_step_avg", "active_calories",
    ),
    "training": (
        "training_status", "vo2_max", "vo2_max_cycling", "endurance_score", "fitness_age",
        "achievable_fitness_age",
    ),
    "body": (
        "weight", "fat_ratio", "muscle_mass", "vascular_age", "pulse_wave_velocity",
        "systolic_blood_pressure", "diastolic_blood_pressure",
    ),
}
CATEGORIES["bedroom"] = ()  # filled from the nights, see history.bedroom()
# Blocks of the card that can carry one AI sentence.
INSIGHTS = ("sleep", "heart", "stress", "activity", "training", "body")
DEFAULT_CATEGORIES = [key for key in CATEGORIES if key not in ("body", "bedroom")]

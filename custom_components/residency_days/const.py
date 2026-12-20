"""Constants for Residency Days."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "residency_days"

CONF_PERSON: Final = "person"
CONF_SOURCE: Final = "source"
CONF_RULES: Final = "rules"
CONF_GAP_HOURS: Final = "gap_hours"
CONF_FACTS: Final = "facts"

DEFAULT_GAP_HOURS: Final = 26
DEFAULT_RULES_ALWAYS: Final = ("schengen",)
SAMPLE_INTERVAL_MINUTES: Final = 60
MIN_RECORD_SPACING_MINUTES: Final = 55
MAX_GAP_HOURS: Final = 36  # an observation is assumed to hold at most this long
MAX_GPS_ACCURACY_M: Final = 50_000

DB_FILENAME: Final = "residency_days.db"

EXCLUSION_REASONS: Final = ("transit", "force_majeure", "medical", "commuting", "exempt", "other")

ATTR_COUNTRY_KEYS: Final = ("iso_country_code", "iso country code", "country_code", "countrycode", "country code")
ATTR_TZ_KEYS: Final = ("time_zone", "time zone", "timezone")

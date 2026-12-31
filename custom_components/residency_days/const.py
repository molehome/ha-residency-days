"""Constants for Residency Days."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "residency_days"

CONF_PERSON: Final = "person"
CONF_SOURCE: Final = "source"
CONF_RULES: Final = "rules"
CONF_GAP_HOURS: Final = "gap_hours"
CONF_FACTS: Final = "facts"
CONF_FACTS_BY_YEAR: Final = "facts_by_year"
CONF_FACTS_YEAR: Final = "facts_year"
FACTS_ALL_YEARS: Final = "all"
CONF_CITIZENSHIPS: Final = "citizenships"
CONF_TAX_COUNTRIES: Final = "tax_countries"
CONF_SUGGEST_DAYS: Final = "suggest_days"

DEFAULT_GAP_HOURS: Final = 26
DEFAULT_SUGGEST_DAYS: Final = 30
SAMPLE_INTERVAL_MINUTES: Final = 60
CHANGE_CHECK_SECONDS: Final = 60  # GPS updates faster than countries change
MIN_RECORD_SPACING_MINUTES: Final = 55
MAX_GAP_HOURS: Final = 12  # a reading holds across a silent gap only if the same country follows within this
# A source not heard from for this long is stale: its last country is not recorded again (a phone abroad with
# no data keeps reporting where it last was).
STALE_AWAY_HOURS: Final = 12
STALE_HOME_HOURS: Final = 24
MAX_GPS_ACCURACY_M: Final = 50_000
# A phone this fast or this high is on a plane, and flying over a country is not time in it.
FLIGHT_SPEED_MS: Final = 400 / 3.6  # 400 km/h: faster than ordinary trains, slower than a jet in the cruise
FLIGHT_ALTITUDE_M: Final = 6_000  # above any road or railway
# A geocoded sensor and its phone's tracker update separately, so give the tracker this long to catch up.
TRACKER_SETTLE_SECONDS: Final = 30

DB_FILENAME: Final = "residency_days.db"

EXCLUSION_REASONS: Final = ("transit", "force_majeure", "medical", "commuting", "exempt", "other")

ATTR_COUNTRY_KEYS: Final = ("iso_country_code", "iso country code", "country_code", "countrycode", "country code")
ATTR_TZ_KEYS: Final = ("time_zone", "time zone", "timezone")

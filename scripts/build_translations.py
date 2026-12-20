"""Regenerate translations/en.json (fact labels come from the rule files).

Usage: python scripts/build_translations.py
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

COMP = Path(__file__).resolve().parent.parent / "custom_components" / "residency_days"

PERSON = {"name": "Person", "description": "The tracked person."}
START = {"name": "Start date", "description": "First day."}
END = {"name": "End date", "description": "Last day (defaults to the start date)."}
COUNTRY = {"name": "Country", "description": "Two-letter ISO country code, e.g. IE."}
WHO = {
    "citizenships": "Citizenships",
    "tax_countries": "Countries where you are tax resident or file returns",
}
WHO_HELP = {
    "citizenships": "All your nationalities. Used for citizenship-based taxation (e.g. US citizens) "
    "and to work out facts such as whether the Schengen 90/180 limit applies to you.",
    "tax_countries": "Their rules are switched on by default.",
}


def main() -> None:
    facts: dict[str, str] = {}
    for path in sorted((COMP / "rules").glob("*.yaml")):
        for fact in yaml.safe_load(path.read_text(encoding="utf-8")).get("facts", []) or []:
            facts[fact["id"]] = fact["label"]
    en = {
        "config": {
            "step": {
                "user": {
                    "title": "Track a person",
                    "description": "Counts the days this person spends in each country, using only their location "
                    "in Home Assistant. Only country codes are stored, never coordinates. This is a record-keeping "
                    "aid, not tax advice.",
                    "data": {"person": "Person", "source": "Location source (optional)", **WHO},
                    "data_description": {
                        "person": "The person to track. One entry per person.",
                        "source": "Leave empty to use the person's own location. Or pick a Companion app geocoded "
                        "location sensor (it reports the country and time zone directly) or a device tracker.",
                        **WHO_HELP,
                    },
                },
                "rules": {
                    "title": "Jurisdictions",
                    "description": "Suggested from the answers you gave. Add or remove any. Countries you spend "
                    "time in later are offered automatically under Repairs.",
                    "data": {"rules": "Jurisdictions to count"},
                },
            },
            "error": {"person_not_found": "That person entity does not exist.", "no_rules": "Pick at least one."},
            "abort": {"already_configured": "This person is already being tracked."},
        },
        "options": {
            "step": {
                "init": {
                    "title": "Residency Days options",
                    "data": {
                        **WHO,
                        "rules": "Jurisdictions to count",
                        "source": "Location source (optional)",
                        "gap_hours": "Gap alert after",
                        "suggest_days": "Suggest a jurisdiction after",
                        "facts_year": "Answer the next questions for",
                    },
                    "data_description": {
                        **WHO_HELP,
                        "gap_hours": "Raise a problem when no location has been recorded for this many hours.",
                        "suggest_days": "Offer a country's rule once this many days there are counted this "
                        "year. 0 turns suggestions off.",
                        "facts_year": "Answers can differ by year, for example in the year you moved. Pick a "
                        "tax year (by the year it starts in) to answer for that year only; other years keep the "
                        "general answers.",
                    },
                },
                "facts": {
                    "title": "About you",
                    "description": "These answers are for {year}. Some rules depend on facts a location can't "
                    "tell. Answers already implied by your citizenships (or, for one year, your general answers) are "
                    "filled in. Leave as unknown if unsure; results will say what is missing.",
                    "data": facts,
                },
            },
            "error": {"no_rules": "Pick at least one jurisdiction."},
        },
        "selector": {
            "tri_state": {"options": {"unknown": "Unknown", "yes": "Yes", "no": "No"}},
            "facts_year": {"options": {"all": "All years"}},
            "exclusion_reason": {
                "options": {
                    "transit": "Transit",
                    "force_majeure": "Force majeure / exceptional circumstances",
                    "medical": "Medical condition",
                    "commuting": "Commuting day",
                    "exempt": "Exempt individual",
                    "other": "Other",
                }
            },
        },
        "entity": {
            "sensor": {
                "current_country": {"name": "Current country"},
                "countries_this_year": {"name": "Countries this year"},
                "jurisdiction_days": {"name": "{jurisdiction} days"},
                "stay_limit_used": {"name": "{jurisdiction} days used"},
                "stay_limit_remaining": {"name": "{jurisdiction} days remaining"},
                "look_back_days": {"name": "Look-back days"},
            },
            "select": {
                "pick_jurisdiction": {"name": "Look-back jurisdiction"},
                "pick_year": {"name": "Look-back year"},
            },
            "binary_sensor": {"location_gap": {"name": "Location data gap"}},
        },
        "issues": {
            "location_gap": {
                "title": "No current location for {person}",
                "description": "Residency Days has no current location for {person} (source: {source}, last "
                "heard from {last_heard}). Either nothing has been recorded for over {hours} hours, or the phone "
                "has stopped reporting. Abroad, the usual cause is data roaming being off: the phone keeps showing "
                "the last country it reported, so Residency Days stops recording it after 12 hours (24 at home). "
                "Check the phone, then add any missing days with the Add manual days action.",
            },
            "suggest_rule": {
                "title": "Count {person}'s days for {jurisdiction}?",
                "fix_flow": {
                    "step": {
                        "confirm": {
                            "title": "Add {jurisdiction}",
                            "description": "{person} has spent {days} days in {jurisdiction} in {year}, and "
                            "{jurisdiction}'s tax residency rule is not being tracked. Select Submit to add it.",
                        }
                    }
                },
            },
        },
        "exceptions": {
            "person_not_tracked": {"message": "{person} is not tracked by Residency Days."},
            "end_before_start": {"message": "The end date is before the start date."},
            "range_too_long": {"message": "The date range is longer than 10 years."},
            "unknown_rule": {"message": "Unknown jurisdiction: {rules}."},
            "confirm_delete": {"message": "Type DELETE in the confirm field to delete this person's history."},
        },
        "services": {
            "add_manual_days": {
                "name": "Add manual days",
                "description": "Record days in a country by hand, to backfill before tracking started or correct "
                "gaps. A whole day replaces tracked data and any earlier whole-day entry for those "
                "dates. Use a part day for the country you left on a travel day.",
                "fields": {
                    "person": PERSON,
                    "start_date": START,
                    "end_date": END,
                    "country": COUNTRY,
                    "whole_day": {
                        "name": "Whole day",
                        "description": "On: you were here at midnight (where you slept). "
                        "Off: here for part of the day only, e.g. before a flight.",
                    },
                    "note": {"name": "Note", "description": "Optional note, e.g. the booking reference."},
                },
            },
            "remove_manual_days": {
                "name": "Remove manual days",
                "description": "Delete manually entered days.",
                "fields": {"person": PERSON, "start_date": START, "end_date": END},
            },
            "exclude_days": {
                "name": "Exclude days",
                "description": "Mark days in a country as not counting, e.g. transit or exceptional circumstances.",
                "fields": {
                    "person": PERSON,
                    "start_date": START,
                    "end_date": END,
                    "country": COUNTRY,
                    "reason": {"name": "Reason", "description": "Why these days do not count."},
                },
            },
            "remove_exclusions": {
                "name": "Remove exclusions",
                "description": "Undo exclusions.",
                "fields": {
                    "person": PERSON,
                    "start_date": START,
                    "end_date": END,
                    "country": {"name": "Country", "description": "Only this country (all if empty)."},
                },
            },
            "export": {
                "name": "Export days",
                "description": "Return one row per date with the countries present, as data and CSV.",
                "fields": {"person": PERSON, "start_date": START, "end_date": END},
            },
            "delete_history": {
                "name": "Delete history",
                "description": "Permanently delete everything Residency Days has stored for a person: tracked "
                "locations, manual days and exclusions. This cannot be undone.",
                "fields": {
                    "person": {
                        "name": "Person",
                        "description": "Whose history to delete. Works even if they are no longer tracked.",
                    },
                    "confirm": {"name": "Confirm", "description": "Type DELETE to confirm."},
                },
            },
            "get_report": {
                "name": "Get report",
                "description": "Return the evaluation of each jurisdiction for the tax period containing a date, "
                "with tests, notes and sources.",
                "fields": {
                    "person": PERSON,
                    "date": {"name": "Date", "description": "Any date in the period (defaults to today)."},
                    "rules": {
                        "name": "Jurisdictions",
                        "description": "Rule ids such as gb, us, schengen (defaults to the configured ones).",
                    },
                },
            },
        },
    }
    out = COMP / "translations" / "en.json"
    out.write_text(json.dumps(en, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(facts)} facts")


if __name__ == "__main__":
    main()

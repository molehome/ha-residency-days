# Residency Days

A Home Assistant integration that counts how many days each person spends in each country, and checks those days against the tax-residency day tests of 25 countries and the Schengen 90/180-day limit.

It runs entirely inside Home Assistant. Location is looked up offline from bundled public-domain country shapes, and **only country codes and time zones are stored, never coordinates**.

> **Not tax or legal advice.** This is a record-keeping aid. Residency usually depends on more than a day count (homes, ties, intentions, treaties). Check anything that matters with a qualified adviser.

## What you get

For each tracked person:

| Entity | What it shows |
|---|---|
| `sensor.<person>_residency_current_country` | ISO code of the country they are in now |
| `sensor.<person>_residency_<jurisdiction>_days` | Days counted in the current tax period, with the status of each test as attributes |
| `sensor.<person>_residency_schengen_area_90_180_days_used` / `_remaining` | Days used and left in the rolling 180-day window |
| `binary_sensor.<person>_residency_location_data_gap` | On when no location has been recorded for too long (also raises a Repairs issue) |

Each days sensor carries attributes such as `status` (`threshold_met`, `below_threshold`, `needs_facts`, `indicative`), `threshold_days`, `days_to_threshold`, `period_start`, `period_end`, `day_definition`, `incomplete_days`, the individual `tests`, and the `sources` the rule is based on.

## Jurisdictions

United States, United Kingdom, Germany, Netherlands, France, Canada, Australia, Italy, Spain, Ireland, Switzerland, Sweden, Belgium, Austria, Poland, Denmark, Norway, Portugal, United Arab Emirates, Singapore, India, New Zealand, South Africa, Thailand, China (mainland), plus the Schengen 90/180 rule.

Countries count a "day" differently, and the integration follows each one: any part of a day (most countries), present at midnight (UK), any fraction of a day (Italy), or full 24 hours only (China). Rules with no fixed day test (Netherlands, Belgium, France) or with undefined terms (the six-month "habitual abode" tests in Germany, Austria, Sweden, Denmark and Switzerland) are marked **indicative**.

See [docs/jurisdictions.md](docs/jurisdictions.md) for every rule, its assumptions and its sources.

## Install

### HACS

1. In HACS, open the menu → **Custom repositories**, add `https://github.com/molehome/ha-residency-days` with category **Integration**.
2. Install **Residency Days** and restart Home Assistant.

### Manual

Copy `custom_components/residency_days` into your `config/custom_components/` folder and restart.

## Set up

**Settings → Devices & services → Add integration → Residency Days**, then for each person:

| Field | |
|---|---|
| Person | The `person` entity to track (one entry per person) |
| Location source | Optional. Empty uses the person's own GPS. A Companion app **geocoded location** sensor is the most accurate source, because it reports the country and time zone directly |
| Jurisdictions | Which rules to evaluate. Defaults to your Home Assistant country plus Schengen |

Under **Configure** you can change the jurisdictions, the gap-alert threshold, and answer the facts some rules need (for example your UK ties, or whether the Schengen limit applies to you).

The location is sampled every hour and whenever the source changes country. Each sample is assumed to hold until the next one, for up to 36 hours; after that the time is unknown and shows up as `incomplete_days`.

## Actions

| Action | Use |
|---|---|
| `residency_days.add_manual_days` | Backfill days before tracking started, or fix gaps (e.g. phone off abroad) |
| `residency_days.remove_manual_days` | Undo manual days |
| `residency_days.exclude_days` | Mark days that legally don't count (transit, force majeure, medical, commuting, exempt) |
| `residency_days.remove_exclusions` | Undo exclusions |
| `residency_days.export` | Returns one row per date (and a CSV string) for a date range |
| `residency_days.get_report` | Returns the full evaluation for the tax period containing a date, with tests, notes and sources |

Example: email yourself a report.

```yaml
action: residency_days.get_report
data:
  person: person.alex
  rules: [gb, us]
response_variable: report
```

## Accuracy and limits

- Phones abroad without data roaming may stop reporting. The gap sensor and Repairs issue tell you; fill the days with `add_manual_days`.
- Country shapes are simplified (1:50m). Points within roughly 30 km of a coast snap to the nearest country; border areas can be off by a few kilometres.
- The 12- and 36-month windows used by some countries are approximated as 365 and 1,095 days.
- Tests that need facts a location can't know (homes, work, citizenship) are either asked as options or listed as "not assessed" in the notes.

## Privacy

- No cloud service is used. Lookups use bundled data.
- The database (`residency_days.db` in your config folder) stores person, timestamp, country code, time zone and source type only.
- Diagnostics contain configuration and counts, never location history.
- Removing a person's entry does not delete their history, so a mistake can't wipe your records. Delete the database file to remove everything.

## Contributing

Rules are YAML data files, never code. See [CONTRIBUTING.md](CONTRIBUTING.md). Security issues: see [SECURITY.md](SECURITY.md).

## Credits

- Country boundaries: [Natural Earth](https://www.naturalearthdata.com/) (public domain).
- Time zones: [IANA tz database](https://www.iana.org/time-zones) `zone.tab` (public domain).

Licence: MIT.

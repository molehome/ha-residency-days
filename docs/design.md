# Design

How Residency Days works. Keep this up to date with the code: a pull request that changes behaviour described here should change this file too. The reasons behind the main choices are in [decisions.md](decisions.md).

## Goals

- Count, for each tracked person, the days spent in every country, using only data already in Home Assistant.
- Evaluate those days against each country's tax-residency day test, and the Schengen 90/180 limit, using that country's own definition of a day and of the tax year.
- Be transparent: every rule cites its sources, records how it was checked and when, and states its assumptions.
- Run entirely locally and store as little personal data as possible.

Non-goals: giving tax advice, deciding residency where the law turns on homes, ties or intentions, and storing precise locations.

## Components

```mermaid
flowchart LR
  src[Person / device tracker /\ngeocoded sensor] -->|state| coord[Coordinator\nsampling]
  coord -->|lat/lon| geo[geo.py\noffline country + time zone]
  geo --> coord
  coord -->|country, tz| store[(SQLite\nresidency_days.db)]
  store --> tl[engine/timeline.py\nday records]
  tl --> ev[engine/evaluate.py]
  rules[rules/*.yaml] --> loader[engine/rules.py] --> ev
  facts[engine/facts.py\ncitizenship-derived facts] --> ev
  ev --> ent[Sensors, binary sensor]
  ev --> rep[Repairs: gaps, suggestions]
  act[Actions] --> store
  act --> ev
```

| Module | Responsibility |
|---|---|
| `coordinator.py` | Samples the location source hourly and on change (at most once a minute), writes observations, rebuilds day records and evaluates rules, raises Repairs issues |
| `geo.py` | Point-in-polygon country lookup and nearest-zone time zone, from bundled data |
| `store.py` | SQLite storage of observations, manual days and exclusions (see [privacy.md](privacy.md)) |
| `engine/timeline.py` | Turns observations into per-date records: `any_part`, `midnight`, `full_day`, `complete` |
| `engine/periods.py` | Calendar and fiscal years with any start day |
| `engine/rules.py` | Loads and validates rule files |
| `engine/evaluate.py` | Runs each rule's tests and produces a status |
| `engine/facts.py` | Derives facts and suggested rules from citizenships and tax countries |
| `config_flow.py`, `repairs.py` | Setup, options and one-click rule suggestions |
| `sensor.py`, `binary_sensor.py` | Entities |
| `__init__.py` | Setup and the admin-only actions |

The engine has no Home Assistant imports, so it is tested on its own.

## Sampling and the timeline

- An observation holds until the next one only if the next is in the same country and at most 12 hours later (`MAX_GAP_HOURS`). Otherwise it holds for one minute (it proves presence at that moment) and the rest of the gap has no country: a cross-country gap is time in transit. So an overnight flight's midnight has no midnight country, and the landing day does not count for the departure country. The last observation holds for at most 2 hours towards now.
- A reading exactly at midnight counts as the midnight that ends the previous day.
- Staleness: before recording, the coordinator finds when the phone was last heard from (the newest `last_reported` of the source, its active device tracker, and every entity on that tracker's device, such as a battery sensor). Beyond 12 hours away or 24 at home, nothing is recorded and the gap sensor turns on (`source_stale`).
- Flights: before recording, the coordinator looks at the Companion app tracker behind the source (the person's active tracker, the source itself, or a tracker on the same phone as a geocoded sensor). At `FLIGHT_SPEED_MS` (400 km/h) or `FLIGHT_ALTITUDE_M` (6,000 m) or more, nothing is recorded, so the flight becomes a gap in transit. Other platforms' trackers are not judged, because their units differ. Neither value is stored. A geocoded sensor and its tracker update separately, so a change in the sensor waits `TRACKER_SETTLE_SECONDS` for the tracker.
- `transit_midnights` (midnight rules): past midnights with no country where the countries on either side differ, i.e. an overnight journey. A silent night in one country is not transit, and tonight never is. Results decided by citizenship or status report no untracked days, since history cannot change them.
- A new observation is written when the country changes, otherwise at most every 55 minutes, so a day normally has about 24 rows.
- Dates are local dates in the time zone where the person was, so "midnight" means local midnight.
- Manual days (`add_manual_days`) mark a whole day in a country and replace tracked data for that date. Exclusions (`exclude_days`) remove a country from a date for every rule.

## Day definitions

| Definition | Counts a date when the person was | Used by |
|---|---|---|
| `any_part` | in the territory at any moment of it | most countries |
| `fraction` | same as `any_part` (named for laws that say "fractions of days") | Italy |
| `midnight` | in the territory at the end of it | UK, Ireland before 2009, Cyprus, Jersey, Portugal, Sweden |
| `full_day` | in the territory for the whole 24 hours | China |

## Rules

A rule is a YAML file with:

- identity and `territory` (members can have `since` / `until` dates, as Schengen does);
- `kind`: `tax`, or `stay_limit` (Schengen);
- `confidence`: `day_test`, or `indicative` where the law has no fixed test or leaves terms undefined;
- `verification` (`official` / `secondary`) and `last_reviewed`;
- optional `facts` (questions the user can answer) and `resident_if` (citizenship or fact that makes someone resident regardless of days);
- dated `versions`, each with a day definition, a period and a list of tests.

Test types:

| Type | Meaning |
|---|---|
| `threshold` | days in the period, `at_least` / `more_than` / `majority_of_period` |
| `lookback` | weighted sum of days over this and earlier periods, with options for minimum current days, minimum per period and so on (US, Ireland, India, South Africa, Kenya) |
| `rolling` | most days in any N-day window that starts or ends in the period, or with `anchor: end`, ends in it (Portugal, Norway, Romania) |
| `continuous` | longest stay, bridging absences up to `max_absence_days` (habitual-abode tests) |
| `uk_srt` | the UK Statutory Residence Test's day tests, ties table and deeming rule |
| `stay_limit` | days used in a rolling window against a cap (Schengen 90/180) |

Statuses: `threshold_met`, `below_threshold`, `incomplete_history` (below so far, but the period includes enough unrecorded days from before tracking began to change that), `needs_facts`, `indicative`, `resident_by_status`, `not_applicable`, and for stay limits `within_limit` / `limit_exceeded`. The wording avoids saying someone *is* resident, except where citizenship or a green card makes it so by law.

## Facts and suggestions

- Setup asks for citizenships and tax countries. From these, rules are pre-selected (tax countries, citizenship-based taxation) and some facts are derived. For example, Schengen 90/180 applies only if none of the citizenships is EU/EEA/Swiss. Answers the user gives in options override derived facts.
- Once a person has spent `suggest_days` (default 30) in a country this year whose rule is not tracked, a fixable Repairs issue offers to add it.

## Map data

- Natural Earth 1:50m admin-0 countries, plus 1:10m shapes for territories missing at 1:50m (Gibraltar). These small territories are checked first, because the coarser neighbour (Spain) overlaps them.
- Points outside every shape but within about 30 km of a coastline snap to the nearest country.
- Time zones come from IANA `zone.tab`: the nearest zone centre in the country.
- `scripts/build_geodata.py` builds the data reproducibly (fixed gzip header) and writes `data/provenance.json` with input and output hashes. A test checks the hashes, so any change to the data is visible in review.

## Entities and actions

Per person: current country, countries this year, one days sensor per tax rule, used/remaining sensors per stay limit, and a location-gap binary sensor. Icons come from `icons.json`, keyed by translation key. The current-country state is the ISO code, so automations can compare it reliably; the name is an attribute. Actions are admin-only: `add_manual_days`, `remove_manual_days`, `exclude_days`, `remove_exclusions`, `export`, `get_report`, `delete_history`.

## Documentation that is generated

`docs/jurisdictions.md`, `docs/sources.md`, the README's Sources section and `translations/en.json` are generated by `scripts/build_docs.py` and `scripts/build_translations.py`. Tests fail if they are out of date.

## Testing and CI

- Engine tests include published worked examples (IRS, SARS, Revenue Ireland). Integration tests run a real Home Assistant core.
- CI runs on every pull request and weekly: hassfest, HACS validation, ruff, pytest, CodeQL. A monthly job flags rules not reviewed for a year.
- Tested on Home Assistant 2026.2 (Python 3.13) and 2026.10 (Python 3.14).

### Countdowns and missing history

`days_to_threshold` is shown only while a test is still open: it is cleared once the test is met. For the UK it counts down to the 183-day automatic test while the ties test is undecided or not met. `untracked_days` counts days in the periods a rule looks at (including look-back years and the Schengen window) that fall before tracking began and have no manual entry.

### Manual days

A manual whole day sets the day's countries, midnight country and full-day country, and marks the day complete. The latest whole-day entry for a date replaces earlier whole-day entries for other countries (the store deletes them), so the result never depends on row order. Part-day entries only add a country, and are applied after whole days so a travel day keeps both countries. `remove_manual_days` removes every manual entry on the dates given.

### Full days outside a territory

A rule can declare `full_days_outside` (window, threshold, label, source). The US rule uses it for the foreign earned income exclusion's physical presence test: complete days in the last 365 with no time in the US. It is only reported when the person is a US resident (by status or by days), since the exclusion is for US taxpayers. A day with a gap in the record is not complete, which matches the IRS position that time over international waters does not count.

### Points to check

Every result carries `points_to_check` (in `get_report`): days before tracking with nothing entered, days with gaps, midnights in transit, days entered by hand, deemed days, unanswered questions, and missing history in the full-days-outside window.

### Look-back picker

Two select entities per person choose a jurisdiction (tax-period rules only; rolling stay limits have no year) and a tax year, identified by the calendar year it starts in (UK 2025 = 2025/26). Options run from the year tracking began, or the earliest manual day, to the current period. The `look_back_days` sensor evaluates that rule for that period with the same engine, and carries days per country for the period. Changing a picker recomputes without taking a new location sample. The choice is restored after a restart; it is shared by everyone who sees the dashboard, like any Home Assistant entity.

### Moves and part-year treatment

`Evaluator.stays` finds settled stays: runs of midnights in one country, where a run continues across trips away of up to `MAX_TRIP_NIGHTS` (31) and must total `MIN_STAY_NIGHTS` (60). `moves` lists each change of settled country whose new stay begins in the period, looking back a year so a stay that started earlier is seen. For a rule, moves into or out of its territory are kept with the days counted before and after the move date, and the rule's `part_year` block (treatment, summary, sources) is attached. Points to check say what happened and how the country treats it, or that the treatment isn't recorded.

### Answers by tax year

Options hold general answers (`facts`) and per-year overrides (`facts_by_year`, keyed by the calendar year a tax period starts in). The evaluator looks up a fact in the override for the period being evaluated first, then the general answer, then the rule's default. The options flow asks which year the answers are for; per-year storage keeps only answers that differ from the general ones.

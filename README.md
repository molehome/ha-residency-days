# Residency Days

A Home Assistant integration that counts how many days each person spends in each country, and checks those days against the tax-residency rules of 97 countries and the Schengen 90/180-day limit. Days are counted for every country visited, whether or not it has a rule.

It runs entirely inside Home Assistant. Location is looked up offline from bundled public-domain country shapes, and **only country codes and time zones are stored, never coordinates**.

> **Not tax or legal advice.** This is a record-keeping aid. Residency usually depends on more than a day count (homes, ties, intentions, treaties). Check anything that matters with a qualified adviser.

![Example Residency Days dashboard showing current country, days by country and residency test results](https://raw.githubusercontent.com/molehome/ha-residency-days/main/docs/images/dashboard.png)

*The example dashboard from [`docs/dashboard.yaml`](docs/dashboard.yaml), with demo data for a made-up person who moved from the US to the UK in August 2025. The current UK tax year is clear at 235 days; **Look back** shows the 2025/26 year of the move, with the arrival date, days before and after, and the UK's split-year note.*

## What you get

For each tracked person:

| Entity | What it shows |
|---|---|
| `sensor.<person>_residency_current_country` | ISO code of the country they are in now (the full name is in the `country_name` attribute) |
| `sensor.<person>_residency_countries_this_year` | Number of countries visited this calendar year; days per country as attributes |
| `sensor.<person>_residency_<jurisdiction>_days` | Days counted in the current tax period, with the status of each test as attributes |
| `sensor.<person>_residency_schengen_area_90_180_days_used` / `_remaining` | Days used and left in the rolling 180-day window |
| `select.<person>_residency_look_back_jurisdiction` / `_look_back_year` | Pickers: choose a jurisdiction and a tax year (by the year it starts) |
| `sensor.<person>_residency_look_back_days` | Days and test results for the picked jurisdiction and year, with days per country for that period |
| `binary_sensor.<person>_residency_location_data_gap` | On when no location has been recorded for too long (also raises a Repairs issue) |

Each days sensor carries attributes such as `status` (`threshold_met`, `below_threshold`, `incomplete_history`, `needs_facts`, `indicative`, `resident_by_status`), `threshold_days`, `days_to_threshold` (shown only while the test isn't yet met), `untracked_days`, `transit_midnights` (midnight rules), `full_days_outside` (US), `moves` and `part_year` (when you arrived or left), `period_start`, `period_end`, `day_definition`, `incomplete_days`, the individual `tests`, and the `sources` the rule is based on.

## Jurisdictions

97 countries plus the Schengen 90/180 rule:

- **Europe:** Albania, Armenia, Austria, Azerbaijan, Belgium, Bosnia and Herzegovina, Bulgaria, Croatia, Cyprus, Czech Republic, Denmark, Estonia, Finland, France, Georgia, Germany, Gibraltar, Greece, Hungary, Iceland, Ireland, Isle of Man, Italy, Jersey, Latvia, Liechtenstein, Lithuania, Luxembourg, Malta, Moldova, Montenegro, Netherlands, North Macedonia, Norway, Poland, Portugal, Romania, Serbia, Slovakia, Slovenia, Spain, Sweden, Switzerland, Turkey, Ukraine, United Kingdom
- **Americas:** Argentina, Brazil, Canada, Chile, Colombia, Costa Rica, Dominican Republic, Ecuador, Jamaica, Mexico, Panama, Paraguay, Peru, United States, Uruguay
- **Asia-Pacific:** Australia, Bangladesh, Cambodia, China (mainland), Hong Kong, India, Indonesia, Japan, Kazakhstan, Malaysia, Mongolia, New Zealand, Pakistan, Philippines, Singapore, South Korea, Sri Lanka, Taiwan, Thailand, Vietnam
- **Middle East and Africa:** Egypt, Ghana, Israel, Jordan, Kenya, Mauritius, Morocco, Nigeria, Qatar, Saudi Arabia, South Africa, Tanzania, Tunisia, Uganda, United Arab Emirates, Zambia

Every rule records its sources, a `verification` level (`official` = checked against the tax authority or the law; `secondary` = checked against a Big Four country summary) and a `last_reviewed` date. 29 rules are checked against official sources and 69 against a Big Four summary; see the table in docs/jurisdictions.md. A monthly CI job flags any rule not reviewed for a year.

Countries count a "day" differently, and the integration follows each one: any part of a day (most countries), present at midnight (UK), any fraction of a day (Italy), or full 24 hours only (China). Rules with no fixed day test (Netherlands, Belgium, France) or with undefined terms (the six-month "habitual abode" tests in Germany, Austria, Sweden, Denmark and Switzerland) are marked **indicative**.

See [docs/jurisdictions.md](docs/jurisdictions.md) for every rule, its assumptions and its sources.

## Install

### HACS

1. In Home Assistant open **HACS** (or **Marketplace**, its name since Home Assistant 2026.11).
2. Search for **Residency Days**, select **Download**, then restart Home Assistant.

### Manual

Copy `custom_components/residency_days` into your `config/custom_components/` folder and restart.

## Set up

### Before you start: the phone must reach Home Assistant

Residency Days reads location from Home Assistant. It doesn't talk to the phone itself. The location comes from the **Home Assistant Companion app** (iOS or Android) with location permission set to **Always**, linked to the `person` you choose. Opening Home Assistant in a web browser sends no location.

The app sends each location update to your Home Assistant at the moment it's taken, so when you're away from home the phone needs a route back:

- **Home Assistant Cloud (Nabu Casa):** works as it is. The Companion app sends location through it, and you don't need a VPN. In the app, check **Settings → Companion app → (your server)** and make sure Home Assistant Cloud is turned on.
- **Your own remote access** (a public URL, a reverse proxy, or Tailscale/WireGuard that's always on): works, as long as the app can reach that address from a mobile network.
- **No remote access:** the phone only reports while it's on your home network. Every trip shows up as a gap and has to be entered by hand.

**Missed readings are lost.** The Companion app doesn't store location while it can't reach Home Assistant, and it doesn't send it later. If the phone is offline (no data roaming, flight mode, server down), nothing is recorded for that time. Residency Days then treats the time as described under [Accuracy and limits](#accuracy-and-limits), and you fill it in with `add_manual_days`.

### Adding a person

**Settings → Devices & services → Add integration → Residency Days**, then for each person:

| Field | |
|---|---|
| Person | The `person` entity to track (one entry per person) |
| Location source | Optional. Empty uses the person's own GPS. A Companion app **geocoded location** sensor is the most accurate source, because it reports the country and time zone directly |
| Citizenships | All the person's nationalities |
| Tax countries | Where they are tax resident or file returns |

The next step suggests jurisdictions from those answers, and you can add or remove any:

- every tax country's rule is switched on;
- citizenship-based taxation is applied: a US citizen (or green card holder) shows as `resident_by_status` for the US whatever the day count;
- facts follow from citizenship. For example, the Schengen 90/180 limit is on only if none of the citizenships is EU/EEA/Swiss.

**Multiple nationalities:** a UK and US citizen filing in the UK gets the UK Statutory Residence Test, the US (resident by citizenship) and the Schengen limit (a UK passport is non-EU). An Irish and UK citizen gets no Schengen limit.

**Suggestions:** once someone has spent 30 days (configurable) in a country this year whose rule isn't tracked, a Repairs item offers to add it with one click.

Under **Configure** you can change all of this, the gap-alert threshold, and answer the facts some rules need (for example your UK ties). Answers implied by citizenship are pre-filled.

**Fill in your history.** Many tests look back further than the day you install: the UK tax year starts on 6 April, Ireland's second test and the US test look back one and two years, and Schengen looks back 180 days. Until those days are filled in, a test that isn't met shows `incomplete_history` with an `untracked_days` count, rather than a reassuring "below threshold". Add earlier stays with the **Add manual days** action: your home country for the whole period first, then each trip on top. [docs/adding-days.md](docs/adding-days.md) has a worked example, including travel days and overnight flights. The status only changes to `incomplete_history` when the missing days could change the result.

The location is sampled every hour and whenever the source changes country. A reading holds until the next one only when both are in the same country and less than 12 hours apart. Between two different countries, the time is treated as **in transit**: a midnight spent on an overnight flight counts for no country, and the day you land doesn't count for the country you left. Longer silences are unknown and show up as `incomplete_days`.

If the phone stops reporting (no data roaming abroad is the usual cause), it keeps showing the last country it knew. Residency Days notices: once nothing from the phone, its tracker or any other sensor on the same device (such as the battery level) has been heard for 12 hours (24 at home), it stops recording, and the **Location data gap** sensor turns on so you can fix it while you're still travelling.

**On a plane,** a phone using the WiFi on board can report the countries it flies over. Residency Days ignores readings taken at 400 km/h or more, or at 6,000 m or higher, so flying over Iceland isn't a Schengen day. The time counts as in transit, as if the phone were switched off. This works with the Companion app, which reports speed and altitude; with other trackers, check the days you fly.

## Moving country

Residency Days is built for people who move, including more than once in a year.

- **Moves are spotted automatically.** In every tax year it finds settled stays (60 nights or more in one country; trips away of up to a month don't break a stay) and lists each move between them with its date. A result for a country you arrived in or left shows the move, the days counted before and after it, and a line under points to check.
- **Countries treat a move differently, and each rule says how.** Nine rules record it, with sources: split year (UK, Ireland), part year (Canada, Australia, New Zealand, Germany, France), dual status (United States) and whole year, where the year isn't split (Spain). For other countries the result says the treatment isn't recorded and to ask an adviser.
- **Answers can differ by year.** Under **Configure**, pick a tax year before answering the questions, for example "UK resident in any of the previous three years?" for the year you arrived. Other years keep your general answers.
- It flags and counts; it doesn't decide the split. Split-year and part-year rules turn on homes, work and intentions that a location can't show.

## Example dashboard

[docs/dashboard.yaml](docs/dashboard.yaml) is a ready-made card: current country, days per country this year, each jurisdiction's status in plain words (with a countdown only while a test is still open) and the Schengen allowance, plus a warning when days from before tracking began are missing, and a **Look back** section with year and jurisdiction pickers for any earlier tax year, showing moves in that year and how the country treats them. Replace `alex` with your person.

## Actions

| Action | Use |
|---|---|
| `residency_days.add_manual_days` | Backfill days before tracking started, or fix gaps (e.g. phone off abroad) |
| `residency_days.remove_manual_days` | Undo manual days |
| `residency_days.exclude_days` | Mark days that legally don't count (transit, force majeure, medical, commuting, exempt) |
| `residency_days.remove_exclusions` | Undo exclusions |
| `residency_days.export` | Returns one row per date (and a CSV string) for a date range |
| `residency_days.get_report` | Returns the full evaluation for the tax period containing a date, with tests, notes and sources |
| `residency_days.delete_history` | Permanently deletes everything stored for a person (needs `confirm: DELETE`) |

All actions require an administrator (or an automation/script).

Example: email yourself a report.

```yaml
action: residency_days.get_report
data:
  person: person.alex
  rules: [gb, us]
response_variable: report
```

## Accuracy and limits

- The phone needs a working route to Home Assistant (Home Assistant Cloud or your own remote access) wherever it is. Phones abroad without data roaming stop reporting, and the Companion app doesn't keep readings to send later, so that time can't be recovered automatically. The gap sensor and Repairs issue tell you; fill the days with `add_manual_days`.
- Country shapes are simplified (1:50m). Points within roughly 30 km of a coast snap to the nearest country; border areas can be off by a few kilometres.
- The 12- and 36-month windows used by some countries are approximated as 365 and 1,095 days.
- Tests that need facts a location can't know (homes, work, citizenship) are either asked as options or listed as "not assessed" in the notes.

## Privacy

Full details: [docs/privacy.md](docs/privacy.md).

- No cloud service is used; lookups use bundled data and nothing leaves Home Assistant.
- The database (`residency_days.db` in your config folder, owner-only permissions) stores person, timestamp, country code, time zone and source type. **Coordinates are never stored.**
- Sensor states are also kept by Home Assistant's recorder (10 days by default) and the database is included in Home Assistant backups. The privacy page shows how to exclude the sensors from the recorder.
- GitHub counts how often each release is downloaded. We see only that total, never who.
- All actions are admin-only. Diagnostics contain no location history and don't name the person, their location source or the countries tracked; personal facts are redacted.
- Removing a person's entry keeps their history, so a mistake can't wipe your records. `residency_days.delete_history` deletes one person's data; deleting the database file removes everything.

## Documentation

| Document | What it covers |
|---|---|
| [docs/adding-days.md](docs/adding-days.md) | How to fill in your history and correct days, with examples |
| [docs/design.md](docs/design.md) | How it works: components, sampling, day definitions, rules, map data |
| [docs/decisions.md](docs/decisions.md) | Why it works that way: the decision log |
| [docs/privacy.md](docs/privacy.md) | What location data is stored, where, who can access it, and how to delete it |
| [docs/security.md](docs/security.md) | Security controls and review results |
| [docs/sources.md](docs/sources.md) | Every rule's sources and how they were checked |
| [docs/jurisdictions.md](docs/jurisdictions.md) | Every rule, its assumptions and notes |
| [docs/dashboard.yaml](docs/dashboard.yaml) | Example dashboard card |

<!-- sources:start -->
## Sources

Each rule is written from cited sources and records how it was checked. Of the 98 rules, 29 are checked against official sources (tax authorities, the law, or
the authorities' OECD submissions) and 69 against a reputable adviser summary (mainly PwC Worldwide Tax Summaries).
Every rule has a `last_reviewed` date, and a monthly CI job flags any rule not re-checked within a year.

Full list of sources per jurisdiction, how verification works, and the map data: [docs/sources.md](docs/sources.md).
<!-- sources:end -->

## Contributing

Rules are YAML data files, never code. See [CONTRIBUTING.md](CONTRIBUTING.md), which also says [how people are credited](CONTRIBUTING.md#credit). Security issues: see [SECURITY.md](SECURITY.md).

## Credits

- Country boundaries: [Natural Earth](https://www.naturalearthdata.com/) 1:50m, plus 1:10m for Gibraltar (public domain).
- Time zones: [IANA tz database](https://www.iana.org/time-zones) `zone.tab` (public domain).

Licence: MIT.

# Privacy: where and how location data is stored

Residency Days handles location data about people, so this page explains exactly what it collects, where it goes and how to remove it. Keep it in step with the code: update it whenever storage, sampling, entities or actions change.

## What is collected

| When | What is read | From |
|---|---|---|
| Every hour, and when the location source changes (checked at most once a minute) | The person's current location | The person entity, or the source entity you chose (device tracker or Companion app geocoded location sensor) |

From that reading the integration works out a **country code** (ISO 3166-1 alpha-2, e.g. `IE`) and a **time zone** (e.g. `Europe/Dublin`):

- A geocoded location sensor already reports both, so they are used as they are.
- With GPS coordinates, the country is looked up in map data bundled with the integration and the time zone is the nearest zone centre in that country. **The coordinates are used in memory for that lookup and then discarded. They are never written to disk.**
- When the person is in the `home` zone with no coordinates, Home Assistant's home location is used.
- A reading with a GPS accuracy worse than 50 km is ignored.
- The speed and altitude your phone's Companion app tracker reports are looked at, to ignore readings taken on a plane. **They are never stored.**

A new row is written when the country changes, and otherwise at most about once an hour.

## Where it is stored

| Item | Detail |
|---|---|
| File | `residency_days.db` in your Home Assistant configuration folder (next to `configuration.yaml`) |
| Format | SQLite |
| File permissions | Created readable and writable by its owner only (`0600`) |
| Network | None. No data leaves Home Assistant; the integration makes no network requests |

### What is in the file

| Table | Columns | Notes |
|---|---|---|
| `observations` | person entity id, timestamp, country code, time zone, source type | Source type is `gps`, `geocoded_sensor` or `home_zone` |
| `manual_days` | person entity id, date, country code, whole day yes/no, note | Added by the `add_manual_days` action. The note is free text you typed |
| `exclusions` | person entity id, date, country code, reason | Added by the `exclude_days` action |
| `meta` | schema version | |

There are no coordinates, addresses, place names or device identifiers in the file.

## Other places the data appears

| Place | What | How to limit it |
|---|---|---|
| Sensor states and attributes | Current country, days per country this year, day counts per jurisdiction | Visible to every Home Assistant user who can see entities, including non-admin users |
| Home Assistant's recorder (`home-assistant_v2.db`) | Home Assistant records the history of these sensors, by default for 10 days | Exclude them in `configuration.yaml` (see below) |
| Home Assistant backups | `residency_days.db` is in the configuration folder, so it is included in backups | Use encrypted backups (the default in recent Home Assistant versions) |
| Action responses | `export` and `get_report` return days and results to whoever calls them | These actions are admin-only; automations you write decide where the response goes |
| Diagnostics download | Settings and counts only. Citizenships, tax countries, facts, tracked jurisdictions and the location source are redacted; only the kind of source (such as `person` or `sensor`) is shown. No location history. Home Assistant adds its own details, including the ids of open Repairs issues: the id of a "count days for this country?" suggestion ends in that country's code | Check before posting a diagnostics file publicly |

To keep the sensors out of the recorder:

```yaml
recorder:
  exclude:
    entity_globs:
      - sensor.*_residency_*
      - binary_sensor.*_residency_*
```

## Who can change or read it

- All actions (`add_manual_days`, `remove_manual_days`, `exclude_days`, `remove_exclusions`, `export`, `get_report`, `delete_history`) require an administrator, or an automation or script running without a user.
- Anyone with access to the Home Assistant host or its backups can read the database file.

## How long it is kept, and how to delete it

- Data is kept until you delete it. There is no automatic expiry, because tax years are often reviewed years later.
- Removing a person's integration entry does **not** delete their history, so a mistake cannot wipe records you may need.
- To delete one person's history: call `residency_days.delete_history` with the person and `confirm: DELETE`. This removes their observations, manual days and exclusions, then compacts the file. It cannot be undone, and copies in older backups are not affected.
- To delete everything: remove the integration, then delete `residency_days.db` from the configuration folder.

## Download counts

HACS downloads the integration from GitHub, which counts how often each release is fetched. We see only that total, never who, and use it to know roughly how many homes use Residency Days. It isn't linked to anything in your home, and the integration takes no part in it.

## Personal facts

Citizenships, tax countries and answers to rule questions (for example UK ties) are stored in the integration's options in Home Assistant's own configuration storage, not in `residency_days.db`. They are redacted from diagnostics.

# Adding and correcting days

Use this to fill in your history from before you installed Residency Days, and to fix days the phone got wrong or missed. All of these actions need an administrator.

You can run them from **Developer tools → Actions** (choose the action, fill in the form, press **Perform action**). For many entries at once, put them in a script (see the end of this page).

## Dates are local

Use the calendar date **where you were**, not UK or UTC time. Booking emails usually show local times, but calendar feeds (TripIt, for example) often use UTC, so an evening departure from the US west coast can appear a day late.

## The three rules

1. **A whole day means where you slept.** `whole_day: true` (the default) says you were in that country at midnight. Use it for every normal day and every night of a trip.
2. **The latest whole day wins.** A whole-day entry replaces tracked data and any earlier whole-day entry for the same dates. So fill in your home country for the whole period first, then add trips on top.
3. **Travel days get a part day too.** On the day you leave or arrive, add the *other* country with `whole_day: false`, so rules that count any part of a day (Schengen, the US, and many others) see it.

## Worked example

Someone who lives in London installs Residency Days in September 2026. The US test looks back two years, so they fill in from 1 January 2024.

**1. Home country for the whole period**

```yaml
action: residency_days.add_manual_days
data:
  person: person.alex
  start_date: "2024-01-01"
  end_date: "2026-08-31"
  country: GB
  note: Backfill, home
```

**2. A trip by train: Paris, 11 to 15 March 2026**

They left London on the morning of the 11th, slept in Paris on the 11th to the 14th, and were home on the evening of the 15th.

```yaml
# Nights in Paris
action: residency_days.add_manual_days
data:
  person: person.alex
  start_date: "2026-03-11"
  end_date: "2026-03-14"
  country: FR
  note: Eurostar ABC123
---
# Morning of the 11th was still in the UK
action: residency_days.add_manual_days
data:
  person: person.alex
  start_date: "2026-03-11"
  country: GB
  whole_day: false
---
# Daytime in Paris on the 15th; the night is already GB from step 1
action: residency_days.add_manual_days
data:
  person: person.alex
  start_date: "2026-03-15"
  country: FR
  whole_day: false
```

**3. Overnight flights**

If you were in the air at midnight, you weren't in either country at midnight. Add both countries as part days for that date, and don't give it a whole day. If an earlier step made it a whole day, remove that date first (see below), then add the two part days.

## Correcting days

| Problem | What to do |
|---|---|
| Phone was off or had no data abroad (the gap sensor tells you) | `add_manual_days` for the country you were in, as whole days |
| A day was put in the wrong country (for example near a border) | `add_manual_days` with the right country. The whole day replaces the tracked one |
| You entered something wrong | `remove_manual_days` for those dates. This removes every manual entry on those dates, whatever the country, and the tracked data shows again |
| A day legally doesn't count (transit, illness, exceptional circumstances) | `exclude_days` with the country and a reason. The day stays in the record but isn't counted for that country |
| You want to undo an exclusion | `remove_exclusions` |

## Checking the result

- The dashboard and sensors update straight away.
- `residency_days.export` returns a CSV of the dates you choose, with a `manual` column and, for each day, the countries, the midnight country and any exclusions.
- `residency_days.get_report` explains each rule's result.
- A test that still says "some days are missing" has an `untracked_days` attribute with the number of days still empty.

## Many trips at once

Put the calls in a script (**Settings → Automations & scenes → Scripts → Add script → Edit in YAML**) and run it once. Order matters: home country first, then trips, then part days.

```yaml
alias: Residency backfill
sequence:
  - action: residency_days.add_manual_days
    data: { person: person.alex, start_date: "2024-01-01", end_date: "2026-08-31", country: GB }
  - action: residency_days.add_manual_days
    data: { person: person.alex, start_date: "2026-03-11", end_date: "2026-03-14", country: FR }
  - action: residency_days.add_manual_days
    data: { person: person.alex, start_date: "2026-03-11", country: GB, whole_day: false }
  - action: residency_days.add_manual_days
    data: { person: person.alex, start_date: "2026-03-15", country: FR, whole_day: false }
```

Good sources for past trips are booking emails, airline and rail apps, your passport stamps and your calendar.

# Decisions

A log of design decisions and why they were made. Add an entry when a decision is made or reversed; don't rewrite old entries; mark them superseded instead.

Format: **D-number. Title** (date) - status. Decision, then reasons.

---

**D1. A local HACS integration** (2026-12-20) - accepted.
Build a custom integration distributed through HACS that runs entirely inside Home Assistant.
Reasons: other people won't have the cloud services a personal setup might use. HACS is the normal home for community integrations, and getting into Home Assistant core isn't realistic for this kind of integration.

**D2. One config entry per person** (2026-12-20) - accepted.
Reasons: each person has their own location source, citizenships, facts and jurisdictions, and entities group naturally under one device per person.

**D3. Store country codes and time zones only, never coordinates** (2026-12-20) - accepted.
Reasons: day counting only needs the country and local date. Not keeping coordinates removes most of the privacy risk. See [privacy.md](privacy.md).

**D4. Offline geocoding from bundled public-domain data, no Python dependencies** (2026-12-20) - accepted.
Natural Earth 1:50m (plus 1:10m for territories it lacks) and IANA `zone.tab`.
Reasons: no network calls, no API keys, no supply-chain dependencies. 1:50m is accurate enough for countries at about 0.6 MB.

**D5. Rules are versioned YAML data, never code** (2026-12-20) - accepted.
Loaded with `yaml.safe_load` and validated against a fixed set of test types. A law change adds a dated version.
Reasons: contributors can correct rules without touching code, a malicious rule can only be wrong data, and past years keep their own rules.

**D6. Each jurisdiction's own day definition; the stricter reading when a source is silent** (2026-12-20) - accepted.
Reasons: countries genuinely differ (UK midnight, China full 24 hours). When a source doesn't say how part days count, counting any part of a day errs towards flagging residency, not missing it. The assumption is written in the rule's notes.

**D7. Status words avoid declaring residency** (2026-12-20) - accepted.
`threshold_met` / `below_threshold` / `indicative`, not "resident". The exception is `resident_by_status`, where citizenship or a green card decides it by law.
Reasons: day tests are usually one input among several. The integration is a record-keeping aid, not advice.

**D8. Only add rules that can be checked against a source, with verification tiers and review dates** (2026-12-20) - accepted.
`verification: official | secondary`, `last_reviewed`, and a monthly CI job that fails on rules older than a year.
Reasons: accuracy matters more than coverage, and users need to see how much to trust each rule.

**D9. Indicative rules for undefined or non-day tests** (2026-12-20) - accepted.
Germany, Austria, Sweden, Denmark, Switzerland and others use "six months" with undefined "short interruptions". These are modelled as continuous stays bridging gaps of up to 14 days and marked indicative. Countries with no day test (Netherlands, Belgium, France, Japan, Mexico...) show days only.
Reasons: showing the count is still useful, but the integration must not imply a legal answer the law doesn't give. The 14-day bridge is an assumption, written in each rule.

**D10. Approximate 12- and 36-month windows as 365 and 1,095 days** (2026-12-20) - accepted.
Reasons: simple and predictable. The difference is at most a day, and each rule notes it.

**D11. Citizenship-driven setup with derived facts** (2026-12-20) - accepted.
Setup asks for citizenships and tax countries, suggests rules and derives facts (such as whether Schengen 90/180 applies). User answers override derived facts.
Reasons: people with several nationalities and filing obligations can't sensibly pick from 98 rules by hand. Citizenship-based taxation (US) must not depend on day counts.

**D12. Suggest rules through Repairs after 30 days in a country** (2026-12-20) - accepted, threshold configurable.
Reasons: travel patterns change, and a one-click fixable issue is the native Home Assistant way to ask.

**D13. Schengen membership has dates; microstates count as inside** (2026-12-20) - accepted.
Croatia from 2023-01-01, Bulgaria and Romania from 2024-03-31. Monaco, San Marino and Vatican City are counted. Cyprus and Ireland are not members.
Reasons: past days must be counted against the membership that applied then. The microstates have open borders with the area.

**D14. All actions are admin-only; deleting history needs a typed confirmation** (2026-12-20) - accepted.
Reasons: the actions read or change people's location history. Home Assistant has no per-person permissions, so admin is the safe line. `delete_history` is irreversible.

**D15. Removing an entry keeps the person's history** (2026-12-20) - accepted.
Reasons: tax records can be needed years later, and an accidental removal must not destroy them. Deletion is a separate, explicit action.

**D16. Security posture of the repository** (2026-12-20) - accepted.
Protected `main` (PRs only, no force pushes or deletions, required checks), immutable releases and protected `v*` tags, SHA-pinned actions with a read-only token, approval for workflows from outside contributors, Dependabot, CodeQL, secret scanning with push protection, private vulnerability reporting. See [security.md](security.md).

**D17. Nothing is released until it has been tested on a non-production Home Assistant** (2026-12-20) - accepted.
Reasons: releases are immutable once published.

**D18. Generated documentation is checked in CI** (2026-12-20) - accepted.
Jurisdictions, sources, the README Sources section and translations are generated from the rule files. Tests fail if they are stale.
Reasons: the public description of sources must always match the rules.

**D19. Minimum Home Assistant 2026.2** (2026-12-20) - accepted.
Tested on 2026.2 (Python 3.13) and 2026.10 (Python 3.14). Brand images in the integration need 2026.3+ to display.

**D20. Portugal and Sweden count overnight days** (2026-12-20) - accepted, corrects an earlier rule.
The official sources count only days that include an overnight stay, so these rules use `midnight`. The first version used `any_part`.

**D21. Rewrite history once to remove a personal email address** (2026-12-20) - accepted.
The initial commit's author email was replaced with the maintainer's GitHub no-reply address, and `main` was force-pushed during a brief, deliberate pause of the `protect-main` ruleset. Commit ids changed; file contents did not. This is a one-off: history on `main` is otherwise never rewritten.

**D22. Current country state is the ISO code, not the name** (2026-12-20) - accepted.
Codes are stable and language-independent, so automations such as "country is not GB" keep working. The full name is in the `country_name` attribute, and the example dashboard displays that.

**D23. Don't report "below threshold" when the history is missing** (2026-12-20) - accepted.
Someone who installs in December would otherwise see a reassuring "below threshold" for a UK tax year that began in April, or a US look-back covering years never recorded. Such results now show `incomplete_history` with an `untracked_days` count, but only when the missing days could change the result. Countdowns are cleared once a test is met, so the UK no longer shows "4 to go" for someone already resident under the ties test.

**D24. The latest whole-day manual entry wins** (2026-12-20) - accepted, fixes a bug found before release.
Previously, two whole-day entries for the same date in different countries were both kept, and which one counted depended on database order (in practice, alphabetical by country). Now a new whole-day entry replaces earlier ones, and part days are applied after whole days. This makes "home country first, then trips on top" work as documented in `docs/adding-days.md`.

**D25. Lessons from the maintainer's own tracker** (2026-12-20) - accepted.
Residency Days started from a bespoke tracker built the day before. Its edge cases were reviewed and carried over:

- *Overnight journeys* (its D54): a gap between readings in two different countries is time in transit, so an overnight flight's midnight counts for no country and the landing day does not count for the country left. Previously each reading held until the next, for up to 36 hours, which put an overnight flight's midnight in the departure country.
- *A silent phone abroad* (its D10): a phone with data roaming off keeps showing its last country. Readings are no longer recorded once the phone has been silent for 12 hours (24 at home), judged by the newest report from the source, its tracker or any entity on the same device (a battery sensor keeps a phone sitting in a hotel from looking silent). The gap sensor turns on straight away. Same-country gaps hold for at most 12 hours (was 36).
- *Full days outside the US* (its Form 2555 figure): for US citizens abroad the substantial presence test is moot, so the US result now also shows full days outside the US in the last 12 months for the FEIE physical presence test (330).
- *Points to check* (its accountant reports, D38): every result lists what an adviser should look at, including midnights in transit and days entered by hand. The transit exception is flagged, not applied (its D39).
- *Local dates* (its D55): manual days are local calendar dates where you were, which the guide now says, since booking feeds often use UTC.
- *Android* (its D9): a geocoded sensor's literal `"null"` time zone is ignored, and a country code must be two letters.
- *Cyprus and Schengen* (its D13): still excluded; the note now records the Commission's 1 December 2026 conclusion.

Not carried over, because they are specific to that tracker: bookings and TripIt as secondary evidence, per-person home assumptions, and emailed reports.

**D26. Look back by year and jurisdiction with select entities** (2026-12-20) - accepted.
The sensors show the current tax period; people also need earlier years (last year's return, the US look-back years). Pickers are select entities rather than dashboard-only helpers, so they work on any dashboard with no extra setup and are covered by the integration's tests. One look-back sensor follows the pickers, instead of a sensor per year and jurisdiction, to keep the entity count small.

**D27. Cover people who move country, including several times a year** (2026-12-20) - accepted.
Moves are detected from the record rather than asked for, using settled stays of 60 nights with trips of up to a month absorbed, so holidays aren't moves. Each rule may record its part-year treatment with sources; nine do so far, and the rest say plainly that it isn't recorded. Answers can be given per tax year because they genuinely change in the year of a move. The integration flags and counts but doesn't apply split-year or part-year rules, because they depend on homes, work and intentions.

**D28. Releases carry a ZIP that HACS installs, so downloads can be counted** (2026-12-28) - accepted.
`zip_release` in `hacs.json`, with `residency_days.zip` attached by a new Release workflow. Reasons: there was no way to know roughly how many people use this, and a count kept by GitHub needs nothing from anyone's home. Only a total per release is visible. It is said in the README, the privacy page and the release notes. Installing from the default branch is hidden, because it has no such file.

**D29. Diagnostics name neither the person nor a country** (2026-12-29) - accepted, after the HACS review.
People attach diagnostics to public issues. The location source is shown only as a kind of entity, and tracked jurisdictions and results only as counts. Counts are given just for the statuses that point at a setup problem, because others give facts away on their own (`resident_by_status` suggests citizenship). The cost is that a bug in one country's rule can't be diagnosed from the file: ask the reporter which country it is.

**D30. Listed in HACS by default; 0.1.3 released for its README** (2026-12-29) - accepted.
hacs/default #16853 was merged on 29 December. Reasons for the release: HACS shows the README inside the release, and 0.1.2's still told people to add a custom repository. Later releases reach HACS by themselves, with no further review.

**D31. Readings taken on a plane are not recorded** (2026-12-31) - accepted.
With WiFi on board, a phone can report the countries below, and a single reading was enough to count a day there: Iceland for Schengen, or the US on the way to Canada. Speed or altitude from the Companion app decides it. Jumps between readings don't: after a flight spent offline, the first reading on the ground is a jump too, and it must count. Speed and altitude are read, never stored. Only the Companion app is believed, because other trackers report km/h, knots or feet, and a car must not look like a plane. Readings are skipped rather than stored and marked, so a flight on WiFi gives the same result as one in flight mode. Readings recorded before 0.1.4 are left alone, since the record can't show which were in the air; `exclude_days` corrects them.

**D32. People who help are thanked in the README** (2027-01-01) - accepted.
It follows the All Contributors specification, so reports, ideas and testing count, not only commits, which are all that GitHub's own list shows. The table is made with its command-line tool rather than its GitHub app, which would need write access to the repository. The table starts with the first person added. See [CONTRIBUTING.md](../CONTRIBUTING.md#credit).

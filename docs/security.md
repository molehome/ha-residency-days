# Security

How the project protects users' data and its own code, and the results of security reviews. Keep this up to date when controls change or a review is done. To report a vulnerability, see [SECURITY.md](../SECURITY.md).

## Controls in the integration

| Area | Control |
|---|---|
| Data minimisation | Only country codes and time zones are stored; coordinates are never written ([privacy.md](privacy.md)) |
| Storage | SQLite file created with owner-only permissions (`0600`); all SQL is parameterised |
| Network | None. No requests leave Home Assistant |
| Dependencies | No third-party Python requirements |
| Rule files | Data only, loaded with `yaml.safe_load` and validated against a fixed schema |
| Actions | Admin-only (`async_register_admin_service`); input validated (dates bounded to 10 years, country codes `^[A-Z]{2}$`, fixed reason list); `delete_history` needs `confirm: DELETE` |
| Repairs fix flow | Adds only a known rule to an entry of this integration |
| Diagnostics | No location history; person, location source, tracked jurisdictions, citizenships, tax countries and facts left out or redacted |
| Load | Change-triggered sampling at most once a minute; observations at most every 55 minutes unless the country changes |
| Bundled data | Reproducible build with input and output hashes in `data/provenance.json`, checked by tests |

## Controls in the repository

| Area | Control |
|---|---|
| Branches | `main` ruleset: pull requests only, required checks (hassfest, hacs, tests), no force pushes or deletions, no bypass |
| Releases | Published only by the Release workflow, from `main`, after every check passes on that commit; the only job allowed to write to the repository. It packs committed files only. Immutable releases; `v*` tags cannot be moved or deleted |
| Actions | Pinned to full commit SHAs (enforced by a repository setting); default token read-only; workflows can't create or approve PRs; outside contributors' workflows need approval; no `pull_request_target`; no secrets used |
| Dependencies | Dependabot for GitHub Actions and the pinned test requirements, except `habluetooth`, which is held because 10.x breaks Home Assistant's test harness |
| Scanning | CodeQL default setup, secret scanning with push protection, Dependabot alerts |
| Reporting | Private vulnerability reporting enabled |
| Review | `CODEOWNERS` routes every change to the maintainer |

## Review 2026-12-20

Scope: all code, rule files, bundled data, workflows, repository settings and git history as of 2026-12-20, plus the fixes below. (Commit ids before the history rewrite in finding 11 no longer exist on `main`.) Tools: bandit, detect-secrets, manual review.

| # | Finding | Severity | Status |
|---|---|---|---|
| 1 | Any Home Assistant user, not only admins, could call the actions and read (`export`, `get_report`) or change any person's history | Medium | Fixed: all actions admin-only |
| 2 | Diagnostics included citizenships, tax countries and facts, which users may post publicly in issues | Low | Fixed: redacted |
| 3 | Database file created with default permissions | Low | Fixed: `0600` on creation |
| 4 | Country codes accepted any two characters, so values like `=1` could reach CSV exports | Low | Fixed: `^[A-Z]{2}$` |
| 5 | Repair flow trusted the rule id from issue data and used `assert` for input checking | Low | Fixed: validated, no `assert` |
| 6 | Every GPS update triggered a geocode and a database read | Low | Fixed: at most once a minute |
| 7 | Test requirements unpinned in CI | Low | Fixed: pinned, updated by Dependabot |
| 8 | No way to delete a person's history short of deleting the database | Low (privacy) | Fixed: `delete_history` action |
| 9 | Bundled map data had no recorded provenance and was not byte-reproducible | Low | Fixed: reproducible build, `provenance.json`, hash test |
| 10 | Public release checklist named the maintainer's internal host | Info | Fixed: removed |
| 11 | The repository's initial commit (created in the GitHub web UI) recorded the maintainer's personal email address as its author | Info | Fixed 2026-12-20: history rewritten to the GitHub no-reply address (file contents unchanged, so commit ids changed). GitHub Support asked to purge cached copies reachable from old pull request refs. Account email privacy settings recommended to stop it recurring |
| 12 | Home Assistant's recorder keeps history of the integration's sensors for 10 days by default | Info | Documented, with an exclude snippet, in [privacy.md](privacy.md) |

No secrets were found in the code or history. bandit reported no medium or high findings.

## HACS review 2026-12-29

| # | Finding | Severity | Status |
|---|---|---|---|
| 13 | Diagnostics included the location source's entity id, which usually carries the person's name (reported by the HACS reviewer) | Low (privacy) | Fixed in 0.1.2: only the kind of entity is shown |
| 14 | Diagnostics listed the tracked jurisdictions and each result, which could give away tax countries and citizenship although both were redacted | Low (privacy) | Fixed in 0.1.2: counts only |

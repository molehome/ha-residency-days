# Release checklist (v0.1.0)

In order:

1. [x] Tested on a live Home Assistant (2026.12.3): installed from the Marketplace as a custom repository, a person added, history filled in with `add_manual_days`, sensors, pickers, `get_report` and `export` checked.
2. [ ] Confirm `version` in `custom_components/residency_days/manifest.json` is `0.1.0`.
3. [ ] Confirm the latest Validate run on `main` is green (hassfest, hacs, tests) and CodeQL has no alerts.
4. [ ] Publish the GitHub release: tag `v0.1.0` on `main`, title `v0.1.0`, body from `docs/release/v0.1.0.md`. Releases are immutable once published.
5. [ ] In Home Assistant (Settings → Marketplace → Residency Days), switch from the commit to `v0.1.0` and restart, to check the release is picked up.
6. [ ] Submit to the HACS default list using `docs/release/hacs-default-pr.md`. Copy the current template from `hacs/default` and fill it in completely: an incomplete or inaccurate template gets the PR closed.

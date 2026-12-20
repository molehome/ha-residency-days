# Release checklist (v0.1.0)

Nothing here has been done yet. In order:

1. [ ] Test on a throwaway Home Assistant instance (not your live one): install via HACS custom repository, add a person, check sensors, run `get_report` and `export`.
2. [ ] Confirm `version` in `custom_components/residency_days/manifest.json` is `0.1.0`.
3. [ ] Confirm the latest Validate run on `main` is green (hassfest, hacs, tests) and CodeQL has no alerts.
4. [ ] Publish the GitHub release: tag `v0.1.0` on `main`, title `v0.1.0`, body from `docs/release/v0.1.0.md`. Releases are immutable once published.
5. [ ] Install from the release in the test Home Assistant to check HACS picks it up.
6. [ ] Optional: submit to the HACS default list using `docs/release/hacs-default-pr.md`.

# Contributing

Thanks for helping. The most valuable contributions are corrections to the rules.

## Rule files

Each jurisdiction is one YAML file in `custom_components/residency_days/rules/`, named after its id. Rules are **data only**: they are loaded with `yaml.safe_load` and validated against a fixed set of test types, so a rule file cannot run code.

Every rule needs:

- `sources`: at least one `https://` link, preferably the tax authority's own page.
- `versions`: each with `effective_from`, so past years keep being counted by the rule that applied then. When a law changes, **add a version**; don't edit the old one.
- `confidence`: `day_test` for a mechanical day count, `indicative` where the law has no fixed test or leaves terms undefined.

Test types: `threshold`, `lookback` (weighted years), `rolling` (any N-day window), `continuous` (stay with allowed short absences), `uk_srt`, `stay_limit`.

Day definitions: `any_part`, `fraction`, `midnight`, `full_day`.

## Pull requests

1. Add or update the rule file.
2. Add a test in `tests/test_engine.py`, ideally a worked example published by the tax authority.
3. Run `python scripts/build_docs.py` to regenerate `docs/jurisdictions.md`.
4. Run `ruff check . && ruff format --check . && pytest`.

Pull requests that change `.github/workflows/`, `manifest.json` or any Python file get extra scrutiny.

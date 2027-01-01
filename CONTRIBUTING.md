# Contributing

Thanks for helping. The most valuable contributions are corrections to the rules.

## Rule files

Each jurisdiction is one YAML file in `custom_components/residency_days/rules/`, named after its id. Rules are **data only**: they are loaded with `yaml.safe_load` and validated against a fixed set of test types, so a rule file cannot run code.

Every rule needs:

- `sources`: at least one `https://` link, preferably the tax authority's own page.
- `versions`: each with `effective_from`, so past years keep being counted by the rule that applied then. When a law changes, **add a version**; don't edit the old one.
- `confidence`: `day_test` for a mechanical day count, `indicative` where the law has no fixed test or leaves terms undefined.
- `verification`: `official` if you checked the tax authority's own guidance or the law; `secondary` for a reputable adviser summary.
- `last_reviewed`: the date you checked it. Bump it whenever you re-check a rule, even if nothing changed.
- Optional `part_year`: how the country treats a year in which someone arrives or leaves. `treatment` is `split_year`, `part_year`, `dual_status` or `whole_year`, with a one-paragraph `summary` and its own https `sources`.
- Optional `resident_if`: `citizen:XX` entries or fact ids that make someone resident regardless of days (e.g. US citizenship).

Test types: `threshold`, `lookback` (weighted years; options `current_at_least`, `count_period_if_at_least`, `previous_each_more_than`, `any_period_at_least`), `rolling` (any N-day window; `anchor: end` when the window must end in the tax year), `continuous` (stay with allowed short absences), `uk_srt`, `stay_limit`.

Day definitions: `any_part`, `fraction`, `midnight`, `full_day`.

## Pull requests

1. Add or update the rule file.
2. Add a test in `tests/test_engine.py`, ideally a worked example published by the tax authority.
3. Run `python scripts/build_docs.py` and `python scripts/build_translations.py`. This regenerates `docs/jurisdictions.md`, `docs/sources.md`, the Sources section of the README and the translations. CI fails if they are out of date, so the public source list always matches the rules.
4. Run `ruff check . && ruff format --check . && pytest`.

Pull requests that change `.github/workflows/`, `manifest.json` or any Python file get extra scrutiny.

## Credit

Reports and ideas count as much as code. Anyone who sends a useful bug report, idea, test, document or change can be thanked in the README's Contributors table, which follows the
[All Contributors](https://github.com/all-contributors/all-contributors) specification. Nobody is listed yet, so the table isn't there. Being listed gives no access to the repository. Would you rather not be listed, or under another name? Say so in your issue or pull request, at any time.

The maintainer decides who is added, and for what. The list is `.all-contributorsrc`. Don't edit the table by hand: with Node 22.22 or later, run this and send both files in a pull request.

```bash
npx @all-contributors/cli@7.2.2 add THEIR-GITHUB-NAME bug,ideas
```

The [emoji key](https://allcontributors.org/en/project/specification/emoji-key) has the words to use.

**The first person to be added:** put this in `README.md`, above the licence, before running the command.

```markdown
## Contributors

Thank you to everyone who has helped:

<!-- ALL-CONTRIBUTORS-LIST:START - Do not remove or modify this section -->
<!-- ALL-CONTRIBUTORS-LIST:END -->
```

## Keeping the design documents current

If a change alters behaviour, storage, security controls or a past decision, update the matching document in the same pull request:

- [docs/design.md](docs/design.md): how it works
- [docs/decisions.md](docs/decisions.md): add a new dated decision (don't rewrite old ones; mark them superseded)
- [docs/privacy.md](docs/privacy.md): anything about what is stored, where, or who can access it
- [docs/security.md](docs/security.md): controls and review results
- [docs/backlog.md](docs/backlog.md): known problems and ideas for later, with the date; delete an entry when it is done

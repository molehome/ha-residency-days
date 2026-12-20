"""Regenerate docs/jurisdictions.md from the rule files.

Usage: python scripts/build_docs.py
"""

from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from custom_components.residency_days.engine.rules import load_rules  # noqa: E402

DEF = {
    "any_part": "any part of a day",
    "fraction": "any fraction of a day",
    "midnight": "present at midnight",
    "full_day": "full 24 hours only",
}


def main() -> None:
    rules = load_rules(ROOT / "custom_components" / "residency_days" / "rules")
    out = [
        "# Jurisdictions",
        "",
        "Generated from the files in `custom_components/residency_days/rules/` by `scripts/build_docs.py`.",
        "Do not edit by hand.",
        "",
        "**Source**: `official` means checked against the tax authority or the law itself; `secondary` means checked "
        "against a Big Four firm's country summary (PwC Worldwide Tax Summaries) and should be confirmed against an "
        "official source.",
        "",
        "| Id | Jurisdiction | Type | Counts | Period | Test | Source | Reviewed |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in sorted(rules.values(), key=lambda r: (r.kind != "tax", r.name)):
        v = r.current
        p = v.period
        period = "calendar year"
        if (p.start_month, p.start_day) != (1, 1):
            period = f"from {p.start_day} {_m(p.start_month)}"
        if r.kind == "stay_limit":
            period = f"rolling {v.tests[0]['window_days']} days"
        kind = "stay limit" if r.kind == "stay_limit" else ("day test" if r.confidence == "day_test" else "indicative")
        out.append(
            f"| `{r.id}` | {r.name} | {kind} | {DEF[v.day_definition]} | {period} | {r.summary} "
            f"| {r.verification} | {r.last_reviewed} |"
        )
    out += ["", "## Details", ""]
    for r in sorted(rules.values(), key=lambda r: r.name):
        out += [f"### {r.name} (`{r.id}`)", "", r.summary, ""]
        if r.facts:
            out += ["Facts you can set in the options:", ""]
            out += [f"- `{f.id}`: {f.label}" for f in r.facts]
            out.append("")
        if r.notes:
            out += ["Notes:", ""] + [f"- {n}" for n in r.notes] + [""]
        out += ["Sources:", ""] + [f"- <{s}>" for s in r.sources] + [""]
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "jurisdictions.md").write_text("\n".join(out), encoding="utf-8")
    print(f"{len(rules)} rules documented")


def _m(n: int) -> str:
    return ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][n - 1]


if __name__ == "__main__":
    main()

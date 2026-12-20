"""Regenerate docs/jurisdictions.md, docs/sources.md and the README sources section from the rule files.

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
        if r.part_year:
            out += (
                [
                    f"**Moving in or out during the year** ({r.part_year['treatment'].replace('_', ' ')}): "
                    + r.part_year["summary"],
                    "",
                ]
                + [f"- <{u}>" for u in r.part_year["sources"]]
                + [""]
            )
        if r.notes:
            out += ["Notes:", ""] + [f"- {n}" for n in r.notes] + [""]
        out += ["Sources:", ""] + [f"- <{s}>" for s in r.sources] + [""]
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "jurisdictions.md").write_text("\n".join(out), encoding="utf-8")
    (ROOT / "docs" / "sources.md").write_text(build_sources(rules), encoding="utf-8")
    update_readme(rules)
    print(f"{len(rules)} rules documented")


def _host(url: str) -> str:
    return url.split("/")[2].removeprefix("www.")


def build_sources(rules) -> str:
    official = [r for r in rules.values() if r.verification == "official"]
    secondary = [r for r in rules.values() if r.verification == "secondary"]
    oldest = min(r.last_reviewed for r in rules.values())
    newest = max(r.last_reviewed for r in rules.values())
    out = [
        "# Sources",
        "",
        "Generated from the rule files by `scripts/build_docs.py`. Do not edit by hand.",
        "",
        "## How rules are checked",
        "",
        "Every jurisdiction is a YAML file in `custom_components/residency_days/rules/`. Each one lists the sources it",
        "was written from and records two things about how it was checked:",
        "",
        "- **verification**",
        "  - `official`: checked against the tax authority's own guidance, the law itself, or the authority's own",
        "    submission to the OECD's tax residency pages.",
        "  - `secondary`: checked against a reputable adviser summary, usually PwC Worldwide Tax Summaries. Treat",
        "    these as a good starting point and confirm with an official source or adviser before relying on them.",
        "- **last_reviewed**: the date someone last re-checked the rule against its sources.",
        "",
        "Where a source is silent on a detail (most often how a part day counts), the rule takes the stricter",
        "reading and says so in its notes. Assumptions made for any other reason are also written in the notes.",
        "",
        "A scheduled CI job (`Rule review`, monthly) fails when any rule has not been reviewed for 365 days, so",
        "stale rules are visible. When a law changes, a new dated version is added to the rule file so earlier",
        "years keep being counted by the rule that applied then.",
        "",
        "## Summary",
        "",
        f"- Rules: {len(rules)} ({len(rules) - 1} countries and the Schengen 90/180 limit)",
        f"- Checked against official sources: {len(official)}",
        f"- Checked against secondary sources: {len(secondary)}",
        f"- Review dates: {oldest} to {newest}",
        "",
        "## Map and time zone data",
        "",
        "- Country boundaries: [Natural Earth](https://www.naturalearthdata.com/) 1:50m admin-0 countries, with",
        "  1:10m shapes for territories too small for 1:50m (Gibraltar). Public domain.",
        "- Time zones: IANA tz database `zone.tab`. Public domain.",
        "- Both are bundled and built by `scripts/build_geodata.py`; no lookups leave Home Assistant.",
        "",
        "## Sources by jurisdiction",
        "",
        "| Jurisdiction | Verification | Reviewed | Sources |",
        "|---|---|---|---|",
    ]
    for r in sorted(rules.values(), key=lambda r: r.name):
        urls = list(r.sources) + [u for u in (r.part_year or {}).get("sources", []) if u not in r.sources]
        links = "<br>".join(f"[{_host(u)}]({u})" for u in urls)
        out.append(f"| {r.name} (`{r.id}`) | {r.verification} | {r.last_reviewed} | {links} |")
    out += [
        "",
        "## Reporting a problem with a source",
        "",
        "Open an issue or a pull request that changes the rule file, quoting the official source. See",
        "[CONTRIBUTING.md](../CONTRIBUTING.md).",
        "",
    ]
    return "\n".join(out)


START = "<!-- sources:start -->"
END = "<!-- sources:end -->"


def update_readme(rules) -> None:
    path = ROOT / "README.md"
    text = path.read_text(encoding="utf-8")
    official = sum(1 for r in rules.values() if r.verification == "official")
    block = "\n".join(
        [
            START,
            "## Sources",
            "",
            "Each rule is written from cited sources and records how it was checked. Of the "
            f"{len(rules)} rules, {official} are checked against official sources (tax authorities, the law, or",
            f"the authorities' OECD submissions) and {len(rules) - official} against a reputable adviser summary"
            " (mainly PwC Worldwide Tax Summaries).",
            "Every rule has a `last_reviewed` date, and a monthly CI job flags any rule not re-checked within a year.",
            "",
            "Full list of sources per jurisdiction, how verification works, and the map data: "
            "[docs/sources.md](docs/sources.md).",
            END,
        ]
    )
    if START in text:
        before, rest = text.split(START, 1)
        after = rest.split(END, 1)[1]
        text = before + block + after
    else:
        text = text.replace("## Contributing", block + "\n\n## Contributing", 1)
    path.write_text(text, encoding="utf-8")


def _m(n: int) -> str:
    return ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][n - 1]


if __name__ == "__main__":
    main()

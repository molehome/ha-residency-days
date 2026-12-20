"""Load and validate jurisdiction rule files (YAML, data only - never code)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from fractions import Fraction
from pathlib import Path
from typing import Any

import yaml

from .periods import PeriodSpec

DAY_DEFINITIONS = {"any_part", "midnight", "full_day", "fraction"}
PART_YEAR_TREATMENTS = {"split_year", "part_year", "dual_status", "whole_year"}
TEST_TYPES = {"threshold", "lookback", "rolling", "continuous", "uk_srt", "stay_limit"}
KINDS = {"tax", "stay_limit"}
CONFIDENCE = {"day_test", "indicative"}
VERIFICATION = {"official", "secondary"}
ROLLING_ANCHORS = {"touch", "end"}


class RuleError(ValueError):
    """A rule file is invalid."""


@dataclass(frozen=True, slots=True)
class Fact:
    id: str
    label: str
    type: str  # bool | int
    default: Any


@dataclass(frozen=True, slots=True)
class TerritoryMember:
    country: str
    since: date | None = None
    until: date | None = None

    def active(self, d: date) -> bool:
        return (self.since is None or d >= self.since) and (self.until is None or d <= self.until)


@dataclass(frozen=True, slots=True)
class Version:
    effective_from: date
    day_definition: str
    period: PeriodSpec
    tests: tuple[dict, ...]
    reference_days: int | None = None


@dataclass(frozen=True, slots=True)
class Rule:
    id: str
    name: str
    kind: str
    confidence: str
    summary: str
    territory: tuple[TerritoryMember, ...]
    versions: tuple[Version, ...]
    sources: tuple[str, ...]
    notes: tuple[str, ...] = ()
    facts: tuple[Fact, ...] = ()
    home_countries: tuple[str, ...] = field(default=())
    last_reviewed: date | None = None
    verification: str = "secondary"
    resident_if: tuple[str, ...] = ()
    # Optional extra count of full days outside the territory in a rolling window (e.g. the US FEIE test).
    outside: dict | None = None
    # How a year with a move in or out is treated: split_year, part_year, dual_status or whole_year.
    part_year: dict | None = None

    def territory_on(self, d: date) -> frozenset[str]:
        return frozenset(m.country for m in self.territory if m.active(d))

    def version_for(self, d: date) -> Version:
        chosen = None
        for v in self.versions:  # sorted ascending
            if v.effective_from <= d:
                chosen = v
        if chosen is None:
            chosen = self.versions[0]
        return chosen

    @property
    def current(self) -> Version:
        return self.versions[-1]


def _date(value: Any, where: str) -> date:
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError as err:
        raise RuleError(f"{where}: bad date {value!r}") from err


def parse_weight(value: Any) -> Fraction:
    return Fraction(str(value))


def _check_test(test: dict, where: str, fact_ids: set[str]) -> dict:
    if not isinstance(test, dict):
        raise RuleError(f"{where}: test must be a mapping")
    ttype = test.get("type")
    if ttype not in TEST_TYPES:
        raise RuleError(f"{where}: unknown test type {ttype!r}")
    for key in ("id", "label"):
        if not isinstance(test.get(key), str):
            raise RuleError(f"{where}: test needs a string {key}")
    if ttype in {"threshold", "lookback", "rolling", "continuous"}:
        given = ("at_least" in test) + ("more_than" in test) + bool(test.get("majority_of_period"))
        if test.get("majority_of_period") and ttype != "threshold":
            raise RuleError(f"{where}: majority_of_period only works with threshold")
        if given != 1:
            raise RuleError(f"{where}: give exactly one of at_least / more_than / majority_of_period")
    if ttype == "lookback":
        weights = test.get("weights")
        if not isinstance(weights, list) or not weights:
            raise RuleError(f"{where}: lookback needs weights")
        for w in weights:
            parse_weight(w)
    if ttype == "rolling" and not isinstance(test.get("window_days"), int):
        raise RuleError(f"{where}: rolling needs window_days")
    if ttype == "rolling" and test.get("anchor", "touch") not in ROLLING_ANCHORS:
        raise RuleError(f"{where}: bad rolling anchor")
    if ttype == "stay_limit":
        for key in ("window_days", "max_days"):
            if not isinstance(test.get(key), int):
                raise RuleError(f"{where}: stay_limit needs {key}")
    for key in ("applies_if", "unless"):
        if key in test and test[key] not in fact_ids:
            raise RuleError(f"{where}: {key} refers to unknown fact {test[key]!r}")
    return dict(test)


def parse_rule(raw: dict, source: str = "<rule>") -> Rule:
    if not isinstance(raw, dict):
        raise RuleError(f"{source}: top level must be a mapping")
    for key in ("id", "name", "kind", "confidence", "summary"):
        if not isinstance(raw.get(key), str):
            raise RuleError(f"{source}: missing string field {key}")
    if raw["kind"] not in KINDS:
        raise RuleError(f"{source}: bad kind")
    if raw["confidence"] not in CONFIDENCE:
        raise RuleError(f"{source}: bad confidence")
    sources = raw.get("sources")
    if (
        not isinstance(sources, list)
        or not sources
        or not all(isinstance(s, str) and s.startswith("https://") for s in sources)
    ):
        raise RuleError(f"{source}: needs at least one https source")

    if raw.get("verification") not in VERIFICATION:
        raise RuleError(f"{source}: verification must be one of {sorted(VERIFICATION)}")
    last_reviewed = _date(raw.get("last_reviewed"), source) if raw.get("last_reviewed") else None
    if last_reviewed is None:
        raise RuleError(f"{source}: missing last_reviewed")

    facts = []
    for f in raw.get("facts", []) or []:
        if f.get("type") not in {"bool", "int"} or not isinstance(f.get("id"), str):
            raise RuleError(f"{source}: bad fact {f!r}")
        facts.append(Fact(f["id"], str(f.get("label", f["id"])), f["type"], f.get("default")))
    fact_ids = {f.id for f in facts}
    resident_if = tuple(str(x) for x in raw.get("resident_if", []) or [])
    for item in resident_if:
        if not (item.startswith("citizen:") and len(item) == 10) and item not in fact_ids:
            raise RuleError(f"{source}: resident_if entry {item!r} is neither citizen:XX nor a fact")

    outside = raw.get("full_days_outside")
    if outside is not None:
        if not (
            isinstance(outside, dict)
            and isinstance(outside.get("window_days"), int)
            and isinstance(outside.get("at_least"), int)
            and isinstance(outside.get("label"), str)
            and str(outside.get("source", "")).startswith("https://")
        ):
            raise RuleError(f"{source}: full_days_outside needs window_days, at_least, label and an https source")

    part_year = raw.get("part_year")
    if part_year is not None:
        if not (
            isinstance(part_year, dict)
            and part_year.get("treatment") in PART_YEAR_TREATMENTS
            and isinstance(part_year.get("summary"), str)
            and part_year.get("sources")
            and all(str(u).startswith("https://") for u in part_year["sources"])
        ):
            raise RuleError(f"{source}: part_year needs a treatment, a summary and https sources")
        part_year = {**part_year, "summary": " ".join(part_year["summary"].split())}

    territory = []
    for t in raw.get("territory", []):
        if isinstance(t, str):
            territory.append(TerritoryMember(t.upper()))
        elif isinstance(t, dict) and isinstance(t.get("country"), str):
            territory.append(
                TerritoryMember(
                    t["country"].upper(),
                    _date(t["since"], source) if t.get("since") else None,
                    _date(t["until"], source) if t.get("until") else None,
                )
            )
        else:
            raise RuleError(f"{source}: bad territory entry {t!r}")
    if not territory:
        raise RuleError(f"{source}: empty territory")

    versions = []
    for i, v in enumerate(raw.get("versions", [])):
        where = f"{source} version {i}"
        dd = v.get("day_definition")
        if dd not in DAY_DEFINITIONS:
            raise RuleError(f"{where}: bad day_definition {dd!r}")
        tests = tuple(_check_test(t, where, fact_ids) for t in v.get("tests", []) or [])
        if raw["confidence"] == "day_test" and not tests:
            raise RuleError(f"{where}: day_test rules need at least one test")
        versions.append(
            Version(
                _date(v.get("effective_from", "1900-01-01"), where),
                dd,
                PeriodSpec.from_config(v.get("period", {"type": "calendar_year"})),
                tests,
                v.get("reference_days"),
            )
        )
    if not versions:
        raise RuleError(f"{source}: no versions")
    versions.sort(key=lambda v: v.effective_from)

    return Rule(
        id=raw["id"],
        name=raw["name"],
        kind=raw["kind"],
        confidence=raw["confidence"],
        summary=raw["summary"].strip(),
        territory=tuple(territory),
        versions=tuple(versions),
        sources=tuple(sources),
        notes=tuple(str(n).strip() for n in raw.get("notes", []) or []),
        facts=tuple(facts),
        home_countries=tuple(c.upper() for c in raw.get("home_countries", []) or []),
        last_reviewed=last_reviewed,
        verification=raw["verification"],
        resident_if=resident_if,
        outside=outside,
        part_year=part_year,
    )


def load_rules(directory: Path) -> dict[str, Rule]:
    """Load every *.yaml file in ``directory`` (blocking I/O)."""
    rules: dict[str, Rule] = {}
    for path in sorted(directory.glob("*.yaml")):
        with path.open(encoding="utf-8") as fh:
            raw = yaml.safe_load(fh)
        rule = parse_rule(raw, path.name)
        if rule.id != path.stem:
            raise RuleError(f"{path.name}: id {rule.id!r} must match file name")
        if rule.id in rules:
            raise RuleError(f"duplicate rule id {rule.id}")
        rules[rule.id] = rule
    return rules

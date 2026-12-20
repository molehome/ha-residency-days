"""Derive rule facts and suggested rules from citizenships and tax countries."""

from __future__ import annotations

from typing import Any

from .rules import Rule

EU_EEA_CH = frozenset(
    "AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE IS LI NO CH".split()
)


def derive_facts(citizenships: list[str], tax_countries: list[str]) -> dict[str, Any]:
    """Facts that follow from who the person is. User answers override these."""
    cit = {c.upper() for c in citizenships}
    tax = {c.upper() for c in tax_countries}
    facts: dict[str, Any] = {"citizenships": sorted(cit)}
    if cit:
        facts["schengen_90_180_applies"] = not (cit & EU_EEA_CH)
    if "IN" in cit and "IN" not in tax:
        facts["in_visiting_citizen_or_pio"] = True
    return facts


def merge_facts(derived: dict[str, Any], user: dict[str, Any]) -> dict[str, Any]:
    merged = dict(derived)
    for key, value in user.items():
        if value is not None:
            merged[key] = value
    return merged


def suggest_rules(
    rules: dict[str, Rule], citizenships: list[str], tax_countries: list[str], home: str | None
) -> list[str]:
    """Rules worth enabling for this person, in a stable order."""
    cit = {c.upper() for c in citizenships}
    tax = {c.upper() for c in tax_countries}
    if home:
        tax.add(home.upper())
    picked: list[str] = []
    for rule in sorted(rules.values(), key=lambda r: r.name):
        if rule.kind != "tax":
            continue
        if set(rule.home_countries) & tax:
            picked.append(rule.id)
        elif any(item.startswith("citizen:") and item[8:] in cit for item in rule.resident_if):
            picked.append(rule.id)
    if "schengen" in rules and (not cit or not (cit & EU_EEA_CH)):
        picked.append("schengen")
    return picked


def rules_for_country(rules: dict[str, Rule], country: str) -> list[Rule]:
    """Tax rules whose home country is ``country``."""
    return [r for r in rules.values() if r.kind == "tax" and country in r.home_countries]

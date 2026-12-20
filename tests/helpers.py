"""Helpers to build day records quickly."""

from __future__ import annotations

from datetime import date, timedelta

from custom_components.residency_days.engine.timeline import DayRecord


def stay(days: dict, country: str, start: date, n: int, midnight: bool = True) -> dict:
    """Mark ``n`` whole days in ``country`` starting at ``start``."""
    for i in range(n):
        d = start + timedelta(days=i)
        rec = days.setdefault(d, DayRecord(d))
        rec.any_part.add(country)
        if midnight:
            rec.midnight = country
            rec.full_day = country
        rec.complete = True
    return days


def year_days(country: str, year: int, n: int, days: dict | None = None) -> dict:
    return stay(days if days is not None else {}, country, date(year, 1, 1), n)

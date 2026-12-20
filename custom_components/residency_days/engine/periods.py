"""Counting periods: calendar years and fiscal years with any start day."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True, slots=True)
class Period:
    start: date
    end: date  # inclusive

    @property
    def label(self) -> str:
        if self.start.month == 1 and self.start.day == 1:
            return str(self.start.year)
        return f"{self.start.year}/{str(self.end.year)[-2:]}"

    def days(self):
        d = self.start
        while d <= self.end:
            yield d
            d += timedelta(days=1)

    def __contains__(self, d: date) -> bool:
        return self.start <= d <= self.end


@dataclass(frozen=True, slots=True)
class PeriodSpec:
    """How a jurisdiction slices time into tax years."""

    start_month: int = 1
    start_day: int = 1

    @classmethod
    def from_config(cls, cfg: dict) -> PeriodSpec:
        kind = cfg.get("type", "calendar_year")
        if kind == "calendar_year":
            return cls()
        if kind == "fiscal_year":
            month, day = (int(x) for x in str(cfg["start"]).split("-"))
            return cls(month, day)
        raise ValueError(f"unknown period type: {kind}")

    def _start_in_year(self, year: int) -> date:
        return date(year, self.start_month, self.start_day)

    def containing(self, d: date) -> Period:
        start = self._start_in_year(d.year)
        if d < start:
            start = self._start_in_year(d.year - 1)
        nxt = self._start_in_year(start.year + 1)
        return Period(start, nxt - timedelta(days=1))

    def shift(self, period: Period, n: int) -> Period:
        """Period ``n`` periods away (negative = earlier)."""
        return self.containing(self._start_in_year(period.start.year + n))

    def for_label_year(self, year: int) -> Period:
        """The period that starts in ``year``."""
        return self.containing(self._start_in_year(year))

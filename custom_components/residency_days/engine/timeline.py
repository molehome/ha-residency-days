"""Turn location observations into per-day presence records.

Pure Python, no Home Assistant imports, so it can be tested on its own.

An observation says "at instant T the person was in country C, local time
zone Z". Each observation is assumed to hold until the next one, but never for
longer than ``max_gap``; beyond that the time is *unknown*.

For every local calendar date the timeline records:

* ``any_part``  - every country the person was in at any moment of that date
* ``midnight``  - the country they were in at the end of the date (UK style)
* ``full_day``  - the country they were in for the whole 24 hours (China style)
* ``complete``  - whether the whole date is covered by known data
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DEFAULT_MAX_GAP = timedelta(hours=12)
# How long the last reading is assumed to hold before "now" (sampling is hourly).
TAIL_HOLD = timedelta(hours=2)
# A reading taken just before moving to another country only proves presence at that moment.
POINT_HOLD = timedelta(minutes=1)
UTC_ZONE = ZoneInfo("UTC")


@dataclass(frozen=True, slots=True)
class Observation:
    """One location sample."""

    ts: datetime  # timezone-aware
    country: str | None  # ISO 3166-1 alpha-2, None if unknown (e.g. at sea)
    tz: str | None = None  # IANA zone the person was in


@dataclass(frozen=True, slots=True)
class ManualDay:
    """A day the user entered by hand (backfill or correction)."""

    day: date
    country: str
    whole_day: bool = True


@dataclass(frozen=True, slots=True)
class Exclusion:
    """A day in a country that the user marks as not counting (e.g. transit)."""

    day: date
    country: str
    reason: str


@dataclass(slots=True)
class DayRecord:
    """Presence on one local calendar date."""

    day: date
    any_part: set[str] = field(default_factory=set)
    midnight: str | None = None
    full_day: str | None = None
    complete: bool = False
    manual: bool = False
    excluded: dict[str, str] = field(default_factory=dict)  # country -> reason

    def present(self, territory: frozenset[str], definition: str) -> bool:
        """Whether this day counts as a day in ``territory`` under ``definition``."""
        live = {c for c in self.any_part if c not in self.excluded}
        if definition == "any_part" or definition == "fraction":
            return bool(live & territory)
        if definition == "midnight":
            return self.midnight is not None and self.midnight in territory and self.midnight not in self.excluded
        if definition == "full_day":
            return self.full_day is not None and self.full_day in territory and self.full_day not in self.excluded
        raise ValueError(f"unknown day definition: {definition}")

    def present_not_midnight(self, territory: frozenset[str]) -> bool:
        """Present at some point but not at the end of the day (UK deeming rule)."""
        return self.present(territory, "any_part") and not self.present(territory, "midnight")


@dataclass(slots=True)
class _Segment:
    start: datetime
    end: datetime
    country: str | None
    tz: ZoneInfo


def _zone(name: str | None, fallback: ZoneInfo) -> ZoneInfo:
    if not name:
        return fallback
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return fallback


def _local_midnight(d: date, tz: ZoneInfo) -> datetime:
    return datetime.combine(d, time.min, tzinfo=tz)


def build_segments(
    observations: list[Observation],
    now: datetime,
    max_gap: timedelta = DEFAULT_MAX_GAP,
    default_tz: ZoneInfo = UTC_ZONE,
) -> list[_Segment]:
    """Return non-overlapping segments of known (or explicitly unknown) location."""
    obs = sorted(observations, key=lambda o: o.ts)
    segs: list[_Segment] = []
    for i, ob in enumerate(obs):
        start = ob.ts.astimezone(UTC)
        if i + 1 < len(obs):
            nxt_ob = obs[i + 1]
            nxt = nxt_ob.ts.astimezone(UTC)
            if nxt_ob.country == ob.country and nxt - start <= max_gap:
                # Same country either side of a short gap (phone asleep, HA restarting): it held.
                end = nxt
            else:
                # Moved country, or silent too long: we only know where they were at the reading.
                # The rest of the gap is unknown (in transit), so e.g. a midnight spent in the air
                # counts for no country, and a landing day doesn't count for the country left.
                end = min(nxt, start + POINT_HOLD)
        else:
            end = min(now.astimezone(UTC), start + TAIL_HOLD)
        if end <= start:
            continue
        segs.append(_Segment(start, end, ob.country, _zone(ob.tz, default_tz)))
    return segs


def build_days(
    observations: list[Observation],
    now: datetime,
    manual: list[ManualDay] | None = None,
    exclusions: list[Exclusion] | None = None,
    max_gap: timedelta = DEFAULT_MAX_GAP,
    default_tz: ZoneInfo = UTC_ZONE,
) -> dict[date, DayRecord]:
    """Build a DayRecord for every date touched by data, manual days or exclusions."""
    days: dict[date, DayRecord] = {}

    def rec(d: date) -> DayRecord:
        if d not in days:
            days[d] = DayRecord(d)
        return days[d]

    segs = build_segments(observations, now, max_gap, default_tz)

    # any_part and midnight
    for seg in segs:
        if seg.country is None:
            continue
        first = seg.start.astimezone(seg.tz).date()
        last = (seg.end - timedelta(microseconds=1)).astimezone(seg.tz).date()
        if _local_midnight(first, seg.tz) == seg.start:
            # A reading exactly at midnight: that midnight ends the previous day.
            rec(first - timedelta(days=1)).midnight = seg.country
        d = first
        while d <= last:
            rec(d).any_part.add(seg.country)
            # the instant that ends day d is the local midnight starting d+1
            end_of_d = _local_midnight(d + timedelta(days=1), seg.tz)
            if seg.start <= end_of_d < seg.end:
                rec(d).midnight = seg.country
            d += timedelta(days=1)

    # full_day and complete: merge contiguous segments into runs
    def runs(key):  # key(seg) -> grouping value or None to break
        out: list[tuple[datetime, datetime, ZoneInfo, object]] = []
        for seg in segs:
            k = key(seg)
            if k is None:
                continue
            if out and out[-1][3] == k and out[-1][1] == seg.start:
                s, _, tz, _ = out[-1]
                out[-1] = (s, seg.end, tz, k)
            else:
                out.append((seg.start, seg.end, seg.tz, k))
        return out

    def covered_dates(start: datetime, end: datetime, tz: ZoneInfo):
        d = start.astimezone(tz).date()
        last = end.astimezone(tz).date()
        while d <= last:
            if _local_midnight(d, tz) >= start and _local_midnight(d + timedelta(days=1), tz) <= end:
                yield d
            d += timedelta(days=1)

    for start, end, tz, country in runs(lambda s: s.country):
        for d in covered_dates(start, end, tz):
            rec(d).full_day = country  # type: ignore[assignment]
    for start, end, tz, _ in runs(lambda s: True if s.country is not None else None):
        for d in covered_dates(start, end, tz):
            rec(d).complete = True

    # Whole days first, so a part-day entry (e.g. the other country on a travel day) is never wiped out.
    for m in sorted(manual or [], key=lambda m: not m.whole_day):
        r = rec(m.day)
        r.manual = True
        r.any_part.add(m.country)
        if m.whole_day:
            r.any_part = {m.country}
            r.midnight = m.country
            r.full_day = m.country
            r.complete = True

    for ex in exclusions or []:
        rec(ex.day).excluded[ex.country] = ex.reason

    return days

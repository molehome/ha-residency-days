"""Evaluate jurisdiction rules against a person's day records."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from fractions import Fraction
from typing import Any

from .periods import Period
from .rules import Rule, Version, parse_weight
from .timeline import DayRecord

# Overall statuses
THRESHOLD_MET = "threshold_met"
BELOW_THRESHOLD = "below_threshold"
NEEDS_FACTS = "needs_facts"
INDICATIVE = "indicative"
NOT_APPLICABLE = "not_applicable"
WITHIN_LIMIT = "within_limit"
RESIDENT_BY_STATUS = "resident_by_status"
LIMIT_EXCEEDED = "limit_exceeded"
# Below the threshold, but the period includes days from before tracking began
# that have not been filled in, so the count may be too low.
INCOMPLETE_HISTORY = "incomplete_history"
# A run of at least this many midnights in one country counts as living there, for spotting moves.
MIN_STAY_NIGHTS = 60
# Trips away up to this long don't end a stay.
MAX_TRIP_NIGHTS = 31

# UK Statutory Residence Test, sufficient ties table (RDR3).
# (min_days, max_days, ties needed) for leavers (UK resident in >=1 of the 3
# previous tax years) and arrivers (not UK resident in any of them).
UK_TIES_LEAVER = ((16, 45, 4), (46, 90, 3), (91, 120, 2), (121, 182, 1))
UK_TIES_ARRIVER = ((46, 90, 4), (91, 120, 3), (121, 182, 2))


@dataclass(slots=True)
class TestResult:
    id: str
    label: str
    met: bool | None  # None = could not decide (missing facts) or skipped
    value: float | int | None = None
    threshold: str | None = None
    detail: str | None = None
    skipped: bool = False
    indicates: str = "resident"  # what met=True indicates: resident | non_resident | overstay


@dataclass(slots=True)
class RuleResult:
    rule_id: str
    name: str
    kind: str
    confidence: str
    status: str
    period_start: date
    period_end: date
    period_label: str
    day_definition: str
    days: int
    tests: list[TestResult] = field(default_factory=list)
    days_to_threshold: int | None = None
    threshold_days: int | None = None
    incomplete_days: int = 0
    untracked_days: int = 0
    deemed_days: int = 0
    extra: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        out = asdict(self)
        for key in ("period_start", "period_end"):
            out[key] = out[key].isoformat()
        out["points_to_check"] = self.points_to_check()
        return out

    def points_to_check(self) -> list[str]:
        """Things an adviser should look at before relying on this result."""

        def n(k: int, word: str) -> str:
            return f"{k} {word}{'' if k == 1 else 's'}"

        out = []
        if self.untracked_days:
            out.append(f"{n(self.untracked_days, 'day')} before tracking began with nothing entered.")
        if self.incomplete_days:
            out.append(f"{n(self.incomplete_days, 'day')} with gaps in the location record.")
        if transit := self.extra.get("transit_midnights"):
            out.append(
                f"{n(transit, 'midnight')} in transit (an overnight journey). Not counted for any country;"
                " check whether a transit rule applies."
            )
        if manual := self.extra.get("manual_days"):
            out.append(f"{n(manual, 'day')} entered by hand. Keep the evidence (bookings, boarding passes).")
        for m in self.extra.get("moves", []):
            py = self.extra.get("part_year")
            arrived = m["direction"] == "arrived"
            where = f"from {m['from']}" if arrived else f"for {m['to']}"
            what = (
                f"{'Arrived' if arrived else 'Left'} on {m['date']} ({where}):"
                f" {m['days_before']} days counted before, {m['days_after']} from then."
            )
            if py:
                out.append(f"{what} {py['summary']}")
            else:
                out.append(
                    f"{what} How this jurisdiction treats a year with a move isn't recorded here; ask an adviser."
                )
        if self.deemed_days:
            out.append(f"{n(self.deemed_days, 'day')} added by the UK deeming rule.")
        if self.status == NEEDS_FACTS:
            out.append("Some questions for this jurisdiction are unanswered, so the result is undecided.")
        if self.extra.get("full_days_outside_untracked"):
            out.append(
                f"The 12-month window for full days outside includes "
                f"{n(self.extra['full_days_outside_untracked'], 'day')} before tracking began."
            )
        return out


class Evaluator:
    """Evaluate rules for one person."""

    def __init__(
        self,
        days: dict[date, DayRecord],
        today: date,
        facts: dict[str, Any] | None = None,
        tracking_start: date | None = None,
        facts_by_year: dict[int, dict[str, Any]] | None = None,
    ) -> None:
        self.days = days
        self.today = today
        self.facts = facts or {}
        # Answers that hold for one tax year only, keyed by the year the period starts in.
        self.facts_by_year = {int(k): v for k, v in (facts_by_year or {}).items()}
        self._year: int | None = None
        self.tracking_start = tracking_start or (min(days) if days else today)
        self._territory: dict[tuple[str, date], frozenset[str]] = {}

    # -- day counting -------------------------------------------------------

    def present(self, rule: Rule, d: date, definition: str) -> bool:
        rec = self.days.get(d)
        if rec is None:
            return False
        key = (rule.id, d)
        territory = self._territory.get(key)
        if territory is None:
            territory = self._territory[key] = rule.territory_on(d)
        return rec.present(territory, definition)

    def count(self, rule: Rule, start: date, end: date, definition: str) -> int:
        n = 0
        d = start
        while d <= end:
            if self.present(rule, d, definition):
                n += 1
            d += timedelta(days=1)
        return n

    def count_period(self, rule: Rule, period: Period, definition: str | None = None) -> int:
        definition = definition or rule.version_for(period.start).day_definition
        return self.count(rule, period.start, period.end, definition)

    def incomplete(self, period: Period) -> int:
        start = max(period.start, self.tracking_start)
        end = min(period.end, self.today - timedelta(days=1))  # today is still in progress
        n = 0
        d = start
        while d <= end:
            rec = self.days.get(d)
            if rec is None or not rec.complete:
                n += 1
            d += timedelta(days=1)
        return n

    def untracked(self, start: date, end: date) -> int:
        """Days in [start, end] before tracking began that have no record (not even a manual day)."""
        last = min(end, self.tracking_start - timedelta(days=1), self.today)
        n = 0
        d = start
        while d <= last:
            if d not in self.days:
                n += 1
            d += timedelta(days=1)
        return n

    # -- facts --------------------------------------------------------------

    def fact(self, rule: Rule, fact_id: str) -> Any:
        value = self.facts_by_year.get(self._year, {}).get(fact_id) if self._year is not None else None
        if value is None:
            value = self.facts.get(fact_id)
        if value is None:
            for f in rule.facts:
                if f.id == fact_id:
                    return f.default
        return value

    def _applies(self, rule: Rule, test: dict) -> bool | None:
        if "applies_if" in test:
            v = self.fact(rule, test["applies_if"])
            if v is None:
                return None
            if not v:
                return False
        if "unless" in test:
            v = self.fact(rule, test["unless"])
            if v is None:
                return None
            if v:
                return False
        return True

    def _resident_by_status(self, rule: Rule) -> str | None:
        citizenships = {str(c).upper() for c in self.facts.get("citizenships", []) or []}
        for item in rule.resident_if:
            if item.startswith("citizen:"):
                if item[8:].upper() in citizenships:
                    return f"citizenship ({item[8:].upper()})"
            elif self.fact(rule, item):
                return item
        return None

    # -- helpers ------------------------------------------------------------

    @staticmethod
    def _cmp(value: float | Fraction, test: dict) -> tuple[bool, str, int]:
        if "at_least" in test:
            need = test["at_least"]
            return value >= need, f">= {need}", int(need)
        need = test["more_than"]
        return value > need, f"> {need}", int(need) + 1

    # -- test types ---------------------------------------------------------

    def _threshold(self, rule: Rule, version: Version, period: Period, test: dict, extra: int = 0):
        value = self.count_period(rule, period, version.day_definition) + extra
        if test.get("majority_of_period"):
            length = (period.end - period.start).days + 1
            need = length // 2 + 1
            met, thr = value >= need, f">= {need} (more than half of {length})"
        else:
            met, thr, need = self._cmp(value, test)
        return TestResult(test["id"], test["label"], met, value, thr), value, need

    def _lookback(self, rule: Rule, period: Period, test: dict):
        spec = rule.version_for(period.start).period
        weights = [parse_weight(w) for w in test["weights"]]
        floor = test.get("count_period_if_at_least", 0)
        total = Fraction(0)
        counts = []
        for i, w in enumerate(weights):
            p = spec.shift(period, -i)
            c = self.count_period(rule, p)
            counts.append({"period": p.label, "days": c, "weight": str(w)})
            if c >= floor:
                total += w * c
        met, thr, need = self._cmp(total, test)
        notes = []
        cur = counts[0]["days"]
        if "current_at_least" in test and cur < test["current_at_least"]:
            met = False
            notes.append(f"needs at least {test['current_at_least']} days in the current period")
        if "current_more_than" in test and cur <= test["current_more_than"]:
            met = False
            notes.append(f"needs more than {test['current_more_than']} days in the current period")
        if "any_period_at_least" in test:
            lim = test["any_period_at_least"]
            if not any(c["days"] >= lim for c in counts):
                met = False
                notes.append(f"one of the periods needs at least {lim} days")
        if "previous_each_more_than" in test:
            lim = test["previous_each_more_than"]
            if any(c["days"] <= lim for c in counts[1:]):
                met = False
                notes.append(f"each earlier period needs more than {lim} days")
        value = round(float(total), 2)
        detail = "; ".join(notes) if notes else None
        res = TestResult(test["id"], test["label"], met, value, thr, detail)
        earliest = spec.shift(period, -(len(weights) - 1)).start
        return res, counts, value, need, earliest

    def _rolling(self, rule: Rule, period: Period, test: dict):
        win = test["window_days"]
        definition = rule.version_for(period.start).day_definition
        lo = period.start - timedelta(days=win - 1)
        hi = min(period.end + timedelta(days=win - 1), self.today)
        flags = []
        d = lo
        while d <= hi:
            flags.append(1 if self.present(rule, d, definition) else 0)
            d += timedelta(days=1)
        best, best_end, run = 0, None, 0
        # windows ending on e, for e such that the window starts or ends in the period
        for idx in range(len(flags)):
            run += flags[idx]
            if idx >= win:
                run -= flags[idx - win]
            end = lo + timedelta(days=idx)
            start = end - timedelta(days=win - 1)
            if end in period or (test.get("anchor", "touch") == "touch" and start in period):
                if run > best:
                    best, best_end = run, end
        met, thr, need = self._cmp(best, test)
        detail = None
        if best_end is not None:
            detail = f"busiest {win}-day window ends {best_end.isoformat()}"
        return TestResult(test["id"], test["label"], met, best, thr, detail), best, need

    def _continuous(self, rule: Rule, period: Period, test: dict):
        definition = rule.version_for(period.start).day_definition
        gap = test.get("max_absence_days", 0)
        horizon = max(366, test.get("at_least", 0), test.get("more_than", 0) + 1)
        lo = period.start - timedelta(days=horizon)
        hi = min(period.end + timedelta(days=horizon), self.today)
        stays: list[tuple[date, date]] = []
        cur_start = cur_end = None
        d = lo
        while d <= hi:
            if self.present(rule, d, definition):
                if cur_start is None:
                    cur_start = d
                elif (d - cur_end).days - 1 > gap:
                    stays.append((cur_start, cur_end))
                    cur_start = d
                cur_end = d
            d += timedelta(days=1)
        if cur_start is not None:
            stays.append((cur_start, cur_end))
        relevant = [(s, e) for s, e in stays if s <= period.end and e >= period.start]
        best = max(relevant, key=lambda se: (se[1] - se[0]).days, default=None)
        length = (best[1] - best[0]).days + 1 if best else 0
        met, thr, need = self._cmp(length, test)
        detail = f"longest stay {best[0].isoformat()} to {best[1].isoformat()}" if best else None
        return TestResult(test["id"], test["label"], met, length, thr, detail), length, need

    def _uk_srt(self, rule: Rule, period: Period, test: dict):
        prior = self.fact(rule, "uk_resident_prior_3_years")
        ties = self.fact(rule, "uk_ties")
        midnight_days = self.count_period(rule, period, "midnight")
        territory_days = [d for d in period.days() if d in self.days]
        not_midnight = sum(1 for d in territory_days if self.days[d].present_not_midnight(rule.territory_on(d)))
        deemed = 0
        if prior and ties is not None and ties >= 3 and not_midnight > 30:
            deemed = not_midnight - 30
        days = midnight_days + deemed
        results = []
        auto_uk = days >= 183
        results.append(TestResult("automatic_uk", "Automatic UK test: 183 days or more", auto_uk, days, ">= 183"))
        if prior is None:
            auto_overseas = True if days < 16 else (None if days < 46 else False)
            thr = "< 16 (leaver) / < 46 (arriver)"
        else:
            limit = 16 if prior else 46
            auto_overseas = days < limit
            thr = f"< {limit}"
        results.append(
            TestResult(
                "automatic_overseas",
                "Automatic overseas test: days in the UK below the limit",
                auto_overseas,
                days,
                thr,
                "met means NOT UK resident on days alone",
                indicates="non_resident",
            )
        )
        needed = None
        if prior is not None and not auto_uk and auto_overseas is False:
            table = UK_TIES_LEAVER if prior else UK_TIES_ARRIVER
            for lo, hi, n in table:
                if lo <= days <= hi:
                    needed = n
        ties_met: bool | None = None
        if needed is not None and ties is not None:
            ties_met = ties >= needed
        results.append(
            TestResult(
                "sufficient_ties",
                "Sufficient ties test",
                ties_met,
                ties,
                f">= {needed} ties" if needed else None,
                None if needed else "only applies when neither automatic test decides",
                skipped=needed is None,
            )
        )
        if auto_uk:
            status = THRESHOLD_MET
        elif auto_overseas:
            status = BELOW_THRESHOLD
        elif ties_met is None:
            status = NEEDS_FACTS
        else:
            status = THRESHOLD_MET if ties_met else BELOW_THRESHOLD
        extra = {
            "midnight_days": midnight_days,
            "present_not_at_midnight": not_midnight,
            "ties_needed": needed,
            "home_and_work_tests": "not assessed - answer them yourself (only home, full-time work)",
        }
        return results, status, days, deemed, extra

    def _stay_limit(self, rule: Rule, test: dict, as_of: date):
        win, cap = test["window_days"], test["max_days"]
        start = as_of - timedelta(days=win - 1)
        used_days = [d for d in (start + timedelta(days=i) for i in range(win)) if self.present(rule, d, "any_part")]
        used = len(used_days)
        remaining = max(0, cap - used)
        extra = {
            "as_of": as_of.isoformat(),
            "window_start": start.isoformat(),
            "used": used,
            "remaining": remaining,
            "next_day_freed": (used_days[0] + timedelta(days=win)).isoformat() if used_days else None,
        }
        res = TestResult(test["id"], test["label"], used > cap, used, f"<= {cap}", indicates="overstay")
        return res, extra

    # -- entry point --------------------------------------------------------

    def evaluate(self, rule: Rule, on: date | None = None) -> RuleResult:
        on = on or self.today
        version = rule.version_for(on)
        period = version.period.containing(on)
        self._year = period.start.year
        result = RuleResult(
            rule_id=rule.id,
            name=rule.name,
            kind=rule.kind,
            confidence=rule.confidence,
            status=INDICATIVE,
            period_start=period.start,
            period_end=period.end,
            period_label=period.label,
            day_definition=version.day_definition,
            days=self.count_period(rule, period, version.day_definition),
            incomplete_days=self.incomplete(period),
        )

        if rule.kind == "stay_limit":
            test = version.tests[0]
            applies = self._applies(rule, test)
            if applies is False:
                result.status = NOT_APPLICABLE
                return result
            as_of = min(on, self.today)
            res, extra = self._stay_limit(rule, test, as_of)
            result.tests.append(res)
            result.extra.update(extra)
            result.status = LIMIT_EXCEEDED if res.met else WITHIN_LIMIT
            result.threshold_days = test["max_days"]
            result.days_to_threshold = extra["remaining"]
            result.untracked_days = self.untracked(date.fromisoformat(extra["window_start"]), as_of)
            return result

        status_reason = self._resident_by_status(rule)
        earliest = period.start
        primary_need: int | None = None
        primary_value: int | None = None
        any_met = False
        undecided = False
        for test in version.tests:
            applies = self._applies(rule, test)
            if applies is False:
                result.tests.append(
                    TestResult(test["id"], test["label"], None, skipped=True, detail="does not apply to you")
                )
                continue
            if applies is None:
                result.tests.append(
                    TestResult(
                        test["id"], test["label"], None, detail="answer the facts for this jurisdiction to evaluate"
                    )
                )
                undecided = True
                continue
            ttype = test["type"]
            if ttype == "uk_srt":
                results, status, days, deemed, extra = self._uk_srt(rule, period, test)
                result.tests.extend(results)
                result.status = status
                result.days = days
                result.deemed_days = deemed
                result.extra.update(extra)
                result.threshold_days = 183
                # Count down to the 183-day automatic test only while the outcome is still open.
                result.days_to_threshold = None if status == THRESHOLD_MET else max(0, 183 - days)
                return self._finish(result, earliest, rule)
            if ttype == "threshold":
                res, value, need = self._threshold(rule, version, period, test)
            elif ttype == "lookback":
                res, counts, value, need, start = self._lookback(rule, period, test)
                result.extra.setdefault("lookback", {})[test["id"]] = counts
                earliest = min(earliest, start)
            elif ttype == "rolling":
                res, value, need = self._rolling(rule, period, test)
            elif ttype == "continuous":
                res, value, need = self._continuous(rule, period, test)
            else:  # pragma: no cover - validated at load time
                raise ValueError(ttype)
            result.tests.append(res)
            any_met = any_met or bool(res.met)
            if primary_need is None and need is not None:
                primary_need, primary_value = need, value

        if status_reason:
            result.status = RESIDENT_BY_STATUS
            result.extra["resident_by"] = status_reason
        elif rule.confidence == "indicative":
            result.status = INDICATIVE
            if version.reference_days and primary_need is None:
                primary_need, primary_value = version.reference_days, result.days
        elif any_met:
            result.status = THRESHOLD_MET
        elif undecided:
            result.status = NEEDS_FACTS
        else:
            result.status = BELOW_THRESHOLD

        if primary_need is not None and primary_value is not None:
            result.threshold_days = primary_need
            result.days_to_threshold = max(0, primary_need - int(primary_value))
        if result.status in (THRESHOLD_MET, RESIDENT_BY_STATUS):
            result.days_to_threshold = None
        return self._finish(result, earliest, rule)

    def _full_days_outside(self, rule: Rule, as_of: date) -> dict[str, Any]:
        spec = rule.outside or {}
        win = spec["window_days"]
        start = as_of - timedelta(days=win - 1)
        n = 0
        for i in range(win):
            d = start + timedelta(days=i)
            rec = self.days.get(d)
            # A full day outside: the whole day is accounted for and none of it was in the territory.
            if rec is not None and rec.complete and not (rec.any_part & rule.territory_on(d)):
                n += 1
        return {
            "full_days_outside": n,
            "full_days_outside_needed": spec["at_least"],
            "full_days_outside_label": spec["label"],
            "full_days_outside_window_start": start.isoformat(),
            "full_days_outside_untracked": self.untracked(start, as_of),
        }

    def stays(self, start: date, end: date) -> list[tuple[str, date, date]]:
        """Settled stays: periods of at least MIN_STAY_NIGHTS living in one country, as (country, first, last).

        Trips away of up to MAX_TRIP_NIGHTS (one or several countries, or nights in transit) don't end a stay,
        so a holiday is not mistaken for a move.
        """
        runs: list[list] = []
        d = start
        while d <= end:
            rec = self.days.get(d)
            c = rec.midnight if rec else None
            if c is not None and runs and runs[-1][0] == c and runs[-1][2] == d - timedelta(days=1):
                runs[-1][2] = d
            elif c is not None:
                runs.append([c, d, d])
            d += timedelta(days=1)
        merged: list[list] = []
        for run in runs:
            # Look back past short trips for an earlier run in the same country that this one continues.
            i = len(merged) - 1
            while i >= 0 and merged[i][0] != run[0] and (merged[i][2] - merged[i][1]).days + 1 < MIN_STAY_NIGHTS:
                i -= 1
            if i >= 0 and merged[i][0] == run[0] and (run[1] - merged[i][2]).days - 1 <= MAX_TRIP_NIGHTS:
                merged[i][2] = run[2]
                del merged[i + 1 :]
            else:
                merged.append(run)
        return [(c, a, b) for c, a, b in merged if (b - a).days + 1 >= MIN_STAY_NIGHTS]

    def moves(self, start: date, end: date) -> list[dict[str, Any]]:
        """Changes of settled country whose new stay begins between start and end."""
        # Look back a year so a stay that began before the period is seen.
        stays = self.stays(start - timedelta(days=365), min(end, self.today))
        out = []
        for prev, cur in zip(stays, stays[1:], strict=False):
            if prev[0] != cur[0] and start <= cur[1] <= end:
                out.append({"date": cur[1].isoformat(), "from": prev[0], "to": cur[0], "left": prev[2].isoformat()})
        return out

    def _transit_midnight(self, d: date) -> bool:
        """The midnight ending day d has passed, there is no country for it, and the person was in a different
        set of countries either side of it: an overnight journey. A silent phone in one country is not transit."""
        if d >= self.today:
            return False
        rec, nxt = self.days.get(d), self.days.get(d + timedelta(days=1))
        return bool(
            rec and nxt and rec.midnight is None and rec.any_part and nxt.any_part and rec.any_part != nxt.any_part
        )

    def _moves(self, result: RuleResult, rule: Rule, period: Period) -> None:
        """Record moves into or out of this jurisdiction during the period, with days either side."""
        moves = []
        for m in self.moves(period.start, period.end):
            when = date.fromisoformat(m["date"])
            territory = rule.territory_on(when)
            arriving, leaving = m["to"] in territory, m["from"] in territory
            if not (arriving or leaving):
                continue
            last = min(period.end, self.today)
            before = self.count(rule, period.start, when - timedelta(days=1), result.day_definition)
            after = self.count(rule, when, last, result.day_definition) if when <= last else 0
            moves.append(
                {**m, "direction": "arrived" if arriving else "left", "days_before": before, "days_after": after}
            )
        if moves:
            result.extra["moves"] = moves
            if rule.part_year:
                result.extra["part_year"] = dict(rule.part_year)

    def _finish(self, result: RuleResult, earliest: date, rule: Rule) -> RuleResult:
        period = Period(result.period_start, result.period_end)
        if result.day_definition == "midnight":
            # Days with a known location but no country at midnight: an overnight journey (transit).
            result.extra["transit_midnights"] = sum(1 for d in period.days() if self._transit_midnight(d))
        result.extra["manual_days"] = sum(
            1 for d in period.days() if d <= self.today and (rec := self.days.get(d)) and rec.manual
        )
        # Full days outside only matter to someone the jurisdiction taxes as a resident (e.g. a US citizen abroad).
        if rule.outside and result.status in (RESIDENT_BY_STATUS, THRESHOLD_MET):
            result.extra.update(self._full_days_outside(rule, min(result.period_end, self.today)))
        self._moves(result, rule, period)
        # Missing history can't change a result decided by citizenship or status.
        result.untracked_days = (
            0 if result.status == RESIDENT_BY_STATUS else self.untracked(earliest, result.period_end)
        )
        # Only flag missing history when it is enough to change the outcome.
        gap = result.days_to_threshold
        if result.status == BELOW_THRESHOLD and result.untracked_days and (gap is None or result.untracked_days >= gap):
            result.status = INCOMPLETE_HISTORY
        return result

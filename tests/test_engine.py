"""Engine tests, including worked examples published by tax authorities."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from custom_components.residency_days.engine.evaluate import (
    BELOW_THRESHOLD,
    INCOMPLETE_HISTORY,
    INDICATIVE,
    LIMIT_EXCEEDED,
    NEEDS_FACTS,
    NOT_APPLICABLE,
    RESIDENT_BY_STATUS,
    THRESHOLD_MET,
    WITHIN_LIMIT,
    Evaluator,
)
from custom_components.residency_days.engine.periods import PeriodSpec
from custom_components.residency_days.engine.rules import RuleError, load_rules, parse_rule
from custom_components.residency_days.engine.timeline import (
    Exclusion,
    ManualDay,
    Observation,
    build_days,
)

from .helpers import stay, year_days

RULES_DIR = Path(__file__).parent.parent / "custom_components" / "residency_days" / "rules"


@pytest.fixture(scope="module")
def rules():
    return load_rules(RULES_DIR)


def ev(days, today, facts=None):
    return Evaluator(days, today, facts, tracking_start=min(days) if days else today)


def test_all_rules_load(rules) -> None:
    assert len(rules) == 98
    for rule in rules.values():
        assert rule.sources
        for note in rule.notes:
            assert "PARTIAL_DAY" not in note and "SHORT_ABS" not in note
    assert rules["no"].territory_on(date(2025, 1, 1)) == frozenset({"NO"})
    assert "NO" in rules["schengen"].territory_on(date(2025, 1, 1))


def test_rule_validation() -> None:
    base = {
        "id": "x",
        "name": "X",
        "kind": "tax",
        "confidence": "day_test",
        "summary": "s",
        "territory": ["XX"],
        "sources": ["https://example.org"],
        "verification": "official",
        "last_reviewed": "2026-12-20",
        "versions": [{"day_definition": "any_part", "tests": [{"id": "a", "label": "a", "type": "threshold"}]}],
    }
    with pytest.raises(RuleError):
        parse_rule(base)
    base["versions"][0]["tests"][0]["at_least"] = 3
    assert parse_rule(base).id == "x"
    base["sources"] = ["http://insecure.example"]
    with pytest.raises(RuleError):
        parse_rule(base)


def test_periods() -> None:
    uk = PeriodSpec(4, 6)
    p = uk.containing(date(2026, 4, 5))
    assert (p.start, p.end) == (date(2025, 4, 6), date(2026, 4, 5))
    assert p.label == "2025/26"
    assert uk.shift(p, -1).start == date(2024, 4, 6)
    assert PeriodSpec().containing(date(2024, 7, 1)).label == "2024"


# -- timeline --------------------------------------------------------------


def hourly(start: datetime, hours: int, country: str, tz: str) -> list[Observation]:
    return [Observation(start + timedelta(hours=h), country, tz) for h in range(hours)]


def test_midnight_and_any_part() -> None:
    lon = ZoneInfo("Europe/London")
    dub = ZoneInfo("Europe/Dublin")
    obs = hourly(datetime(2025, 3, 1, 0, 30, tzinfo=lon), 10, "GB", "Europe/London")
    obs += hourly(datetime(2025, 3, 1, 12, 0, tzinfo=dub), 60, "IE", "Europe/Dublin")
    days = build_days(obs, datetime(2025, 3, 3, 23, tzinfo=UTC))
    assert days[date(2025, 3, 1)].any_part == {"GB", "IE"}
    assert days[date(2025, 3, 1)].midnight == "IE"
    assert days[date(2025, 3, 2)].full_day == "IE"
    assert days[date(2025, 3, 2)].complete


def test_overnight_flight_midnight_is_in_transit() -> None:
    """Lessons from the bespoke tracker (its D54): an overnight flight's midnight is in no country,
    and the landing day does not count for the country left the day before."""
    sea, lon = ZoneInfo("America/Los_Angeles"), ZoneInfo("Europe/London")
    # In Seattle until 13:00 on 3 Oct, airborne overnight, in London from 07:00 on 4 Oct.
    obs = hourly(datetime(2026, 10, 1, 0, 30, tzinfo=sea), 61, "US", "America/Los_Angeles")
    obs += hourly(datetime(2026, 10, 4, 7, 0, tzinfo=lon), 40, "GB", "Europe/London")
    days = build_days(obs, datetime(2026, 10, 5, 23, tzinfo=UTC))
    assert days[date(2026, 10, 3)].any_part == {"US"}
    assert days[date(2026, 10, 3)].midnight is None
    assert days[date(2026, 10, 4)].any_part == {"GB"}
    assert days[date(2026, 10, 4)].midnight == "GB"


def test_short_same_country_gap_holds_long_silence_does_not() -> None:
    obs = hourly(datetime(2025, 1, 1, 0, 30, tzinfo=UTC), 20, "FR", "UTC")
    obs += hourly(datetime(2025, 1, 2, 4, 0, tzinfo=UTC), 10, "FR", "UTC")  # 9h silent overnight
    obs += hourly(datetime(2025, 1, 4, 12, 0, tzinfo=UTC), 2, "FR", "UTC")  # silent for two days
    days = build_days(obs, datetime(2025, 1, 4, 14, tzinfo=UTC))
    assert days[date(2025, 1, 1)].midnight == "FR"
    assert date(2025, 1, 3) not in days


def test_last_reading_holds_only_briefly() -> None:
    obs = [Observation(datetime(2025, 1, 1, 12, tzinfo=UTC), "FR", "UTC")]
    days = build_days(obs, datetime(2025, 1, 10, tzinfo=UTC))
    assert days[date(2025, 1, 1)].midnight is None
    assert date(2025, 1, 2) not in days


def test_full_day_drops_arrival_and_departure() -> None:
    sh = ZoneInfo("Asia/Shanghai")
    start = datetime(2025, 5, 1, 10, tzinfo=sh)
    obs = [Observation(start + timedelta(hours=h), "CN", "Asia/Shanghai") for h in range(0, 53, 6)]
    obs.append(Observation(datetime(2025, 5, 3, 15, tzinfo=sh), "HK", "Asia/Hong_Kong"))
    days = build_days(obs, datetime(2025, 5, 4, tzinfo=UTC))
    full = [d for d, r in days.items() if r.full_day == "CN"]
    assert full == [date(2025, 5, 2)]
    assert {d for d, r in days.items() if "CN" in r.any_part} == {date(2025, 5, i) for i in (1, 2, 3)}


def test_manual_travel_day_keeps_both_countries() -> None:
    d = date(2025, 1, 15)
    now = datetime(2025, 6, 1, tzinfo=UTC)
    # Part-day entry listed first must survive the whole-day entry.
    manual = [ManualDay(d, "GB", whole_day=False), ManualDay(d, "US")]
    rec = build_days([], now, manual=manual)[d]
    assert rec.midnight == "US"
    assert rec.any_part == {"GB", "US"}


def test_manual_whole_day_latest_wins(tmp_path) -> None:
    from custom_components.residency_days.store import Store

    store = Store(tmp_path / "t.db")
    days = [date(2025, 1, 15), date(2025, 1, 16)]
    store.set_manual_days("person.a", days, "GB", True, "backfill")
    store.set_manual_days("person.a", days, "FR", True, "trip")  # FR sorts before GB: order must not matter
    store.set_manual_days("person.a", days[:1], "GB", False, "left in the morning")
    built = build_days([], datetime(2025, 6, 1, tzinfo=UTC), manual=store.manual_days("person.a"))
    assert built[days[0]].midnight == "FR" and built[days[0]].any_part == {"FR", "GB"}
    assert built[days[1]].midnight == "FR" and built[days[1]].any_part == {"FR"}
    store.close()


def test_manual_and_exclusion(rules) -> None:
    days = build_days(
        [],
        datetime(2025, 6, 1, tzinfo=UTC),
        manual=[ManualDay(date(2025, 1, 1) + timedelta(days=i), "US") for i in range(40)],
        exclusions=[Exclusion(date(2025, 1, 1), "US", "transit")],
    )
    res = ev(days, date(2025, 6, 1)).evaluate(rules["us"])
    assert res.days == 39


# -- worked examples ---------------------------------------------------------


def test_us_irs_example(rules) -> None:
    """IRS Pub 519: 120 days in each of 3 years = 120 + 40 + 20 = 180, not resident."""
    days: dict = {}
    for y in (2023, 2024, 2025):
        year_days("US", y, 120, days)
    res = ev(days, date(2025, 12, 31)).evaluate(rules["us"])
    assert res.tests[0].value == 180
    assert res.status == BELOW_THRESHOLD
    days = {}
    for y in (2023, 2024, 2025):
        year_days("US", y, 123, days)
    res = ev(days, date(2025, 12, 31)).evaluate(rules["us"])
    assert res.tests[0].value == 184.5
    assert res.status == THRESHOLD_MET


def test_us_needs_31_current_days(rules) -> None:
    days: dict = {}
    year_days("US", 2023, 365, days)
    year_days("US", 2024, 365, days)
    year_days("US", 2025, 30, days)
    assert ev(days, date(2025, 12, 31)).evaluate(rules["us"]).status == BELOW_THRESHOLD


def test_south_africa_sars_example(rules) -> None:
    """SARS IN4 style example: 108 days now; 113, 147, 208, 202, 305 before (975 > 915)."""
    days: dict = {}
    counts = [305, 202, 208, 147, 113]  # years of assessment 2013 back to 2009
    stay(days, "ZA", date(2013, 3, 1), 108)  # 2014 year of assessment (Mar 2013 - Feb 2014)
    for i, n in enumerate(counts, start=1):
        stay(days, "ZA", date(2013 - i, 3, 1), n)
    res = ev(days, date(2014, 2, 28)).evaluate(rules["za"])
    assert res.status == THRESHOLD_MET
    assert res.tests[0].value == 975
    # one earlier year at exactly 91 days fails "more than 91 in each"
    days2: dict = {}
    stay(days2, "ZA", date(2013, 3, 1), 108)
    for i, n in enumerate([305, 202, 208, 300, 91], start=1):
        stay(days2, "ZA", date(2013 - i, 3, 1), n)
    assert ev(days2, date(2014, 2, 28)).evaluate(rules["za"]).status == BELOW_THRESHOLD


def test_ireland_look_back(rules) -> None:
    days: dict = {}
    year_days("IE", 2024, 140, days)
    year_days("IE", 2025, 150, days)
    res = ev(days, date(2025, 12, 31)).evaluate(rules["ie"])
    assert res.status == THRESHOLD_MET
    days = {}
    year_days("IE", 2024, 300, days)
    year_days("IE", 2025, 30, days)
    assert ev(days, date(2025, 12, 31)).evaluate(rules["ie"]).status == BELOW_THRESHOLD


def test_ireland_pre_2009_uses_midnight(rules) -> None:
    days: dict = {}
    stay(days, "IE", date(2008, 1, 1), 200, midnight=False)
    assert ev(days, date(2008, 12, 31)).evaluate(rules["ie"]).days == 0
    days = {}
    stay(days, "IE", date(2010, 1, 1), 200, midnight=False)
    assert ev(days, date(2010, 12, 31)).evaluate(rules["ie"]).days == 200


def test_italy_leap_year(rules) -> None:
    assert ev(year_days("IT", 2024, 183), date(2024, 12, 31)).evaluate(rules["it"]).status == BELOW_THRESHOLD
    assert ev(year_days("IT", 2024, 184), date(2024, 12, 31)).evaluate(rules["it"]).status == THRESHOLD_MET
    assert ev(year_days("IT", 2025, 183), date(2025, 12, 31)).evaluate(rules["it"]).status == THRESHOLD_MET


def test_spain_more_than(rules) -> None:
    assert ev(year_days("ES", 2025, 183), date(2025, 12, 31)).evaluate(rules["es"]).status == BELOW_THRESHOLD
    assert ev(year_days("ES", 2025, 184), date(2025, 12, 31)).evaluate(rules["es"]).status == THRESHOLD_MET


def test_china_full_days(rules) -> None:
    days: dict = {}
    stay(days, "CN", date(2025, 1, 1), 190, midnight=False)  # present, never a full day
    res = ev(days, date(2025, 12, 31)).evaluate(rules["cn"])
    assert res.days == 0
    assert res.status == BELOW_THRESHOLD


def test_norway_36_month(rules) -> None:
    days: dict = {}
    for y in (2023, 2024, 2025):
        stay(days, "NO", date(y, 3, 1), 100)
    res = ev(days, date(2025, 12, 31)).evaluate(rules["no"])
    assert res.tests[0].met is False
    assert res.tests[1].met is True
    assert res.status == THRESHOLD_MET


def test_portugal_window_across_year_end(rules) -> None:
    days = stay({}, "PT", date(2024, 9, 1), 184)  # Sep 2024 - Mar 2025
    assert ev(days, date(2025, 6, 1)).evaluate(rules["pt"], date(2025, 6, 1)).status == THRESHOLD_MET
    assert ev(days, date(2025, 6, 1)).evaluate(rules["pt"], date(2024, 12, 31)).status == THRESHOLD_MET


def test_germany_continuous_with_short_gap(rules) -> None:
    days = stay({}, "DE", date(2025, 1, 1), 100)
    stay(days, "DE", date(2025, 4, 21), 100)  # 10-day absence in between
    res = ev(days, date(2025, 12, 31)).evaluate(rules["de"])
    assert res.status == INDICATIVE
    assert res.tests[0].met is True
    days = stay({}, "DE", date(2025, 1, 1), 100)
    stay(days, "DE", date(2025, 5, 11), 100)  # 30-day absence breaks the stay
    assert ev(days, date(2025, 12, 31)).evaluate(rules["de"]).tests[0].met is False


def test_uk_srt(rules) -> None:
    gb = rules["gb"]
    tax_year = date(2025, 4, 6)

    def run(n, facts, today=date(2026, 4, 5)):
        return ev(stay({}, "GB", tax_year, n), today, facts).evaluate(gb)

    assert run(183, {}).status == THRESHOLD_MET
    assert run(10, {}).status == BELOW_THRESHOLD
    assert run(100, {}).status == NEEDS_FACTS
    # arriver with 100 days needs 3 ties
    assert run(100, {"uk_resident_prior_3_years": False, "uk_ties": 3}).status == THRESHOLD_MET
    assert run(100, {"uk_resident_prior_3_years": False, "uk_ties": 2}).status == BELOW_THRESHOLD
    # leaver with 20 days needs 4 ties
    assert run(20, {"uk_resident_prior_3_years": True, "uk_ties": 4}).status == THRESHOLD_MET
    assert run(20, {"uk_resident_prior_3_years": True, "uk_ties": 3}).status == BELOW_THRESHOLD
    # arriver with 40 days: automatic overseas test
    assert run(40, {"uk_resident_prior_3_years": False}).status == BELOW_THRESHOLD


def test_uk_deeming_rule(rules) -> None:
    days = stay({}, "GB", date(2025, 4, 6), 100)
    stay(days, "GB", date(2025, 9, 1), 40, midnight=False)
    res = ev(days, date(2026, 4, 5), {"uk_resident_prior_3_years": True, "uk_ties": 3}).evaluate(rules["gb"])
    assert res.deemed_days == 10
    assert res.days == 110
    res = ev(days, date(2026, 4, 5), {"uk_resident_prior_3_years": False, "uk_ties": 3}).evaluate(rules["gb"])
    assert res.deemed_days == 0


def test_schengen(rules) -> None:
    sch = rules["schengen"]
    days = stay({}, "FR", date(2025, 1, 1), 60)
    stay(days, "ES", date(2025, 4, 1), 20)
    res = ev(days, date(2025, 5, 1)).evaluate(sch)
    assert res.status == WITHIN_LIMIT
    assert res.extra["used"] == 80
    assert res.extra["remaining"] == 10
    assert res.extra["next_day_freed"] == "2025-06-30"
    stay(days, "IT", date(2025, 4, 21), 15)
    assert ev(days, date(2025, 5, 5)).evaluate(sch).status == LIMIT_EXCEEDED
    assert ev(days, date(2025, 5, 5), {"schengen_90_180_applies": False}).evaluate(sch).status == NOT_APPLICABLE
    # Croatia only counts from 2023
    hr = stay({}, "HR", date(2022, 12, 1), 40)
    assert ev(hr, date(2023, 1, 9)).evaluate(sch).extra["used"] == 9


def test_india_facts(rules) -> None:
    days: dict = {}
    for y in range(2021, 2025):
        stay(days, "IN", date(y, 4, 1), 100)
    stay(days, "IN", date(2025, 4, 1), 70)
    rule = rules["in"]
    today = date(2026, 3, 31)
    assert ev(days, today).evaluate(rule).status == THRESHOLD_MET  # 60 + 365 rule
    res = ev(days, today, {"in_visiting_citizen_or_pio": True}).evaluate(rule)
    assert res.status == BELOW_THRESHOLD


def test_indicative_reference(rules) -> None:
    res = ev(year_days("FR", 2025, 100), date(2025, 12, 31)).evaluate(rules["fr"])
    assert res.status == INDICATIVE
    assert res.threshold_days == 183
    assert res.days_to_threshold == 83


def test_incomplete_days(rules) -> None:
    days = stay({}, "US", date(2025, 1, 1), 10)
    days[date(2025, 1, 3)].complete = False
    res = Evaluator(days, date(2025, 1, 15), tracking_start=date(2025, 1, 1)).evaluate(rules["us"])
    assert res.incomplete_days == 1 + 4  # one partial day + 11th to 14th with no data


def test_us_citizen_resident_by_status(rules) -> None:
    from custom_components.residency_days.engine.evaluate import RESIDENT_BY_STATUS

    days = year_days("US", 2025, 5)
    assert ev(days, date(2025, 12, 31), {"citizenships": ["US", "GB"]}).evaluate(rules["us"]).status == (
        RESIDENT_BY_STATUS
    )
    assert ev(days, date(2025, 12, 31), {"us_green_card": True}).evaluate(rules["us"]).status == RESIDENT_BY_STATUS
    # Tracking began on 1 Jan 2025, so 2023-2024 (part of the US look-back) are unknown.
    res = ev(days, date(2025, 12, 31), {"citizenships": ["GB"]}).evaluate(rules["us"])
    assert res.status == INCOMPLETE_HISTORY
    assert res.untracked_days == 365 + 366
    assert res.days_to_threshold == 183 - 5


def test_untracked_days(rules) -> None:
    days = year_days("US", 2025, 5)
    tracked_since_2023 = Evaluator(days, date(2025, 12, 31), {}, tracking_start=date(2023, 1, 1))
    res = tracked_since_2023.evaluate(rules["us"])
    assert res.status == BELOW_THRESHOLD
    assert res.untracked_days == 0
    # Manual days fill the history before tracking began.
    filled = stay(stay(dict(days), "GB", date(2023, 1, 1), 365), "GB", date(2024, 1, 1), 366)
    res = Evaluator(filled, date(2025, 12, 31), {}, tracking_start=date(2025, 1, 1)).evaluate(rules["us"])
    assert res.status == BELOW_THRESHOLD and res.untracked_days == 0
    # Installed mid-year: the UK tax year is below 183 so far, but days before tracking are missing.
    uk = stay({}, "GB", date(2026, 12, 1), 20)
    res = Evaluator(uk, date(2026, 12, 20), {"uk_resident_prior_3_years": True, "uk_ties": 0}).evaluate(rules["gb"])
    assert res.status == INCOMPLETE_HISTORY
    assert res.untracked_days == (date(2026, 12, 1) - date(2026, 4, 6)).days
    # A met test never shows a countdown.
    res = Evaluator(
        stay({}, "GB", date(2026, 4, 6), 150), date(2026, 9, 2), {"uk_resident_prior_3_years": True, "uk_ties": 2}
    ).evaluate(rules["gb"])
    assert res.status == THRESHOLD_MET
    assert res.days_to_threshold is None


def test_derived_facts_and_suggestions(rules) -> None:
    from custom_components.residency_days.engine.facts import derive_facts, merge_facts, suggest_rules

    uk_us = derive_facts(["GB", "US"], ["GB"])
    assert uk_us["schengen_90_180_applies"] is True
    assert derive_facts(["GB", "IE"], [])["schengen_90_180_applies"] is False
    assert derive_facts(["IN"], ["AE"])["in_visiting_citizen_or_pio"] is True
    assert merge_facts(uk_us, {"schengen_90_180_applies": False, "uk_ties": None})["schengen_90_180_applies"] is False
    assert suggest_rules(rules, ["GB", "US"], ["GB"], "GB") == ["gb", "us", "schengen"]
    assert suggest_rules(rules, ["IE"], ["IE", "PT"], None) == ["ie", "pt"]


def test_romania_window_must_end_in_year(rules) -> None:
    days = stay({}, "RO", date(2024, 9, 1), 184)  # ends early March 2025
    assert ev(days, date(2025, 12, 31)).evaluate(rules["ro"], date(2025, 6, 1)).status == THRESHOLD_MET
    # 2024: no 12-month window ending in 2024 holds more than 183 days
    full = Evaluator(days, date(2025, 12, 31), tracking_start=date(2023, 1, 1))
    assert full.evaluate(rules["ro"], date(2024, 12, 31)).status == BELOW_THRESHOLD
    # Bulgaria (any window touching the year) counts the same stay in 2024
    days_bg = stay({}, "BG", date(2024, 9, 1), 184)
    assert ev(days_bg, date(2025, 12, 31)).evaluate(rules["bg"], date(2024, 12, 31)).status == THRESHOLD_MET


def test_lithuania_and_kenya_lookbacks(rules) -> None:
    lt = year_days("LT", 2024, 200, year_days("LT", 2025, 85))
    assert ev(lt, date(2025, 12, 31)).evaluate(rules["lt"]).status == THRESHOLD_MET
    lt2 = year_days("LT", 2024, 89, year_days("LT", 2025, 89))
    assert ev(lt2, date(2025, 12, 31)).evaluate(rules["lt"]).status == BELOW_THRESHOLD
    ke = year_days("KE", 2023, 130, year_days("KE", 2024, 130, year_days("KE", 2025, 110)))
    assert ev(ke, date(2025, 12, 31)).evaluate(rules["ke"]).status == THRESHOLD_MET  # 370 > 366
    ke2 = year_days("KE", 2023, 200, year_days("KE", 2024, 200))  # absent in 2025
    assert ev(ke2, date(2025, 12, 31)).evaluate(rules["ke"]).status == BELOW_THRESHOLD


def test_cyprus_sixty_day_rule(rules) -> None:
    days = year_days("CY", 2025, 70)
    assert ev(days, date(2025, 12, 31)).evaluate(rules["cy"]).status == BELOW_THRESHOLD
    res = ev(days, date(2025, 12, 31), {"cy_60_day_conditions": True}).evaluate(rules["cy"])
    assert res.status == THRESHOLD_MET


def test_portugal_and_sweden_count_overnight_days(rules) -> None:
    days = stay({}, "PT", date(2025, 1, 1), 190, midnight=False)  # day trips only
    assert ev(days, date(2025, 12, 31)).evaluate(rules["pt"]).status == BELOW_THRESHOLD
    days = stay({}, "PT", date(2025, 1, 1), 190)
    assert ev(days, date(2025, 12, 31)).evaluate(rules["pt"]).status == THRESHOLD_MET
    assert rules["se"].current.day_definition == "midnight"


def test_jersey_rules(rules) -> None:
    je = Evaluator(year_days("JE", 2025, 10), date(2025, 12, 31), tracking_start=date(2021, 1, 1))
    assert je.evaluate(rules["je"]).status == BELOW_THRESHOLD
    res = ev(year_days("JE", 2025, 10), date(2025, 12, 31), {"je_place_of_abode": True}).evaluate(rules["je"])
    assert res.status == THRESHOLD_MET
    four = {}
    for y in (2021, 2022, 2023, 2024):
        year_days("JE", y, 95, four)
    assert ev(four, date(2025, 12, 31)).evaluate(rules["je"]).status == THRESHOLD_MET


def test_every_rule_has_an_official_or_secondary_source(rules) -> None:
    for rule in rules.values():
        assert rule.verification in {"official", "secondary"}
        assert rule.last_reviewed is not None
        assert all(s.startswith("https://") for s in rule.sources)


def test_us_citizen_full_days_outside(rules) -> None:
    """US citizens abroad: full days outside the US for the FEIE physical presence test (the bespoke tracker's
    Form 2555 figure). Travel days and days with gaps are not full days outside."""
    days = stay({}, "GB", date(2025, 12, 21), 365)
    days = stay(days, "US", date(2026, 7, 1), 10)
    days[date(2026, 7, 11)].any_part.add("GB")  # flew home: part of the day in the US
    days[date(2026, 7, 11)].any_part.add("US")
    days[date(2026, 9, 1)].complete = False  # a gap in the record
    ev = Evaluator(days, date(2026, 12, 20), {"citizenships": ["US", "GB"]})
    res = ev.evaluate(rules["us"])
    assert res.status == RESIDENT_BY_STATUS
    assert res.days_to_threshold is None
    assert res.extra["full_days_outside"] == 365 - 10 - 1 - 1
    assert res.extra["full_days_outside_needed"] == 330
    assert res.extra["full_days_outside_untracked"] == 0
    assert res.untracked_days == 0  # history can't change a result decided by citizenship


def test_today_is_never_a_transit_midnight(rules) -> None:
    days = stay({}, "GB", date(2026, 12, 20), 1, midnight=False)
    res = Evaluator(days, date(2026, 12, 20), {}).evaluate(rules["gb"])
    assert res.extra["transit_midnights"] == 0


def test_transit_midnights_and_points_to_check(rules) -> None:
    days = stay({}, "GB", date(2026, 4, 6), 100)
    days[date(2026, 5, 1)].midnight = None  # overnight flight out to France
    days[date(2026, 5, 2)].any_part = {"FR"}
    days[date(2026, 5, 2)].midnight = "FR"
    days[date(2026, 6, 1)].midnight = None  # a silent night at home is not transit
    res = Evaluator(days, date(2026, 7, 14), {"uk_resident_prior_3_years": True, "uk_ties": 1}).evaluate(rules["gb"])
    assert res.extra["transit_midnights"] == 1
    points = res.as_dict()["points_to_check"]
    assert any("1 midnight in transit" in p for p in points)


def test_move_detected_with_days_either_side(rules) -> None:
    """Someone who moves from the US to the UK mid-year: the UK result lists the arrival, days before and
    after, and the UK's split-year note; answers for that year can differ from the general ones."""
    days = stay({}, "US", date(2025, 1, 1), 239)  # to 27 Aug 2025
    days = stay(days, "GB", date(2025, 8, 28), 300)
    days = stay(days, "FR", date(2025, 10, 10), 3)  # a short trip is not a move
    ev = Evaluator(
        days,
        date(2026, 6, 1),
        {"uk_resident_prior_3_years": True, "uk_ties": 2},
        facts_by_year={2025: {"uk_resident_prior_3_years": False}},
    )
    res = ev.evaluate(rules["gb"], date(2025, 6, 1))
    [move] = res.extra["moves"]
    assert move == {
        "date": "2025-08-28",
        "from": "US",
        "to": "GB",
        "left": "2025-08-27",
        "direction": "arrived",
        "days_before": 0,
        "days_after": res.days,
    }
    assert res.extra["part_year"]["treatment"] == "split_year"
    assert any(p.startswith("Arrived on 2025-08-28 (from US)") for p in res.as_dict()["points_to_check"])
    # The 2025/26 answer is used for 2025/26, the general answer for 2026/27.
    assert ev.facts_by_year[2025]["uk_resident_prior_3_years"] is False
    assert ev.fact(rules["gb"], "uk_resident_prior_3_years") is False
    ev.evaluate(rules["gb"], date(2026, 4, 6))
    assert ev.fact(rules["gb"], "uk_resident_prior_3_years") is True
    # The US sees a departure, and a dual-status note.
    us = ev.evaluate(rules["us"], date(2025, 6, 1))
    assert us.extra["moves"][0]["direction"] == "left"
    assert us.extra["part_year"]["treatment"] == "dual_status"
    # Spain isn't involved, so no move is listed there.
    assert "moves" not in ev.evaluate(rules["es"], date(2025, 6, 1)).extra


def test_several_moves_in_one_year(rules) -> None:
    days = stay({}, "DE", date(2024, 1, 1), 400)  # to 3 Feb 2025
    days = stay(days, "FR", date(2025, 2, 4), 100)
    days = stay(days, "DE", date(2025, 5, 15), 120)
    days = stay(days, "ES", date(2025, 9, 12), 110)
    ev = Evaluator(days, date(2025, 12, 31), {})
    moves = ev.moves(date(2025, 1, 1), date(2025, 12, 31))
    assert [(m["from"], m["to"], m["date"]) for m in moves] == [
        ("DE", "FR", "2025-02-04"),
        ("FR", "DE", "2025-05-15"),
        ("DE", "ES", "2025-09-12"),
    ]
    de = ev.evaluate(rules["de"], date(2025, 6, 1))
    assert [m["direction"] for m in de.extra["moves"]] == ["left", "arrived", "left"]

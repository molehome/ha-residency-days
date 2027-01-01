"""Home Assistant integration tests."""

from __future__ import annotations

from datetime import date, timedelta
import json

from freezegun.api import FrozenDateTimeFactory
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er, issue_registry as ir
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.residency_days import geo
from custom_components.residency_days.const import (
    CONF_FACTS,
    CONF_GAP_HOURS,
    CONF_PERSON,
    CONF_RULES,
    CONF_SOURCE,
    DOMAIN,
)

DUBLIN = {"latitude": 53.3498, "longitude": -6.2603, "gps_accuracy": 20}
LONDON = {"latitude": 51.5074, "longitude": -0.1278, "gps_accuracy": 20}
PERSON = "person.alex"


def test_geo_lookup() -> None:
    assert geo.country_at(53.3498, -6.2603) == "IE"
    assert geo.country_at(51.5074, -0.1278) == "GB"
    assert geo.country_at(54.597, -5.930) == "GB"  # Belfast
    assert geo.country_at(40.7128, -74.006) == "US"
    assert geo.country_at(46.2044, 6.1432) == "CH"  # Geneva
    assert geo.country_at(48.8566, 2.3522) == "FR"
    assert geo.country_at(1.2903, 103.8519) == "SG"
    assert geo.country_at(31.2304, 121.4737) == "CN"
    assert geo.country_at(22.3193, 114.1694) == "HK"
    assert geo.country_at(36.1408, -5.3536) == "GI"  # Gibraltar, inside Spain's coarse outline
    assert geo.country_at(36.72, -4.42) == "ES"  # Malaga
    assert geo.country_at(0.0, -30.0) is None  # mid-Atlantic
    assert geo.timezone_for("US", 34.05, -118.24) == "America/Los_Angeles"
    assert geo.timezone_for("IE") == "Europe/Dublin"


async def _setup(hass: HomeAssistant, attrs: dict, rules: list[str], facts: dict | None = None) -> MockConfigEntry:
    hass.config.country = "IE"
    hass.states.async_set(PERSON, "not_home", {"friendly_name": "Alex", **attrs})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Alex",
        unique_id=PERSON,
        data={CONF_PERSON: PERSON},
        options={CONF_RULES: rules, CONF_GAP_HOURS: 26, CONF_FACTS: facts or {}},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_config_flow(hass: HomeAssistant) -> None:
    hass.config.country = "GB"
    hass.states.async_set(PERSON, "home", {"friendly_name": "Alex"})
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PERSON: PERSON, "citizenships": ["GB", "US"], "tax_countries": ["GB"]}
    )
    assert result["step_id"] == "rules"
    schema_defaults = {
        str(k): k.default() for k in result["data_schema"].schema if hasattr(k, "default") and callable(k.default)
    }
    assert schema_defaults[CONF_RULES] == ["gb", "us", "schengen"]
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_RULES: ["gb", "us"]})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Alex"
    assert result["options"][CONF_RULES] == ["gb", "us"]
    assert result["options"]["citizenships"] == ["GB", "US"]
    await hass.async_block_till_done()
    us_days = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{result['result'].entry_id}_days_us")
    assert hass.states.get(us_days).attributes["status"] == "resident_by_status"

    # duplicate person aborts
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_PERSON: PERSON})
    assert result["type"] is FlowResultType.ABORT


async def test_config_flow_errors(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_PERSON: "person.ghost"})
    assert result["errors"] == {CONF_PERSON: "person_not_found"}


async def test_entities_and_counting(hass: HomeAssistant) -> None:
    entry = await _setup(hass, DUBLIN, ["ie", "schengen"])
    ent = er.async_get(hass)
    country = ent.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_current_country")
    ie_days = ent.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_days_ie")
    sch_used = ent.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_schengen_used")
    sch_left = ent.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_schengen_remaining")
    gap = ent.async_get_entity_id("binary_sensor", DOMAIN, f"{entry.entry_id}_location_gap")
    assert hass.states.get(country).state == "IE"
    assert hass.states.get(country).attributes["country_name"] == "Ireland"
    state = hass.states.get(ie_days)
    assert state.state == "1"
    # Just installed: last year is unknown and could hold enough Irish days for the two-year test.
    assert state.attributes["status"] == "incomplete_history"
    assert state.attributes["untracked_days"] > 182
    assert state.attributes["threshold_days"] == 183
    assert hass.states.get(sch_used).state == "0"
    assert hass.states.get(sch_left).state == "90"
    assert hass.states.get(gap).state == "off"

    # backfill 200 days and the threshold is met
    today = date.today()
    start = date(today.year, 1, 1)
    await hass.services.async_call(
        DOMAIN,
        "add_manual_days",
        {CONF_PERSON: PERSON, "start_date": start, "end_date": start + timedelta(days=199), "country": "ie"},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(ie_days)
    assert int(state.state) >= 200
    assert state.attributes["status"] == "threshold_met"

    # exclusions remove days
    await hass.services.async_call(
        DOMAIN,
        "exclude_days",
        {
            CONF_PERSON: PERSON,
            "start_date": start,
            "end_date": start + timedelta(days=9),
            "country": "IE",
            "reason": "transit",
        },
        blocking=True,
    )
    await hass.async_block_till_done()
    assert int(hass.states.get(ie_days).state) == int(state.state) - 10

    report = await hass.services.async_call(
        DOMAIN, "get_report", {CONF_PERSON: PERSON}, blocking=True, return_response=True
    )
    assert {r["rule_id"] for r in report["results"]} == {"ie", "schengen"}
    assert report["results"][0]["sources"]

    export = await hass.services.async_call(
        DOMAIN,
        "export",
        {CONF_PERSON: PERSON, "start_date": start, "end_date": start + timedelta(days=2)},
        blocking=True,
        return_response=True,
    )
    assert len(export["days"]) == 3
    assert export["csv"].splitlines()[0].startswith("date,countries")
    assert export["days"][0]["excluded"] == {"IE": "transit"}

    await hass.services.async_call(
        DOMAIN,
        "remove_exclusions",
        {CONF_PERSON: PERSON, "start_date": start, "end_date": start + timedelta(days=9)},
        blocking=True,
    )
    await hass.services.async_call(
        DOMAIN,
        "remove_manual_days",
        {CONF_PERSON: PERSON, "start_date": start, "end_date": start + timedelta(days=199)},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert hass.states.get(ie_days).attributes["status"] == "incomplete_history"


async def test_service_validation(hass: HomeAssistant) -> None:
    await _setup(hass, DUBLIN, ["ie"])
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "export",
            {CONF_PERSON: "person.nobody", "start_date": date(2025, 1, 1)},
            blocking=True,
            return_response=True,
        )
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "export",
            {CONF_PERSON: PERSON, "start_date": date(2025, 1, 2), "end_date": date(2025, 1, 1)},
            blocking=True,
            return_response=True,
        )
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "get_report", {CONF_PERSON: PERSON, "rules": ["xx"]}, blocking=True, return_response=True
        )


async def test_country_change_recorded(hass: HomeAssistant) -> None:
    entry = await _setup(hass, DUBLIN, ["ie", "gb"])
    hass.states.async_set(PERSON, "not_home", {"friendly_name": "Alex", **LONDON})
    await hass.async_block_till_done()
    await hass.async_block_till_done()
    coord = entry.runtime_data
    assert coord.data.country == "GB"
    n = await hass.async_add_executor_job(coord.store.count_observations, PERSON)
    assert n == 2
    # a GPS jitter in the same country does not add a row
    hass.states.async_set(PERSON, "not_home", {"friendly_name": "Alex", **LONDON, "latitude": 51.51})
    await hass.async_block_till_done()
    assert await hass.async_add_executor_job(coord.store.count_observations, PERSON) == 2


async def test_geocoded_sensor_source(hass: HomeAssistant) -> None:
    hass.states.async_set(
        "sensor.phone_geocoded_location",
        "Somewhere",
        {"ISO Country Code": "pt", "Time Zone": "Europe/Lisbon"},
    )
    hass.states.async_set(PERSON, "not_home", {"friendly_name": "Alex"})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Alex",
        unique_id=PERSON,
        data={CONF_PERSON: PERSON, "source": "sensor.phone_geocoded_location"},
        options={CONF_RULES: ["pt"], CONF_GAP_HOURS: 26, CONF_FACTS: {}},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.data.country == "PT"
    last = await hass.async_add_executor_job(entry.runtime_data.store.last_observation, PERSON)
    assert last[0].tz == "Europe/Lisbon"
    assert last[1] == "geocoded_sensor"


async def test_gap_raises_issue(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    entry = await _setup(hass, DUBLIN, ["ie"])
    # the phone stops reporting a usable location
    hass.states.async_set(PERSON, "unknown", {"friendly_name": "Alex"})
    freezer.tick(timedelta(hours=30))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    gap = er.async_get(hass).async_get_entity_id("binary_sensor", DOMAIN, f"{entry.entry_id}_location_gap")
    assert hass.states.get(gap).state == "on"
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"location_gap_{entry.entry_id}")
    assert issue is not None
    hass.states.async_set(PERSON, "not_home", {"friendly_name": "Alex", **DUBLIN})
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(gap).state == "off"
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"location_gap_{entry.entry_id}") is None


async def test_options_flow_with_facts(hass: HomeAssistant) -> None:
    entry = await _setup(hass, LONDON, ["gb"])
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_RULES: ["gb", "schengen"], CONF_GAP_HOURS: 48, "suggest_days": 30, "citizenships": ["GB"]},
    )
    assert result["step_id"] == "facts"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"uk_resident_prior_3_years": "yes", "uk_ties": 2, "schengen_90_180_applies": "no"},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    # a UK citizen is subject to the Schengen limit, so answering "no" is an explicit override
    assert entry.options[CONF_FACTS] == {
        "uk_resident_prior_3_years": True,
        "uk_ties": 2,
        "schengen_90_180_applies": False,
    }
    assert entry.runtime_data.facts["citizenships"] == ["GB"]
    assert entry.options[CONF_GAP_HOURS] == 48
    ent = er.async_get(hass)
    used = ent.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_schengen_used")
    assert hass.states.get(used).state == "unavailable"  # not applicable to this person


async def test_diagnostics_has_no_locations(hass: HomeAssistant) -> None:
    from custom_components.residency_days.diagnostics import async_get_config_entry_diagnostics

    entry = await _setup(hass, DUBLIN, ["ie"])
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["observations_stored"] == 1
    text = str(diag)
    assert "53.3" not in text and "latitude" not in text


@pytest.mark.parametrize("saved_in", ["default", "data", "options"])
async def test_diagnostics_does_not_name_the_person_or_a_country(hass: HomeAssistant, saved_in: str) -> None:
    """The file is attached to public issues: it must not say whose travel it is, or where."""
    from custom_components.residency_days.diagnostics import async_get_config_entry_diagnostics

    entry = await _setup(hass, DUBLIN, ["ie", "us", "schengen"])
    source = "sensor.alex_iphone_geocoded_location"
    options = {**entry.options, "citizenships": ["US"], "tax_countries": ["IE"]}
    data = dict(entry.data)
    if saved_in == "data":
        data[CONF_SOURCE] = source
    elif saved_in == "options":
        options[CONF_SOURCE] = source
    hass.config_entries.async_update_entry(entry, data=data, options=options)
    await hass.async_block_till_done()
    assert entry.runtime_data.data.results["us"].status == "resident_by_status"

    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["source_domain"] == ("person" if saved_in == "default" else "sensor")
    assert diag["options"][CONF_RULES] == "**REDACTED**"
    assert diag["rules_tracked"] == 3
    assert set(diag["results"]) == {"total", "needs_facts", "incomplete_history"}
    text = json.dumps(diag).lower()
    for secret in ("alex", "iphone", '"ie"', '"us"', "schengen", "resident_by_status"):
        assert secret not in text


async def test_unload(hass: HomeAssistant) -> None:
    entry = await _setup(hass, DUBLIN, ["ie"])
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is config_entries.ConfigEntryState.NOT_LOADED


async def test_countries_sensor_and_suggestion(hass: HomeAssistant) -> None:
    from homeassistant.components.repairs import DOMAIN as REPAIRS_DOMAIN
    from homeassistant.setup import async_setup_component

    from custom_components.residency_days.repairs import async_create_fix_flow

    assert await async_setup_component(hass, REPAIRS_DOMAIN, {})
    entry = await _setup(hass, DUBLIN, ["ie"])
    today = date.today()
    start = date(today.year, 1, 1)
    end = max(start, min(start + timedelta(days=39), today - timedelta(days=1)))  # on 1 January, yesterday is last year
    await hass.services.async_call(
        DOMAIN,
        "add_manual_days",
        {CONF_PERSON: PERSON, "start_date": start, "end_date": end, "country": "PT"},
        blocking=True,
    )
    await hass.async_block_till_done()
    ent = er.async_get(hass)
    countries = hass.states.get(ent.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_countries_this_year"))
    assert countries.attributes["days"]["PT"] == (end - start).days + 1
    expect_issue = (end - start).days + 1 >= 30
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"suggest_{entry.entry_id}_pt")
    assert (issue is not None) is expect_issue
    if not expect_issue:
        return
    flow = await async_create_fix_flow(hass, issue.issue_id, issue.data)
    flow.hass = hass
    result = await flow.async_step_init()
    assert result["step_id"] == "confirm"
    result = await flow.async_step_confirm({})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert "pt" in entry.options[CONF_RULES]
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"suggest_{entry.entry_id}_pt") is None


async def test_example_dashboard_templates_render(hass: HomeAssistant) -> None:
    """The templates in docs/dashboard.yaml render against real entities."""
    from pathlib import Path

    from homeassistant.helpers.template import Template
    import yaml

    await _setup(hass, DUBLIN, ["ie", "schengen"])
    card = yaml.safe_load((Path(__file__).parent.parent / "docs" / "dashboard.yaml").read_text())
    markdowns = [c["content"] for c in card["cards"] if c["type"] == "markdown"]
    by_country = Template(markdowns[0], hass).async_render(parse_result=False)
    assert "| Ireland | 1 |" in by_country
    tests = Template(markdowns[1], hass).async_render(parse_result=False)
    assert tests.count("**Ireland**") == 1  # the look-back sensor isn't listed twice
    assert "**Ireland**: 1 day in" in tests
    assert "below the test so far, but some days are missing (182 more days to reach 183)" in tests
    assert "from before tracking began are missing" in tests
    assert "**Schengen area (90/180)**: 90 days left of 90 (" in tests
    look = Template(markdowns[2], hass).async_render(parse_result=False)
    assert "### Ireland, " in look and "| Ireland | 1 |" in look
    for c in card["cards"]:
        for sub in c.get("cards", []):
            assert hass.states.get(sub["entity"]) is not None, sub["entity"]
        for e in c.get("entities", []):
            assert e["entity"].startswith(("sensor.alex_residency_", "binary_sensor.alex_residency_"))
            if e.get("type") == "attribute":
                assert hass.states.get(e["entity"]).attributes.get(e["attribute"]), e
    for eid in (
        "sensor.alex_residency_current_country",
        "sensor.alex_residency_countries_this_year",
        "sensor.alex_residency_schengen_area_90_180_days_remaining",
        "binary_sensor.alex_residency_location_data_gap",
    ):
        assert hass.states.get(eid) is not None, eid


async def test_security_hardening(hass: HomeAssistant, hass_read_only_user) -> None:
    """Actions are admin-only, country codes are strict, diagnostics redact personal facts, DB is private."""
    import os
    import stat

    from homeassistant.core import Context
    from homeassistant.exceptions import Unauthorized
    import voluptuous as vol

    from custom_components.residency_days.diagnostics import async_get_config_entry_diagnostics

    entry = await _setup(hass, DUBLIN, ["ie"])
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "citizenships": ["GB", "US"], CONF_FACTS: {"uk_ties": 2}}
    )
    await hass.async_block_till_done()

    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            DOMAIN,
            "export",
            {CONF_PERSON: PERSON, "start_date": date(2025, 1, 1)},
            blocking=True,
            return_response=True,
            context=Context(user_id=hass_read_only_user.id),
        )
    with pytest.raises(vol.Invalid):
        await hass.services.async_call(
            DOMAIN,
            "add_manual_days",
            {CONF_PERSON: PERSON, "start_date": date(2025, 1, 1), "country": "=1"},
            blocking=True,
        )

    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["options"]["citizenships"] == "**REDACTED**"
    assert diag["options"][CONF_FACTS] == "**REDACTED**"

    store = entry.runtime_data.store
    assert stat.S_IMODE(os.stat(store.path).st_mode) == 0o600


async def test_delete_history(hass: HomeAssistant) -> None:
    entry = await _setup(hass, DUBLIN, ["ie"])
    store = entry.runtime_data.store
    assert await hass.async_add_executor_job(store.count_observations, PERSON) == 1
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "delete_history", {CONF_PERSON: PERSON, "confirm": "yes"}, blocking=True)
    result = await hass.services.async_call(
        DOMAIN, "delete_history", {CONF_PERSON: PERSON, "confirm": "DELETE"}, blocking=True, return_response=True
    )
    # the refresh after deletion records the current location again
    assert result["rows_deleted"] == 1


async def test_adding_days_guide_example(hass: HomeAssistant) -> None:
    """The worked example in docs/adding-days.md does what the guide says."""
    await _setup(hass, DUBLIN, ["fr"])

    async def add(start, country, end=None, whole=True):
        data = {CONF_PERSON: PERSON, "start_date": start, "country": country, "whole_day": whole}
        if end:
            data["end_date"] = end
        await hass.services.async_call(DOMAIN, "add_manual_days", data, blocking=True)

    await add(date(2024, 1, 1), "GB", date(2026, 8, 31))
    await add(date(2026, 3, 11), "FR", date(2026, 3, 14))
    await add(date(2026, 3, 11), "GB", whole=False)
    await add(date(2026, 3, 15), "FR", whole=False)
    out = await hass.services.async_call(
        DOMAIN,
        "export",
        {CONF_PERSON: PERSON, "start_date": date(2026, 3, 10), "end_date": date(2026, 3, 16)},
        blocking=True,
        return_response=True,
    )
    by_day = {d["date"]: d for d in out["days"]}
    assert by_day["2026-03-10"]["midnight"] == "GB"
    assert by_day["2026-03-11"]["midnight"] == "FR" and set(by_day["2026-03-11"]["countries"]) == {"FR", "GB"}
    assert by_day["2026-03-13"]["midnight"] == "FR" and by_day["2026-03-13"]["countries"] == ["FR"]
    assert by_day["2026-03-15"]["midnight"] == "GB" and set(by_day["2026-03-15"]["countries"]) == {"FR", "GB"}
    assert by_day["2026-03-16"]["midnight"] == "GB"

    # Overnight flight: remove the date, then two part days and no midnight country.
    await hass.services.async_call(
        DOMAIN, "remove_manual_days", {CONF_PERSON: PERSON, "start_date": date(2026, 6, 6)}, blocking=True
    )
    await add(date(2026, 6, 6), "GB", whole=False)
    await add(date(2026, 6, 6), "US", whole=False)
    out = await hass.services.async_call(
        DOMAIN,
        "export",
        {CONF_PERSON: PERSON, "start_date": date(2026, 6, 6)},
        blocking=True,
        return_response=True,
    )
    day = out["days"][0]
    assert day["midnight"] is None and set(day["countries"]) == {"GB", "US"}


async def test_silent_phone_abroad_is_not_recorded(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Lesson from the bespoke tracker (its D10): a phone abroad with no data keeps showing its last country."""
    from homeassistant.helpers import device_registry as dr

    # The person follows a phone tracker; the phone also has a battery sensor.
    entry = await _setup(hass, {**DUBLIN, "source": "device_tracker.alex_phone"}, ["ie"])
    phone = MockConfigEntry(domain="mobile_app")
    phone.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(config_entry_id=phone.entry_id, identifiers={("mobile_app", "x")})
    ent_reg = er.async_get(hass)
    ent_reg.async_get_or_create(
        "device_tracker", "mobile_app", "alex_phone", device_id=device.id, suggested_object_id="alex_phone"
    )
    ent_reg.async_get_or_create(
        "sensor", "mobile_app", "alex_battery", device_id=device.id, suggested_object_id="alex_battery"
    )
    hass.states.async_set("device_tracker.alex_phone", "not_home", DUBLIN)
    coord = entry.runtime_data
    store = coord.store
    gap = ent_reg.async_get_entity_id("binary_sensor", DOMAIN, f"{entry.entry_id}_location_gap")

    # 10 hours of silence from the tracker, but the battery sensor keeps reporting: still fresh.
    for _ in range(10):
        freezer.tick(timedelta(hours=1))
        hass.states.async_set("sensor.alex_battery", "80", force_update=True)
        await coord.async_refresh()
    await hass.async_block_till_done()
    assert not coord.source_stale
    count = await hass.async_add_executor_job(store.count_observations, PERSON)

    # Now nothing at all for 13 hours: stale, nothing more recorded, and the gap sensor says so.
    freezer.tick(timedelta(hours=13))
    await coord.async_refresh()
    await hass.async_block_till_done()
    assert coord.source_stale
    assert await hass.async_add_executor_job(store.count_observations, PERSON) == count
    assert hass.states.get(gap).state == "on"
    assert hass.states.get(gap).attributes["source_stale"] is True

    # The phone reports again: recording resumes.
    hass.states.async_set(
        PERSON, "not_home", {"friendly_name": "Alex", **DUBLIN, "source": "device_tracker.alex_phone"}
    )
    await coord.async_refresh()
    await hass.async_block_till_done()
    assert not coord.source_stale
    assert await hass.async_add_executor_job(store.count_observations, PERSON) == count + 1


ICELAND = {"latitude": 64.9, "longitude": -18.5, "gps_accuracy": 20}
SEATTLE = {"latitude": 47.6062, "longitude": -122.3321, "gps_accuracy": 20}


def _phone(hass: HomeAssistant, platform: str = "mobile_app") -> None:
    """A phone with a location tracker and a geocoded-location sensor."""
    from homeassistant.helpers import device_registry as dr

    phone = MockConfigEntry(domain=platform)
    phone.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(config_entry_id=phone.entry_id, identifiers={(platform, "x")})
    for domain, name in (("device_tracker", "alex_phone"), ("sensor", "alex_geocoded")):
        er.async_get(hass).async_get_or_create(domain, platform, name, device_id=device.id, suggested_object_id=name)


async def test_flying_over_a_country_is_not_time_in_it(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """London to Seattle by day with the phone on the plane's WiFi, over Iceland (Schengen)."""
    freezer.move_to("2027-02-01T09:00:00+00:00")
    _phone(hass)
    source = {"source": "device_tracker.alex_phone"}
    hass.states.async_set("device_tracker.alex_phone", "not_home", {**LONDON, "altitude": 25})
    entry = await _setup(hass, {**LONDON, **source}, ["gb", "us", "schengen"])
    coord = entry.runtime_data

    async def at(hours: int, place: dict, **tracker) -> None:
        for _ in range(hours):
            freezer.tick(timedelta(hours=1))
            hass.states.async_set("device_tracker.alex_phone", "not_home", {**place, **tracker}, force_update=True)
            hass.states.async_set(PERSON, "not_home", {"friendly_name": "Alex", **place, **source}, force_update=True)
            await hass.async_block_till_done()
            await coord.async_refresh()
            await hass.async_block_till_done()

    await at(3, LONDON, altitude=25)
    await at(1, ICELAND, altitude=10900)  # iPhones often leave speed out
    await at(1, ICELAND, altitude=5000, speed=240)
    assert coord.data.country == "GB"
    await at(7, {"latitude": 62.0, "longitude": -90.0}, altitude=11200, speed=245)
    await at(12, SEATTLE, altitude=60, speed=0)

    assert coord.data.country == "US"
    assert set(coord.data.country_days) == {"GB", "US"}
    used = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_schengen_used")
    assert hass.states.get(used).state == "0"


@pytest.mark.parametrize(
    ("platform", "tracker"),
    [
        ("mobile_app", {"altitude": 3842, "speed": 0}),  # a cable car in the Alps
        ("mobile_app", {"altitude": 60, "speed": 83.3}),  # a 300 km/h train
        ("mobile_app", {"altitude": None, "speed": "245"}),
        ("traccar", {"altitude": 60, "speed": 130}),  # a car, in km/h
        ("traccar", {"altitude": 6500}),  # feet
    ],
)
async def test_not_a_plane(hass: HomeAssistant, platform: str, tracker: dict) -> None:
    _phone(hass, platform)
    hass.states.async_set("device_tracker.alex_phone", "not_home", {**DUBLIN, **tracker})
    entry = await _setup(hass, {**DUBLIN, "source": "device_tracker.alex_phone"}, ["ie"])
    assert entry.runtime_data.data.country == "IE"


async def test_geocoded_sensor_ahead_of_its_tracker(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """The sensor can name the country below before the tracker says how high the phone is."""
    _phone(hass)
    sensor = "sensor.alex_geocoded"
    hass.states.async_set("device_tracker.alex_phone", "not_home", {**LONDON, "altitude": 25})
    hass.states.async_set(sensor, "London", {"ISO Country Code": "GB", "Time Zone": "Europe/London"})
    hass.states.async_set(PERSON, "not_home", {"friendly_name": "Alex"})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Alex",
        unique_id=PERSON,
        data={CONF_PERSON: PERSON, CONF_SOURCE: sensor},
        options={CONF_RULES: ["gb"], CONF_GAP_HOURS: 26, CONF_FACTS: {}},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coord = entry.runtime_data

    async def move(code: str, altitude: int) -> None:
        freezer.tick(timedelta(minutes=5))
        hass.states.async_set(sensor, code, {"ISO Country Code": code})
        await hass.async_block_till_done()
        hass.states.async_set("device_tracker.alex_phone", "not_home", {**ICELAND, "altitude": altitude})
        freezer.tick(timedelta(seconds=31))
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    async def recorded() -> str | None:
        return (await hass.async_add_executor_job(coord.store.last_observation, PERSON))[0].country

    await move("IS", 10900)
    assert await recorded() == "GB"
    await move("IE", 30)  # landed: recorded without waiting for the hourly reading
    assert await recorded() == "IE"


async def test_look_back_pickers(hass: HomeAssistant) -> None:
    """Pick a jurisdiction and an earlier tax year; the look-back sensor follows, and the choice survives."""
    entry = await _setup(hass, LONDON, ["gb", "ie", "schengen"])
    today = date.today()
    last_year = today.year - 1
    await hass.services.async_call(
        DOMAIN,
        "add_manual_days",
        {
            CONF_PERSON: PERSON,
            "start_date": date(last_year, 1, 1),
            "end_date": date(last_year, 12, 31),
            "country": "IE",
        },
        blocking=True,
    )
    await hass.async_block_till_done()
    reg = er.async_get(hass)
    sel_rule = reg.async_get_entity_id("select", DOMAIN, f"{entry.entry_id}_pick_jurisdiction")
    sel_year = reg.async_get_entity_id("select", DOMAIN, f"{entry.entry_id}_pick_year")
    look = reg.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_look_back_days")
    # Stay limits are not offered; the first tax rule is picked by default, for the current period.
    assert hass.states.get(sel_rule).attributes["options"] == ["United Kingdom", "Ireland"]
    assert hass.states.get(sel_rule).state == "United Kingdom"
    assert str(last_year) in hass.states.get(sel_year).attributes["options"]

    await hass.services.async_call(
        "select", "select_option", {"entity_id": sel_rule, "option": "Ireland"}, blocking=True
    )
    await hass.services.async_call(
        "select", "select_option", {"entity_id": sel_year, "option": str(last_year)}, blocking=True
    )
    await hass.async_block_till_done()
    state = hass.states.get(look)
    assert state.attributes["jurisdiction"] == "Ireland"
    assert state.attributes["period"] == str(last_year)
    assert int(state.state) == (date(last_year, 12, 31) - date(last_year, 1, 1)).days + 1
    assert state.attributes["status"] == "threshold_met"
    assert state.attributes["country_days"] == {"IE": int(state.state)}
    # The current-period sensors are unchanged by the picker.
    assert hass.states.get(sel_year).state == str(last_year)


async def test_answers_for_one_tax_year(hass: HomeAssistant) -> None:
    """Questions can be answered for one tax year, for example the year someone moved."""
    entry = await _setup(hass, LONDON, ["gb"])
    year = str(date.today().year - 1)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_RULES: ["gb"], CONF_GAP_HOURS: 26, "suggest_days": 30, "facts_year": "all"},
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"uk_resident_prior_3_years": "yes", "uk_ties": 2}
    )
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_RULES: ["gb"], CONF_GAP_HOURS: 26, "suggest_days": 30, "facts_year": year},
    )
    assert result["step_id"] == "facts"
    assert result["description_placeholders"]["year"] == f"the tax year starting in {year}"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"uk_resident_prior_3_years": "no", "uk_ties": 2}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    # The general answers stay; the year keeps only what differs.
    assert entry.options[CONF_FACTS] == {"uk_resident_prior_3_years": True, "uk_ties": 2}
    assert entry.options["facts_by_year"] == {year: {"uk_resident_prior_3_years": False}}

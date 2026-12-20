"""Residency Days: count the days each person spends in each country."""

from __future__ import annotations

import csv
from datetime import date, timedelta
import io
from pathlib import Path
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP, Platform
from homeassistant.core import Event, HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util
import voluptuous as vol

from . import geo
from .const import CONF_PERSON, DB_FILENAME, DOMAIN, EXCLUSION_REASONS
from .coordinator import ResidencyCoordinator
from .engine.evaluate import Evaluator
from .engine.rules import Rule, load_rules
from .store import Store

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SELECT, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
RULES_DIR = Path(__file__).parent / "rules"
MAX_RANGE_DAYS = 3660

type ResidencyConfigEntry = ConfigEntry[ResidencyCoordinator]


async def async_get_rules(hass: HomeAssistant) -> dict[str, Rule]:
    """Rules are data files shipped with the integration; load them once."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    if "rules" not in domain_data:

        def _load() -> dict[str, Rule]:
            geo.preload()
            return load_rules(RULES_DIR)

        domain_data["rules"] = await hass.async_add_executor_job(_load)
    return domain_data["rules"]


def _store(hass: HomeAssistant) -> Store:
    domain_data = hass.data.setdefault(DOMAIN, {})
    if "store" not in domain_data:
        store = Store(Path(hass.config.path(DB_FILENAME)))
        domain_data["store"] = store

        async def _close(_event: Event) -> None:
            await hass.async_add_executor_job(store.close)

        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _close)
    return domain_data["store"]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the actions."""
    _register_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ResidencyConfigEntry) -> bool:
    rules = await async_get_rules(hass)
    coordinator = ResidencyCoordinator(hass, entry, _store(hass), rules)
    await coordinator.async_config_entry_first_refresh()
    coordinator.async_start()
    entry.runtime_data = coordinator
    entry.async_on_unload(coordinator.async_stop)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_reload(hass: HomeAssistant, entry: ResidencyConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ResidencyConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


# -- actions ----------------------------------------------------------------

SERVICE_ADD_MANUAL = "add_manual_days"
SERVICE_REMOVE_MANUAL = "remove_manual_days"
SERVICE_EXCLUDE = "exclude_days"
SERVICE_REMOVE_EXCLUSIONS = "remove_exclusions"
SERVICE_EXPORT = "export"
SERVICE_REPORT = "get_report"
SERVICE_DELETE = "delete_history"

_COUNTRY = vol.All(cv.string, vol.Upper, vol.Match(r"^[A-Z]{2}$"))
_BASE = {
    vol.Required(CONF_PERSON): cv.entity_id,
    vol.Required("start_date"): cv.date,
    vol.Optional("end_date"): cv.date,
}


def _coordinator(hass: HomeAssistant, person: str) -> ResidencyCoordinator:
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        if entry.data.get(CONF_PERSON) == person:
            return entry.runtime_data
    raise ServiceValidationError(
        translation_domain=DOMAIN, translation_key="person_not_tracked", translation_placeholders={"person": person}
    )


def _dates(call: ServiceCall) -> list[date]:
    start: date = call.data["start_date"]
    end: date = call.data.get("end_date") or start
    if end < start:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="end_before_start")
    if (end - start).days > MAX_RANGE_DAYS:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="range_too_long")
    return [start + timedelta(days=i) for i in range((end - start).days + 1)]


def _register_services(hass: HomeAssistant) -> None:
    """Register the actions. All are admin-only: they read or change people's location history."""

    async def add_manual(call: ServiceCall) -> None:
        coord = _coordinator(hass, call.data[CONF_PERSON])
        days = _dates(call)
        await hass.async_add_executor_job(
            coord.store.set_manual_days,
            coord.person,
            days,
            call.data["country"],
            call.data["whole_day"],
            call.data.get("note"),
        )
        await coord.async_refresh()

    async def remove_manual(call: ServiceCall) -> None:
        coord = _coordinator(hass, call.data[CONF_PERSON])
        await hass.async_add_executor_job(coord.store.remove_manual_days, coord.person, _dates(call))
        await coord.async_refresh()

    async def exclude(call: ServiceCall) -> None:
        coord = _coordinator(hass, call.data[CONF_PERSON])
        await hass.async_add_executor_job(
            coord.store.set_exclusions, coord.person, _dates(call), call.data["country"], call.data["reason"]
        )
        await coord.async_refresh()

    async def remove_exclusions(call: ServiceCall) -> None:
        coord = _coordinator(hass, call.data[CONF_PERSON])
        await hass.async_add_executor_job(
            coord.store.remove_exclusions, coord.person, _dates(call), call.data.get("country")
        )
        await coord.async_refresh()

    async def export(call: ServiceCall) -> ServiceResponse:
        coord = _coordinator(hass, call.data[CONF_PERSON])
        days = _dates(call)
        rows = await hass.async_add_executor_job(coord.days_for_export, days[0], days[-1])
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["date", "countries", "midnight", "full_day", "complete", "manual", "excluded"])
        for r in rows:
            writer.writerow(
                [
                    r["date"],
                    " ".join(r["countries"]),
                    r["midnight"] or "",
                    r["full_day"] or "",
                    "yes" if r["complete"] else "no",
                    "yes" if r["manual"] else "no",
                    " ".join(f"{c}:{why}" for c, why in r["excluded"].items()),
                ]
            )
        return {"person": coord.person, "days": rows, "csv": buf.getvalue()}

    async def delete_history(call: ServiceCall) -> ServiceResponse:
        person = call.data[CONF_PERSON]
        if call.data.get("confirm") != "DELETE":
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="confirm_delete")
        removed = await hass.async_add_executor_job(_store(hass).delete_person, person)
        for entry in hass.config_entries.async_loaded_entries(DOMAIN):
            if entry.data.get(CONF_PERSON) == person:
                await entry.runtime_data.async_refresh()
        return {"person": person, "rows_deleted": removed}

    async def report(call: ServiceCall) -> ServiceResponse:
        coord = _coordinator(hass, call.data[CONF_PERSON])
        on: date | None = call.data.get("date")
        wanted = call.data.get("rules") or coord.rule_ids
        unknown = [r for r in wanted if r not in coord.all_rules]
        if unknown:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_rule",
                translation_placeholders={"rules": ", ".join(unknown)},
            )

        def _run() -> list[dict[str, Any]]:
            days, today, tracking_start, _, _ = coord.build(dt_util.utcnow())
            ev = Evaluator(days, today, coord.facts, tracking_start, coord.facts_by_year)
            out = []
            for rid in wanted:
                rule = coord.all_rules[rid]
                res = ev.evaluate(rule, on or today).as_dict()
                res["summary"] = rule.summary
                res["notes"] = list(rule.notes)
                res["sources"] = list(rule.sources)
                out.append(res)
            return out

        results = await hass.async_add_executor_job(_run)
        return {
            "person": coord.person,
            "generated": dt_util.utcnow().isoformat(),
            "tracking_start": coord.data.tracking_start.isoformat()
            if coord.data and coord.data.tracking_start
            else None,
            "disclaimer": "Record-keeping aid, not tax or legal advice. Check results with a qualified adviser.",
            "results": results,
        }

    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_ADD_MANUAL,
        add_manual,
        schema=vol.Schema(
            {
                **_BASE,
                vol.Required("country"): _COUNTRY,
                vol.Optional("whole_day", default=True): cv.boolean,
                vol.Optional("note"): vol.All(cv.string, vol.Length(max=200)),
            }
        ),
    )
    async_register_admin_service(hass, DOMAIN, SERVICE_REMOVE_MANUAL, remove_manual, schema=vol.Schema(_BASE))
    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_EXCLUDE,
        exclude,
        schema=vol.Schema(
            {**_BASE, vol.Required("country"): _COUNTRY, vol.Required("reason"): vol.In(EXCLUSION_REASONS)}
        ),
    )
    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_REMOVE_EXCLUSIONS,
        remove_exclusions,
        schema=vol.Schema({**_BASE, vol.Optional("country"): _COUNTRY}),
    )
    async_register_admin_service(
        hass, DOMAIN, SERVICE_EXPORT, export, schema=vol.Schema(_BASE), supports_response=SupportsResponse.ONLY
    )
    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_DELETE,
        delete_history,
        schema=vol.Schema({vol.Required(CONF_PERSON): cv.entity_id, vol.Required("confirm"): cv.string}),
        supports_response=SupportsResponse.OPTIONAL,
    )
    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_REPORT,
        report,
        schema=vol.Schema(
            {
                vol.Required(CONF_PERSON): cv.entity_id,
                vol.Optional("date"): cv.date,
                vol.Optional("rules"): vol.All(cv.ensure_list, [cv.string]),
            }
        ),
        supports_response=SupportsResponse.ONLY,
    )

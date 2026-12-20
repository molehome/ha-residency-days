"""Config and options flow: one entry per tracked person."""

from __future__ import annotations

from datetime import date
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector
import voluptuous as vol

from . import geo
from .const import (
    CONF_CITIZENSHIPS,
    CONF_FACTS,
    CONF_FACTS_BY_YEAR,
    CONF_FACTS_YEAR,
    CONF_GAP_HOURS,
    CONF_PERSON,
    CONF_RULES,
    CONF_SOURCE,
    CONF_SUGGEST_DAYS,
    CONF_TAX_COUNTRIES,
    DEFAULT_GAP_HOURS,
    DEFAULT_SUGGEST_DAYS,
    DOMAIN,
    FACTS_ALL_YEARS,
)
from .engine.facts import derive_facts, suggest_rules
from .engine.rules import Rule

UNKNOWN = "unknown"


def _rule_selector(rules: dict[str, Rule]) -> selector.SelectSelector:
    options = [
        selector.SelectOptionDict(value=r.id, label=r.name)
        for r in sorted(rules.values(), key=lambda r: (r.kind != "tax", r.name))
    ]
    return selector.SelectSelector(
        selector.SelectSelectorConfig(options=options, multiple=True, mode=selector.SelectSelectorMode.DROPDOWN)
    )


async def _country_selector(hass: HomeAssistant) -> selector.SelectSelector:
    countries = await hass.async_add_executor_job(geo.all_countries)
    options = [selector.SelectOptionDict(value=c, label=f"{n} ({c})") for c, n in countries]
    return selector.SelectSelector(
        selector.SelectSelectorConfig(options=options, multiple=True, mode=selector.SelectSelectorMode.DROPDOWN)
    )


def _source_selector() -> selector.EntitySelector:
    return selector.EntitySelector(selector.EntitySelectorConfig(domain=["person", "device_tracker", "sensor"]))


def _number(lo: int, hi: int, unit: str) -> selector.NumberSelector:
    return selector.NumberSelector(selector.NumberSelectorConfig(min=lo, max=hi, step=1, unit_of_measurement=unit))


async def _rules(hass: HomeAssistant) -> dict[str, Rule]:
    from . import async_get_rules  # noqa: PLC0415 - avoid import cycle at module load

    return await async_get_rules(hass)


class ResidencyDaysConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a person to track."""

    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._who: dict[str, list[str]] = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            person = user_input[CONF_PERSON]
            await self.async_set_unique_id(person)
            self._abort_if_unique_id_configured()
            if self.hass.states.get(person) is None:
                errors[CONF_PERSON] = "person_not_found"
            else:
                self._data = {CONF_PERSON: person}
                if user_input.get(CONF_SOURCE):
                    self._data[CONF_SOURCE] = user_input[CONF_SOURCE]
                self._who = {
                    CONF_CITIZENSHIPS: list(user_input.get(CONF_CITIZENSHIPS, [])),
                    CONF_TAX_COUNTRIES: list(user_input.get(CONF_TAX_COUNTRIES, [])),
                }
                return await self.async_step_rules()

        countries = await _country_selector(self.hass)
        schema = vol.Schema(
            {
                vol.Required(CONF_PERSON): selector.EntitySelector(selector.EntitySelectorConfig(domain="person")),
                vol.Optional(CONF_SOURCE): _source_selector(),
                vol.Optional(CONF_CITIZENSHIPS, default=[]): countries,
                vol.Optional(CONF_TAX_COUNTRIES, default=[]): countries,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_rules(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        rules = await _rules(self.hass)
        errors: dict[str, str] = {}
        if user_input is not None:
            if not user_input.get(CONF_RULES):
                errors[CONF_RULES] = "no_rules"
            else:
                state = self.hass.states.get(self._data[CONF_PERSON])
                title = state.name if state and state.name else self._data[CONF_PERSON]
                return self.async_create_entry(
                    title=title,
                    data=self._data,
                    options={
                        CONF_RULES: list(user_input[CONF_RULES]),
                        CONF_GAP_HOURS: DEFAULT_GAP_HOURS,
                        CONF_SUGGEST_DAYS: DEFAULT_SUGGEST_DAYS,
                        CONF_FACTS: {},
                        **self._who,
                    },
                )
        default = suggest_rules(
            rules, self._who[CONF_CITIZENSHIPS], self._who[CONF_TAX_COUNTRIES], self.hass.config.country
        )
        schema = vol.Schema({vol.Required(CONF_RULES, default=default): _rule_selector(rules)})
        return self.async_show_form(step_id="rules", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return ResidencyDaysOptionsFlow()


class ResidencyDaysOptionsFlow(OptionsFlow):
    """Change who the person is, jurisdictions, alerts and the facts rules need."""

    def __init__(self) -> None:
        self._options: dict[str, Any] = {}
        self._year = FACTS_ALL_YEARS

    def _years(self) -> list[str]:
        """Tax years with data, newest first, for answering questions about one year only."""
        coordinator = getattr(self.config_entry, "runtime_data", None)
        data = getattr(coordinator, "data", None)
        this_year = date.today().year
        years = set(getattr(data, "years", None) or []) | {this_year - n for n in range(4)}
        return [str(y) for y in sorted(years, reverse=True)]

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        rules = await _rules(self.hass)
        opts = self.config_entry.options
        errors: dict[str, str] = {}
        if user_input is not None:
            if not user_input.get(CONF_RULES):
                errors[CONF_RULES] = "no_rules"
            else:
                self._options = {
                    CONF_RULES: list(user_input[CONF_RULES]),
                    CONF_GAP_HOURS: int(user_input[CONF_GAP_HOURS]),
                    CONF_SUGGEST_DAYS: int(user_input[CONF_SUGGEST_DAYS]),
                    CONF_CITIZENSHIPS: list(user_input.get(CONF_CITIZENSHIPS, [])),
                    CONF_TAX_COUNTRIES: list(user_input.get(CONF_TAX_COUNTRIES, [])),
                    CONF_FACTS: dict(opts.get(CONF_FACTS, {})),
                    CONF_FACTS_BY_YEAR: {k: dict(v) for k, v in opts.get(CONF_FACTS_BY_YEAR, {}).items()},
                    CONF_SOURCE: user_input.get(CONF_SOURCE) or None,
                }
                self._year = user_input.get(CONF_FACTS_YEAR, FACTS_ALL_YEARS)
                if self._facts(rules):
                    return await self.async_step_facts()
                return self.async_create_entry(data=self._options)

        source = opts[CONF_SOURCE] if CONF_SOURCE in opts else self.config_entry.data.get(CONF_SOURCE)
        source_key = (
            vol.Optional(CONF_SOURCE, description={"suggested_value": source}) if source else vol.Optional(CONF_SOURCE)
        )
        countries = await _country_selector(self.hass)
        schema = vol.Schema(
            {
                vol.Optional(CONF_CITIZENSHIPS, default=list(opts.get(CONF_CITIZENSHIPS, []))): countries,
                vol.Optional(CONF_TAX_COUNTRIES, default=list(opts.get(CONF_TAX_COUNTRIES, []))): countries,
                vol.Required(CONF_RULES, default=list(opts.get(CONF_RULES, []))): _rule_selector(rules),
                source_key: _source_selector(),
                vol.Required(CONF_GAP_HOURS, default=opts.get(CONF_GAP_HOURS, DEFAULT_GAP_HOURS)): _number(2, 240, "h"),
                vol.Required(CONF_SUGGEST_DAYS, default=opts.get(CONF_SUGGEST_DAYS, DEFAULT_SUGGEST_DAYS)): _number(
                    0, 365, "days"
                ),
                vol.Required(CONF_FACTS_YEAR, default=FACTS_ALL_YEARS): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[FACTS_ALL_YEARS, *self._years()],
                        translation_key="facts_year",
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)

    def _facts(self, rules: dict[str, Rule]):
        seen = {}
        for rid in self._options.get(CONF_RULES, []):
            rule = rules.get(rid)
            if rule:
                for fact in rule.facts:
                    seen.setdefault(fact.id, fact)
        return list(seen.values())

    async def async_step_facts(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        rules = await _rules(self.hass)
        facts = self._facts(rules)
        general = self._options.get(CONF_FACTS, {})
        one_year = self._year != FACTS_ALL_YEARS
        current = self._options[CONF_FACTS_BY_YEAR].get(self._year, {}) if one_year else general
        derived = derive_facts(self._options[CONF_CITIZENSHIPS], self._options[CONF_TAX_COUNTRIES])
        if one_year:
            # For one year, the general answers are the starting point.
            derived = {**derived, **{k: v for k, v in general.items() if v is not None}}
        if user_input is not None:
            stored: dict[str, Any] = {}
            for fact in facts:
                raw = user_input.get(fact.id, UNKNOWN)
                if fact.type == "bool":
                    value = None if raw == UNKNOWN else raw == "yes"
                else:
                    value = None if raw in (None, "", UNKNOWN) else int(raw)
                # Keep following citizenship-derived (or, for one year, the general) values unless changed.
                if value is not None and derived.get(fact.id) == value and current.get(fact.id) is None:
                    continue
                stored[fact.id] = value
            if one_year:
                kept = {k: v for k, v in stored.items() if v is not None}
                if kept:
                    self._options[CONF_FACTS_BY_YEAR][self._year] = kept
                else:
                    self._options[CONF_FACTS_BY_YEAR].pop(self._year, None)
            else:
                self._options[CONF_FACTS] = stored
            return self.async_create_entry(data=self._options)

        fields: dict[Any, Any] = {}
        for fact in facts:
            value = current.get(fact.id)
            if value is None:
                value = derived.get(fact.id, fact.default)
            if fact.type == "bool":
                default = UNKNOWN if value is None else ("yes" if value else "no")
                fields[vol.Required(fact.id, default=default)] = selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[UNKNOWN, "yes", "no"],
                        translation_key="tri_state",
                        mode=selector.SelectSelectorMode.LIST,
                    )
                )
            else:
                key = (
                    vol.Optional(fact.id, description={"suggested_value": value})
                    if value is not None
                    else vol.Optional(fact.id)
                )
                fields[key] = selector.NumberSelector(
                    selector.NumberSelectorConfig(min=0, max=10, step=1, mode=selector.NumberSelectorMode.BOX)
                )
        return self.async_show_form(
            step_id="facts",
            data_schema=vol.Schema(fields),
            description_placeholders={
                "year": "all tax years" if not one_year else f"the tax year starting in {self._year}"
            },
        )

"""Config and options flow: one entry per tracked person."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector
import voluptuous as vol

from .const import (
    CONF_FACTS,
    CONF_GAP_HOURS,
    CONF_PERSON,
    CONF_RULES,
    CONF_SOURCE,
    DEFAULT_GAP_HOURS,
    DEFAULT_RULES_ALWAYS,
    DOMAIN,
)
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


def _default_rules(hass: HomeAssistant, rules: dict[str, Rule]) -> list[str]:
    home = (hass.config.country or "").upper()
    picked = [r.id for r in rules.values() if home and home in r.home_countries]
    picked += [r for r in DEFAULT_RULES_ALWAYS if r in rules]
    return picked


def _source_selector() -> selector.EntitySelector:
    return selector.EntitySelector(selector.EntitySelectorConfig(domain=["person", "device_tracker", "sensor"]))


async def _rules(hass: HomeAssistant) -> dict[str, Rule]:
    from . import async_get_rules  # noqa: PLC0415 - avoid import cycle at module load

    return await async_get_rules(hass)


class ResidencyDaysConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a person to track."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        rules = await _rules(self.hass)
        errors: dict[str, str] = {}
        if user_input is not None:
            person = user_input[CONF_PERSON]
            await self.async_set_unique_id(person)
            self._abort_if_unique_id_configured()
            if self.hass.states.get(person) is None:
                errors[CONF_PERSON] = "person_not_found"
            elif not user_input.get(CONF_RULES):
                errors[CONF_RULES] = "no_rules"
            else:
                state = self.hass.states.get(person)
                title = state.name if state and state.name else person
                data = {CONF_PERSON: person}
                if user_input.get(CONF_SOURCE):
                    data[CONF_SOURCE] = user_input[CONF_SOURCE]
                return self.async_create_entry(
                    title=title,
                    data=data,
                    options={
                        CONF_RULES: list(user_input[CONF_RULES]),
                        CONF_GAP_HOURS: DEFAULT_GAP_HOURS,
                        CONF_FACTS: {},
                    },
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_PERSON): selector.EntitySelector(selector.EntitySelectorConfig(domain="person")),
                vol.Optional(CONF_SOURCE): _source_selector(),
                vol.Required(CONF_RULES, default=_default_rules(self.hass, rules)): _rule_selector(rules),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return ResidencyDaysOptionsFlow()


class ResidencyDaysOptionsFlow(OptionsFlow):
    """Change jurisdictions, gap alert and the facts rules need."""

    def __init__(self) -> None:
        self._options: dict[str, Any] = {}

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
                    CONF_FACTS: dict(opts.get(CONF_FACTS, {})),
                    CONF_SOURCE: user_input.get(CONF_SOURCE) or None,
                }
                if self._facts(rules):
                    return await self.async_step_facts()
                return self.async_create_entry(data=self._options)

        source = opts[CONF_SOURCE] if CONF_SOURCE in opts else self.config_entry.data.get(CONF_SOURCE)
        source_key = (
            vol.Optional(CONF_SOURCE, description={"suggested_value": source}) if source else vol.Optional(CONF_SOURCE)
        )
        schema = vol.Schema(
            {
                vol.Required(CONF_RULES, default=list(opts.get(CONF_RULES, []))): _rule_selector(rules),
                source_key: _source_selector(),
                vol.Required(
                    CONF_GAP_HOURS, default=opts.get(CONF_GAP_HOURS, DEFAULT_GAP_HOURS)
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=2, max=240, step=1, unit_of_measurement="h")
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
        current = self._options.get(CONF_FACTS, {})
        if user_input is not None:
            stored: dict[str, Any] = {}
            for fact in facts:
                raw = user_input.get(fact.id, UNKNOWN)
                if fact.type == "bool":
                    stored[fact.id] = None if raw == UNKNOWN else raw == "yes"
                else:
                    stored[fact.id] = None if raw in (None, "", UNKNOWN) else int(raw)
            self._options[CONF_FACTS] = stored
            return self.async_create_entry(data=self._options)

        fields: dict[Any, Any] = {}
        for fact in facts:
            value = current.get(fact.id, fact.default)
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
        labels = "\n".join(f"- **{f.id}**: {f.label}" for f in facts)
        return self.async_show_form(
            step_id="facts", data_schema=vol.Schema(fields), description_placeholders={"facts": labels}
        )

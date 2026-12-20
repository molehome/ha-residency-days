"""Repair flows: add a suggested jurisdiction with one click."""

from __future__ import annotations

from typing import Any

from homeassistant.components.repairs import RepairsFlow
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
import voluptuous as vol

from .const import CONF_RULES, DOMAIN


class AddRuleFlow(RepairsFlow):
    """Confirm adding a suggested rule to a person's entry."""

    def __init__(self, entry_id: str, rule_id: str) -> None:
        self.entry_id = entry_id
        self.rule_id = rule_id

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        if user_input is not None:
            entry = self.hass.config_entries.async_get_entry(self.entry_id)
            known = self.hass.data.get(DOMAIN, {}).get("rules", {})
            if entry is not None and entry.domain == DOMAIN and self.rule_id in known:
                rules = list(entry.options.get(CONF_RULES, []))
                if self.rule_id not in rules:
                    rules.append(self.rule_id)
                self.hass.config_entries.async_update_entry(entry, options={**entry.options, CONF_RULES: rules})
            return self.async_create_entry(data={})
        return self.async_show_form(step_id="confirm", data_schema=vol.Schema({}))


async def async_create_fix_flow(
    hass: HomeAssistant, issue_id: str, data: dict[str, str | int | float | None] | None
) -> RepairsFlow:
    if not data or "entry_id" not in data or "rule_id" not in data:
        raise ValueError(f"repair issue {issue_id} has no fix data")
    return AddRuleFlow(str(data["entry_id"]), str(data["rule_id"]))

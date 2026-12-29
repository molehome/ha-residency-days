"""Diagnostics: settings and counts only - nothing that names the person or a country.

People attach this file to public issues, so it must not say whose travel it describes, or where.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant, split_entity_id

from . import ResidencyConfigEntry
from .const import (
    CONF_CITIZENSHIPS,
    CONF_FACTS,
    CONF_FACTS_BY_YEAR,
    CONF_RULES,
    CONF_SOURCE,
    CONF_TAX_COUNTRIES,
)
from .engine.evaluate import INCOMPLETE_HISTORY, NEEDS_FACTS

TO_REDACT = {CONF_CITIZENSHIPS, CONF_TAX_COUNTRIES, CONF_FACTS, CONF_FACTS_BY_YEAR, CONF_RULES, CONF_SOURCE}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ResidencyConfigEntry) -> dict[str, Any]:
    coord = entry.runtime_data
    n_obs = await hass.async_add_executor_job(coord.store.count_observations, coord.person)
    data = coord.data
    statuses = [res.status for res in data.results.values()] if data else []
    return {
        "options": async_redact_data(dict(entry.options), TO_REDACT),
        # Entity ids usually carry a name, so only say what kind of entity it is.
        "source_domain": split_entity_id(coord.source_entity)[0],
        "rules_tracked": len(coord.rules),
        # Only the statuses that point at a setup problem. Others give facts away even without a country:
        # "resident_by_status" suggests citizenship.
        "results": {
            "total": len(statuses),
            NEEDS_FACTS: statuses.count(NEEDS_FACTS),
            INCOMPLETE_HISTORY: statuses.count(INCOMPLETE_HISTORY),
        },
        "observations_stored": n_obs,
        "gap": data.gap if data else None,
        "tracking_start": data.tracking_start.isoformat() if data and data.tracking_start else None,
    }

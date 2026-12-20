"""Diagnostics: configuration and counts only - no location history."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from . import ResidencyConfigEntry
from .const import CONF_CITIZENSHIPS, CONF_FACTS, CONF_FACTS_BY_YEAR, CONF_TAX_COUNTRIES

TO_REDACT = {CONF_CITIZENSHIPS, CONF_TAX_COUNTRIES, CONF_FACTS, CONF_FACTS_BY_YEAR}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ResidencyConfigEntry) -> dict[str, Any]:
    coord = entry.runtime_data
    n_obs = await hass.async_add_executor_job(coord.store.count_observations, coord.person)
    data = coord.data
    return {
        "options": async_redact_data(dict(entry.options), TO_REDACT),
        "source_entity": coord.source_entity,
        "rules": {
            r.id: {"versions": [v.effective_from.isoformat() for v in r.versions], "confidence": r.confidence}
            for r in coord.rules
        },
        "observations_stored": n_obs,
        "gap": data.gap if data else None,
        "tracking_start": data.tracking_start.isoformat() if data and data.tracking_start else None,
        "statuses": {rid: res.status for rid, res in (data.results.items() if data else [])},
    }

"""Diagnostics: configuration and counts only - no location history."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from . import ResidencyConfigEntry


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ResidencyConfigEntry) -> dict[str, Any]:
    coord = entry.runtime_data
    n_obs = await hass.async_add_executor_job(coord.store.count_observations, coord.person)
    data = coord.data
    return {
        "options": {k: v for k, v in entry.options.items()},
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

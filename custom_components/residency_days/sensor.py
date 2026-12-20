"""Sensors: current country, days per jurisdiction, Schengen allowance."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import ResidencyConfigEntry, geo
from .coordinator import ResidencyCoordinator
from .engine.evaluate import RuleResult
from .engine.rules import Rule
from .entity import ResidencyEntity

PARALLEL_UPDATES = 0
UNIT_DAYS = "days"


async def async_setup_entry(
    hass: HomeAssistant, entry: ResidencyConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = [
        CurrentCountrySensor(coordinator),
        CountriesThisYearSensor(coordinator),
        LookBackSensor(coordinator),
    ]
    for rule in coordinator.rules:
        if rule.kind == "stay_limit":
            entities.append(StayLimitSensor(coordinator, rule, "used"))
            entities.append(StayLimitSensor(coordinator, rule, "remaining"))
        else:
            entities.append(JurisdictionDaysSensor(coordinator, rule))
    async_add_entities(entities)


class CurrentCountrySensor(ResidencyEntity, SensorEntity):
    _attr_translation_key = "current_country"

    def __init__(self, coordinator: ResidencyCoordinator) -> None:
        super().__init__(coordinator, "current_country")

    @property
    def native_value(self) -> str | None:
        return self.coordinator.data.country

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self.coordinator.data
        return {
            "country_name": geo.country_name(d.country),
            "since": d.country_since.isoformat() if d.country_since else None,
            "last_seen": d.last_seen.isoformat() if d.last_seen else None,
            "source": d.source,
            "tracking_start": d.tracking_start.isoformat() if d.tracking_start else None,
        }


class CountriesThisYearSensor(ResidencyEntity, SensorEntity):
    """Number of countries visited this calendar year; days per country as attributes."""

    _attr_translation_key = "countries_this_year"
    _attr_native_unit_of_measurement = "countries"

    def __init__(self, coordinator: ResidencyCoordinator) -> None:
        super().__init__(coordinator, "countries_this_year")

    @property
    def native_value(self) -> int:
        return len(self.coordinator.data.country_days)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self.coordinator.data
        return {
            "year": d.today.year,
            "days": dict(d.country_days),
            "names": {c: geo.country_name(c) for c in d.country_days},
        }


def _result_attributes(rule: Rule, res: RuleResult) -> dict[str, Any]:
    attrs: dict[str, Any] = {
        "jurisdiction": rule.name,
        "status": res.status,
        "confidence": res.confidence,
        "period": res.period_label,
        "period_start": res.period_start.isoformat(),
        "period_end": res.period_end.isoformat(),
        "day_definition": res.day_definition,
        "threshold_days": res.threshold_days,
        "days_to_threshold": res.days_to_threshold,
        "incomplete_days": res.incomplete_days,
        "untracked_days": res.untracked_days,
        "tests": [
            {
                "id": t.id,
                "label": t.label,
                "met": t.met,
                "value": t.value,
                "threshold": t.threshold,
                "detail": t.detail,
                "skipped": t.skipped,
                "met_indicates": t.indicates,
            }
            for t in res.tests
        ],
        "summary": rule.summary,
        "sources": list(rule.sources),
        "verification": rule.verification,
        "last_reviewed": rule.last_reviewed.isoformat() if rule.last_reviewed else None,
    }
    if res.deemed_days:
        attrs["deemed_days"] = res.deemed_days
    for key, value in res.extra.items():
        if key != "lookback":
            attrs[key] = value
    if "lookback" in res.extra:
        attrs["lookback"] = res.extra["lookback"]
    return attrs


class JurisdictionDaysSensor(ResidencyEntity, SensorEntity):
    """Days counted in the current tax period for one jurisdiction."""

    _attr_translation_key = "jurisdiction_days"
    _attr_native_unit_of_measurement = UNIT_DAYS
    _attr_suggested_display_precision = 0

    def __init__(self, coordinator: ResidencyCoordinator, rule: Rule) -> None:
        super().__init__(coordinator, f"days_{rule.id}")
        self.rule = rule
        self._attr_translation_placeholders = {"jurisdiction": rule.name}

    @property
    def _res(self) -> RuleResult | None:
        return self.coordinator.data.results.get(self.rule.id)

    @property
    def available(self) -> bool:
        return super().available and self._res is not None

    @property
    def native_value(self) -> int | None:
        return self._res.days if self._res else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return _result_attributes(self.rule, self._res) if self._res else {}


class StayLimitSensor(ResidencyEntity, SensorEntity):
    """Days used / remaining under a rolling stay limit such as Schengen 90/180."""

    _attr_native_unit_of_measurement = UNIT_DAYS
    _attr_suggested_display_precision = 0

    def __init__(self, coordinator: ResidencyCoordinator, rule: Rule, which: str) -> None:
        super().__init__(coordinator, f"{rule.id}_{which}")
        self.rule = rule
        self.which = which
        self._attr_translation_key = f"stay_limit_{which}"
        self._attr_translation_placeholders = {"jurisdiction": rule.name}

    @property
    def _res(self) -> RuleResult | None:
        return self.coordinator.data.results.get(self.rule.id)

    @property
    def available(self) -> bool:
        res = self._res
        return super().available and res is not None and res.status != "not_applicable"

    @property
    def native_value(self) -> int | None:
        res = self._res
        if res is None or self.which not in res.extra:
            return None
        return int(res.extra[self.which])

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return _result_attributes(self.rule, self._res) if self._res else {}


class LookBackSensor(ResidencyEntity, SensorEntity):
    """Days for the jurisdiction and tax year chosen with the two pickers."""

    _attr_translation_key = "look_back_days"
    _attr_native_unit_of_measurement = UNIT_DAYS
    _attr_suggested_display_precision = 0

    def __init__(self, coordinator: ResidencyCoordinator) -> None:
        super().__init__(coordinator, "look_back_days")

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.data.picked is not None

    @property
    def native_value(self) -> int | None:
        res = self.coordinator.data.picked
        return res.days if res else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self.coordinator.data
        if d.picked is None or d.picked_rule not in self.coordinator.all_rules:
            return {}
        attrs = _result_attributes(self.coordinator.all_rules[d.picked_rule], d.picked)
        attrs["year"] = d.picked_year
        attrs["country_days"] = dict(d.picked_country_days)
        attrs["country_names"] = {c: geo.country_name(c) for c in d.picked_country_days}
        return attrs

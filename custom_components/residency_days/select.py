"""Look-back picker: choose a jurisdiction and a tax year to see on the dashboard."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import ResidencyConfigEntry
from .coordinator import ResidencyCoordinator
from .entity import ResidencyEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: ResidencyConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities([JurisdictionPicker(coordinator), YearPicker(coordinator)])


class JurisdictionPicker(ResidencyEntity, SelectEntity, RestoreEntity):
    """Which jurisdiction the look-back sensor shows."""

    _attr_translation_key = "pick_jurisdiction"

    def __init__(self, coordinator: ResidencyCoordinator) -> None:
        super().__init__(coordinator, "pick_jurisdiction")

    @property
    def options(self) -> list[str]:
        return [r.name for r in self.coordinator.pickable_rules]

    @property
    def current_option(self) -> str | None:
        rid = self.coordinator.data.picked_rule
        return self.coordinator.all_rules[rid].name if rid in self.coordinator.all_rules else None

    async def async_select_option(self, option: str) -> None:
        rule = next(r for r in self.coordinator.pickable_rules if r.name == option)
        await self.coordinator.async_pick(rule_id=rule.id)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last and last.state in self.options and last.state != self.current_option:
            await self.async_select_option(last.state)


class YearPicker(ResidencyEntity, SelectEntity, RestoreEntity):
    """Which tax year the look-back sensor shows (the year the period starts in)."""

    _attr_translation_key = "pick_year"

    def __init__(self, coordinator: ResidencyCoordinator) -> None:
        super().__init__(coordinator, "pick_year")

    @property
    def options(self) -> list[str]:
        return [str(y) for y in self.coordinator.data.years]

    @property
    def current_option(self) -> str | None:
        y = self.coordinator.data.picked_year
        return str(y) if y is not None else None

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_pick(year=int(option))

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last and last.state in self.options and last.state != self.current_option:
            await self.async_select_option(last.state)

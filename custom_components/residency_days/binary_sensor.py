"""Binary sensor: location data gap."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import ResidencyConfigEntry
from .coordinator import ResidencyCoordinator
from .entity import ResidencyEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: ResidencyConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([LocationGapSensor(entry.runtime_data)])


class LocationGapSensor(ResidencyEntity, BinarySensorEntity):
    """On when no location has been recorded for too long, or the phone has stopped reporting."""

    _attr_translation_key = "location_gap"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: ResidencyCoordinator) -> None:
        super().__init__(coordinator, "location_gap")

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.gap

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self.coordinator.data
        return {
            "last_seen": d.last_seen.isoformat() if d.last_seen else None,
            "last_heard": d.last_heard.isoformat() if d.last_heard else None,
            "source_stale": d.source_stale,
            "threshold_hours": self.coordinator.gap_hours,
            "source_entity": self.coordinator.source_entity,
        }

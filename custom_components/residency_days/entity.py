"""Shared entity base."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ResidencyCoordinator


class ResidencyEntity(CoordinatorEntity[ResidencyCoordinator]):
    """One device per tracked person."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: ResidencyCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"{entry.title} residency",
            manufacturer="Residency Days",
            entry_type=DeviceEntryType.SERVICE,
        )

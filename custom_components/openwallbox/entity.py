"""Shared entity base for the Elli Charger Connect integration."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_NAME, DEFAULT_NAME, DOMAIN, MANUFACTURER, MODEL
from .coordinator import ElliCoordinator


class ElliEntity(CoordinatorEntity[ElliCoordinator]):
    """Base entity tying everything to one wallbox device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: ElliCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.serial}_{key}"
        info = (coordinator.data or {}).get("sysinfo") or {}
        software = (coordinator.data or {}).get("software") or {}
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.serial)},
            manufacturer=MANUFACTURER,
            model=MODEL,
            name=coordinator.entry.data.get(CONF_NAME) or DEFAULT_NAME,
            serial_number=info.get("commboard_serial_number"),
            sw_version=software.get("version"),
            configuration_url=f"https://{coordinator.entry.data.get('host')}",
        )

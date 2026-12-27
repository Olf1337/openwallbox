"""Reboot button for the Elli Charger Connect integration."""
from __future__ import annotations

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import ElliCoordinator
from .entity import ElliEntity
from .watch import get_watch


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: ElliCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ElliRebootButton(coordinator)])


class ElliRebootButton(ElliEntity, ButtonEntity):
    """Reboots the wallbox via POST /sys-settings/reboot."""

    _attr_translation_key = "reboot"
    _attr_device_class = ButtonDeviceClass.RESTART

    def __init__(self, coordinator: ElliCoordinator) -> None:
        super().__init__(coordinator, "reboot")

    async def async_press(self) -> None:
        await self.coordinator.async_send("post", "/sys-settings/reboot")
        if watch := get_watch(self.hass, self.coordinator.entry.entry_id):
            watch.diary.add("reboot", dt_util.utcnow().timestamp())

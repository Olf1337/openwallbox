"""Whether the wallbox answers Home Assistant."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import ElliCoordinator
from .entity import ElliEntity
from .watch import get_watch


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: ElliCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ElliReachable(coordinator)])


class ElliReachable(ElliEntity, BinarySensorEntity):
    """Keeps its state while the wallbox does not answer, unlike everything else."""

    _attr_translation_key = "reachable"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: ElliCoordinator) -> None:
        super().__init__(coordinator, "reachable")

    @property
    def available(self) -> bool:
        return True

    @property
    def is_on(self) -> bool | None:
        """Off at the same time as the diary and the trigger say so: a single missed answer is no outage."""
        if self.coordinator.last_update_success:
            return True
        if self.coordinator.client.login_rejected:
            return None  # it may well answer, but nobody asks it until the user enters the password
        watch = get_watch(self.hass, self.coordinator.entry.entry_id)
        return watch is None or watch.diary.lasting("offline") is None

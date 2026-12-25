"""Select entities (language, temperature unit) for the Elli Charger Connect."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, LANG_NAMES, UNIT_NAMES
from .coordinator import ElliCoordinator
from .entity import ElliEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: ElliCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            ElliProfileSelect(
                coordinator, "language", "language_id",
                coordinator.languages, "code", LANG_NAMES,
            ),
            ElliProfileSelect(
                coordinator, "temperature_unit", "temperature_unit_id",
                coordinator.temp_units, "unit", UNIT_NAMES,
            ),
        ]
    )


class ElliProfileSelect(ElliEntity, SelectEntity):
    """A profile field (id-based) exposed as a human-readable select."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self,
        coordinator: ElliCoordinator,
        key: str,
        field: str,
        items: list[dict],
        label_key: str,
        name_map: dict,
    ) -> None:
        super().__init__(coordinator, key)
        self._attr_translation_key = key
        self._field = field
        self._label_key = label_key
        self._name_map = name_map
        # id <-> display-name maps
        self._id_to_name: dict[int, str] = {}
        self._name_to_id: dict[str, int] = {}
        for it in items or []:
            raw = it.get(label_key)
            name = name_map.get(raw, raw)
            self._id_to_name[it.get("id")] = name
            self._name_to_id[name] = it.get("id")

    @property
    def options(self) -> list[str]:
        return list(self._name_to_id.keys())

    @property
    def current_option(self) -> str | None:
        profile = (self.coordinator.data or {}).get("profile") or {}
        return self._id_to_name.get(profile.get(self._field))

    async def async_select_option(self, option: str) -> None:
        new_id = self._name_to_id.get(option)
        if new_id is None:
            return
        profile = dict((self.coordinator.data or {}).get("profile") or {})
        profile[self._field] = new_id
        body = {
            "language_id": profile.get("language_id"),
            "temperature_unit_id": profile.get("temperature_unit_id"),
        }
        await self.coordinator.async_send("put", "/sys-settings/profile", body)
        await self.coordinator.async_request_refresh()

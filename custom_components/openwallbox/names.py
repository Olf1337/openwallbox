"""The name of a wallbox, taken over from the charging point in EVCC it is linked to."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.util import slugify

from .const import CONF_EVCC_NAME, CONF_NAME, DOMAIN

EVCC = "evcc_intg"


def _title(device: dr.DeviceEntry) -> str | None:
    """'evcc - Ladepunkt Garage [evcc]' -> 'Garage'. The word before it depends on the language, so the ID of the device,
    which ends with the title, tells where it begins."""
    if device.name_by_user:
        return device.name_by_user
    words = (device.name or "").rsplit(" [", 1)[0].split()
    ids = [identifier[1] for identifier in device.identifiers if identifier[0] == EVCC]
    for start in range(len(words)):
        title = " ".join(words[start:])
        if (slug := slugify(title)) and any(f"_{slugify(i)}".endswith(f"_{slug}") for i in ids):
            return None if title.startswith("unknown-") else title  # EVCC's integration found no title
    return None


@callback
def async_adopt_name(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Name the wallbox like its charging point. Once per name: one given in Home Assistant afterwards stays."""
    power = entry.options.get("charge_power")
    linked = er.async_get(hass).async_get(power) if power else None
    if not linked or linked.platform != EVCC or not linked.device_id:
        return
    if any(other.options.get("charge_power") == power for other in hass.config_entries.async_entries(DOMAIN) if other is not entry):
        return  # one of them is linked by mistake, and both would get the same name
    devices = dr.async_get(hass)
    point = devices.async_get(linked.device_id)
    name = _title(point) if point else None
    if not name or name == entry.data.get(CONF_EVCC_NAME):
        return
    hass.config_entries.async_update_entry(
        entry, title=name, data={**entry.data, CONF_NAME: name, CONF_EVCC_NAME: name}
    )
    for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
        devices.async_update_device(device.id, name=name)

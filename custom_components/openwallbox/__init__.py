"""The Elli / VW ID. Charger Connect (local) integration."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.typing import ConfigType

from . import commands
from .api import ElliClient
from .const import CONF_CT_COILS, CONF_HOST, CONF_PASSWORD, DOMAIN, PHASE_SENSORS
from .coordinator import ElliCoordinator
from .manager import CONF_OWN_MANAGER, async_forget, async_start_manager, async_stop_manager
from .names import async_adopt_name
from .panel import async_remove_panel, async_update_panel
from .watch import async_start_watch, async_stop_watch

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SENSOR, Platform.BUTTON, Platform.SELECT]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """The commands of the page are there once, for all wallboxes."""
    commands.async_register(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Elli Charger Connect from a config entry."""
    # First, so the page is there (and says "offline") when the wallbox does not answer.
    await async_update_panel(hass)
    async_adopt_name(hass, entry)  # before the listener, this is no change to react to
    entry.async_on_unload(entry.add_update_listener(_async_options_changed))

    await async_start_watch(hass, entry)  # before the wallbox is asked, so it also notices one that is offline

    # Dedicated session: the device uses a self-signed certificate.
    session = async_create_clientsession(hass, verify_ssl=False)
    client = ElliClient(session, entry.data[CONF_HOST], entry.data[CONF_PASSWORD])
    coordinator = ElliCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    _sync_phase_sensors(hass, entry)
    if ski := entry.options.get(CONF_OWN_MANAGER):
        await async_start_manager(hass, entry, ski)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        await async_stop_watch(hass, entry)
        await async_stop_manager(hass, entry.entry_id)
    return unload_ok


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """A wallbox was deleted, and its log with it: refresh the page, or remove it with the last one."""
    await async_stop_watch(hass, entry, remove=True)
    await async_forget(hass, entry.entry_id)
    if hass.config_entries.async_entries(DOMAIN, include_ignore=False):
        await async_update_panel(hass)
    else:
        async_remove_panel(hass)


async def _async_options_changed(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Linked sensors only concern the page. A reload, which costs a login, is needed only for new phase sensors."""
    await async_update_panel(hass)
    if not _sync_phase_sensors(hass, entry):
        hass.config_entries.async_schedule_reload(entry.entry_id)


@callback
def _sync_phase_sensors(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Remove the phase sensors of a wallbox without measuring coils. False if it has coils but no sensors yet."""
    registry = er.async_get(hass)
    phases = [
        sensor.entity_id
        for sensor in er.async_entries_for_config_entry(registry, entry.entry_id)
        if sensor.unique_id.endswith(tuple(f"_{key}" for key in PHASE_SENSORS))
    ]
    coils = entry.options.get(CONF_CT_COILS)
    if coils is False:
        # Home Assistant remembers their names and IDs, so switching back brings the same sensors.
        for entity_id in phases:
            registry.async_remove(entity_id)
    return not coils or bool(phases)

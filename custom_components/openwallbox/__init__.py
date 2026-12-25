"""The Elli / VW ID. Charger Connect (local) integration."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import ElliClient
from .const import CONF_HOST, CONF_PASSWORD, DOMAIN
from .coordinator import ElliCoordinator
from .panel import async_remove_panel, async_update_panel

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BUTTON, Platform.SELECT]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Elli Charger Connect from a config entry."""
    # First, so the page is there (and says "offline") when the wallbox does not answer.
    await async_update_panel(hass)
    entry.async_on_unload(entry.add_update_listener(_async_options_changed))

    # Dedicated session: the device uses a self-signed certificate.
    session = async_create_clientsession(hass, verify_ssl=False)
    client = ElliClient(session, entry.data[CONF_HOST], entry.data[CONF_PASSWORD])
    coordinator = ElliCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """A wallbox was deleted: refresh the page, or remove it with the last one."""
    if hass.config_entries.async_entries(DOMAIN):
        await async_update_panel(hass)
    else:
        async_remove_panel(hass)


async def _async_options_changed(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """The linked sensors changed; only the page uses them."""
    await async_update_panel(hass)

"""The "Wallbox" page in the sidebar (frontend/openwallbox-panel.js): one page for all configured wallboxes, and the card
for dashboards (frontend/openwallbox-card.js).

The page finds the wallboxes and their entities in Home Assistant's own registries, so renamed entities and newly added
wallboxes show up by themselves. Its configuration only carries what the registries do not know: the linked sensors and
whether the phases are measured.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import CONF_CT_COILS, DOMAIN, LINKED, PANEL_PATH
from .manager import CONF_OWN_MANAGER

COMPONENT = "openwallbox-panel"
CARD = "openwallbox-card"
STATIC_URL = "/openwallbox_static"
FRONTEND_DIR = Path(__file__).parent / "frontend"
_STATIC = f"{DOMAIN}_panel_static"
_CONFIG = f"{DOMAIN}_panel_config"
_CARD = f"{DOMAIN}_card_url"


def _fingerprint(name: str) -> str:
    return hashlib.sha256((FRONTEND_DIR / f"{name}.js").read_bytes()).hexdigest()[:10]


def _boxes(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    """The linked entities of every wallbox and whether it has measuring coils, by config entry."""
    return {
        entry.entry_id: {
            **{key: entry.options.get(key) for key in LINKED},
            CONF_CT_COILS: entry.options.get(CONF_CT_COILS) is True,
            CONF_OWN_MANAGER: bool(entry.options.get(CONF_OWN_MANAGER)),
        }
        for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False)
    }


async def async_update_panel(hass: HomeAssistant) -> None:
    """Show the page, or refresh it after a wallbox or its options changed."""
    if "frontend" not in hass.config.components or hass.http is None:
        return
    from homeassistant.components import frontend, panel_custom
    from homeassistant.components.http import StaticPathConfig

    if not hass.data.get(_STATIC):  # can be registered only once per run
        hass.data[_STATIC] = True
        await hass.http.async_register_static_paths(
            [StaticPathConfig(STATIC_URL, str(FRONTEND_DIR), cache_headers=False)]
        )
    version = (await async_get_integration(hass, DOMAIN)).version
    # The fingerprint makes browsers load the new script after an update.
    build = f"{version}-{await hass.async_add_executor_job(_fingerprint, COMPONENT)}"
    card = f"{STATIC_URL}/{CARD}.js?v={version}-{await hass.async_add_executor_job(_fingerprint, CARD)}"

    # No await from here on: wallboxes set up in parallel must not register twice.
    if hass.data.get(_CARD) != card:  # loaded on every page of Home Assistant, so dashboards know the card
        if old := hass.data.get(_CARD):
            frontend.remove_extra_js_url(hass, old)
        frontend.add_extra_js_url(hass, card)
        hass.data[_CARD] = card
    # The page compares the build with its own and offers to reload after an update.
    config = {"boxes": _boxes(hass), "version": str(version), "build": build}
    if hass.data.get(_CONFIG) == config:
        return  # registering again would restart a page that is open
    hass.data[_CONFIG] = config
    frontend.async_remove_panel(hass, PANEL_PATH, warn_if_unknown=False)
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_PATH,
        webcomponent_name=COMPONENT,
        sidebar_title="Wallbox",
        sidebar_icon="mdi:ev-station",
        module_url=f"{STATIC_URL}/{COMPONENT}.js?v={build}",
        config=config,
        require_admin=False,
    )


def async_remove_panel(hass: HomeAssistant) -> None:
    """Take the page out of the sidebar and the card out of the dashboards."""
    if hass.data.pop(_CONFIG, None) is None:
        return
    from homeassistant.components import frontend

    frontend.async_remove_panel(hass, PANEL_PATH, warn_if_unknown=False)
    if card := hass.data.pop(_CARD, None):
        frontend.remove_extra_js_url(hass, card)

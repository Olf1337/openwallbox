"""Data update coordinator for the Elli Charger Connect integration."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import ElliAuthError, ElliClient, ElliError
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN, hems_connected, load_management

_LOGGER = logging.getLogger(__name__)


def _ip_settings(profile) -> dict:
    """The IP settings of a network profile. Only these: a profile may also hold the Wi-Fi password."""
    if not isinstance(profile, dict) or not profile:
        return {}
    settings = profile.get("ipv4_setting")
    settings = settings if isinstance(settings, dict) else {}
    names = ("ip_address", "subnet_mask", "gateway", "dns_server")
    return {"ipv4_mode": profile.get("ipv4_mode"), **{name: settings.get(name) for name in names}}


def _only(answer, *names: str) -> dict:
    """These fields of an answer and no others: the one about the hotspot may hold its password."""
    return {name: answer[name] for name in names if name in answer} if isinstance(answer, dict) else {}


def _connected(profiles) -> dict:
    """The Wi-Fi profile in use."""
    profiles = profiles if isinstance(profiles, list) else []
    return next((p for p in profiles if isinstance(p, dict) and p.get("connected")), {})


class ElliCoordinator(DataUpdateCoordinator[dict]):
    """Polls the wallbox's local API and caches the result."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: ElliClient) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN} {entry.title}",
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
        )
        self.client = client
        self.entry = entry
        # Static lists (don't change) — fetched once, then cached.
        self.languages: list[dict] = []
        self.temp_units: list[dict] = []
        # For the diagnostics: endpoints without an answer in the last poll, and when it last worked.
        self.failed: dict[str, str] = {}
        self.last_success: datetime | None = None
        # For the page (commands.py): a change of Wi-Fi or LAN is running, and the energy managers of the last search.
        self.network_busy = False
        self.eebus_found: dict[str, dict] = {}

    async def _async_get(self, path: str):
        """GET that tolerates missing endpoints (404 -> None)."""
        try:
            return await self.client.get(path)
        except ElliAuthError:
            raise
        except ElliError as err:
            _LOGGER.debug("Optional endpoint %s failed: %s", path, err)
            self.failed[path] = str(err)
            return None

    async def _async_update_data(self) -> dict:
        self.failed = {}
        try:
            # Core: identity must succeed.
            sysinfo = await self.client.get("/sys-information")

            if not self.languages:
                self.languages = await self._async_get("/sys-settings/profile/languages") or []
            if not self.temp_units:
                self.temp_units = await self._async_get("/sys-settings/profile/temperature-units") or []

            data = {
                "software": await self._async_get("/software"),
                "sysinfo": sysinfo,
                "wifi": await self._async_get("/interfaces/wifi/client"),
                "wifi_profile": _ip_settings(_connected(await self._async_get("/interfaces/wifi/client/profile"))),
                "ethernet": await self._async_get("/interfaces/ethernet"),
                "ethernet_profile": {},
                "cellular": await self._async_get("/interfaces/cellular"),
                "hotspot": _only(await self._async_get("/interfaces/wifi/ap/installer"), "enabled"),
                "eebus": await self._async_get("/eebus-settings/paired-devices"),
                "eebus_connected": None,
                "dip": await self._async_get("/evse-settings/dip-switches"),
                "phases": await self._async_get("/evse-settings/phases"),
                "ct": await self._async_get("/evse-settings/ct-coil-measured-current"),
                "coils": {},
                "authorization": _only(await self._async_get("/charging-authorization"), "enabled"),
                "profile": await self._async_get("/sys-settings/profile"),
            }
            if data["eebus"]:
                data["eebus_connected"] = hems_connected(data["eebus"], await self._async_get("/eebus-settings/connected-devices"))
            if isinstance(data["ethernet"], dict) and data["ethernet"].get("enabled"):
                data["ethernet_profile"] = _ip_settings(await self._async_get("/interfaces/ethernet/profile"))
            if (load_management(data["dip"], None) or {}).get("state") == "custom":
                data["coils"] = _only(await self._async_get("/evse-settings/ct-coil-custom-settings"), "turns_ratio", "max_current")
        except ElliAuthError as err:
            # Stops polling and triggers Home Assistant's reauth flow — no login loop,
            # so we never trip the 5-attempt lockout.
            raise ConfigEntryAuthFailed(str(err)) from err
        except ElliError as err:
            raise UpdateFailed(str(err)) from err

        if not isinstance(data["sysinfo"], dict):
            raise UpdateFailed("No system information from wallbox")
        self.last_success = dt_util.utcnow()
        return data

    async def async_send(self, method: str, path: str, json: dict | None = None):
        """Send a user-triggered command, return its answer, and report failures in the UI."""
        try:
            # get() takes no body: its second argument is the time limit, and None would switch that off.
            return await getattr(self.client, method)(path, *(() if json is None else (json,)))
        except ElliAuthError as err:
            self.entry.async_start_reauth(self.hass)
            raise HomeAssistantError(f"Wallbox login rejected: {err}") from err
        except ElliError as err:
            raise HomeAssistantError(f"Wallbox command failed: {err}") from err

    @property
    def serial(self) -> str:
        info = (self.data or {}).get("sysinfo") or {}
        return info.get("commboard_serial_number") or self.entry.entry_id

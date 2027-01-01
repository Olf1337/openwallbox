"""OpenWallbox as the energy manager of a wallbox, over EEBUS and without EVCC.

The wallbox takes one energy manager at a time. So another one is never replaced here: the user has to remove it first.
The protocol and the quirks of the first generation are handled by elli-eebus.
"""
from __future__ import annotations

import asyncio
from collections.abc import Callable
import contextlib
import logging
from pathlib import Path
import shutil
from typing import Any

from ellieebus import ElliEebus, ElliStatus

from homeassistant.components import zeroconf
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import HomeAssistant

from .const import DOMAIN, load_management

_LOGGER = logging.getLogger(__name__)

CONF_OWN_MANAGER = "own_manager"  # the SKI of the wallbox that OpenWallbox is paired with
MANAGERS = f"{DOMAIN}_managers"
NAME = "OpenWallbox"
SETTLE = 25  # seconds the reported currents may lag behind a new limit
MIN_AMPS = 6  # below it, a car cannot charge


def state_dir(hass: HomeAssistant, entry_id: str) -> Path:
    """Certificate and key. With a new one, the wallbox has to be paired again."""
    return Path(hass.config.path(".storage", DOMAIN, entry_id))


async def _async_client(hass: HomeAssistant, entry: ConfigEntry, ski: str) -> ElliEebus:
    """Finds the wallbox over mDNS. Each wallbox gets its own identity and a free port."""
    shared = await zeroconf.async_get_async_instance(hass)
    return await hass.async_add_executor_job(
        lambda: ElliEebus(ski, state_dir=state_dir(hass, entry.entry_id), local_port=0, name=NAME, zeroconf=shared)
    )


class OwnManager:
    """The connection to one wallbox."""

    def __init__(self, client: ElliEebus) -> None:
        self.client = client
        self.forget: Callable[[], None] = lambda: None
        self.measures = False  # whether the currents are measured, see observe
        self._limits: Any = None
        self._since = 0.0
        self._seen: set[tuple[float, ...]] = set()
        self.holding = False  # the charging plan is waiting for a cheaper hour

    @property
    def ski(self) -> str:
        return self.client.our_ski

    @property
    def status(self) -> ElliStatus:
        return self.client.status()

    def details(self) -> dict[str, Any]:
        """What the page shows. None: the wallbox did not say."""
        now = self.status
        limits, currents = now.current_limits, now.currents if self.measures else None
        return {
            "connected": now.connected, "plugged": now.vehicle_connected, "state": now.charge_state,
            "charging": now.charging if self.measures or now.vehicle_connected is False else None, "currents": list(currents) if currents else None, "power": now.power if self.measures else None,
            "limit": min(limits) if limits else None, "stopped": now.wanted_power_limit == 0, "min": now.min_current, "max": now.max_current,
            "measured": self.measures,
        }

    def observe(self, now: float) -> None:
        """Find out whether the wallbox measures. The Elli Charger Connect has no meter: it reports the limit as the current,
        whatever the car takes. So only currents that change while the limit stays the same are measured ones."""
        state = self.status
        if self.measures or not (state.connected and state.currents and state.current_limits):
            self._limits = None
            return
        if state.current_limits != self._limits:
            self._limits, self._since, self._seen = state.current_limits, now, set()
        elif now - self._since >= SETTLE and max(state.currents) >= 1:
            self._seen.add(tuple(state.currents))
            self.measures = len(self._seen) >= 3

    @property
    def watts(self) -> float | None:
        """None: nobody knows. The wallbox reports currents only while a car is plugged in."""
        now = self.status
        if not self.measures:
            return 0.0 if now.vehicle_connected is False else None
        return now.power if now.power is not None else 0.0 if False in (now.vehicle_connected, now.charging) else None

    async def async_limit(self, amps: float | None) -> None:
        """0 stops charging, None lifts the limit. Without a car it is kept for the next one."""
        if amps is None:
            await self.client.clear_power_limit()
        else:
            await self.client.set_current_limit(amps)

    async def async_wait(self, seconds: float) -> bool:
        try:
            await self.client.wait_connected(seconds)
        except TimeoutError:
            return False
        return True


def get_manager(hass: HomeAssistant, entry_id: str) -> OwnManager | None:
    return hass.data.get(MANAGERS, {}).get(entry_id)


def blocked(data: dict[str, Any], own: str | None) -> str | None:
    """Why OpenWallbox cannot be the energy manager of this wallbox."""
    paired = [row for row in data.get("eebus") or [] if isinstance(row, dict)]
    if any(row.get("ski") != own for row in paired):
        return "taken"
    # With measuring coils the wallbox ignores what an energy manager wants.
    if (load_management(data.get("dip"), data.get("coils")) or {}).get("state") in ("active", "custom"):
        return "coils"
    return None


async def async_start_manager(hass: HomeAssistant, entry: ConfigEntry, ski: str) -> OwnManager:
    """Announce OpenWallbox in the network and connect as soon as the wallbox allows it."""
    await async_stop_manager(hass, entry.entry_id)
    client = await _async_client(hass, entry, ski)
    try:
        await client.start()
    except BaseException:
        await client.stop()
        raise
    manager = hass.data.setdefault(MANAGERS, {})[entry.entry_id] = OwnManager(client)

    async def stop(_event: Any) -> None:
        manager.forget = lambda: None  # a listener that was called is gone already
        if manager.holding and manager.status.connected:  # nobody would start the charging while Home Assistant is off
            with contextlib.suppress(Exception):
                async with asyncio.timeout(5):
                    await manager.async_limit(None)
        await async_stop_manager(hass, entry.entry_id)

    manager.forget = hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, stop)
    return manager


async def async_stop_manager(hass: HomeAssistant, entry_id: str) -> None:
    """Disconnect. The pairing stays."""
    if manager := hass.data.get(MANAGERS, {}).pop(entry_id, None):
        manager.forget()
        try:
            async with asyncio.timeout(10):
                await manager.client.stop()
        except TimeoutError:
            _LOGGER.debug("The EEBUS connection did not close in time")


async def async_forget(hass: HomeAssistant, entry_id: str) -> None:
    """The wallbox was deleted: its certificate goes, too."""
    await async_stop_manager(hass, entry_id)
    await hass.async_add_executor_job(lambda: shutil.rmtree(state_dir(hass, entry_id), ignore_errors=True))

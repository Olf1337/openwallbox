"""What the "Wallbox" page needs to set up a wallbox, as WebSocket commands for admins: Wi-Fi, energy manager and the
entities with its charging values.

The requests to the wallbox are the ones the wallbox's own web interface sends (read from its script, firmware 3.9.0). They use the
running connection, so they cost no login.
"""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from ipaddress import IPv4Address, IPv4Network
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .api import ElliConnectionError, ElliError
from .const import CONF_HOST, DOMAIN, LINKED, fits
from .coordinator import ElliCoordinator
from .panel import async_update_panel

SLOW_TIMEOUT = 30  # seconds, for searching and pairing
WIFI_WAIT = 60  # seconds the wallbox gets to appear in the new network
WIFI_CHECK = 5  # seconds between two looks

WIFI = "/interfaces/wifi/client"
EEBUS = "/eebus-settings"
IP_FIELDS = ("ip_address", "subnet_mask", "gateway", "dns_server")


class CommandError(Exception):
    """A reason the page has a text for."""


Handler = Callable[[HomeAssistant, ElliCoordinator, dict[str, Any]], Awaitable[dict[str, Any]]]


def _command(name: str, fields: dict | None = None) -> Callable[[Handler], Callable]:
    """An admin command for one reachable wallbox, named by its config entry."""
    def wrap(handler: Handler) -> Callable:
        @websocket_api.websocket_command(
            {vol.Required("type"): f"{DOMAIN}/{name}", vol.Required("entry_id"): str, **(fields or {})}
        )
        @websocket_api.require_admin
        @websocket_api.async_response
        async def run(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
            entry = hass.config_entries.async_get_entry(msg["entry_id"])
            loaded = entry and entry.domain == DOMAIN and entry.state is ConfigEntryState.LOADED
            coordinator = hass.data[DOMAIN][entry.entry_id] if loaded else None
            try:
                if not coordinator or not coordinator.last_update_success:
                    raise CommandError("offline")
                connection.send_result(msg["id"], await handler(hass, coordinator, msg))
            except CommandError as err:
                connection.send_error(msg["id"], str(err), str(err))
            except ElliConnectionError as err:
                connection.send_error(msg["id"], "offline", str(err))
            except ElliError as err:
                connection.send_error(msg["id"], "refused", str(err))
        return run
    return wrap


def _rows(answer: Any) -> list[dict]:
    """A list of objects. The wallbox answers {} when there are none."""
    return [row for row in answer if isinstance(row, dict)] if isinstance(answer, list) else []


# ---------- Wi-Fi ----------
def _address(text: str) -> str | None:
    try:
        return str(IPv4Address(text.strip()))
    except ValueError:
        return None


def _check_static(values: dict[str, str]) -> tuple[dict[str, str], dict[str, str]]:
    """Return (cleaned values, errors). A typo here would make the wallbox unreachable."""
    clean = {name: _address(values.get(name, "")) for name in IP_FIELDS}
    errors = {name: "invalid_ip" for name, value in clean.items() if value is None}
    if "subnet_mask" not in errors:
        # ipaddress also accepts the inverted notation (0.0.0.255), the wallbox does not.
        prefix = f"{int(IPv4Address(clean['subnet_mask'])):032b}".rstrip("0")
        if "0" in prefix or not 8 <= len(prefix) <= 30:
            errors["subnet_mask"] = "invalid_mask"
    if not errors:
        network = IPv4Network(f"{clean['ip_address']}/{clean['subnet_mask']}", strict=False)
        address, gateway = IPv4Address(clean["ip_address"]), IPv4Address(clean["gateway"])
        if address in (network.network_address, network.broadcast_address):
            errors["ip_address"] = "invalid_ip"
        elif gateway not in network or gateway == address:
            errors["gateway"] = "invalid_gateway"
    return clean, errors


@_command("wifi/scan")
async def wifi_scan(hass: HomeAssistant, coordinator: ElliCoordinator, msg: dict[str, Any]) -> dict[str, Any]:
    """The networks the wallbox receives, the strongest first, and its current settings."""
    found: dict[str, float] = {}
    for row in _rows(await coordinator.client.get(f"{WIFI}/scan", SLOW_TIMEOUT)):
        name, strength = row.get("SSID"), row.get("strength")
        if isinstance(name, str) and name:
            found[name] = max(found.get(name, 0), strength if isinstance(strength, (int, float)) else 0)
    return {
        "networks": [{"ssid": n, "strength": s} for n, s in sorted(found.items(), key=lambda item: -item[1])],
        "current": (coordinator.data.get("wifi") or {}).get("connected_profile_SSID"),
        "ip": coordinator.data.get("wifi_profile") or {},
    }


@_command(
    "wifi/connect",
    {
        vol.Required("ssid"): str,
        vol.Required("password"): str,
        vol.Required("ipv4_mode"): vol.In(["dhcp", "static"]),
        vol.Optional("ipv4_setting", default=dict): {vol.In(IP_FIELDS): str},
        vol.Optional("check", default=False): bool,
    },
)
async def wifi_connect(hass: HomeAssistant, coordinator: ElliCoordinator, msg: dict[str, Any]) -> dict[str, Any]:
    """Check the input, and unless only that was asked for, connect the wallbox to the network."""
    errors: dict[str, str] = {}
    if not 0 < len(msg["ssid"].encode()) <= 32:
        errors["ssid"] = "invalid_ssid"
    if not 8 <= len(msg["password"]) <= 64:
        errors["password"] = "invalid_password"
    profile = {"SSID": msg["ssid"], "connected": True, "ipv4_mode": msg["ipv4_mode"], "password": msg["password"]}
    if msg["ipv4_mode"] == "static":
        profile["ipv4_setting"], wrong = _check_static(msg["ipv4_setting"])
        if "ip_address" not in wrong and any(
            other.data.get(CONF_HOST) == profile["ipv4_setting"]["ip_address"]
            for other in hass.config_entries.async_entries(DOMAIN)
            if other.entry_id != coordinator.entry.entry_id
        ):
            wrong["ip_address"] = "address_in_use"
        errors.update(wrong)
    if errors or msg["check"]:
        return {"errors": errors}
    if coordinator.wifi_busy:
        raise CommandError("busy")
    coordinator.wifi_busy = True
    try:
        return await _async_connect(hass, coordinator, profile)
    finally:
        coordinator.wifi_busy = False


async def _async_connect(
    hass: HomeAssistant, coordinator: ElliCoordinator, profile: dict[str, Any]
) -> dict[str, Any]:
    """Send the network and watch where the wallbox turns up."""
    client, entry = coordinator.client, coordinator.entry
    host, serial = entry.data[CONF_HOST], coordinator.data["sysinfo"].get("commboard_serial_number")
    name, target = profile["SSID"], profile.get("ipv4_setting", {}).get("ip_address")
    # Reached by cable or through a name, the address in Home Assistant stays as it is.
    by_wifi = host == (coordinator.data.get("wifi_profile") or {}).get("ip_address")
    try:
        await client.post(f"{WIFI}/profile", profile, SLOW_TIMEOUT)
    except ElliConnectionError:
        pass  # it may already have left the old network while answering

    seen: str | None = None
    end = hass.loop.time() + WIFI_WAIT  # not a count: every unanswered look takes a while, too
    while hass.loop.time() < end:
        await asyncio.sleep(WIFI_CHECK)
        if target and target != host and await client.async_answers_at(target, serial):
            # Without IP settings from the wallbox, silence at the old address tells the same.
            if by_wifi or (_address(host) and not await client.async_answers_at(host, serial)):
                _move_to(hass, coordinator, target)
                return {"outcome": "moved", "host": target}
            await coordinator.async_request_refresh()
            return {"outcome": "connected"}
        try:
            state = await client.get(WIFI)
        except ElliError:
            seen = None
            continue
        state = state if isinstance(state, dict) else {}
        seen = (state.get("connected_profile_UUID") and state.get("connected_profile_SSID")) or ""
        # With a new fixed address an answer at the old one only means that it has not switched yet.
        if seen == name and not (by_wifi and target and target != host):
            await coordinator.async_request_refresh()
            return {"outcome": "connected"}
    await coordinator.async_request_refresh()
    return {"outcome": "unconfirmed" if seen is None or seen == name else "not_connected", "host": host}


@callback
def _move_to(hass: HomeAssistant, coordinator: ElliCoordinator, host: str) -> None:
    entry = coordinator.entry
    by_address = entry.unique_id == entry.data[CONF_HOST]
    hass.config_entries.async_update_entry(
        entry, unique_id=host if by_address else entry.unique_id, data={**entry.data, CONF_HOST: host}
    )
    hass.config_entries.async_schedule_reload(entry.entry_id)


# ---------- energy manager ----------
def _device(row: dict) -> dict[str, Any]:
    """What the page shows of a device."""
    names = ("ski", "device_name", "ship_id", "brand", "model", "type")
    return {name: str(row[name]) for name in names if row.get(name)}


@_command("eebus/status")
async def eebus_status(hass: HomeAssistant, coordinator: ElliCoordinator, msg: dict[str, Any]) -> dict[str, Any]:
    client = coordinator.client
    paired = _rows(await client.get(f"{EEBUS}/paired-devices"))
    connected = _rows(await client.get(f"{EEBUS}/connected-devices")) if paired else []
    identity = await client.get(f"{EEBUS}/identity")
    identity = identity if isinstance(identity, dict) else next(iter(_rows(identity)), {})
    return {
        "own_ski": identity.get("ski"),
        "paired": _device(paired[0]) if paired else None,
        "connected": bool(paired) and any(row.get("ship_id") == paired[0].get("ship_id") for row in connected),
    }


@_command("eebus/devices")
async def eebus_devices(hass: HomeAssistant, coordinator: ElliCoordinator, msg: dict[str, Any]) -> dict[str, Any]:
    """The energy managers the wallbox finds in the network."""
    found = _rows(await coordinator.client.get(f"{EEBUS}/devices", SLOW_TIMEOUT))
    coordinator.eebus_found = {str(row["ski"]): row for row in found if row.get("ski")}
    return {"devices": [_device(row) for row in coordinator.eebus_found.values()]}


@_command("eebus/pair", {vol.Required("ski"): str})
async def eebus_pair(hass: HomeAssistant, coordinator: ElliCoordinator, msg: dict[str, Any]) -> dict[str, Any]:
    if not (device := coordinator.eebus_found.get(msg["ski"])):
        raise CommandError("not_found")
    # The wallbox wants the whole device back, as it was found.
    return await _async_pairing(coordinator, "put", "pair", device, lambda skis: msg["ski"] in skis)


@_command("eebus/unpair")
async def eebus_unpair(hass: HomeAssistant, coordinator: ElliCoordinator, msg: dict[str, Any]) -> dict[str, Any]:
    return await _async_pairing(coordinator, "post", "unpair-all", None, lambda skis: not skis)


async def _async_pairing(
    coordinator: ElliCoordinator, method: str, command: str, body: dict | None, done: Callable[[list], bool]
) -> dict[str, Any]:
    """Send a pairing command. Without an answer, the list of paired devices tells whether it worked."""
    try:
        await getattr(coordinator.client, method)(f"{EEBUS}/{command}", body, SLOW_TIMEOUT)
    except ElliConnectionError:
        if not done([row.get("ski") for row in _rows(await coordinator.client.get(f"{EEBUS}/paired-devices"))]):
            raise
    await coordinator.async_request_refresh()
    return {}


# ---------- charging values ----------
@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/link",
    vol.Required("entry_id"): str,
    **{vol.Optional(key, default=None): vol.Any(str, None) for key in LINKED},
})
@websocket_api.require_admin
@websocket_api.async_response
async def link(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Link entities of other integrations to a wallbox, or none. The wallbox itself is not asked."""
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    if not entry or entry.domain != DOMAIN:
        connection.send_error(msg["id"], "not_found", "Unknown wallbox")
        return
    chosen = {key: msg[key] for key in LINKED if msg[key]}
    registry, errors = er.async_get(hass), {}
    for key, entity_id in chosen.items():
        state, known = hass.states.get(entity_id), registry.async_get(entity_id)
        if entity_id.split(".")[0] not in LINKED[key][0] or not (state or known):
            errors[key] = "no_sensor"
        # One that was just enabled has no state yet.
        elif not fits(key, state.attributes.get("unit_of_measurement") if state else known.unit_of_measurement):
            errors[key] = "wrong_unit"
    if not errors:
        kept = {key: value for key, value in entry.options.items() if key not in LINKED}
        hass.config_entries.async_update_entry(entry, options={**kept, **chosen})
        await async_update_panel(hass)  # an entry whose setup failed has no update listener
    connection.send_result(msg["id"], {"errors": errors})


@callback
def async_register(hass: HomeAssistant) -> None:
    for command in (wifi_scan, wifi_connect, eebus_status, eebus_devices, eebus_pair, eebus_unpair, link):
        websocket_api.async_register_command(hass, command)

"""What the "Wallbox" page needs to set up a wallbox, as WebSocket commands for admins: Wi-Fi, LAN, mobile
network, hotspot, card authorization, load management, password, energy manager, the entities with its charging values, the charging log and notifications.

The requests to the wallbox are the ones the wallbox's own web interface sends (read from its script, firmware 3.9.0), except for the
card authorization (see there). They use the running connection, so they cost no login.
"""
from __future__ import annotations

import asyncio
import re
from collections.abc import Awaitable, Callable
from ipaddress import IPv4Address, IPv4Network
from math import sqrt
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .api import ElliAuthError, ElliConnectionError, ElliError
from .const import CONF_HOST, CONF_NOTIFY, CONF_PASSWORD, DOMAIN, LINKED, fits, load_management
from .coordinator import ElliCoordinator, _ip_settings
from .names import async_adopt_name
from .panel import async_update_panel
from .watch import KINDS, BoxWatch, get_watch

SLOW_TIMEOUT = 30  # seconds, for searching and pairing
WIFI_WAIT = 60  # seconds the wallbox gets to appear in the new network
WIFI_CHECK = 5  # seconds between two looks

CELLULAR_WAIT = 45  # seconds, as the web interface gives it
COILS_WAIT = 10
PASSWORD_WAIT = 5

WIFI = "/interfaces/wifi/client"
LAN = "/interfaces/ethernet/profile"
CELLULAR = "/interfaces/cellular"
HOTSPOT = "/interfaces/wifi/ap/installer"
AUTHORIZATION = "/charging-authorization"
COILS = "/evse-settings/ct-coil-custom-settings"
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


IP_SCHEMA = {
    vol.Required("ipv4_mode"): vol.In(["dhcp", "static"]),
    vol.Optional("ipv4_setting", default=dict): {vol.In(IP_FIELDS): str},
    vol.Optional("check", default=False): bool,
}


def _ip_profile(
    hass: HomeAssistant, coordinator: ElliCoordinator, msg: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, str]]:
    """The IP settings as the wallbox wants them, and errors."""
    profile: dict[str, Any] = {"ipv4_mode": msg["ipv4_mode"]}
    if msg["ipv4_mode"] == "dhcp":
        return profile, {}
    profile["ipv4_setting"], errors = _check_static(msg["ipv4_setting"])
    if "ip_address" not in errors and any(
        other.data.get(CONF_HOST) == profile["ipv4_setting"]["ip_address"]
        for other in hass.config_entries.async_entries(DOMAIN)
        if other.entry_id != coordinator.entry.entry_id
    ):
        errors["ip_address"] = "address_in_use"
    return profile, errors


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
        **IP_SCHEMA,
    },
)
async def wifi_connect(hass: HomeAssistant, coordinator: ElliCoordinator, msg: dict[str, Any]) -> dict[str, Any]:
    """Check the input, and unless only that was asked for, connect the wallbox to the network."""
    errors: dict[str, str] = {}
    if not 0 < len(msg["ssid"].encode()) <= 32:
        errors["ssid"] = "invalid_ssid"
    if not 8 <= len(msg["password"]) <= 64:
        errors["password"] = "invalid_password"
    ip, wrong = _ip_profile(hass, coordinator, msg)
    errors.update(wrong)
    profile = {"SSID": msg["ssid"], "connected": True, "password": msg["password"], **ip}
    if errors or msg["check"]:
        return {"errors": errors}
    if coordinator.network_busy:
        raise CommandError("busy")
    coordinator.network_busy = True
    try:
        return await _async_connect(hass, coordinator, profile)
    finally:
        coordinator.network_busy = False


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


# ---------- LAN ----------
@_command("lan/connect", IP_SCHEMA)
async def lan_connect(hass: HomeAssistant, coordinator: ElliCoordinator, msg: dict[str, Any]) -> dict[str, Any]:
    """Check the input, and unless only that was asked for, give the wallbox these IP settings for its cable."""
    if not (coordinator.data.get("ethernet") or {}).get("enabled"):
        raise CommandError("no_cable")
    profile, errors = _ip_profile(hass, coordinator, msg)
    if errors or msg["check"]:
        return {"errors": errors}
    if coordinator.network_busy:
        raise CommandError("busy")
    coordinator.network_busy = True
    try:
        return await _async_lan(hass, coordinator, profile)
    finally:
        coordinator.network_busy = False


async def _async_lan(hass: HomeAssistant, coordinator: ElliCoordinator, profile: dict[str, Any]) -> dict[str, Any]:
    """Send the IP settings and watch where the wallbox turns up."""
    client, host = coordinator.client, coordinator.entry.data[CONF_HOST]
    serial = coordinator.data["sysinfo"].get("commboard_serial_number")
    target = profile.get("ipv4_setting", {}).get("ip_address")
    # Reached over Wi-Fi or through a name, the address in Home Assistant stays as it is.
    lan, wifi = ((coordinator.data.get(name) or {}).get("ip_address") for name in ("ethernet_profile", "wifi_profile"))
    by_lan = host == lan if lan else bool(_address(host)) and host != wifi
    try:
        await client.put(LAN, profile, SLOW_TIMEOUT)
    except ElliConnectionError:
        pass  # it may already have left the old address while answering

    same, before = 0, None
    end = hass.loop.time() + WIFI_WAIT
    while hass.loop.time() < end:
        await asyncio.sleep(WIFI_CHECK)
        if by_lan and target and target != host:  # an answer at the old address only means that it has not switched yet
            if await client.async_answers_at(target, serial):
                _move_to(hass, coordinator, target)
                return {"outcome": "moved", "host": target}
            continue
        try:
            now = _ip_settings(await client.get(LAN))
        except ElliError:
            same = 0
            continue
        address = now.get("ip_address")
        if now.get("ipv4_mode") != profile["ipv4_mode"] or not address or (target and address != target):
            same = 0
            continue
        # The router may hand out another address a moment later, so it has to stay the same for two looks.
        same, before = (same + 1 if address == before else 1), address
        if same < 2:
            continue
        if by_lan and address != host:
            if not await client.async_answers_at(address, serial):
                continue
            _move_to(hass, coordinator, address)
            return {"outcome": "moved", "host": address}
        await coordinator.async_refresh()  # at once: a requested one may wait 10 s
        return {"outcome": "connected"}
    await coordinator.async_refresh()
    return {"outcome": "unconfirmed", "host": host}


# ---------- mobile network and hotspot ----------
async def _async_until(
    hass: HomeAssistant, coordinator: ElliCoordinator, seconds: float, path: str, wanted: dict[str, Any]
) -> bool:
    """Wait until the wallbox reports these values."""
    end = hass.loop.time() + seconds
    while True:
        try:
            now = await coordinator.client.get(path)
        except ElliAuthError:
            raise
        except ElliError:
            now = None
        if isinstance(now, dict) and all(now.get(name) == value for name, value in wanted.items()):
            return True
        if hass.loop.time() >= end:
            return False
        await asyncio.sleep(WIFI_CHECK)


@_command("cellular", {vol.Required("enabled"): bool})
async def cellular(hass: HomeAssistant, coordinator: ElliCoordinator, msg: dict[str, Any]) -> dict[str, Any]:
    """Switch the mobile network on or off."""
    wanted = {"enabled": msg["enabled"]}
    try:
        await coordinator.client.put(CELLULAR, wanted, SLOW_TIMEOUT)
    except ElliConnectionError:
        pass  # the look below tells
    except ElliError as err:
        raise CommandError("cellular_refused") from err
    done = await _async_until(hass, coordinator, CELLULAR_WAIT, CELLULAR, wanted)
    await coordinator.async_refresh()
    return {"outcome": "done" if done else "pending"}


@_command("hotspot/close")
async def hotspot_close(hass: HomeAssistant, coordinator: ElliCoordinator, msg: dict[str, Any]) -> dict[str, Any]:
    """Close the hotspot for the installation. The web interface has no way to open it again either."""
    lan, wifi = coordinator.data.get("ethernet") or {}, coordinator.data.get("wifi") or {}
    if not lan.get("enabled") and not wifi.get("connected_profile_SSID"):
        raise CommandError("only_way")  # nobody could reach the wallbox any more
    wanted = {"enabled": False}
    try:
        await coordinator.client.put(HOTSPOT, wanted, SLOW_TIMEOUT)
    except ElliConnectionError:
        pass
    done = await _async_until(hass, coordinator, COILS_WAIT, HOTSPOT, wanted)
    await coordinator.async_refresh()
    return {"outcome": "done" if done else "pending"}


# ---------- card authorization (RFID) ----------
@_command("authorization", {vol.Required("enabled"): bool})
async def authorization(hass: HomeAssistant, coordinator: ElliCoordinator, msg: dict[str, Any]) -> dict[str, Any]:
    """Have the wallbox charge only after a known card, or without one.

    Its web interface has texts for this but no request. The wallbox answers {"enabled": false} to a GET; the PUT is taken
    from its other settings with that field. So only what it reports afterwards counts, not that it took the request.
    What it said is kept for the page and the diagnostics.
    """
    wanted, refused = {"enabled": msg["enabled"]}, False
    try:
        await coordinator.client.put(AUTHORIZATION, wanted)
    except ElliConnectionError:
        pass  # the look below tells
    except ElliError:
        if not coordinator.client.last_reply:  # not even sent
            raise
        refused = True
    reply = coordinator.client.last_reply or {"status": None, "answer": None}
    code = str(reply["answer"].get("code")) if isinstance(reply["answer"], dict) else ""  # its web interface expects "029"
    tried = coordinator.authorization_try = {
        "at": dt_util.utcnow().isoformat(), "wanted": msg["enabled"], "outcome": "refused", **reply,
        "code": int(code) if re.fullmatch(r"[0-9]{1,4}", code) else None,
    }
    if not refused:
        done = await _async_until(hass, coordinator, COILS_WAIT, AUTHORIZATION, wanted)
        tried["outcome"] = "done" if done else "pending"
        await coordinator.async_refresh()
    return {key: tried[key] for key in ("outcome", "status", "code")}


# ---------- load management ----------
def _check_coils(ratio: int, rated: int, limit: float | None) -> dict[str, str]:
    """The limits of the web interface. Wrong values would make the overload protection useless."""
    errors = {}
    if not 500 <= ratio <= 10000:
        errors["turns_ratio"] = "invalid_ratio"
    if not 30 <= rated <= 200:
        errors["max_current"] = "invalid_rated"
    elif limit and rated < limit:
        errors["max_current"] = "rated_too_low"
    if not errors and rated * sqrt(2) / ratio > 0.1:  # A, what the input of the wallbox takes
        errors["turns_ratio"] = "ratio_too_low"
    return errors


@_command("coils", {
    vol.Required("turns_ratio"): int, vol.Required("max_current"): int, vol.Optional("check", default=False): bool,
})
async def coils(hass: HomeAssistant, coordinator: ElliCoordinator, msg: dict[str, Any]) -> dict[str, Any]:
    """Check the values of measuring coils of your own, and unless only that was asked for, save them in the wallbox."""
    setting = load_management(coordinator.data.get("dip"), coordinator.data.get("coils")) or {}
    if setting.get("state") != "custom":
        raise CommandError("not_custom")
    values = {"turns_ratio": msg["turns_ratio"], "max_current": msg["max_current"]}
    errors = _check_coils(values["turns_ratio"], values["max_current"], setting.get("building_limit"))
    if errors or msg["check"]:
        return {"errors": errors}
    try:
        await coordinator.client.put(COILS, values, SLOW_TIMEOUT)
    except ElliConnectionError:
        pass
    done = await _async_until(hass, coordinator, COILS_WAIT, COILS, values)
    await coordinator.async_refresh()
    return {"outcome": "done" if done else "unconfirmed"}


# ---------- password ----------
@_command("password", {vol.Required("new_password"): str})
async def password(hass: HomeAssistant, coordinator: ElliCoordinator, msg: dict[str, Any]) -> dict[str, Any]:
    """Change the password of the wallbox, and the one Home Assistant uses with it."""
    new, client, entry = msg["new_password"], coordinator.client, coordinator.entry
    if not 8 <= len(new) <= 254:
        return {"errors": {"new_password": "short_password"}}
    if new == entry.data[CONF_PASSWORD]:
        return {"errors": {"new_password": "same_password"}}
    try:
        await client.async_change_password(new)
    except ElliConnectionError as err:
        # It may have been changed nevertheless. One login tells, a wrong one would cost one of five attempts.
        await asyncio.sleep(PASSWORD_WAIT)
        try:
            if not await client.async_password_is(new):
                raise CommandError("refused") from err
        except ElliConnectionError as again:
            raise CommandError("password_unsure") from again
    hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_PASSWORD: new})
    return {"outcome": "done"}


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
        for box in hass.config_entries.async_entries(DOMAIN):  # the others too: this may have ended a double link
            async_adopt_name(hass, box)
        await async_update_panel(hass)  # an entry whose setup failed has no update listener
    connection.send_result(msg["id"], {"errors": errors})


# ---------- charging log and notifications ----------
def _watch_command(name: str, fields: dict[Any, Any] | None = None, admin: bool = True) -> Callable:
    """A command that also works while the wallbox is offline."""
    def wrap(handler: Callable[[HomeAssistant, BoxWatch, dict[str, Any]], Awaitable[dict[str, Any]]]) -> Callable:
        @websocket_api.websocket_command(
            {vol.Required("type"): f"{DOMAIN}/{name}", vol.Required("entry_id"): str, **(fields or {})}
        )
        @websocket_api.async_response
        async def run(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
            if (watch := get_watch(hass, msg["entry_id"])) is None:
                connection.send_error(msg["id"], "not_found", "Unknown wallbox")
                return
            connection.send_result(msg["id"], await handler(hass, watch, msg))
        return websocket_api.require_admin(run) if admin else run
    return wrap


@_watch_command("log", admin=False)
async def log(hass: HomeAssistant, watch: BoxWatch, msg: dict[str, Any]) -> dict[str, Any]:
    """The charging sessions, the oldest first, and the one going on."""
    return {**{key: watch.data[key] for key in ("sessions", "open", "price")}, "currency": hass.config.currency}


@_watch_command("log/price", {vol.Required("price"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(0, 100)))})
async def log_price(hass: HomeAssistant, watch: BoxWatch, msg: dict[str, Any]) -> dict[str, Any]:
    """Set the price per kWh, or none."""
    watch.set_price(msg["price"])
    return {}


@_watch_command("log/delete", {vol.Required("start"): int})
async def log_delete(hass: HomeAssistant, watch: BoxWatch, msg: dict[str, Any]) -> dict[str, Any]:
    """Delete one session."""
    return {"deleted": watch.delete(msg["start"])}


@_watch_command("notify")
async def notify(hass: HomeAssistant, watch: BoxWatch, msg: dict[str, Any]) -> dict[str, Any]:
    """What the user wants to hear, and the devices to choose from."""
    chosen = watch.entry.options.get(CONF_NOTIFY) or {}
    own = {"send_message", "persistent_notification"}  # not a device
    return {
        **{kind: bool(chosen.get(kind)) for kind in KINDS}, "to": chosen.get("to") or "",
        "devices": sorted(name for name in hass.services.async_services_for_domain("notify") if name not in own),
    }


NOTIFY_TO = {vol.Required("to"): str}


@_watch_command("notify/save", {**{vol.Required(kind): bool for kind in KINDS}, **NOTIFY_TO})
async def notify_save(hass: HomeAssistant, watch: BoxWatch, msg: dict[str, Any]) -> dict[str, Any]:
    """Save the choice."""
    chosen = {name: msg[name] for name in (*KINDS, "to")}
    hass.config_entries.async_update_entry(watch.entry, options={**watch.entry.options, CONF_NOTIFY: chosen})
    return {}


@_watch_command("notify/test", NOTIFY_TO)
async def notify_test(hass: HomeAssistant, watch: BoxWatch, msg: dict[str, Any]) -> dict[str, Any]:
    """Send one to try it."""
    return {"sent": await watch.async_send("test", msg["to"])}


@callback
def async_register(hass: HomeAssistant) -> None:
    for command in (
        wifi_scan, wifi_connect, lan_connect, cellular, hotspot_close, authorization, coils,
        eebus_status, eebus_devices, eebus_pair, eebus_unpair, link,
        password, log, log_price, log_delete, notify, notify_save, notify_test,
    ):
        websocket_api.async_register_command(hass, command)

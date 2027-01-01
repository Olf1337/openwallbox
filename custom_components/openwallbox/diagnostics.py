"""Diagnostics download (Settings → Devices & services → OpenWallbox → ⋮ → Download diagnostics).

Holds the wallbox's raw answers of the last poll, so problems with other firmware versions can be looked at. It also reads
the endpoint for the charging authorization (RFID). It changes nothing and never logs in, so it costs no login attempt. The answers may hold fields nobody has seen yet, therefore
personal data is removed by pattern (field names and address formats), not only by a list of known fields.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from homeassistant.components.diagnostics import REDACTED
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_CT_COILS, CONF_EVCC_NAME, CONF_HOST, CONF_NAME, CONF_PASSWORD, DOMAIN, LINKED, decode_max_current
from .diary import for_diagnostics
from .manager import get_manager
from .watch import get_watch

# A field is personal when its name contains one of these ...
_PARTS = (
    "passw", "passphrase", "secret", "token", "ssid", "serial", "address", "gateway", "certificate", "fingerprint",
    "iccid", "imsi", "imei", "msisdn", "phone", "mail", "hostname", "username", "uuid", "credential",
)
# ... or one of these as a whole word ("ip" must not hit "description").
_WORDS = {
    "ip", "ipv4", "ipv6", "mac", "key", "pin", "puk", "psk", "pwd", "ski", "ship", "sn", "dns", "apn", "user", "host",
    "name", "cert", "url",
}
_WORD = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+\d*|\d+")
_ADDRESS = re.compile(
    r"(?<![\w.])\d{1,3}(?:\.\d{1,3}){3}(?![\w.]*\w)"  # IPv4
    r"|(?<![\w:])[0-9a-f]{2}(?:[:-][0-9a-f]{2}){5,}(?![\w:])"  # MAC
    r"|(?<![\w:])(?:[0-9a-f]{0,4}:){3,}[0-9a-f]{0,4}|(?<![\w:])[0-9a-f]{1,4}::[0-9a-f:]*",  # IPv6
    re.IGNORECASE,
)


def _is_personal(key: str) -> bool:
    low = key.lower()
    if low == "ipv4_mode":  # dhcp or static, no address
        return False
    return any(part in low for part in _PARTS) or any(w.lower() in _WORDS for w in _WORD.findall(key))


def _clean(value: Any, known: list[str], addresses: bool = True) -> Any:
    """Remove personal data. Empty values and true/false stay: whether something is set helps, what it is does not."""
    if isinstance(value, Mapping):
        return {
            key: REDACTED
            if _is_personal(str(key)) and item not in (None, "", [], {}) and not isinstance(item, bool)
            else _clean(item, known, addresses)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [_clean(item, known, addresses) for item in value]
    if isinstance(value, str):
        for text in known:
            value = value.replace(text, REDACTED)
        return _ADDRESS.sub(REDACTED, value) if addresses else value
    return value


# RFID: nobody has documented this endpoint. Firmware 3.9.0 answers {"enabled": false} and has nothing about cards below it;
# another firmware may tell more.
_AUTH = "/charging-authorization"


def _shape(value: Any) -> Any:
    """What an unknown answer looks like, without its texts and long numbers: they could be the ID of a card."""
    if isinstance(value, Mapping):
        return {re.sub(r"[0-9A-Fa-f:]{8,}", "<id>", str(key)): _shape(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_shape(item) for item in value[:3]]
    if value is None or isinstance(value, bool) or (isinstance(value, (int, float)) and abs(value) < 1000):
        return value
    if isinstance(value, str) and re.fullmatch(r"(?=.*[g-zG-Z])([a-z][A-Za-z_-]{1,23}|[A-Z_]{2,24})", value):  # a word such as "disabled", no ID
        return value
    return f"<{type(value).__name__}>"


def _linked(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    """What the linked entities report, without their entity IDs."""
    linked = {}
    for key in LINKED:
        if not (entity_id := entry.options.get(key)):
            linked[key] = None
        elif (state := hass.states.get(entity_id)) is None:
            linked[key] = "missing"
        elif key == "vehicle":  # may be a name
            linked[key] = {"state": state.state if state.state in ("unavailable", "unknown", "null") else REDACTED}
        else:
            linked[key] = {"state": state.state, "unit": state.attributes.get("unit_of_measurement")}
    return linked


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    """Everything about one wallbox. Also works while it is offline or its setup failed."""
    coordinator = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    data = (coordinator.data if coordinator else None) or {}
    info = data.get("sysinfo") or {}
    known = [
        entry.data.get(CONF_HOST), entry.data.get(CONF_PASSWORD), entry.data.get(CONF_NAME), entry.title, entry.data.get(CONF_EVCC_NAME),
        entry.unique_id, *(v for k, v in info.items() if _is_personal(str(k))),
    ]
    # Longest first, so a short name does not cut a longer one apart; very short ones would hit ordinary text.
    known = sorted({k for k in known if isinstance(k, str) and len(k) > 3}, key=len, reverse=True)
    row = decode_max_current(data.get("dip"))
    result = {
        "entry": {"state": entry.state.value, "reason": entry.reason, "version": entry.version},
        "linked_sensors": _linked(hass, entry),
        "ct_coils": entry.options.get(CONF_CT_COILS),
        "poll": None,
        "max_current": dict(zip(("phase_3", "phase_1", "installation"), row, strict=True)) if row else None,
        "answers": {k: v for k, v in data.items() if k != "software"},
    }
    if coordinator:
        result["poll"] = {
            "interval_seconds": coordinator.update_interval.total_seconds() if coordinator.update_interval else None,
            "last_success": coordinator.last_success.isoformat() if coordinator.last_success else None,
            "last_update_success": coordinator.last_update_success,
            "last_error": str(coordinator.last_exception) if coordinator.last_exception else None,
            "login_rejected": coordinator.client.login_rejected,
            "failed_endpoints": coordinator.failed,
        }
        if coordinator.last_update_success:
            probe = await coordinator.client.async_probe(_AUTH)
            result["probes"] = [{**probe, "answer": _shape(probe.get("answer"))}]
        result["languages"] = coordinator.languages
        result["temperature_units"] = coordinator.temp_units
    result = _clean(result, known)
    if watch := get_watch(hass, entry.entry_id):  # knows by itself what is personal, and holds version numbers, too
        result["diary"] = for_diagnostics(watch.data["diary"])
        result["auto_restart"] = watch.auto_restart
        result["close_hotspot"] = watch.close_hotspot
        result["plan"] = watch.data["plan"]
        result["tariff_slots"] = len(watch.tariff.slots)
        result["own_manager"] = manager.details() if (manager := get_manager(hass, entry.entry_id)) else None
    # Version numbers with four parts look like addresses; they are what matters here.
    result["answers"]["software"] = _clean(data.get("software"), known, addresses=False)
    return result

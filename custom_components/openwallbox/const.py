"""Constants and helpers for the Elli / VW ID. Charger Connect (local) integration."""
from __future__ import annotations

DOMAIN = "openwallbox"
PANEL_PATH = "openwallbox"  # address of the page
MANUFACTURER = "Elli / VW (EVBox G5)"
MODEL = "ID. Charger Connect (Gen 1)"

DEFAULT_SCAN_INTERVAL = 60  # seconds
REQUEST_TIMEOUT = 10        # seconds

CONF_HOST = "host"
CONF_PASSWORD = "password"
CONF_NAME = "name"
CONF_EVCC_NAME = "evcc_name"  # the name last taken over from EVCC
DEFAULT_NAME = "Wallbox"

# Options: entities of other integrations (e.g. EVCC) shown on the page, because the wallbox itself has no local endpoint
# for live charging values. For each: the domains and units it may have. () means it must not have a unit.
# The page (openwallbox-panel.js, KINDS) has the same list.
LINKED = {
    "charge_power": (("sensor",), ("W", "kW", "MW")),
    "vehicle_soc": (("sensor",), ("%",)),
    "session_energy": (("sensor",), ("Wh", "kWh", "MWh")),
    "total_energy": (("sensor",), ("Wh", "kWh", "MWh")),
    "charge_current": (("sensor",), ("A",)),
    "current_l1": (("sensor",), ("A",)),
    "current_l2": (("sensor",), ("A",)),
    "current_l3": (("sensor",), ("A",)),
    "active_phases": (("sensor",), ()),
    "vehicle": (("select", "input_select", "sensor"), ()),
    "vehicle_connected": (("binary_sensor",), ()),
    "charge_mode": (("select", "input_select"), ()),
}

# Option: measuring coils (CT) are connected. Without them the wallbox still reports currents, but always the same idle
# values. True shows the phases, False removes their sensors. Missing (set up before 0.4.0): the page hides the phases,
# the sensors stay until the user decides.
CONF_NOTIFY = "notify"  # options: done, offline, dip, hems, and to: the notify service, or empty for Home Assistant itself
CONF_CT_COILS = "ct_coils"
CONF_AUTO_RESTART = "auto_restart"  # options: the power sensor of which the user said it is a meter of its own
CONF_TARIFF = "tariff"  # options: the sensor with the coming electricity prices, or "tibber"
CONF_CLOSE_HOTSPOT = "close_hotspot"  # options: switch the setup hotspot off by itself after a restart of the wallbox
PHASE_SENSORS = ("ct_l1", "ct_l2", "ct_l3")

HOTSPOT = "/interfaces/wifi/ap/installer"

# Events for automations (device_trigger.py), with device_id, entry_id, type and, if a value changed, old and new.
EVENT = f"{DOMAIN}_event"
HAPPENINGS = ("offline", "online", "restarted", "firmware", "address")

# Sprach-/Einheiten-Klartext (API liefert nur code/unit)
LANG_NAMES = {
    "en": "English", "es": "Español", "fr": "Français", "de": "Deutsch",
    "it": "Italiano", "nl": "Nederlands", "pt": "Português", "pl": "Polski",
}
UNIT_NAMES = {"C": "°C", "F": "°F"}

# DIP-Schalter Gruppe B -> (max 3-phasig, max 1-phasig, Anlagen-Max).
# Schlüssel = n1..n5 als Bitfolge "00000". An der echten Box verifiziert (2026-12-25).
DIP_B = {
    "00000": ("16 A", "32 A", "0 A"),
    "10000": ("6 A", "6 A", "6 A"),
    "01000": ("7 A", "7 A", "8 A"),
    "11000": ("8 A", "8 A", "10 A"),
    "00100": ("9 A", "9 A", "13 A"),
    "10100": ("10 A", "10 A", "16 A"),
    "01100": ("11 A", "11 A", "20 A"),
    "11100": ("12 A", "12 A", "25 A"),
    "00010": ("13 A", "13 A", "28 A"),
    "10010": ("14 A", "14 A", "32 A"),
    "01010": ("15 A", "15 A", "35 A"),
    "11010": ("INVALID", "INVALID", "40 A"),
    "00110": ("INVALID", "17 A", "50 A"),
    "10110": ("INVALID", "18 A", "60 A"),
    "01110": ("INVALID", "19 A", "63 A"),
    "11110": ("INVALID", "20 A", "80 A"),
    "00001": ("INVALID", "21 A", "100 A"),
    "10001": ("INVALID", "22 A", "120 A"),
    "01001": ("INVALID", "23 A", "140 A"),
    "11001": ("INVALID", "24 A", "150 A"),
    "00101": ("INVALID", "25 A", "160 A"),
    "10101": ("INVALID", "26 A", "180 A"),
    "01101": ("INVALID", "27 A", "200 A"),
    "11101": ("INVALID", "28 A", "INVALID"),
    "00011": ("INVALID", "29 A", "INVALID"),
    "10011": ("INVALID", "30 A", "INVALID"),
    "01011": ("INVALID", "31 A", "INVALID"),
}

# DIP switches group A, n1..n4 -> measuring coil: (model, turns ratio, rated current in A). None: values of your own, set in
# the wallbox. From the tables of the wallbox's web interface, like group B. n5 is the ground monitoring.
DIP_A = {
    "0000": ("", None, None),
    "1000": None,
    "0100": ("Nidec C-CT-10", 3000, 60),
    "1100": ("Nidec C-CT-16", 3000, 100),
    "0010": ("Nidec C-CT-24", 3000, 200),
    "1010": ("LEM TT 50-SD", 3000, 50),
    "0110": ("LEM TT 100-SD", 3000, 100),
    "1110": ("VAC E4623-X002", 2500, 40),
    "0001": ("VAC E4624-X002", 2500, 60),
    "1001": ("VAC E4626-X002", 2500, 100),
}


def fits(key: str, unit: str | None) -> bool:
    """Whether an entity with this unit can be linked as this value. One without a unit gets the benefit of the doubt."""
    return not unit or unit in LINKED[key][1]


def _dip_bits(group: dict | None) -> str:
    """Build the 'n1..n5' bit string from a DIP group (keys n1..n5 or 1..5)."""
    if not isinstance(group, dict):
        return ""
    bits = ""
    for k in range(1, 6):
        val = group.get(f"n{k}")
        if val is None:
            val = group.get(str(k))
        bits += "1" if val else "0"
    return bits


def decode_max_current(dip: dict | None) -> tuple | None:
    """Return (phase3, phase1, facility) strings for DIP group B, or None."""
    if not isinstance(dip, dict):
        return None
    group_b = dip.get("GroupB") or dip.get("groupB") or dip.get("B")
    key = _dip_bits(group_b)
    return DIP_B.get(key)


def _group(dip: dict | None, name: str) -> dict | None:
    group = dip.get(f"Group{name}") if isinstance(dip, dict) else None
    return group if isinstance(group, dict) and all(f"n{k}" in group for k in range(1, 6)) else None


def hems_connected(paired: object, connected: object) -> bool | None:
    """Whether the paired energy manager is connected right now. None if there is none, or the wallbox did not say.

    Both lists hold whole devices. The wallbox answers {} instead of an empty list.
    """
    first = next((row for row in paired if isinstance(row, dict)), None) if isinstance(paired, list) else None
    if first is None or not isinstance(connected, (list, dict)):
        return None
    ids = {name: first[name] for name in ("ski", "ship_id") if first.get(name)}
    rows = [row for row in connected if isinstance(row, dict)] if isinstance(connected, list) else []
    return any(row.get(name) == value for row in rows for name, value in ids.items())


def load_management(dip: dict | None, custom: dict | None) -> dict | None:
    """Load management as set with the DIP switches: state, measuring coil and limit of the building."""
    group_a, group_b = _group(dip, "A"), _group(dip, "B")
    if not group_a or not group_b:
        return None
    a, b = _dip_bits(group_a), _dip_bits(group_b)
    found = {"dip_group_a": a, "dip_group_b": b}
    if a[:4] not in DIP_A or b not in DIP_B:
        return {"state": "invalid", **found}
    if coil := DIP_A[a[:4]]:
        model, ratio, rated = coil
        state = "active" if model else "off"
    else:
        custom = custom or {}
        state, model, ratio, rated = "custom", "", custom.get("turns_ratio"), custom.get("max_current")
    found |= {"coil_model": model, "turns_ratio": ratio, "rated_current": rated, "building_limit": parse_amp(DIP_B[b][2])}
    return {"state": state, **{name: value for name, value in found.items() if value not in (None, "")}}


def parse_amp(value) -> float | None:
    """'16 A' -> 16.0 ; 'INVALID'/None -> None ; 0.24 -> 0.24."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text or text.upper() == "INVALID":
        return None
    try:
        return float(text.split()[0].replace(",", "."))
    except (ValueError, IndexError):
        return None

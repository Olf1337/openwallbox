"""Sensors for the Elli Charger Connect integration."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, UnitOfElectricCurrent
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_CT_COILS, DOMAIN, PHASE_SENSORS, decode_max_current, load_management, parse_amp
from .coordinator import ElliCoordinator
from .entity import ElliEntity


def _wifi_state(d: dict):
    w = d.get("wifi") or {}
    if not w.get("enabled"):
        return "disabled"
    return w.get("connected_profile_SSID") or "disconnected"


def _eebus_name(d: dict):
    lst = d.get("eebus") or []
    if isinstance(lst, list) and lst:
        return lst[0].get("device_name") or lst[0].get("brand") or "paired"
    return "not_paired"


def _lan_state(d: dict):
    lan = d.get("ethernet") or {}
    # No answer or an unknown one stays unknown instead of claiming "off".
    return None if "enabled" not in lan else "enabled" if lan["enabled"] else "disabled"


def _fields(source: str, *names: str) -> Callable[[dict], dict]:
    """The named fields of one answer as attributes. Empty ones are left out."""
    def read(d: dict) -> dict:
        answer = d.get(source)
        if isinstance(answer, list):
            answer = answer[0] if answer else None
        if not isinstance(answer, dict):
            return {}
        return {name.lower(): answer[name] for name in names if answer.get(name) not in (None, "")}
    return read


def _wifi_details(d: dict) -> dict:
    return {
        **_fields("wifi", "hostname", "mac_address")(d),
        **_fields("wifi_profile", "ipv4_mode", "ip_address", "subnet_mask", "gateway", "dns_server")(d),
    }


def _lan_details(d: dict) -> dict:
    return {
        **_fields("ethernet", "hostname", "mac_address")(d),
        **_fields("ethernet_profile", "ipv4_mode", "ip_address", "subnet_mask", "gateway", "dns_server")(d),
    }


def _field(source: str, name: str) -> Callable[[dict], object]:
    """One field of one answer. An empty one counts as missing."""
    return lambda d: _fields(source, name)(d).get(name.lower())


def _ground_monitoring(d: dict):
    """DIP switch A5 on means off, as in the wallbox's own web interface."""
    dip = d.get("dip")
    group = dip.get("GroupA") if isinstance(dip, dict) else None
    if not isinstance(group, dict) or group.get("n5") is None:
        return None
    return "disabled" if group["n5"] else "enabled"


def _on_off(source: str):
    def value(d: dict):
        enabled = (d.get(source) or {}).get("enabled")
        return None if enabled is None else "enabled" if enabled else "disabled"
    return value


def _load_management(d: dict) -> dict:
    return load_management(d.get("dip"), d.get("coils")) or {}


def _cellular_details(d: dict) -> dict:
    """A modem that is off reports a signal of 0, which is no signal strength."""
    details = _fields("cellular", "apn", "RSSI")(d)
    if not (d.get("cellular") or {}).get("enabled"):
        details.pop("rssi", None)
    return details


def _max_current(d: dict, idx: int):
    row = decode_max_current(d.get("dip"))
    return parse_amp(row[idx]) if row else None


def _facility_current(d: dict):
    """0 A means that no limit is set for the building."""
    return _max_current(d, 2) or None


def _cellular_state(d: dict):
    c = d.get("cellular") or {}
    if c.get("status"):
        return c["status"]
    return "active" if c.get("enabled") else "disabled"


@dataclass(frozen=True, kw_only=True)
class ElliSensorDescription(SensorEntityDescription):
    """Sensor description with a value function over the coordinator data."""

    value_fn: Callable[[dict], object]
    details_fn: Callable[[dict], dict] | None = None
    # Appears with its first value: not every wallbox, firmware or connection has one.
    optional: bool = False


def _detail(key: str, icon: str, value_fn: Callable[[dict], object], **more) -> ElliSensorDescription:
    """A fact about the wallbox or its network."""
    return ElliSensorDescription(
        key=key, translation_key=key, icon=icon, entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=value_fn, optional=True, **more,
    )


SENSORS: tuple[ElliSensorDescription, ...] = (
    ElliSensorDescription(
        key="firmware", translation_key="firmware", icon="mdi:chip",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: (d.get("software") or {}).get("version"),
    ),
    ElliSensorDescription(
        key="wlan", translation_key="wlan", icon="mdi:wifi",
        value_fn=_wifi_state,
        details_fn=_wifi_details,
    ),
    ElliSensorDescription(
        key="lan", translation_key="lan", icon="mdi:ethernet",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_lan_state,
        details_fn=_lan_details,
    ),
    ElliSensorDescription(
        key="eebus", translation_key="eebus", icon="mdi:ev-station",
        value_fn=_eebus_name,
        details_fn=_fields("eebus", "brand", "model"),
    ),
    ElliSensorDescription(
        key="commboard_serial", translation_key="commboard_serial",
        icon="mdi:identifier", entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: (d.get("sysinfo") or {}).get("commboard_serial_number"),
    ),
    ElliSensorDescription(
        key="powerboard_serial", translation_key="powerboard_serial",
        icon="mdi:identifier", entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: (d.get("sysinfo") or {}).get("powerboard_serial_number"),
    ),
    ElliSensorDescription(
        key="max_current_3p", translation_key="max_current_3p",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: _max_current(d, 0),
    ),
    ElliSensorDescription(
        key="max_current_1p", translation_key="max_current_1p",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: _max_current(d, 1),
    ),
    ElliSensorDescription(
        key="ct_l1", translation_key="ct_l1",
        device_class=SensorDeviceClass.CURRENT, state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        value_fn=lambda d: parse_amp((d.get("ct") or {}).get("CT1")),
    ),
    ElliSensorDescription(
        key="ct_l2", translation_key="ct_l2",
        device_class=SensorDeviceClass.CURRENT, state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        value_fn=lambda d: parse_amp((d.get("ct") or {}).get("CT2")),
    ),
    ElliSensorDescription(
        key="ct_l3", translation_key="ct_l3",
        device_class=SensorDeviceClass.CURRENT, state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        value_fn=lambda d: parse_amp((d.get("ct") or {}).get("CT3")),
    ),
    ElliSensorDescription(
        key="cellular", translation_key="cellular", icon="mdi:signal",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_cellular_state,
        details_fn=_cellular_details,
    ),
    _detail("wifi_ip", "mdi:ip-network", _field("wifi_profile", "ip_address")),
    _detail("wifi_ip_mode", "mdi:ip-network-outline", _field("wifi_profile", "ipv4_mode")),
    _detail("wifi_subnet", "mdi:ip-network-outline", _field("wifi_profile", "subnet_mask")),
    _detail("wifi_gateway", "mdi:router-network", _field("wifi_profile", "gateway")),
    _detail("wifi_dns", "mdi:dns", _field("wifi_profile", "dns_server")),
    _detail("wifi_mac", "mdi:wifi-settings", _field("wifi", "mac_address")),
    _detail("lan_ip", "mdi:ip-network", _field("ethernet_profile", "ip_address")),
    _detail("lan_mac", "mdi:ethernet-cable", _field("ethernet", "mac_address")),
    _detail("hostname", "mdi:tag-text-outline", lambda d: _field("wifi", "hostname")(d) or _field("ethernet", "hostname")(d)),
    _detail("commboard_product", "mdi:barcode", _field("sysinfo", "commboard_product_number")),
    _detail("powerboard_product", "mdi:barcode", _field("sysinfo", "powerboard_product_number")),
    _detail("num_phases", "mdi:sine-wave", _field("phases", "num_phases")),
    _detail("ground_monitoring", "mdi:shield-check-outline", _ground_monitoring),
    _detail("hotspot", "mdi:access-point", _on_off("hotspot")),
    _detail(
        "eebus_connection", "mdi:lan-connect",
        lambda d: {True: "connected", False: "disconnected"}.get(d.get("eebus_connected")),
    ),
    _detail("authorization", "mdi:card-account-details-outline", _on_off("authorization")),
    _detail(
        "load_management", "mdi:scale-balance", lambda d: _load_management(d).get("state"),
        details_fn=lambda d: {name: value for name, value in _load_management(d).items() if name != "state"},
    ),
    _detail(
        "facility_current", "mdi:home-lightning-bolt-outline", _facility_current,
        device_class=SensorDeviceClass.CURRENT, native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: ElliCoordinator = hass.data[DOMAIN][entry.entry_id]
    phases = entry.options.get(CONF_CT_COILS) is not False
    waiting = [desc for desc in SENSORS if phases or desc.key not in PHASE_SENSORS]

    @callback
    def add_known() -> None:
        ready = [ElliSensor(coordinator, desc) for desc in waiting]
        ready = [sensor for sensor in ready if not sensor.entity_description.optional or sensor.native_value is not None]
        for sensor in ready:
            waiting.remove(sensor.entity_description)
        if ready:
            async_add_entities(ready)

    add_known()
    entry.async_on_unload(coordinator.async_add_listener(add_known))


class ElliSensor(ElliEntity, SensorEntity):
    """A single sensor value derived from the coordinator data."""

    entity_description: ElliSensorDescription
    # Details of a connection are for looking up, not for the history database.
    _unrecorded_attributes = frozenset({
        "hostname", "mac_address", "ipv4_mode", "ip_address", "subnet_mask", "gateway", "dns_server",
        "brand", "model", "apn", "rssi",
        "dip_group_a", "dip_group_b", "coil_model", "turns_ratio", "rated_current", "building_limit",
    })

    def __init__(self, coordinator: ElliCoordinator, description: ElliSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self):
        try:
            return self.entity_description.value_fn(self.coordinator.data or {})
        except (KeyError, TypeError, IndexError):
            return None

    @property
    def extra_state_attributes(self):
        if not (details := self.entity_description.details_fn):
            return None
        try:
            return details(self.coordinator.data or {})
        except (KeyError, TypeError, IndexError):
            return None

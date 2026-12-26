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
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_CT_COILS, DOMAIN, PHASE_SENSORS, decode_max_current, parse_amp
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


def _cellular_details(d: dict) -> dict:
    """A modem that is off reports a signal of 0, which is no signal strength."""
    details = _fields("cellular", "apn", "RSSI")(d)
    if not (d.get("cellular") or {}).get("enabled"):
        details.pop("rssi", None)
    return details


def _max_current(d: dict, idx: int):
    row = decode_max_current(d.get("dip"))
    return parse_amp(row[idx]) if row else None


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
        details_fn=_fields("ethernet", "hostname", "mac_address"),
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
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: ElliCoordinator = hass.data[DOMAIN][entry.entry_id]
    phases = entry.options.get(CONF_CT_COILS) is not False
    async_add_entities(
        ElliSensor(coordinator, desc) for desc in SENSORS if phases or desc.key not in PHASE_SENSORS
    )


class ElliSensor(ElliEntity, SensorEntity):
    """A single sensor value derived from the coordinator data."""

    entity_description: ElliSensorDescription
    # Details of a connection are for looking up, not for the history database.
    _unrecorded_attributes = frozenset({
        "hostname", "mac_address", "ipv4_mode", "ip_address", "subnet_mask", "gateway", "dns_server",
        "brand", "model", "apn", "rssi",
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

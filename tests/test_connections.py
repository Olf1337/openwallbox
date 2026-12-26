"""The connections of the wallbox: LAN sensor and details as attributes."""
import json
from pathlib import Path

import pytest
from homeassistant.helpers import entity_registry as er

from custom_components.openwallbox.const import DOMAIN
from custom_components.openwallbox.sensor import SENSORS, ElliSensor

from .conftest import BASE, RESPONSES, count
from .test_multiple import start

# Field names as a real wallbox (firmware 3.9.0) reports them, values made up.
WIFI = {
    "enabled": True, "connected_profile_SSID": "Musternetz", "connected_profile_UUID": "1-2-3",
    "hostname": "wallbox-1", "mac_address": "00:00:5e:00:53:01",
}
LAN = {"enabled": False, "hostname": "wallbox-1", "mac_address": "00:00:5e:00:53:02"}
CELLULAR = {"enabled": False, "status": "disabled", "RSSI": 0, "apn": ""}
EEBUS = [{"brand": "EVCC", "model": "HEMS", "device_name": "EVCC_HEMS_01", "ski": "abc", "ship_host": "evcc.local"}]


@pytest.fixture
def answer(hass, aioclient_mock, entry):
    """Start the wallbox with other answers for some endpoints."""
    async def run(**changed):
        paths = {
            "wifi": "/interfaces/wifi/client", "profiles": "/interfaces/wifi/client/profile", "lan": "/interfaces/ethernet",
            "cellular": "/interfaces/cellular", "eebus": "/eebus-settings/paired-devices", "eebus_now": "/eebus-settings/connected-devices",
            "lan_profile": "/interfaces/ethernet/profile", "sysinfo": "/sys-information",
            "dip": "/evse-settings/dip-switches", "phases": "/evse-settings/phases",
            "hotspot": "/interfaces/wifi/ap/installer", "rfid": "/charging-authorization",
        }
        answers = {**RESPONSES, **{paths[k]: v for k, v in changed.items()}}
        aioclient_mock.post(f"{BASE}/auth/login", json={"access_token": "a1", "refresh_token": "r1"})
        for path, body in answers.items():
            aioclient_mock.get(f"{BASE}{path}", json=body)
        await start(hass)
        found = {}
        for state in hass.states.async_all("sensor"):
            found[state.entity_id] = (state.state, {
                k: v for k, v in state.attributes.items() if k in ElliSensor._unrecorded_attributes
            })
        return found
    return run


def pick(found, part):
    return next(v for k, v in found.items() if part in k)


async def test_details_of_every_connection(answer):
    found = await answer(wifi=WIFI, lan=LAN, cellular=CELLULAR, eebus=EEBUS)
    assert pick(found, "wi_fi") == ("Musternetz", {"hostname": "wallbox-1", "mac_address": "00:00:5e:00:53:01"})
    assert pick(found, "_lan") == ("disabled", {"hostname": "wallbox-1", "mac_address": "00:00:5e:00:53:02"})
    assert pick(found, "cellular") == ("disabled", {})
    assert pick(found, "energy_manager") == ("EVCC_HEMS_01", {"brand": "EVCC", "model": "HEMS"})


async def test_ip_settings_of_the_connected_network(hass, answer):
    other = {"SSID": "Alt", "connected": False, "ipv4_mode": "static", "ipv4_setting": {"ip_address": "192.0.2.99"}}
    ip = {"ip_address": "192.0.2.10", "subnet_mask": "255.255.255.0", "gateway": "192.0.2.1", "dns_server": "192.0.2.1"}
    now = {"SSID": "Musternetz", "connected": True, "ipv4_mode": "dhcp", "ipv4_setting": ip, "password": "wlan-geheim"}
    found = await answer(wifi=WIFI, profiles=[other, now])
    assert pick(found, "wi_fi")[1] == {
        "hostname": "wallbox-1", "mac_address": "00:00:5e:00:53:01", "ipv4_mode": "dhcp", **ip,
    }
    coordinator = next(iter(hass.data[DOMAIN].values()))
    assert "wlan-geheim" not in str(coordinator.data)


async def test_enabled_lan_and_modem(answer):
    found = await answer(
        lan={**LAN, "enabled": True}, cellular={"enabled": True, "status": "connected", "RSSI": -71, "apn": "iot"}
    )
    assert pick(found, "_lan")[0] == "enabled"
    assert pick(found, "cellular") == ("connected", {"apn": "iot", "rssi": -71})


@pytest.mark.parametrize("strange", [None, [], "off", {}])
async def test_unexpected_answers_do_not_break_the_sensors(answer, strange):
    found = await answer(
        wifi=strange, profiles=strange, lan=strange, cellular=strange, eebus=strange, dip=strange, phases=strange,
    )
    assert pick(found, "_lan") == ("unknown", {})
    assert pick(found, "firmware")[0] == "1.2.3"


# ---------- details as sensors of their own ----------
IP = {"ip_address": "192.0.2.10", "subnet_mask": "255.255.255.0", "gateway": "192.0.2.1", "dns_server": "192.0.2.53"}
SYSINFO = {**RESPONSES["/sys-information"], "commboard_product_number": "690600000001", "powerboard_product_number": "690600000002"}
GROUP = {f"n{i}": False for i in range(1, 6)}


def details(hass) -> dict[str, str]:
    """State of every optional sensor by its key."""
    keys = {desc.key for desc in SENSORS if desc.optional}
    found = {e.unique_id.split("_", 1)[1]: e.entity_id for e in er.async_get(hass).entities.values() if e.domain == "sensor"}
    return {key: hass.states.get(found[key]).state for key in keys if key in found}


async def test_details_as_sensors(hass, answer):
    await answer(
        wifi=WIFI, profiles=[{"connected": True, "ipv4_mode": "dhcp", "ipv4_setting": IP, "password": "wlan-geheim"}],
        lan=LAN, sysinfo=SYSINFO, dip={"GroupA": GROUP, "GroupB": GROUP},
    )
    assert details(hass) == {
        "wifi_ip": "192.0.2.10", "wifi_ip_mode": "dhcp", "wifi_subnet": "255.255.255.0", "wifi_gateway": "192.0.2.1",
        "wifi_dns": "192.0.2.53", "wifi_mac": "00:00:5e:00:53:01", "lan_mac": "00:00:5e:00:53:02", "hostname": "wallbox-1",
        "commboard_product": "690600000001", "powerboard_product": "690600000002", "num_phases": "3",
        "ground_monitoring": "enabled", "authorization": "disabled", "load_management": "off",  # no LAN address without a cable, no building limit with 0 A
    }
    assert "wlan-geheim" not in str(hass.states.async_all())


@pytest.mark.parametrize(("now", "state"), [
    (EEBUS, "connected"), ([], "disconnected"), ({}, "disconnected"), ([{"ski": "other"}], "disconnected"), ([None, "x"], "disconnected"),
    (None, None),  # nobody knows, so there is no sensor
])
async def test_energy_manager_connected(hass, answer, now, state):
    await answer(eebus=EEBUS, eebus_now=now)
    assert details(hass).get("eebus_connection") == state


async def test_no_energy_manager_paired(hass, answer, aioclient_mock):
    await answer(eebus_now=EEBUS)
    assert "eebus_connection" not in details(hass)
    assert count(aioclient_mock, "/connected-devices") == 0


async def test_ground_monitoring_off_and_building_limit(hass, answer):
    await answer(dip={"GroupA": {**GROUP, "n5": True}, "GroupB": {**GROUP, "n1": True}})
    found = details(hass)
    assert found["ground_monitoring"] == "disabled" and found["facility_current"] == "6.0"


@pytest.mark.parametrize(("body", "state"), [({"enabled": False}, "disabled"), ({"enabled": True, "uid": "04A2B3C4"}, "enabled"), ({}, None)])
async def test_card_authorization(hass, answer, body, state):
    await answer(rfid=body)
    assert details(hass).get("authorization") == state
    assert "04A2B3C4" not in str(next(iter(hass.data[DOMAIN].values())).data)


async def test_load_management_and_hotspot(hass, answer):
    found = await answer(
        dip={"GroupA": {**GROUP, "n2": True}, "GroupB": {**GROUP, "n1": True, "n3": True}},
        hotspot={"enabled": True, "SSID": "Elli", "password": "hotspot-geheim"},
    )
    assert details(hass)["hotspot"] == "enabled" and "hotspot-geheim" not in str(next(iter(hass.data[DOMAIN].values())).data)
    assert pick(found, "load_management") == ("active", {
        "dip_group_a": "01000", "dip_group_b": "10100", "coil_model": "Nidec C-CT-10", "turns_ratio": 3000,
        "rated_current": 60, "building_limit": 16.0,
    })


async def test_lan_address_appears_when_the_cable_is_used(hass, aioclient_mock, answer):
    await answer(lan=LAN)
    assert "lan_ip" not in details(hass) and not count(aioclient_mock, "/interfaces/ethernet/profile")

    aioclient_mock.clear_requests()
    changed = {
        "/interfaces/ethernet": {**LAN, "enabled": True},
        "/interfaces/ethernet/profile": {"ipv4_mode": "static", "ipv4_setting": {**IP, "ip_address": "192.0.2.20"}},
    }
    for path, body in {**RESPONSES, **changed}.items():
        aioclient_mock.get(f"{BASE}{path}", json=body)
    coordinator = next(iter(hass.data[DOMAIN].values()))
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert details(hass)["lan_ip"] == "192.0.2.20"
    lan = next(s for s in hass.states.async_all("sensor") if s.entity_id.endswith("_lan"))
    assert lan.attributes["ip_address"] == "192.0.2.20" and lan.attributes["ipv4_mode"] == "static"

    before = len(hass.states.async_all())
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert len(hass.states.async_all()) == before


async def test_older_firmware_without_the_new_answers(hass, answer, caplog):
    await answer(phases=None, dip=None, rfid=None, sysinfo=RESPONSES["/sys-information"])
    assert details(hass) == {} and "Error" not in caplog.text


@pytest.mark.parametrize("language", ["de", "en"])
def test_every_sensor_has_a_name(language):
    root = Path(__file__).parents[1] / "custom_components/openwallbox"
    names = json.loads((root / f"translations/{language}.json").read_text())["entity"]["sensor"]
    assert {desc.translation_key for desc in SENSORS} == set(names)
    assert len({n["name"] for n in names.values()}) == len(names)

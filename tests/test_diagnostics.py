"""The diagnostics download: useful for support, without personal data."""
import json

import pytest
from homeassistant.components.diagnostics import REDACTED
from homeassistant.config_entries import ConfigEntryState
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.openwallbox.const import DOMAIN, LINKED
from custom_components.openwallbox.diagnostics import (
    _clean,
    _AUTH,
    _is_personal,
    _shape,
    async_get_config_entry_diagnostics,
)
from custom_components.openwallbox.watch import get_watch

from .conftest import BASE, HOST, RESPONSES, count

PERSONAL = {
    "/sys-information": {"commboard_serial_number": "COMM12345", "powerboard_serial_number": "POWER6789"},
    "/software": {"version": "1.14.2.7"},
    "/interfaces/wifi/client": {
        "enabled": True, "connected_profile_SSID": "FamilieMuster", "signal_strength": -61,
        "profiles": [{"SSID": "FamilieMuster", "password": "wlan-geheim", "hidden": False}],
        "macAddress": "00:1a:2b:3c:4d:5e", "ip": {"v4": "192.0.2.77"},
    },
    "/interfaces/wifi/client/profile": [{
        "SSID": "FamilieMuster", "connected": True, "password": "wlan-geheim", "ipv4_mode": "static",
        "ipv4_setting": {"ip_address": "192.0.2.77", "gateway": "192.0.2.1", "dns_server": "192.0.2.1"},
    }],
    "/interfaces/ethernet": {"static": "gw 192.0.2.1", "lease": "fe80::21a:2bff:fe3c:4d5e", "enabled": False},
    "/eebus-settings/paired-devices": [{"device_name": "Keller Max", "brand": "EVCC", "ski": "ab12cd34", "trusted": True}],
}
SECRETS = (
    HOST, "geheimes-pw", "COMM12345", "POWER6789", "FamilieMuster", "wlan-geheim", "00:1a:2b:3c:4d:5e", "192.0.2",
    "fe80", "Keller Max", "ab12cd34", "Garage Muster",
)


@pytest.fixture
def private_box(aioclient_mock):
    aioclient_mock.post(f"{BASE}/auth/login", json={"access_token": "a1", "refresh_token": "r1"})
    for path, body in {**RESPONSES, **PERSONAL}.items():
        if path == "/interfaces/cellular":
            aioclient_mock.get(f"{BASE}{path}", status=500)
        else:
            aioclient_mock.get(f"{BASE}{path}", json=body)
    return aioclient_mock


@pytest.fixture
def private_entry(hass):
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="COMM12345", title="Garage Muster",
        data={"host": HOST, "password": "geheimes-pw", "name": "Garage Muster"},
        options={"charge_power": "sensor.auto_von_max", "vehicle_soc": "sensor.gone"},
    )
    entry.add_to_hass(hass)
    return entry


async def test_download_without_personal_data(hass, hass_client, private_box, private_entry):
    """Through Home Assistant's own download, as the user gets it."""
    hass.states.async_set("sensor.auto_von_max", "10.9", {"unit_of_measurement": "kW"})
    assert await async_setup_component(hass, "diagnostics", {})
    await hass.config_entries.async_setup(private_entry.entry_id)
    await hass.async_block_till_done()
    before = len(private_box.mock_calls)
    client = await hass_client()
    response = await client.get(f"/api/diagnostics/config_entry/{private_entry.entry_id}")
    assert response.status == 200
    text = await response.text()
    sent = private_box.mock_calls[before:]  # it only reads, and never logs in
    assert [(call[0], str(call[1])) for call in sent] == [("GET", f"{BASE}{_AUTH}")]

    data = json.loads(text)["data"]
    dump = json.dumps(data, ensure_ascii=False)
    assert [s for s in (*SECRETS, "sensor.auto_von_max") if s in dump] == []
    # what helps is still there
    assert data["entry"]["state"] == "loaded"
    assert data["answers"]["software"] == {"version": "1.14.2.7"}
    assert data["answers"]["wifi"]["enabled"] is True
    assert data["answers"]["wifi"]["signal_strength"] == -61
    assert data["answers"]["wifi_profile"]["ipv4_mode"] == "static"
    assert data["answers"]["eebus"] == [
        {"device_name": REDACTED, "brand": "EVCC", "ski": REDACTED, "trusted": True}
    ]
    assert data["answers"]["dip"] == RESPONSES["/evse-settings/dip-switches"]
    assert data["max_current"] == {"phase_3": "10 A", "phase_1": "10 A", "installation": "16 A"}
    assert data["linked_sensors"] == {
        "charge_power": {"state": "10.9", "unit": "kW"}, "vehicle_soc": "missing",
        **dict.fromkeys(LINKED.keys() - {"charge_power", "vehicle_soc"}),
    }
    assert list(data["poll"]["failed_endpoints"]) == ["/interfaces/cellular"]
    assert data["poll"]["last_success"]
    assert data["languages"] == RESPONSES["/sys-settings/profile/languages"]


async def test_works_when_the_setup_failed(hass, aioclient_mock, private_entry):
    """A wrong password is when one needs it most, and it must not cost another login."""
    aioclient_mock.post(f"{BASE}/auth/login", status=401)
    await hass.config_entries.async_setup(private_entry.entry_id)
    await hass.async_block_till_done()
    assert private_entry.state is ConfigEntryState.SETUP_ERROR
    data = await async_get_config_entry_diagnostics(hass, private_entry)
    assert data["entry"]["state"] == "setup_error"
    assert "401" in data["entry"]["reason"]
    assert data["poll"] is None
    assert count(aioclient_mock, "/auth/login") == 1


async def test_offline_error_hides_the_address(hass, private_box, private_entry):
    await hass.config_entries.async_setup(private_entry.entry_id)
    await hass.async_block_till_done()
    private_box.clear_requests()
    private_box.get(f"{BASE}/sys-information", exc=TimeoutError(f"no route to {HOST}:443"))
    coordinator = hass.data[DOMAIN][private_entry.entry_id]
    await coordinator.async_refresh()
    data = await async_get_config_entry_diagnostics(hass, private_entry)
    assert data["poll"]["last_update_success"] is False
    assert "no route to" in data["poll"]["last_error"]
    assert HOST not in json.dumps(data)


@pytest.mark.parametrize("key", [
    "connected_profile_SSID", "bssid", "macAddress", "mac", "ip", "ipAddress", "static_ip", "ipv6", "serialNumber",
    "wpaPassphrase", "device_name", "preSharedKey", "IMEI", "simPin", "shipId",
])
def test_personal_fields(key):
    assert _is_personal(key)


@pytest.mark.parametrize("key", [
    "enabled", "version", "description", "language_id", "signal_strength", "GroupB", "n1", "CT1", "status", "brand",
    "machine_type", "shipping", "code", "unit",
])
def test_ordinary_fields(key):
    assert not _is_personal(key)


def test_values_that_only_look_like_addresses_stay():
    for text in ("12:30:45", "2026-12-25T22:17:43Z", "16 A", "1.14.2", "HTTP 500"):
        assert _clean(text, []) == text


def test_unknown_answers_show_no_card_ids():
    answer = {"enabled": True, "mode": 2, "cards": [{"uid": "04A2B3C4", "nr": 1234567}], "04A2B3C4D5": None}
    assert _shape(answer) == {"enabled": True, "mode": 2, "cards": [{"uid": "<str>", "nr": "<int>"}], "<id>": None}


async def test_probes_read_the_charging_authorization(hass, box, entry):
    box._mocks = [m for m in box._mocks if "charging-authorization" not in str(m._url)]
    box.get(f"{BASE}/charging-authorization", json={"status": "RFID_ONLY", "uid": "04A2B3C4"})
    await hass.config_entries.async_setup(entry.entry_id)
    probes = (await async_get_config_entry_diagnostics(hass, entry))["probes"]
    assert probes == [{"path": _AUTH, "status": 200, "answer": {"status": "RFID_ONLY", "uid": "<str>"}}]


async def test_diary_without_names_and_addresses(hass, private_box, private_entry):
    await hass.config_entries.async_setup(private_entry.entry_id)
    diary = get_watch(hass, private_entry.entry_id).diary
    diary.add("wifi", 1, old="FamilieMuster", new="Gast")
    diary.add("wifi_ip", 2, old="192.0.2.77", new="192.0.2.78")
    diary.add("firmware", 3, old="1.14.2.7", new="1.15.0.1")
    found = (await async_get_config_entry_diagnostics(hass, private_entry))["diary"]
    assert found["events"] == [
        {"at": 1, "kind": "wifi"}, {"at": 2, "kind": "wifi_ip"}, {"at": 3, "kind": "firmware", "old": "1.14.2.7", "new": "1.15.0.1"},
    ]

"""The connections of the wallbox: LAN sensor and details as attributes."""
import pytest

from custom_components.openwallbox.const import DOMAIN
from custom_components.openwallbox.sensor import ElliSensor

from .conftest import BASE, RESPONSES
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
            "cellular": "/interfaces/cellular", "eebus": "/eebus-settings/paired-devices",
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
    found = await answer(wifi=strange, profiles=strange, lan=strange, cellular=strange, eebus=strange)
    assert pick(found, "_lan") == ("unknown", {})
    assert pick(found, "firmware")[0] == "1.2.3"

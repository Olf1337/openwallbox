"""Wi-Fi and energy manager on the page. The requests are those of the wallbox's own web interface."""
import json

import pytest
from homeassistant.config_entries import ConfigEntryState
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMockResponse

from custom_components.openwallbox import commands
from custom_components.openwallbox.commands import _check_static

from .conftest import HOST, RESPONSES, count
from .test_multiple import start

NEW = "192.0.2.50"
IP = {"ip_address": HOST, "subnet_mask": "255.255.255.0", "gateway": "192.0.2.1", "dns_server": "192.0.2.1"}
FIXED = {**IP, "ip_address": NEW}
SCAN = [{"SSID": "Nachbar", "strength": 30}, {"SSID": "Neu", "strength": 80}, {"SSID": "Neu", "strength": 40}, {"SSID": ""}]
EVCC = {
    "ski": "ab12", "ship_id": "EVCC-1", "device_name": "EVCC_HEMS_01", "brand": "EVCC", "model": "HEMS",
    "type": "EnergyManagementSystem", "ship_port": 4712,
}


class Box:
    """Answers that change during a command."""

    def __init__(self, mock):
        self.mock, self.get, self.sent = mock, dict(RESPONSES), []
        self.network("Alt", IP)
        self.get.update({
            "/interfaces/wifi/client/scan": SCAN, "/eebus-settings/identity": [{"ski": "f00d"}],
            "/eebus-settings/devices": {}, "/eebus-settings/connected-devices": [],
        })
        self.renew()

    def network(self, name, ip=None):
        self.get["/interfaces/wifi/client"] = {
            "enabled": True, "connected_profile_SSID": name, "connected_profile_UUID": "u" if name else "",
        }
        self.get["/interfaces/wifi/client/profile"] = [{"SSID": name, "connected": True, "ipv4_mode": "dhcp", "ipv4_setting": ip}]

    def renew(self, host=HOST, gone=(), status=200, on_send=None, exc=None):
        self.mock.clear_requests()
        base = f"https://{host}/api/v1"
        self.mock.post(f"{base}/auth/login", json={"access_token": "a1", "refresh_token": "r1"})
        for path, body in self.get.items():
            self.mock.get(f"{base}{path}", json=body)
        for address in gone:
            for path in self.get:
                self.mock.get(f"https://{address}/api/v1{path}", exc=TimeoutError)
            for path in ("login", "refresh"):
                self.mock.post(f"https://{address}/api/v1/auth/{path}", exc=TimeoutError)

        async def receive(method, url, data):
            self.sent.append((method.upper(), url.path.removeprefix("/api/v1"), json.loads(json.dumps(data))))
            if on_send:
                on_send()
            if exc:
                raise exc
            return self.reply(method, url, status)

        for address in {HOST, host}:
            for method, path in (
                ("post", "/interfaces/wifi/client/profile"), ("put", "/eebus-settings/pair"), ("post", "/eebus-settings/unpair-all"),
            ):
                self.mock.request(method, f"https://{address}/api/v1{path}", side_effect=receive)

    @staticmethod
    def reply(method, url, status):
        return AiohttpClientMockResponse(method, url, status=status, json={})


@pytest.fixture(autouse=True)
def _fast(monkeypatch):
    monkeypatch.setattr(commands, "WIFI_WAIT", 0.03)
    monkeypatch.setattr(commands, "WIFI_CHECK", 0.01)


@pytest.fixture
async def wallbox(hass, aioclient_mock, entry):
    wallbox = Box(aioclient_mock)
    await start(hass)
    assert entry.state is ConfigEntryState.LOADED
    return wallbox


@pytest.fixture
async def ask(hass, wallbox, entry, hass_ws_client):
    """Send a command like the page does. Returns the result, or the code of the error."""
    client = await hass_ws_client(hass)

    async def run(command, **data):
        await client.send_json_auto_id({"type": f"openwallbox/{command}", "entry_id": entry.entry_id, **data})
        answer = await client.receive_json()
        return answer["result"] if answer["success"] else answer["error"]["code"]
    return run


def network(mode="dhcp", **changed):
    return {
        "ssid": "Neu", "password": "geheim123", "ipv4_mode": mode,
        **({"ipv4_setting": FIXED} if mode == "static" else {}), **changed,
    }


# ---------- Wi-Fi ----------
async def test_scan(wallbox, ask):
    assert await ask("wifi/scan") == {
        "networks": [{"ssid": "Neu", "strength": 80}, {"ssid": "Nachbar", "strength": 30}],
        "current": "Alt", "ip": {"ipv4_mode": "dhcp", **IP},
    }


@pytest.mark.parametrize(("data", "errors"), [
    (network(), {}),
    (network(password="kurz", ssid=""), {"password": "invalid_password", "ssid": "invalid_ssid"}),
    (network(ssid="ü" * 17), {"ssid": "invalid_ssid"}),
    (network("static", ipv4_setting={}), dict.fromkeys(IP, "invalid_ip")),
])
async def test_check_sends_nothing(wallbox, ask, data, errors):
    assert await ask("wifi/connect", **data, check=True) == {"errors": errors}
    assert wallbox.sent == []


async def test_wrong_input_is_never_sent(wallbox, ask):
    assert await ask("wifi/connect", **network(password="kurz")) == {"errors": {"password": "invalid_password"}}
    assert wallbox.sent == []


async def test_connect_like_the_web_interface(wallbox, entry, ask):
    wallbox.renew(on_send=lambda: (wallbox.network("Neu", IP), wallbox.renew()))
    assert await ask("wifi/connect", **network()) == {"outcome": "connected"}
    assert wallbox.sent == [("POST", "/interfaces/wifi/client/profile", {
        "SSID": "Neu", "connected": True, "ipv4_mode": "dhcp", "password": "geheim123",
    })]
    assert entry.data["host"] == HOST and "geheim123" not in str(entry.as_dict())


async def test_fixed_address_moves_the_entry(hass, wallbox, entry, ask):
    def move():
        wallbox.network("Neu", FIXED)
        wallbox.renew(host=NEW, gone=[HOST])
    wallbox.renew(on_send=move, exc=TimeoutError())  # leaves before it has answered
    before = len(hass.states.async_all())
    assert await ask("wifi/connect", **network("static")) == {"outcome": "moved", "host": NEW}
    await hass.async_block_till_done()
    assert wallbox.sent[0][2]["ipv4_mode"] == "static" and wallbox.sent[0][2]["ipv4_setting"] == FIXED
    assert entry.data["host"] == NEW and entry.unique_id == "COMM1"
    assert entry.state is ConfigEntryState.LOADED and len(hass.states.async_all()) == before


async def test_moves_also_without_known_ip_settings(hass, wallbox, entry, ask):
    wallbox.get["/interfaces/wifi/client/profile"] = None
    wallbox.renew()
    await hass.data["openwallbox"][entry.entry_id].async_refresh()
    wallbox.renew(on_send=lambda: wallbox.renew(host=NEW, gone=[HOST]))
    assert (await ask("wifi/connect", **network("static")))["outcome"] == "moved"
    await hass.async_block_till_done()
    assert entry.data["host"] == NEW


async def test_another_device_at_the_new_address_is_not_taken_over(wallbox, entry, ask):
    def move():
        wallbox.get["/sys-information"] = {"commboard_serial_number": "OTHER"}
        wallbox.renew(host=NEW, gone=[HOST])
    wallbox.renew(on_send=move)
    assert await ask("wifi/connect", **network("static")) == {"outcome": "unconfirmed", "host": HOST}
    assert entry.data["host"] == HOST
    assert not [c for c in wallbox.mock.mock_calls if "auth/login" in str(c[1]) and NEW in str(c[1])]


async def test_vanished(wallbox, ask):
    wallbox.renew(on_send=lambda: wallbox.renew(host=NEW, gone=[HOST]))
    assert await ask("wifi/connect", **network()) == {"outcome": "unconfirmed", "host": HOST}
    assert await ask("wifi/scan") == "offline"


async def test_wrong_password_keeps_the_old_network(wallbox, ask):
    assert (await ask("wifi/connect", **network()))["outcome"] == "not_connected"


@pytest.mark.parametrize("status", [400, 404, 500])
async def test_refused(hass, wallbox, entry, ask, status):
    wallbox.renew(status=status)
    assert await ask("wifi/connect", **network()) == "refused"
    assert hass.data["openwallbox"][entry.entry_id].wifi_busy is False


async def test_only_one_change_at_a_time(hass, wallbox, entry, ask):
    hass.data["openwallbox"][entry.entry_id].wifi_busy = True
    assert await ask("wifi/connect", **network()) == "busy" and wallbox.sent == []


@pytest.mark.parametrize(("change", "error"), [
    ({}, {}),
    ({"ip_address": "192.0.2"}, {"ip_address": "invalid_ip"}),
    ({"ip_address": "192.0.2.255"}, {"ip_address": "invalid_ip"}),
    ({"ip_address": " 192.0.2.50 "}, {}),
    ({"subnet_mask": "255.0.255.0"}, {"subnet_mask": "invalid_mask"}),
    ({"subnet_mask": "0.0.0.255"}, {"subnet_mask": "invalid_mask"}),
    ({"subnet_mask": "0.0.0.0"}, {"subnet_mask": "invalid_mask"}),
    ({"gateway": "192.0.3.1"}, {"gateway": "invalid_gateway"}),
    ({"gateway": NEW}, {"gateway": "invalid_gateway"}),
    ({"dns_server": "router"}, {"dns_server": "invalid_ip"}),
])
def test_fixed_address_check(change, error):
    assert _check_static({**FIXED, **change})[1] == error


# ---------- energy manager ----------
async def test_pair(hass, wallbox, ask):
    assert await ask("eebus/status") == {"own_ski": "f00d", "paired": None, "connected": False}
    assert await ask("eebus/devices") == {"devices": []}  # the wallbox answers {} when there are none
    wallbox.get["/eebus-settings/devices"] = [EVCC]
    wallbox.renew()
    assert await ask("eebus/devices") == {"devices": [{k: v for k, v in EVCC.items() if k != "ship_port"}]}
    assert await ask("eebus/pair", ski="unknown") == "not_found" and wallbox.sent == []

    wallbox.get.update({"/eebus-settings/paired-devices": [EVCC], "/eebus-settings/connected-devices": [EVCC]})
    wallbox.renew()
    assert await ask("eebus/pair", ski="ab12") == {}
    assert wallbox.sent == [("PUT", "/eebus-settings/pair", EVCC)]  # the whole device, as found
    status = await ask("eebus/status")
    assert status["paired"]["device_name"] == "EVCC_HEMS_01" and status["connected"] is True
    await hass.async_block_till_done()
    assert "EVCC_HEMS_01" in [s.state for s in hass.states.async_all("sensor")]


async def test_unpair(wallbox, ask):
    wallbox.get["/eebus-settings/paired-devices"] = [EVCC]
    wallbox.renew()
    assert (await ask("eebus/status"))["connected"] is False
    assert await ask("eebus/unpair") == {}
    assert wallbox.sent == [("POST", "/eebus-settings/unpair-all", None)]


@pytest.mark.parametrize(("status", "exc", "still", "result"), [
    (500, None, [EVCC], "refused"), (200, TimeoutError(), [EVCC], "offline"), (200, TimeoutError(), [], {}),
])
async def test_unpair_without_an_answer(wallbox, ask, status, exc, still, result):
    wallbox.get["/eebus-settings/paired-devices"] = still
    wallbox.renew(status=status, exc=exc)
    assert await ask("eebus/unpair") == result


# ---------- all ----------
ALL = [("wifi/scan", {}), ("wifi/connect", network()), ("eebus/status", {}), ("eebus/devices", {}),
       ("eebus/pair", {"ski": "ab12"}), ("eebus/unpair", {})]


@pytest.mark.parametrize(("command", "data"), ALL)
async def test_only_for_admins(wallbox, hass_admin_user, ask, command, data):
    hass_admin_user.groups = []
    assert await ask(command, **data) == "unauthorized" and wallbox.sent == []


@pytest.mark.parametrize(("command", "data"), ALL)
async def test_offline_and_unknown_wallbox(hass, wallbox, entry, ask, command, data):
    assert await ask(command, **{**data, "entry_id": "gibt-es-nicht"}) == "offline"
    wallbox.renew(host=NEW, gone=[HOST])
    await hass.data["openwallbox"][entry.entry_id].async_refresh()
    assert await ask(command, **data) == "offline" and wallbox.sent == []


async def test_commands_cost_no_login(wallbox, ask):
    before = count(wallbox.mock, "/auth/login")
    await ask("wifi/scan")
    await ask("eebus/status")
    assert count(wallbox.mock, "/auth/login") == before

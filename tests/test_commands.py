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

    def renew(self, host=HOST, gone=(), status=200, on_send=None, exc=None, answer=None):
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
            return self.reply(method, url, status, answer)

        for address in {HOST, host}:
            for method, path in (
                ("put", "/auth/password"), ("put", "/interfaces/ethernet/profile"), ("put", "/interfaces/cellular"),
                ("put", "/interfaces/wifi/ap/installer"), ("put", "/charging-authorization"), ("put", "/evse-settings/ct-coil-custom-settings"),
                ("post", "/interfaces/wifi/client/profile"), ("put", "/eebus-settings/pair"), ("post", "/eebus-settings/unpair-all"),
            ):
                self.mock.request(method, f"https://{address}/api/v1{path}", side_effect=receive)

    @staticmethod
    def reply(method, url, status, body=None):
        return AiohttpClientMockResponse(method, url, status=status, json=body or {})


@pytest.fixture(autouse=True)
def _fast(monkeypatch):
    monkeypatch.setattr(commands, "WIFI_WAIT", 0.03)
    monkeypatch.setattr(commands, "WIFI_CHECK", 0.01)
    monkeypatch.setattr(commands, "CELLULAR_WAIT", 0.03)
    monkeypatch.setattr(commands, "COILS_WAIT", 0.03)
    monkeypatch.setattr(commands, "PASSWORD_WAIT", 0)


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
    assert hass.data["openwallbox"][entry.entry_id].network_busy is False


async def test_only_one_change_at_a_time(hass, wallbox, entry, ask):
    hass.data["openwallbox"][entry.entry_id].network_busy = True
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


# ---------- LAN ----------
def lan(mode="static", **changed):
    return {"ipv4_mode": mode, **({"ipv4_setting": {**FIXED, **changed}} if mode == "static" else {})}


@pytest.fixture
async def cable(hass, wallbox, entry):
    """The wallbox hangs on the cable, and Home Assistant reaches it there."""
    async def run(mode="dhcp", ip=IP, enabled=True):
        wallbox.get["/interfaces/ethernet"] = {"enabled": enabled}
        wallbox.get["/interfaces/ethernet/profile"] = {"ipv4_mode": mode, "ipv4_setting": ip}
        wallbox.renew()
        await hass.data["openwallbox"][entry.entry_id].async_refresh()
    await run()
    return run


async def test_lan_needs_the_cable(wallbox, cable, ask):
    await cable(enabled=False)
    assert await ask("lan/connect", **lan()) == "no_cable" and wallbox.sent == []


async def test_lan_check_sends_nothing(wallbox, cable, ask):
    assert await ask("lan/connect", **lan(), check=True) == {"errors": {}}
    assert await ask("lan/connect", **lan(gateway="192.0.3.1")) == {"errors": {"gateway": "invalid_gateway"}}
    assert wallbox.sent == []


async def test_lan_fixed_address_moves_the_entry(hass, wallbox, cable, entry, ask):
    def move():
        wallbox.get["/interfaces/ethernet/profile"] = {"ipv4_mode": "static", "ipv4_setting": FIXED}
        wallbox.renew(host=NEW, gone=[HOST])
    wallbox.renew(on_send=move, exc=TimeoutError())
    assert await ask("lan/connect", **lan()) == {"outcome": "moved", "host": NEW}
    await hass.async_block_till_done()
    assert wallbox.sent == [("PUT", "/interfaces/ethernet/profile", {"ipv4_mode": "static", "ipv4_setting": FIXED})]
    assert entry.data["host"] == NEW and entry.state is ConfigEntryState.LOADED


async def test_lan_keeps_the_address_when_reached_over_wifi(wallbox, cable, entry, ask):
    await cable(ip={**IP, "ip_address": "192.0.2.77"})

    def change():
        wallbox.get["/interfaces/ethernet/profile"] = {"ipv4_mode": "static", "ipv4_setting": FIXED}
        wallbox.renew()
    wallbox.renew(on_send=change)
    assert await ask("lan/connect", **lan()) == {"outcome": "connected"}
    assert entry.data["host"] == HOST


async def test_lan_automatic_with_a_lost_address(wallbox, cable, entry, ask):
    await cable("static")
    wallbox.renew(on_send=lambda: wallbox.renew(host=NEW, gone=[HOST]))
    assert await ask("lan/connect", **lan("dhcp")) == {"outcome": "unconfirmed", "host": HOST}
    assert wallbox.sent == [("PUT", "/interfaces/ethernet/profile", {"ipv4_mode": "dhcp"})]
    assert entry.data["host"] == HOST


@pytest.mark.parametrize("status", [400, 500])
async def test_lan_refused(hass, wallbox, cable, entry, ask, status):
    wallbox.renew(status=status)
    assert await ask("lan/connect", **lan()) == "refused"
    assert hass.data["openwallbox"][entry.entry_id].network_busy is False


# ---------- mobile network and hotspot ----------
@pytest.mark.parametrize(("works", "outcome"), [(True, "done"), (False, "pending")])
async def test_cellular(wallbox, ask, works, outcome):
    def change():
        if works:
            wallbox.get["/interfaces/cellular"] = {"enabled": True, "status": "searching"}
            wallbox.renew()
    wallbox.renew(on_send=change)
    assert await ask("cellular", enabled=True) == {"outcome": outcome}
    assert wallbox.sent == [("PUT", "/interfaces/cellular", {"enabled": True})]


@pytest.mark.parametrize("status", [400, 403, 500])
async def test_cellular_refused(wallbox, ask, status):
    wallbox.renew(status=status)
    assert await ask("cellular", enabled=True) == "cellular_refused"


async def test_close_the_hotspot(hass, wallbox, ask):
    def change():
        wallbox.get["/interfaces/wifi/ap/installer"] = {"enabled": False}
        wallbox.renew()
    wallbox.get["/interfaces/wifi/ap/installer"] = {"enabled": True}
    wallbox.renew(on_send=change)
    assert await ask("hotspot/close") == {"outcome": "done"}
    assert wallbox.sent == [("PUT", "/interfaces/wifi/ap/installer", {"enabled": False})]


# ---------- card authorization (RFID) ----------
@pytest.mark.parametrize("enabled", [True, False])
@pytest.mark.parametrize(("works", "exc", "outcome"), [(True, None, "done"), (True, TimeoutError(), "done"), (False, None, "pending")])
async def test_card_authorization(wallbox, ask, enabled, works, exc, outcome):
    """What the wallbox reports afterwards counts, not that it took the request."""
    wallbox.get["/charging-authorization"] = {"enabled": not enabled}

    def change():
        if works:
            wallbox.get["/charging-authorization"] = {"enabled": enabled}
            wallbox.renew()
    wallbox.renew(on_send=change, exc=exc)
    assert await ask("authorization", enabled=enabled) == {"outcome": outcome, "status": None if exc else 200, "code": None}
    assert wallbox.sent == [("PUT", "/charging-authorization", {"enabled": enabled})]


@pytest.mark.parametrize(("status", "code"), [(400, 29), (403, "029"), (404, 29), (405, 29), (500, "029")])
async def test_card_authorization_refused(wallbox, ask, status, code):
    wallbox.renew(status=status, answer={"code": code, "message": "Could not set it"})
    assert await ask("authorization", enabled=True) == {"outcome": "refused", "status": status, "code": 29}
    assert len(wallbox.sent) == 1 and count(wallbox.mock, "/auth/login") == 0  # renew() starts the count again


async def test_card_authorization_code_must_be_a_number(wallbox, ask):
    wallbox.renew(status=500, answer={"code": "<b>29</b>"})
    assert await ask("authorization", enabled=True) == {"outcome": "refused", "status": 500, "code": None}


# ---------- load management ----------
COILS = {"turns_ratio": 3000, "max_current": 100}


@pytest.fixture
async def own_coils(hass, wallbox, entry):
    off = dict.fromkeys(("n1", "n2", "n3", "n4", "n5"), False)
    wallbox.get["/evse-settings/dip-switches"] = {"GroupA": {**off, "n1": True}, "GroupB": {**off, "n4": True, "n1": True}}
    wallbox.get["/evse-settings/ct-coil-custom-settings"] = {"turns_ratio": 2500, "max_current": 60}
    wallbox.renew()
    await hass.data["openwallbox"][entry.entry_id].async_refresh()


async def test_coils_only_when_the_switches_allow_it(wallbox, ask):
    assert await ask("coils", **COILS) == "not_custom" and wallbox.sent == []


@pytest.mark.parametrize(("change", "errors"), [
    ({}, {}),
    ({"turns_ratio": 499}, {"turns_ratio": "invalid_ratio"}),
    ({"turns_ratio": 10001}, {"turns_ratio": "invalid_ratio"}),
    ({"max_current": 29}, {"max_current": "invalid_rated"}),
    ({"max_current": 201}, {"max_current": "invalid_rated"}),
    ({"max_current": 31}, {"max_current": "rated_too_low"}),  # the building is limited to 32 A
    ({"turns_ratio": 1000}, {"turns_ratio": "ratio_too_low"}),
])
async def test_coil_limits_of_the_web_interface(wallbox, own_coils, ask, change, errors):
    assert await ask("coils", **{**COILS, **change}, check=True) == {"errors": errors}
    if errors:
        assert await ask("coils", **{**COILS, **change}) == {"errors": errors}
    assert wallbox.sent == []


async def test_save_the_coils(hass, wallbox, entry, own_coils, ask):
    def change():
        wallbox.get["/evse-settings/ct-coil-custom-settings"] = COILS
        wallbox.renew()
    wallbox.renew(on_send=change)
    coordinator = hass.data["openwallbox"][entry.entry_id]
    await coordinator.async_request_refresh()  # another one a moment ago must not delay the new values
    assert await ask("coils", **COILS) == {"outcome": "done"}
    assert wallbox.sent == [("PUT", "/evse-settings/ct-coil-custom-settings", COILS)]
    assert coordinator.data["coils"] == COILS


async def test_coils_that_were_not_taken_over(wallbox, own_coils, ask):
    assert await ask("coils", **COILS) == {"outcome": "unconfirmed"}


# ---------- password ----------
CHANGE = ("PUT", "/auth/password", {"old_password": "secret", "new_password": "neues-passwort"})


def logins(wallbox):
    return [call[2] for call in wallbox.mock.mock_calls if str(call[1]).endswith("/auth/login")]


async def test_password(hass, wallbox, entry, ask, caplog):
    wallbox.renew()
    assert await ask("password", new_password="neues-passwort") == {"outcome": "done"}
    assert wallbox.sent == [CHANGE] and entry.data["password"] == "neues-passwort" and logins(wallbox) == []
    client = hass.data["openwallbox"][entry.entry_id].client
    client._access = client._refresh = None  # as after a restart of the wallbox
    await client.get("/software")
    assert logins(wallbox) == [{"password": "neues-passwort"}] and "neues-passwort" not in caplog.text


@pytest.mark.parametrize(("new", "error"), [
    ("kurz", "short_password"), ("x" * 255, "short_password"), ("secret", "short_password"),
])
async def test_password_that_is_not_sent(wallbox, ask, new, error):
    assert await ask("password", new_password=new) == {"errors": {"new_password": error}} and wallbox.sent == []


@pytest.mark.parametrize("status", [400, 401, 500])
async def test_password_refused(wallbox, entry, ask, status):
    wallbox.renew(status=status)
    assert await ask("password", new_password="neues-passwort") == "refused"
    assert wallbox.sent == [CHANGE] and entry.data["password"] == "secret" and logins(wallbox) == []


@pytest.mark.parametrize(("login", "result", "stored"), [
    ({"json": {"access_token": "a", "refresh_token": "r"}}, {"outcome": "done"}, "neues-passwort"),
    ({"status": 401}, "refused", "secret"),
    ({"exc": TimeoutError}, "password_unsure", "secret"),
])
async def test_password_without_an_answer(wallbox, entry, ask, login, result, stored):
    """One single login finds out whether the new one is right."""
    wallbox.renew(exc=TimeoutError())
    wallbox.mock._mocks = [m for m in wallbox.mock._mocks if "auth/login" not in str(m._url)]
    wallbox.mock.post(f"https://{HOST}/api/v1/auth/login", **login)
    assert await ask("password", new_password="neues-passwort") == result
    assert entry.data["password"] == stored and logins(wallbox) == [{"password": "neues-passwort"}]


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
       ("eebus/pair", {"ski": "ab12"}), ("eebus/unpair", {}), ("lan/connect", lan()), ("cellular", {"enabled": True}),
       ("hotspot/close", {}), ("authorization", {"enabled": True}), ("coils", COILS), ("password", {"new_password": "neues-passwort"})]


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

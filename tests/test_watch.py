"""The charging log and the notifications."""
from datetime import timedelta

import pytest
from homeassistant.components import persistent_notification as pn
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

from custom_components.openwallbox.const import DOMAIN
from custom_components.openwallbox.watch import get_watch

from .conftest import BASE, RESPONSES
from .test_multiple import start

ALL = {
    "charge_power": "sensor.p", "session_energy": "sensor.e", "vehicle": "select.v", "vehicle_connected": "binary_sensor.c",
    "vehicle_soc": "sensor.soc",
}
WANTED = {"done": True, "offline": True, "dip": True, "hems": True, "to": ""}


class House:
    """The clock and the linked sensors."""

    def __init__(self, hass: HomeAssistant, entry, freezer):
        self.hass, self.entry, self.freezer = hass, entry, freezer
        self.entry_id = entry.entry_id

    async def begin(self, links, **options):
        self.hass.config.language = "de"
        self.hass.config_entries.async_update_entry(self.entry, title="Garage", options={**links, **options})
        await start(self.hass)

    async def set(self, **values):
        """p in kW, e in kWh, m (meter) in Wh"""
        units = {"p": "kW", "e": "kWh", "m": "Wh", "soc": "%"}
        for name, value in values.items():
            domain = {"v": "select", "c": "binary_sensor"}.get(name, "sensor")
            attrs = {"unit_of_measurement": units[name]} if name in units else {}
            if name == "v" and value != "null":
                value, attrs = "db:1", {"vehicle": {"name": value}}
            self.hass.states.async_set(f"{domain}.{name}", str(value), attrs)
        await self.hass.async_block_till_done()

    async def wait(self, minutes):
        for _ in range(int(minutes * 2)):
            self.freezer.tick(timedelta(seconds=30))
            async_fire_time_changed(self.hass, dt_util.utcnow())
            await self.hass.async_block_till_done()

    @property
    def data(self):
        return get_watch(self.hass, self.entry_id).data

    @property
    def shown(self):
        return {n["title"]: n["message"] for n in self.hass.data.get(pn.DOMAIN, {}).values()}


@pytest.fixture
def house(hass, box, entry, freezer):
    freezer.move_to("2026-03-10 18:00:00+00:00")
    box.post(f"{BASE}/auth/refresh", json={"access_token": "a2", "refresh_token": "r2"})
    return House(hass, entry, freezer)


async def test_a_session_lasts_until_the_car_is_unplugged(house):
    await house.set(p=0, e=18, v="ID.4", c="on", soc=40)
    await house.begin(ALL, notify=WANTED)
    await house.set(e=0)
    begin = int(dt_util.utcnow().timestamp())
    await house.set(p=11)
    await house.wait(30)
    await house.set(e=5.5, soc=50)
    await house.set(p=0)
    await house.wait(5)
    assert not house.shown  # a short pause
    await house.wait(6)
    assert house.shown == {"Garage: Laden beendet": "5,5 kWh geladen (ID.4)."} and not house.data["sessions"]
    await house.set(p=11)
    await house.wait(10)
    await house.set(e=7.5, soc=54, p=0)
    await house.set(c="off", v="null", e=0)
    [session] = house.data["sessions"]
    assert session == {"start": begin, "end": begin + 51 * 60, "kwh": 7.5, "vehicle": "ID.4", "soc": 50}
    assert house.data["open"] is None and house.shown == {"Garage: Laden beendet": "7,5 kWh geladen (ID.4)."}


async def test_a_meter_in_wh_without_a_plug_sensor(house):
    await house.set(p=0, m=4_000_000)
    await house.begin({"charge_power": "sensor.p", "total_energy": "sensor.m"})
    await house.set(p=11)
    await house.wait(20)
    await house.set(m="unavailable")
    await house.set(m=4_003_700)
    await house.set(p=0)
    await house.wait(9)
    assert house.data["open"]
    await house.wait(2)
    [session] = house.data["sessions"]
    assert session["kwh"] == 3.7 and session["end"] - session["start"] == 1200 and not house.shown


async def test_only_the_power_is_linked(house):
    await house.set(p=0)
    await house.begin({"charge_power": "sensor.p"})
    await house.set(p=6)
    await house.wait(30)
    await house.set(p="unavailable")
    await house.wait(20)
    assert house.data["open"]  # unknown is not finished
    await house.set(p=0)
    await house.wait(1)
    assert house.data["sessions"][0]["kwh"] == pytest.approx(3, abs=0.01)


async def test_a_plug_that_was_only_tried_is_no_session(house):
    await house.set(p=0, e=0, v="null", c="on", soc=1)
    await house.begin(ALL)
    await house.set(p=2)
    await house.set(p=0, c="off")
    assert house.data["open"] is None and not house.data["sessions"]


async def test_a_meter_linked_as_state_of_charge_is_ignored(hass, house):
    """Links made before 0.5 were not checked."""
    await house.begin({**ALL, "vehicle_soc": "sensor.m"})
    await house.set(p=11, e=0, m=4055700, c="on")
    assert "soc" not in house.data["open"]
    hass.config_entries.async_update_entry(house.entry, options=ALL)
    for soc, kept in ((64, 64), (4055, 64)):
        await house.set(soc=soc)
        await house.wait(1)
        assert house.data["open"]["soc"] == kept


async def test_the_log_survives_a_restart(hass, house):
    await house.set(p=11, m=1000)
    await house.begin({"charge_power": "sensor.p", "total_energy": "sensor.m"})
    await house.set(m=3000)
    assert await hass.config_entries.async_reload(house.entry_id)
    await house.set(m=5000)
    await house.set(p=0)
    await house.wait(11)
    [session] = house.data["sessions"]
    assert session["kwh"] == 4


async def test_nothing_linked(house):
    await house.begin({})
    await house.wait(2)
    assert house.data["open"] is None


# ---------- notifications ----------
def silence(mock, house):
    mock.clear_requests()
    for path in RESPONSES:
        mock.get(f"{BASE}{path}", exc=TimeoutError)
    for path in ("login", "refresh"):
        mock.post(f"{BASE}/auth/{path}", exc=TimeoutError)


async def test_offline_once_and_back(hass, aioclient_mock, house):
    await house.begin({}, notify=WANTED)
    coordinator = hass.data[DOMAIN][house.entry_id]
    silence(aioclient_mock, house)
    await coordinator.async_refresh()
    await house.wait(4)
    assert not house.shown
    await house.wait(2)
    assert list(house.shown) == ["Garage: nicht erreichbar"] and house.data["told"] == ["offline"]
    pn.async_dismiss(hass, next(iter(hass.data[pn.DOMAIN])))
    await house.wait(20)
    assert not house.shown  # said once
    aioclient_mock.clear_requests()
    for path, body in RESPONSES.items():
        aioclient_mock.get(f"{BASE}{path}", json=body)
    for path in ("login", "refresh"):
        aioclient_mock.post(f"{BASE}/auth/{path}", json={"access_token": "a", "refresh_token": "r"})
    await coordinator.async_refresh()
    await house.wait(1)
    assert house.data["told"] == []


async def test_offline_from_the_start(hass, aioclient_mock, house):
    silence(aioclient_mock, house)
    await house.begin({}, notify=WANTED)
    await house.wait(6)
    assert list(house.shown) == ["Garage: nicht erreichbar"]


PAIRED, NOW = "/eebus-settings/paired-devices", "/eebus-settings/connected-devices"
EVCC = [{"ski": "ab12", "device_name": "EVCC"}]


@pytest.fixture
def hems(hass, aioclient_mock, house):
    """Change what the wallbox says about its energy manager."""
    async def run(paired, now):
        aioclient_mock.clear_requests()
        for path, body in {**RESPONSES, PAIRED: paired, NOW: now}.items():
            aioclient_mock.get(f"{BASE}{path}", **({"status": 404} if body is None else {"json": body}))
        for path in ("login", "refresh"):
            aioclient_mock.post(f"{BASE}/auth/{path}", json={"access_token": "a", "refresh_token": "r"})
        await hass.data[DOMAIN][house.entry_id].async_refresh()
        await hass.async_block_till_done()
    return run


async def test_energy_manager_gone_once_and_back(hass, house, hems):
    await house.begin({}, notify=WANTED)
    await hems(EVCC, EVCC)
    await house.wait(8)
    assert not house.shown
    await hems(EVCC, [])
    await house.wait(4)
    assert not house.shown  # EVCC only restarts
    await house.wait(2)
    assert list(house.shown) == ["Garage: Energiemanager nicht verbunden"] and house.data["told"] == ["hems"]
    await hems(EVCC, None)  # no answer to this one question is neither good nor bad news
    await house.wait(8)
    assert house.data["told"] == ["hems"]
    pn.async_dismiss(hass, next(iter(hass.data[pn.DOMAIN])))
    await hems(EVCC, [])
    await house.wait(20)
    assert not house.shown  # said once
    await hems(EVCC, EVCC)
    await house.wait(1)
    assert house.data["told"] == []


@pytest.mark.parametrize("paired", [[], {}])
async def test_unpairing_ends_the_message(house, hems, paired):
    await house.begin({}, notify=WANTED)
    await hems(EVCC, [])
    await house.wait(6)
    assert house.shown
    await hems(paired, [])
    await house.wait(1)
    assert not house.shown and house.data["told"] == []


async def test_after_an_outage_the_energy_manager_gets_its_time(hass, aioclient_mock, house, hems):
    await house.begin({}, notify={**WANTED, "offline": False})
    await hems(EVCC, [])
    await house.wait(4)
    silence(aioclient_mock, house)
    await hass.data[DOMAIN][house.entry_id].async_refresh()
    await house.wait(8)
    await hems(EVCC, [])
    await house.wait(4)
    assert not house.shown
    await house.wait(2)
    assert list(house.shown) == ["Garage: Energiemanager nicht verbunden"]


async def test_energy_manager_only_if_wanted(house, hems):
    await house.begin({}, notify={**WANTED, "hems": False})
    await hems(EVCC, [])
    await house.wait(8)
    assert not house.shown and house.data["told"] == []


async def test_invalid_switches_only_if_wanted(hass, house):
    await house.begin({}, notify={**WANTED, "dip": False})
    on = {f"n{i}": True for i in range(1, 6)}
    hass.data[DOMAIN][house.entry_id].data["dip"] = {"GroupA": on, "GroupB": on}
    watch = get_watch(hass, house.entry_id)
    watch._tick()
    assert not house.shown
    hass.config_entries.async_update_entry(house.entry, options={"notify": WANTED})
    watch._tick()
    await hass.async_block_till_done()
    assert list(house.shown) == ["Garage: DIP-Schalter prüfen"]


# ---------- the page ----------
@pytest.fixture
async def ask(hass, house, hass_ws_client):
    await house.begin({})
    client = await hass_ws_client(hass)

    async def run(command, **data):
        await client.send_json_auto_id({"type": f"openwallbox/{command}", "entry_id": house.entry_id, **data})
        answer = await client.receive_json()
        return answer["result"] if answer["success"] else answer["error"]["code"]
    return run


async def test_log_price_and_delete(house, ask):
    house.data["sessions"] = [{"start": 1, "end": 2, "kwh": 5, "price": 0.2}, {"start": 3, "end": 4, "kwh": 6}]
    assert await ask("log/price", price=0.32) == {}
    found = await ask("log")
    assert [s["price"] for s in found["sessions"]] == [0.2, 0.32] and found["price"] == 0.32 and found["currency"] == "EUR"
    assert await ask("log/price", price=-1) == "invalid_format"
    assert await ask("log/delete", start=1) == {"deleted": True}
    assert await ask("log/delete", start=1) == {"deleted": False}
    assert [s["start"] for s in (await ask("log"))["sessions"]] == [3]
    assert await ask("log/price", price=None) == {} and (await ask("log"))["price"] is None


async def test_choose_a_phone(hass, house, ask):
    calls = async_mock_service(hass, "notify", "mobile_app_handy")
    assert await ask("notify") == {"done": False, "offline": False, "dip": False, "hems": False, "to": "", "devices": ["mobile_app_handy"]}
    assert await ask("notify/test", to="mobile_app_handy") == {"sent": True}
    assert calls[0].data["title"] == "Garage: Test" and not house.shown
    assert await ask("notify/test", to="weg") == {"sent": False} and "Garage: Test" in house.shown
    assert await ask("notify/save", done=True, offline=False, dip=False, hems=True, to="mobile_app_handy") == {}
    assert house.entry.options["notify"] == {"done": True, "offline": False, "dip": False, "hems": True, "to": "mobile_app_handy"}


async def test_others_may_read_the_log_only(house, ask, hass_admin_user):
    hass_admin_user.groups = []
    assert "sessions" in await ask("log")
    for command, data in (("log/price", {"price": 1}), ("log/delete", {"start": 1}), ("notify", {}), ("notify/test", {"to": ""})):
        assert await ask(command, **data) == "unauthorized"


async def test_deleting_the_wallbox_deletes_its_log(hass, house, hass_storage):
    await house.begin({})
    await get_watch(hass, house.entry_id)._store.async_save(house.data)
    assert f"openwallbox.log.{house.entry_id}" in hass_storage
    await hass.config_entries.async_remove(house.entry_id)
    assert f"openwallbox.log.{house.entry_id}" not in hass_storage and get_watch(hass, house.entry_id) is None

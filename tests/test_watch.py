"""The charging log, the diary, the notifications, what is done automatically, and the triggers."""
import json
from datetime import timedelta
from pathlib import Path

import pytest
from homeassistant.components import persistent_notification as pn
from homeassistant.components.device_automation import DeviceAutomationType
from homeassistant.config_entries import ConfigEntryDisabler
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er, issue_registry as ir
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    async_fire_time_changed, async_get_device_automations, async_mock_service,
)

from custom_components.openwallbox.api import ElliError
from custom_components.openwallbox.const import DOMAIN, HAPPENINGS
from custom_components.openwallbox.watch import REPAIRS, get_watch

from .conftest import BASE, HOST, RESPONSES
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


@pytest.fixture
def metered(house):
    """5000 kWh on the meter, and 4 kWh charged so far."""
    async def run():
        await house.set(p=11, m=5_000_000)
        await house.begin({"charge_power": "sensor.p", "total_energy": "sensor.m"})
        await house.set(m=5_004_000)
        assert house.data["open"]["kwh"] == 4
    return run


@pytest.mark.parametrize("low", [0, 5_000_000])
async def test_a_meter_that_drops_for_a_while_counts_nothing_twice(house, metered, low):
    await metered()
    await house.set(m=low)
    await house.wait(15)
    await house.set(m=5_005_000)
    assert house.data["open"]["kwh"] == 5 and set(house.data["energy"]) == {"id", "kwh"}
    await house.set(m=low)  # the time starts anew
    await house.wait(15)
    await house.set(m=5_006_000)
    assert house.data["open"]["kwh"] == 6


async def test_a_meter_that_starts_again(house, metered):
    await metered()
    await house.set(m=0)
    await house.wait(10)
    await house.set(m=2_000)
    await house.wait(11)
    assert house.data["open"]["kwh"] == 6
    await house.set(m=3_000)
    assert house.data["open"]["kwh"] == 7


async def test_a_meter_that_comes_back_late(house, metered):
    await metered()
    await house.set(m=0)
    await house.wait(30)
    await house.set(m=5_005_000)
    assert house.data["open"]["kwh"] == 4
    await house.set(m=5_006_000)
    assert house.data["open"]["kwh"] == 5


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


# ---------- the diary ----------
def answers(mock, **changed):
    """The wallbox answers again, with these paths changed."""
    mock.clear_requests()
    for path, body in {**RESPONSES, **changed}.items():
        mock.get(f"{BASE}{path}", json=body)
    for path in ("login", "refresh"):
        mock.post(f"{BASE}/auth/{path}", json={"access_token": "a", "refresh_token": "r"})


@pytest.fixture
def poll(hass, aioclient_mock, house):
    async def run(minutes, gone=False, **changed):
        silence(aioclient_mock, house) if gone else answers(aioclient_mock, **changed)
        await hass.data[DOMAIN][house.entry_id].async_refresh()
        await house.wait(minutes)
        return house.data["diary"]["events"]
    return run


def stamp():
    return int(dt_util.utcnow().timestamp())


async def test_diary_outage(house, poll):
    await house.begin({})
    assert house.data["diary"]["since"] == stamp()
    assert not await poll(1, gone=True) and not await poll(3)  # one missed answer
    begin = stamp()
    [event] = await poll(17, gone=True)
    assert event["open"] and event["at"] - begin <= 30
    [event] = await poll(1)
    assert event == {"at": event["at"], "kind": "offline", "end": begin + 17 * 60 + 30}


async def test_diary_offline_from_the_start_and_through_retries(hass, aioclient_mock, house):
    silence(aioclient_mock, house)
    await house.begin({})
    await house.wait(20)
    [event] = house.data["diary"]["events"]
    assert event["open"] and event["end"] - event["at"] >= 19 * 60


async def test_diary_outage_that_ended_while_home_assistant_was_off(hass, aioclient_mock, house, poll):
    await house.begin({})
    [event] = await poll(10, gone=True)
    last = event["end"]
    assert await hass.config_entries.async_unload(house.entry_id)
    house.freezer.tick(timedelta(hours=5))
    answers(aioclient_mock)
    assert await hass.config_entries.async_setup(house.entry_id)
    await house.wait(1)
    [event] = house.data["diary"]["events"]
    assert event["end"] == last and "open" not in event


async def test_diary_one_outage_across_a_restart(hass, house, poll):
    await house.begin({})
    await poll(10, gone=True)
    await hass.config_entries.async_reload(house.entry_id)
    await house.wait(10)
    [event] = house.data["diary"]["events"]
    assert event["open"] and event["end"] - event["at"] >= 19 * 60


async def test_diary_changes(house, poll):
    on = {f"n{i}": False for i in range(1, 6)}
    old = {"/evse-settings/dip-switches": {"GroupA": on, "GroupB": on}}
    await house.begin({})
    assert not await poll(3, **old)  # the first values are no change
    new = {
        "/software": {"version": "1.3.0"}, "/interfaces/wifi/client": {"enabled": True, "connected_profile_SSID": "Musternetz"},
        "/evse-settings/dip-switches": {"GroupA": on, "GroupB": {**on, "n1": True, "n3": True}},
        "/charging-authorization": {"enabled": True}, "/interfaces/ethernet": {"enabled": True},
        "/eebus-settings/paired-devices": EVCC, "/eebus-settings/connected-devices": EVCC,
    }
    assert not await poll(1, **new)
    found = {e["kind"]: (e["old"], e["new"]) for e in await poll(3, **new)}
    assert found == {
        "firmware": ("1.2.3", "1.3.0"), "wifi": ("disabled", "Musternetz"),
        "dip": ({"a": "00000", "b": "00000", "amps": 16}, {"a": "00000", "b": "10100", "amps": 10}),
        "authorization": ("disabled", "enabled"), "eebus": ("not_paired", "EVCC"),
    }
    assert len(await poll(5, **new)) == 5  # each once


async def test_diary_ignores_what_does_not_last(house, poll):
    await house.begin({})
    await poll(1)
    assert not await poll(1, **{"/software": {"version": "0"}})
    assert not await poll(3)
    assert not await poll(3, **{"/software": {}, "/interfaces/wifi/client": {"enabled": True}})  # not said, not connected
    assert not await poll(1, **{"/software": {"version": "2"}})
    [outage] = await poll(4, gone=True)
    assert outage["kind"] == "offline"


async def test_diary_energy_manager_and_restart(hass, house, hems):
    await house.begin({})
    await house.wait(1)
    await hems(EVCC, EVCC)
    await house.wait(3)
    await hems(EVCC, [])
    await house.wait(4)
    kinds = lambda: [e["kind"] for e in house.data["diary"]["events"]]  # noqa: E731
    assert kinds() == ["eebus"]
    await house.wait(4)
    await hems(EVCC, EVCC)
    await house.wait(1)
    event = house.data["diary"]["events"][-1]
    assert event["kind"] == "hems" and "open" not in event and event["end"] - event["at"] >= 7 * 60 and not house.shown
    hass.data[DOMAIN][house.entry_id].client.post = lambda *_: hass.async_add_executor_job(int)
    button = next(s.entity_id for s in hass.states.async_all("button"))
    await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    assert kinds()[-1] == "reboot"


async def test_diary_survives_a_restart_and_an_update(hass, house, poll, hass_storage):
    await house.begin({})
    since = house.data["diary"]["since"]
    await poll(1)
    assert await hass.config_entries.async_unload(house.entry_id)
    stored = hass_storage[f"openwallbox.log.{house.entry_id}"]["data"]
    assert stored["diary"]["seen"]["firmware"] == "1.2.3"
    assert await hass.config_entries.async_setup(house.entry_id)
    [event] = await poll(3, **{"/software": {"version": "1.3.0"}})
    assert event["new"] == "1.3.0" and house.data["diary"]["since"] == since
    assert await hass.config_entries.async_unload(house.entry_id)
    del stored["diary"]  # a log from 0.5.0
    hass_storage[f"openwallbox.log.{house.entry_id}"]["data"].pop("diary", None)
    assert await hass.config_entries.async_setup(house.entry_id)
    assert house.data["diary"]["events"] == [] and house.data["diary"]["since"]


async def test_everybody_may_read_the_diary(house, ask, hass_admin_user):
    hass_admin_user.groups = []
    assert await ask("diary") == {"since": house.data["diary"]["since"], "events": [], "auto_restart": "off", "close_hotspot": False}
    assert await ask("restart/save", on=False, own_meter=False) == "unauthorized"


# ---------- the automatic restart ----------
AUTO = {"charge_power": "sensor.p", "vehicle_connected": "binary_sensor.c", "auto_restart": "sensor.p"}


@pytest.fixture
async def restarts(hass, house, hems):
    """The energy manager is gone, no car is there. Counts the restarts sent to the wallbox."""
    sent = []

    async def begin(**options):
        await house.set(p=0, c="off")
        await house.begin({**AUTO, **options})
        await hems(EVCC, EVCC)
        await house.wait(1)
        await hems(EVCC, [])

        async def post(path, *_):
            sent.append(path)
        hass.data[DOMAIN][house.entry_id].client.post = post
        return sent
    return begin


async def run(house, minutes, **values):
    """Time goes by while the sensors keep reporting."""
    for _ in range(minutes):
        await house.set(**{"p": 0, "c": "off", **values})
        await house.wait(1)


async def test_restarts_once_when_the_energy_manager_stays_away(hass, house, hems, restarts, freezer):
    sent = await restarts()
    await run(house, 28)
    assert not sent
    await run(house, 4)
    assert sent == ["/sys-settings/reboot"]
    [event] = [e for e in house.data["diary"]["events"] if e["kind"] == "reboot"]
    assert event["auto"] is True
    freezer.tick(timedelta(days=2))
    await run(house, 40)
    assert len(sent) == 1  # it did not help, so it is not tried again
    await hems(EVCC, EVCC)
    await house.wait(1)
    await hems(EVCC, [])
    await run(house, 32)
    assert len(sent) == 2


async def test_restarts_at_most_once_a_day(hass, house, hems, restarts, freezer):
    sent = await restarts()
    await run(house, 32)
    await hems(EVCC, EVCC)
    await house.wait(1)
    await hems(EVCC, [])
    await run(house, 60)
    assert len(sent) == 1
    freezer.tick(timedelta(days=1))
    await run(house, 32)
    assert len(sent) == 2


@pytest.mark.parametrize(
    "values", [{"p": 11}, {"p": -11}, {"p": 0.06}, {"p": "unavailable"}, {"p": "unknown"}, {"c": "on"}, {"c": "unavailable"}]
)
async def test_never_restarts_with_a_car_or_when_unclear(house, restarts, values):
    sent = await restarts()
    await run(house, 45, **values)
    assert not sent
    await run(house, 28)
    assert not sent  # half an hour without a car first
    await run(house, 4)
    assert len(sent) == 1


async def test_never_restarts_with_an_old_value(house, restarts):
    sent = await restarts()
    await house.wait(20)
    await house.set(c="on")
    await house.set(c="off")
    await house.wait(90)  # the power sensor says nothing any more
    assert not sent


@pytest.mark.parametrize("options", [
    {"auto_restart": None}, {"auto_restart": "sensor.other"}, {"charge_power": None, "auto_restart": None},
])
async def test_restarts_only_if_wanted_and_with_the_confirmed_meter(house, restarts, options):
    sent = await restarts(**options)
    await run(house, 45)
    assert not sent


async def test_no_restart_while_the_network_is_set_up_or_the_manager_is_unknown(hass, house, hems, restarts):
    sent = await restarts()
    hass.data[DOMAIN][house.entry_id].network_busy = True
    await run(house, 45)
    assert not sent
    hass.data[DOMAIN][house.entry_id].network_busy = False
    await hems([], [])  # unpaired on purpose
    await run(house, 45)
    assert not sent


async def test_a_car_that_comes_in_the_last_moment(hass, house, restarts):
    sent = await restarts()
    await run(house, 45, p=11)
    watch, coordinator = get_watch(hass, house.entry_id), hass.data[DOMAIN][house.entry_id]
    await watch._async_restart(coordinator)
    assert not sent


async def test_the_button_counts_as_restart_and_a_failed_one_is_not_repeated(hass, house, hems, restarts):
    sent = await restarts()
    get_watch(hass, house.entry_id).restarted(stamp())
    await run(house, 45)
    assert not sent
    house.data["restarted"] = 0

    async def refuse(*_):
        sent.append("refused")
        raise ElliError("no")
    hass.data[DOMAIN][house.entry_id].client.post = refuse
    await run(house, 45)
    assert sent == ["refused"] and not any(e.get("auto") for e in house.data["diary"]["events"])


async def test_a_restart_of_home_assistant_does_not_repeat_it(hass, house, restarts, hass_storage):
    sent = await restarts()
    await run(house, 32)
    assert len(sent) == 1
    stored = hass_storage[f"openwallbox.log.{house.entry_id}"]["data"]
    assert stored["tried"] is True and stored["restarted"]


async def test_choose_the_automatic_restart(hass, house, ask):
    async def state():
        return (await ask("diary"))["auto_restart"]
    assert await ask("restart/save", on=True, own_meter=True) == {"error": "no_meter"}  # nothing is linked
    hass.config_entries.async_update_entry(house.entry, options={"charge_power": "sensor.p"})
    assert await ask("restart/save", on=True, own_meter=False) == {"error": "no_meter"} and await state() == "off"
    assert await ask("restart/save", on=True, own_meter=True) == {} and await state() == "on"
    hass.config_entries.async_update_entry(house.entry, options={**house.entry.options, "charge_power": "sensor.q"})
    assert await state() == "changed"
    assert await ask("restart/save", on=False, own_meter=False) == {} and await state() == "off"


async def test_no_automatic_restart_with_values_from_the_cloud(hass, house, ask):
    """They come from the wallbox itself and are missing just when it has no connection."""
    power = er.async_get(hass).async_get_or_create("sensor", "elli_cloud", "x_charge_power").entity_id
    hass.config_entries.async_update_entry(house.entry, options={"charge_power": power})
    assert await ask("restart/save", on=True, own_meter=True) == {"error": "no_meter"}


# ---------- the setup hotspot ----------
WIFI_ON = {
    "/interfaces/wifi/client": {"enabled": True, "connected_profile_SSID": "Musternetz"},
    "/interfaces/wifi/client/profile": [{"connected": True, "ipv4_mode": "dhcp", "ipv4_setting": {"ip_address": HOST}}],
}
AP = "/interfaces/wifi/ap/installer"
OPEN, CLOSED = {**WIFI_ON, AP: {"enabled": True}}, {**WIFI_ON, AP: {"enabled": False}}


@pytest.fixture
def hotspot(hass, aioclient_mock, house, poll):
    """The wallbox with its hotspot. Counts how often it is told to close it."""
    sent = []

    async def begin(first=CLOSED, **options):
        await house.begin({}, **{"close_hotspot": True, **options})

        async def put(path, body, *_):
            sent.append((path, body))
            answers(aioclient_mock, **CLOSED)
        hass.data[DOMAIN][house.entry_id].client.put = put
        await poll(0, **first)
        await house.wait(3)
        return sent
    return begin


def kinds(house):
    return [(e["kind"], e.get("new"), e.get("auto")) for e in house.data["diary"]["events"]]


async def test_hotspot_is_closed_after_a_restart(house, poll, hotspot):
    sent = await hotspot()
    await poll(0, **OPEN)
    await house.wait(4)
    assert not sent
    await house.wait(2)
    assert sent == [(AP, {"enabled": False})]
    await house.wait(5)
    assert len(sent) == 1
    assert kinds(house) == [("hotspot", "enabled", None), ("hotspot", "disabled", True)]


@pytest.mark.parametrize("changed", [
    {"/interfaces/wifi/client": {"enabled": True, "connected_profile_SSID": ""}},
    {"/interfaces/wifi/client/profile": [{"connected": True, "ipv4_setting": {"ip_address": "192.0.2.99"}}]},
    {AP: {}}, {AP: None},
])
async def test_hotspot_stays_open_if_it_may_be_the_only_way(house, poll, hotspot, changed):
    sent = await hotspot()
    await poll(0, **{**OPEN, **changed})
    await house.wait(20)
    assert not sent


async def test_hotspot_stays_open_unless_wanted(house, poll, hotspot):
    sent = await hotspot(close_hotspot=False)
    await poll(0, **OPEN)
    await house.wait(20)
    assert not sent


async def test_hotspot_waits_for_a_steady_connection_and_the_network_setup(hass, aioclient_mock, house, poll, hotspot):
    sent = await hotspot()
    hass.data[DOMAIN][house.entry_id].network_busy = True
    await poll(0, **OPEN)
    await house.wait(20)
    assert not sent
    hass.data[DOMAIN][house.entry_id].network_busy = False
    silence(aioclient_mock, house)
    await house.wait(4)
    await poll(0, **OPEN)
    await house.wait(4)
    assert not sent
    await house.wait(2)
    assert len(sent) == 1


async def test_hotspot_that_refuses_is_asked_once_an_hour(hass, house, poll, hotspot):
    await hotspot()
    tries = []

    async def refuse(*_):
        tries.append(1)
        raise ElliError("no")
    hass.data[DOMAIN][house.entry_id].client.put = refuse
    await poll(0, **OPEN)
    await house.wait(50)
    assert len(tries) == 1
    await house.wait(20)
    assert len(tries) == 2
    await poll(0, **CLOSED)  # by hand
    await house.wait(3)
    assert kinds(house)[-1] == ("hotspot", "disabled", None)


async def test_choose_to_close_the_hotspot(hass, house, ask):
    await house.begin({}, notify=WANTED)
    assert (await ask("diary"))["close_hotspot"] is False
    assert await ask("hotspot/auto", on=True) == {}
    assert (await ask("diary"))["close_hotspot"] is True
    assert house.entry.options["notify"] == WANTED


# ---------- triggers for automations ----------
@pytest.fixture
async def heard(hass, house, poll):
    """Every trigger of the device in an automation."""
    await house.begin({})
    await poll(0, **CLOSED)
    await house.wait(3)
    [device] = dr.async_entries_for_config_entry(dr.async_get(hass), house.entry_id)
    triggers = await async_get_device_automations(hass, DeviceAutomationType.TRIGGER, device.id)
    triggers = [t for t in triggers if t["domain"] == DOMAIN]
    calls = async_mock_service(hass, "test", "automation")
    assert await async_setup_component(hass, "automation", {"automation": [{
        "alias": t["type"], "trigger": {k: v for k, v in t.items() if k != "metadata"},
        "action": {"service": "test.automation", "data": {
            "kind": t["type"], "new": "{{ trigger.event.data.new | default('') }}"}},
    } for t in triggers]})
    await hass.async_block_till_done()
    assert len(triggers) == 5
    return lambda: [(c.data["kind"], c.data["new"]) for c in calls]


async def test_trigger_offline_and_back(aioclient_mock, house, poll, heard):
    silence(aioclient_mock, house)
    await house.wait(5)
    assert heard() == [("offline", "")]
    await poll(0, **CLOSED)
    await house.wait(2)
    assert heard() == [("offline", ""), ("online", "")]


async def test_trigger_restart_once(hass, house, poll, heard):
    await poll(0, **OPEN)  # a power cut: only the hotspot tells
    await house.wait(3)
    assert heard() == [("restarted", "")]
    await poll(0, **CLOSED)
    await house.wait(3)
    get_watch(hass, house.entry_id).restarted(stamp())
    await hass.async_block_till_done()
    await poll(0, **OPEN)  # belongs to that restart
    await house.wait(3)
    assert heard() == [("restarted", "")] * 2


async def test_trigger_firmware_and_address(house, poll, heard):
    profile = [{"connected": True, "ipv4_setting": {"ip_address": "192.0.2.44"}}]
    await poll(0, **{**CLOSED, "/software": {"version": "4.0.0"}, "/interfaces/wifi/client/profile": profile})
    await house.wait(3)
    assert sorted(heard()) == [("address", "192.0.2.44"), ("firmware", "4.0.0")]


def test_every_trigger_has_a_name():
    folder = Path(__file__).parent.parent / "custom_components" / DOMAIN
    for name in ("strings.json", "translations/en.json", "translations/de.json"):
        assert set(json.loads((folder / name).read_text())["device_automation"]["trigger_type"]) == set(HAPPENINGS)


# ---------- repairs ----------
def repairs(hass, ignored=False):
    """What is shown under "Repairs"."""
    return sorted(i.translation_key for i in ir.async_get(hass).issues.values()
                  if i.domain == DOMAIN and i.active and (i.dismissed_version is not None) is ignored)


async def test_repair_offline_without_any_setting(hass, aioclient_mock, house, hems):
    await house.begin({})
    silence(aioclient_mock, house)
    await house.wait(58)
    assert repairs(hass) == []
    await house.wait(5)
    assert repairs(hass) == ["offline"] and not house.shown
    [issue] = [i for i in ir.async_get(hass).issues.values() if i.domain == DOMAIN]
    assert issue.translation_placeholders == {"name": "Garage"} and issue.learn_more_url == "homeassistant://openwallbox"
    await hems([], [])
    await house.wait(1)
    assert repairs(hass) == []


async def test_repair_ignored_stays_ignored_until_it_is_over(hass, aioclient_mock, house, hems):
    await house.begin({})
    silence(aioclient_mock, house)
    await house.wait(63)
    ir.async_ignore_issue(hass, DOMAIN, f"offline_{house.entry_id}", True)
    await hass.config_entries.async_reload(house.entry_id)
    await house.wait(10)
    assert repairs(hass) == [] and repairs(hass, ignored=True) == ["offline"]
    answers(aioclient_mock)
    await house.wait(12)  # until the next try to set it up
    assert repairs(hass, ignored=True) == []
    silence(aioclient_mock, house)
    await house.wait(63)
    assert repairs(hass) == ["offline"]


async def test_repair_energy_manager(hass, aioclient_mock, house, hems):
    await house.begin({})
    await hems(EVCC, [])
    await house.wait(58)
    assert repairs(hass) == []
    await house.wait(4)
    assert repairs(hass) == ["hems"]
    await hems(EVCC, None)  # the wallbox did not say this time
    await house.wait(2)
    assert repairs(hass) == ["hems"]
    silence(aioclient_mock, house)
    await house.wait(5)
    assert repairs(hass) == []  # nobody knows, and soon the wallbox itself is the problem
    await hems([], [])
    await house.wait(70)
    assert repairs(hass) == []


async def test_repair_waits_for_the_start_of_home_assistant(hass, house, hems, hass_storage):
    """An old problem is not shown before it was seen again for a while."""
    await house.begin({})
    await hems(EVCC, [])
    await house.wait(50)
    await hass.config_entries.async_unload(house.entry_id)
    house.freezer.tick(timedelta(hours=8))
    await hass.config_entries.async_setup(house.entry_id)
    await hems(EVCC, [])
    await house.wait(4)
    assert repairs(hass) == []
    await house.wait(3)
    assert repairs(hass) == ["hems"]


async def test_repair_invalid_switches(hass, house, poll):
    on, off = ({f"n{k}": value for k in range(1, 6)} for value in (True, False))
    await house.begin({})
    await poll(4, **{"/evse-settings/dip-switches": {"GroupA": on, "GroupB": on}})
    assert repairs(hass) == []
    await poll(2, **{"/evse-settings/dip-switches": {"GroupA": on, "GroupB": on}})
    assert repairs(hass) == ["dip"]
    await poll(1, **{"/evse-settings/dip-switches": {"GroupA": off, "GroupB": off}})
    assert repairs(hass) == []


@pytest.mark.parametrize("how", ["remove", "disable", "disable while loaded"])
async def test_repairs_go_with_the_wallbox(hass, aioclient_mock, house, hems, how):
    await house.begin({})
    if how == "disable":
        silence(aioclient_mock, house)
        await hass.config_entries.async_reload(house.entry_id)  # keeps trying to set it up
    else:
        await hems(EVCC, [])
    await house.wait(65)
    assert len(repairs(hass)) == 1
    if how == "remove":
        await hass.config_entries.async_remove(house.entry_id)
    else:
        await hass.config_entries.async_set_disabled_by(house.entry_id, ConfigEntryDisabler.USER)
        await house.wait(1)
    assert repairs(hass) == []


def test_repairs_have_texts():
    folder = Path(__file__).parent.parent / "custom_components/openwallbox"
    for name in ("strings.json", "translations/en.json", "translations/de.json"):
        issues = json.loads((folder / name).read_text())["issues"]
        assert set(issues) == set(REPAIRS) and all("{name}" in i["title"] and ("description" in i) is not ("fix_flow" in i) for i in issues.values())
        assert "fix_flow" in issues["hems"]


@pytest.fixture
def fix(hass, house, hems):
    """The message about the energy manager, opened by the user."""
    async def run():
        assert await async_setup_component(hass, "repairs", {})
        await house.begin({})
        await hems(EVCC, [])
        await house.wait(62)
        flows = hass.data["repairs"]["flow_manager"]
        menu = await flows.async_init(DOMAIN, data={"issue_id": f"hems_{house.entry_id}"})
        assert menu["type"] == "menu" and menu["description_placeholders"] == {"name": "Garage"}
        return lambda **choice: flows.async_configure(menu["flow_id"], choice)
    return run


async def test_fix_restarts_after_a_question(hass, aioclient_mock, house, hems, fix):
    answer = await fix()
    aioclient_mock.post(f"{BASE}/sys-settings/reboot", json={})
    sent = lambda: [c for c in aioclient_mock.mock_calls if "reboot" in str(c[1])]
    assert (await answer(next_step_id="restart"))["type"] == "form" and not sent()
    assert (await answer())["type"] == "create_entry" and len(sent()) == 1
    assert repairs(hass) == [] and house.data["diary"]["events"][-1]["kind"] == "reboot"
    await house.wait(4)
    assert repairs(hass) == []  # the energy manager gets its time
    await house.wait(2)
    assert repairs(hass) == ["hems"]  # it did not help


async def test_fix_that_fails_keeps_the_message(hass, aioclient_mock, house, fix):
    answer = await fix()
    await answer(next_step_id="restart")
    aioclient_mock.post(f"{BASE}/sys-settings/reboot", status=500)
    result = await answer()
    assert result["type"] == "abort" and result["reason"] == "failed" and repairs(hass) == ["hems"]
    assert all(e["kind"] != "reboot" for e in house.data["diary"]["events"])


async def test_fix_not_while_the_network_is_changed(hass, house, fix):
    answer = await fix()
    await answer(next_step_id="restart")
    hass.data[DOMAIN][house.entry_id].network_busy = True
    assert (await answer())["reason"] == "busy" and repairs(hass) == ["hems"]


async def test_fix_can_be_ignored(hass, house, fix):
    answer = await fix()
    assert (await answer(next_step_id="ignore"))["reason"] == "ignored"
    await house.wait(5)
    assert repairs(hass) == [] and repairs(hass, ignored=True) == ["hems"]


async def test_sensor_reachable(hass, aioclient_mock, house, poll):
    await house.begin({})
    [name] = [e for e in hass.states.async_entity_ids("binary_sensor")]
    now = lambda: hass.states.get(name).state
    assert now() == "on"
    await poll(1, gone=True)
    assert now() == "on"  # a single missed answer
    await house.wait(2)
    assert now() == "off" and hass.states.get("button.wallbox_neustart").state == "unavailable"
    await poll(0)
    assert now() == "on"
    hass.data[DOMAIN][house.entry_id].client._login_rejected = True
    await poll(3, gone=True)
    assert now() == "unknown"

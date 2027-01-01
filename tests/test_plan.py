"""The charging plan and the prices it follows."""
from datetime import timedelta
from types import SimpleNamespace

import pytest
from homeassistant.core import SupportsResponse
from homeassistant.util import dt as dt_util

from custom_components.openwallbox import manager, tariff, watch as watching

from .test_watch import house  # noqa: F401

H = 3600


def rows(begin, prices, step=H, **names):
    a, b = names.get("start", "start_time"), names.get("price", "price_per_kwh")
    return [{a: dt_util.utc_from_timestamp(begin + i * step).isoformat(), b: p} for i, p in enumerate(prices)]


# ---------- prices ----------
@pytest.mark.parametrize(("names", "unit", "price", "want"), [
    ({}, "€/kWh", 0.25, 0.25), ({"price": "price_ct_per_kwh"}, "ct/kWh", 25, 0.25),
    ({"start": "start", "price": "value"}, "ct/kWh", 25, 0.25), ({"start": "start", "price": "value"}, "EUR/MWh", 250, 0.25),
    ({"start": "startsAt", "price": "total"}, None, 0.25, 0.25), ({"start": "from", "price": "price"}, "EUR/kWh", -0.01, -0.01),
])
def test_known_formats(names, unit, price, want):
    assert tariff.parse(rows(H * 480000, [price], **names), unit) == [(H * 480000, pytest.approx(want))]


@pytest.mark.parametrize("junk", [None, "x", [1, 2], [{"start_time": "x", "price": 1}], [{"start_time": "2027-01-01T00:00:00+00:00", "price": "nan"}], [{}]])
def test_anything_else_is_no_price(junk):
    assert tariff.parse(junk) == []


async def test_today_and_tomorrow_are_one_tariff(hass):
    base = 480000 * H
    hass.states.async_set("sensor.nordpool", "20", {"unit_of_measurement": "ct/kWh", "raw_tomorrow": rows(base + 2 * H, [30, 40], start="start", price="value"), "raw_today": rows(base, [10, 20], start="start", price="value")})
    hass.states.async_set("sensor.other", "1", {"unit_of_measurement": "W"})
    assert [row["id"] for row in tariff.candidates(hass)] == ["sensor.nordpool"]
    found = tariff.Tariff(hass)
    await found.async_refresh("sensor.nordpool", base)
    assert found.hours() == {480000 + i: pytest.approx(p) for i, p in enumerate((0.1, 0.2, 0.3, 0.4))}
    assert found.at(base + H + 5) == pytest.approx(0.2) and found.at(base - 1) is None and found.at(base + 9 * H) is None


async def test_quarters_and_tibber(hass):
    base, asked = 480000 * H, []

    async def prices(call):
        asked.append(call.data)
        return {"prices": {"Zuhause": rows(base, [0.1, 0.2, 0.3, 0.4], step=900, price="price")}}

    hass.services.async_register("tibber", "get_prices", prices, supports_response=SupportsResponse.ONLY)
    assert tariff.candidates(hass) == [{"id": "tibber", "name": "Tibber"}]
    found = tariff.Tariff(hass)
    await found.async_refresh("tibber", base)
    await found.async_refresh("tibber", base + 60)
    assert len(asked) == 1 and found.hours() == {480000: pytest.approx(0.25)} and found.at(base + 1000) == 0.2


# ---------- the plan ----------
class Clock:
    """The linked charging mode of EVCC with a car that takes 11 kW, minute by minute."""

    def __init__(self, hass, watch, freezer):
        self.hass, self.watch, self.freezer, self.modes, self.plugged, self.kw = hass, watch, freezer, [], "on", 11.0
        self.mode, self.meter, self.obeys = "smart", 100.0, True
        hass.services.async_register("select", "select_option", self.choose)

    async def choose(self, call):
        self.modes.append(call.data["option"])
        if self.obeys:
            self.mode = call.data["option"]

    def show(self):
        on = self.mode == "now" and self.plugged == "on"
        self.hass.states.async_set("select.mode", self.mode, {"options": ["off", "smart", "now"]})
        self.hass.states.async_set("sensor.power", str(self.kw * 1000 if on else 0), {"unit_of_measurement": "W"})
        self.hass.states.async_set("sensor.total", str(self.meter), {"unit_of_measurement": "kWh"})
        self.hass.states.async_set("binary_sensor.plug", self.plugged)
        return on

    async def run(self, minutes):
        charged = []
        for _ in range(minutes):
            on = self.show()
            self.watch.sample()
            await self.hass.async_block_till_done()
            charged.append(on)
            self.freezer.tick(timedelta(minutes=1))
            if on:
                self.meter += self.kw / 60
        return charged


START = 1798830000 // H * H  # a full hour


@pytest.fixture
async def clock(hass, entry, freezer):
    freezer.move_to(dt_util.utc_from_timestamp(START))
    hass.config_entries.async_update_entry(entry, options={
        "charge_power": "sensor.power", "total_energy": "sensor.total", "vehicle_connected": "binary_sensor.plug", "charge_mode": "select.mode"})
    await watching.async_start_watch(hass, entry)
    watch = watching.get_watch(hass, entry.entry_id)
    clock = Clock(hass, watch, freezer)
    await clock.run(1)
    freezer.move_to(dt_util.utc_from_timestamp(START))
    yield clock
    await watching.async_stop_watch(hass, entry)


def give(clock, prices):
    clock.watch.tariff.slots = [(START + i * H, p) for i, p in enumerate(prices)]


async def test_cheapest_hours(clock):
    give(clock, [0.4, 0.3, 0.1, 0.5, 0.2, 0.6, 0.6, 0.6])
    clock.watch.plan.start(20, START + 8 * H, 11)
    seen = clock.watch.plan.details()["plan"]
    assert [i for i, hour in enumerate(seen["hours"]) if hour["use"]] == [2, 4] and seen["short"] is None
    assert seen["cost"] == pytest.approx(11 * 0.1 + 9 * 0.2, abs=0.05)
    on = await clock.run(8 * 60)
    hours = {hour for hour in range(8) if sum(on[hour * 60:hour * 60 + 60]) > 2}  # EVCC answers a minute later
    assert hours == {2, 4} and clock.watch.data["plan"]["done"] == pytest.approx(20, abs=0.3)
    assert clock.modes == ["off", "now", "off", "now", "off"]
    clock.plugged = "off"
    await clock.run(3)
    assert clock.watch.data["plan"] is None and clock.mode == "smart"  # as before
    assert clock.watch.data["sessions"][0]["price"] == pytest.approx(0.145, abs=0.01)


async def test_without_prices_at_once(clock):
    clock.watch.plan.start(11, START + 8 * H, 11)
    on = await clock.run(90)
    assert on[2] and not on[-1] and clock.modes == ["now", "off"]


async def test_only_a_part_of_the_dearer_hour(clock):
    give(clock, [0.4, 0.3, 0.5, 0.1, 0.5, 0.5])
    clock.watch.plan.start(12, START + 6 * H, 11)
    on = await clock.run(6 * 60)
    minutes = [sum(on[hour * 60:hour * 60 + 60]) for hour in range(6)]
    assert minutes[1] <= 12 and minutes[3] >= 54 and clock.watch.data["plan"]["done"] == pytest.approx(12, abs=0.3)


async def test_ready_in_time_beats_the_price(clock):
    """The car is slower than expected, so the cheap hour at the end is not enough."""
    give(clock, [0.4, 0.4, 0.4, 0.4, 0.4, 0.1])
    clock.kw = 3.7
    clock.watch.plan.start(11, START + 6 * H, 3.7)
    await clock.run(6 * 60)
    assert clock.watch.data["plan"]["done"] >= 10.9


async def test_too_little_time_is_said(clock):
    clock.watch.plan.start(50, START + 2 * H, 11)
    assert clock.watch.plan.details()["plan"]["short"] == 22


async def test_unknown_hours_count_as_average(clock):
    give(clock, [0.4, 0.2])
    clock.watch.plan.start(10, START + 5 * H, 11)
    assert [hour["use"] for hour in clock.watch.plan.details()["plan"]["hours"]] == [False, True, False, False, False]
    give(clock, [0.4, 0.2, 0.3, 0.01, 0.3])
    assert [hour["use"] for hour in clock.watch.plan.details()["plan"]["hours"]] == [False, False, False, True, False]


async def test_new_prices_change_the_running_hour(clock):
    give(clock, [0.1, 0.2])
    clock.watch.plan.start(10, START + 5 * H, 11)
    assert (await clock.run(10))[-1]
    give(clock, [0.1, 0.2, 0.3, 0.01, 0.3])
    assert not (await clock.run(5))[-1]


async def test_other_mode_chosen_by_hand_counts(clock):
    give(clock, [0.4, 0.3, 0.1, 0.5])
    clock.watch.plan.start(5, START + 4 * H, 11)
    await clock.run(5)
    assert clock.mode == "off"
    clock.mode = "now"
    await clock.run(3)
    assert clock.watch.data["plan"] is None and clock.mode == "now"


async def test_stopped_plan_restores_the_mode(clock):
    give(clock, [0.4, 0.3, 0.1, 0.5])
    clock.watch.plan.start(5, START + 4 * H, 11)
    await clock.run(5)
    await clock.watch.plan.async_end()
    assert clock.mode == "smart" and clock.watch.data["plan"] is None


async def test_no_car_came(clock):
    clock.plugged = "off"
    give(clock, [0.4, 0.3, 0.1])
    clock.watch.plan.start(5, START + 3 * H, 11)
    await clock.run(3 * 60 + 5)
    assert clock.watch.data["plan"] is None and clock.mode == "smart"


async def test_restart_sends_it_again(clock):
    give(clock, [0.4, 0.3, 0.1, 0.5])
    clock.watch.plan.start(5, START + 4 * H, 11)
    await clock.run(5)
    clock.watch.plan.forget()
    clock.modes.clear()
    await clock.run(2)
    assert clock.modes == ["off"]


# ---------- over OpenWallbox's own connection ----------
class Own:
    def __init__(self, measures=True):
        self.sent, self.holding, self.forget, self.measures = [], False, lambda: None, measures
        self.status = SimpleNamespace(connected=True, vehicle_connected=True)

    def observe(self, now):
        pass

    @property
    def watts(self):
        if not self.measures:
            return None
        return 0.0 if self.sent and self.sent[-1] == 0 else 11040.0

    async def async_limit(self, amps):
        self.sent.append(amps)


async def test_own_connection(hass, clock):
    own = hass.data.setdefault(manager.MANAGERS, {})[clock.watch.entry.entry_id] = Own()
    er_entry = clock.watch._foreign
    clock.watch._foreign = lambda key: False  # the linked values are from EVCC
    try:
        give(clock, [0.4, 0.3, 0.1, 0.5])
        clock.watch.data["amps"] = 13
        clock.watch.plan.start(5, START + 4 * H, 11)
        await clock.run(3)
        assert own.sent == [0] and own.holding and clock.watch.plan.details()["way"] == "own"
        await clock.run(4 * 60 - 3)
        assert own.sent == [0, 13, 0] and clock.watch.data["plan"]["done"] == pytest.approx(5, abs=0.3)
        own.status.vehicle_connected = False
        await clock.run(3)
        assert own.sent[-1] == 13 and not own.holding
        session = clock.watch.data["sessions"][-1]
        assert session["est"] is True and "vehicle" not in session and "cost" not in session
    finally:
        clock.watch._foreign = er_entry
        hass.data[manager.MANAGERS].clear()


@pytest.fixture
def blind(hass, clock):
    """A wallbox without a meter, and values linked to EVCC, which does not know it any more."""
    own = hass.data.setdefault(manager.MANAGERS, {})[clock.watch.entry.entry_id] = Own(measures=False)
    clock.watch._foreign = lambda key: False
    yield own
    hass.data[manager.MANAGERS].clear()


async def test_without_a_meter_by_time(clock, blind):
    """11 kWh at 11 kW are an hour and a bit, in the cheapest hours, and nothing gets into the log."""
    give(clock, [0.4, 0.3, 0.1, 0.5])
    clock.watch.plan.start(11, START + 4 * H, 11)
    seen = clock.watch.plan.details()
    assert seen["timed"] and not seen["measured"]
    await clock.run(2 * 60 + 5)
    assert blind.sent == [0, None, 0, None] and 1.5 < clock.watch.data["plan"]["done"] < 3.5  # only minutes of the dearer hour
    await clock.run(115)
    assert blind.sent[-1] == 0 and clock.watch.data["plan"]["done"] == pytest.approx(11, abs=0.3)
    assert clock.watch.data["sessions"] == [] and clock.watch.data["open"] is None and not clock.watch.data["meter"]


async def test_without_a_car_no_time_counts(clock, blind):
    blind.status.vehicle_connected = False
    clock.watch.plan.start(11, START + 4 * H, 11)
    await clock.run(60)
    assert clock.watch.data["plan"]["done"] == 0
    blind.status.vehicle_connected = True
    await clock.run(30)
    assert clock.watch.data["plan"]["done"] == pytest.approx(5.5, abs=0.5)


async def test_no_faster_than_the_limit(clock, blind):
    clock.watch.data["amps"] = 6
    clock.watch.plan.start(11, START + 4 * H, 11)
    assert clock.watch.data["plan"]["kw"] == 4.1


async def test_session_of_evcc_ends_with_the_own_connection(hass, clock):
    clock.mode = "now"
    await clock.run(20)
    assert clock.watch.data["open"]["kwh"] > 2
    hass.data.setdefault(manager.MANAGERS, {})[clock.watch.entry.entry_id] = Own(measures=False)
    clock.watch._foreign = lambda key: False
    clock.watch.sample()
    assert clock.watch.data["open"] is None and len(clock.watch.data["sessions"]) == 1
    hass.data[manager.MANAGERS].clear()


async def test_lost_connection_is_tried_again(hass, clock):
    own = hass.data.setdefault(manager.MANAGERS, {})[clock.watch.entry.entry_id] = Own()
    own.status.connected = False
    clock.watch.plan.start(5, START + 4 * H, 11)
    await clock.run(2)
    assert clock.watch.plan.details()["plan"]["stuck"] and not own.sent
    own.status.connected = True
    await clock.run(2)
    assert own.sent == [None] and not clock.watch.plan.details()["plan"]["stuck"]
    hass.data[manager.MANAGERS].clear()


# ---------- what the page sends ----------
@pytest.fixture
async def send(hass, hass_ws_client, clock):
    from homeassistant.setup import async_setup_component
    from custom_components.openwallbox import commands
    assert await async_setup_component(hass, "websocket_api", {})
    commands.async_register(hass)
    client = await hass_ws_client(hass)

    async def run(name, **data):
        await client.send_json_auto_id({"type": f"openwallbox/{name}", "entry_id": clock.watch.entry.entry_id, **data})
        answer = await client.receive_json()
        return answer["result"] if answer["success"] else answer["error"]["code"]
    return run


async def test_plan_from_the_page(hass, clock, send):
    assert (await send("plan"))["plan"] is None
    saved = await send("plan/save", kwh=12.5, kw=11, until="06:30")
    until = dt_util.as_local(dt_util.utc_from_timestamp(saved["plan"]["until"]))
    assert (until.hour, until.minute) == (6, 30) and 0 < saved["plan"]["until"] - START <= 24 * H
    assert await send("plan/save", kwh=12.5, kw=11, until="25:00") == "invalid_format"
    assert (await send("plan/stop"))["plan"] is None
    hass.states.async_remove("select.mode")
    assert await send("plan/save", kwh=5, kw=11, until="06:30") == {"error": "no_way"}


async def test_tariff_from_the_page(hass, clock, send):
    hass.states.async_set("sensor.epex", "0.3", {"data": rows(START, [0.3, 0.2, 0.1])})
    assert [row["id"] for row in (await send("tariff"))["tariffs"]] == ["sensor.epex"]
    assert await send("tariff/save", tariff="sensor.power") == {"error": "no_sensor"}
    assert await send("tariff/save", tariff="sensor.epex") == {}
    assert clock.watch.entry.options["tariff"] == "sensor.epex" and (await send("plan"))["tariff"] is True
    assert await send("tariff/save", tariff="") == {} and "tariff" not in clock.watch.entry.options
    assert (await send("plan"))["tariff"] is False


async def test_limit_without_a_connection(clock, send):
    assert await send("manager/limit", amps=10) == {"error": "not_connected"}
    assert (await send("manager"))["on"] is False

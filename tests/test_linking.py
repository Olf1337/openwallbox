"""Linking sensors with charging values on the page, and refusing those that measure something else."""
import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import entity_registry as er

from custom_components.openwallbox.const import LINKED, fits
from custom_components.openwallbox.diagnostics import async_get_config_entry_diagnostics
from custom_components.openwallbox.panel import PANEL_PATH

from .conftest import BASE, count
from .test_multiple import PANELS, start, web  # noqa: F401

GOOD = {"charge_power": "sensor.power", "vehicle_soc": "sensor.soc", "session_energy": "sensor.session"}

MORE = {  # what EVCC also has: what it is linked as, state, unit
    "sensor.total": ("total_energy", "4055.7", "kWh"), "sensor.offered": ("charge_current", "16", "A"),
    "sensor.p1": ("current_l1", "15.6", "A"), "sensor.p2": ("current_l2", "15.7", "A"), "sensor.p3": ("current_l3", "15.8", "A"),
    "sensor.phases": ("active_phases", "3", None), "select.car": ("vehicle", "Familienkutsche", None),
    "binary_sensor.plug": ("vehicle_connected", "on", None), "select.mode": ("charge_mode", "smart", None),
}


@pytest.fixture
def sensors(hass):
    for name, value, unit in (
        ("power", "4.27", "W"), ("soc", "64", "%"), ("session", "18.4", "kWh"), ("meter", "4000.5", "kWh"), ("bare", "5", None),
    ):
        hass.states.async_set(f"sensor.{name}", value, {"unit_of_measurement": unit} if unit else {})
    hass.states.async_set("switch.soc", "on")
    for entity_id, value in MORE.items():
        hass.states.async_set(entity_id, value[1], {"unit_of_measurement": value[2]} if value[2] else {})


@pytest.fixture
async def link(hass, entry, sensors, hass_ws_client):
    async def run(entry_id=entry.entry_id, **data):
        client = await hass_ws_client(hass)
        await client.send_json_auto_id({"type": "openwallbox/link", "entry_id": entry_id, **data})
        answer = await client.receive_json()
        await hass.async_block_till_done()
        return answer["result"]["errors"] if answer["success"] else answer["error"]["code"]
    return run


async def test_link_and_unlink(hass, box, entry, web, link):  # noqa: F811
    hass.config_entries.async_update_entry(entry, options={"ct_coils": True})
    await start(hass)
    assert await link(**GOOD) == {}
    assert entry.options == {"ct_coils": True, **GOOD}
    assert hass.data[PANELS][PANEL_PATH].config["boxes"][entry.entry_id] == {**dict.fromkeys(LINKED), "own_manager": False, "ct_coils": True, **GOOD}
    assert await link(charge_power="sensor.power") == {}
    assert entry.options == {"ct_coils": True, "charge_power": "sensor.power"}
    assert await link() == {} and entry.options == {"ct_coils": True}
    assert count(box, "/auth/login") == 1  # no reload


@pytest.mark.parametrize(("data", "errors"), [
    ({"vehicle_soc": "sensor.meter"}, {"vehicle_soc": "wrong_unit"}),  # as a user did
    ({"charge_power": "sensor.session", "session_energy": "sensor.power"}, dict.fromkeys(("charge_power", "session_energy"), "wrong_unit")),
    ({"charge_power": "sensor.gone"}, {"charge_power": "no_sensor"}),
    ({"vehicle_soc": "switch.soc"}, {"vehicle_soc": "no_sensor"}),
    ({"vehicle_soc": "sensor.bare"}, {}),
    ({"charge_mode": "sensor.phases", "vehicle_connected": "switch.soc"}, dict.fromkeys(("vehicle_connected", "charge_mode"), "no_sensor")),
    ({"active_phases": "sensor.power"}, {"active_phases": "wrong_unit"}),
])
async def test_only_sensors_that_fit(hass, box, entry, link, data, errors):
    await start(hass)
    assert await link(**data) == errors
    assert entry.options == ({} if errors else data)


async def test_link_while_the_wallbox_is_off(hass, aioclient_mock, entry, web, link):  # noqa: F811
    aioclient_mock.post(f"{BASE}/auth/login", exc=TimeoutError())
    await start(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert await link(**GOOD) == {}
    assert hass.data[PANELS][PANEL_PATH].config["boxes"][entry.entry_id]["vehicle_soc"] == "sensor.soc"


async def test_only_admins_and_known_wallboxes(hass, box, entry, link, hass_admin_user):
    await start(hass)
    assert await link(entry_id="gibt-es-nicht") == "not_found"
    hass_admin_user.groups = []
    assert await link(**GOOD) == "unauthorized" and entry.options == {}


async def test_everything_evcc_has(hass, box, entry, web, link):  # noqa: F811
    everything = {**GOOD, **{key: entity_id for entity_id, (key, *_) in MORE.items()}}
    assert set(everything) == set(LINKED)
    await start(hass)
    assert await link(**everything) == {} and entry.options == everything
    assert hass.data[PANELS][PANEL_PATH].config["boxes"][entry.entry_id] == {"own_manager": False, "ct_coils": False, **everything}
    linked = (await async_get_config_entry_diagnostics(hass, entry))["linked_sensors"]
    assert linked["charge_mode"]["state"] == "smart" and linked["current_l1"] == {"state": "15.6", "unit": "A"}
    assert "Familienkutsche" not in str(linked)


async def test_just_enabled_sensor_has_no_state_yet(hass, box, entry, link):
    await start(hass)
    known = er.async_get(hass).async_get_or_create("sensor", "evcc_intg", "p1", unit_of_measurement="A").entity_id
    assert hass.states.get(known) is None
    assert await link(current_l1=known) == {} and entry.options == {"current_l1": known}
    assert await link(charge_power=known) == {"charge_power": "wrong_unit"}


async def test_dialog_asks_only_for_coils_and_keeps_the_links(hass, box, entry):
    hass.config_entries.async_update_entry(entry, options=GOOD)
    await start(hass)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert [str(key) for key in flow["data_schema"].schema] == ["ct_coils"]
    result = await hass.config_entries.options.async_configure(flow["flow_id"], {"ct_coils": True})
    assert result["type"] == "create_entry" and entry.options == {"ct_coils": True, **GOOD}


@pytest.mark.parametrize(("key", "unit", "ok"), [
    ("vehicle_soc", "%", True), ("vehicle_soc", "kWh", False), ("vehicle_soc", "°C", False), ("vehicle_soc", None, True),
    ("charge_power", "kW", True), ("charge_power", "kWh", False), ("session_energy", "Wh", True), ("session_energy", "%", False),
    ("active_phases", None, True), ("active_phases", "A", False), ("charge_mode", None, True), ("current_l1", "mA", False),
])
def test_fits(key, unit, ok):
    assert fits(key, unit) is ok

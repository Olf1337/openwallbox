"""Several wallboxes side by side, the linked sensors and the page in the sidebar."""
from unittest.mock import AsyncMock, Mock

import pytest
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL, UrlManager
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.openwallbox.const import DOMAIN
from custom_components.openwallbox.panel import PANEL_PATH

from .conftest import BASE, HOST, RESPONSES, count

HOST2 = "192.0.2.11"
BASE2 = f"https://{HOST2}/api/v1"
PANELS = "frontend_panels"


@pytest.fixture
def box2(box):
    """A second wallbox with its own serial number and password."""
    box.post(f"{BASE2}/auth/login", json={"access_token": "b1", "refresh_token": "s1"})
    for path, body in RESPONSES.items():
        if path == "/sys-information":
            body = {**body, "commboard_serial_number": "COMM2"}
        box.get(f"{BASE2}{path}", json=body)
    return box


@pytest.fixture
def entry2(hass):
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="COMM2", title="Carport",
        data={"name": "Carport", "host": HOST2, "password": "other"},
    )
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
def web(hass):
    """Pretend that the web interface runs."""
    hass.config.components.add("frontend")
    hass.http = Mock(async_register_static_paths=AsyncMock())
    hass.data[DATA_EXTRA_MODULE_URL] = UrlManager(lambda change, url: None, [])
    return hass.http


async def start(hass):
    """Set up all wallboxes, like a start of Home Assistant."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.NOT_LOADED:
            await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def add(hass, **data):
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], data)
    await hass.async_block_till_done()
    return flow, result


async def test_two_wallboxes_are_separate_devices(hass, box2, entry, entry2):
    await start(hass)
    names = {d.name for d in dr.async_get(hass).devices.values()}
    assert names == {"Wallbox", "Carport"}  # entries from before 0.2 have no name
    assert len(hass.states.async_entity_ids("button")) == 2


async def test_command_reaches_only_its_wallbox(hass, box2, entry, entry2):
    await start(hass)
    box2.post(f"{BASE2}/sys-settings/reboot", json={})
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.carport_reboot"}, blocking=True
    )
    posts = [str(c[1]) for c in box2.mock_calls if str(c[1]).endswith("/reboot")]
    assert posts == [f"{BASE2}/sys-settings/reboot"]


async def test_one_wallbox_down_leaves_the_other_running(hass, box, entry, entry2):
    box.post(f"{BASE2}/auth/login", exc=TimeoutError)
    await start(hass)
    assert entry.state is ConfigEntryState.LOADED
    assert entry2.state is ConfigEntryState.SETUP_RETRY


async def test_add_second_wallbox(hass, box2, entry):
    await start(hass)
    flow, result = await add(hass, name="Carport", host=HOST2, password="other")
    suggested = {str(k): (k.description or {}).get("suggested_value") for k in flow["data_schema"].schema}
    assert suggested["name"] == "Wallbox 2"
    assert result["type"] == "create_entry"
    assert len(hass.config_entries.async_entries(DOMAIN)) == 2


async def test_same_address_costs_no_login(hass, box, entry):
    _, result = await add(hass, name="Again", host=HOST, password="maybe wrong")
    assert result["reason"] == "already_configured"
    assert count(box, "/auth/login") == 0


async def test_same_wallbox_at_another_address(hass, box, entry):
    box.post(f"{BASE2}/auth/login", json={"access_token": "b1"})
    box.get(f"{BASE2}/sys-information", json=RESPONSES["/sys-information"])
    _, result = await add(hass, name="Again", host=HOST2, password="secret")
    assert result["reason"] == "already_configured"


async def test_rejected_password_is_not_filled_in_again(hass, aioclient_mock):
    aioclient_mock.post(f"{BASE}/auth/login", status=401)
    _, result = await add(hass, name="Garage", host=HOST, password="wrong")
    suggested = {str(k): (k.description or {}).get("suggested_value") for k in result["data_schema"].schema}
    assert suggested == {"name": "Garage", "host": HOST, "password": None, "ct_coils": False}


async def test_one_page_for_all_wallboxes(hass, box2, entry, entry2, web):
    await start(hass)
    panel = hass.data[PANELS][PANEL_PATH]
    assert set(panel.config["boxes"]) == {entry.entry_id, entry2.entry_id}
    assert "password" not in str(panel.config) and HOST not in str(panel.config)
    web.async_register_static_paths.assert_awaited_once()
    [card] = hass.data[DATA_EXTRA_MODULE_URL].urls  # the dashboard card, once for both
    assert card.startswith("/openwallbox_static/openwallbox-card.js?v=")

    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert set(hass.data[PANELS][PANEL_PATH].config["boxes"]) == {entry2.entry_id}

    await hass.config_entries.async_remove(entry2.entry_id)
    await hass.async_block_till_done()
    assert PANEL_PATH not in hass.data[PANELS]
    assert not hass.data[DATA_EXTRA_MODULE_URL].urls


async def test_reload_does_not_restart_the_page(hass, box, entry, web):
    await start(hass)
    panel = hass.data[PANELS][PANEL_PATH]
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.data[PANELS][PANEL_PATH] is panel


async def test_link_sensors(hass, box, entry, web):
    await start(hass)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        flow["flow_id"], {"charge_power": "sensor.evcc_garage_power"}
    )
    await hass.async_block_till_done()
    linked = hass.data[PANELS][PANEL_PATH].config["boxes"][entry.entry_id]
    assert linked == {
        "charge_power": "sensor.evcc_garage_power", "vehicle_soc": None, "session_energy": None, "ct_coils": False,
    }
    assert count(box, "/auth/login") == 1  # no reload, so no new login

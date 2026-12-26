"""Phase currents exist only for a wallbox with measuring coils."""
import pytest
from homeassistant.helpers import entity_registry as er

from custom_components.openwallbox.const import DOMAIN
from custom_components.openwallbox.panel import PANEL_PATH

from .conftest import HOST, count
from .test_multiple import PANELS, add, start, web  # noqa: F401


def phases(hass, entry) -> list[str]:
    found = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    return sorted(e.entity_id for e in found if "_ct_l" in e.unique_id)


async def choose(hass, entry, **options):
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(flow["flow_id"], options)
    await hass.async_block_till_done()


@pytest.mark.parametrize(("answer", "sensors"), [({}, 0), ({"ct_coils": False}, 0), ({"ct_coils": True}, 3)])
async def test_setup_asks_for_the_coils(hass, box, web, answer, sensors):  # noqa: F811
    _, result = await add(hass, name="Garage", host=HOST, password="secret", **answer)
    await hass.async_block_till_done()
    entry = result["result"]
    assert dict(entry.data) == {"name": "Garage", "host": HOST, "password": "secret"}
    assert entry.options == {"ct_coils": bool(sensors)}
    assert len(phases(hass, entry)) == sensors
    assert hass.data[PANELS][PANEL_PATH].config["boxes"][entry.entry_id]["ct_coils"] is bool(sensors)


async def test_older_entry_keeps_its_sensors_until_the_user_decides(hass, box, entry, web):  # noqa: F811
    await start(hass)
    assert len(phases(hass, entry)) == 3
    assert hass.data[PANELS][PANEL_PATH].config["boxes"][entry.entry_id]["ct_coils"] is False

    await choose(hass, entry, ct_coils=False)
    assert phases(hass, entry) == []
    assert not [s for s in hass.states.async_entity_ids("sensor") if "_ct_" in s]
    assert len(hass.states.async_entity_ids("sensor")) == 11
    assert count(box, "/auth/login") == 1  # switching off needs no reload, so no login


async def test_coils_added_later_bring_the_same_sensors_back(hass, box, entry):
    hass.config_entries.async_update_entry(entry, options={"vehicle_soc": "sensor.car"})
    await start(hass)
    before = phases(hass, entry)
    er.async_get(hass).async_update_entity(before[0], new_entity_id="sensor.my_l1")
    await choose(hass, entry, ct_coils=False)
    await choose(hass, entry, ct_coils=True)
    assert phases(hass, entry) == sorted(["sensor.my_l1", *before[1:]])
    assert hass.states.get("sensor.my_l1").state == "0.24"
    assert entry.options == {"ct_coils": True, "vehicle_soc": "sensor.car"}


async def test_saving_the_coils_again_costs_no_login(hass, box, entry):
    hass.config_entries.async_update_entry(entry, options={"ct_coils": True})
    await start(hass)
    await choose(hass, entry, ct_coils=True)
    assert count(box, "/auth/login") == 1 and len(phases(hass, entry)) == 3

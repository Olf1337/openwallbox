"""Change the address or the password of a wallbox that is already set up."""
import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import entity_registry as er

from custom_components.openwallbox.const import DOMAIN

from .conftest import BASE, HOST, RESPONSES, count
from .test_multiple import BASE2, HOST2, box2, entry2, start  # noqa: F401

MOVED = "192.0.2.99"
MOVED_BASE = f"https://{MOVED}/api/v1"


@pytest.fixture
def moved(box):
    """The wallbox COMM1 now also answers at a new address."""
    box.post(f"{MOVED_BASE}/auth/login", json={"access_token": "m1", "refresh_token": "n1"})
    for path, body in RESPONSES.items():
        box.get(f"{MOVED_BASE}{path}", json=body)
    return box


def logins(mock, base) -> list[str]:
    """The passwords sent to this address."""
    return [c[2]["password"] for c in mock.mock_calls if str(c[1]) == f"{base}/auth/login"]


async def submit(hass, entry, flow=None, **data):
    flow = flow or await entry.start_reconfigure_flow(hass)
    assert flow["step_id"] == "reconfigure"
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], data)
    await hass.async_block_till_done()
    return result


async def test_form_shows_the_address_but_never_the_password(hass, box, entry):
    flow = await entry.start_reconfigure_flow(hass)
    suggested = {str(k): (k.description or {}).get("suggested_value") for k in flow["data_schema"].schema}
    assert suggested == {"host": HOST, "password": None}


async def test_new_address_keeps_password_entities_and_links(hass, moved, entry):
    hass.config_entries.async_update_entry(entry, options={"charge_power": "sensor.p"})
    await start(hass)
    before = {e.entity_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}
    result = await submit(hass, entry, host=f" {MOVED} ")
    assert result["reason"] == "reconfigure_successful"
    assert dict(entry.data) == {"host": MOVED, "password": "secret"}
    assert entry.unique_id == "COMM1" and entry.options == {"charge_power": "sensor.p"}
    assert entry.state is ConfigEntryState.LOADED
    after = {e.entity_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}
    assert after == before
    assert set(logins(moved, MOVED_BASE)) == {"secret"}


async def test_works_while_the_old_address_is_dead(hass, moved, entry):
    moved.clear_requests()
    moved.post(f"{BASE}/auth/login", exc=TimeoutError)
    moved.post(f"{MOVED_BASE}/auth/login", json={"access_token": "m1"})
    for path, body in RESPONSES.items():
        moved.get(f"{MOVED_BASE}{path}", json=body)
    await start(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert (await submit(hass, entry, host=MOVED))["reason"] == "reconfigure_successful"
    assert entry.state is ConfigEntryState.LOADED


async def test_new_password_settles_a_pending_reauth(hass, box, entry):
    box.clear_requests()
    box.post(f"{BASE}/auth/login", status=401)
    await start(hass)
    assert [f["context"]["source"] for f in hass.config_entries.flow.async_progress()] == ["reauth"]
    box.clear_requests()
    box.post(f"{BASE}/auth/login", json={"access_token": "a1", "refresh_token": "r1"})
    for path, body in RESPONSES.items():
        box.get(f"{BASE}{path}", json=body)
    result = await submit(hass, entry, host=HOST, password="new")
    assert result["reason"] == "reconfigure_successful"
    assert entry.data["password"] == "new"
    assert entry.state is ConfigEntryState.LOADED
    assert not hass.config_entries.flow.async_progress()


async def test_nothing_changed_costs_no_login(hass, box, entry):
    assert (await submit(hass, entry, host=HOST))["reason"] == "nothing_changed"
    assert count(box, "/auth/login") == 0


async def test_same_wrong_password_is_sent_only_once(hass, box, entry):
    box.clear_requests()
    box.post(f"{BASE}/auth/login", status=401)
    result = await submit(hass, entry, host=HOST, password="wrong")
    assert result["errors"] == {"base": "invalid_auth"}
    result = await submit(hass, entry, result, host=HOST, password="wrong")
    assert result["errors"] == {"base": "invalid_auth"}
    assert count(box, "/auth/login") == 1
    assert entry.data["password"] == "secret"


async def test_unreachable_address_changes_nothing(hass, box, entry):
    box.post(f"{MOVED_BASE}/auth/login", exc=TimeoutError)
    result = await submit(hass, entry, host=MOVED)
    assert result["errors"] == {"base": "cannot_connect"}
    assert entry.data["host"] == HOST


async def test_another_wallbox_at_the_address_is_refused(hass, box2, entry):  # noqa: F811
    result = await submit(hass, entry, host=HOST2)
    assert result["errors"] == {"host": "wrong_wallbox"}
    assert entry.data["host"] == HOST


async def test_address_of_a_running_wallbox_costs_no_login(hass, box2, entry, entry2):  # noqa: F811
    await start(hass)
    box2.mock_calls.clear()
    result = await submit(hass, entry, host=HOST2)
    assert result["errors"] == {"host": "address_in_use"}
    assert not logins(box2, BASE2)


async def test_two_wallboxes_that_swapped_addresses(hass, aioclient_mock, entry, entry2):  # noqa: F811
    """After a router restart each one has the address of the other, so both logins fail at first."""
    def serve(base, serial):
        aioclient_mock.post(f"{base}/auth/login", json={"access_token": serial})
        for path, body in RESPONSES.items():
            if path == "/sys-information":
                body = {**body, "commboard_serial_number": serial}
            aioclient_mock.get(f"{base}{path}", json=body)

    for base in (BASE, BASE2):
        aioclient_mock.post(f"{base}/auth/login", status=401)
    await start(hass)
    aioclient_mock.clear_requests()
    serve(BASE, "COMM2")
    serve(BASE2, "COMM1")
    assert (await submit(hass, entry, host=HOST2))["reason"] == "reconfigure_successful"
    assert (await submit(hass, entry2, host=HOST))["reason"] == "reconfigure_successful"
    assert entry.data["host"] == HOST2 and entry.state is ConfigEntryState.LOADED
    assert entry2.data["host"] == HOST and entry2.state is ConfigEntryState.LOADED
    assert not hass.config_entries.flow.async_progress()


async def test_wallbox_without_serial_number_moves_with_its_address(hass, moved, entry):
    hass.config_entries.async_update_entry(entry, unique_id=HOST)
    assert (await submit(hass, entry, host=MOVED))["reason"] == "reconfigure_successful"
    assert entry.unique_id == MOVED

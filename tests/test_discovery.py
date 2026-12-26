"""Wallboxes that announce themselves in the network (mDNS, for energy managers)."""
from fnmatch import fnmatch
from ipaddress import ip_address

import pytest
from homeassistant.config_entries import SOURCE_IGNORE, ConfigEntryState
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from homeassistant.loader import async_get_integration
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.openwallbox.const import DOMAIN

from .conftest import BASE, HOST, RESPONSES, count
from .test_multiple import HOST2, add, box2, entry2, start, web  # noqa: F401

LOGIN = {"name": "Garage", "password": "secret", "ct_coils": False}


async def announce(hass, host=HOST, serial="COMM1"):
    address = ip_address(host)
    info = ZeroconfServiceInfo(
        ip_address=address, ip_addresses=[address], port=4712, hostname=f"wallbox-{serial}.local.", type="_ship._tcp.local.",
        name=f"Elli-Wallbox-{serial}._ship._tcp.local.", properties={"brand": "Elli", "model": "Wallbox"},
    )
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "zeroconf"}, data=info)
    await hass.async_block_till_done()
    return result


def waiting(hass):
    return hass.config_entries.flow.async_progress_by_handler(DOMAIN)


def offline(mock, host=HOST):
    """No wallbox at this address any more; the same one answers at HOST2."""
    mock.clear_requests()
    mock.post(f"https://{host}/api/v1/auth/login", exc=TimeoutError)
    mock.post(f"https://{host}/api/v1/auth/refresh", exc=TimeoutError)
    mock.post(f"https://{HOST2}/api/v1/auth/login", json={"access_token": "a2", "refresh_token": "r2"})
    for path, body in RESPONSES.items():
        mock.get(f"https://{host}/api/v1{path}", exc=TimeoutError)
        mock.get(f"https://{HOST2}/api/v1{path}", json=body)


async def test_manifest_matches_wallboxes_only(hass):
    [matcher] = (await async_get_integration(hass, DOMAIN)).manifest["zeroconf"]
    assert matcher["type"] == "_ship._tcp.local."
    assert fnmatch("elli-wallbox-2116a1b3xx._ship._tcp.local.", matcher["name"])  # Home Assistant compares in lower case
    assert not fnmatch("evcc_hems_01._ship._tcp.local.", matcher["name"])


async def test_set_up_a_found_wallbox(hass, box):
    form = await announce(hass)
    assert form["step_id"] == "discovered" and form["description_placeholders"] == {"host": HOST, "serial": "COMM1"}
    assert {str(key) for key in form["data_schema"].schema} == {"name", "password", "ct_coils"}
    assert waiting(hass)[0]["context"]["title_placeholders"] == {"name": "Wallbox COMM1"}
    assert box.mock_calls == []  # nothing is sent before the user enters the password

    result = await hass.config_entries.flow.async_configure(form["flow_id"], LOGIN)
    await hass.async_block_till_done()
    entry = result["result"]
    assert (entry.unique_id, entry.title, entry.state) == ("COMM1", "Garage", ConfigEntryState.LOADED)
    assert entry.data == {"name": "Garage", "host": HOST, "password": "secret"} and entry.options == {"ct_coils": False}


async def test_wrong_password_costs_one_attempt_and_is_not_filled_in(hass, aioclient_mock):
    aioclient_mock.post(f"{BASE}/auth/login", status=401)
    form = await announce(hass)
    result = await hass.config_entries.flow.async_configure(form["flow_id"], LOGIN)
    suggested = {str(k): (k.description or {}).get("suggested_value") for k in result["data_schema"].schema}
    assert result["errors"] == {"base": "invalid_auth"} and suggested["password"] is None and suggested["name"] == "Garage"
    assert count(aioclient_mock, "/auth/login") == 1


async def test_found_wallbox_can_also_be_added_by_hand(hass, box):
    await announce(hass)
    _, result = await add(hass, host=HOST, **LOGIN)
    assert result["type"] == "create_entry" and waiting(hass) == []


async def test_announced_twice_is_shown_once(hass, box):
    await announce(hass)
    assert (await announce(hass))["reason"] == "already_in_progress" and len(waiting(hass)) == 1


async def test_ipv6_only(hass):
    assert (await announce(hass, "fe80::1"))["reason"] == "no_ipv4"


@pytest.mark.parametrize("unique_id", ["COMM1", HOST])  # without a serial number a wallbox is known by its address
async def test_configured_wallbox_is_not_offered(hass, box, unique_id):
    entry = MockConfigEntry(domain=DOMAIN, unique_id=unique_id, data={"host": HOST, "password": "secret"})
    entry.add_to_hass(hass)
    await start(hass)
    before = len(box.mock_calls)
    assert (await announce(hass))["reason"] == "already_configured"
    assert len(box.mock_calls) == before


async def test_reachable_wallbox_keeps_its_address(hass, box, entry):
    """With cable and Wi-Fi it announces two."""
    await start(hass)
    assert (await announce(hass, HOST2))["reason"] == "already_configured"
    assert entry.data["host"] == HOST and count(box, "/auth/login") == 1


async def test_new_address_is_taken_over(hass, box, entry):
    await start(hass)
    offline(box)
    assert (await announce(hass, HOST2))["reason"] == "already_configured"
    assert entry.data == {"host": HOST2, "password": "secret"} and entry.state is ConfigEntryState.LOADED


async def test_new_address_after_a_failed_start(hass, aioclient_mock, entry):
    offline(aioclient_mock)
    await start(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    await announce(hass, HOST2)
    assert entry.data["host"] == HOST2 and entry.state is ConfigEntryState.LOADED


async def test_refused_password_is_not_sent_to_a_new_address(hass, aioclient_mock, entry):
    aioclient_mock.post(f"{BASE}/auth/login", status=401)
    await start(hass)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    before = len(aioclient_mock.mock_calls)
    await announce(hass, HOST2)
    assert entry.data["host"] == HOST and len(aioclient_mock.mock_calls) == before


async def test_running_network_change_is_left_alone(hass, box, entry):
    await start(hass)
    offline(box)
    hass.data[DOMAIN][entry.entry_id].network_busy = True
    await announce(hass, HOST2)
    assert entry.data["host"] == HOST


async def test_ignored_wallbox_stays_off_the_page(hass, box, entry, web):  # noqa: F811
    MockConfigEntry(domain=DOMAIN, unique_id="COMM2", source=SOURCE_IGNORE, data={}).add_to_hass(hass)
    await start(hass)
    assert (await announce(hass, HOST2, "COMM2"))["reason"] == "already_configured"
    assert set(hass.data["frontend_panels"]["openwallbox"].config["boxes"]) == {entry.entry_id}
    form = await announce(hass, HOST2, "COMM3")
    names = [k.description["suggested_value"] for k in form["data_schema"].schema if str(k) == "name"]
    assert names == ["Wallbox 2"]
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert "openwallbox" not in hass.data["frontend_panels"]

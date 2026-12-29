"""Setup, config flow, reauth, commands and entity states inside Home Assistant."""
import json
from pathlib import Path

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from custom_components.openwallbox.config_flow import STEP_DISCOVERED, STEP_RECONFIGURE, STEP_USER
from custom_components.openwallbox.const import DOMAIN, REQUEST_TIMEOUT

from .conftest import BASE, HOST, RESPONSES, count

INTEGRATION = Path(__file__).parent.parent / "custom_components" / DOMAIN


async def setup(hass, entry):
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def entity_id(hass, platform, key):
    return er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"COMM1_{key}")


async def test_sensor_states(hass, box, entry):
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    expected = {
        "firmware": "1.2.3", "wlan": "disabled", "eebus": "not_paired",
        "cellular": "disabled", "max_current_3p": "10.0", "ct_l1": "0.24",
        "ct_l2": "1.0", "ct_l3": "unknown",
    }
    states = {k: hass.states.get(entity_id(hass, "sensor", k)).state for k in expected}
    assert states == expected


async def test_user_flow(hass, box):
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"name": "Garage", "host": HOST, "password": "secret"}
    )
    await hass.async_block_till_done()
    assert result["type"] == "create_entry"
    assert result["title"] == "Garage"
    assert result["result"].unique_id == "COMM1"


async def test_wrong_password_then_reauth(hass, box, entry):
    box.clear_requests()
    box.post(f"{BASE}/auth/login", status=401)
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert count(box, "/auth/login") == 1
    flows = hass.config_entries.flow.async_progress()
    assert [f["context"]["source"] for f in flows] == ["reauth"]

    result = await hass.config_entries.flow.async_configure(
        flows[0]["flow_id"], {"password": "still wrong"}
    )
    assert result["errors"] == {"base": "invalid_auth"}


async def test_reauth_success_reloads(hass, box, entry):
    await setup(hass, entry)
    flow = await entry.start_reauth_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"password": "new"}
    )
    await hass.async_block_till_done()
    assert result["reason"] == "reauth_successful"
    assert entry.data["password"] == "new"
    assert entry.state is ConfigEntryState.LOADED


async def test_commands_do_not_repeat_rejected_login(hass, box, entry):
    """The original lockout bug: each button press sent another login."""
    await setup(hass, entry)
    box.clear_requests()
    box.post(f"{BASE}/auth/refresh", status=401)
    box.post(f"{BASE}/auth/login", status=401)
    entry_client = hass.data[DOMAIN][entry.entry_id].client
    entry_client._access_exp = 0
    button = entity_id(hass, "button", "reboot")
    for _ in range(6):
        with pytest.raises(HomeAssistantError):
            await hass.services.async_call(
                "button", "press", {"entity_id": button}, blocking=True
            )
    await hass.async_block_till_done()
    assert count(box, "/auth/login") == 1
    assert len(hass.config_entries.flow.async_progress()) == 1


async def test_select_sends_full_profile(hass, box, entry):
    await setup(hass, entry)
    box.put(f"{BASE}/sys-settings/profile", json={})
    await hass.services.async_call(
        "select", "select_option",
        {"entity_id": entity_id(hass, "select", "language"), "option": "English"},
        blocking=True,
    )
    puts = [call for call in box.mock_calls if call[0].upper() == "PUT"]
    assert puts[0][2] == {"language_id": 2, "temperature_unit_id": 1}


@pytest.mark.parametrize(
    ("answer", "sent"),
    [
        ({"json": {"language_id": 1, "temperature_unit_id": 2}}, [{"language_id": 2, "temperature_unit_id": 2}]),
        ({"json": {"language_id": 1}}, []),
        ({"status": 404}, []),
        ({"status": 500}, []),
    ],
)
async def test_select_reads_the_other_setting_right_before_writing(hass, box, entry, answer, sent):
    """The last poll does not count: the other setting may have changed since, or was not read at all."""
    await setup(hass, entry)
    language = entity_id(hass, "select", "language")
    responses = {path: {"json": value} for path, value in RESPONSES.items()}
    box.clear_requests()
    for path, response in (responses | {"/sys-settings/profile": answer}).items():
        box.get(f"{BASE}{path}", **response)
    box.put(f"{BASE}/sys-settings/profile", json={})
    call = hass.services.async_call(
        "select", "select_option", {"entity_id": language, "option": "English"}, blocking=True
    )
    if sent:
        await call
    else:
        with pytest.raises(HomeAssistantError):
            await call
    assert [call[2] for call in box.mock_calls if call[0].upper() == "PUT"] == sent


async def test_reading_before_writing_keeps_the_time_limit(hass, box, entry, monkeypatch):
    """A wallbox that stops answering must not leave the select hanging."""
    await setup(hass, entry)
    client, seen = hass.data[DOMAIN][entry.entry_id].client, []
    request = client._request

    async def spy(method, path, json=None, timeout=REQUEST_TIMEOUT):
        seen.append((method, path, timeout))
        return await request(method, path, json, timeout)

    monkeypatch.setattr(client, "_request", spy)
    box.put(f"{BASE}/sys-settings/profile", json={})
    await hass.services.async_call(
        "select", "select_option", {"entity_id": entity_id(hass, "select", "language"), "option": "English"}, blocking=True
    )
    assert [call for call in seen if call[1] == "/sys-settings/profile"][:2] == [
        ("GET", "/sys-settings/profile", REQUEST_TIMEOUT), ("PUT", "/sys-settings/profile", REQUEST_TIMEOUT)]


@pytest.mark.parametrize("schema", [STEP_USER, STEP_DISCOVERED, STEP_RECONFIGURE])
def test_password_is_hidden_while_typing(schema):
    assert schema.schema["password"].config["type"] == "password"


async def test_password_is_hidden_when_asked_again(hass, box, entry):
    await setup(hass, entry)
    flow = await entry.start_reauth_flow(hass)
    assert flow["data_schema"].schema["password"].config["type"] == "password"


def test_translations_have_the_same_keys():
    def keys(node):
        return {k: keys(v) for k, v in node.items()} if isinstance(node, dict) else None

    strings = json.loads((INTEGRATION / "strings.json").read_text())
    for language in ("de", "en"):
        translated = json.loads((INTEGRATION / "translations" / f"{language}.json").read_text())
        assert keys(translated) == keys(strings), language

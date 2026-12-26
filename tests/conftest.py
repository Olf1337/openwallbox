"""Shared fixtures: a fake wallbox behind Home Assistant's aiohttp mock."""
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.openwallbox.const import DOMAIN
from custom_components.openwallbox.diagnostics import _PROBES

HOST = "192.0.2.10"
BASE = f"https://{HOST}/api/v1"

RESPONSES = {
    "/sys-information": {
        "commboard_serial_number": "COMM1",
        "powerboard_serial_number": "POWER1",
    },
    "/sys-settings/profile/languages": [{"id": 1, "code": "de"}, {"id": 2, "code": "en"}],
    "/sys-settings/profile/temperature-units": [{"id": 1, "unit": "C"}, {"id": 2, "unit": "F"}],
    "/software": {"version": "1.2.3"},
    "/interfaces/wifi/client": {"enabled": False},
    "/interfaces/wifi/client/profile": [],
    "/interfaces/ethernet": {},
    "/interfaces/ethernet/profile": {},
    "/interfaces/cellular": {"enabled": False},
    "/interfaces/wifi/ap/installer": {},
    "/eebus-settings/paired-devices": [],
    "/evse-settings/dip-switches": {"GroupB": {"n1": 1, "n2": 0, "n3": 1, "n4": 0, "n5": 0}},
    "/evse-settings/phases": {"num_phases": 3},
    "/evse-settings/ct-coil-measured-current": {"CT1": "0.24 A", "CT2": 1, "CT3": "INVALID"},
    "/sys-settings/profile": {"language_id": 1, "temperature_unit_id": 1},
}


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations):
    """Let Home Assistant load custom_components/."""


@pytest.fixture
def box(aioclient_mock):
    """A wallbox that accepts the login and answers every endpoint."""
    aioclient_mock.post(
        f"{BASE}/auth/login", json={"access_token": "a1", "refresh_token": "r1"}
    )
    for path, body in RESPONSES.items():
        aioclient_mock.get(f"{BASE}{path}", json=body)
    no_probes(aioclient_mock)
    return aioclient_mock


def no_probes(mock, skip: int = 0) -> None:
    """The endpoints only the diagnostics try do not exist."""
    for path in _PROBES[skip:]:
        mock.get(f"{BASE}{path}", status=404)


@pytest.fixture
def entry(hass):
    """A configured, not yet loaded wallbox."""
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="COMM1", data={"host": HOST, "password": "secret"}
    )
    entry.add_to_hass(hass)
    return entry


def count(mock, path: str) -> int:
    """How many requests hit this API path."""
    return sum(str(call[1]) == f"{BASE}{path}" for call in mock.mock_calls)

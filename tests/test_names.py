"""Wallboxes take the name of their charging point in EVCC."""
import pytest
from homeassistant.helpers import device_registry as dr, entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.openwallbox.const import DOMAIN

from .conftest import count
from .test_linking import link, sensors  # noqa: F401
from .test_multiple import start


@pytest.fixture
def point(hass):
    evcc = MockConfigEntry(domain="evcc_intg", title="evcc")
    evcc.add_to_hass(hass)

    def make(title, word="Ladepunkt", extra=""):
        slug = title.lower().replace(" ", "_").replace("ü", "u")
        device = dr.async_get(hass).async_get_or_create(
            config_entry_id=evcc.entry_id, identifiers={("evcc_intg", f"did_http_192_0_2_1_7070_{slug}")},
            name=f"evcc - {word} {title} [evcc]{extra}",
        )
        sensor = er.async_get(hass).async_get_or_create(
            "sensor", "evcc_intg", f"{slug}_chargepower", device_id=device.id, unit_of_measurement="kW",
        ).entity_id
        hass.states.async_set(sensor, "4.2", {"unit_of_measurement": "kW"})
        return sensor
    return make


def shown(hass, entry):
    device, = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    return entry.title, device.name


@pytest.mark.parametrize(("title", "word", "extra"), [
    ("Garage", "Ladepunkt", ""), ("Tür links", "Point de charge", ""), ("Garage 2", "Ladepunkt", " (deaktiviert)"),
])
async def test_name_from_evcc(hass, box, entry, link, point, title, word, extra):  # noqa: F811
    await start(hass)
    assert await link(charge_power=point(title, word, extra)) == {}
    assert shown(hass, entry) == (title, title)
    assert count(box, "/auth/login") == 1  # no reload


async def test_a_name_given_afterwards_stays(hass, box, entry, link, point):  # noqa: F811
    await start(hass)
    sensor = point("Garage")
    await link(charge_power=sensor)
    hass.config_entries.async_update_entry(entry, title="Mein Name")
    await link(charge_power=sensor, vehicle_soc="sensor.soc")
    assert entry.title == "Mein Name"
    await link(charge_power=point("Carport"))
    assert entry.title == "Carport"


async def test_linked_before_the_update(hass, box, entry, point):
    hass.config_entries.async_update_entry(entry, options={"charge_power": point("Garage")})
    await start(hass)
    assert shown(hass, entry) == ("Garage", "Garage")


async def test_other_sensors_and_points_without_a_title_give_no_name(hass, box, entry, link, point):  # noqa: F811
    await start(hass)
    before = shown(hass, entry)
    for sensor in ("sensor.power", point("unknown-1")):
        assert await link(charge_power=sensor) == {}
        assert shown(hass, entry) == before


async def test_two_wallboxes_at_one_point_keep_their_names(hass, box, entry, link, point):  # noqa: F811
    sensor = point("Garage")
    other = MockConfigEntry(domain=DOMAIN, title="Zweite", data={"host": "192.0.2.77", "password": "x", "name": "Zweite"}, options={"charge_power": sensor})
    await start(hass)
    other.add_to_hass(hass)
    before = entry.title
    await link(charge_power=sensor)
    assert (entry.title, other.title) == (before, "Zweite")
    await link(charge_power=point("Carport"))
    assert (entry.title, other.title) == ("Carport", "Garage")

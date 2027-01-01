"""OpenWallbox as the energy manager, against a simulated first generation wallbox that speaks EEBUS over TLS."""
import asyncio

import pytest
from ellieebus import ElliEebus
from pyeebus.ship import Identity
from pyeebus.simulator import SimulatedEVSE
from pyeebus.spine import Role

from custom_components.openwallbox import commands, manager

from .conftest import BASE
from .test_commands import Box, ask, wallbox  # noqa: F401

LOCAL = {"announce": False, "discover": False, "host": "127.0.0.1"}
OTHER = {"ski": "e" * 40, "brand": "EVCC"}
COILS = {"GroupA": {"n1": 0, "n2": 1, "n3": 0, "n4": 0, "n5": 0}, "GroupB": {"n1": 1, "n2": 0, "n3": 1, "n4": 0, "n5": 0}}


async def until(check, seconds=8.0):
    async with asyncio.timeout(seconds):
        while not (found := check()):
            await asyncio.sleep(0.02)
    return found


class Evse(SimulatedEVSE):
    """Reports currents but neither power nor energy, and starts a car at 6 A, like the first generation."""

    def drive_in(self):
        self.plug_in()
        feature = self.ev.feature("Measurement", Role.SERVER)
        every = feature.data["measurementDescriptionListData"]["measurementDescriptionData"]
        feature.data["measurementDescriptionListData"] = {
            "measurementDescriptionData": [row for row in every if row["measurementType"] == "current"]}
        limits = self.ev.feature("LoadControl", Role.SERVER).data["loadControlLimitListData"]["loadControlLimitData"]
        for row in limits:
            row.update(isLimitActive=True, value={"number": 6, "scale": 0})
        self.limits["obligation"] = [6, 6, 6]

    def _measurements(self, current, energy):
        return [row for row in super()._measurements(current, energy) if row["measurementId"] <= 3]


@pytest.fixture
async def evse(hass, wallbox, monkeypatch, tmp_path, socket_enabled):  # noqa: F811
    """The same wallbox twice: its web interface is faked, its EEBUS side is real traffic on this computer."""
    evse = Evse(Identity.create("gen1"), port=0, **LOCAL)
    await evse.start()
    monkeypatch.setattr(commands, "MANAGER_SEARCH", 0.3)
    monkeypatch.setattr(commands, "MANAGER_CHECK", 0.02)
    monkeypatch.setattr(commands, "MANAGER_CONNECT", 8)
    monkeypatch.setattr(manager, "state_dir", lambda hass, entry_id: tmp_path / entry_id)
    wallbox.get["/eebus-settings/identity"] = [{"ski": evse.service.ski}]

    async def client(hass, entry, ski):
        made = await hass.async_add_executor_job(lambda: ElliEebus(
            ski, state_dir=manager.state_dir(hass, entry.entry_id), host="127.0.0.1", port=evse.service.node.port,
            local_port=0, name=manager.NAME, announce=False))
        evse.manager = made
        if evse.visible:
            wallbox.get["/eebus-settings/devices"] = [{"ski": made.our_ski.upper(), "brand": "OpenWallbox", "ship_port": 1}]
        # what the wallbox does when its web interface is told to pair or unpair
        wallbox.renew(on_send=sent)
        return made

    def sent():
        what = wallbox.sent[-1][1]
        if what.endswith("/pair"):
            wallbox.get["/eebus-settings/paired-devices"] = [wallbox.sent[-1][2]]
            if evse.answers:
                evse.service.trust(evse.manager.our_ski, evse.manager.service.identity.cert_pem)
        elif what.endswith("/unpair-all"):
            wallbox.get["/eebus-settings/paired-devices"] = []
        for path in ("/eebus-settings/paired-devices",):
            wallbox.mock._mocks = [m for m in wallbox.mock._mocks if not str(m._url).endswith(path)]
            wallbox.mock.get(f"{BASE}{path}", json=wallbox.get[path])

    evse.visible = evse.answers = True
    monkeypatch.setattr(manager, "_async_client", client)
    wallbox.renew(on_send=sent)
    yield evse
    for entry_id in list(hass.data.get(manager.MANAGERS, {})):
        await manager.async_stop_manager(hass, entry_id)
    await evse.stop()


def sent(wallbox):  # noqa: F811
    return [path.removeprefix("/eebus-settings/") for _method, path, _body in wallbox.sent]


async def test_from_pairing_to_charging_and_back(hass, entry, wallbox, evse, ask):  # noqa: F811
    assert await ask("manager") == {"on": False, "blocked": None}
    assert await ask("manager/start") == {} and sent(wallbox) == ["pair"]
    assert entry.options["own_manager"] == evse.service.ski
    assert (await ask("manager"))["connected"] and await ask("manager/start") == "running"

    evse.drive_in()
    await until(lambda: evse.limits["obligation"] == [16, 16, 16])  # not left at 6 A
    evse.set_charging(15.5, 0)
    running = manager.get_manager(hass, entry.entry_id)
    await until(lambda: running.status.currents == (15.5,) * 3)
    now = running.details()  # not proven yet that these are measured
    assert not now["measured"] and now["currents"] is None and now["power"] is None and now["charging"] is None
    for at, amps in ((0, 15.5), (30, 15.5), (60, 15.4), (90, 15.3)):
        evse.set_charging(amps, 0)
        await until(lambda: running.status.currents == (amps,) * 3)
        running.observe(1000 + at)
    now = running.details()
    assert now["measured"] and now["currents"] == [15.3] * 3 and now["power"] == pytest.approx(3 * 15.3 * 230)

    assert (await ask("manager/limit", amps=10))["limit"] is not None
    await until(lambda: evse.limits["obligation"] == [10, 10, 10])
    await ask("manager/limit", amps=0)
    await until(lambda: evse.limits["obligation"] == [0, 0, 0])
    for wrong in (3, 40, -1):
        assert await ask("manager/limit", amps=wrong) == "invalid_format"
    await ask("manager/limit", amps=None)
    await until(lambda: evse.limits["obligation"] == [16, 16, 16])

    await ask("manager/limit", amps=0)
    assert await ask("manager/stop") == {} and sent(wallbox) == ["pair", "unpair-all"]
    assert evse.limits["obligation"] == [16, 16, 16]  # a stopped car is not left behind
    assert "own_manager" not in entry.options and (await ask("manager"))["on"] is False
    assert await ask("manager/stop") == "not_running" and await ask("manager/limit", amps=8) == {"error": "not_connected"}


async def test_never_replaces_another_energy_manager(wallbox, evse, ask):  # noqa: F811
    wallbox.get["/eebus-settings/paired-devices"] = [OTHER]
    wallbox.renew()
    assert await ask("manager/start") == "taken" and not wallbox.sent and not hasattr(evse, "manager")


async def test_not_with_measuring_coils(hass, entry, wallbox, evse, ask):  # noqa: F811
    hass.data["openwallbox"][entry.entry_id].data["dip"] = COILS
    state = manager.load_management(COILS, {})["state"]
    assert state == "active" and await ask("manager/start") == "coils" and not wallbox.sent


async def test_not_found_leaves_nothing(hass, entry, wallbox, evse, ask):  # noqa: F811
    evse.visible = False
    assert await ask("manager/start") == "not_found" and not wallbox.sent
    assert not manager.get_manager(hass, entry.entry_id) and "own_manager" not in entry.options


async def test_not_connected_is_unpaired_again(hass, entry, wallbox, evse, ask, monkeypatch):  # noqa: F811
    evse.answers = False
    monkeypatch.setattr(commands, "MANAGER_CONNECT", 0.3)
    assert await ask("manager/start") == "not_connected" and sent(wallbox) == ["pair", "unpair-all"]
    assert not manager.get_manager(hass, entry.entry_id) and "own_manager" not in entry.options


async def test_limit_without_a_car_waits_for_it(wallbox, evse, ask):  # noqa: F811
    await ask("manager/start")
    assert (await ask("manager/limit", amps=8))["connected"]
    evse.drive_in()
    await until(lambda: evse.limits["obligation"] == [8, 8, 8])


async def test_reload_keeps_pairing_and_limit(hass, entry, wallbox, evse, ask):  # noqa: F811
    await ask("manager/start")
    await ask("manager/limit", amps=8)
    first = evse.manager
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert evse.manager is not first and evse.manager.our_ski == first.our_ski and sent(wallbox) == ["pair"]
    await until(lambda: evse.manager.connected)
    evse.drive_in()
    await until(lambda: evse.limits["obligation"] == [8, 8, 8])


async def test_wallbox_restarts(wallbox, evse, ask):  # noqa: F811
    """The connection drops. Values are unknown then, not old ones."""
    await ask("manager/start")
    evse.drive_in()
    await until(lambda: evse.limits["obligation"] == [16, 16, 16])
    for connection in list(evse.service.node.connections.values()):
        await connection.close()
    await until(lambda: not evse.manager.connected)
    lost = await ask("manager")
    assert lost["on"] and not lost["connected"] and lost["currents"] is None and lost["plugged"] is None
    assert await ask("manager/limit", amps=8) == {"error": "not_connected"}
    await until(lambda: evse.manager.status().connected, 12)


async def test_deleted_wallbox_takes_its_key_along(hass, entry, evse, ask):  # noqa: F811
    await ask("manager/start")
    folder = manager.state_dir(hass, entry.entry_id)
    assert (folder / "key.pem").stat().st_mode & 0o077 == 0
    await hass.config_entries.async_remove(entry.entry_id)
    assert not folder.exists() and not manager.get_manager(hass, entry.entry_id)


async def test_real_client_is_made_without_blocking(hass, entry, monkeypatch, tmp_path):
    """Everything above replaces this one. It is not started here, that would announce it in the network."""
    async def shared(hass):
        return object()

    monkeypatch.setattr(manager.zeroconf, "async_get_async_instance", shared)
    monkeypatch.setattr(manager, "state_dir", lambda hass, entry_id: tmp_path / entry_id)
    made = await manager._async_client(hass, entry, "a" * 40)
    assert made.host is None and made.service.device.brand == "OpenWallbox" and len(made.our_ski) == 40
    again = await manager._async_client(hass, entry, "a" * 40)
    assert again.our_ski == made.our_ski


@pytest.mark.parametrize("settled", [16, 13])
def test_an_echo_is_no_measurement(settled):
    """As the Elli Charger Connect does it: the limit comes back as the current, a moment late."""
    from types import SimpleNamespace
    status = SimpleNamespace(connected=True, currents=(6, 6, 6), current_limits=None, vehicle_connected=True, charging=True, power=4140)
    own, now = manager.OwnManager(SimpleNamespace(status=lambda: status)), 0
    for limit in (None, 16, 10, 6, 0, 16, 8, 16):
        status.current_limits = limit if limit is None else (limit,) * 3
        for step in range(20):
            if step and limit is not None:
                status.currents = (min(limit, settled),) * 3
            own.observe(now)
            now += 10
    assert not own.measures and own.watts is None
    status.vehicle_connected = False
    assert own.watts == 0

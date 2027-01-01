"""Watches one wallbox while Home Assistant runs: keeps the charging log and the diary, sends the chosen notifications and the
events for automations, and shows under "Repairs" what the user has to look after. If the user wants that, it also restarts a
wallbox that has lost its energy manager, and switches off the setup hotspot, which every restart of the wallbox opens again.

The wallbox has no local charging values, so the log is made from the linked sensors (e.g. from EVCC). It goes on while the
wallbox itself does not answer.
"""
from __future__ import annotations

import logging
from datetime import timedelta
from ipaddress import ip_address
from typing import TYPE_CHECKING, Any

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er, issue_registry as ir
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .api import ElliConnectionError
from .const import CONF_AUTO_RESTART, CONF_CLOSE_HOTSPOT, CONF_HOST, CONF_NOTIFY, CONF_TARIFF, DOMAIN, EVENT, HOTSPOT, PANEL_PATH, fits, load_management
from .diary import BLIP, Diary, _dict, new_book
from .manager import OwnManager, get_manager
from .plan import Plan
from .tariff import Tariff

if TYPE_CHECKING:
    from .coordinator import ElliCoordinator

_LOGGER = logging.getLogger(__name__)

WATCHES = f"{DOMAIN}_watches"
TICK = timedelta(seconds=30)
EVCC = "evcc_intg"
CHARGING_W = 50  # like on the page: below that a charger only idles
PAUSE = 10 * 60  # seconds without charging until it counts as finished
OFFLINE = 5 * 60  # seconds, so a restart of the wallbox or of EVCC, or a change of the network, is no alarm
DROP = 20 * 60  # seconds a meter may show less than before until it counts as started again
MAX_STEP = 150  # kWh, more at once is no charging but a meter that comes back
MIN_KWH = 0.05  # less is a plug that was only tried
KEEP = 5000  # charging sessions
LOST = 30 * 60  # seconds without the energy manager, and certainly without charging, until an automatic restart
DAY = 24 * 60 * 60  # seconds between a restart and the next automatic one
HOTSPOT_OPEN = 5 * 60  # seconds the wallbox has to answer from the home network until its hotspot is switched off
HOTSPOT_AGAIN = 60 * 60  # seconds until the next try, if the hotspot is still open
BOOT = 30 * 60  # seconds in which an open hotspot belongs to the restart that Home Assistant asked for
REPAIR = 60 * 60  # seconds a lost connection lasts until it is something to repair
REPAIRS = {"offline": ir.IssueSeverity.WARNING, "hems": ir.IssueSeverity.WARNING, "dip": ir.IssueSeverity.ERROR}
SOURCES = ("charge_power", "session_energy", "total_energy", "vehicle", "vehicle_connected", "vehicle_soc")
KINDS = ("done", "offline", "dip", "hems")
TEXT = {
    "de": {
        "done": "{name}: Laden beendet", "done_text": "{kwh} kWh geladen{car}.",
        "offline": "{name}: nicht erreichbar", "offline_text": "Die Wallbox antwortet seit 5 Minuten nicht. Prüfe Strom und Netzwerk.",
        "dip": "{name}: DIP-Schalter prüfen",
        "dip_text": "Die DIP-Schalter stehen auf einer ungültigen Kombination. Lass sie von einer Elektrofachkraft prüfen.",
        "hems": "{name}: Energiemanager nicht verbunden",
        "hems_text": "Die Wallbox ist seit 5 Minuten nicht mit ihrem Energiemanager verbunden, zum Beispiel EVCC. Er kann sie gerade nicht steuern.",
        "test": "{name}: Test", "test_text": "So kommen die Benachrichtigungen deiner Wallbox an.",
    },
    "en": {
        "done": "{name}: charging finished", "done_text": "{kwh} kWh charged{car}.",
        "offline": "{name}: not reachable", "offline_text": "The wallbox has not answered for 5 minutes. Check its power and network.",
        "dip": "{name}: check the DIP switches",
        "dip_text": "The DIP switches are set to an invalid combination. Have them checked by an electrician.",
        "hems": "{name}: energy manager not connected",
        "hems_text": "The wallbox has not been connected to its energy manager, such as EVCC, for 5 minutes. It cannot control the wallbox now.",
        "test": "{name}: test", "test_text": "This is how the notifications of your wallbox arrive.",
    },
}


def _store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    return Store(hass, 1, f"{DOMAIN}.log.{entry_id}")


def _number(state: State | None) -> float | None:
    try:
        value = float(state.state) if state else None
    except ValueError:
        return None
    return value if value is not None and abs(value) < 1e12 else None  # neither nan nor inf


class BoxWatch:
    """The log and the notifications of one wallbox."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass, self.entry = hass, entry
        self._store = _store(hass, entry.entry_id)
        self.data: dict[str, Any] = {"sessions": [], "open": None, "energy": None, "price": None, "told": [], "diary": new_book()}
        self.data |= {"restarted": 0, "tried": False}  # tried: the restart did not bring the energy manager back so far
        self.data |= {"plan": None, "amps": None, "kw": None, "meter": False}  # amps: the chosen charging current, kw: what the last car took, meter: the wallbox measures
        self.tariff, self.plan = Tariff(hass), Plan(self)
        self.diary = Diary(self.data["diary"], self.changed, self._happened)
        self._stop: CALLBACK_TYPE | None = None
        self._unlisten: CALLBACK_TYPE | None = None
        self._listening: list[str] = []
        self._charging = False
        self._watts, self._at = 0.0, 0.0
        self._saved = 0.0
        self._offline_since: float | None = None
        self._hems_since: float | None = None
        self._dip_since: float | None = None
        self._idle_since: float | None = None
        self._hotspot_since: float | None = None
        self._hotspot_next = 0.0

    async def async_start(self) -> None:
        self.data.update(await self._store.async_load() or {})
        self.diary.book = self.data["diary"]
        self.plan.forget()
        if self.diary.book["since"] is None:
            self.diary.book["since"] = int(dt_util.utcnow().timestamp())
            self.changed()
        self._stop = async_track_time_interval(self.hass, self._tick, TICK)
        self._tick()

    async def async_stop(self, save: bool = True) -> None:
        for undo in (self._stop, self._unlisten):
            if undo:
                undo()
        self._stop = self._unlisten = None
        if save:
            await self._store.async_save(self.data)

    @callback
    def changed(self) -> None:
        """Save soon."""
        self._store.async_delay_save(lambda: self.data, 30)

    @callback
    def _tick(self, *_: Any) -> None:
        if self.entry.disabled_by:
            _clear_repairs(self.hass, self.entry)
            return
        ids = sorted({self.entry.options[key] for key in SOURCES if self.entry.options.get(key)})
        if ids != self._listening:
            if self._unlisten:
                self._unlisten()
            self._listening = ids
            self._unlisten = async_track_state_change_event(self.hass, ids, self._changed) if ids else None
        self.hass.async_create_task(self.tariff.async_refresh(self.entry.options.get(CONF_TARIFF), dt_util.utcnow().timestamp()))
        self.sample()
        self._check_box()

    @callback
    def _changed(self, event: Event) -> None:
        self.sample()

    # ---------- charging log ----------
    def _state(self, key: str) -> State | None:
        """The linked entity, if it has a value that fits."""
        state = self.hass.states.get(self.entry.options.get(key) or "")
        if state is None or state.state in ("unknown", "unavailable"):
            return None
        return state if fits(key, state.attributes.get("unit_of_measurement")) or key in ("vehicle", "vehicle_connected") else None

    @property
    def coordinator(self) -> ElliCoordinator | None:
        return self.hass.data.get(DOMAIN, {}).get(self.entry.entry_id)

    def _own(self) -> OwnManager | None:
        """OpenWallbox's own connection to the wallbox, if the values come from there. A meter of its own knows better. EVCC
        does not know this wallbox any more."""
        manager = get_manager(self.hass, self.entry.entry_id)
        return None if manager and self._foreign("charge_power") else manager

    def _foreign(self, key: str) -> bool:
        """Linked, and neither from EVCC nor gone."""
        known = er.async_get(self.hass).async_get(self.entry.options.get(key) or "")
        return self._state(key) is not None and not (known and known.platform == EVCC)

    @property
    def measured(self) -> bool:
        """Whether the charged energy is known, so that a plan can tell when it is done."""
        own = self._own()
        return own.measures if own else bool(self.entry.options.get("charge_power"))

    def _power(self) -> float | None:
        if own := self._own():
            return own.watts
        state = self._state("charge_power")
        if (value := _number(state)) is None:
            return None
        return value * {"kW": 1e3, "MW": 1e6}.get(state.attributes.get("unit_of_measurement"), 1)

    def _added(self, now: float) -> float:
        """The energy in kWh since the last look."""
        if self._own():
            self.data["energy"] = None  # a meter that is used again later has to start anew
            return self._watts * min(now - self._at, 2 * TICK.total_seconds()) / 3.6e6 if self._at else 0.0
        key = next((k for k in ("total_energy", "session_energy") if self.entry.options.get(k)), None)
        if key is None:
            return self._watts * min(now - self._at, 2 * TICK.total_seconds()) / 3.6e6 if self._at else 0.0
        state = self._state(key)
        if (value := _number(state)) is None:
            return 0.0  # the next value holds what is missing now
        value *= {"Wh": 1e-3, "MWh": 1e3}.get(state.attributes.get("unit_of_measurement"), 1)
        before, self.data["energy"] = self.data["energy"], {"id": state.entity_id, "kwh": value}  # and low, since: while it is less
        if not before or before["id"] != state.entity_id:
            return 0.0
        added = value - before["kwh"]
        if key == "session_energy":
            return added if added >= 0 else value  # starts again at 0 with every session; a meter does not
        if added >= 0:
            return added if added <= MAX_STEP else 0.0
        # A meter that is made of single sessions may drop until the last one is in it. Only one that stays low has started again.
        low, since = before.get("low", value), before.get("since", now)
        if now - since < DROP:
            self.data["energy"] = {**before, "low": low, "since": since}
            return 0.0
        return value - low if 0 <= value - low <= MAX_STEP else 0.0

    def _vehicle(self) -> str | None:
        if self._own() and not self._foreign("vehicle"):
            return None
        if (state := self._state("vehicle")) is None or state.state.lower() in ("null", "none", ""):
            return None
        vehicle = state.attributes.get("vehicle")
        name = vehicle.get("name") if isinstance(vehicle, dict) else None
        return str(name or state.state)[:80]

    @callback
    def sample(self) -> None:
        """Look at the linked sensors. Runs with every change of them, and regularly."""
        now = dt_util.utcnow().timestamp()
        self._idle_since = (self._idle_since or now) if self._is_idle(now) else None
        if own := self._own():
            own.measures = own.measures or self.data["meter"]
            own.observe(now)
            self.data["meter"] = own.measures
        if not self.measured:
            if own:  # all that is known is the time
                if session := self.data["open"]:
                    self._finish(session)
                passed, self._at, self._watts = min(now - self._at, 2 * TICK.total_seconds()) if self._at else 0.0, now, 0.0
                self.plan.step(now, None, self.plugged(), self.plan.assumed(passed, self.plugged()))
            return
        watts, added = self._power(), self._added(now)
        charging = watts is not None and watts > CHARGING_W
        session, moved = self.data["open"], added
        if charging and session is None:
            session = self.data["open"] = {"start": int(now), "end": int(now), "kwh": 0.0, "told": 0.0}
            added = 0.0
        if session:
            session["kwh"] += added
            if (price := self.tariff.at(now)) is not None:
                session["cost"] = session.get("cost", 0.0) + added * price
                session["priced"] = session.get("priced", 0.0) + added
            if own:
                session["est"] = True  # calculated from the current, not measured by a meter
            if charging or self._charging:
                session["end"] = int(now)
            if name := self._vehicle():
                session["vehicle"] = name
            if charging and watts > 1000:
                session["kw"] = max(session.get("kw", 0.0), round(watts / 1000, 1))
            if (not own or self._foreign("vehicle_soc")) and (soc := _number(self._state("vehicle_soc"))) is not None and 0 < soc <= 100 and charging:  # EVCC says 0 if it does not know
                session["soc"] = round(soc)
        self._charging, self._watts, self._at = charging, watts or 0.0, now
        self.plan.step(now, watts, self.plugged(), moved)
        if session and charging and now - self._saved > 60:  # often enough to survive a crash
            self._saved = now
            self.changed()
        if not session or charging:
            return
        paused = watts is not None and now - session["end"] >= PAUSE
        # With a plug sensor one session lasts until the car is unplugged, also when solar charging pauses.
        plugged, linked = self.plugged(), own or self.entry.options.get("vehicle_connected")
        over = plugged is False if plugged is not None else paused and not linked
        if (paused or over) and session["kwh"] - session["told"] >= 0.1:
            session["told"] = session["kwh"]
            self.changed()
            self._notify("done", kwh=session["kwh"], car=session.get("vehicle"))
        if over:
            self._finish(session)

    @callback
    def _finish(self, session: dict[str, Any]) -> None:
        self.data["open"] = None
        self.data["kw"] = session.get("kw") or self.data["kw"]
        if session["kwh"] >= MIN_KWH:
            done = {k: v for k, v in session.items() if k not in ("told", "cost", "priced", "kw")} | {"kwh": round(session["kwh"], 3)}
            if (price := self.average(session)) is not None:
                done["price"] = price
            elif self.data["price"] is not None:
                done["price"] = self.data["price"]
            self.data["sessions"] = [*self.data["sessions"], done][-KEEP:]
        self.changed()

    def plugged(self) -> bool | None:
        """Whether a car is plugged in. None: nobody knows."""
        if own := self._own():
            return own.status.vehicle_connected
        state = self._state("vehicle_connected")
        return None if state is None else state.state != "off"

    @staticmethod
    def average(session: dict[str, Any]) -> float | None:
        """What a kWh has cost with a tariff that changes, if its price was known nearly all the time."""
        priced = session.get("priced", 0.0)
        return round(session["cost"] / priced, 5) if priced > 0 and priced >= 0.95 * session["kwh"] else None

    @callback
    def set_price(self, price: float | None) -> None:
        """Past sessions keep their price. Those without one get it, too."""
        self.data["price"] = price
        if price is not None:
            for session in self.data["sessions"]:
                session.setdefault("price", price)
        self.changed()

    @callback
    def delete(self, start: int) -> bool:
        left = [session for session in self.data["sessions"] if session["start"] != start]
        found = len(left) < len(self.data["sessions"])
        self.data["sessions"] = left
        self.changed()
        return found

    # ---------- the wallbox itself ----------
    @callback
    def _check_box(self) -> None:
        coordinator = self.hass.data.get(DOMAIN, {}).get(self.entry.entry_id)
        loaded = self.entry.state is ConfigEntryState.LOADED and coordinator is not None
        # A refused password is no lost connection: Home Assistant asks for it by itself.
        offline = (
            loaded and not coordinator.last_update_success and not coordinator.client.login_rejected
        ) or self.entry.state is ConfigEntryState.SETUP_RETRY
        now = dt_util.utcnow().timestamp()
        answers = loaded and coordinator.last_update_success
        if offline:
            self._offline_since = self._offline_since or now
            self.diary.lost()
            self.diary.span("hems", False, now, OFFLINE)
        if self.entry.state is not ConfigEntryState.SETUP_IN_PROGRESS:  # else it is being asked right now, nobody knows yet
            self._offline_since = self._offline_since if offline else None
            self.diary.span("offline", offline, now, BLIP)
        if not answers:
            self._hotspot_since = None
            self._hems_since = None  # after an outage the energy manager gets its time to come back
            self._dip_since = None
        if offline and now - self._offline_since >= OFFLINE:
            self._tell_once("offline", True)
        elif answers:
            self._tell_once("offline", False)
            if setting := load_management(coordinator.data.get("dip"), None):
                invalid = setting["state"] == "invalid"
                self._tell_once("dip", invalid)
                self._dip_since = (self._dip_since or now) if invalid else None
                if not invalid or now - self._dip_since >= OFFLINE:  # one that just started may report nonsense
                    self._repair("dip", invalid)
            self._check_hems(coordinator.data, now)
            self._check_restart(coordinator, now)
            self._check_hotspot(coordinator, now)
            self.diary.compare(coordinator.data, now)
        if offline or answers:
            self._check_lost("offline", self._offline_since, now)
            self._check_lost("hems", self._hems_since, now)

    @callback
    def _check_hems(self, data: dict[str, Any], now: float) -> None:
        connected = data.get("eebus_connected")
        if connected is None and (data.get("eebus") is None or data["eebus"]):
            return  # the wallbox did not say this time. An empty list means that none is paired.
        self._hems_since = (self._hems_since or now) if connected is False else None
        self.diary.span("hems", connected is False, now, OFFLINE)
        if connected is not False or now - self._hems_since >= OFFLINE:
            self._tell_once("hems", connected is False)
        if connected is not False and self.data["tried"]:
            self.data["tried"] = False
            self.changed()

    # ---------- repairs ----------
    @callback
    def _check_lost(self, kind: str, since: float | None, now: float) -> None:
        """The diary knows how long it lasts, also across restarts of Home Assistant. `since` is what was seen since the last one:
        right after it, the network or the energy manager may still be starting."""
        if (at := self.diary.lasting(kind)) is None:
            self._repair(kind, False)
        elif now - at >= REPAIR and since is not None and now - since >= OFFLINE:
            self._repair(kind, True)

    @callback
    def _repair(self, kind: str, wrong: bool) -> None:
        """Home Assistant only reacts to a change, so this can be said again and again. What the user ignored stays ignored
        until the problem is over."""
        if not wrong:
            ir.async_delete_issue(self.hass, DOMAIN, f"{kind}_{self.entry.entry_id}")
            return
        ir.async_create_issue(
            self.hass, DOMAIN, f"{kind}_{self.entry.entry_id}", is_fixable=kind == "hems",
            data={"entry_id": self.entry.entry_id}, severity=REPAIRS[kind], translation_key=kind,
            translation_placeholders={"name": self.entry.title},
            learn_more_url=f"homeassistant://{PANEL_PATH}",
        )

    # ---------- automatic restart ----------
    def _is_idle(self, now: float) -> bool:
        """Certainly no car is charging, and none is plugged in as far as known. Anything unclear counts as no."""
        state = self._state("charge_power")
        if state is None or (watts := self._power()) is None or abs(watts) > CHARGING_W:
            return False
        if now - state.last_reported.timestamp() > LOST:
            return False  # an old value says nothing about now
        if not self.entry.options.get("vehicle_connected"):
            return True
        plug = self._state("vehicle_connected")
        return plug is not None and plug.state == "off"

    @property
    def auto_restart(self) -> str:
        """on, off, or changed: another power sensor was linked since, and nobody said whether it is a meter of its own."""
        meter = self.entry.options.get(CONF_AUTO_RESTART)
        return "off" if not meter else "on" if meter == self.entry.options.get("charge_power") else "changed"

    @callback
    def set_auto_restart(self, on: bool) -> None:
        self._idle_since = None  # the sensor may be another one than before
        meter = self.entry.options.get("charge_power") if on else None
        self.hass.config_entries.async_update_entry(self.entry, options={**self.entry.options, CONF_AUTO_RESTART: meter})

    @callback
    def restarted(self, now: float, **more: Any) -> None:
        """The wallbox was told to restart, by the button or from here."""
        self.data["restarted"] = int(now)
        self._hems_since = None  # the energy manager gets its time to come back
        self.diary.add("reboot", now, **more)

    @callback
    def _check_restart(self, coordinator: ElliCoordinator, now: float) -> None:
        """Once per lost connection and at most once a day: if a restart did not help, the next one will not either."""
        long = all(since is not None and now - since >= LOST for since in (self._hems_since, self._idle_since))
        if not long or self.data["tried"] or self.auto_restart != "on" or coordinator.network_busy:
            return
        if now - self.data["restarted"] >= DAY:
            self.data |= {"tried": True, "restarted": int(now)}
            self.hass.async_create_task(self._async_restart(coordinator))

    async def _async_restart(self, coordinator: ElliCoordinator) -> None:
        await self._store.async_save(self.data)  # first, so it can never happen again and again
        if self._idle_since is None:
            return  # a car came in this very moment
        try:
            await coordinator.async_send("post", "/sys-settings/reboot")
        except HomeAssistantError as err:
            _LOGGER.warning("The automatic restart of %s failed: %s", self.entry.title, err)
            return
        _LOGGER.info("Restarted %s, its energy manager was not connected for 30 minutes", self.entry.title)
        self.restarted(dt_util.utcnow().timestamp(), auto=True)

    # ---------- setup hotspot ----------
    @property
    def close_hotspot(self) -> bool:
        return bool(self.entry.options.get(CONF_CLOSE_HOTSPOT))

    @callback
    def set_close_hotspot(self, on: bool) -> None:
        self._hotspot_next = 0.0
        self.hass.config_entries.async_update_entry(self.entry, options={**self.entry.options, CONF_CLOSE_HOTSPOT: on})

    def _at_home(self, data: dict[str, Any]) -> bool:
        """Whether Home Assistant reaches the wallbox through the home network, so the hotspot is not the only way to it."""
        wifi, lan = _dict(data.get("wifi")), _dict(data.get("ethernet"))
        ways = [(data.get("wifi_profile") or {}).get("ip_address")] if wifi.get("connected_profile_SSID") else []
        if lan.get("enabled") and (address := (data.get("ethernet_profile") or {}).get("ip_address")):
            ways.append(address)
        known, host = [way for way in ways if way], self.entry.data[CONF_HOST]
        try:
            ip_address(host)
        except ValueError:
            return bool(ways)  # a name, it cannot be compared
        return host in known if known else bool(ways)

    @callback
    def _check_hotspot(self, coordinator: ElliCoordinator, now: float) -> None:
        is_open = (coordinator.data.get("hotspot") or {}).get("enabled") is True
        steady = is_open and not coordinator.network_busy and self._at_home(coordinator.data)
        self._hotspot_since = (self._hotspot_since or now) if steady else None
        if not steady or not self.close_hotspot:
            return
        if now - self._hotspot_since >= HOTSPOT_OPEN and now >= self._hotspot_next:
            self._hotspot_next = now + HOTSPOT_AGAIN
            self.hass.async_create_task(self._async_close_hotspot(coordinator))

    async def _async_close_hotspot(self, coordinator: ElliCoordinator) -> None:
        self.diary.closing = True
        try:
            await coordinator.async_send("put", HOTSPOT, {"enabled": False})
        except HomeAssistantError as err:
            self.diary.closing = isinstance(err.__cause__, ElliConnectionError)  # then only the answer may have got lost
            _LOGGER.warning("Switching off the setup hotspot of %s failed, next try in an hour: %s", self.entry.title, err)
            return
        await coordinator.async_request_refresh()

    # ---------- events for automations ----------
    @callback
    def _happened(self, kind: str, event: dict[str, Any]) -> None:
        """The diary has a new entry, or one that lasted has ended."""
        if kind == "offline" and (coordinator := self.hass.data.get(DOMAIN, {}).get(self.entry.entry_id)):
            coordinator.async_update_listeners()  # for the sensor "reachable"
        if kind == "offline":
            what = "offline" if event.get("open") else "online"
        elif kind == "reboot":
            what = "restarted"
        elif kind == "hotspot" and event["new"] == "enabled" and event["at"] - self.data["restarted"] > BOOT:
            what = "restarted"  # by itself, by a power cut or by its web interface
        elif kind in ("wifi_ip", "lan_ip"):
            what = "address"
        elif kind == "firmware":
            what = "firmware"
        else:
            return
        devices = dr.async_entries_for_config_entry(dr.async_get(self.hass), self.entry.entry_id)
        if devices:
            values = {name: event[name] for name in ("old", "new") if name in event and what in ("firmware", "address")}
            self.hass.bus.async_fire(EVENT, {"device_id": devices[0].id, "entry_id": self.entry.entry_id, "type": what, **values})

    # ---------- notifications ----------
    @callback
    def _tell_once(self, kind: str, wrong: bool) -> None:
        """Once per problem, also across restarts. Not marked as told while the user does not want to hear it."""
        told = self.data["told"]
        if wrong and kind not in told and self._wanted(kind):
            told.append(kind)
            self.changed()
            self._notify(kind)
        elif not wrong and kind in told:
            told.remove(kind)
            self.changed()
            persistent_notification.async_dismiss(self.hass, self._id(kind))

    def _id(self, kind: str) -> str:
        return f"{DOMAIN}_{self.entry.entry_id}_{kind}"

    def _wanted(self, kind: str) -> bool:
        return bool((self.entry.options.get(CONF_NOTIFY) or {}).get(kind))

    @callback
    def _notify(self, kind: str, kwh: float = 0.0, car: str | None = None) -> None:
        if self._wanted(kind):
            self.hass.async_create_task(self.async_send(kind, kwh=kwh, car=car))

    async def async_send(self, kind: str, to: str | None = None, kwh: float = 0.0, car: str | None = None) -> bool:
        """Send a notification. False if the chosen device failed, it is then shown in Home Assistant."""
        german = (self.hass.config.language or "").startswith("de")
        text = TEXT["de" if german else "en"]
        amount = f"{kwh:.1f}".replace(".", "," if german else ".")
        title = text[kind].replace("{name}", self.entry.title)
        message = text[f"{kind}_text"].replace("{kwh}", amount).replace("{car}", f" ({car})" if car else "")
        if to is None:
            to = (self.entry.options.get(CONF_NOTIFY) or {}).get("to") or ""
        if to:
            try:
                await self.hass.services.async_call("notify", to, {"title": title, "message": message}, blocking=True)
                return True
            except (HomeAssistantError, ValueError) as err:
                _LOGGER.warning("Notification to %s failed, showing it in Home Assistant instead: %s", to, err)
        persistent_notification.async_create(self.hass, message, title, self._id(kind))
        return not to


@callback
def _clear_repairs(hass: HomeAssistant, entry: ConfigEntry) -> None:
    for kind in REPAIRS:
        ir.async_delete_issue(hass, DOMAIN, f"{kind}_{entry.entry_id}")


def get_watch(hass: HomeAssistant, entry_id: str) -> BoxWatch | None:
    return hass.data.get(WATCHES, {}).get(entry_id)


async def async_reboot(hass: HomeAssistant, coordinator: ElliCoordinator) -> None:
    """Restart the wallbox because the user wants it, and remember that. Raises HomeAssistantError."""
    await coordinator.async_send("post", "/sys-settings/reboot")
    if watch := get_watch(hass, coordinator.entry.entry_id):
        watch.restarted(dt_util.utcnow().timestamp())


async def async_start_watch(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Goes on through failed setups, so it is started only once."""
    watches = hass.data.setdefault(WATCHES, {})
    if entry.entry_id not in watches:
        watches[entry.entry_id] = watch = BoxWatch(hass, entry)
        await watch.async_start()


async def async_stop_watch(hass: HomeAssistant, entry: ConfigEntry, remove: bool = False) -> None:
    """Stop with the entry. `remove` also deletes the log."""
    if watch := hass.data.get(WATCHES, {}).pop(entry.entry_id, None):
        await watch.async_stop(save=not remove)
    if remove or entry.disabled_by:  # not with a reload: that would bring back what the user ignored
        _clear_repairs(hass, entry)
    if remove:
        await _store(hass, entry.entry_id).async_remove()

"""Watches one wallbox while Home Assistant runs: keeps the charging log and the diary, sends the chosen notifications,
and restarts a wallbox that has lost its energy manager, if the user wants that.

The wallbox has no local charging values, so the log is made from the linked sensors (e.g. from EVCC). It goes on while the
wallbox itself does not answer.
"""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import CONF_AUTO_RESTART, CONF_NOTIFY, DOMAIN, fits, load_management
from .diary import BLIP, Diary, new_book

if TYPE_CHECKING:
    from .coordinator import ElliCoordinator

_LOGGER = logging.getLogger(__name__)

WATCHES = f"{DOMAIN}_watches"
TICK = timedelta(seconds=30)
CHARGING_W = 50  # like on the page: below that a charger only idles
PAUSE = 10 * 60  # seconds without charging until it counts as finished
OFFLINE = 5 * 60  # seconds, so a restart of the wallbox or of EVCC, or a change of the network, is no alarm
MIN_KWH = 0.05  # less is a plug that was only tried
KEEP = 5000  # charging sessions
LOST = 30 * 60  # seconds without the energy manager, and certainly without charging, until an automatic restart
DAY = 24 * 60 * 60  # seconds between a restart and the next automatic one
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
        self.diary = Diary(self.data["diary"], self.changed)
        self._stop: CALLBACK_TYPE | None = None
        self._unlisten: CALLBACK_TYPE | None = None
        self._listening: list[str] = []
        self._charging = False
        self._watts, self._at = 0.0, 0.0
        self._saved = 0.0
        self._offline_since: float | None = None
        self._hems_since: float | None = None
        self._idle_since: float | None = None

    async def async_start(self) -> None:
        self.data.update(await self._store.async_load() or {})
        self.diary.book = self.data["diary"]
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
            return
        ids = sorted({self.entry.options[key] for key in SOURCES if self.entry.options.get(key)})
        if ids != self._listening:
            if self._unlisten:
                self._unlisten()
            self._listening = ids
            self._unlisten = async_track_state_change_event(self.hass, ids, self._changed) if ids else None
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

    def _power(self) -> float | None:
        state = self._state("charge_power")
        if (value := _number(state)) is None:
            return None
        return value * {"kW": 1e3, "MW": 1e6}.get(state.attributes.get("unit_of_measurement"), 1)

    def _added(self, now: float) -> float:
        """The energy in kWh since the last look."""
        key = next((k for k in ("total_energy", "session_energy") if self.entry.options.get(k)), None)
        if key is None:
            return self._watts * min(now - self._at, 2 * TICK.total_seconds()) / 3.6e6 if self._at else 0.0
        state = self._state(key)
        if (value := _number(state)) is None:
            return 0.0  # the next value holds what is missing now
        value *= {"Wh": 1e-3, "MWh": 1e3}.get(state.attributes.get("unit_of_measurement"), 1)
        before, self.data["energy"] = self.data["energy"], {"id": state.entity_id, "kwh": value}
        if not before or before["id"] != state.entity_id:
            return 0.0
        if value >= before["kwh"]:
            return value - before["kwh"]
        return value if key == "session_energy" else 0.0  # starts again at 0 with every session; a meter does not

    def _vehicle(self) -> str | None:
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
        if not self.entry.options.get("charge_power"):
            return
        watts, added = self._power(), self._added(now)
        charging = watts is not None and watts > CHARGING_W
        session = self.data["open"]
        if charging and session is None:
            session = self.data["open"] = {"start": int(now), "end": int(now), "kwh": 0.0, "told": 0.0}
            added = 0.0
        if session:
            session["kwh"] += added
            if charging or self._charging:
                session["end"] = int(now)
            if name := self._vehicle():
                session["vehicle"] = name
            if (soc := _number(self._state("vehicle_soc"))) is not None and 0 < soc <= 100 and charging:  # EVCC says 0 if it does not know
                session["soc"] = round(soc)
        self._charging, self._watts, self._at = charging, watts or 0.0, now
        if session and charging and now - self._saved > 60:  # often enough to survive a crash
            self._saved = now
            self.changed()
        if not session or charging:
            return
        paused = watts is not None and now - session["end"] >= PAUSE
        # With a plug sensor one session lasts until the car is unplugged, also when solar charging pauses.
        plug = self._state("vehicle_connected") if self.entry.options.get("vehicle_connected") else None
        over = plug.state == "off" if plug else paused and not self.entry.options.get("vehicle_connected")
        if (paused or over) and session["kwh"] - session["told"] >= 0.1:
            session["told"] = session["kwh"]
            self.changed()
            self._notify("done", kwh=session["kwh"], car=session.get("vehicle"))
        if over:
            self.data["open"] = None
            if session["kwh"] >= MIN_KWH:
                done = {k: v for k, v in session.items() if k != "told"} | {"kwh": round(session["kwh"], 3)}
                if self.data["price"] is not None:
                    done["price"] = self.data["price"]
                self.data["sessions"] = [*self.data["sessions"], done][-KEEP:]
            self.changed()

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
            self._hems_since = None  # after an outage the energy manager gets its time to come back
        if offline and now - self._offline_since >= OFFLINE:
            self._tell_once("offline", True)
        elif answers:
            self._tell_once("offline", False)
            if setting := load_management(coordinator.data.get("dip"), None):
                self._tell_once("dip", setting["state"] == "invalid")
            self._check_hems(coordinator.data, now)
            self._check_restart(coordinator, now)
            self.diary.compare(coordinator.data, now)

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


def get_watch(hass: HomeAssistant, entry_id: str) -> BoxWatch | None:
    return hass.data.get(WATCHES, {}).get(entry_id)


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
    if remove:
        await _store(hass, entry.entry_id).async_remove()

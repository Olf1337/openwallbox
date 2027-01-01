"""The charging plan: so many kWh until a time, in the cheapest hours if the prices are known.

It starts and stops the charging through OpenWallbox's own connection to the wallbox, or through the linked charging mode of
EVCC. Being ready in time comes first: as soon as the time left is only just enough, it charges at any price.
"""
from __future__ import annotations

import logging
from math import ceil
from typing import TYPE_CHECKING, Any

from homeassistant.core import callback
from homeassistant.util import dt as dt_util

from .const import decode_max_current
from .manager import get_manager
from .tariff import HOUR

if TYPE_CHECKING:
    from .watch import BoxWatch

_LOGGER = logging.getLogger(__name__)

OFF, NOW = "off", "now"  # the modes of EVCC
SPARE = 15 * 60  # seconds to be ready early
LOSS = 1.05  # the last percents take longer
SHORT = 10 * 60  # seconds, charging for less is not worth the switching
ENOUGH = 0.05  # kWh that do not matter any more
UNPLUGGED = 60  # seconds
ANSWER = 90  # seconds EVCC gets to show a new mode
SETTLED = 180  # seconds until the car charges with its full power


class Plan:
    """At most one per wallbox. What has to survive a restart is stored with the log."""

    def __init__(self, watch: BoxWatch) -> None:
        self.watch, self.hass = watch, watch.hass
        self._off_since: float | None = None
        self._busy = False
        self.stuck = False  # the last command did not get through

    @property
    def data(self) -> dict[str, Any] | None:
        return self.watch.data.get("plan")

    # ---------- how to switch ----------
    def _mode(self) -> Any:
        state = self.hass.states.get(self.watch.entry.options.get("charge_mode") or "")
        return state if state and {OFF, NOW} <= set(state.attributes.get("options") or []) else None

    def way(self) -> str | None:
        """own: OpenWallbox controls the wallbox itself. mode: through EVCC."""
        if get_manager(self.hass, self.watch.entry.entry_id):
            return "own"
        return "mode" if self._mode() else None

    @property
    def timed(self) -> bool:
        """Without a meter only the time tells how much is charged."""
        return self.way() == "own" and not self.watch.measured

    def assumed(self, seconds: float, plugged: bool | None) -> float:
        """What the car took in this time if it charged as expected, in kWh."""
        plan = self.data
        return plan["kw"] * seconds / HOUR if plan and plan["set"] and plugged else 0.0

    def kilowatts(self) -> float:
        """What to expect until the car shows it: what it took last time, or what the wallbox can give."""
        if known := self.watch.data.get("kw"):
            return known
        coordinator = self.watch.coordinator
        amps = decode_max_current((coordinator.data or {}).get("dip")) if coordinator else None
        return round(amps[0] * 0.69, 1) if amps and amps[0] else 11.0

    # ---------- start and end ----------
    def start(self, kwh: float, until: float, kw: float) -> None:
        before = self.data
        if self.way() == "own" and (amps := self.watch.data["amps"]):
            kw = min(kw, round(amps * 0.69, 1))
        mode = self._mode() if self.way() == "mode" else None
        self.watch.data["plan"] = {
            "kwh": kwh, "until": int(until), "kw": kw, "done": 0.0, "set": None, "at": 0, "hour": None,
            "before": before["before"] if before else mode.state if mode else None,
        }
        self._off_since, self.stuck = None, False
        self.watch.changed()

    async def async_end(self, restore: bool = True) -> None:
        """Afterwards everything is as before the plan."""
        plan, self.watch.data["plan"] = self.data, None
        self.watch.changed()
        if plan and restore and plan["set"] is not None:
            await self._async_switch(True, plan["before"] or NOW)

    def forget(self) -> None:
        """After a restart nobody knows whether the last command still holds."""
        if self.data:
            self.data["set"] = None

    # ---------- decisions ----------
    def _need(self, plan: dict[str, Any]) -> float:
        return max(0.0, plan["kwh"] - plan["done"]) / plan["kw"] * HOUR * LOSS

    def _picked(self, plan: dict[str, Any], now: float) -> list[dict[str, Any]]:
        """The hours until the end, and how many seconds of each are charged. Hours without a price count as average ones."""
        known, first = self.watch.tariff.hours(), int(now // HOUR)
        rows = [{"hour": h, "price": known.get(h), "room": min(plan["until"], (h + 1) * HOUR) - max(now, h * HOUR)}
                for h in range(first, ceil(plan["until"] / HOUR))]
        given = [row["price"] for row in rows if row["price"] is not None]
        mean, left = sum(given) / len(given) if given else 0.0, self._need(plan)
        for row in sorted(rows, key=lambda r: (mean if r["price"] is None else r["price"], r["hour"])):
            row["use"] = min(left, row["room"])
            left -= row["use"]
        return rows

    def wants(self, plan: dict[str, Any], now: float) -> bool:
        """Whether to charge now. Decided once per hour, so that it does not switch back and forth."""
        if plan["kwh"] - plan["done"] <= ENOUGH:
            return False
        if plan["until"] - now <= self._need(plan) + SPARE:
            return True
        rows = self._picked(plan, now)
        known = sum(row["price"] is not None for row in rows)
        if not known:
            return True  # nothing to save, so the sooner the better
        last = plan["until"] // HOUR - known  # changes when new prices arrive, not with every hour that passes
        if not plan["hour"] or plan["hour"][:2] != [rows[0]["hour"], last]:
            use = rows[0]["use"]  # often only a part of the dearest hour is needed
            plan["hour"] = [rows[0]["hour"], last, now + max(use, SHORT) if use > 0 else 0]
        return now < plan["hour"][2]

    @callback
    def step(self, now: float, watts: float | None, plugged: bool | None, added: float) -> None:
        """Runs with every look at the sensors."""
        plan = self.data
        if not plan or self._busy:
            if plan:
                plan["done"] += added
            return
        plan["done"] += added
        if plan["set"] and watts and watts > 1000 and now - plan["at"] > SETTLED:
            plan["kw"] = round(watts / 1000, 1)
        self._off_since = (self._off_since or now) if plugged is False else None
        gone = self._off_since is not None and now - self._off_since >= UNPLUGGED and plan["done"] > 0
        over = now >= plan["until"] and (plugged is False or (plugged is None and plan["kwh"] - plan["done"] <= ENOUGH))
        if gone or over:
            self._run(self.async_end())
            return
        mode = self._mode() if self.way() == "mode" else None
        if mode and plan["set"] is not None and now - plan["at"] > ANSWER and mode.state not in (NOW if plan["set"] else OFF, "unavailable", "unknown"):
            self._run(self.async_end(restore=False))  # somebody has chosen another mode, and that counts
            return
        if (want := self.wants(plan, now)) != plan["set"]:
            self._run(self._async_apply(plan, want, now))

    def _run(self, job: Any) -> None:
        self._busy = True

        async def run() -> None:
            try:
                await job
            finally:
                self._busy = False
        self.hass.async_create_task(run())

    async def _async_apply(self, plan: dict[str, Any], want: bool, now: float) -> None:
        self.stuck = not await self._async_switch(want, NOW if want else OFF)
        if not self.stuck:
            plan |= {"set": want, "at": int(now)}
            self.watch.changed()

    async def _async_switch(self, on: bool, mode: str) -> bool:
        try:
            if manager := get_manager(self.hass, self.watch.entry.entry_id):
                if not manager.status.connected:
                    return False
                manager.holding = not on
                await manager.async_limit(self.watch.data.get("amps") if on else 0)
                return True
            if (state := self._mode()) is None or state.state == "unavailable":
                return False
            await self.hass.services.async_call(
                state.domain, "select_option", {"entity_id": state.entity_id, "option": mode}, blocking=True,
            )
        except Exception as err:  # noqa: BLE001 - tried again with the next look
            _LOGGER.debug("The charging plan could not switch: %r", err)
            return False
        return True

    # ---------- for the page ----------
    def details(self) -> dict[str, Any]:
        now, plan = dt_util.utcnow().timestamp(), self.data
        answer = {"way": self.way(), "kw": self.kilowatts(), "tariff": bool(self.watch.tariff.slots), "measured": self.watch.measured, "timed": self.timed, "plan": None}
        if not plan:
            return answer
        rows, need = self._picked(plan, now), self._need(plan)
        ready = plan["kwh"] - plan["done"] <= ENOUGH
        priced = all(row["price"] is not None for row in rows if row["use"] > 0)
        room = max(0.0, plan["until"] - now)
        if need + SPARE >= room or not any(row["price"] is not None for row in rows):
            hours = []  # it charges right away
        else:
            hours = [{"at": row["hour"] * HOUR, "price": row["price"], "use": row["use"] > 0, "end": int(max(now, row["hour"] * HOUR) + row["use"])} for row in rows]
        return {**answer, "plan": {
            "kwh": plan["kwh"], "until": plan["until"], "done": round(min(plan["done"], plan["kwh"]), 2), "kw": plan["kw"], "ready": ready,
            "on": plan["set"], "stuck": self.stuck, "hours": [] if ready else hours,
            "short": None if ready or need / LOSS <= room else round(plan["done"] + room / HOUR * plan["kw"], 1),
            "cost": round(sum(row["price"] * row["use"] / HOUR for row in rows if row["use"] > 0) * plan["kw"] / LOSS, 2) if hours and priced and not ready else None,
        }}

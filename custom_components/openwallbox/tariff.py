"""Electricity prices that change through the day, from whatever integration the user has.

Most of them (EPEX Spot, Nord Pool from HACS, EnergyZero and others) keep the coming prices as a list in the attributes of a
sensor, each with its own names. Tibber hands them out with an action instead. All end as EUR (or the local currency) per kWh.
"""
from __future__ import annotations

from datetime import datetime
import logging
from typing import Any

from homeassistant.core import HomeAssistant, State, callback
from homeassistant.util import dt as dt_util

_LOGGER = logging.getLogger(__name__)

TIBBER = "tibber"  # instead of the ID of an entity
STARTS = ("start_time", "start", "startsAt", "starts_at", "from", "datetime", "hour", "time")
PRICES = {"price_per_kwh": 1.0, "price_ct_per_kwh": 0.01, "value": None, "total": None, "price": None, "electricity_price": None}  # None: as the unit says
AGAIN = 10 * 60  # seconds between two looks
HOUR = 3600

Slots = list[tuple[float, float]]


def _when(value: Any) -> float | None:
    if isinstance(value, str):
        value = dt_util.parse_datetime(value)
    return dt_util.as_utc(value).timestamp() if isinstance(value, datetime) else None


def _number(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if abs(number) < 1e6 else None  # neither nan nor inf


def _factor(unit: str | None) -> float:
    unit = (unit or "").lower()
    cents = 0.01 if unit.startswith(("ct", "cent", "¢", "c/", "öre", "øre")) else 1.0
    return cents / (1000 if "mwh" in unit else 1)


def parse(rows: Any, unit: str | None = None) -> Slots:
    """[{start, price}, …] with any of the known names, sorted. Empty if it is something else."""
    slots: dict[float, float] = {}
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict):
            return []
        start = next((at for key in STARTS if (at := _when(row.get(key))) is not None), None)
        name = next((key for key in PRICES if row.get(key) is not None), None)
        price = _number(row[name]) if name else None
        if start is not None and price is not None:
            slots[start] = price * (_factor(unit) if PRICES[name] is None else PRICES[name])
    return sorted(slots.items())


@callback
def of_state(state: State | None) -> Slots:
    """All prices in the attributes of a sensor: today and tomorrow are often two lists."""
    if state is None:
        return []
    unit = state.attributes.get("unit_of_measurement")
    found: dict[float, float] = {}
    for value in state.attributes.values():
        found |= dict(parse(value, unit))
    return sorted(found.items())


@callback
def candidates(hass: HomeAssistant) -> list[dict[str, str]]:
    """What the user can choose from."""
    found = [{"id": state.entity_id, "name": state.name} for state in hass.states.async_all("sensor") if len(of_state(state)) > 1]
    if hass.services.has_service(TIBBER, "get_prices"):
        found.append({"id": TIBBER, "name": "Tibber"})
    return sorted(found, key=lambda row: row["name"].lower())


class Tariff:
    """The prices for one wallbox. Old ones stay until there are new ones."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.source: str | None = None
        self.slots: Slots = []
        self._next = 0.0

    async def async_refresh(self, source: str | None, now: float) -> None:
        if source != self.source:
            self.source, self.slots, self._next = source, [], 0.0
        if not source or now < self._next:
            return
        self._next = now + AGAIN
        slots = of_state(self.hass.states.get(source)) if source != TIBBER else await self._async_tibber(now)
        if source == self.source and slots:
            self.slots = slots
        elif not slots:
            self._next = now + 60

    async def _async_tibber(self, now: float) -> Slots:
        day = dt_util.start_of_local_day(dt_util.as_local(dt_util.utc_from_timestamp(now)))
        end = dt_util.utc_from_timestamp(day.timestamp() + 50 * HOUR)  # tomorrow too, also when the clocks change
        try:
            answer = await self.hass.services.async_call(
                TIBBER, "get_prices", {"start": day.isoformat(), "end": end.isoformat()}, blocking=True, return_response=True,
            )
            homes = [rows for rows in answer["prices"].values() if rows]
        except Exception as err:  # noqa: BLE001 - whatever goes wrong there, charging goes on without prices
            _LOGGER.debug("Tibber gave no prices: %r", err)
            return []
        return parse(homes[0]) if homes else []

    def at(self, now: float) -> float | None:
        """The price right now."""
        before = [row for row in self.slots if row[0] <= now]
        return before[-1][1] if before and now - before[-1][0] < HOUR else None

    def hours(self) -> dict[int, float]:
        """The mean price by hour: switching every quarter of an hour would only wear out the relays."""
        found: dict[int, list[float]] = {}
        for start, price in self.slots:
            found.setdefault(int(start // HOUR), []).append(price)
        return {hour: sum(prices) / len(prices) for hour, prices in found.items()}

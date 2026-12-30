"""The diary of one wallbox: when it did not answer, and what changed on it.

Made only from what the coordinator reads anyway, so it works without any other integration and asks the wallbox nothing more.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.core import callback

from .const import decode_max_current, load_management, parse_amp

BLIP = 2 * 60  # seconds: a single missed answer is no outage
SETTLE = 90  # seconds a new value has to stay: longer than one poll, a wallbox that just started may report nonsense
GAP = 2 * 60  # seconds without a look, after which nobody knows when an outage ended
SAVE = 5 * 60  # seconds between two saves while an outage goes on
KEEP = 500  # entries
PRIVATE = ("wifi", "wifi_ip", "lan_ip", "eebus")  # their values stay out of the diagnostics


def new_book() -> dict[str, Any]:
    return {"since": None, "events": [], "seen": {}}


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _switch(answer: Any) -> str | None:
    enabled = _dict(answer).get("enabled")
    return None if enabled is None else "enabled" if enabled else "disabled"


def _wifi(data: dict[str, Any]) -> str | None:
    """The name of the network. A lost connection is no change of the settings."""
    return "disabled" if _switch(data.get("wifi")) == "disabled" else _dict(data.get("wifi")).get("connected_profile_SSID")


def _eebus(data: dict[str, Any]) -> str | None:
    paired = data.get("eebus")
    if paired is None:
        return None
    first = paired[0] if isinstance(paired, list) and paired else None
    return "not_paired" if first is None else _dict(first).get("device_name") or _dict(first).get("brand") or "paired"


def _dip(data: dict[str, Any]) -> dict[str, Any] | None:
    """Both groups, and the charge current per phase they stand for."""
    if (setting := load_management(data.get("dip"), None)) is None:
        return None
    row = decode_max_current(data.get("dip"))
    return {"a": setting["dip_group_a"], "b": setting["dip_group_b"], "amps": parse_amp(row[0]) if row else None}


# None or "" means that the wallbox did not say.
FACTS: dict[str, Callable[[dict[str, Any]], Any]] = {
    "firmware": lambda d: _dict(d.get("software")).get("version"),
    "wifi": _wifi,
    "wifi_ip": lambda d: _dict(d.get("wifi_profile")).get("ip_address"),
    "lan": lambda d: _switch(d.get("ethernet")),
    "lan_ip": lambda d: _dict(d.get("ethernet_profile")).get("ip_address"),
    "dip": _dip,
    "authorization": lambda d: _switch(d.get("authorization")),
    "eebus": _eebus,
    "hotspot": lambda d: _switch(d.get("hotspot")),  # only a restart of the wallbox opens it
}


class Diary:
    """Writes into `book`, which the watch keeps in its store."""

    def __init__(self, book: dict[str, Any], changed: Callable[[], None], told: Callable[[str, dict[str, Any]], None]) -> None:
        """`told` hears of every new entry, and of the end of one that lasted."""
        self.book, self._changed, self._told = book, changed, told
        self.closing = False  # Home Assistant itself has just switched the hotspot off
        self._since: dict[str, float] = {}  # outages too short to be written down so far
        self._new: dict[str, tuple[Any, float]] = {}  # values that have to stay for a while
        self._saved = 0.0

    @callback
    def add(self, kind: str, at: float, **more: Any) -> None:
        event = {"at": int(at), "kind": kind, **more}
        self.book["events"] = [*self.book["events"], event][-KEEP:]
        self._changed()
        self._told(kind, event)

    @callback
    def span(self, kind: str, wrong: bool, now: float, after: float) -> None:
        """Something that lasts: written down once it took `after` seconds, and ended when it is over."""
        event = next((e for e in reversed(self.book["events"]) if e["kind"] == kind and e.get("open")), None)
        if wrong:
            since = self._since.setdefault(kind, now)
            if event:
                event["end"] = int(now)
                if now - self._saved >= SAVE:
                    self._saved = now
                    self._changed()
            elif now - since >= after:
                self._saved = now
                self.add(kind, since, end=int(now), open=True)
            return
        self._since.pop(kind, None)
        if event:
            del event["open"]
            if now - event["end"] <= GAP:  # else Home Assistant was off, and the last look is all there is
                event["end"] = int(now)
            self._changed()
            self._told(kind, event)

    def lasting(self, kind: str) -> int | None:
        """Since when it has been going on, or None."""
        return next((e["at"] for e in reversed(self.book["events"]) if e["kind"] == kind and e.get("open")), None)

    @callback
    def compare(self, data: dict[str, Any], now: float) -> None:
        """Write down what is different from the last time. The very first values are only remembered."""
        seen = self.book["seen"]
        for kind, read in FACTS.items():
            value = read(data)
            if value in (None, "") or value == seen.get(kind):
                self._new.pop(kind, None)
            elif kind not in seen:
                seen[kind] = value
                self._changed()
            else:
                before, since = self._new.get(kind, (None, now))
                if value != before:
                    since = now
                self._new[kind] = (value, since)
                if now - since >= SETTLE:
                    del self._new[kind]
                    old, seen[kind] = seen[kind], value
                    more = {}
                    if kind == "hotspot":
                        more = {"auto": True} if self.closing and value == "disabled" else {}
                        self.closing = False
                    self.add(kind, since, old=old, new=value, **more)

    @callback
    def lost(self) -> None:
        """The wallbox does not answer: values from before the outage do not count as settled."""
        self._new.clear()


def for_diagnostics(book: dict[str, Any]) -> dict[str, Any]:
    """The diary without addresses and names."""
    return {
        "since": book["since"],
        "events": [{k: v for k, v in e.items() if e["kind"] not in PRIVATE or k not in ("old", "new")} for e in book["events"][-100:]],
    }

"""Test an einer echten Wallbox: Misst sie richtig, und gehorcht sie? Ohne Home Assistant, ohne EVCC und ohne Passwort.

    python tools/eebus_test.py <IP-Adresse der Wallbox>

Gekoppelt wird von Hand auf der Seite "Wallbox". Das Programm fragt vor jedem Schritt und spricht nur mit der
Wallbox unter der angegebenen Adresse. Strg+C beendet es jederzeit, das Limit wird dabei aufgehoben.
"""
from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
from pathlib import Path
import sys
import time

from ellieebus import ElliEebus
from pyeebus.ship.mdns import ShipMdns

NAME = "OpenWallbox-Test"
FOLDER = Path.home() / ".cache" / "openwallbox-test" / "eebus"


class Abort(Exception):
    pass


async def enter(text: str) -> str:
    """input(), aber Strg+C wirkt sofort."""
    print(text, end=" ", flush=True)
    loop, answer = asyncio.get_running_loop(), asyncio.Event()
    loop.add_reader(sys.stdin, answer.set)
    try:
        await answer.wait()
    finally:
        loop.remove_reader(sys.stdin)
    line = sys.stdin.readline()
    if not line:
        raise Abort("Eingabe geschlossen")
    return line.strip()


async def find(host: str) -> tuple[str, int]:
    """Kennung und Port der Wallbox unter genau dieser Adresse."""
    mdns = ShipMdns()
    await mdns.browse()
    try:
        for _ in range(40):
            await asyncio.sleep(0.5)
            hits = [s for s in mdns.services.values() if host in s.addresses]
            if len(hits) == 1:
                if "elli" not in f"{hits[0].brand} {hits[0].ship_id}".lower():
                    raise Abort(f"Unter {host} meldet sich keine Elli-Wallbox, sondern {hits[0].brand}.")
                return hits[0].ski, hits[0].port
            if hits:
                raise Abort(f"Unter {host} melden sich mehrere Geräte, das ist nicht eindeutig.")
    finally:
        await mdns.close()
    raise Abort(f"Unter {host} meldet sich keine Wallbox per EEBUS. Stimmt die Adresse, und ist der Mac im selben Netz?")


class Test:
    def __init__(self, box: ElliEebus, log, pace: float) -> None:
        self.box, self.log, self.pace, self.results = box, log, pace, []
        box.service.trace = lambda _ski, way, data: self.write(way, data)

    def write(self, kind: str, data) -> None:
        self.log.write(json.dumps({"t": round(time.time(), 1), "kind": kind, "data": data}, default=str) + "\n")
        self.log.flush()

    async def until(self, check, seconds: float, text: str) -> bool:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if check():
                return True
            await asyncio.sleep(0.2)
        print(text)
        return False

    async def ask_for_car(self) -> None:
        """Nicht jede Wallbox meldet ein Auto von selbst. Also alle 10 Sekunden nachlesen, solange keines da ist."""
        while True:
            await asyncio.sleep(10 * self.pace)
            device = self.box._device()
            if device is not None and self.box._ev() is None:
                with contextlib.suppress(Exception):
                    self.box.service.device.node_management.read(device.node_management, "nodeManagementDetailedDiscoveryData")

    async def car(self) -> bool:
        """Wartet, bis die Wallbox das Auto meldet. Ohne das nimmt sie kein Limit an, und es lädt nur mit 6 A."""
        while not await self.until(lambda: self.box.status().vehicle_connected, 45 * self.pace, "\nDie Wallbox meldet noch kein Auto."):
            self.write("note", "no vehicle")
            if (await enter("Zieh das Kabel am Auto ab, warte eine volle Minute, steck es wieder an. Dann Enter (n = aufgeben):")).lower().startswith("n"):
                return False
        print("Die Wallbox meldet das Auto.")
        return True

    async def watch(self, name: str, seconds: float) -> None:
        """Zeigt die Werte und merkt sich die aus der zweiten Hälfte, wenn das Auto sich angepasst hat."""
        print(f"\n--- {name}, {seconds:.0f} Sekunden ---")
        start, late = time.monotonic(), []
        while (passed := time.monotonic() - start) < seconds:
            s = self.box.status()
            self.write("status", vars(s))
            amps = "  ".join(f"{a:5.2f}" for a in s.currents) if s.currents else "keine Werte"
            limit = f"{min(s.current_limits):.1f} A" if s.current_limits else "unbekannt"
            power = f"{s.power / 1000:.1f} kW" if s.power is not None else "-"
            print(f"{passed:4.0f} s   Strom: {amps}   Leistung: {power}   Limit: {limit}   Zustand: {s.charge_state}", flush=True)
            if not s.connected:
                print("       Verbindung unterbrochen")
            if passed >= seconds / 2:
                late.append((s.currents, s.current_limits, s.connected))
            await asyncio.sleep(5 * self.pace)
        self.results.append((name, late))

    async def limit(self, amps: float | None) -> bool:
        try:
            await (self.box.clear_power_limit() if amps is None else self.box.set_current_limit(amps))
        except Exception as err:  # noqa: BLE001
            print(f"Die Wallbox hat die Vorgabe nicht angenommen: {err!r}")
            self.write("error", repr(err))
            return False
        return True

    def summary(self, car: str) -> None:
        print("\n================ Ergebnis ================")
        for name, late in self.results:
            values = [max(c) for c, _, _ in late if c]
            same = [c for c, lim, _ in late if c and lim and max(c) >= 6 and all(abs(a - b) < 0.05 for a, b in zip(c, lim))]
            text = f"{min(values):.2f} bis {max(values):.2f} A" if values else "keine Messwerte"
            if values and len(same) == len(values):
                text += "  (genau das Limit, wohl nicht gemessen)"
            if any(not ok for _, _, ok in late):
                text += "  (mit Verbindungsabbruch)"
            print(f"{name:22} {text}")
        if car:
            print(f"{'Anzeige im Auto':22} {car}")


async def run(args) -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    print(f"Suche die Wallbox unter {args.host} …")
    ski, port = (args.ski, args.port) if args.ski else await find(args.host)
    print(f"Gefunden, Kennung {ski[:8]}…{ski[-4:]}")
    box = ElliEebus(ski, state_dir=FOLDER, host=args.host, port=port, local_port=0, name=NAME, announce=not args.ski)
    box._state.current_limit = None  # kein Rest aus einem früheren Lauf
    if args.ready:
        args.ready(box)
    path = FOLDER / f"test-{time.strftime('%Y%m%d-%H%M%S')}.jsonl"
    with path.open("w") as log:
        path.chmod(0o600)
        test, car, paired, asking = Test(box, log, args.pace), "", False, None
        try:
            await box.start()
            print(f"""
1. Zieh das Ladekabel vom Auto ab, falls es steckt.
2. Öffne in Home Assistant die Seite "Wallbox" → Einstellungen → Energiemanager, und zwar
   bei der Wallbox mit der Adresse {args.host}.
3. Hebe dort die Kopplung mit EVCC auf.
4. Suche nach Geräten und kopple "{NAME}".

Warte bis zu 10 Minuten auf die Verbindung …""")
            if not await test.until(lambda: box.status().connected, 600 * args.pace, "Keine Verbindung. Ist das Programm wirklich gekoppelt?"):
                return
            paired = True
            asking = asyncio.create_task(test.ask_for_car())
            print("Verbunden.")
            await enter("\nSteck jetzt das Auto an. Es lädt mit vollem Strom. Dann Enter:")
            if not await test.car():
                return
            if not await test.until(lambda: box.status().charging, 120 * args.pace, "Es fließt noch kein Strom, oder die Wallbox meldet ihn nicht."):
                test.write("note", "no current")
            await test.watch("Voller Strom", 60 * args.pace)
            car = await enter("\nWelche Ladeleistung zeigt das Auto oder dein Stromzähler? (oder nur Enter):")
            test.write("car", car)
            for name, amps, question in (
                ("Limit 10 A", 10, "Jetzt auf 10 A begrenzen?"), ("Limit 6 A", 6, "Jetzt auf 6 A begrenzen?"),
                ("Gestoppt", 0, "Jetzt das Laden stoppen?"), ("Wieder frei", None, "Jetzt wieder freigeben?"),
            ):
                if (await enter(f"\n{question} Enter = ja, n = überspringen:")).lower().startswith("n"):
                    continue
                if await test.limit(amps):
                    await test.watch(name, 60 * args.pace)
            test.write("end", {"seen": await enter("\nHat das Auto jedes Mal richtig reagiert? Kurz beschreiben:")})
        finally:
            if asking:
                asking.cancel()
            if box.connected:
                await test.limit(None)
            with contextlib.suppress(Exception):
                await asyncio.wait_for(box.stop(), 10)
            test.summary(car)
            print(f"\nProtokoll: {path}")
            if paired:
                print(f'\nWichtig: Hebe jetzt auf der Seite "Wallbox" die Kopplung mit "{NAME}" auf und kopple EVCC wieder.')
            else:
                print('\nFalls du die Kopplung mit EVCC schon aufgehoben hast: kopple EVCC jetzt wieder.')


def main() -> None:
    parser = argparse.ArgumentParser(description="EEBUS-Test an einer echten Wallbox")
    parser.add_argument("host", help="IP-Adresse der Wallbox")
    parser.set_defaults(ski=None, port=4711, pace=1.0, ready=None)
    try:
        asyncio.run(run(parser.parse_args()))
    except Abort as err:
        sys.exit(f"Abgebrochen: {err}")
    except KeyboardInterrupt:
        print("\nBeendet.")


if __name__ == "__main__":
    main()

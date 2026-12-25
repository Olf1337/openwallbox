<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Olf1337/openwallbox/main/assets/logo-dark.svg">
    <img src="https://raw.githubusercontent.com/Olf1337/openwallbox/main/assets/logo-light.svg" alt="OpenWallbox" width="560">
  </picture>
</p>

<p align="center"><a href="README.md">English</a> · <b>Deutsch</b></p>

# OpenWallbox

Lokale Home-Assistant-Integration für den **Elli / VW ID. Charger Connect** (Gen 1, EVBox G5).
Sie nutzt die eigene `/api/v1` der Wallbox in deinem Netzwerk. Kein Flashen, kein Root, kein
Exploit.

<p align="center">
  <img src="https://raw.githubusercontent.com/Olf1337/openwallbox/main/docs/page-relief.png" width="49%" alt="Seite Wallbox, Design Relief">
  <img src="https://raw.githubusercontent.com/Olf1337/openwallbox/main/docs/page-desk.png" width="49%" alt="Seite Wallbox, Design Leitstand">
</p>
<p align="center"><sub>Aufnahmen mit Beispieldaten.</sub></p>

## Funktionen

- **Eigene Seite „Wallbox“** in der Seitenleiste, für Handy, Tablet und Desktop: alle Wallboxen auf
  einen Blick, Live-Schaubild, Verlauf der CT-Ströme, Einstellungen. Drei Designs (Relief, Leitstand,
  Kachelwand), hell und dunkel
- **Mehrere Wallboxen**, jede mit eigenem Namen, eigener Adresse und eigenem Passwort
- **Sensoren:** Firmware-Version, WLAN (SSID/Status), gekoppelter Energiemanager (EEBUS),
  Seriennummern von Com- und Power-Board, maximaler Ladestrom 3- und 1-phasig (aus den
  DIP-Schaltern dekodiert), CT-Strom pro Phase (L1/L2/L3), Mobilfunk-Status
- **Button:** Neustart
- **Auswahlfelder:** Sprache, Temperatureinheit

Einen lokalen Endpunkt für den Live-Ladestatus hat die Wallbox nicht. Liefert
eine andere Integration wie [EVCC](https://evcc.io) die Werte, verknüpfe deren Sensoren: Einstellungen →
Geräte & Dienste → OpenWallbox → **Konfigurieren** bei der Wallbox. Die Seite zeigt dann Ladeleistung,
Ladestand und geladene Energie.

## Voraussetzungen

- Home Assistant 2024.12 oder neuer (das Icon der Integration erscheint ab 2026.3)
- IP-Adresse der Wallbox
- Konfigurationspasswort vom Aufkleber

## Installation

**HACS**

1. HACS → ⋮ → **Benutzerdefinierte Repositories** → `https://github.com/Olf1337/openwallbox`
   mit dem Typ **Integration** hinzufügen.
2. **OpenWallbox** installieren und Home Assistant neu starten.

**Manuell:** `custom_components/openwallbox/` nach `<config>/custom_components/` kopieren und
Home Assistant neu starten.

## Einrichten

Einstellungen → Geräte & Dienste → **Integration hinzufügen** → **OpenWallbox**, dann
Name, IP-Adresse und Konfigurationspasswort eingeben. Für jede weitere Wallbox wiederholen.

> [!WARNING]
> Fünf fehlgeschlagene Logins sperren die Wallbox, zum Entsperren brauchst du die PUK. Lehnt
> die Wallbox das Passwort ab, stoppt OpenWallbox weitere Logins und bittet um erneute Eingabe.
> Jedes eingegebene Passwort und jeder Neustart oder jedes Neuladen mit falschem Passwort zählt
> trotzdem als ein Versuch.

## Gut zu wissen

- Die Wallbox nutzt ein selbstsigniertes Zertifikat, die Integration prüft es daher nicht.
- Die Werte werden alle 60 Sekunden aktualisiert.
- Einen Button für den Werksreset gibt es bewusst nicht: Er wäre zu leicht aus Versehen gedrückt.

## Entwicklung

Die Tests brauchen Python 3.13:

```bash
pip install -r requirements_test.txt
pytest
```

Fehler bitte im [Issue-Tracker](https://github.com/Olf1337/openwallbox/issues) melden.

## Lizenz

[MIT](LICENSE). Unabhängiges Projekt, nicht mit Elli, Volkswagen oder EVBox verbunden.

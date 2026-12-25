<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Olf1337/openwallbox/main/assets/logo-dark.svg">
    <img src="https://raw.githubusercontent.com/Olf1337/openwallbox/main/assets/logo-light.svg" alt="OpenWallbox" width="560">
  </picture>
</p>

# OpenWallbox — HA-Integration für die Elli / VW ID. Charger Connect (lokal)

Lokale HA-Integration für die Elli / VW ID. Charger Connect (Gen 1, EVBox G5).
Läuft **neben** der Box über deren lokale `/api/v1` — **kein Flashen, kein Root, kein
Exploit**. Ergänzt die EVCC-Integration (Live-Laden), statt sie zu doppeln.

## Was sie liefert
- **Sensoren:** Firmware-Version · WLAN (SSID/Status) · Energiemanager/EEBUS (verbundener
  EMS, z. B. `EVCC_HEMS_01`) · Com-/Power-Board Seriennummer · **max. Ladestrom 3-/1-phasig**
  (aus den DIP-Schaltern dekodiert) · **CT-Strom pro Phase** (L1/L2/L3) · Mobilfunk-Status.
- **Button:** Neustart (`POST /sys-settings/reboot`).
- **Selects:** Sprache, Temperatureinheit (`PUT /sys-settings/profile`).

Live-Ladeleistung/SoC kommen bewusst **nicht** von hier, sondern aus der **EVCC-Integration**.

## Repo-Aufbau (HACS-konform)
Dieser Ordner **ist** das Repo-Wurzelverzeichnis für HACS:
```
hacs.json
LICENSE
README.md
.github/workflows/validate.yml      # HACS-Action + hassfest
custom_components/openwallbox/      # die Integration (brand/ = Icon/Logo für HA ab 2026.3)
assets/                             # Logo-Quellen (SVG) + Social Preview
```

## Vor dem Veröffentlichen (einmalig)
Die URLs in `custom_components/openwallbox/manifest.json` zeigen auf `Olf1337/openwallbox` — bei Bedarf anpassen; optional `codeowners` setzen.

## Als eigenes GitHub-Repo veröffentlichen
```bash
cd homeassistant
git init && git add -A && git commit -m "Initial commit: OpenWallbox HA integration"
git branch -M main
git remote add origin https://github.com/Olf1337/openwallbox.git
git push -u origin main
git tag v0.1.0 && git push --tags
```
(Der Inhalt von `homeassistant/` wird so zum Repo-Wurzelverzeichnis. Ein Release/Tag ist für
HACS empfehlenswert.)

## In HACS installieren
1. HACS → ⋮ → **Benutzerdefinierte Repositories** → URL `https://github.com/Olf1337/openwallbox`,
   Kategorie **Integration** → Hinzufügen.
2. In HACS „Elli … Charger Connect" installieren → **Home Assistant neu starten**.
3. Einstellungen → Geräte & Dienste → **Integration hinzufügen** → „Elli".

**Ohne HACS (manuell):** `custom_components/openwallbox/` nach `<config>/custom_components/`
kopieren, Home Assistant neu starten.

## Einrichten
Einstellungen → Geräte & Dienste → **Integration hinzufügen** → „Elli". Dann:
- **IP-Adresse** der Wallbox (z. B. `192.168.178.9`)
- **Konfigurationspasswort** (vom Aufkleber)

Hinweise:
- Die Box nutzt ein **selbstsigniertes Zertifikat** → die Integration prüft es nicht (`verify_ssl: false`).
- **5 Fehlversuche sperren die Box** (PUK-Reset nötig). Die Integration macht daher **keine**
  Login-Schleifen: Bei falschem Passwort stoppt sie und bittet über HA um erneute Eingabe (Reauth).
- Abfrageintervall: 60 s.

## Grenzen / Hintergrund
- Es gibt **keinen** box-nativen Live-Ladestatus-Endpunkt (geprüft) — dafür EVCC.
- Alle Formate sind an einer echten Box verifiziert (siehe `../recon/rest-api.md`).
- Werksreset ist bewusst **nicht** als Ein-Klick-Button umgesetzt (zu leicht fehlauslösbar).

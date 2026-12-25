<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Olf1337/openwallbox/main/assets/logo-dark.svg">
    <img src="https://raw.githubusercontent.com/Olf1337/openwallbox/main/assets/logo-light.svg" alt="OpenWallbox" width="560">
  </picture>
</p>

<p align="center"><b>English</b> · <a href="README.de.md">Deutsch</a></p>

# OpenWallbox

Local Home Assistant integration for the **Elli / VW ID. Charger Connect** (Gen 1, EVBox G5).
It talks to the wallbox's own `/api/v1` on your network. No flashing, no root, no exploit.

<p align="center">
  <img src="https://raw.githubusercontent.com/Olf1337/openwallbox/main/docs/page-relief.png" width="49%" alt="Wallbox page, look Relief">
  <img src="https://raw.githubusercontent.com/Olf1337/openwallbox/main/docs/page-desk.png" width="49%" alt="Wallbox page, look Control desk">
</p>
<p align="center"><sub>Screenshots with sample data.</sub></p>

## Features

- **Its own page “Wallbox”** in the sidebar, for phone, tablet and desktop: all wallboxes at a glance,
  a live diagram, history of the CT currents, settings. Three looks (Relief, Control desk, Tile wall),
  light and dark
- **Several wallboxes**, each with its own name, address and password
- **Sensors:** firmware version, Wi-Fi (SSID/status), paired energy manager (EEBUS), com and
  power board serial numbers, maximum charge current for 3-phase and 1-phase charging (decoded
  from the DIP switches), CT current per phase (L1/L2/L3), cellular status
- **Button:** reboot
- **Selects:** language, temperature unit

The wallbox has no local endpoint for live charging status. If another
integration such as [EVCC](https://evcc.io) provides them, link its sensors: Settings → Devices &
services → OpenWallbox → **Configure** on the wallbox. The page then shows charging power, state of
charge and charged energy.

## Requirements

- Home Assistant 2024.12 or newer (the integration's icon shows from 2026.3)
- The wallbox's IP address
- The configuration password from the sticker

## Installation

**HACS**

1. HACS → ⋮ → **Custom repositories** → add `https://github.com/Olf1337/openwallbox` with
   type **Integration**.
2. Install **OpenWallbox** and restart Home Assistant.

**Manual:** copy `custom_components/openwallbox/` to `<config>/custom_components/` and restart
Home Assistant.

## Setup

Go to Settings → Devices & services → **Add integration** → **OpenWallbox**, then enter a name,
the IP address and the configuration password. Repeat this for every further wallbox.

> [!WARNING]
> Five failed logins lock the wallbox, and unlocking it needs the PUK. If the wallbox rejects
> the password, OpenWallbox stops logging in and asks you to enter it again. Every password you
> enter, and every restart or reload with a wrong password, still counts as one attempt.

## Good to know

- The wallbox uses a self-signed certificate, so the integration does not verify it.
- Values update every 60 seconds.
- There is deliberately no factory reset button, because it would be too easy to press by mistake.

## Development

The tests need Python 3.13:

```bash
pip install -r requirements_test.txt
pytest
```

Please report bugs in the [issue tracker](https://github.com/Olf1337/openwallbox/issues).

## License

[MIT](LICENSE). This is an independent project, not affiliated with Elli, Volkswagen or EVBox.

// The "Wallbox" page. In the look "Relief" of Proxon Control's page, for wallboxes.
// Everything is read live from Home Assistant: the wallboxes are the devices of this integration's config entries.

const TEXT = {
  de: {
    home: "Wallboxen", history: "Verlauf", settings: "Einstellungen", menu: "Menü",
    ok: "Alles in Ordnung",
    reach: (n, all) => all === 1 ? "Wallbox erreichbar" : `${n} von ${all} Wallboxen erreichbar`,
    offline: "nicht erreichbar", offlineLong: "Die Wallbox antwortet nicht. Prüfe Strom und WLAN.", newAddress: "Neue IP-Adresse? Trag sie unter ⋮ → „Neu konfigurieren“ ein.",
    charging: "lädt", ready: "bereit", idle: "lädt nicht",
    max: "max.", peakShort: "Höchstwert", maxCurrent: "Max. Ladestrom", phase3: "3-phasig", phase1: "1-phasig", dip: "Eingestellt über die DIP-Schalter in der Wallbox.",
    box: "Wallbox",
    charge: "Laden", soc: "Ladestand", session: "Geladen", power: "Ladeleistung",
    link: "Ladeleistung anzeigen", linkText: "Die Wallbox gibt lokal keine Live-Ladewerte aus. Verknüpfe Sensoren, z. B. von EVCC, unter „Konfigurieren“.",
    wifi: "WLAN", eebus: "Energiemanager", firmware: "Firmware", cellular: "Mobilfunk", lan: "LAN", conn: "Verbindungen", network: "Netzwerk", hostname: "Hostname", mac_address: "MAC-Adresse", brand: "Hersteller", model: "Modell", apn: "Zugangspunkt (APN)", rssi: "Signal", state: "Status", connected: "Verbunden", paired: "Gekoppelt", name: "Name",
    address: "Adresse in Home Assistant", netText: "WLAN, LAN und eine feste IP-Adresse stellst du in der Weboberfläche der Wallbox ein.", netOpen: "Weboberfläche öffnen",
    none: "Noch keine Wallbox eingerichtet", noneText: "Füge deine erste Wallbox mit IP-Adresse und Konfigurationspasswort hinzu.",
    add: "Wallbox hinzufügen", current: "Strom an den Messspulen", peak: "Höchstwert je Zeitabschnitt, in Ampere.",
    h6: "6 h", h24: "24 h", d7: "7 Tage", loading: "Lädt …", noData: "Für diesen Zeitraum gibt es keine Werte.", noHist: "Der Verlauf konnte nicht geladen werden.",
    look: "Darstellung", lookFoot: "Gilt für deinen Benutzer auf allen Geräten.", color: "Farbe",
    green: "Grün", blue: "Blau", amber: "Bernstein", rose: "Rosé",
    language: "Sprache", unit: "Temperatureinheit", reboot: "Neustart", rebootSub: "Die Wallbox ist danach kurz nicht erreichbar.",
    rebootDo: "Neu starten", rebootSure: "Wirklich?", rebooted: "Neustart gesendet", device: "Gerät öffnen", configure: "Konfigurieren",
    commboard: "Com-Board", powerboard: "Power-Board", failed: "Das hat nicht geklappt", diag: "Diagnose", diagSub: "Für Fehlermeldungen. Ohne Passwort, Adressen und Seriennummern.", diagDo: "Herunterladen", diagOffline: "Diagnose herunterladen", boxes: "Weitere Wallbox",
  },
  en: {
    home: "Wallboxes", history: "History", settings: "Settings", menu: "Menu",
    ok: "All good",
    reach: (n, all) => all === 1 ? "Wallbox reachable" : `${n} of ${all} wallboxes reachable`,
    offline: "not reachable", offlineLong: "The wallbox does not answer. Check its power and Wi-Fi.", newAddress: "New IP address? Enter it under ⋮ → “Reconfigure”.",
    charging: "charging", ready: "ready", idle: "not charging",
    max: "max.", peakShort: "Highest value", maxCurrent: "Max. charge current", phase3: "3-phase", phase1: "1-phase", dip: "Set with the DIP switches inside the wallbox.",
    box: "Wallbox",
    charge: "Charging", soc: "State of charge", session: "Charged", power: "Charging power",
    link: "Show charging power", linkText: "The wallbox has no local live charging values. Link sensors, e.g. from EVCC, under “Configure”.",
    wifi: "Wi-Fi", eebus: "Energy manager", firmware: "Firmware", cellular: "Cellular", lan: "LAN", conn: "Connections", network: "Network", hostname: "Host name", mac_address: "MAC address", brand: "Manufacturer", model: "Model", apn: "Access point (APN)", rssi: "Signal", state: "Status", connected: "Connected", paired: "Paired", name: "Name",
    address: "Address in Home Assistant", netText: "Wi-Fi, LAN and a fixed IP address are set in the wallbox's own web interface.", netOpen: "Open web interface",
    none: "No wallbox set up yet", noneText: "Add your first wallbox with its IP address and configuration password.",
    add: "Add wallbox", current: "Current at the CT coils", peak: "Highest value per time slot, in amperes.",
    h6: "6 h", h24: "24 h", d7: "7 days", loading: "Loading …", noData: "There are no values for this period.", noHist: "The history could not be loaded.",
    look: "Appearance", lookFoot: "Applies to your user on all devices.", color: "Colour",
    green: "Green", blue: "Blue", amber: "Amber", rose: "Rose",
    language: "Language", unit: "Temperature unit", reboot: "Reboot", rebootSub: "The wallbox is unreachable for a moment afterwards.",
    rebootDo: "Reboot", rebootSure: "Really?", rebooted: "Reboot sent", device: "Open device", configure: "Configure",
    commboard: "Com board", powerboard: "Power board", failed: "That did not work", diag: "Diagnostics", diagSub: "For bug reports. Without password, addresses and serial numbers.", diagDo: "Download", diagOffline: "Download diagnostics", boxes: "Another wallbox",
  },
};

const DOMAIN = "openwallbox";
const LOOK_KEY = "openwallbox_look";  // saved per Home Assistant user (frontend/set_user_data)
const COLORS = ["green", "blue", "amber", "rose"];
const CONFIG_URL = `/config/integrations/integration/${DOMAIN}`;
const RANGES = { h6: 6, h24: 24, d7: 168 };
const PHASES = ["ct_l1", "ct_l2", "ct_l3"];
const CHARGING_W = 50;  // below that a charger only idles
const DEAD = new Set(["unavailable", "unknown"]);

const ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => ESC[c]);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const icon = d => `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
const I = {
  home: icon('<rect x="6" y="3" width="12" height="13" rx="3"/><path d="M12.5 6l-2.5 4h4l-2.5 4M12 16v2a3 3 0 0 0 3 3h3"/>'),
  history: icon('<path d="M4 4v16h16"/><path d="M7 15l4-5 3 3 5-7"/>'),
  settings: icon('<path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/>'),
  menu: icon('<path d="M4 7h16M4 12h16M4 17h16"/>'), check: icon('<path d="M5 12.5l4.5 4.5L19 7.5"/>'), alert: icon('<path d="M12 4 2.8 20h18.4zM12 10.5v4.500M12 17.500v.01"/>'),
  plus: icon('<path d="M12 5v14M5 12h14"/>'), wifi: icon('<path d="M2.5 9a14 14 0 0 1 19 0M6 12.8a9 9 0 0 1 12 0M9.3 16.4a4 4 0 0 1 5.4 0M12 20v.01"/>'),
  eebus: icon('<path d="M3 11l9-7 9 7M6 9.5V20h12V9.5M12.5 10l-2 3.5h3l-2 3.5"/>'), firmware: icon('<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>'),
  lan: icon('<rect x="9" y="3" width="6" height="5" rx="1"/><rect x="3" y="16" width="6" height="5" rx="1"/><rect x="15" y="16" width="6" height="5" rx="1"/><path d="M12 8v4M6 16v-4h12v4"/>'), more: icon('<path d="M6 9.500l6 6 6-6"/>'),
  cellular: icon('<path d="M5 20v-4M10 20v-8M15 20V8M20 20V4"/>'), link: icon('<path d="M10 14a4 4 0 0 0 6 .4l3-3a4 4 0 0 0-5.700-5.700l-1.500 1.500M14 10a4 4 0 0 0-6-.4l-3 3a4 4 0 0 0 5.700 5.700l1.500-1.500"/>'),
};

const calm = matchMedia("(prefers-reduced-motion: reduce)");
// A changed figure: only its new digits roll in. The text is right at once, only its picture moves.
function roll(el, s) {
  const old = el.textContent; if (old === s) return;
  el.textContent = s;
  if (calm.matches || document.hidden || !/\d/.test(old) || !/\d/.test(s) || !el.offsetWidth) return;
  const val = x => parseFloat(x.replace(/[^\d.,-]/g, "").replace(",", ".")), up = !(val(s) < val(old)), a = [...old], b = [...s], runs = [];
  const parts = b.map((ch, i) => {
    const o = a[i - b.length + a.length]; if (!/\d/.test(ch) || !/\d/.test(o || "") || o === ch) return ch;
    const box = document.createElement("span"), one = document.createElement("span");
    box.className = up ? "roll" : "roll down"; one.dataset.o = o; one.textContent = ch; box.append(one); runs.push(one); return box;
  });
  if (!runs.length) return;
  el.replaceChildren(...parts); const turn = el._roll = {};
  Promise.all(runs.map(x => x.animate([{ transform: `translateY(${up ? 100 : -100}%)` }, { transform: "none" }], { duration: 420, easing: "cubic-bezier(.2,.8,.2,1)" }).finished))
    .then(() => { if (el._roll === turn) el.textContent = el.textContent; }, () => {});
}

// Bring `from` in line with `to`, touching only what differs: focus, scrolling and running animations survive an update.
function morph(from, to) {
  const a = [...from.childNodes], b = [...to.childNodes];
  b.forEach((n, i) => {
    const o = a[i];
    if (!o) { from.appendChild(n); return; }
    if (o.nodeType !== n.nodeType || o.nodeName !== n.nodeName || (o.dataset && o.dataset.key !== n.dataset.key)) { from.replaceChild(n, o); return; }
    if (n.nodeType !== 1) { if (o.data !== n.data) o.data = n.data; return; }
    for (const { name } of [...o.attributes]) if (!n.hasAttribute(name)) o.removeAttribute(name);
    for (const { name, value } of n.attributes) if (o.getAttribute(name) !== value) o.setAttribute(name, value);
    if ("roll" in n.dataset) roll(o, n.textContent); else morph(o, n);
  });
  a.slice(b.length).forEach(n => n.remove());
}

const STYLE = `
:host {
  --fs-xs: 12px; --fs-s: 13px; --fs-m: 14px; --fs-l: 16px; --fs-xl: 19px; --fs-2xl: 22px; --fs-3xl: 28px; --fs-4xl: 34px;
  --bg: #eef1f4; --surface: #fff; --surface-solid: #fff; --line: rgba(20,32,45,.1); --fg: #14202d; --fg-2: #4b5866; --fg-3: #505d6a;
  --accent: #125c4f; --on-accent: #fff; --ok-fill: #1a855b; --warm: #a5410f; --danger: #b02e2e; --live: #1c8f5a;
  --p1: #a8571a; --p2: #1f5fae; --p3: #7a3f98;
  --font: -apple-system, BlinkMacSystemFont, "SF Pro Text", system-ui, "Segoe UI", Roboto, sans-serif;
  --font-display: -apple-system, BlinkMacSystemFont, "SF Pro Display", system-ui, "Segoe UI", Roboto, sans-serif;
  display: block; min-height: 100%; overflow-x: clip; background: var(--bg); color: var(--fg); font: 16px/1.45 var(--font); -webkit-tap-highlight-color: transparent;
}
:host([dark]) { --fg: #eef2f5; --fg-2: #a3afbb; --fg-3: #98a4b0; --line: rgba(255,255,255,.09); --accent: #3cc3ab; --on-accent: #0c1a17; --ok-fill: #1f8f63;
  --warm: #f07b4a; --danger: #f47c7c; --live: #45c988; --p1: #e59a5c; --p2: #6fa8ef; --p3: #c69be0; color-scheme: dark; }
* { box-sizing: border-box; }
button, select { font: inherit; color: inherit; } a { color: inherit; }
[hidden] { display: none !important; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; border-radius: 12px; }
.num { font-variant-numeric: tabular-nums; }
.page { max-width: 1400px; margin: 0 auto; display: grid; grid-template-columns: minmax(0, 1fr); gap: 20px;
  padding: calc(20px + env(safe-area-inset-top, 0px)) max(16px, env(safe-area-inset-right, 0px)) calc(48px + env(safe-area-inset-bottom, 0px)) max(16px, env(safe-area-inset-left, 0px)); }
.head { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 14px; min-height: 52px; } .ttl { display: flex; align-items: center; gap: 6px; margin-right: auto; min-width: 0; }
.head h1 { font: 700 var(--fs-2xl)/1.1 var(--font-display); letter-spacing: -.02em; margin: 0; }
.sub { display: flex; align-items: center; gap: 8px; margin: 5px 0 0; font-size: var(--fs-s); line-height: 1.35; color: var(--fg-2); } .sub .lamp { background: var(--ok-fill); } .sub.bad { color: var(--danger); font-weight: 600; } .sub.bad .lamp { background: var(--danger); }
.menu { width: 44px; height: 44px; border: 0; background: none; cursor: pointer; display: grid; place-items: center; margin-left: -10px; } .menu svg { width: 24px; height: 24px; }
.tabs { display: flex; gap: 2px; padding: 3px; border-radius: 12px; background: var(--line); }
.tabs button { border: 0; background: transparent; padding: 7px 14px; border-radius: 9px; font-size: var(--fs-s); font-weight: 600; color: var(--fg-2); cursor: pointer; transition: color 160ms ease; }
.tabs button[aria-selected="true"] { background: var(--surface-solid); color: var(--fg); box-shadow: 0 1px 3px rgba(0,0,0,.12); }
.tabs svg { display: none; width: 22px; height: 22px; }
.view { display: grid; grid-template-columns: minmax(0, 1fr); gap: 20px; }
.card { position: relative; min-width: 0; border-radius: 26px; padding: 20px; background: var(--surface); }
.chip { display: inline-flex; align-items: center; gap: 8px; padding: 8px 16px; border-radius: 12px; border: 1px solid transparent; background: var(--surface); font-size: var(--fs-s); color: var(--fg); text-decoration: none; }
button.chip, a.chip { cursor: pointer; min-height: 40px; font-weight: 600; } .chip b { color: var(--fg); font-weight: 600; } .chip svg { color: var(--accent); flex: none; }
.label { display: block; font-size: var(--fs-s); font-weight: 650; }
.hint { margin: 0; font-size: var(--fs-xs); color: var(--fg-3); }
.link { display: inline-flex; align-items: center; min-height: 40px; border: 0; background: none; padding: 0; color: var(--accent); font-size: var(--fs-s); font-weight: 600; cursor: pointer; text-decoration: none; }
@media (hover: hover) { .tabs button:hover, button.chip:hover, a.chip:hover, a.chip:hover b, button.chip:hover b, .tile:hover .nm, .read:hover b, .meter:hover b, .fact:hover .huge, .seg button:hover { color: var(--accent); } .link:hover { text-decoration: underline; } }
/* wallbox tiles */
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 280px), 1fr)); gap: 14px; }
.tile { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: 4px 14px; text-align: left; border: 0; font: inherit; color: inherit; cursor: pointer; padding: 14px 20px; min-height: 80px; border-radius: 22px; }
.tile .nm, .tile .st { grid-column: 1; } .tile .nm { align-self: end; font-size: var(--fs-l); font-weight: 650; overflow-wrap: anywhere; } .tile .st { align-self: start; display: flex; align-items: center; gap: 8px; font-size: var(--fs-s); color: var(--fg-2); }
.tile .big { grid-column: 2; grid-row: 1 / span 2; font: 700 var(--fs-3xl)/1 var(--font-display); letter-spacing: -.03em; white-space: nowrap; } .big small { font-size: .55em; font-weight: 650; letter-spacing: 0; color: var(--fg-2); margin-left: 4px; } .tile .cap { grid-column: 2; grid-row: 1 / span 2; font-size: var(--fs-s); color: var(--fg-2); white-space: nowrap; }
.lamp { flex: none; width: 9px; height: 9px; border-radius: 50%; background: var(--fg-3); } .lamp.on { background: var(--live); box-shadow: 0 0 0 3px color-mix(in srgb, var(--live) 25%, transparent); } .lamp.bad { background: var(--danger); }
.tile[aria-pressed="true"] { outline: 2px solid var(--accent); outline-offset: -2px; }
/* the wallbox and its charging */
.top { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: 20px; }
.c-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 4px 12px; } .c-head h2 { margin: 0; font: 650 var(--fs-l)/1.3 var(--font-display); overflow-wrap: anywhere; }
.top.open { align-items: start; }
.unit { display: grid; grid-template-columns: 210px minmax(0, 1fr); gap: 34px; align-items: center; padding: 14px 8px 8px; }
.dev { display: block; width: 100%; height: auto; overflow: visible; } .dev .led { fill: #5b6670; transition: fill 600ms ease; } .dev .led.ok { fill: #e9eef2; } .dev .led.go { fill: #45c988; } .dev .led.bad { fill: #e25b5b; }
.dev .led.go { animation: breathe 3.2s ease-in-out infinite alternate; } @keyframes breathe { to { opacity: .45; } }
:host([dark]) .dev { filter: brightness(.88); } :host([dark]) .cab { stop-color: #56626d; } :host([dark]) .plug { fill: #6a7681; }
.meters { display: grid; gap: 4px; } .meters .label { margin-bottom: 6px; }
.meter { display: grid; grid-template-columns: 26px minmax(0, 1fr) 74px; align-items: center; gap: 12px; min-height: 48px; border: 0; background: none; padding: 0; text-align: left; cursor: pointer; }
.meter > span:first-child { font-size: var(--fs-s); font-weight: 600; color: var(--fg-2); } .meter b { text-align: right; font: 650 var(--fs-xl)/1 var(--font-display); letter-spacing: -.01em; white-space: nowrap; }
.track { position: relative; height: 12px; border-radius: 6px; overflow: hidden; background: var(--line); } .track::after { content: ""; position: absolute; inset: 0; border-radius: inherit; box-shadow: var(--carve); }
.track i { display: block; height: 100%; border-radius: 0 3px 3px 0; background: var(--accent); transform-origin: left; transform: scaleX(var(--v)); transition: transform .6s cubic-bezier(.2,.8,.2,1); }
.scale { display: flex; justify-content: space-between; margin: 0 86px 0 38px; font-size: var(--fs-xs); color: var(--fg-3); }
.state { display: inline-flex; align-items: center; gap: 8px; font-size: var(--fs-s); font-weight: 600; color: var(--fg-2); }
.reads { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); margin-top: 16px; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); padding-top: 14px; }
.read { display: grid; align-content: start; gap: 3px; min-width: 0; min-height: 44px; text-align: left; border: 0; border-left: 1px solid var(--cut-d); box-shadow: inset 1px 0 0 var(--cut-l); padding: 2px 14px; background: none; cursor: pointer; } .read:first-child { border-left: 0; box-shadow: none; padding-left: 0; }
.read span { display: flex; align-items: center; gap: 6px; font-size: var(--fs-xs); color: var(--fg-3); } .read svg { flex: none; width: 14px; height: 14px; } .read b { font-size: var(--fs-m); font-weight: 600; overflow-wrap: anywhere; }
.read .more { width: 12px; height: 12px; transition: transform .25s ease; } .read[aria-expanded="true"] .more { transform: rotate(180deg); }
.conn { margin-top: 16px; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); padding-top: 18px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 250px), 1fr)); gap: 22px 32px; }
.conn section { min-width: 0; } .conn h3 { display: flex; align-items: center; gap: 8px; margin: 0 0 4px; font: 650 var(--fs-m)/1.3 var(--font-display); } .conn h3 svg { width: 16px; height: 16px; color: var(--fg-3); }
.conn dl { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 0 14px; margin: 0; font-size: var(--fs-s); } .conn dt { padding: 5px 0; color: var(--fg-2); } .conn dd { margin: 0; padding: 5px 0; text-align: right; font-weight: 600; overflow-wrap: anywhere; user-select: text; }
.conn footer { grid-column: 1 / -1; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); padding-top: 12px; } .conn footer p { margin: 8px 0 0; font-size: var(--fs-s); color: var(--fg-2); }
.unit .reads { grid-template-columns: repeat(2, minmax(0, 1fr)); row-gap: 30px; margin: 0; border: 0; box-shadow: none; padding: 0; } .unit .read:nth-child(odd) { border-left: 0; box-shadow: none; padding-left: 0; } .unit .read b { font-size: var(--fs-l); }
.side { display: flex; flex-direction: column; gap: 18px; } .side .limits { margin-top: auto; }
.soc { display: grid; gap: 10px; width: 100%; border: 0; background: none; padding: 0; text-align: left; cursor: pointer; } .soc > span:first-child { display: flex; justify-content: space-between; align-items: baseline; color: var(--fg-2); font-size: var(--fs-s); } .soc .huge { font: 700 var(--fs-4xl)/1 var(--font-display); letter-spacing: -.03em; color: var(--fg); }
.cells { display: grid; grid-template-columns: repeat(20, minmax(0, 1fr)); gap: 3px; height: 58px; padding: 8px; border-radius: 10px; background: var(--line); }
.cells i { border-radius: 3px; background: color-mix(in srgb, var(--fg-3) 16%, transparent); box-shadow: inset 1px 1px 2px var(--cut-d); transition: background-color 400ms ease; } .cells i.full { background: linear-gradient(145deg, color-mix(in srgb, var(--live) 86%, #fff), var(--live) 45%, color-mix(in srgb, var(--live) 88%, #000)); box-shadow: inset 1px 1px 0 #ffffff59, 1px 1px 2px #0003; } .cells.low i.full { background: var(--warm); } .cells i.next { background: var(--live); animation: cell 1.6s ease-in-out infinite alternate; } @keyframes cell { from { opacity: .2; } to { opacity: .85; } }
.facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 14px; } .fact { border: 0; background: none; padding: 0; text-align: left; cursor: pointer; } .fact .huge { display: block; font: 700 var(--fs-2xl)/1.2 var(--font-display); letter-spacing: -.02em; } .fact span { font-size: var(--fs-s); color: var(--fg-2); }
.limits { display: grid; gap: 10px; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); padding-top: 14px; } .limits > div { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; font-size: var(--fs-s); color: var(--fg-2); } .limits b { color: var(--fg); font-size: var(--fs-l); }
.note { margin-top: auto; display: grid; gap: 4px; justify-items: start; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); padding-top: 14px; } .note p { margin: 0; font-size: var(--fs-s); color: var(--fg-2); }
.empty { display: grid; gap: 8px; justify-items: start; padding: 28px; } .empty h2 { margin: 0; font: 700 var(--fs-xl)/1.2 var(--font-display); } .empty p { margin: 0 0 8px; color: var(--fg-2); }
.warn { display: flex; align-items: center; gap: 10px; margin-top: 10px; font-size: var(--fs-s); font-weight: 600; color: var(--danger); } .warn svg { flex: none; } .warn .link { margin-right: 16px; text-align: left; }
/* history */
.bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; }
.seg { display: flex; flex-wrap: wrap; gap: 4px; padding: 3px; border-radius: 12px; background: var(--line); } .seg button { border: 0; background: transparent; padding: 7px 12px; min-height: 34px; border-radius: 9px; font-size: var(--fs-s); cursor: pointer; color: var(--fg-2); }
.seg button[aria-pressed="true"] { background: var(--surface-solid); color: var(--fg); font-weight: 600; }
.legend { display: flex; flex-wrap: wrap; gap: 6px 20px; margin: 12px 0 4px; font-size: var(--fs-s); color: var(--fg-2); min-height: 22px; } .legend i { display: inline-block; width: 14px; height: 4px; border-radius: 2px; margin-right: 6px; vertical-align: middle; } .legend b { color: var(--fg); }
.plot { position: relative; min-height: 264px; display: grid; } .plot svg { display: block; width: 100%; touch-action: pan-y; } .plot text { font-size: 12px; fill: var(--fg-3); } .plot .grid { stroke: var(--line); } .plot .cur { stroke: var(--fg-3); stroke-dasharray: 3 3; } .plot p { align-self: center; justify-self: center; color: var(--fg-2); }
/* settings */
.sets { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 380px), 1fr)); gap: 20px; align-items: start; }
.group { display: grid; gap: 10px; min-width: 0; } .group h2 { margin: 0 4px; font: 700 var(--fs-l)/1.2 var(--font-display); overflow-wrap: anywhere; } .group .card { padding: 2px 18px; } .group .hint { margin: 0 4px; }
.row { display: flex; align-items: center; justify-content: space-between; gap: 8px 16px; min-height: 58px; padding: 10px 0; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); font-size: var(--fs-m); } .row:first-child { border-top: 0; box-shadow: none; } .row small { display: block; font-size: var(--fs-xs); color: var(--fg-3); } .row > span { min-width: 0; } .row > b { font-weight: 600; overflow-wrap: anywhere; text-align: right; } .row > .btn { flex: none; } .row.wrap { flex-wrap: wrap; }
.row select { appearance: none; -webkit-appearance: none; min-height: 40px; max-width: 60%; padding: 6px 34px 6px 14px; border-radius: 12px; font-size: var(--fs-s); font-weight: 600; text-overflow: ellipsis; border: 1px solid var(--line); background: var(--surface-solid); cursor: pointer; }
.btn { min-height: 40px; padding: 8px 16px; border-radius: 12px; border: 0; background: var(--line); font-size: var(--fs-s); font-weight: 600; cursor: pointer; transition: box-shadow 160ms ease, transform 160ms ease; } .btn.sure { background: var(--danger) !important; color: #fff !important; } :host([dark]) .btn.sure { background: #b93c3c !important; } .btn:disabled, .row select:disabled { opacity: .45; cursor: default; }
.links { display: flex; flex-wrap: wrap; gap: 0 20px; padding: 8px 0; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); }
.toast { position: fixed; z-index: 30; left: 50%; bottom: calc(20px + env(safe-area-inset-bottom, 0px)); transform: translateX(-50%); max-width: min(520px, calc(100vw - 32px)); padding: 12px 18px; border-radius: 16px; background: var(--surface-solid); font-size: var(--fs-s); font-weight: 600; box-shadow: 0 10px 30px rgba(0,0,0,.25); }
@media (max-width: 900px) { .top { grid-template-columns: minmax(0, 1fr); } }
@media (max-width: 600px) {
  .page { padding-bottom: calc(110px + env(safe-area-inset-bottom, 0px)); }
  .tabs { position: fixed; z-index: 15; left: 50%; bottom: calc(14px + env(safe-area-inset-bottom, 0px)); transform: translateX(-50%); gap: 4px; padding: 5px; border-radius: 999px; background: var(--surface-solid); box-shadow: 0 8px 24px rgba(0,0,0,.18); }
  .tabs button { display: grid; justify-items: center; gap: 2px; min-width: 92px; padding: 7px 10px 6px; border-radius: 999px; font-size: var(--fs-xs); } .tabs svg { display: block; }
  .tiles { gap: 12px; } .tile { padding: 12px 18px; min-height: 72px; } .reads { grid-template-columns: repeat(2, minmax(0, 1fr)); row-gap: 14px; } .read:nth-child(odd) { border-left: 0; box-shadow: none; padding-left: 0; } .unit { grid-template-columns: 104px minmax(0, 1fr); gap: 18px; padding: 12px 0 4px; } .unit .reads { grid-template-columns: minmax(0, 1fr); row-gap: 8px; } .unit .read { border-left: 0; box-shadow: none; padding-left: 0; } .meter { grid-template-columns: 20px minmax(0, 1fr) 58px; gap: 8px; } .meter b { font-size: var(--fs-l); } .scale { margin: 0 66px 0 28px; } .toast { bottom: calc(98px + env(safe-area-inset-bottom, 0px)); }
}
@media (prefers-reduced-motion: reduce) { .dev .led.go, .cells i.next { animation: none; } .track i, .btn, .read .more { transition: none; } }
/* ---------- Relief: everything is formed out of one surface, light from the top left ---------- */
:host {
  --bg: #e1e6ec; --s-lo: #b4bec9; --face-hi: #edf1f5; --face-lo: #d6dde4; --rim: #ffffffd0; --surface-solid: var(--face-hi);
  --face: linear-gradient(145deg, var(--face-hi), var(--face-lo)); --well: linear-gradient(145deg, var(--face-lo), var(--face-hi)); --sh-d: color-mix(in srgb, var(--s-lo) 85%, transparent); --sh-l: #ffffffcc;
  --cap: linear-gradient(#ffffff, #eef2f5); --cap-ink: var(--accent); --key-ink: #14202d; --lift: 1px 1px 1px #14202d1f, 2px 3px 5px #14202d2b, 5px 8px 14px #14202d2e; --sunk: inset 2px 2px 5px #14202d4d, inset -1px -1px 3px #ffffffcc;
  --cut-d: #14202d24; --cut-l: #ffffffa6; --carve: inset 2px 2px 4px #14202d52, inset -1px -1px 2px #ffffff80; --sheen: #ffffff8c;
  --pressed: inset 3px 3px 8px var(--s-lo), inset -3px -3px 7px var(--sh-l); --shadow: 10px 10px 24px var(--sh-d), -8px -8px 20px var(--sh-l), inset 1px 1px 0 var(--rim); --raised: 4px 4px 10px var(--sh-d), -4px -4px 9px var(--sh-l), inset 1px 1px 0 var(--rim);
}
:host([dark]) { --bg: #20272f; --s-lo: #0c1014; --face-hi: #2b343e; --face-lo: #181e24; --rim: #ffffff17; --sh-d: #0b0f13d9; --sh-l: #36414c80; --pressed: inset 3px 3px 8px #0a0d11, inset -2px -2px 6px #3a455080; --cap: linear-gradient(#dfe5ea, #c6ced6); --cap-ink: #0d5a43; --lift: 1px 1px 1px #0006, 3px 4px 7px #0007, 5px 8px 14px #0006; --sunk: inset 2px 2px 5px #0009, inset -1px -1px 3px #ffffff80; --cut-d: #00000073; --cut-l: #ffffff12; --carve: inset 2px 2px 4px #000000a6, inset -1px -1px 2px #ffffff24; --sheen: #ffffff12; }
:host([color="blue"]) { --accent: #0b53ae; } :host([color="amber"]) { --accent: #8a3a0c; } :host([color="rose"]) { --accent: #a01548; }
:host([dark][color="blue"]) { --accent: #6db0ff; --cap-ink: #0a4a9c; } :host([dark][color="amber"]) { --accent: #f59a62; --cap-ink: #7c340b; } :host([dark][color="rose"]) { --accent: #ff86a8; --cap-ink: #911341; }
:host .card { background: var(--face); transition: box-shadow 600ms ease; box-shadow: var(--shadow), var(--glow, 0 0 transparent); } :host .chip { background: var(--face); box-shadow: var(--raised); } :host :is(button.chip, a.chip, .tile):active { box-shadow: var(--pressed); }
:host :is(.tabs, .seg) { background: var(--well); box-shadow: var(--pressed); padding: 5px; border-radius: 17px; isolation: isolate; } :host :is(.tabs, .seg) button { border-radius: 12px; }
:host :is(.tabs, .seg) button { position: relative; } :host :is(.tabs button[aria-selected="true"], .seg button[aria-pressed="true"]) { background: none; color: var(--cap-ink); box-shadow: none; }
:host :is(.tabs button[aria-selected="true"], .seg button[aria-pressed="true"])::before { content: ""; position: absolute; inset: 0; z-index: -1; border-radius: inherit; background: var(--cap); box-shadow: var(--lift); } :host :is(.tabs, .seg) button:active::before { box-shadow: var(--sunk); }
/* the light follows the mouse over a card (--lx, --ly: -1 to 1, set on the page) */
.card { isolation: isolate; } .card::after { content: ""; position: absolute; inset: 0; z-index: -1; border-radius: inherit; pointer-events: none; opacity: 0; transition: opacity 260ms ease; background: radial-gradient(70% 70% at calc(50% + var(--lx, 0) * 50%) calc(50% + var(--ly, 0) * 50%), var(--sheen), transparent); }
@media (hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference) { .card:hover::after { opacity: 1; } }
/* while charging, a card is lit softly from below */
:host .card.lit { --glow: 0 14px 34px -10px color-mix(in srgb, var(--live) 55%, transparent); background: radial-gradient(120% 90% at 50% 125%, color-mix(in srgb, var(--live) 34%, transparent), transparent 72%), var(--face); }
.roll { display: inline-block; clip-path: inset(0 -.08em); } .roll > span { display: inline-block; position: relative; } .roll > span::before { content: attr(data-o); position: absolute; left: 0; top: -100%; } .roll.down > span::before { top: 100%; }
:host .btn { background: var(--cap); color: var(--key-ink); box-shadow: var(--lift); } :host .btn:not(:disabled):active { box-shadow: var(--sunk); transform: scale(.96); }
:host .row select { background: var(--face-hi) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' fill='none' stroke='%237c8894' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M2.5 4.500 6 8l3.500-3.500'/%3E%3C/svg%3E") no-repeat right 12px center; border-color: transparent; box-shadow: var(--raised); } :host .plot { padding: 12px; border-radius: 16px; background: var(--well); box-shadow: var(--pressed); }
:host .cells { background: var(--well); box-shadow: var(--pressed); } :host .track { background: var(--well); }
@media (max-width: 600px) { :host .tabs { border-radius: 999px; background: var(--face); box-shadow: var(--shadow); } :host .tabs button { border-radius: 999px; } }
`;

class OpenWallboxPanel extends HTMLElement {
  constructor() {
    super();
    this._tab = "home"; this._range = "h24"; this._hist = null; this._sure = null; this._look = { color: "green" };
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `<style>${STYLE}</style><div class="page"></div><div class="toast" role="status" hidden></div>`;
    this._page = root.querySelector(".page"); this._toastEl = root.querySelector(".toast");
    root.addEventListener("click", e => this._click(e));
    root.addEventListener("change", e => this._change(e));
    root.addEventListener("pointermove", e => { this._hover(e); this._light(e); }); root.addEventListener("pointerdown", e => this._hover(e));
    root.addEventListener("pointerout", e => { if (this._at != null && !(e.relatedTarget && e.relatedTarget.closest && e.relatedTarget.closest(".plot"))) { this._at = null; this._render(); } });
  }
  set panel(p) { this._config = (p && p.config) || {}; this._render(); }
  set narrow(n) { this._narrow = n; this._render(); }
  set hass(h) { const first = !this._hass; this._hass = h; if (first) this._loadLook(); this._render(); }
  connectedCallback() {
    this._sel = new URLSearchParams(location.search).get("box") || this._sel;  // opened from a dashboard card
    this._size = new ResizeObserver(() => { const w = this.clientWidth; if (w !== this._w) { this._w = w; this._render(); } });
    this._size.observe(this);
    this._timer = setInterval(() => { if (this._tab === "history") this._load(true); }, 300000);
  }
  disconnectedCallback() { this._size.disconnect(); clearInterval(this._timer); clearTimeout(this._sureTimer); }

  get t() { return TEXT[(this._hass.language || "en").startsWith("de") ? "de" : "en"]; }
  num(v, d = 1) { return Number(v).toLocaleString(this._hass.language, { minimumFractionDigits: d, maximumFractionDigits: d }); }

  // ---------- data ----------
  // One wallbox per device of this integration: its entities by translation key, and the linked sensors of its entry.
  _boxes() {
    const h = this._hass, linked = (this._config || {}).boxes || {}, boxes = new Map();
    for (const e of Object.values(h.entities || {})) {
      if (e.platform !== DOMAIN || !e.device_id) continue;
      const dev = (h.devices || {})[e.device_id]; if (!dev) continue;
      if (!boxes.has(dev.id)) {
        const entry = (dev.config_entries || []).find(id => id in linked);
        boxes.set(dev.id, { id: dev.id, name: dev.name_by_user || dev.name || "Wallbox", url: /^https?:\/\//.test(dev.configuration_url || "") ? dev.configuration_url : "", entry, ids: {}, links: linked[entry] || {} });
      }
      boxes.get(dev.id).ids[e.translation_key] = e.entity_id;
    }
    return [...boxes.values()].map(b => this._read(b)).sort((a, b) => a.name.localeCompare(b.name, h.language, { numeric: true }));
  }
  _read(b) {
    const states = this._hass.states, st = id => (id ? states[id] : undefined);
    const val = id => { const s = st(id); const v = s ? parseFloat(s.state) : NaN; return Number.isFinite(v) ? v : null; };
    b.st = key => st(b.ids[key]); b.val = key => val(b.ids[key]);
    b.online = Object.values(b.ids).some(id => st(id) && st(id).state !== "unavailable");
    const p = st(b.links.charge_power), unit = p && p.attributes.unit_of_measurement, w = val(b.links.charge_power);
    b.power = w === null ? null : w * ({ kW: 1000, MW: 1e6 }[unit] || 1);
    b.soc = val(b.links.vehicle_soc);
    b.energy = val(b.links.session_energy) === null ? null : st(b.links.session_energy);
    b.linked = ["charge_power", "vehicle_soc", "session_energy"].some(k => b.links[k]);
    b.phases = !!b.links.ct_coils && PHASES.some(k => b.ids[k]);  // only with measuring coils, else the wallbox reports idle values
    b.charging = b.power !== null && b.power > CHARGING_W;
    b.max = b.val("max_current_3p") ?? b.val("max_current_1p");
    return b;
  }
  _text(s) { return !s || DEAD.has(s.state) ? "–" : this._hass.formatEntityState ? this._hass.formatEntityState(s) : s.state; }
  _amp(v) { return v === null ? "–" : `${this.num(v, 1)} A`; }

  // ---------- look ----------
  async _loadLook() {
    try { this._setLook(JSON.parse(localStorage.getItem(LOOK_KEY)) || {}); } catch (_) { /* no storage */ }
    try { const r = await this._hass.callWS({ type: "frontend/get_user_data", key: LOOK_KEY }); if (r && r.value) this._setLook(r.value); } catch (_) { /* keep the default */ }
    this._render();
  }
  _setLook(v) {
    if (COLORS.includes(v.color)) this._look.color = v.color;
  }
  _saveLook(v) {
    this._setLook(v); this._render();
    try { localStorage.setItem(LOOK_KEY, JSON.stringify(this._look)); } catch (_) { /* no storage */ }
    this._hass.callWS({ type: "frontend/set_user_data", key: LOOK_KEY, value: { ...this._look } }).catch(err => this._toast(this._why(err)));
  }

  // ---------- actions ----------
  _why(err) { return `${this.t.failed}${err && err.message ? `: ${err.message}` : ""}`; }
  _toast(text) {
    this._toastEl.textContent = text; this._toastEl.hidden = false;
    clearTimeout(this._toastTimer); this._toastTimer = setTimeout(() => { this._toastEl.hidden = true; }, 6000);
  }
  _more(entityId) { this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId }, bubbles: true, composed: true })); }
  _go(path) { history.pushState(null, "", path); window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } })); }
  async _call(domain, service, data) {
    try { await this._hass.callService(domain, service, data, undefined, false); return true; } catch (err) { this._toast(this._why(err)); return false; }
  }
  async _click(e) {
    const a = e.target.closest("a[href^='/']");
    if (a) { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); this._go(a.getAttribute("href")); return; }
    const b = e.target.closest("[data-tab],[data-box],[data-more],[data-range],[data-color],[data-reboot],[data-diag],[data-conn],[data-menu]"); if (!b) return;
    const d = b.dataset;
    if ("menu" in d) this.dispatchEvent(new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }));
    else if (d.tab) this._glide(b, () => { this._tab = d.tab; this._at = null; this._render(); this._load(); });
    else if (d.box) this._glide(b, () => { this._sel = d.box; this._at = null; this._render(); this._load(); });
    else if (d.more) this._more(d.more);
    else if (d.range) this._glide(b, () => { this._range = d.range; this._at = null; this._render(); this._load(); });
    else if (d.color) this._glide(b, () => this._saveLook({ color: d.color }));
    else if ("conn" in d) { this._conn = !this._conn; this._render(); }
    else if (d.diag) this._diagnostics(d.diag);
    else if (d.reboot) {  // asks once, inline: a second tap within 4 s does it
      clearTimeout(this._sureTimer);
      if (this._sure !== d.reboot) { this._sure = d.reboot; this._sureTimer = setTimeout(() => { this._sure = null; this._render(); }, 4000); this._render(); return; }
      this._sure = null; this._render();
      if (await this._call("button", "press", { entity_id: d.reboot })) this._toast(this.t.rebooted);
    }
  }
  _mayDiagnose() { const h = this._hass; return h.user && h.user.is_admin && h.config && (h.config.components || []).includes("diagnostics"); }
  // Home Assistant's own diagnostics download of this wallbox's config entry. Its menu hides it while the setup has failed.
  async _diagnostics(entry) {
    try {
      const { path } = await this._hass.callWS({ type: "auth/sign_path", path: `/api/diagnostics/config_entry/${entry}` });
      const a = document.createElement("a"); a.href = path; a.download = ""; a.target = "_blank"; a.rel = "noopener";
      document.body.append(a); a.click(); a.remove();
    } catch (err) { this._toast(this._why(err)); }
  }
  async _change(e) {
    const s = e.target.closest("select[data-entity]"); if (!s) return;
    await this._call("select", "select_option", { entity_id: s.dataset.entity, option: s.value });
    this._render();  // a failed choice goes back to what the wallbox reports
  }

  // where the mouse is over a card: its light follows
  _light(e) {
    const c = e.pointerType === "mouse" && !calm.matches && e.target.closest && e.target.closest(".card"); if (!c) return;
    const r = c.getBoundingClientRect(), at = (v, a, size) => ((v - a) / size * 2 - 1).toFixed(2);
    this.style.setProperty("--lx", at(e.clientX, r.left, r.width)); this.style.setProperty("--ly", at(e.clientY, r.top, r.height));
  }
  // runs a change and lets the bright key glide from the old choice to the new one
  _glide(button, change) {
    const well = button.closest(".tabs, .seg"), on = '[aria-selected="true"], [aria-pressed="true"]', from = well && well.querySelector(on), a = from && from.getBoundingClientRect();
    change();
    const to = well && well.isConnected && well.querySelector(on); if (!a || !to || to === from || calm.matches) return;
    const b = to.getBoundingClientRect(); if (Math.abs(a.top - b.top) > 4) return;  // wrapped onto another line
    to.animate([{ transform: `translateX(${a.left - b.left}px)`, width: `${a.width}px` }, { transform: "none", width: `${b.width}px` }], { duration: 280, easing: "cubic-bezier(.3,.9,.3,1)", pseudoElement: "::before" });
  }

  // ---------- drawing ----------
  _render() {
    if (!this._hass || !this._config) return;
    const boxes = this._boxes(), t = this.t, dark = !!(this._hass.themes && this._hass.themes.darkMode);
    this.toggleAttribute("dark", dark);
    if (this.getAttribute("color") !== this._look.color) this.setAttribute("color", this._look.color);
    let box = boxes.find(b => b.id === this._sel) || boxes.find(b => b.charging) || boxes[0]; if (box) this._sel = box.id;  // stays, also when another one starts charging
    const measured = boxes.filter(b => b.phases);  // the history shows the phases, so it is there only with them
    if (this._tab === "history" && !measured.length) this._tab = "home";
    if (this._tab === "history" && !box.phases) box = measured[0];
    this._box = box;
    const view = !box && this._tab !== "settings" ? this._empty() : this._tab === "home" ? this._home(boxes, box) : this._tab === "history" ? this._history(measured, box) : this._settings(boxes);
    const next = document.createElement("div");
    next.innerHTML = `<header class="head"><div class="ttl"><button class="menu" data-menu aria-label="${t.menu}" ${this._narrow ? "" : "hidden"}>${I.menu}</button><div><h1>${t[this._tab]}</h1>${this._tab === "home" && box ? this._status(boxes) : ""}</div></div>
      <div class="tabs" role="tablist">${["home", ...(measured.length ? ["history"] : []), "settings"].map(k => `<button role="tab" data-tab="${k}" aria-selected="${k === this._tab}">${I[k]}${t[k]}</button>`).join("")}</div></header>
      <main class="view" data-key="${this._tab}">${view}</main>`;
    morph(this._page, next);
    this.shadowRoot.querySelectorAll("select[data-entity]").forEach(s => { if (s.value !== s.dataset.value && this.shadowRoot.activeElement !== s) s.value = s.dataset.value; });
  }
  _empty() {
    const t = this.t;
    return `<section class="card empty"><h2>${t.none}</h2><p>${t.noneText}</p><a class="chip" href="${CONFIG_URL}">${I.plus}${t.add}</a></section>`;
  }
  _tiles(boxes, box) {
    if (boxes.length < 2) return "";
    const t = this.t;
    return `<section class="tiles" aria-label="${t.home}">${boxes.map(b => {
      const say = !b.online ? t.offline : b.charging ? `${t.charging}${b.soc !== null ? `, ${this.num(b.soc, 0)} %` : ""}` : b.power !== null ? t.idle : t.ready;
      const val = !b.online ? "" : b.power !== null ? `<span class="big num"><span data-roll>${this.num(b.power / 1000, 1)}</span><small>kW</small></span>` : b.max !== null ? `<span class="cap num">${t.max} ${this.num(b.max, 0)} A</span>` : "";
      return `<button class="card tile ${b.online && b.charging ? "lit" : ""}" data-key="${b.id}" data-box="${b.id}" aria-pressed="${b === box}"><span class="nm">${esc(b.name)}</span><span class="st"><i class="lamp ${!b.online ? "bad" : b.charging ? "on" : ""}"></i>${say}</span>${val}</button>`;
    }).join("")}</section>`;
  }
  _status(boxes) {
    const t = this.t, down = boxes.filter(b => !b.online), load = boxes.filter(b => b.charging);
    const kw = load.length > 1 ? `, ${this.num(load.reduce((s, b) => s + b.power, 0) / 1000, 1)} kW` : "";  // one alone is shown below anyway
    return down.length ? `<p class="sub bad"><i class="lamp"></i><span>${esc(down.map(b => b.name).join(", "))} ${t.offline}</span></p>`
      : `<p class="sub num"><i class="lamp"></i><span>${t.ok}, ${t.reach(boxes.length, boxes.length)}${kw}</span></p>`;
  }
  _home(boxes, box) {
    const t = this.t;
    return `${this._tiles(boxes, box)}
      <div class="top ${this._conn ? "open" : ""}" data-key="${box.id}"><section class="card"><div class="c-head"><h2>${esc(box.name)}</h2><span class="state"><i class="lamp ${!box.online ? "bad" : box.charging ? "on" : ""}"></i>${!box.online ? t.offline : box.charging ? t.charging : box.power !== null ? t.idle : t.ready}</span></div>
        ${box.online ? "" : `<div class="warn">${I.alert}<span>${t.offlineLong}${this._hass.user && this._hass.user.is_admin ? ` <a class="link" href="${CONFIG_URL}">${t.newAddress}</a>` : ""}${this._mayDiagnose() && box.entry ? ` <button class="link" data-diag="${esc(box.entry)}">${t.diagOffline}</button>` : ""}</span></div>`}
        ${this._unit(box, box.phases ? "" : this._reads(box))}
        ${box.phases ? this._reads(box) : ""}
        ${this._conn ? this._connections(box) : ""}</section>
        ${this._charge(box)}</div>`;
  }
  _reads(box) {
    const t = this.t;
    return `<div class="reads">${[this._onLan(box) ? "lan:lan" : "wifi:wlan", "eebus:eebus", "firmware:firmware", "cellular:cellular"].map(p => { const [k, key] = p.split(":"); const id = box.ids[key], opens = k !== "firmware";
          return id ? `<button class="read" ${opens ? `data-conn aria-expanded="${!!this._conn}"` : `data-more="${id}"`}><span>${I[k]}${t[k]}${opens ? I.more.replace("<svg", '<svg class="more"') : ""}</span><b>${esc(this._text(box.st(key)))}</b></button>` : ""; }).join("")}</div>`;
  }
  // the wallbox is in the network by cable: LAN is on and there is no Wi-Fi connection
  _onLan(b) { const s = k => (b.st(k) || {}).state; return s("lan") === "enabled" && ["disabled", "disconnected"].includes(s("wlan")); }
  // what the wallbox reports about its connections; it has no local values for IP settings or Wi-Fi signal
  _connections(b) {
    // the state of these two is the name of the network or device, unless it is one of the fixed words
    const t = this.t, named = { wlan: [t.connected, t.network, "disabled", "disconnected"], eebus: [t.paired, t.name, "paired", "not_paired"] };
    const part = (icon, key, ...names) => { const s = b.st(key); if (!s) return "";
      const [yes, label, ...words] = named[key] || [], rows = yes && !DEAD.has(s.state) && !words.includes(s.state) ? [[t.state, yes], [label, s.state]] : [[t.state, this._text(s)]];
      for (const n of names) { const v = s.attributes[n]; if (v !== undefined && v !== null && v !== "") rows.push([t[n], n === "rssi" ? `${v} dBm` : v]); }
      return `<section data-key="${key}"><h3>${I[icon]}${t[icon]}</h3><dl>${rows.map(([l, v]) => `<dt>${l}</dt><dd>${esc(String(v))}</dd>`).join("")}</dl></section>`; };
    return `<div class="conn" role="group" aria-label="${t.conn}">${part("wifi", "wlan", "hostname", "mac_address")}${part("lan", "lan", "hostname", "mac_address")}${part("cellular", "cellular", "rssi", "apn")}${part("eebus", "eebus", "brand", "model")}
      ${b.url ? `<footer><dl><dt>${t.address}</dt><dd>${esc(b.url.replace(/^https?:\/\//, "").replace(/\/$/, ""))}</dd></dl><p>${t.netText}</p><a class="link" href="${esc(b.url)}" target="_blank" rel="noopener noreferrer">${t.netOpen}</a></footer>` : ""}</div>`;
  }
  // the device as a front view (housing, glass front with status light, Type 2 connector) and beside it one meter per phase, or what else there is to say
  _unit(b, beside) {
    const t = this.t, led = !b.online ? "bad" : b.charging ? "go" : "ok", vals = PHASES.map(k => b.val(k));
    const need = Math.max(b.max ?? 16, ...vals.map(v => Math.abs(v ?? 0))), end = [16, 20, 25, 32, 40, 50, 63, 80, 100, 125, 160, 200].find(x => x >= need) || Math.ceil(need);
    const pins = [[-9, -13, 3], [9, -13, 3], [-17, 2, 4.6], [0, 2, 4.6], [17, 2, 4.6], [-9, 17, 4.6], [9, 17, 4.6]];
    const say = !b.online ? t.offline : b.charging ? t.charging : t.ready;
    return `<div class="unit"><svg class="dev" viewBox="0 0 200 270" role="img" aria-label="${esc(b.name)}, ${say}">
      <defs><linearGradient id="g-body" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fdfdfe"/><stop offset="1" stop-color="#cfd6dd"/></linearGradient>
        <linearGradient id="g-glass" x1="0" y1="0" x2=".7" y2="1"><stop offset="0" stop-color="#2d363f"/><stop offset=".5" stop-color="#171d23"/><stop offset="1" stop-color="#0e1216"/></linearGradient>
        <linearGradient id="g-cable" x1="0" y1="0" x2="0" y2="1"><stop offset="0" class="cab" stop-color="#1a2026"/><stop offset=".55" class="cab" stop-color="#1a2026"/><stop offset="1" class="cab" stop-color="#1a2026" stop-opacity="0"/></linearGradient>
        <filter id="g-shadow" x="-30%" y="-20%" width="170%" height="160%"><feDropShadow dx="7" dy="10" stdDeviation="9" flood-color="#0a1118" flood-opacity=".32"/></filter></defs>
      <rect x="95" y="212" width="10" height="56" fill="url(#g-cable)"/><rect x="89" y="208" width="22" height="13" rx="3" class="plug" fill="#2a323a"/>
      <rect x="26" y="8" width="148" height="204" rx="22" fill="url(#g-body)" filter="url(#g-shadow)"/><rect x="26.75" y="8.75" width="146.500" height="202.500" rx="21.250" fill="none" stroke="#fff" stroke-opacity=".7" stroke-width="1.500"/>
      <rect x="37" y="19" width="126" height="182" rx="13" fill="url(#g-glass)"/><path d="M50 19h62L37 128V32a13 13 0 0 1 13-13z" fill="#fff" opacity=".045"/>
      <rect class="led ${led}" x="68" y="42" width="64" height="3.500" rx="1.750"/>
      <circle cx="100" cy="126" r="42" fill="#0a0d10" stroke="#3a444e" stroke-width="1.500"/><path d="M74 104a34 34 0 1 0 52 0z" fill="#1b2127" stroke="#4a5560" stroke-width="1.200"/>
      ${pins.map(([x, y, q]) => `<circle cx="${100 + x}" cy="${127 + y}" r="${q}" fill="#07090b" stroke="#6b7782" stroke-width="1.200"/>`).join("")}</svg>
      ${beside || `<div class="meters"><span class="label">${t.current}</span>${PHASES.map((k, i) => `<button class="meter" data-more="${b.ids[k] || ""}" ${b.ids[k] ? "" : "disabled"}><span>L${i + 1}</span>
        <span class="track"><i style="--v:${clamp(Math.abs(vals[i] ?? 0) / end, 0, 1).toFixed(3)}"></i></span><b class="num" data-roll>${this._amp(vals[i])}</b></button>`).join("")}
        <div class="scale num" aria-hidden="true"><span>0</span><span>${this.num(end / 2, end % 2 ? 1 : 0)}</span><span>${end} A</span></div></div>`}</div>`;
  }
  _charge(b) {
    const t = this.t, L = b.links, i3 = b.val("max_current_3p"), i1 = b.val("max_current_1p");
    const limit = (label, i, n) => i === null ? "" : `<div><span>${label}</span><span class="num"><b>${this.num(i, 0)} A</b> ≈ ${this.num(i * 230 * n / 1000, 1)} kW</span></div>`;
    const facts = [
      L.charge_power && [L.charge_power, b.power === null ? "–" : `${this.num(b.power / 1000, 1)} kW`, t.power],
      L.session_energy && [L.session_energy, this._text(b.energy), t.session],
    ].filter(Boolean);
    const lit = b.soc === null ? 0 : clamp(Math.round(b.soc / 5), 0, 20);  // 20 cells of 5 %; the next one pulses while charging
    const soc = L.vehicle_soc ? `<button class="soc" data-more="${L.vehicle_soc}"><span>${t.soc}<b class="huge num" data-roll>${b.soc === null ? "–" : `${this.num(b.soc, 0)} %`}</b></span>
      <span class="cells ${b.soc !== null && b.soc < 15 ? "low" : ""}" aria-hidden="true">${[...Array(20)].map((_, n) => `<i class="${n < lit ? "full" : n === lit && b.charging ? "next" : ""}"></i>`).join("")}</span></button>` : "";
    return `<section class="card side ${b.online && b.charging ? "lit" : ""}"><div class="c-head"><h2>${b.linked ? t.charge : t.maxCurrent}</h2></div>
      ${soc}${facts.length ? `<div class="facts">${facts.map(([id, v, l]) => `<button class="fact" data-more="${id}"><b class="huge num" data-roll>${esc(v)}</b><span>${l}</span></button>`).join("")}</div>` : ""}
      <div class="limits" ${b.linked ? "" : 'style="border:0;box-shadow:none;padding:0;margin:0"'}>${b.linked ? `<span class="label">${t.maxCurrent}</span>` : ""}${limit(t.phase3, i3, 3)}${limit(t.phase1, i1, 1)}${i3 === null && i1 === null ? "<div>–</div>" : ""}<p class="hint">${t.dip}</p></div>
      ${b.linked ? "" : `<div class="note"><span class="label">${t.link}</span><p>${t.linkText}</p><a class="link" href="${CONFIG_URL}">${t.configure}</a></div>`}</section>`;
  }

  // ---------- history ----------
  _key() { return this._box ? `${this._box.id}|${this._range}` : ""; }
  async _load(again) {
    if (this._tab !== "history" || !this._box) return;
    const key = this._key(); if (!again && this._hist && this._hist.key === key && Date.now() - this._hist.end < 60000) return;
    const ids = PHASES.map(k => this._box.ids[k]).filter(Boolean), end = Date.now(), start = end - RANGES[this._range] * 3600000;
    if (!this._hist || this._hist.key !== key) { this._hist = { key, loading: true, end }; this._render(); }
    let hist;
    try {
      const r = ids.length ? await this._hass.callWS({ type: "history/history_during_period", start_time: new Date(start).toISOString(), end_time: new Date(end).toISOString(), entity_ids: ids, minimal_response: true, no_attributes: true }) : {};
      hist = { key, start, end, rows: r || {} };
    } catch (_) { hist = { key, end, failed: true }; }
    if (this._key() !== key) return;  // another wallbox or period was chosen meanwhile
    this._hist = hist; this._render();
  }
  // the highest value per slot; a value holds until the next one, an unavailable wallbox leaves a gap
  _slots(rows, n) {
    const { start, end } = this._hist, step = (end - start) / n, out = Array(n).fill(null);
    const pts = (rows || []).map(p => [((p.lu ?? p.lc) * 1000) || Date.parse(p.last_updated || p.last_changed), parseFloat(p.s ?? p.state)]);
    pts.forEach(([at, v], i) => {
      if (!Number.isFinite(v)) return;
      const until = i + 1 < pts.length ? pts[i + 1][0] : end;
      for (let s = clamp(Math.floor((at - start) / step), 0, n - 1); s < n && start + s * step < until; s++) out[s] = out[s] === null ? v : Math.max(out[s], v);
    });
    return out;
  }
  _history(boxes, box) {
    const t = this.t, h = this._hist && this._hist.key === this._key() ? this._hist : null;
    const pick = boxes.length > 1 ? `<div class="seg" role="group" aria-label="${t.box}">${boxes.map(b => `<button data-box="${b.id}" aria-pressed="${b === box}">${esc(b.name)}</button>`).join("")}</div>` : `<h2 class="label">${esc(box.name)}</h2>`;
    let plot = `<p>${!h || h.loading ? t.loading : t.noHist}</p>`, legend = "";
    if (h && h.rows) {
      const W = Math.max(260, (this.clientWidth || 800) - 104), H = W < 500 ? 240 : 340, L = 38, B = 26, T = 10, n = Math.min(360, Math.floor(W / 2));
      const data = PHASES.map(k => this._slots(h.rows[box.ids[k]], n)), all = data.flat().filter(v => v !== null);
      if (!all.length) plot = `<p>${t.noData}</p>`;
      else {
        const top = Math.max(1, ...all), low = Math.min(0, ...all), raw = (top - low) / 4, mag = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => s >= raw);
        const lo = Math.floor(low / step) * step, hi = Math.ceil(top / step) * step, X = i => L + (i + 0.5) / n * (W - L - 6), Y = v => T + (hi - v) / (hi - lo) * (H - T - B);
        const grid = []; for (let v = lo; v <= hi + step / 100; v += step) grid.push(`<path class="grid" d="M${L} ${Y(v).toFixed(1)}H${W - 6}"/><text x="${L - 6}" y="${(Y(v) + 4).toFixed(1)}" text-anchor="end">${this.num(v, step % 1 ? 1 : 0)}</text>`);
        const long = this._range === "d7", when = (ms, full) => new Date(ms).toLocaleString(this._hass.language, { ...(long || full ? { weekday: "short" } : {}), ...(long && !full ? {} : { hour: "2-digit", minute: "2-digit" }), ...(this._hass.config && this._hass.config.time_zone ? { timeZone: this._hass.config.time_zone } : {}) });
        const time = i => h.start + (i + 0.5) / n * (h.end - h.start), hour = 3600000, every = long ? 24 : (this._range === "h6" ? 1 : 3) * (W < 500 ? 2 : 1);
        const clock = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", hourCycle: "h23", ...(this._hass.config && this._hass.config.time_zone ? { timeZone: this._hass.config.time_zone } : {}) });
        const xs = []; for (let ms = Math.ceil(h.start / hour) * hour; ms < h.end; ms += hour) {  // full hours, or midnights for 7 days
          const x = L + (ms - h.start) / (h.end - h.start) * (W - L - 6); if (+clock.format(ms) % every || x < L + 16 || x > W - 22) continue;
          xs.push(`<path class="grid" d="M${x.toFixed(1)} ${T}V${H - B}"/><text x="${x.toFixed(1)}" y="${H - 6}" text-anchor="middle">${when(ms)}</text>`);
        }
        const lines = data.map((d, i) => { let p = "", pen = false; d.forEach((v, k) => { if (v === null) { pen = false; return; } p += `${pen ? "L" : "M"}${X(k).toFixed(1)} ${Y(v).toFixed(1)}${pen ? "" : "h.01"}`; pen = true; }); return `<path d="${p}" fill="none" stroke="var(--p${i + 1})" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`; });
        const at = this._at == null ? null : clamp(Math.floor(((this._at * W) - L) / (W - L - 6) * n), 0, n - 1);
        plot = `<svg viewBox="0 0 ${W} ${H}" style="height:${H}px" preserveAspectRatio="none" role="img" aria-label="${t.current}">${grid.join("")}${xs.join("")}${lines.join("")}${at === null ? "" : `<path class="cur" d="M${X(at).toFixed(1)} ${T}V${H - B}"/>`}</svg>`;
        const seen = d => { const v = at === null ? Math.max(...d.filter(x => x !== null)) : d[at]; return v === null || !Number.isFinite(v) ? "–" : this._amp(v); };
        legend = `<span class="num">${at === null ? t.peakShort : when(time(at), true)}</span>` + data.map((d, i) => `<span><i style="background:var(--p${i + 1})"></i>L${i + 1} <b class="num">${seen(d)}</b></span>`).join("");
      }
    }
    return `<div class="bar">${pick}<div class="seg" role="group">${Object.keys(RANGES).map(r => `<button data-range="${r}" aria-pressed="${r === this._range}">${t[r]}</button>`).join("")}</div></div>
      <section class="card"><h2 class="label" style="margin:0">${t.current}</h2><div class="legend">${legend}</div><div class="plot">${plot}</div><p class="hint" style="margin-top:10px">${t.peak}</p></section>`;
  }
  _hover(e) {
    const svg = e.target.closest && e.target.closest(".plot svg"); if (!svg) return;
    const r = svg.getBoundingClientRect(); this._at = (e.clientX - r.left) / r.width; this._render();
  }

  // ---------- settings ----------
  _settings(boxes) {
    const diag = this._mayDiagnose();
    const t = this.t, seg = (key, list, now) => `<div class="seg" role="group">${list.map(v => `<button data-${key}="${v}" aria-pressed="${v === now}">${t[v]}</button>`).join("")}</div>`;
    const select = (b, key, label) => { const s = b.st(key); if (!s) return ""; const o = s.attributes.options || [];
      return `<div class="row"><span>${label}</span><select data-entity="${b.ids[key]}" data-value="${esc(s.state)}" aria-label="${label}, ${esc(b.name)}" ${DEAD.has(s.state) && !o.length ? "disabled" : ""}>${(o.includes(s.state) ? o : [s.state, ...o]).map(x => `<option value="${esc(x)}" ${x === s.state ? "selected" : ""}>${DEAD.has(x) ? "–" : esc(x)}</option>`).join("")}</select></div>`; };
    const fact = (b, key, label) => b.st(key) ? `<div class="row"><span>${label}</span><b class="num">${esc(this._text(b.st(key)))}</b></div>` : "";
    return `<div class="sets">${boxes.map(b => { const r = b.ids.reboot;
      return `<section class="group" data-key="${b.id}"><h2>${esc(b.name)}</h2><div class="card">${select(b, "language", t.language)}${select(b, "temperature_unit", t.unit)}
        ${r ? `<div class="row"><span>${t.reboot}<small>${t.rebootSub}</small></span><button class="btn ${this._sure === r ? "sure" : ""}" data-reboot="${r}" ${b.online ? "" : "disabled"}>${this._sure === r ? t.rebootSure : t.rebootDo}</button></div>` : ""}
        ${diag && b.entry ? `<div class="row"><span>${t.diag}<small>${t.diagSub}</small></span><button class="btn" data-diag="${esc(b.entry)}">${t.diagDo}</button></div>` : ""}
        ${fact(b, "firmware", t.firmware)}${fact(b, "commboard_serial", t.commboard)}${fact(b, "powerboard_serial", t.powerboard)}
        <div class="links"><a class="link" href="/config/devices/device/${esc(b.id)}">${t.device}</a><a class="link" href="${CONFIG_URL}">${t.configure}</a></div></div></section>`; }).join("")}
      <section class="group" data-key="look"><h2>${t.look}</h2><div class="card"><div class="row wrap"><span>${t.color}</span>${seg("color", COLORS, this._look.color)}</div></div><p class="hint">${t.lookFoot}</p>
        <div><a class="chip" href="${CONFIG_URL}">${I.plus}${boxes.length ? t.boxes : t.add}</a></div></section></div>`;
  }
}

if (!customElements.get("openwallbox-panel")) customElements.define("openwallbox-panel", OpenWallboxPanel);

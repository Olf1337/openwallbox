// The "Wallbox" page. Same looks as the page of Proxon Control (Relief, control desk, tile wall), for wallboxes.
// Everything is read live from Home Assistant: the wallboxes are the devices of this integration's config entries.

const TEXT = {
  de: {
    home: "Wallboxen", history: "Verlauf", settings: "Einstellungen", menu: "Menü",
    ok: "Alles in Ordnung", okHero: "Alles bereit.", chargeHero: "Es lädt.", offHero: "Offline.",
    reach: (n, all) => all === 1 ? "Wallbox erreichbar" : `${n} von ${all} Wallboxen erreichbar`,
    offline: "nicht erreichbar", offlineLong: "Die Wallbox antwortet nicht. Prüfe Strom und WLAN.",
    charging: "lädt", ready: "bereit", idle: "lädt nicht",
    max: "max.", maxCurrent: "Max. Ladestrom", phase3: "3-phasig", phase1: "1-phasig", dip: "Eingestellt über die DIP-Schalter in der Wallbox.",
    grid: "Netz", coils: "Messspulen", box: "Wallbox", car: "Auto", tap: "Wert antippen: Verlauf",
    charge: "Laden", soc: "Ladestand", session: "Geladen", power: "Ladeleistung",
    link: "Ladeleistung anzeigen", linkText: "Die Wallbox gibt lokal keine Live-Ladewerte aus. Verknüpfe Sensoren, z. B. von EVCC, unter „Konfigurieren“.",
    wifi: "WLAN", eebus: "Energiemanager", firmware: "Firmware", cellular: "Mobilfunk",
    none: "Noch keine Wallbox eingerichtet", noneText: "Füge deine erste Wallbox mit IP-Adresse und Konfigurationspasswort hinzu.",
    add: "Wallbox hinzufügen", current: "Strom an den Messspulen", peak: "Höchstwert je Zeitabschnitt, in Ampere.",
    h6: "6 h", h24: "24 h", d7: "7 Tage", loading: "Lädt …", noData: "Für diesen Zeitraum gibt es keine Werte.", noHist: "Der Verlauf konnte nicht geladen werden.",
    look: "Design", lookFoot: "Gilt für deinen Benutzer auf allen Geräten.", soft: "Relief", desk: "Leitstand", tiles: "Kachelwand", color: "Farbe",
    green: "Grün", blue: "Blau", amber: "Bernstein", rose: "Rosé",
    language: "Sprache", unit: "Temperatureinheit", reboot: "Neustart", rebootSub: "Die Wallbox ist danach kurz nicht erreichbar.",
    rebootDo: "Neu starten", rebootSure: "Wirklich?", rebooted: "Neustart gesendet", device: "Gerät öffnen", configure: "Konfigurieren",
    commboard: "Com-Board", powerboard: "Power-Board", failed: "Das hat nicht geklappt", boxes: "Weitere Wallbox",
  },
  en: {
    home: "Wallboxes", history: "History", settings: "Settings", menu: "Menu",
    ok: "All good", okHero: "All set.", chargeHero: "Charging.", offHero: "Offline.",
    reach: (n, all) => all === 1 ? "Wallbox reachable" : `${n} of ${all} wallboxes reachable`,
    offline: "not reachable", offlineLong: "The wallbox does not answer. Check its power and Wi-Fi.",
    charging: "charging", ready: "ready", idle: "not charging",
    max: "max.", maxCurrent: "Max. charge current", phase3: "3-phase", phase1: "1-phase", dip: "Set with the DIP switches inside the wallbox.",
    grid: "Grid", coils: "CT coils", box: "Wallbox", car: "Car", tap: "Tap a value for its history",
    charge: "Charging", soc: "State of charge", session: "Charged", power: "Charging power",
    link: "Show charging power", linkText: "The wallbox has no local live charging values. Link sensors, e.g. from EVCC, under “Configure”.",
    wifi: "Wi-Fi", eebus: "Energy manager", firmware: "Firmware", cellular: "Cellular",
    none: "No wallbox set up yet", noneText: "Add your first wallbox with its IP address and configuration password.",
    add: "Add wallbox", current: "Current at the CT coils", peak: "Highest value per time slot, in amperes.",
    h6: "6 h", h24: "24 h", d7: "7 days", loading: "Loading …", noData: "There are no values for this period.", noHist: "The history could not be loaded.",
    look: "Look", lookFoot: "Applies to your user on all devices.", soft: "Relief", desk: "Control desk", tiles: "Tile wall", color: "Colour",
    green: "Green", blue: "Blue", amber: "Amber", rose: "Rose",
    language: "Language", unit: "Temperature unit", reboot: "Reboot", rebootSub: "The wallbox is unreachable for a moment afterwards.",
    rebootDo: "Reboot", rebootSure: "Really?", rebooted: "Reboot sent", device: "Open device", configure: "Configure",
    commboard: "Com board", powerboard: "Power board", failed: "That did not work", boxes: "Another wallbox",
  },
};

const DOMAIN = "openwallbox";
const LOOK_KEY = "openwallbox_look";  // saved per Home Assistant user (frontend/set_user_data)
const LOOKS = ["soft", "desk", "tiles"], COLORS = ["green", "blue", "amber", "rose"];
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
  menu: icon('<path d="M4 7h16M4 12h16M4 17h16"/>'), check: icon('<path d="M5 12.5l4.5 4.5L19 7.5"/>'), alert: icon('<path d="M12 5v8M12 18.5v.01"/>'),
  plus: icon('<path d="M12 5v14M5 12h14"/>'), wifi: icon('<path d="M2.5 9a14 14 0 0 1 19 0M6 12.8a9 9 0 0 1 12 0M9.3 16.4a4 4 0 0 1 5.4 0M12 20v.01"/>'),
  eebus: icon('<path d="M3 11l9-7 9 7M6 9.5V20h12V9.5M12.5 10l-2 3.5h3l-2 3.5"/>'), firmware: icon('<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>'),
  cellular: icon('<path d="M5 20v-4M10 20v-8M15 20V8M20 20V4"/>'), link: icon('<path d="M10 14a4 4 0 0 0 6 .4l3-3a4 4 0 0 0-5.700-5.700l-1.500 1.500M14 10a4 4 0 0 0-6-.4l-3 3a4 4 0 0 0 5.700 5.700l1.500-1.500"/>'),
};
const BOLT = '<path d="M11 0L0 16h8l-3 14L17 12H9z"/>';

let fontLoaded = false;
function loadTileFont(base) {
  if (fontLoaded || !base) return;
  fontLoaded = true;
  const style = document.createElement("style");
  style.textContent = `@font-face { font-family: "Antonio"; font-weight: 400 700; font-display: swap; src: url("${base}/fonts/antonio-latin.woff2") format("woff2"); }`;
  document.head.appendChild(style);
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
    morph(o, n);
  });
  a.slice(b.length).forEach(n => n.remove());
}

const STYLE = `
:host {
  --fs-xs: 12px; --fs-s: 13px; --fs-m: 14px; --fs-l: 16px; --fs-xl: 19px; --fs-2xl: 22px; --fs-3xl: 28px; --fs-4xl: 34px;
  --bg: #eef1f4; --surface: #fff; --surface-solid: #fff; --line: rgba(20,32,45,.1); --fg: #14202d; --fg-2: #4b5866; --fg-3: #505d6a;
  --accent: #125c4f; --on-accent: #fff; --ok-fill: #1a855b; --warm: #a5410f; --danger: #b02e2e; --volt: #9be000; --volt-ink: #0e1f1b;
  --p1: #a8571a; --p2: #1f5fae; --p3: #7a3f98;
  --font: -apple-system, BlinkMacSystemFont, "SF Pro Text", system-ui, "Segoe UI", Roboto, sans-serif;
  --font-display: -apple-system, BlinkMacSystemFont, "SF Pro Display", system-ui, "Segoe UI", Roboto, sans-serif;
  --ember: radial-gradient(130% 90% at 50% 112%, color-mix(in srgb, var(--volt) 80%, transparent), color-mix(in srgb, var(--volt) 34%, transparent) 42%, transparent 76%);
  display: block; min-height: 100%; overflow-x: clip; background: var(--bg); color: var(--fg); font: 16px/1.45 var(--font); -webkit-tap-highlight-color: transparent;
}
:host([dark]) { --fg: #eef2f5; --fg-2: #a3afbb; --fg-3: #98a4b0; --line: rgba(255,255,255,.09); --accent: #3cc3ab; --on-accent: #0c1a17; --ok-fill: #1f8f63;
  --warm: #f07b4a; --danger: #f47c7c; --volt: #b6f02a; --p1: #e59a5c; --p2: #6fa8ef; --p3: #c69be0; color-scheme: dark; }
* { box-sizing: border-box; }
button, select { font: inherit; color: inherit; } a { color: inherit; }
[hidden] { display: none !important; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; border-radius: 12px; }
.num { font-variant-numeric: tabular-nums; }
.page { max-width: 1400px; margin: 0 auto; display: grid; grid-template-columns: minmax(0, 1fr); gap: 20px;
  padding: calc(20px + env(safe-area-inset-top, 0px)) max(16px, env(safe-area-inset-right, 0px)) calc(48px + env(safe-area-inset-bottom, 0px)) max(16px, env(safe-area-inset-left, 0px)); }
.head { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 14px; min-height: 44px; }
.head h1 { font: 700 var(--fs-2xl)/1.1 var(--font-display); letter-spacing: -.02em; margin: 0 auto 0 0; display: flex; align-items: center; gap: 6px; }
.menu { width: 44px; height: 44px; border: 0; background: none; cursor: pointer; display: grid; place-items: center; margin-left: -10px; } .menu svg { width: 24px; height: 24px; }
.tabs { display: flex; gap: 2px; padding: 3px; border-radius: 12px; background: var(--line); }
.tabs button { border: 0; background: transparent; padding: 7px 14px; border-radius: 9px; font-size: var(--fs-s); font-weight: 600; color: var(--fg-2); cursor: pointer; transition: color 160ms ease; }
.tabs button[aria-selected="true"] { background: var(--surface-solid); color: var(--fg); box-shadow: 0 1px 3px rgba(0,0,0,.12); }
.tabs svg { display: none; width: 22px; height: 22px; }
.view { display: grid; grid-template-columns: minmax(0, 1fr); gap: 20px; }
.card { position: relative; min-width: 0; border-radius: 28px; padding: 18px; background: var(--surface); }
.chip { display: inline-flex; align-items: center; gap: 8px; padding: 8px 14px; border-radius: 999px; border: 1px solid transparent; background: var(--surface); font-size: var(--fs-s); color: var(--fg-2); text-decoration: none; }
button.chip, a.chip { cursor: pointer; min-height: 40px; font-weight: 600; } .chip b { color: var(--fg); font-weight: 600; } .chip svg { color: var(--accent); flex: none; }
.status { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.c-chip { padding-left: 8px; } .c-chip b { font-size: var(--fs-m); }
.c-ico { flex: none; display: grid; place-items: center; width: 24px; height: 24px; border-radius: 50%; background: var(--ok-fill); color: #fff; } .chip .c-ico svg { color: #fff; width: 16px; height: 16px; stroke-width: 3; }
.c-chip.bad .c-ico { background: var(--danger); } :host([dark]) .c-chip.bad .c-ico { background: #b93c3c; }
.hero { display: none; }
.label { display: block; font-size: var(--fs-s); font-weight: 650; }
.hint { margin: 0; font-size: var(--fs-xs); color: var(--fg-3); }
.link { display: inline-flex; align-items: center; min-height: 40px; border: 0; background: none; padding: 0; color: var(--accent); font-size: var(--fs-s); font-weight: 600; cursor: pointer; text-decoration: none; }
@media (hover: hover) { .tabs button:hover, button.chip:hover, a.chip:hover, a.chip:hover b, button.chip:hover b, .tile:hover .nm, .read:hover b, .seg button:hover { color: var(--accent); } .link:hover { text-decoration: underline; } }
/* wallbox tiles */
.tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 220px), 1fr)); gap: 14px; }
.tile { display: grid; gap: 6px; text-align: left; border: 0; font: inherit; color: inherit; cursor: pointer; padding: 16px; min-height: 132px; align-content: space-between; overflow-wrap: anywhere; }
.tile .nm { display: flex; justify-content: space-between; gap: 8px; font-size: var(--fs-s); font-weight: 650; }
.tile .big { font: 700 var(--fs-4xl)/1 var(--font-display); letter-spacing: -.03em; white-space: nowrap; } .big small { font-size: .5em; font-weight: 650; letter-spacing: 0; color: var(--fg-2); margin-left: 4px; }
.tile .st { display: flex; align-items: center; gap: 8px; font-size: var(--fs-s); color: var(--fg-2); }
.lamp { flex: none; width: 9px; height: 9px; border-radius: 50%; background: var(--ok-fill); } .lamp.on { background: var(--volt); box-shadow: 0 0 8px var(--volt); } .lamp.bad { background: var(--danger); }
.tile[aria-pressed="true"] { outline: 2px solid var(--accent); outline-offset: -2px; }
.tile.on .st, .tile.on .big small { color: var(--fg); }
/* the wallbox and its charging */
.top { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: 20px; }
.c-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 4px 12px; } .c-head h2 { margin: 0; font: 650 var(--fs-l)/1.3 var(--font-display); overflow-wrap: anywhere; }
svg.dg { display: block; width: 100%; height: auto; margin: 10px 0 4px; overflow: visible; }
.dg text { font-family: var(--font); fill: var(--fg-2); font-size: 13px; } .dg .v { font-size: 16px; font-weight: 650; fill: var(--fg); font-variant-numeric: tabular-nums; } .dg .cap { font-weight: 600; }
.dg .wire { fill: none; stroke-width: 12; stroke-linecap: round; opacity: .85; } .dg .flow { fill: none; stroke: #fff; stroke-width: 3; stroke-linecap: round; stroke-dasharray: 2 14; opacity: 0; }
.dg .flow.go { opacity: .9; animation: run 1.1s linear infinite; } @keyframes run { to { stroke-dashoffset: -16; } }
.dg .cable { fill: none; stroke: var(--fg-3); stroke-width: 10; stroke-linecap: round; } .dg .cable.go { stroke: var(--volt); }
.dg .coil { fill: var(--surface-solid); stroke: var(--fg-3); stroke-width: 3; }
.dg .body { fill: var(--surface-solid); stroke: var(--line); stroke-width: 1.5; } .dg .ring { fill: none; stroke: var(--line); stroke-width: 6; transition: stroke 600ms ease; }
.dg .ring.ok { stroke: var(--accent); } .dg .ring.go { stroke: var(--volt); filter: drop-shadow(0 0 9px var(--volt)); } .dg .bolt { fill: var(--fg-3); } .dg .bolt.ok { fill: var(--accent); } .dg .bolt.go { fill: var(--fg); }
.dg .auto { fill: var(--surface-solid); stroke: var(--fg-2); stroke-width: 2.5; stroke-linejoin: round; stroke-linecap: round; } .dg .off { opacity: .4; }
.dg [data-more] { cursor: pointer; }
.reads { display: grid; grid-template-columns: repeat(auto-fit, minmax(136px, 1fr)); gap: 10px; margin-top: 14px; }
.read { display: grid; gap: 2px; min-width: 0; text-align: left; border: 1px solid transparent; border-radius: 16px; padding: 10px 14px; background: var(--surface); cursor: pointer; }
.read span { display: flex; align-items: center; gap: 6px; font-size: var(--fs-xs); color: var(--fg-3); } .read svg { width: 14px; height: 14px; } .read b { font-size: var(--fs-m); font-weight: 600; overflow-wrap: anywhere; }
.side { display: grid; align-content: start; gap: 16px; }
.live { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 22px; align-items: center; } .live.bare { grid-template-columns: minmax(0, 1fr); }
.tank { position: relative; width: 84px; height: 184px; border-radius: 44px; margin: 7px; overflow: hidden; background: var(--line); }
.tank i { position: absolute; inset: 5px; border-radius: 40px; overflow: hidden; } .tank i::before { content: ""; position: absolute; inset: 0; background: linear-gradient(0deg, #0e6b52, #1fa36f 55%, #7fd06a); transform: translateY(calc(100% - var(--fill))); transition: transform .8s cubic-bezier(.2,.8,.2,1); }
.tank b { position: absolute; inset: auto 0 16px; margin: 0 auto; width: max-content; padding: 2px 8px; border-radius: 999px; background: var(--surface-solid); font-size: var(--fs-s); }
.facts { display: grid; gap: 12px; } .fact { border: 0; background: none; padding: 0; text-align: left; cursor: pointer; } .fact .huge { display: block; font: 700 var(--fs-3xl)/1.1 var(--font-display); letter-spacing: -.02em; } .fact span { font-size: var(--fs-s); color: var(--fg-2); }
.limits { display: grid; gap: 10px; border-top: 1px solid var(--line); padding-top: 14px; } .limits > div { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; font-size: var(--fs-s); color: var(--fg-2); } .limits b { color: var(--fg); font-size: var(--fs-l); }
.note { display: grid; gap: 4px; justify-items: start; border-top: 1px solid var(--line); padding-top: 14px; } .note p { margin: 0; font-size: var(--fs-s); color: var(--fg-2); }
.empty { display: grid; gap: 8px; justify-items: start; padding: 28px; } .empty h2 { margin: 0; font: 700 var(--fs-xl)/1.2 var(--font-display); } .empty p { margin: 0 0 8px; color: var(--fg-2); }
.warn { display: flex; align-items: center; gap: 10px; margin-top: 10px; font-size: var(--fs-s); font-weight: 600; color: var(--danger); }
/* history */
.bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; }
.seg { display: flex; flex-wrap: wrap; gap: 4px; padding: 3px; border-radius: 12px; background: var(--line); } .seg button { border: 0; background: transparent; padding: 7px 12px; min-height: 34px; border-radius: 9px; font-size: var(--fs-s); cursor: pointer; color: var(--fg-2); }
.seg button[aria-pressed="true"] { background: var(--surface-solid); color: var(--fg); font-weight: 600; }
.legend { display: flex; flex-wrap: wrap; gap: 6px 20px; margin: 12px 0 4px; font-size: var(--fs-s); color: var(--fg-2); min-height: 22px; } .legend i { display: inline-block; width: 14px; height: 4px; border-radius: 2px; margin-right: 6px; vertical-align: middle; } .legend b { color: var(--fg); }
.plot { position: relative; min-height: 260px; display: grid; } .plot svg { display: block; width: 100%; height: 260px; touch-action: pan-y; } .plot text { font-size: 12px; fill: var(--fg-3); } .plot .grid { stroke: var(--line); } .plot .cur { stroke: var(--fg-3); stroke-dasharray: 3 3; } .plot p { align-self: center; justify-self: center; color: var(--fg-2); }
/* settings */
.sets { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 380px), 1fr)); gap: 20px; align-items: start; }
.group { display: grid; gap: 10px; min-width: 0; } .group h2 { margin: 0 4px; font: 700 var(--fs-l)/1.2 var(--font-display); overflow-wrap: anywhere; } .group .card { padding: 2px 18px; } .group .hint { margin: 0 4px; }
.row { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px 14px; min-height: 58px; padding: 10px 0; border-top: 1px solid var(--line); font-size: var(--fs-m); } .row:first-child { border-top: 0; } .row small { display: block; font-size: var(--fs-xs); color: var(--fg-3); } .row > b { font-weight: 600; overflow-wrap: anywhere; }
.row select { min-height: 40px; max-width: 100%; padding: 6px 12px; border-radius: 12px; border: 1px solid var(--line); background: var(--surface-solid); cursor: pointer; }
.btn { min-height: 40px; padding: 8px 16px; border-radius: 999px; border: 0; background: var(--line); font-size: var(--fs-s); font-weight: 600; cursor: pointer; transition: box-shadow 160ms ease, transform 160ms ease; } .btn.sure { background: var(--danger) !important; color: #fff !important; } :host([dark]) .btn.sure { background: #b93c3c !important; } .btn:disabled, .row select:disabled { opacity: .45; cursor: default; }
.links { display: flex; flex-wrap: wrap; gap: 0 20px; padding: 8px 0; border-top: 1px solid var(--line); }
.toast { position: fixed; z-index: 30; left: 50%; bottom: calc(20px + env(safe-area-inset-bottom, 0px)); transform: translateX(-50%); max-width: min(520px, calc(100vw - 32px)); padding: 12px 18px; border-radius: 16px; background: var(--surface-solid); font-size: var(--fs-s); font-weight: 600; box-shadow: 0 10px 30px rgba(0,0,0,.25); }
@media (max-width: 900px) { .top { grid-template-columns: minmax(0, 1fr); } }
@media (max-width: 600px) {
  .page { padding-bottom: calc(110px + env(safe-area-inset-bottom, 0px)); }
  .tabs { position: fixed; z-index: 15; left: 50%; bottom: calc(14px + env(safe-area-inset-bottom, 0px)); transform: translateX(-50%); gap: 4px; padding: 5px; border-radius: 999px; background: var(--surface-solid); box-shadow: 0 8px 24px rgba(0,0,0,.18); }
  .tabs button { display: grid; justify-items: center; gap: 2px; min-width: 92px; padding: 7px 10px 6px; border-radius: 999px; font-size: var(--fs-xs); } .tabs svg { display: block; }
  .tiles { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; } .tile { padding: 14px; } .toast { bottom: calc(98px + env(safe-area-inset-bottom, 0px)); }
}
@media (prefers-reduced-motion: reduce) { .dg .flow.go { animation: none; } .tank i::before, .btn { transition: none; } }
/* ---------- Relief: everything is formed out of one surface, light from the top left ---------- */
:host([look="soft"]) {
  --bg: #e1e6ec; --s-lo: #b4bec9; --face-hi: #edf1f5; --face-lo: #d6dde4; --rim: #ffffffd0; --surface-solid: var(--face-hi);
  --face: linear-gradient(145deg, var(--face-hi), var(--face-lo)); --well: linear-gradient(145deg, var(--face-lo), var(--face-hi)); --sh-d: color-mix(in srgb, var(--s-lo) 85%, transparent); --sh-l: #ffffffcc;
  --cap: linear-gradient(#ffffff, #eef2f5); --cap-ink: var(--accent); --key-ink: #14202d; --lift: 1px 1px 1px #14202d1f, 2px 3px 5px #14202d2b, 5px 8px 14px #14202d2e; --sunk: inset 2px 2px 5px #14202d4d, inset -1px -1px 3px #ffffffcc;
  --pressed: inset 3px 3px 8px var(--s-lo), inset -3px -3px 7px var(--sh-l); --shadow: 10px 10px 24px var(--sh-d), -8px -8px 20px var(--sh-l), inset 1px 1px 0 var(--rim); --raised: 4px 4px 10px var(--sh-d), -4px -4px 9px var(--sh-l), inset 1px 1px 0 var(--rim);
}
:host([look="soft"][dark]) { --bg: #20272f; --s-lo: #0c1014; --face-hi: #2b343e; --face-lo: #181e24; --rim: #ffffff17; --sh-d: #0b0f13d9; --sh-l: #36414c80; --pressed: inset 3px 3px 8px #0a0d11, inset -2px -2px 6px #3a455080; --cap: linear-gradient(#dfe5ea, #c6ced6); --cap-ink: #0d5a43; --lift: 1px 1px 1px #0006, 3px 4px 7px #0007, 5px 8px 14px #0006; --sunk: inset 2px 2px 5px #0009, inset -1px -1px 3px #ffffff80; }
:host([look="soft"][color="blue"]) { --accent: #0b53ae; } :host([look="soft"][color="amber"]) { --accent: #8a3a0c; } :host([look="soft"][color="rose"]) { --accent: #a01548; }
:host([look="soft"][dark][color="blue"]) { --accent: #6db0ff; --cap-ink: #0a4a9c; } :host([look="soft"][dark][color="amber"]) { --accent: #f59a62; --cap-ink: #7c340b; } :host([look="soft"][dark][color="rose"]) { --accent: #ff86a8; --cap-ink: #911341; }
:host([look="soft"]) .card { background: var(--face); box-shadow: var(--shadow), var(--glow, 0 0 transparent); } :host([look="soft"]) :is(.chip, .read) { background: var(--face); box-shadow: var(--raised); } :host([look="soft"]) :is(button.chip, a.chip, .read, .tile):active { box-shadow: var(--pressed); }
:host([look="soft"]) .on { --glow: 0 12px 40px -2px color-mix(in srgb, var(--volt) 80%, transparent); } :host([look="soft"]) .tile.on { background: var(--ember), var(--face); }
:host([look="soft"]) :is(.tabs, .seg) { background: var(--well); box-shadow: var(--pressed); padding: 5px; border-radius: 17px; isolation: isolate; } :host([look="soft"]) :is(.tabs, .seg) button { border-radius: 12px; }
:host([look="soft"]) :is(.tabs button[aria-selected="true"], .seg button[aria-pressed="true"]) { background: var(--cap); color: var(--cap-ink); box-shadow: var(--lift); }
:host([look="soft"]) .btn { background: var(--cap); color: var(--key-ink); box-shadow: var(--lift); } :host([look="soft"]) .btn:not(:disabled):active { box-shadow: var(--sunk); transform: scale(.96); }
:host([look="soft"]) .tank { background: var(--well); box-shadow: var(--pressed), 0 0 0 7px var(--face-lo), 8px 9px 14px 5px var(--sh-l), -4px -4px 9px 6px var(--sh-d); } :host([look="soft"]) .on .tank { box-shadow: var(--pressed), 0 0 0 7px var(--face-lo), 0 14px 44px 14px color-mix(in srgb, var(--volt) 70%, transparent); }
:host([look="soft"]) .row select { background: var(--face-hi); border-color: transparent; box-shadow: var(--raised); } :host([look="soft"]) .plot { padding: 12px; border-radius: 16px; background: var(--well); box-shadow: var(--pressed); } :host([look="soft"]) .dg .body { filter: drop-shadow(5px 6px 7px var(--sh-d)) drop-shadow(-4px -4px 5px var(--sh-l)); stroke: none; }
@media (max-width: 600px) { :host([look="soft"]) .tabs { border-radius: 999px; background: var(--face); box-shadow: var(--shadow); } :host([look="soft"]) .tabs button { border-radius: 999px; } }
/* ---------- control desk: one desk of fields divided by fine rules, monospaced figures, small lamps ---------- */
:host([look="desk"]) { --mono: ui-monospace, "SF Mono", "JetBrains Mono", Menlo, Consolas, monospace; --font: var(--mono); --font-display: var(--mono); --bg: #dfe3e6; --surface: #f6f7f8; --surface-solid: #f6f7f8; --line: #c9d0d5; --fg: #111619; --fg-2: #4b555d; --fg-3: #55616a; --accent: #086a8a; }
:host([look="desk"][dark]) { --bg: #0c0f11; --surface: #12161a; --surface-solid: #12161a; --line: #2b333a; --fg: #e8edf0; --fg-2: #a3afb8; --fg-3: #8a96a0; --accent: #5cc8e8; }
:host([look="desk"]) .page { max-width: 1600px; gap: 12px; } :host([look="desk"]) .view { gap: 12px; } :host([look="desk"]) .head h1 { font-size: var(--fs-l); letter-spacing: 0; }
:host([look="desk"]) :is(.card, .chip, .read, .btn, .seg, .seg button, .row select, .toast) { border-radius: 4px; } :host([look="desk"]) :is(.card, .chip, .read) { border: 1px solid var(--line); } :host([look="desk"]) .tiles { gap: 8px; } :host([look="desk"]) .top { gap: 1px; background: var(--line); border: 1px solid var(--line); border-radius: 6px; overflow: hidden; } :host([look="desk"]) .top > .card { border: 0; border-radius: 0; }
:host([look="desk"]) .tabs { padding: 0; gap: 0; border-radius: 4px; border: 1px solid var(--fg-3); background: var(--surface); overflow: hidden; } :host([look="desk"]) .tabs button { border-radius: 0; font-size: var(--fs-xs); } :host([look="desk"]) .tabs button[aria-selected="true"] { background: var(--fg); color: var(--bg); }
:host([look="desk"]) .big, :host([look="desk"]) .huge { font-weight: 500 !important; letter-spacing: -.04em; } :host([look="desk"]) .tank { border-radius: 4px; border: 1px solid var(--line); background: none; } :host([look="desk"]) .tank i { border-radius: 2px; } :host([look="desk"]) .tile.on { background: var(--ember), var(--surface); }
/* ---------- tile wall: flat tiles, large condensed figures ---------- */
:host([look="tiles"]) { --bg: #eceef1; --line: rgba(18,22,28,.1); --fg: #12161c; --fg-2: #3f4855; --fg-3: #5a6472; --accent: #297247; --font-display: "Antonio", "Oswald", "Roboto Condensed", "Arial Narrow", sans-serif; }
:host([look="tiles"][dark]) { --bg: #0c0f14; --surface: #12171e; --surface-solid: #161c25; --line: #232d3c; --fg: #e9edf2; --fg-2: #c3cad4; --fg-3: #aeb7c4; --accent: #5fc98a; }
:host([look="tiles"][color="blue"]) { --accent: #1f6fb2; } :host([look="tiles"][color="amber"]) { --accent: #965508; } :host([look="tiles"][color="rose"]) { --accent: #b2456a; } :host([look="tiles"][dark][color="blue"]) { --accent: #6db0ff; } :host([look="tiles"][dark][color="amber"]) { --accent: #e8a33d; } :host([look="tiles"][dark][color="rose"]) { --accent: #ff86a8; }
:host([look="tiles"]) :is(.card, .chip, .read) { border: 1px solid var(--line); } :host([look="tiles"]) .card { border-radius: 16px; } :host([look="tiles"]) .head h1, :host([look="tiles"]) .group h2, :host([look="tiles"]) .c-head h2 { font-size: var(--fs-2xl); text-transform: uppercase; letter-spacing: .01em; } :host([look="tiles"]) .head h1 { font-size: var(--fs-3xl); }
:host([look="tiles"]) .hero { display: grid; gap: 8px; } .hero h2 { margin: 0; font: 700 clamp(3rem, 7.5vw, 5.5rem)/1 var(--font-display); text-transform: uppercase; } .hero p { margin: 0; color: var(--fg-2); }
:host([look="tiles"]) .status .c-chip:not(.bad) { display: none; } :host([look="tiles"]) .tile { min-height: 190px; } :host([look="tiles"]) .tile .big { font-size: 3.4rem; letter-spacing: 0; } :host([look="tiles"]) .fact .huge { font-size: var(--fs-4xl); letter-spacing: 0; } :host([look="tiles"]) .tile.on { background: var(--ember), var(--surface); box-shadow: 0 2px 9px color-mix(in srgb, var(--volt) 55%, transparent); }
@media (min-width: 821px) {
  :host([look="tiles"]) .page { max-width: 1320px; grid-template-columns: 176px minmax(0, 1fr); column-gap: 36px; align-items: start; } :host([look="tiles"]) .head { position: sticky; top: 20px; flex-direction: column; align-items: stretch; gap: 26px; } :host([look="tiles"]) .head h1 { margin: 0; }
  :host([look="tiles"]) .tabs { flex-direction: column; background: none; padding: 0; gap: 6px; } :host([look="tiles"]) .tabs button { display: flex; align-items: center; gap: 12px; height: 46px; border: 1px solid transparent; border-radius: 10px; font-size: var(--fs-xs); } :host([look="tiles"]) .tabs button[aria-selected="true"] { background: none; box-shadow: none; border-color: var(--accent); color: var(--accent); } :host([look="tiles"]) .tabs svg { display: block; width: 20px; height: 20px; }
}
`;

class OpenWallboxPanel extends HTMLElement {
  constructor() {
    super();
    this._tab = "home"; this._range = "h24"; this._hist = null; this._sure = null; this._look = { look: "soft", color: "green" };
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `<style>${STYLE}</style><div class="page"></div><div class="toast" role="status" hidden></div>`;
    this._page = root.querySelector(".page"); this._toastEl = root.querySelector(".toast");
    root.addEventListener("click", e => this._click(e));
    root.addEventListener("change", e => this._change(e));
    root.addEventListener("keydown", e => {
      if ((e.key === "Enter" || e.key === " ") && e.target.matches("svg [data-more]")) { e.preventDefault(); this._more(e.target.dataset.more); }
    });
    root.addEventListener("pointermove", e => this._hover(e)); root.addEventListener("pointerdown", e => this._hover(e));
    root.addEventListener("pointerout", e => { if (this._at != null && !(e.relatedTarget && e.relatedTarget.closest && e.relatedTarget.closest(".plot"))) { this._at = null; this._render(); } });
  }
  set panel(p) { this._config = (p && p.config) || {}; this._render(); }
  set narrow(n) { this._narrow = n; this._render(); }
  set hass(h) { const first = !this._hass; this._hass = h; if (first) this._loadLook(); this._render(); }
  connectedCallback() {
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
        boxes.set(dev.id, { id: dev.id, name: dev.name_by_user || dev.name || "Wallbox", ids: {}, links: linked[entry] || {} });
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
    b.linked = Object.values(b.links).some(Boolean);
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
    if (LOOKS.includes(v.look)) this._look.look = v.look;
    if (COLORS.includes(v.color)) this._look.color = v.color;
    if (this._look.look === "tiles") loadTileFont((this._config || {}).static);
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
    const b = e.target.closest("[data-tab],[data-box],[data-more],[data-range],[data-look],[data-color],[data-reboot],[data-menu]"); if (!b) return;
    const d = b.dataset;
    if ("menu" in d) this.dispatchEvent(new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }));
    else if (d.tab) { this._tab = d.tab; this._at = null; this._render(); this._load(); }
    else if (d.box) { this._sel = d.box; this._at = null; this._render(); this._load(); }
    else if (d.more) this._more(d.more);
    else if (d.range) { this._range = d.range; this._at = null; this._render(); this._load(); }
    else if (d.look) this._saveLook({ look: d.look });
    else if (d.color) this._saveLook({ color: d.color });
    else if (d.reboot) {  // asks once, inline: a second tap within 4 s does it
      clearTimeout(this._sureTimer);
      if (this._sure !== d.reboot) { this._sure = d.reboot; this._sureTimer = setTimeout(() => { this._sure = null; this._render(); }, 4000); this._render(); return; }
      this._sure = null; this._render();
      if (await this._call("button", "press", { entity_id: d.reboot })) this._toast(this.t.rebooted);
    }
  }
  async _change(e) {
    const s = e.target.closest("select[data-entity]"); if (!s) return;
    await this._call("select", "select_option", { entity_id: s.dataset.entity, option: s.value });
    this._render();  // a failed choice goes back to what the wallbox reports
  }

  // ---------- drawing ----------
  _render() {
    if (!this._hass || !this._config) return;
    const boxes = this._boxes(), t = this.t, dark = !!(this._hass.themes && this._hass.themes.darkMode);
    this.toggleAttribute("dark", dark);
    for (const k of ["look", "color"]) if (this.getAttribute(k) !== this._look[k]) this.setAttribute(k, this._look[k]);
    const box = boxes.find(b => b.id === this._sel) || boxes.find(b => b.charging) || boxes[0]; this._box = box; if (box) this._sel = box.id;  // stays, also when another one starts charging
    const view = !box && this._tab !== "settings" ? this._empty() : this._tab === "home" ? this._home(boxes, box) : this._tab === "history" ? this._history(boxes, box) : this._settings(boxes);
    const next = document.createElement("div");
    next.innerHTML = `<header class="head"><h1><button class="menu" data-menu aria-label="${t.menu}" ${this._narrow ? "" : "hidden"}>${I.menu}</button><span>${t[this._tab]}</span></h1>
      <div class="tabs" role="tablist">${["home", "history", "settings"].map(k => `<button role="tab" data-tab="${k}" aria-selected="${k === this._tab}">${I[k]}${t[k]}</button>`).join("")}</div></header>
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
      const big = b.power !== null ? [this.num(b.power / 1000, 1), "kW"] : b.max !== null ? [this.num(b.max, 0), "A"] : ["–", ""];
      const say = !b.online ? t.offline : b.charging ? `${t.charging}${b.soc !== null ? `, ${this.num(b.soc, 0)} %` : ""}` : b.power !== null ? t.idle : `${t.maxCurrent}, ${t.ready}`;
      return `<button class="card tile ${b.charging ? "on" : ""}" data-key="${b.id}" data-box="${b.id}" aria-pressed="${b === box}"><span class="nm">${esc(b.name)}</span>
        <span class="big num">${big[0]}<small>${big[1]}</small></span><span class="st"><i class="lamp ${!b.online ? "bad" : b.charging ? "on" : ""}"></i>${say}</span></button>`;
    }).join("")}</section>`;
  }
  _home(boxes, box) {
    const t = this.t, up = boxes.filter(b => b.online).length, down = boxes.filter(b => !b.online), load = boxes.filter(b => b.charging);
    const kw = load.reduce((s, b) => s + b.power, 0) / 1000, bad = down.length > 0;
    const line = [t.reach(up, boxes.length), ...(load.length ? [`${this.num(kw, 1)} kW`] : [])].join(", ");
    return `<div class="hero"><h2>${load.length ? t.chargeHero : up ? t.okHero : t.offHero}</h2><p class="num">${line}</p></div>
      <div class="status"><span class="chip c-chip ${bad ? "bad" : ""}"><span class="c-ico">${bad ? I.alert : I.check}</span><b>${bad ? esc(down.map(b => b.name).join(", ")) : t.ok}</b><span class="num">${bad ? t.offline : line}</span></span></div>
      ${this._tiles(boxes, box)}
      <div class="top" data-key="${box.id}"><section class="card"><div class="c-head"><h2>${esc(box.name)}</h2><span class="hint">${t.tap}</span></div>
        ${box.online ? "" : `<div class="warn">${I.alert}<span>${t.offlineLong}</span></div>`}
        ${this._diagram(box)}
        <div class="reads">${["wifi:wlan", "eebus:eebus", "firmware:firmware", "cellular:cellular"].map(p => { const [k, key] = p.split(":"); const id = box.ids[key];
          return id ? `<button class="read" data-more="${id}"><span>${I[k]}${t[k]}</span><b>${esc(this._text(box.st(key)))}</b></button>` : ""; }).join("")}</div></section>
        ${this._charge(box)}</div>`;
  }
  // the grid's three phases with the CT coils, the wallbox, the cable and the car; a narrower drawing on a phone
  _diagram(b) {
    const t = this.t, small = (this.clientWidth || 1000) < 700, W = small ? 360 : 720, H = 236;
    const bx = small ? 158 : 330, bw = small ? 86 : 120, cx = small ? 66 : 150, by = 32, bh = 160, mid = bx + bw / 2, ys = [70, 112, 154];
    const carX = small ? 272 : 560, scale = small ? 0.62 : 1, carY = small ? 148 : 122;
    const cls = b.charging ? "go" : b.online ? "ok" : "";
    const wires = PHASES.map((key, i) => {
      const v = b.val(key), y = ys[i], id = b.ids[key];
      const vx = small ? cx + 16 : cx + 26;
      return `<g ${id ? `data-more="${id}" tabindex="0" role="button" aria-label="L${i + 1} ${this._amp(v)}"` : ""} class="${v === null ? "off" : ""}"><path class="wire" stroke="var(--p${i + 1})" d="M6 ${y}H${bx}"/>
        <path class="flow ${v !== null && Math.abs(v) >= 0.2 ? "go" : ""}" d="M6 ${y}H${bx}"/><ellipse class="coil" cx="${cx}" cy="${y}" rx="8" ry="15"/>
        <text class="cap" x="${small ? 8 : 40}" y="${y - 12}">L${i + 1}</text><text class="v" x="${vx}" y="${y - 12}">${this._amp(v)}</text></g>`;
    }).join("");
    const cable = `M${mid} ${by + bh}C${mid} ${H + 6} ${carX - 40 * scale} ${H + 14} ${carX - 36 * scale} ${carY + 60 * scale}S${carX - 24 * scale} ${carY + 30 * scale} ${carX + 8} ${carY + 30 * scale}`;
    return `<svg class="dg" viewBox="0 0 ${W} ${H}" role="group" aria-label="${esc(b.name)}">
      <text class="cap" x="6" y="24">${t.grid}</text><text class="cap" x="${cx}" y="${H - 34}" text-anchor="middle">${t.coils}</text>${wires}
      <path class="cable ${b.charging ? "go" : ""}" d="${cable}"/><path class="flow ${b.charging ? "go" : ""}" d="${cable}"/>
      <rect class="body" x="${bx}" y="${by}" width="${bw}" height="${bh}" rx="26"/><circle class="ring ${cls}" cx="${mid}" cy="${by + 58}" r="${small ? 28 : 36}"/>
      <g class="bolt ${cls}" transform="translate(${mid - 8.5} ${by + 43})">${BOLT}</g>
      <text x="${mid}" y="${by + 122}" text-anchor="middle">${t.max}</text><text class="v" x="${mid}" y="${by + 142}" text-anchor="middle">${b.max === null ? "–" : `${this.num(b.max, 0)} A`}</text>
      <g class="auto" transform="translate(${carX} ${carY}) scale(${scale})"><path d="M4 50V30c0-6 4-9 10-10l16-3L46 4c3-3 7-4 11-4h28c5 0 9 2 12 5l13 14 10 3c7 2 10 6 10 12v16z"/><path d="M36 18h76M76 2v16" fill="none"/><circle cx="32" cy="50" r="12"/><circle cx="104" cy="50" r="12"/></g>
      <text class="cap" x="${carX + 66 * scale}" y="${carY - 10}" text-anchor="middle">${t.car}</text></svg>`;
  }
  _charge(b) {
    const t = this.t, L = b.links, i3 = b.val("max_current_3p"), i1 = b.val("max_current_1p");
    const limit = (label, i, n) => i === null ? "" : `<div><span>${label}</span><span class="num"><b>${this.num(i, 0)} A</b> ≈ ${this.num(i * 230 * n / 1000, 1)} kW</span></div>`;
    const facts = [
      L.charge_power && [L.charge_power, b.power === null ? "–" : `${this.num(b.power / 1000, 1)} kW`, t.power],
      L.session_energy && [L.session_energy, this._text(b.energy), t.session],
    ].filter(Boolean);
    const tank = L.vehicle_soc ? `<button class="fact" data-more="${L.vehicle_soc}" aria-label="${t.soc} ${b.soc === null ? "–" : this.num(b.soc, 0)} %"><span class="tank" style="display:block;--fill:${clamp(b.soc ?? 0, 0, 100)}%"><i></i><b class="num">${b.soc === null ? "–" : this.num(b.soc, 0)} %</b></span></button>` : "";
    return `<section class="card side ${b.charging ? "on" : ""}"><span class="label">${b.linked ? t.charge : t.maxCurrent}</span>
      ${b.linked ? `<div class="live ${tank ? "" : "bare"}">${tank}<div class="facts">${facts.map(([id, v, l]) => `<button class="fact" data-more="${id}"><b class="huge num">${esc(v)}</b><span>${l}</span></button>`).join("")}</div></div>` : ""}
      <div class="limits" ${b.linked ? "" : 'style="border:0;padding:0"'}>${b.linked ? `<span class="label">${t.maxCurrent}</span>` : ""}${limit(t.phase3, i3, 3)}${limit(t.phase1, i1, 1)}${i3 === null && i1 === null ? "<div>–</div>" : ""}<p class="hint">${t.dip}</p></div>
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
      const W = Math.max(260, (this.clientWidth || 800) - (this._look.look === "tiles" && this.clientWidth > 820 ? 330 : 100)), H = 260, L = 38, B = 26, T = 10, n = Math.min(360, Math.floor(W / 2));
      const data = PHASES.map(k => this._slots(h.rows[box.ids[k]], n)), all = data.flat().filter(v => v !== null);
      if (!all.length) plot = `<p>${t.noData}</p>`;
      else {
        const top = Math.max(1, ...all), low = Math.min(0, ...all), raw = (top - low) / 4, mag = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => s >= raw);
        const lo = Math.floor(low / step) * step, hi = Math.ceil(top / step) * step, X = i => L + (i + 0.5) / n * (W - L - 6), Y = v => T + (hi - v) / (hi - lo) * (H - T - B);
        const grid = []; for (let v = lo; v <= hi + step / 100; v += step) grid.push(`<path class="grid" d="M${L} ${Y(v).toFixed(1)}H${W - 6}"/><text x="${L - 6}" y="${(Y(v) + 4).toFixed(1)}" text-anchor="end">${this.num(v, step % 1 ? 1 : 0)}</text>`);
        const long = this._range === "d7", when = (ms, full) => new Date(ms).toLocaleString(this._hass.language, { ...(long || full ? { weekday: "short" } : {}), ...(long && !full ? {} : { hour: "2-digit", minute: "2-digit" }), ...(this._hass.config && this._hass.config.time_zone ? { timeZone: this._hass.config.time_zone } : {}) });
        const ticks = W < 500 ? 3 : 6, time = i => h.start + (i + 0.5) / n * (h.end - h.start);
        const xs = [...Array(ticks)].map((_, i) => { const k = (i + 0.5) / ticks * n; return `<text x="${X(k).toFixed(1)}" y="${H - 6}" text-anchor="middle">${when(time(k))}</text>`; });
        const lines = data.map((d, i) => { let p = "", pen = false; d.forEach((v, k) => { if (v === null) { pen = false; return; } p += `${pen ? "L" : "M"}${X(k).toFixed(1)} ${Y(v).toFixed(1)}${pen ? "" : "h.01"}`; pen = true; }); return `<path d="${p}" fill="none" stroke="var(--p${i + 1})" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`; });
        const at = this._at == null ? null : clamp(Math.floor(((this._at * W) - L) / (W - L - 6) * n), 0, n - 1);
        plot = `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="${t.current}">${grid.join("")}${xs.join("")}${lines.join("")}${at === null ? "" : `<path class="cur" d="M${X(at).toFixed(1)} ${T}V${H - B}"/>`}</svg>`;
        const seen = d => { const v = at === null ? Math.max(...d.filter(x => x !== null)) : d[at]; return v === null || !Number.isFinite(v) ? "–" : this._amp(v); };
        legend = data.map((d, i) => `<span><i style="background:var(--p${i + 1})"></i>L${i + 1} <b class="num">${seen(d)}</b></span>`).join("") + `<span class="num">${at === null ? t.max : when(time(at), true)}</span>`;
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
    const t = this.t, seg = (key, list, now) => `<div class="seg" role="group">${list.map(v => `<button data-${key}="${v}" aria-pressed="${v === now}">${t[v]}</button>`).join("")}</div>`;
    const select = (b, key, label) => { const s = b.st(key); if (!s) return ""; const o = s.attributes.options || [];
      return `<div class="row"><span>${label}</span><select data-entity="${b.ids[key]}" data-value="${esc(s.state)}" aria-label="${label}, ${esc(b.name)}" ${DEAD.has(s.state) && !o.length ? "disabled" : ""}>${(o.includes(s.state) ? o : [s.state, ...o]).map(x => `<option value="${esc(x)}" ${x === s.state ? "selected" : ""}>${DEAD.has(x) ? "–" : esc(x)}</option>`).join("")}</select></div>`; };
    const fact = (b, key, label) => b.st(key) ? `<div class="row"><span>${label}</span><b class="num">${esc(this._text(b.st(key)))}</b></div>` : "";
    return `<div class="sets">${boxes.map(b => { const r = b.ids.reboot;
      return `<section class="group" data-key="${b.id}"><h2>${esc(b.name)}</h2><div class="card">${select(b, "language", t.language)}${select(b, "temperature_unit", t.unit)}
        ${r ? `<div class="row"><span>${t.reboot}<small>${t.rebootSub}</small></span><button class="btn ${this._sure === r ? "sure" : ""}" data-reboot="${r}" ${b.online ? "" : "disabled"}>${this._sure === r ? t.rebootSure : t.rebootDo}</button></div>` : ""}
        ${fact(b, "firmware", t.firmware)}${fact(b, "commboard_serial", t.commboard)}${fact(b, "powerboard_serial", t.powerboard)}
        <div class="links"><a class="link" href="/config/devices/device/${esc(b.id)}">${t.device}</a><a class="link" href="${CONFIG_URL}">${t.configure}</a></div></div></section>`; }).join("")}
      <section class="group" data-key="look"><h2>${t.look}</h2><div class="card"><div class="row"><span>${t.look}</span>${seg("look", LOOKS, this._look.look)}</div>
        ${this._look.look === "desk" ? "" : `<div class="row"><span>${t.color}</span>${seg("color", COLORS, this._look.color)}</div>`}</div><p class="hint">${t.lookFoot}</p>
        <div><a class="chip" href="${CONFIG_URL}">${I.plus}${boxes.length ? t.boxes : t.add}</a></div></section></div>`;
  }
}

if (!customElements.get("openwallbox-panel")) customElements.define("openwallbox-panel", OpenWallboxPanel);

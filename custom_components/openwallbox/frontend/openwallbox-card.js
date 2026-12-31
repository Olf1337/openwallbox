// OpenWallbox: a card for your own dashboards ("custom:openwallbox-card"): one wallbox or all of them. The integration
// loads it on every page of Home Assistant, so it needs no resource of its own. It only shows; a tap opens the page
// "Wallbox" or the sensor. Wallboxes, linked sensors and the colour are the same as on that page (openwallbox-panel.js).

const TEXT = {
  de: {
    name: "Wallbox", desc: "Status, Ladestand und Ladeleistung einer oder aller Wallboxen. Ein Tipp öffnet die Wallbox-Seite.",
    offline: "nicht erreichbar", charging: "lädt", ready: "bereit", idle: "lädt nicht", soc: "Ladestand", session: "geladen", total: "insgesamt geladen", max: "max.",
    none: "Keine Wallbox gefunden. Richte zuerst die Integration OpenWallbox ein.", gone: "Diese Wallbox gibt es nicht mehr. Wähle in den Karteneinstellungen eine andere.",
    e: { wallbox: "Wallbox", auto: "Automatisch (die gerade lädt)", all: "Alle Wallboxen", size: "Größe", normal: "Normal", compact: "Kompakt", show: "Anzeigen",
      socOpt: "Ladestand", phases: "Strom je Phase", energy: "Geladene Energie", maxOpt: "Max. Ladestrom" },
  },
  en: {
    name: "Wallbox", desc: "State, state of charge and charging power of one or all wallboxes. A tap opens the Wallbox page.",
    offline: "not reachable", charging: "charging", ready: "ready", idle: "not charging", soc: "State of charge", session: "charged", total: "charged in total", max: "max.",
    none: "No wallbox found. Set up the OpenWallbox integration first.", gone: "This wallbox no longer exists. Choose another one in the card's settings.",
    e: { wallbox: "Wallbox", auto: "Automatic (the one charging)", all: "All wallboxes", size: "Size", normal: "Normal", compact: "Compact", show: "Show",
      socOpt: "State of charge", phases: "Current per phase", energy: "Charged energy", maxOpt: "Max. charge current" },
  },
};
const DOMAIN = "openwallbox", LOOK_KEY = "openwallbox_look", PHASES = ["ct_l1", "ct_l2", "ct_l3"], CHARGING_W = 50, FLOW_A = 1;
const KWH = ["Wh", "kWh", "MWh"], UNITS = { charge_power: ["W", "kW", "MW"], vehicle_soc: ["%"], session_energy: KWH, total_energy: KWH, current_l1: ["A"], current_l2: ["A"], current_l3: ["A"] }, SESSION_MAX = 300;  // as on the page
const DEAD = new Set(["unavailable", "unknown"]);
const ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => ESC[c]);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const textOf = hass => TEXT[((hass && hass.language) || navigator.language || "en").startsWith("de") ? "de" : "en"];
const calm = matchMedia("(prefers-reduced-motion: reduce)");

// one wallbox per device of the integration, as on the page
function wallboxes(hass) {
  const linked = (((hass.panels || {})[DOMAIN] || {}).config || {}).boxes || {}, boxes = new Map(), states = hass.states;
  for (const e of Object.values(hass.entities || {})) {
    if (e.platform !== DOMAIN || !e.device_id) continue;
    const dev = (hass.devices || {})[e.device_id]; if (!dev) continue;
    if (!boxes.has(dev.id)) boxes.set(dev.id, { id: dev.id, name: dev.name_by_user || dev.name || "Wallbox", ids: {}, links: linked[(dev.config_entries || []).find(id => id in linked)] || {} });
    boxes.get(dev.id).ids[e.translation_key] = e.entity_id;
  }
  const num = id => { const v = id && states[id] ? parseFloat(states[id].state) : NaN; return Number.isFinite(v) ? v : null; };
  // a linked sensor that measures something else shows nothing instead of nonsense
  const link = (b, k) => { const s = states[b.links[k]], unit = s && s.attributes.unit_of_measurement, v = num(b.links[k]); return (unit && !UNITS[k].includes(unit)) || (k === "vehicle_soc" && (v < 0 || v > 100 || (v === 0 && ((hass.entities || {})[b.links[k]] || {}).platform === "evcc_intg"))) ? null : v; };
  return [...boxes.values()].map(b => {
    const w = link(b, "charge_power"), unit = w === null ? "" : states[b.links.charge_power].attributes.unit_of_measurement;
    b.online = Object.entries(b.ids).some(([key, id]) => key !== "reachable" && states[id] && states[id].state !== "unavailable");  // the sensor "reachable" always has a state, everything else tells whether the wallbox answers
    b.power = w === null ? null : w * ({ kW: 1000, MW: 1e6 }[unit] || 1); b.charging = b.power !== null && b.power > CHARGING_W;
    b.soc = link(b, "vehicle_soc"); if (b.soc === 0 && states[b.links.vehicle] && ["null", "none", ""].includes(states[b.links.vehicle].state.toLowerCase())) b.soc = null;  // a guest: not known
    // current per phase from linked sensors that give a value, else from measuring coils
    const cur = [1, 2, 3].map(n => link(b, `current_l${n}`)), own = cur.some(v => v !== null);
    b.meters = own ? [1, 2, 3].map(n => b.links[`current_l${n}`] || "") : PHASES.map(k => b.ids[k] || "");
    b.phases = own ? cur : b.meters.map(num); b.measured = own || (!!b.links.ct_coils && b.meters.some(Boolean)); b.max = num(b.ids.max_current_3p) ?? num(b.ids.max_current_1p);
    const s = states[b.links.session_energy], e = (hass.entities || {})[b.links.session_energy], kwh = link(b, "session_energy"), all = link(b, "total_energy"), big = x => ({ Wh: 0.001, MWh: 1000 }[x.attributes.unit_of_measurement] || 1);
    b.total = kwh !== null && (TOTALS.includes(e && `${e.platform}.${e.translation_key}`) || kwh * big(s) > SESSION_MAX);
    b.energy = kwh !== null ? kwh * big(s) : all !== null ? all * big(states[b.links.total_energy]) : null; b.energyId = kwh !== null ? b.links.session_energy : b.links.total_energy; b.total = b.total || kwh === null;
    return b;
  }).sort((a, b) => a.name.localeCompare(b.name, hass.language, { numeric: true }));
}

// which wallbox a card shows ("auto": the one charging, else the last one shown, else one with linked sensors) and what of it
const pick = (boxes, id, last) => id !== "auto" ? boxes.find(b => b.id === id)
  : boxes.find(b => b.charging) || boxes.find(b => b.id === last) || boxes.find(b => b.power !== null || b.soc !== null) || boxes[0];
const TOTALS = ["evcc_intg.chargetotalimport", "elli_cloud.total_energy"];  // count everything ever charged
const usual = b => b && (b.links.charge_power || b.links.vehicle_soc) ? ["soc", "energy", "max"] : b && b.measured ? ["phases", "max"] : ["max"];  // without linked sensors the phases are the live part, if they are measured

// the colour chosen on the page: kept in the browser, asked from Home Assistant once
let asked = null;
const color = () => { try { return (JSON.parse(localStorage.getItem(LOOK_KEY)) || {}).color || "green"; } catch (_) { return "green"; } };
const askColor = hass => (asked = asked || hass.callWS({ type: "frontend/get_user_data", key: LOOK_KEY })
  .then(r => { if (r && r.value) localStorage.setItem(LOOK_KEY, JSON.stringify(r.value)); }).catch(() => {}));

// a changed figure: only its new digits roll in; the text is right at once, only its picture moves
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
// bring `from` in line with `to`, touching only what differs
function morph(from, to) {
  const a = [...from.childNodes], b = [...to.childNodes];
  b.forEach((n, i) => {
    const o = a[i];
    if (!o) { from.appendChild(n); return; }
    if (o.nodeName !== n.nodeName || (o.dataset && o.dataset.key !== n.dataset.key)) { from.replaceChild(n, o); return; }
    if (n.nodeType !== 1) { if (o.data !== n.data) o.data = n.data; return; }
    for (const { name } of [...o.attributes]) if (!n.hasAttribute(name)) o.removeAttribute(name);
    for (const { name, value } of n.attributes) if (o.getAttribute(name) !== value) o.setAttribute(name, value);
    if ("roll" in n.dataset) roll(o, n.textContent); else morph(o, n);
  });
  a.slice(b.length).forEach(n => n.remove());
}

const PINS = [[-9, -13, 3], [9, -13, 3], [-17, 2, 4.6], [0, 2, 4.6], [17, 2, 4.6], [-9, 17, 4.6], [9, 17, 4.6]];
const device = led => `<svg class="dev" viewBox="18 0 164 220" aria-hidden="true"><defs>
  <linearGradient id="b" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fdfdfe"/><stop offset="1" stop-color="#cfd6dd"/></linearGradient>
  <linearGradient id="g" x1="0" y1="0" x2=".7" y2="1"><stop offset="0" stop-color="#2d363f"/><stop offset="1" stop-color="#0e1216"/></linearGradient></defs>
  <rect x="26" y="8" width="148" height="204" rx="24" fill="url(#b)"/><rect x="38" y="20" width="124" height="180" rx="14" fill="url(#g)"/>
  <rect class="led ${led}" x="66" y="42" width="68" height="6" rx="3"/><circle cx="100" cy="126" r="42" fill="#0a0d10" stroke="#3a444e" stroke-width="2"/>
  <path d="M74 104a34 34 0 1 0 52 0z" fill="#1b2127" stroke="#4a5560" stroke-width="1.500"/>${PINS.map(([x, y, r]) => `<circle cx="${100 + x}" cy="${127 + y}" r="${r}" fill="#07090b" stroke="#6b7782" stroke-width="1.500"/>`).join("")}</svg>`;

const STYLE = `
:host { --fg: #14202d; --fg-2: #4b5866; --accent: #125c4f; --live: #1c8f5a; --warm: #a5410f; --danger: #b02e2e; --up: #edf1f5; --dn: #d6dde4; --rim: #ffffffd0; --lo: #b4bec9; --hi: #ffffffcc;
  --cut-d: #14202d24; --cut-l: #ffffffa6; --carve: inset 2px 2px 4px #14202d52, inset -1px -1px 2px #ffffff80; display: block; height: 100%; }
:host([dark]) { --fg: #eef2f5; --fg-2: #a3afbb; --accent: #3cc3ab; --live: #45c988; --warm: #f07b4a; --danger: #f47c7c; --up: #2b343e; --dn: #181e24; --rim: #ffffff17; --lo: #0a0d11; --hi: #3a455080;
  --cut-d: #00000073; --cut-l: #ffffff12; --carve: inset 2px 2px 4px #000000a6, inset -1px -1px 2px #ffffff24; }
:host([color="blue"]) { --accent: #0b53ae; } :host([color="amber"]) { --accent: #8a3a0c; } :host([color="rose"]) { --accent: #a01548; }
:host([dark][color="blue"]) { --accent: #6db0ff; } :host([dark][color="amber"]) { --accent: #f59a62; } :host([dark][color="rose"]) { --accent: #ff86a8; }
* { box-sizing: border-box; }
ha-card { container-type: inline-size; height: 100%; display: grid; align-content: center; gap: 14px; padding: 16px 18px; border: 0; border-radius: 26px; overflow: hidden; color: var(--fg); -webkit-tap-highlight-color: transparent;
  background: linear-gradient(145deg, var(--up), var(--dn)); box-shadow: 4px 5px 14px #0000002e, inset 1px 1px 0 var(--rim); transition: box-shadow 600ms ease; }
ha-card.lit { background: radial-gradient(120% 90% at 50% 125%, color-mix(in srgb, var(--live) 34%, transparent), transparent 72%), linear-gradient(145deg, var(--up), var(--dn)); box-shadow: 4px 5px 14px #0000002e, 0 10px 22px -10px color-mix(in srgb, var(--live) 45%, transparent), inset 1px 1px 0 var(--rim); }
button { font: inherit; color: inherit; border: 0; background: none; padding: 0; text-align: left; cursor: pointer; min-width: 0; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 3px; border-radius: 10px; }
.num { font-variant-numeric: tabular-nums; }
.top { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 14px; width: 100%; min-height: 48px; }
.dev { display: block; width: 44px; height: auto; filter: drop-shadow(2px 3px 4px #0a111859); } :host([dark]) .dev { filter: brightness(.88) drop-shadow(2px 3px 4px #0009); }
.led { fill: #e9eef2; } .led.go { fill: #45c988; animation: breathe 3.2s ease-in-out infinite alternate; } .led.bad { fill: #e25b5b; } @keyframes breathe { to { opacity: .45; } }
.nm { display: block; font-size: 1.0625rem; font-weight: 650; line-height: 1.3; overflow-wrap: anywhere; } .st { display: flex; align-items: center; gap: 8px; margin-top: 2px; font-size: .875rem; color: var(--fg-2); }
.lamp { flex: none; width: 9px; height: 9px; border-radius: 50%; background: var(--fg-2); } .lamp.on { background: var(--live); box-shadow: 0 0 0 3px color-mix(in srgb, var(--live) 25%, transparent); } .lamp.bad { background: var(--danger); }
.big { font-size: 1.875rem; font-weight: 700; line-height: 1; letter-spacing: -.03em; white-space: nowrap; } .big small { font-size: .55em; font-weight: 650; letter-spacing: 0; color: var(--fg-2); margin-left: 4px; }
.vals { display: flex; align-items: baseline; justify-content: space-between; gap: 14px; } .pc { font-size: 1.0625rem; font-weight: 650; white-space: nowrap; }
.soc { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: 14px; width: 100%; } .soc b { font-size: 1.375rem; font-weight: 700; letter-spacing: -.02em; }
.cells { display: grid; grid-template-columns: repeat(20, minmax(0, 1fr)); gap: 3px; height: 44px; padding: 7px; border-radius: 10px; background: linear-gradient(145deg, var(--dn), var(--up)); box-shadow: inset 3px 3px 8px var(--lo), inset -3px -3px 7px var(--hi); }
.compact .cells { height: 26px; padding: 5px; gap: 2px; border-radius: 8px; } .compact .soc { grid-template-columns: minmax(0, 1fr); }
.cells i { border-radius: 2px; background: color-mix(in srgb, var(--fg-2) 16%, transparent); box-shadow: inset 1px 1px 2px var(--cut-d); transition: background-color 400ms ease; }
.cells i.full { background: linear-gradient(145deg, color-mix(in srgb, var(--live) 86%, #fff), var(--live) 45%, color-mix(in srgb, var(--live) 88%, #000)); box-shadow: inset 1px 1px 0 #ffffff59, 1px 1px 2px #0003; } .cells.low i.full { background: var(--warm); }
.cells i.next { background: var(--live); animation: cell 1.6s ease-in-out infinite alternate; } @keyframes cell { from { opacity: .2; } to { opacity: .85; } }
.phases { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; } .phase { display: grid; gap: 7px; min-height: 44px; align-content: center; } .phase > span:first-child { align-items: baseline; display: flex; justify-content: space-between; gap: 6px; font-size: .8125rem; color: var(--fg-2); white-space: nowrap; } .phase b { color: var(--fg); font-size: .9375rem; font-weight: 600; }
.track { position: relative; display: block; height: 9px; border-radius: 5px; overflow: hidden; background: linear-gradient(145deg, var(--dn), var(--up)); } .track::after { content: ""; position: absolute; inset: 0; border-radius: inherit; box-shadow: var(--carve); }
.track i { display: block; height: 100%; border-radius: 0 3px 3px 0; background: var(--accent); transform-origin: left; transform: scaleX(var(--v)); transition: transform .6s cubic-bezier(.2,.8,.2,1); }
/* while charging, light runs through every phase that carries current, a third of a turn apart like the phases themselves */
.track i { position: relative; overflow: hidden; } .track.flow i::after { content: ""; position: absolute; inset: 0; background: linear-gradient(90deg, transparent 10%, #ffffff61 50%, transparent 90%); transform: translateX(-100%); animation: flow 2.4s linear infinite; }
.flow.p2 i::after { animation-delay: -1.6s; } .flow.p3 i::after { animation-delay: -.8s; } @keyframes flow { to { transform: translateX(100%); } }
.facts { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 4px 16px; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); padding-top: 12px; font-size: .875rem; color: var(--fg-2); } .facts b { color: var(--fg); font-weight: 600; }
.all { gap: 0; padding-block: 8px; } .all .top { padding: 10px 0; } .all .top + .top { border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); } .all .dev { width: 32px; } .all .big { font-size: 1.375rem; } .cap { font-size: .875rem; color: var(--fg-2); white-space: nowrap; }
@container (max-width: 270px) { .compact .top { grid-template-columns: auto minmax(0, 1fr); gap: 10px 12px; } .compact .vals { grid-column: 1 / -1; flex-wrap: wrap; gap: 4px 10px; } .compact .dev { width: 34px; } .compact .big { font-size: 1.625rem; } }
.miss { font-size: .875rem; color: var(--fg-2); }
.roll { display: inline-block; clip-path: inset(0 -.08em); } .roll > span { display: inline-block; position: relative; } .roll > span::before { content: attr(data-o); position: absolute; left: 0; top: -100%; } .roll.down > span::before { top: 100%; }
@media (hover: hover) { .top:hover .nm, .soc:hover b, .phase:hover b, .facts button:hover b { color: var(--accent); } }
@media (prefers-reduced-motion: reduce) { .led.go, .cells i.next { animation: none; } .track.flow i::after { display: none; } .track i { transition: none; } }
`;

const card = Base => class extends Base {
  constructor() {
    super();
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `<style>${STYLE}</style><div style="display:contents"></div>`; this._root = root.lastElementChild;
    root.addEventListener("click", e => {
      const b = e.target.closest("[data-open],[data-more]"); if (!b) return;
      if (b.dataset.more) this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId: b.dataset.more }, bubbles: true, composed: true }));
      else { history.pushState(null, "", `/${DOMAIN}?box=${encodeURIComponent(b.dataset.open)}`); window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } })); }
    });
  }
  static getConfigElement() { return document.createElement("openwallbox-card-editor"); }
  static getStubConfig() { return { wallbox: "auto", size: "normal" }; }
  setConfig(c) {
    if (c.show !== undefined && !Array.isArray(c.show)) throw new Error("openwallbox-card: show must be a list");
    this._cfg = { wallbox: "auto", size: "normal", ...c }; this._render();
  }
  set hass(h) { const first = !this._hass; this._hass = h; if (first) askColor(h).then(() => this._render()); this._render(); }
  connectedCallback() { this._render(); }  // the colour may have changed on the page meanwhile
  getCardSize() { return this._cfg && this._cfg.size === "compact" ? 2 : 4; }
  getGridOptions() { return { columns: this._cfg && this._cfg.size === "compact" ? 6 : 12, rows: "auto", min_columns: 6 }; }

  _n(v, d = 1) { return Number(v).toLocaleString(this._hass.language, { minimumFractionDigits: d, maximumFractionDigits: d }); }
  _render() {
    const h = this._hass, c = this._cfg; if (!h || !c) return;
    this.toggleAttribute("dark", !!(h.themes && h.themes.darkMode));
    const now = color(); if (this.getAttribute("color") !== now) this.setAttribute("color", now);
    const t = textOf(h), boxes = wallboxes(h), all = c.wallbox === "all";
    const box = all ? null : pick(boxes, c.wallbox, this._last); this._last = box && box.id;
    const html = !boxes.length || (!all && !box) ? `<ha-card><div class="miss">${boxes.length ? t.gone : t.none}</div></ha-card>`
      : all ? `<ha-card class="all ${boxes.some(b => b.online && b.charging) ? "lit" : ""}">${boxes.map(b => this._top(b, t, true)).join("")}</ha-card>` : this._one(box, t);
    if (html === this._html) return;  // most updates of Home Assistant are about something else
    this._html = html;
    const next = document.createElement("div"); next.innerHTML = html; morph(this._root, next);
  }
  _top(b, t, row) {
    const soc = b.soc === null ? "" : `, ${this._n(b.soc, 0)} %`, say = !b.online ? t.offline : b.charging ? t.charging + (row ? soc : "") : b.power !== null ? t.idle : t.ready;
    const compact = !row && this._cfg.size === "compact", part = !compact || b.soc === null ? "" : `<span class="pc num" data-roll>${this._n(b.soc, 0)} %</span>`;
    const val = !b.online ? "" : b.power !== null ? `<span class="big num"><span data-roll>${this._n(b.power / 1000)}</span><small>kW</small></span>` : row && b.max !== null ? `<span class="cap num">${t.max} ${this._n(b.max, 0)} A</span>` : "";
    return `<button class="top" data-key="${esc(b.id)}" data-open="${esc(b.id)}">${device(!b.online ? "bad" : b.charging ? "go" : "ok")}<span><span class="nm">${esc(b.name)}</span><span class="st"><i class="lamp ${!b.online ? "bad" : b.charging ? "on" : ""}"></i>${say}</span></span>${val || part ? `<span class="vals">${val}${part}</span>` : ""}</button>`;
  }
  _one(b, t) {
    const c = this._cfg, compact = c.size === "compact";
    const show = new Set(c.show || usual(b));
    const lit = b.soc === null ? 0 : clamp(Math.round(b.soc / 5), 0, 20);
    const soc = b.soc !== null && show.has("soc") ? `<button class="soc" data-more="${esc(b.links.vehicle_soc)}" aria-label="${t.soc} ${this._n(b.soc, 0)} %"><span class="cells ${b.soc < 15 ? "low" : ""}">${[...Array(20)].map((_, n) => `<i class="${n < lit ? "full" : n === lit && b.charging ? "next" : ""}"></i>`).join("")}</span>${compact ? "" : `<b class="num" data-roll>${this._n(b.soc, 0)} %</b>`}</button>` : "";
    const end = Math.max(b.max ?? 16, ...b.phases.map(v => Math.abs(v ?? 0)));
    const phases = !compact && b.online && b.measured && show.has("phases") ? `<div class="phases">${b.meters.map((id, i) => id ? `<button class="phase" data-more="${esc(id)}"><span>L${i + 1}<b class="num" data-roll>${b.phases[i] === null ? "–" : `${this._n(b.phases[i])} A`}</b></span><span class="track ${b.charging && Math.abs(b.phases[i] ?? 0) >= FLOW_A ? `flow p${i + 1}` : ""}"><i style="--v:${clamp(Math.abs(b.phases[i] ?? 0) / end, 0, 1).toFixed(3)}"></i></span></button>` : "").join("")}</div>` : "";
    const facts = compact ? [] : [
      show.has("energy") && b.energy !== null && `<button data-more="${esc(b.energyId)}"><b class="num" data-roll>${this._n(b.energy, b.energy >= 100 ? 0 : 1)} kWh</b> ${b.total ? t.total : t.session}</button>`,
      show.has("max") && b.max !== null && `<span class="num">${t.max} <b>${this._n(b.max, 0)} A</b></span>`].filter(Boolean);
    return `<ha-card class="${compact ? "compact" : ""} ${b.online && b.charging ? "lit" : ""}">${this._top(b, t)}${soc}${phases}${facts.length ? `<div class="facts">${facts.join("")}</div>` : ""}</ha-card>`;
  }
};

const editor = Base => class extends Base {
  setConfig(c) { this._cfg = c; this._draw(); }
  set hass(h) { this._hass = h; this._draw(); }
  _draw() {
    if (!this._hass || !this._cfg) return;
    const t = textOf(this._hass).e;
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.addEventListener("value-changed", e => {
        const next = { ...this._cfg, ...e.detail.value };
        if (!this._cfg.show && String(next.show) === String(this._usual)) delete next.show;  // not chosen, so it still follows the wallbox
        this._cfg = next; this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: this._cfg }, bubbles: true, composed: true })); this._draw();
      });
      this.append(this._form);
    }
    const all = wallboxes(this._hass), boxes = all.map(b => ({ value: b.id, label: b.name })), data = { wallbox: "auto", size: "normal", ...this._cfg }, one = data.wallbox !== "all";
    this._usual = usual(one && pick(all, data.wallbox));
    this._form.hass = this._hass;
    this._form.schema = [
      { name: "wallbox", selector: { select: { mode: "dropdown", options: [{ value: "auto", label: t.auto }, { value: "all", label: t.all }, ...boxes] } } },
      ...(one ? [{ name: "size", selector: { select: { mode: "dropdown", options: ["normal", "compact"].map(v => ({ value: v, label: t[v] })) } } }] : []),
      ...(one && data.size !== "compact" ? [{ name: "show", selector: { select: { multiple: true, mode: "list", options: [["soc", t.socOpt], ...(all.some(b => b.measured) ? [["phases", t.phases]] : []), ["energy", t.energy], ["max", t.maxOpt]].map(([value, label]) => ({ value, label })) } } }] : []),
    ];
    this._form.computeLabel = s => t[s.name] || s.name;
    this._form.data = { show: this._usual, ...data };
  }
};

// Home Assistant swaps window.customElements and HTMLElement for its own while it starts, and forgets what was defined
// before. This small file often runs first, so it waits for <home-assistant>; the classes are made only then.
const define = () => {
  if (customElements.get("openwallbox-card")) return;
  customElements.define("openwallbox-card", card(HTMLElement)); customElements.define("openwallbox-card-editor", editor(HTMLElement));
};
if (document.querySelector("home-assistant")) customElements.whenDefined("home-assistant").then(define); else define();
window.customCards = window.customCards || [];
if (!window.customCards.some(c => c.type === "openwallbox-card")) {
  const t = textOf();
  window.customCards.push({ type: "openwallbox-card", name: t.name, description: t.desc, preview: true, documentationURL: "https://github.com/Olf1337/openwallbox#dashboard-karte" });
}

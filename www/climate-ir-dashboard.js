/**
 * Climate IR Dashboard — Lovelace Custom Card
 * Registers as: <climate-ir-dashboard>
 *
 * Pure visualisation layer. All state comes from HA entity states.
 * All actions call HA services. No automations live here.
 */

const DOMAIN = "climate_ir_dashboard";

const IR_COMMANDS = [
  "Power On","Power Off","Temp Up","Temp Down",
  "Mode Cool","Mode Heat","Mode Fan",
  "Fan Low","Fan Med","Fan High",
  "Swing On","Swing Off",
];

// ── Styles ─────────────────────────────────────────────────────────────────
const STYLES = `
  :host { display: block; font-family: 'DM Sans', 'Segoe UI', sans-serif; }
  * { box-sizing: border-box; }
  .root { background: #050d1a; color: white; padding: 16px; border-radius: 12px; min-height: 300px; }
  .header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
  .header h2 { margin: 0; font-size: 15px; font-weight: 800; letter-spacing: -0.3px; }
  .conn-dot { width: 8px; height: 8px; border-radius: 50%; background: #22c55e; animation: pulse 2s infinite; }
  .conn-dot.off { background: #ef4444; animation: none; }
  .stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 12px; }
  .stat { background: #0f1729; border: 1px solid #1e3a5f55; border-radius: 12px; padding: 10px 12px; }
  .stat-label { font-size: 10px; color: #64748b; }
  .stat-value { font-size: 18px; font-weight: 800; margin-top: 2px; }
  .tabs { display: flex; gap: 4px; margin-bottom: 12px; background: #0f1729; border-radius: 10px; padding: 4px; width: fit-content; border: 1px solid #1e3a5f55; }
  .tab { padding: 6px 14px; border-radius: 8px; font-size: 12px; font-weight: 600; cursor: pointer; color: #64748b; border: none; background: transparent; }
  .tab.active { background: #2563eb; color: white; }
  .rooms { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 10px; }
  .room-card { background: #0f1729; border: 1px solid #1e3a5f55; border-radius: 14px; padding: 14px; position: relative; overflow: hidden; transition: border-color .2s; }
  .room-card:hover { border-color: #2d5a9e99; }
  .room-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 8px; }
  .room-name-row { display: flex; align-items: center; gap: 6px; }
  .dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
  .room-name { font-weight: 700; font-size: 13px; }
  .presence-dot { width: 6px; height: 6px; border-radius: 50%; background: #22c55e; animation: pulse 2s infinite; }
  .temp-big { font-size: 22px; font-weight: 800; }
  .temp-sub { font-size: 10px; color: #64748b; text-align: right; margin-top: 2px; }
  .badges { display: flex; gap: 4px; flex-wrap: wrap; margin-top: 4px; }
  .badge { font-size: 10px; padding: 2px 6px; border-radius: 4px; }
  .badge-temp { background: #78350f33; color: #fbbf24; }
  .badge-hum  { background: #1e3a5f55; color: #93c5fd; }
  .badge-pres { background: #14532d33; color: #86efac; }
  .badge-pres.out { background: #1e293b; color: #475569; }
  .badge-ir   { background: #4c1d9533; color: #c4b5fd; }
  .sparkline-wrap { margin: 8px 0; height: 28px; }
  svg.spark { overflow: visible; }
  .ac-panel { background: #162236; border-radius: 10px; padding: 10px; margin-bottom: 8px; }
  .ac-row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
  .ac-label { font-size: 11px; color: #94a3b8; font-weight: 600; }
  .ac-toggle { padding: 4px 10px; border-radius: 20px; font-size: 11px; font-weight: 700; border: none; cursor: pointer; transition: all .2s; }
  .ac-toggle.on { background: #2563eb; color: white; box-shadow: 0 0 12px #2563eb44; }
  .ac-toggle.off { background: #1e3a5f; color: #64748b; }
  .temp-row { display: flex; align-items: center; gap: 8px; }
  .temp-btn { width: 28px; height: 28px; border-radius: 8px; background: #1e3a5f; color: #93c5fd; border: none; cursor: pointer; font-size: 14px; font-weight: 700; transition: background .15s; }
  .temp-btn:hover { background: #2d4a6f; }
  .temp-val { flex: 1; text-align: center; font-size: 16px; font-weight: 800; }
  .auto-off-row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
  .auto-off-label { font-size: 11px; color: #94a3b8; }
  .auto-off-sub { font-size: 10px; color: #475569; margin-top: 2px; }
  .toggle-wrap { position: relative; width: 36px; height: 20px; }
  .toggle-track { width: 36px; height: 20px; border-radius: 10px; cursor: pointer; border: none; transition: background .2s; }
  .toggle-track.on { background: #2563eb; }
  .toggle-track.off { background: #1e3a5f; }
  .toggle-thumb { position: absolute; top: 2px; width: 16px; height: 16px; border-radius: 50%; background: white; box-shadow: 0 1px 3px #0004; pointer-events: none; transition: left .2s; }
  .toggle-thumb.on { left: 18px; } .toggle-thumb.off { left: 2px; }
  .delay-select { font-size: 10px; background: #0f1729; border: 1px solid #1e3a5f; color: #93c5fd; border-radius: 6px; padding: 2px 4px; margin-left: 4px; }
  .ir-btn { width: 100%; padding: 7px; border-radius: 10px; font-size: 11px; font-weight: 600; color: #c4b5fd; border: 1px solid #4c1d9533; background: transparent; cursor: pointer; transition: background .15s; }
  .ir-btn:hover { background: #4c1d9511; }
  /* Map */
  .map-wrap { position: relative; }
  .map-toolbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
  .map-title { font-size: 13px; font-weight: 700; }
  .edit-btn { padding: 5px 12px; border-radius: 8px; font-size: 11px; font-weight: 600; cursor: pointer; border: 1px solid #1e3a5f; color: #94a3b8; background: transparent; transition: all .15s; }
  .edit-btn.active { background: #2563eb; border-color: #2563eb; color: white; }
  .map-svg { width: 100%; border-radius: 14px; background: #080f1e; display: block; }
  .map-hint { font-size: 10px; color: #475569; text-align: center; margin-top: 6px; }
  /* IR Modal */
  .modal-overlay { position: fixed; inset: 0; background: #000b; backdrop-filter: blur(4px); z-index: 1000; display: flex; align-items: center; justify-content: center; }
  .modal { background: #0f1729; border: 1px solid #1e3a5f; border-radius: 18px; padding: 20px; width: 380px; max-width: 95vw; box-shadow: 0 25px 60px #000a; }
  .modal-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 16px; }
  .modal-title { font-size: 15px; font-weight: 800; }
  .modal-sub { font-size: 10px; color: #7c3aed99; margin-top: 2px; }
  .modal-close { width: 28px; height: 28px; border-radius: 8px; border: none; background: #162236; color: #94a3b8; cursor: pointer; font-size: 14px; }
  .cmd-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; max-height: 240px; overflow-y: auto; margin-bottom: 12px; padding-right: 2px; }
  .cmd-btn { text-align: left; padding: 8px 10px; border-radius: 10px; border: 1px solid #1e3a5f; background: #162236; color: #cbd5e1; cursor: pointer; font-size: 12px; transition: all .15s; }
  .cmd-btn:hover { border-color: #2563eb; }
  .cmd-btn.selected { background: #2563eb; border-color: #3b82f6; color: white; }
  .cmd-learned { font-size: 10px; color: #4ade80; margin-top: 2px; font-family: monospace; }
  .cmd-unlearned { font-size: 10px; color: #475569; margin-top: 2px; }
  .learn-btn { width: 100%; padding: 10px; border-radius: 10px; font-size: 13px; font-weight: 700; background: #2563eb; color: white; border: none; cursor: pointer; transition: background .15s; }
  .learn-btn:hover { background: #1d4ed8; }
  .learn-btn:disabled { opacity: 0.4; cursor: not-allowed; }
  .countdown-wrap { text-align: center; padding: 20px 0; }
  .countdown-ring { display: block; margin: 0 auto 12px; }
  .countdown-num { font-size: 28px; font-weight: 800; }
  .ir-rec { width: 10px; height: 10px; border-radius: 50%; background: #ef4444; margin: 0 auto 10px; animation: pulse 1s infinite; }
  .ir-instruct { font-size: 13px; font-weight: 600; }
  .ir-cmd-name { color: #93c5fd; font-weight: 700; }
  .done-wrap { text-align: center; padding: 12px 0; }
  .done-icon { width: 52px; height: 52px; border-radius: 50%; background: #14532d33; border: 1px solid #22c55e33; display: flex; align-items: center; justify-content: center; margin: 0 auto 10px; font-size: 24px; }
  .done-title { font-size: 15px; font-weight: 700; margin-bottom: 4px; }
  .done-sub { font-size: 12px; color: #4ade80; }
  .done-btns { display: flex; gap: 8px; margin-top: 14px; }
  .btn-outline { flex: 1; padding: 9px; border-radius: 10px; border: 1px solid #1e3a5f; color: #94a3b8; background: transparent; cursor: pointer; font-size: 12px; }
  .btn-primary { flex: 1; padding: 9px; border-radius: 10px; background: #2563eb; color: white; border: none; cursor: pointer; font-size: 12px; font-weight: 700; }
  ::-webkit-scrollbar { width: 3px; } ::-webkit-scrollbar-track { background: transparent; } ::-webkit-scrollbar-thumb { background: #1e3a5f; border-radius: 2px; }
  @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.4} }
  select { color-scheme: dark; }
`;

// ── Utilities ───────────────────────────────────────────────────────────────
function inferAC(history) {
  if (!history || history.length < 5) return false;
  const recent = history.slice(-5);
  const drops = recent.slice(1).filter((v, i) => v < recent[i] - 0.2).length;
  return drops >= 3;
}

function sparkPath(data, w, h) {
  if (!data || data.length < 2) return "";
  const min = Math.min(...data), max = Math.max(...data);
  const range = max - min || 0.1;
  return data.map((v, i) =>
    `${(i / (data.length - 1)) * w},${h - ((v - min) / range) * (h - 4) - 2}`
  ).join(" ");
}

// ── Custom Element ──────────────────────────────────────────────────────────
class ClimateIRDashboard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._config = {};
    this._rooms = [];
    this._tempHistories = {};
    this._acTemps = {};
    this._editMode = false;
    this._tab = "overview";
    this._irModal = null; // { room, step, selectedCmd, learned }
    this._dragging = null;
    this._resizing = null;
    this._learnTimer = null;
    this._learnCountdown = 5;
    this._render();
  }

  setConfig(config) {
    this._config = config;
    this._render();
  }

  set hass(hass) {
    const prev = this._hass;
    this._hass = hass;
    this._syncRooms();
    // Track temperature history
    if (prev) {
      this._rooms.forEach(room => {
        const tid = room.entities?.temperature_sensor;
        if (!tid) return;
        const newState = hass.states[tid];
        const oldState = prev.states[tid];
        if (newState && newState.state !== oldState?.state) {
          const v = parseFloat(newState.state);
          if (!isNaN(v)) {
            const h = this._tempHistories[room.room_id] || [];
            this._tempHistories[room.room_id] = [...h.slice(-19), v];
          }
        }
      });
    } else {
      // Seed on first load
      this._rooms.forEach(room => {
        const tid = room.entities?.temperature_sensor;
        if (!tid) return;
        const state = hass.states[tid];
        if (state) {
          const v = parseFloat(state.state);
          if (!isNaN(v) && !this._tempHistories[room.room_id]) {
            this._tempHistories[room.room_id] = Array(10).fill(v);
          }
        }
      });
    }
    this._render();
  }

  _syncRooms() {
    // Rooms come from integration config entry options, passed via card config
    // or fetched from hass.data (not directly accessible from frontend).
    // Card config should list rooms, or we read from a config_entry entity.
    const configRooms = this._config.rooms || [];
    if (configRooms.length) {
      this._rooms = configRooms;
    }
  }

  _getEntityState(entityId) {
    if (!entityId || !this._hass) return null;
    return this._hass.states[entityId] || null;
  }

  _getVal(entityId, fallback = null) {
    const s = this._getEntityState(entityId);
    return s ? s.state : fallback;
  }

  _getRoomState(room) {
    const e = room.entities || {};
    const tempStr = this._getVal(e.temperature_sensor);
    const humStr = this._getVal(e.humidity_sensor);
    const presStr = this._getVal(e.presence_sensor);
    const acStr = this._getVal(e.ac_state_entity);
    const infStr = this._getVal(e.ac_inferred);
    const autoOffStr = this._getVal(e.auto_off_bool);
    const delayStr = this._getVal(e.auto_off_delay);

    return {
      temperature: tempStr && !isNaN(parseFloat(tempStr)) ? parseFloat(tempStr).toFixed(1) : null,
      humidity: humStr && !isNaN(parseFloat(humStr)) ? Math.round(parseFloat(humStr)) : null,
      presence: presStr === "on",
      acOn: acStr === "on",
      acInferred: infStr === "on" || inferAC(this._tempHistories[room.room_id]),
      autoOff: autoOffStr === "on",
      autoOffDelay: delayStr ? parseInt(delayStr) : 30,
    };
  }

  async _callService(domain, service, data, target) {
    if (!this._hass) return;
    await this._hass.callService(domain, service, data || {}, target || {});
  }

  async _toggleAC(room, currentlyOn) {
    const e = room.entities || {};
    if (currentlyOn) {
      await this._callService("input_boolean", "turn_off", {}, { entity_id: e.ac_state_entity });
      await this._callService(DOMAIN, "send_ir_command", { room_id: room.room_id, command: "ac_power_off" });
    } else {
      await this._callService("input_boolean", "turn_on", {}, { entity_id: e.ac_state_entity });
      await this._callService(DOMAIN, "send_ir_command", { room_id: room.room_id, command: "ac_power_on" });
    }
  }

  async _adjustTemp(room, dir) {
    const cur = this._acTemps[room.room_id] || 22;
    this._acTemps[room.room_id] = Math.max(16, Math.min(30, cur + dir));
    const cmd = dir > 0 ? "ac_temp_up" : "ac_temp_down";
    await this._callService(DOMAIN, "send_ir_command", { room_id: room.room_id, command: cmd });
    this._render();
  }

  async _toggleAutoOff(room, currentlyOn) {
    const e = room.entities || {};
    await this._callService("input_boolean", currentlyOn ? "turn_off" : "turn_on", {}, { entity_id: e.auto_off_bool });
  }

  async _setDelay(room, val) {
    const e = room.entities || {};
    await this._callService("input_number", "set_value", { value: val }, { entity_id: e.auto_off_delay });
  }

  // ── IR Modal ──────────────────────────────────────────────────────────────

  _openIR(room) {
    const stored = {};
    try { Object.assign(stored, JSON.parse(localStorage.getItem(`climate_ir_${room.room_id}`) || "{}")); } catch {}
    this._irModal = { room, step: "select", selectedCmd: null, learned: stored, countdown: 5 };
    this._render();
  }

  _closeIR() { this._irModal = null; clearInterval(this._learnTimer); this._render(); }

  _startLearn() {
    if (!this._irModal) return;
    this._irModal.step = "listening";
    this._irModal.countdown = 5;
    this._render();
    this._learnTimer = setInterval(() => {
      if (!this._irModal) { clearInterval(this._learnTimer); return; }
      this._irModal.countdown--;
      if (this._irModal.countdown <= 0) {
        clearInterval(this._learnTimer);
        this._finishLearn();
      } else {
        this._render();
      }
    }, 1000);
  }

  async _finishLearn() {
    if (!this._irModal) return;
    const { room, selectedCmd } = this._irModal;
    // Call HA service to trigger ESPHome learn
    await this._callService(DOMAIN, "learn_ir_command", { room_id: room.room_id, command_name: selectedCmd });
    this._irModal.learned[selectedCmd] = new Date().toLocaleTimeString();
    try { localStorage.setItem(`climate_ir_${room.room_id}`, JSON.stringify(this._irModal.learned)); } catch {}
    this._irModal.step = "done";
    this._render();
  }

  // ── Render ────────────────────────────────────────────────────────────────

  _render() {
    const shadow = this.shadowRoot;
    const rooms = this._rooms;
    const hass = this._hass;

    const acOnCount = rooms.filter(r => this._getRoomState(r).acOn).length;
    const temps = rooms.map(r => this._getRoomState(r).temperature).filter(Boolean).map(Number);
    const avgTemp = temps.length ? (temps.reduce((a, b) => a + b) / temps.length).toFixed(1) : "—";

    shadow.innerHTML = `
      <style>${STYLES}</style>
      <div class="root">
        <div class="header">
          <h2>Climate Control</h2>
          <div class="conn-dot ${hass ? "" : "off"}" title="${hass ? "Connected" : "Disconnected"}"></div>
        </div>

        <div class="stats">
          <div class="stat"><div class="stat-label">Avg Temp</div><div class="stat-value" style="color:#f59e0b">${avgTemp}°</div></div>
          <div class="stat"><div class="stat-label">AC Active</div><div class="stat-value" style="color:#3b82f6">${acOnCount}/${rooms.length}</div></div>
          <div class="stat"><div class="stat-label">Rooms</div><div class="stat-value" style="color:#10b981">${rooms.length}</div></div>
          <div class="stat"><div class="stat-label">IR Devices</div><div class="stat-value" style="color:#8b5cf6">${rooms.filter(r => r.ir_type && r.ir_type !== "none").length}</div></div>
        </div>

        <div class="tabs">
          <button class="tab ${this._tab === "overview" ? "active" : ""}" data-tab="overview">Overview</button>
          <button class="tab ${this._tab === "map" ? "active" : ""}" data-tab="map">Floor Map</button>
        </div>

        ${this._tab === "overview" ? this._renderOverview() : this._renderMap()}

        ${this._irModal ? this._renderIRModal() : ""}
      </div>
    `;

    this._bindEvents();
  }

  _renderOverview() {
    return `<div class="rooms">${this._rooms.map(r => this._renderRoomCard(r)).join("")}</div>`;
  }

  _renderRoomCard(room) {
    const rs = this._getRoomState(room);
    const history = this._tempHistories[room.room_id] || [];
    const acTemp = this._acTemps[room.room_id] || 22;
    const hasIR = room.ir_type && room.ir_type !== "none";
    const sparkPts = sparkPath(history, 80, 28);
    const strokeColor = rs.acOn ? "#60a5fa" : (room.color || "#3b82f6");

    return `
      <div class="room-card" data-room-id="${room.room_id}">
        <div style="position:absolute;top:0;right:0;width:80px;height:80px;border-radius:50%;background:${room.color || "#3b82f6"};filter:blur(40px);opacity:.06;pointer-events:none"></div>

        <div class="room-header">
          <div>
            <div class="room-name-row">
              <div class="dot" style="background:${room.color || "#3b82f6"}"></div>
              <span class="room-name">${room.name}</span>
              ${rs.presence ? '<div class="presence-dot" title="Occupied"></div>' : ""}
            </div>
            <div class="badges">
              ${room.entities?.temperature_sensor ? `<span class="badge badge-temp">🌡 ${rs.temperature ?? "—"}°</span>` : ""}
              ${room.entities?.humidity_sensor ? `<span class="badge badge-hum">💧 ${rs.humidity ?? "—"}%</span>` : ""}
              ${room.entities?.presence_sensor ? `<span class="badge badge-pres${rs.presence ? "" : " out"}">👁 ${rs.presence ? "In" : "Out"}</span>` : ""}
              ${hasIR ? '<span class="badge badge-ir">📡 IR</span>' : ""}
            </div>
          </div>
          <div>
            <div class="temp-big" style="color:${room.color || "#3b82f6"}">${rs.temperature ?? "—"}°</div>
            <div class="temp-sub">${rs.acInferred && !rs.acOn ? '<span style="color:#f59e0b">inferred ❄</span>' : rs.acOn ? '<span style="color:#60a5fa">AC active</span>' : 'ambient'}</div>
          </div>
        </div>

        ${sparkPts ? `
        <div class="sparkline-wrap">
          <svg class="spark" width="80" height="28" viewBox="0 0 80 28">
            <polyline points="${sparkPts}" fill="none" stroke="${strokeColor}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
        </div>` : ""}

        ${hasIR && room.entities?.ac_state_entity ? `
        <div class="ac-panel">
          <div class="ac-row">
            <span class="ac-label">Air Conditioner</span>
            <button class="ac-toggle ${rs.acOn ? "on" : "off"}" data-action="toggle-ac" data-room="${room.room_id}">${rs.acOn ? "● ON" : "○ OFF"}</button>
          </div>
          <div class="temp-row">
            <button class="temp-btn" data-action="temp-down" data-room="${room.room_id}">−</button>
            <div class="temp-val">${acTemp}°C</div>
            <button class="temp-btn" data-action="temp-up" data-room="${room.room_id}">+</button>
          </div>
        </div>` : ""}

        ${room.entities?.presence_sensor && room.entities?.auto_off_bool ? `
        <div class="auto-off-row">
          <div>
            <div class="auto-off-label">Auto-off if unoccupied</div>
            ${rs.autoOff ? `<div class="auto-off-sub">after <select class="delay-select" data-action="set-delay" data-room="${room.room_id}">${[5,10,15,20,30,45,60,90,120].map(m => `<option value="${m}"${m === rs.autoOffDelay ? " selected" : ""}>${m} min</option>`).join("")}</select></div>` : ""}
          </div>
          <div class="toggle-wrap">
            <button class="toggle-track ${rs.autoOff ? "on" : "off"}" data-action="toggle-auto-off" data-room="${room.room_id}"></button>
            <div class="toggle-thumb ${rs.autoOff ? "on" : "off"}" style="pointer-events:none"></div>
          </div>
        </div>` : ""}

        ${hasIR ? `<button class="ir-btn" data-action="open-ir" data-room="${room.room_id}">📡 IR Commands</button>` : ""}
      </div>
    `;
  }

  _renderMap() {
    const rooms = this._rooms;
    const roomsSVG = rooms.map(room => {
      const rs = this._getRoomState(room);
      const isSelected = this._selectedRoom === room.room_id;
      const color = room.color || "#3b82f6";
      const x = room.x || 60, y = room.y || 60, w = room.w || 150, h = room.h || 110;
      const temp = rs.temperature ?? "—";
      return `
        <g data-map-room="${room.room_id}" style="cursor:${this._editMode ? "move" : "pointer"}">
          <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="8"
            fill="${color}18" stroke="${isSelected ? color : color + "55"}" stroke-width="${isSelected ? 2 : 1}"/>
          ${rs.acOn ? `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="8" fill="none" stroke="#3b82f6" stroke-width="1.5" opacity="0.5">
            <animate attributeName="opacity" values="0.5;0.9;0.5" dur="2s" repeatCount="indefinite"/></rect>` : ""}
          <text x="${x + w / 2}" y="${y + 16}" text-anchor="middle" fill="white" font-size="10" font-weight="bold" style="user-select:none;pointer-events:none">${room.name}</text>
          <text x="${x + w / 2}" y="${y + h / 2 + 6}" text-anchor="middle" fill="${color}" font-size="18" font-weight="bold" style="user-select:none;pointer-events:none">${temp}°</text>
          <text x="${x + w / 2}" y="${y + h - 12}" text-anchor="middle" font-size="9" fill="#94a3b8" style="user-select:none;pointer-events:none">
            ${[room.entities?.temperature_sensor && "🌡", room.entities?.humidity_sensor && "💧", room.entities?.presence_sensor && "👁", room.ir_type && room.ir_type !== "none" && "📡"].filter(Boolean).join(" ")}
          </text>
          <circle cx="${x + w - 10}" cy="${y + 10}" r="5" fill="${rs.acOn ? "#3b82f6" : rs.acInferred ? "#f59e0b" : "#1e293b"}"/>
          ${room.entities?.presence_sensor ? `<circle cx="${x + w - 22}" cy="${y + 10}" r="4" fill="${rs.presence ? "#22c55e" : "#1e293b"}"/>` : ""}
          ${this._editMode && isSelected ? `<rect x="${x + w - 10}" y="${y + h - 10}" width="10" height="10" fill="${color}" rx="2" data-resize-room="${room.room_id}" style="cursor:se-resize"/>` : ""}
        </g>
      `;
    }).join("");

    return `
      <div class="map-wrap">
        <div class="map-toolbar">
          <span class="map-title">Floor Plan</span>
          <button class="edit-btn ${this._editMode ? "active" : ""}" data-action="toggle-edit">${this._editMode ? "✓ Done" : "✎ Edit Layout"}</button>
        </div>
        <svg class="map-svg" viewBox="0 0 620 440" id="map-svg">
          <defs><pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0L0 0 0 20" fill="none" stroke="#1a2744" stroke-width="0.5"/></pattern></defs>
          <rect width="100%" height="100%" fill="url(#grid)"/>
          ${roomsSVG}
          <g transform="translate(8,8)" font-size="8" fill="#94a3b8">
            <circle cx="5" cy="5" r="4" fill="#3b82f6"/><text x="13" y="8">AC On</text>
            <circle cx="5" cy="19" r="4" fill="#f59e0b"/><text x="13" y="22">AC Inferred</text>
            <circle cx="5" cy="33" r="4" fill="#22c55e"/><text x="13" y="36">Occupied</text>
          </g>
        </svg>
        ${this._editMode ? '<p class="map-hint">Drag to reposition • Corner handle to resize • Click to select</p>' : ""}
      </div>
    `;
  }

  _renderIRModal() {
    const { room, step, selectedCmd, learned, countdown } = this._irModal;
    const cmdButtons = IR_COMMANDS.map(cmd => `
      <button class="cmd-btn ${selectedCmd === cmd ? "selected" : ""}" data-ir-cmd="${cmd}">
        <div>${cmd}</div>
        ${learned[cmd] ? `<div class="cmd-learned">learned ${learned[cmd]}</div>` : '<div class="cmd-unlearned">not learned</div>'}
      </button>
    `).join("");

    const progress = step === "listening" ? (countdown / 5) * 276.5 : 276.5;

    return `
      <div class="modal-overlay" id="ir-overlay">
        <div class="modal">
          <div class="modal-header">
            <div>
              <div class="modal-title">IR Command Learner</div>
              <div class="modal-sub">${room.name} — ${room.ir_device || "IR Blaster"}</div>
            </div>
            <button class="modal-close" data-action="close-ir">✕</button>
          </div>

          ${step === "select" ? `
            <div class="cmd-grid">${cmdButtons}</div>
            <button class="learn-btn" data-action="start-learn" ${selectedCmd ? "" : "disabled"}>
              Start Learning${selectedCmd ? ` — ${selectedCmd}` : ""}
            </button>
          ` : ""}

          ${step === "listening" ? `
            <div class="countdown-wrap">
              <svg class="countdown-ring" width="96" height="96" viewBox="0 0 100 100">
                <circle cx="50" cy="50" r="44" fill="none" stroke="#1e3a5f" stroke-width="8"/>
                <circle cx="50" cy="50" r="44" fill="none" stroke="#3b82f6" stroke-width="8"
                  stroke-dasharray="${progress} 276.5" stroke-linecap="round"
                  transform="rotate(-90 50 50)" style="transition:stroke-dasharray 1s linear"/>
                <text x="50" y="56" text-anchor="middle" fill="white" font-size="24" font-weight="bold">${countdown}</text>
              </svg>
              <div class="ir-rec"></div>
              <div class="ir-instruct">Point remote at IR blaster</div>
              <div style="font-size:12px;color:#64748b;margin-top:4px">Press <span class="ir-cmd-name">${selectedCmd}</span></div>
            </div>
          ` : ""}

          ${step === "done" ? `
            <div class="done-wrap">
              <div class="done-icon">✓</div>
              <div class="done-title">Command Learned</div>
              <div class="done-sub">${selectedCmd}</div>
              <div class="done-btns">
                <button class="btn-outline" data-action="learn-another">Learn Another</button>
                <button class="btn-primary" data-action="close-ir">Done</button>
              </div>
            </div>
          ` : ""}
        </div>
      </div>
    `;
  }

  // ── Event binding ─────────────────────────────────────────────────────────

  _bindEvents() {
    const shadow = this.shadowRoot;

    // Tab switching
    shadow.querySelectorAll(".tab").forEach(btn => {
      btn.addEventListener("click", () => { this._tab = btn.dataset.tab; this._render(); });
    });

    // Room actions
    shadow.querySelectorAll("[data-action]").forEach(el => {
      el.addEventListener("click", async (e) => {
        e.stopPropagation();
        const action = el.dataset.action;
        const roomId = el.dataset.room;
        const room = this._rooms.find(r => r.room_id === roomId);
        const rs = room ? this._getRoomState(room) : null;

        if (action === "toggle-ac" && room) await this._toggleAC(room, rs.acOn);
        if (action === "temp-up" && room) await this._adjustTemp(room, 1);
        if (action === "temp-down" && room) await this._adjustTemp(room, -1);
        if (action === "toggle-auto-off" && room) await this._toggleAutoOff(room, rs.autoOff);
        if (action === "open-ir" && room) this._openIR(room);
        if (action === "toggle-edit") { this._editMode = !this._editMode; this._render(); }
        if (action === "close-ir") this._closeIR();
        if (action === "start-learn") this._startLearn();
        if (action === "learn-another") { this._irModal.step = "select"; this._irModal.selectedCmd = null; this._render(); }
      });
    });

    // Delay selects
    shadow.querySelectorAll("[data-action=set-delay]").forEach(sel => {
      sel.addEventListener("change", async (e) => {
        const room = this._rooms.find(r => r.room_id === sel.dataset.room);
        if (room) await this._setDelay(room, +e.target.value);
      });
    });

    // IR command selection
    shadow.querySelectorAll("[data-ir-cmd]").forEach(btn => {
      btn.addEventListener("click", () => {
        if (this._irModal) { this._irModal.selectedCmd = btn.dataset.irCmd; this._render(); }
      });
    });

    // IR modal overlay click-outside
    const overlay = shadow.getElementById("ir-overlay");
    if (overlay) {
      overlay.addEventListener("click", (e) => { if (e.target === overlay) this._closeIR(); });
    }

    // Map interactions
    this._bindMapEvents();
  }

  _bindMapEvents() {
    const shadow = this.shadowRoot;
    const svg = shadow.getElementById("map-svg");
    if (!svg) return;

    svg.querySelectorAll("[data-map-room]").forEach(g => {
      g.addEventListener("mousedown", (e) => {
        const roomId = g.dataset.mapRoom;
        if (!this._editMode) { this._selectedRoom = roomId; this._render(); return; }
        const pt = this._svgPoint(svg, e);
        const room = this._rooms.find(r => r.room_id === roomId);
        if (room) this._dragging = { roomId, ox: pt.x - (room.x || 0), oy: pt.y - (room.y || 0) };
        e.preventDefault();
      });
    });

    svg.querySelectorAll("[data-resize-room]").forEach(handle => {
      handle.addEventListener("mousedown", (e) => {
        const roomId = handle.dataset.resizeRoom;
        const room = this._rooms.find(r => r.room_id === roomId);
        if (room) {
          const pt = this._svgPoint(svg, e);
          this._resizing = { roomId, ox: pt.x, oy: pt.y, ow: room.w || 150, oh: room.h || 110 };
        }
        e.preventDefault(); e.stopPropagation();
      });
    });

    const onMove = (e) => {
      if (!svg) return;
      const pt = this._svgPoint(svg, e);
      if (this._dragging) {
        const { roomId, ox, oy } = this._dragging;
        this._rooms = this._rooms.map(r => r.room_id === roomId
          ? { ...r, x: Math.max(0, Math.min(500, pt.x - ox)), y: Math.max(0, Math.min(380, pt.y - oy)) }
          : r);
        this._render();
      }
      if (this._resizing) {
        const { roomId, ox, oy, ow, oh } = this._resizing;
        this._rooms = this._rooms.map(r => r.room_id === roomId
          ? { ...r, w: Math.max(80, ow + (pt.x - ox)), h: Math.max(60, oh + (pt.y - oy)) }
          : r);
        this._render();
      }
    };
    const onUp = () => { this._dragging = null; this._resizing = null; };
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
    // Clean up on next render
    this._cleanupMap = () => { window.removeEventListener("mousemove", onMove); window.removeEventListener("mouseup", onUp); };
  }

  _svgPoint(svg, e) {
    const rect = svg.getBoundingClientRect();
    const vb = svg.viewBox.baseVal;
    return {
      x: ((e.clientX - rect.left) / rect.width) * vb.width,
      y: ((e.clientY - rect.top) / rect.height) * vb.height,
    };
  }

  static get properties() {
    return { hass: {}, config: {} };
  }

  static getConfigElement() {
    return document.createElement("climate-ir-dashboard-editor");
  }

  static getStubConfig() {
    return { rooms: [] };
  }

  getCardSize() {
    return 6;
  }
}

customElements.define("climate-ir-dashboard", ClimateIRDashboard);

// ── Card editor (visual config UI in Lovelace) ─────────────────────────────
class ClimateIRDashboardEditor extends HTMLElement {
  setConfig(config) { this._config = config; }
  set hass(hass) { this._hass = hass; }
  connectedCallback() {
    this.innerHTML = `<div style="padding:12px;color:#94a3b8;font-size:12px">
      Room config is managed via <strong style="color:white">Settings → Integrations → Climate IR Dashboard → Configure</strong>.
      The card reads rooms automatically from the integration.
    </div>`;
  }
}
customElements.define("climate-ir-dashboard-editor", ClimateIRDashboardEditor);

window.customCards = window.customCards || [];
window.customCards.push({
  type: "climate-ir-dashboard",
  name: "Climate IR Dashboard",
  description: "Room-by-room climate monitoring and IR AC control.",
  preview: true,
});

import { commandError, withInputGate } from "./lib/input-gate.js";
import { createSessionConnection, sessionUrl } from "./lib/socket.js";
import { formatCredits, roleLabel, serverVersionLabel } from "./lib/format.js";
import { escapeHtml } from "./lib/dom.js";

const WEB_CONFIG = window.EDCR_WEB_CONFIG || {};
const TOKEN_STORAGE_KEY = "edcr.haul.accessToken";
const AUTH_QUERY_PARAMETER_NAME = WEB_CONFIG.authQueryParameterName || "access_token";
const SERVER_DEFAULT_ACCESS_TOKEN = WEB_CONFIG.defaultAccessToken || "";
const queryParams = new URLSearchParams(window.location.search);
const queryAccessToken = queryParams.get(AUTH_QUERY_PARAMETER_NAME) || queryParams.get("access_token") || "";
const cachedAccessToken = window.localStorage.getItem(TOKEN_STORAGE_KEY) || "";
let accessToken = queryAccessToken || cachedAccessToken || SERVER_DEFAULT_ACCESS_TOKEN;
const connection = createSessionConnection({
  openSocket: url => new WebSocket(url),
  schedule: (callback, delay) => window.setTimeout(callback, delay),
  cancel: timer => window.clearTimeout(timer),
});
let socket = null;
let clientRole = "observer";
let commandSequence = 1;
let hydratedCurrentSystem = "";
let selectedMultiLegIndex = 1;
let multiLegRoutes = [];
const pendingCommands = new Map();
const WEB_DEFAULTS = {
  startingCapital: "",
  cargoCapacity: "",
  maxHopDistanceLy: "",
  maxHops: "5",
  maxStationDistanceLs: "1000000",
  maxStationDistanceRange: "1000000",
  maxMarketAge: "",
  requiresLargePad: "true",
  allowPlanetary: "false",
  multiAvoidLoops: "true",
  ...(WEB_CONFIG.webDefaults || {})
};

const LARGE_PAD_SHIPS = new Set([
  "anaconda", "belugaliner", "cutter", "empire_cutter", "federation_corvette", "orca",
  "type7", "type9", "type9_military", "type10defender"
]);
const NON_LARGE_PAD_SHIPS = new Set([
  "adder", "asp", "asp_scout", "cobramkiii", "cobramkiv", "diamondback", "diamondbackxl",
  "dolphin", "eagle", "empire_courier", "empire_eagle", "federation_assault_ship",
  "federation_dropship", "federation_gunship", "hauler", "independant_trader",
  "independent_trader", "krait_light", "krait_mkii", "mandalay", "python", "python_nx",
  "sidewinder", "type6", "type8", "typex", "viper", "viper_mkiv", "vulture"
]);


function setText(id, value) {
  const element = document.getElementById(id);
  if (element) {
    element.textContent = value;
  }
}

function setInputValue(id, value) {
  const input = document.getElementById(id);
  if (input && value !== null && value !== undefined && value !== "") {
    input.value = String(value);
  }
}

function setFieldValue(id, value) {
  const input = document.getElementById(id);
  if (input) {
    input.value = String(value ?? "");
  }
}

function setChecked(id, value) {
  const input = document.getElementById(id);
  if (input) {
    input.checked = String(value).toLowerCase() === "true";
  }
}


function numericStationDistanceDefault() {
  const raw = String(WEB_DEFAULTS.maxStationDistanceLs || "").trim();
  if (!raw || raw.toLowerCase() === "any") {
    return WEB_DEFAULTS.maxStationDistanceRange;
  }
  const numeric = Number(raw.replace(/,/g, "").split(/\s+/)[0]);
  return Number.isFinite(numeric) ? String(numeric) : WEB_DEFAULTS.maxStationDistanceRange;
}


function applyWebConfigLabels() {
  setText("host-label", WEB_CONFIG.hostLabel || window.location.host || "-");
  setText("target-label", WEB_CONFIG.inputTargetSummary || "-");
  setText("role-label", roleLabel(WEB_CONFIG.sessionRole));
  setText("status-runtime", WEB_CONFIG.runtimePlatform || "-");
  setText("status-journal", WEB_CONFIG.journalStatus || "-");
  setText("status-input-target", WEB_CONFIG.inputTargetSummary || "-");
  setText("status-version", serverVersionLabel(WEB_CONFIG.serverVersion, WEB_CONFIG.serverCommit));
}

function applyMultiDefaults() {
  const stationDistance = numericStationDistanceDefault();
  setFieldValue("multi-origin", hydratedCurrentSystem);
  setFieldValue("multi-starting-capital", WEB_DEFAULTS.startingCapital);
  setFieldValue("multi-capacity", WEB_DEFAULTS.cargoCapacity);
  setFieldValue("multi-hop-distance", WEB_DEFAULTS.maxHopDistanceLy);
  setFieldValue("multi-max-hops", WEB_DEFAULTS.maxHops);
  setFieldValue("multi-station-distance", stationDistance);
  setFieldValue("multi-station-distance-range", stationDistance);
  setFieldValue("multi-market-age", WEB_DEFAULTS.maxMarketAge);
  setChecked("multi-requires-large-pad", WEB_DEFAULTS.requiresLargePad);
  setChecked("multi-allow-planetary", WEB_DEFAULTS.allowPlanetary);
  setChecked("multi-avoid-loops", WEB_DEFAULTS.multiAvoidLoops);
}


function normalizedShipType(shipType) {
  return String(shipType || "").trim().toLowerCase().replace(/[\s-]/g, "_");
}

function requiresLargePadForShip(ship) {
  if (ship.landing_pad_size) {
    return String(ship.landing_pad_size).toLowerCase() === "large";
  }
  const shipType = normalizedShipType(ship.ship_type);
  if (LARGE_PAD_SHIPS.has(shipType)) {
    return true;
  }
  if (NON_LARGE_PAD_SHIPS.has(shipType)) {
    return false;
  }
  return null;
}

function formattedJumpRange(ship) {
  const range = Number(ship.laden_jump_range_ly || ship.max_jump_range_ly || ship.jump_range_ly || 0);
  if (!Number.isFinite(range) || range <= 0) {
    return "";
  }
  return String(Math.round(range * 100) / 100);
}

function multiLegRouteByIndex(index) {
  return multiLegRoutes.find((route) => route.index === index) || multiLegRoutes[0] || null;
}

function cargoPills(items, className) {
  if (!items.length) {
    return `<span class="cargo-pill"><strong>None</strong></span>`;
  }
  return items.map((item) => `
    <span class="cargo-pill ${className}">
      <strong>${escapeHtml(item.name)}</strong>
      ${item.amount ? `<span>${escapeHtml(item.amount)}</span>` : ""}
    </span>
  `).join("");
}

function multiLegResultCard(route) {
  const isSelected = route.index === selectedMultiLegIndex;
  const rows = route.legs.map((leg) => `
    <tr>
      <td>${escapeHtml(leg.station)}</td>
      <td>${cargoPills(leg.buy, "buy")}</td>
      <td>${cargoPills(leg.sell, "sell")}</td>
      <td class="num">${escapeHtml(leg.profit)}</td>
    </tr>
  `).join("");
  return `
    <article class="result-card ${isSelected ? "selected" : ""}" data-multi-index="${route.index}">
      <div class="result-card-head">
        <div>
          <div class="result-card-title">${escapeHtml(route.name)}</div>
          <div class="result-card-sub">${escapeHtml(route.summary)}</div>
        </div>
        <button class="btn ghost" type="button">Select</button>
      </div>
      <div class="result-card-body">
        <table class="commodity-table">
          <thead><tr><th>Stop</th><th>Buy</th><th>Sell</th><th>Total Profit</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>
        <div class="profit-band">Cumulative Profit ${escapeHtml(route.cumulativeProfit)}</div>
        <div class="leg-next">${escapeHtml(route.nextTransit)}</div>
      </div>
    </article>
  `;
}

function updateRoutineContext() {
  const route = multiLegRouteByIndex(selectedMultiLegIndex);
  if (!route) {
    setText("routine-buying", "-");
    setText("routine-selling", "-");
    setText("routine-transit", "-");
    setText("routine-next-sale", "-");
    return;
  }
  const first = route.legs[0] || {};
  const second = route.legs[1] || first;
  setText("routine-buying", (first.buy || []).map((item) => item.name).join(", ") || "-");
  setText("routine-buying-sub", first.station || route.name);
  setText("routine-selling", (first.sell || []).map((item) => item.name).join(", ") || "-");
  setText("routine-selling-sub", first.station || "First stop");
  setText("routine-transit", second.station || "-");
  setText("routine-transit-sub", route.nextTransit || route.summary);
  setText("routine-next-sale", (second.sell || []).map((item) => item.name).join(", ") || "-");
  setText("routine-next-sale-sub", second.station || "Next stop");
}

function buildMultiLegPreviewRoute() {
  const origin = document.getElementById("multi-origin").value || hydratedCurrentSystem || "Current system";
  const capacity = document.getElementById("multi-capacity").value || WEB_DEFAULTS.cargoCapacity || "-";
  return {
    index: 1,
    name: `${origin} / 3-stop haul preview`,
    summary: `${document.getElementById("multi-max-hops").value || "5"} hops max · ${capacity} t capacity · multi-cargo ready`,
    cumulativeProfit: "UI estimate pending",
    nextTransit: "Then fly to the next profitable station after backend route calculation.",
    legs: [
      {
        station: origin,
        buy: [{ name: "Silver", amount: `${capacity} t` }, { name: "Bertrandite", amount: "optional" }],
        sell: [],
        profit: "pending"
      },
      {
        station: "Intermediate station",
        buy: [{ name: "Gold", amount: "split hold" }],
        sell: [{ name: "Silver", amount: `${capacity} t` }],
        profit: "pending"
      },
      {
        station: "Final station",
        buy: [],
        sell: [{ name: "Bertrandite", amount: "remaining" }, { name: "Gold", amount: "split hold" }],
        profit: "pending"
      }
    ]
  };
}

function multiLegPreviewParameters() {
  return {
    origin: document.getElementById("multi-origin").value,
    starting_capital: document.getElementById("multi-starting-capital").value,
    cargo_capacity: document.getElementById("multi-capacity").value,
    max_hop_distance_ly: document.getElementById("multi-hop-distance").value,
    max_hops: document.getElementById("multi-max-hops").value,
    max_station_distance_ls: document.getElementById("multi-station-distance").value,
    max_market_age: document.getElementById("multi-market-age").value,
    requires_large_pad: document.getElementById("multi-requires-large-pad").checked,
    allow_planetary: document.getElementById("multi-allow-planetary").checked,
    allow_player_owned: document.getElementById("multi-allow-player-owned").checked,
    allow_restricted_access: document.getElementById("multi-allow-restricted").checked,
    allow_prohibited: document.getElementById("multi-allow-prohibited").checked,
    avoid_loops: document.getElementById("multi-avoid-loops").checked,
    allow_permit_systems: document.getElementById("multi-allow-permit-systems").checked,
    selected_route: multiLegRouteByIndex(selectedMultiLegIndex)
  };
}

function updateParameterPreview() {
  document.getElementById("multi-command-preview").textContent =
    JSON.stringify(multiLegPreviewParameters(), null, 2);
}

function renderMultiLegResults() {
  const container = document.getElementById("multi-route-results");
  if (!multiLegRoutes.length) {
    container.innerHTML = `<div class="route-sub empty-route-message">Calculate to preview a multi-leg haul result.</div>`;
    setText("multi-result-count", "Calculate to preview multi-leg results");
    updateParameterPreview();
    updateRoutineContext();
    return;
  }
  container.innerHTML = multiLegRoutes.map(multiLegResultCard).join("");
  const selected = multiLegRouteByIndex(selectedMultiLegIndex);
  setText("multi-result-count", `${multiLegRoutes.length} UI preview route`);
  setText("multi-selected-title", selected ? selected.name : "Select a generated multi-leg route.");
  updateParameterPreview();
  updateRoutineContext();
}

function applyShipDefaults(ship) {
  if (ship.system) {
    hydratedCurrentSystem = ship.system;
    setInputValue("multi-origin", ship.station ? `${ship.system} / ${ship.station}` : ship.system);
    setText("summary-current", ship.system);
  }
  setText("summary-ship", ship.ship_type || "-");
  setText("summary-cargo", `${ship.cargo_count || 0} / ${ship.cargo_capacity || 0} t`);
  setText("summary-capital", formatCredits(ship.credits || 0));
  if (ship.credits) {
    WEB_DEFAULTS.startingCapital = String(ship.credits);
    setInputValue("multi-starting-capital", ship.credits);
  }
  if (ship.cargo_capacity) {
    WEB_DEFAULTS.cargoCapacity = String(ship.cargo_capacity);
    setInputValue("multi-capacity", ship.cargo_capacity);
  }
  const jumpRange = formattedJumpRange(ship);
  if (jumpRange) {
    WEB_DEFAULTS.maxHopDistanceLy = jumpRange;
    setInputValue("multi-hop-distance", jumpRange);
  }
  const requiresLargePad = requiresLargePadForShip(ship);
  if (requiresLargePad !== null) {
    WEB_DEFAULTS.requiresLargePad = requiresLargePad ? "true" : "false";
    document.getElementById("multi-requires-large-pad").checked = requiresLargePad;
  }
  updateParameterPreview();
}

function websocketUrl() {

  const params = new URLSearchParams({
    client_name: "web-multi-haul"
  });
  params.set(AUTH_QUERY_PARAMETER_NAME, accessToken);
  // On a hub, the node picked in the sidebar (nav.js).
  window.EDCRNode.addTo(params);
  return sessionUrl(params, window.location);
}

function isSocketReady() {
  return socket && socket.readyState === WebSocket.OPEN;
}

function sendCommand(messageType, payload) {
  return withInputGate(sendOnce, () => socket, messageType, payload);
}

function sendOnce(messageType, payload) {
  if (!isSocketReady()) {
    return Promise.reject(new Error("Websocket is not connected."));
  }
  const messageId = `web-multi-haul-${commandSequence++}`;
  const message = { message_type: messageType, message_id: messageId, payload };
  return new Promise((resolve, reject) => {
    const timeout = window.setTimeout(() => {
      pendingCommands.delete(messageId);
      reject(new Error("Timed out waiting for backend response."));
    }, 60000);
    pendingCommands.set(messageId, { resolve, reject, timeout });
    socket.send(JSON.stringify(message));
  });
}

function connectWebsocket() {
  if (!accessToken) {
    return;
  }
  socket = connection.connect(websocketUrl());
  socket.addEventListener("message", (event) => {
    const message = JSON.parse(event.data);
    if (message.message_type === "event.connection_ready") {
      clientRole = message.payload.client_role || "observer";
      setText("role-label", roleLabel(clientRole));
      return;
    }
    if (message.message_type === "control_room.hydrate") {
      const payload = message.payload || {};
      const serverStatus = payload.server_status || {};
      setText("status-runtime", serverStatus.runtime_platform || WEB_CONFIG.runtimePlatform || "-");
      setText("status-journal", serverStatus.journal_source_status || WEB_CONFIG.journalStatus || "-");
      setText("status-input-target", serverStatus.input_target_summary || WEB_CONFIG.inputTargetSummary || "-");
      setText("status-version", serverVersionLabel(serverStatus.server_version, serverStatus.server_commit));
      setText("target-label", serverStatus.input_target_summary || WEB_CONFIG.inputTargetSummary || "-");
      applyShipDefaults(payload.ship || {});
      setText("routine-status", payload.routine?.routine_active ? payload.routine.active_routine_name || "Running" : "Idle");
      return;
    }
    const pending = pendingCommands.get(message.correlation_message_id);
    if (!pending) {
      return;
    }
    window.clearTimeout(pending.timeout);
    pendingCommands.delete(message.correlation_message_id);
    if (message.message_type === "response.error") {
      pending.reject(commandError(message.payload));
    } else {
      pending.resolve(message.payload);
    }
  });
}

function syncRange(rangeId, inputId) {
  const range = document.getElementById(rangeId);
  const input = document.getElementById(inputId);
  range.addEventListener("input", () => {
    input.value = range.value;
    updateParameterPreview();
  });
  input.addEventListener("input", () => {
    range.value = input.value;
    updateParameterPreview();
  });
}

applyWebConfigLabels();
applyMultiDefaults();
document.getElementById("access-token").value = accessToken;
document.getElementById("save-token").addEventListener("click", () => {
  accessToken = document.getElementById("access-token").value.trim();
  if (accessToken) {
    window.localStorage.setItem(TOKEN_STORAGE_KEY, accessToken);
    connectWebsocket();
  } else {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
});
document.getElementById("multi-search-form").addEventListener("submit", (event) => {
  event.preventDefault();
  multiLegRoutes = [buildMultiLegPreviewRoute()];
  selectedMultiLegIndex = 1;
  renderMultiLegResults();
});
document.getElementById("multi-route-results").addEventListener("click", (event) => {
  const card = event.target.closest("[data-multi-index]");
  if (!card) {
    return;
  }
  selectedMultiLegIndex = Number(card.dataset.multiIndex);
  renderMultiLegResults();
});
document.getElementById("reset-multi-search").addEventListener("click", () => {
  applyMultiDefaults();
  renderMultiLegResults();
});
document.getElementById("start-multi-haul").addEventListener("click", async (event) => {
  const source = document.getElementById("multi-source").value.trim();
  if (!source) {
    setText("multi-start-status", "Paste route JSON before starting.");
    return;
  }
  const button = event.currentTarget;
  button.disabled = true;
  setText("multi-start-status", "Starting…");
  try {
    const response = await sendCommand("command.dispatch_multi_leg_haul", {
      params: { source },
      raw_command: "web multi_leg_haul start"
    });
    setText("multi-start-status", response.message_text);
  } catch (error) {
    setText("multi-start-status", error.message);
  } finally {
    button.disabled = false;
  }
});
document.querySelectorAll("#multi-search-form input, #multi-search-form select").forEach((input) => {
  input.addEventListener("input", updateParameterPreview);
  input.addEventListener("change", updateParameterPreview);
});
syncRange("multi-station-distance-range", "multi-station-distance");
renderMultiLegResults();
connectWebsocket();

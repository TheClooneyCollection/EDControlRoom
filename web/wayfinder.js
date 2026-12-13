import { createSessionConnection, sessionUrl } from "./lib/socket.js";
import { escapeHtml } from "./lib/dom.js";
import { planMissionStops } from "./lib/mission-planner.js";
import { missionExclusion, isPlanetaryMission } from "./lib/mission-eligibility.js";
import { executingStops, stopKey } from "./lib/mission-route-view.js";

const WEB_CONFIG = window.EDCR_WEB_CONFIG || {};
const TOKEN_KEY = "edcr.haul.accessToken";
const AUTH_PARAM = WEB_CONFIG.authQueryParameterName || "access_token";
const query = new URLSearchParams(window.location.search);
let token = query.get(AUTH_PARAM) || query.get("access_token") || WEB_CONFIG.defaultAccessToken || "";
try { token = query.get(AUTH_PARAM) || query.get("access_token") || window.localStorage.getItem(TOKEN_KEY) || WEB_CONFIG.defaultAccessToken || ""; } catch (error) { /* Private window. */ }
const field = (id) => document.getElementById(id);
const text = (id, value) => { field(id).textContent = value; };
let refreshTask = null;
let resuming = false;
const connection = createSessionConnection({
  openSocket: url => new WebSocket(url),
  schedule: (callback, delay) => window.setTimeout(callback, delay),
  cancel: timer => window.clearTimeout(timer),
});
let socket = null;

let activeMissions = [];
let shipEstimate = null;
let routeEstimate = { origin: null, origin_station: null, coordinates: {}, station_distances_ls: {} };
let routePlan = {distance: null, jumps: null, missing: [], exact: false};
let cargoTonnes = null;
let cargoRefreshTimer = null;
let currentRoutine = { routine_active: false, active_routine_name: null, haul_paused: false, haul_pause_requested: false };
let commandSequence = 1;


function missionStops() {
  const seen = new Map();
  for (const mission of activeMissions) {
    if (missionExclusion(mission)) continue;
    const system = String(mission.destination_system || "").trim();
    const station = String(mission.destination_station || mission.destination_settlement || "").trim();
    if (!system) continue;
    const key = `${system.toLocaleLowerCase()}\u0000${station.toLocaleLowerCase()}`;
    if (!seen.has(key)) seen.set(key, { system, station, missions: [], manual_landing: false });
    const stop = seen.get(key);
    stop.missions.push(mission);
    if (isPlanetaryMission(mission)) stop.manual_landing = true;
  }
  routePlan = planMissionStops([...seen.values()], routeEstimate,
    Number(shipEstimate?.laden_jump_range_ly), field("route-mode").value || "fastest");
  return routePlan.stops;
}

function renderRoute() {
  field("route-exclusions").innerHTML = activeMissions.filter(missionExclusion).map(mission =>
    `<li>${escapeHtml(mission.name || String(mission.mission_id))} — ${escapeHtml(missionExclusion(mission))}</li>`).join("");
  field("route-excluded").hidden = !activeMissions.some(missionExclusion);
  const planned = missionStops();
  const active = currentRoutine.routine_active && currentRoutine.active_routine_name === "mission_route";
  const landedPreview = active && currentRoutine.haul_paused && currentRoutine.mission_route_at_stop;
  const stops = active && !landedPreview ? executingStops(currentRoutine.mission_route_stops || [], planned,
    routeEstimate, Number(shipEstimate?.laden_jump_range_ly)) : planned;
  const included = new Set(stops.map(stopKey));
  const pendingStops = active && !landedPreview ? planned.filter(stop => !included.has(stopKey(stop))) : [];
  const pending = pendingStops.length;
  const list = field("route-stops");
  list.innerHTML = [...stops, ...pendingStops].map((stop, index) => `<li class="route-stop">
    <span class="route-stop-number">${index < stops.length ? index + 1 : "+"}</span>
    <div>
      <div><span class="route-stop-title">${escapeHtml(stop.system)}</span> <span class="route-stop-sub">${index < stops.length ? `- ${stop.missions.length} mission${stop.missions.length === 1 ? "" : "s"} - <span title="Distance from the previous stop, or your current system for the first stop">${stop.estimated_leg_ly != null ? `${stop.estimated_leg_ly} Ly away` : "Distance unknown"}</span> - <span title="Estimated minimum jumps using the current cargo-adjusted range">${stop.estimated_jumps != null ? `${stop.estimated_jumps} jump${stop.estimated_jumps === 1 ? "" : "s"}` : "Jumps unknown"}</span>` : "- Pending replan after landing"}</span></div>
      <ul class="route-missions">${stop.missions.map((mission) => {
        const destination = mission.destination_station || mission.destination_settlement || mission.destination_body || "Destination unknown";
        const key = `${stop.system.toLowerCase()}\u0000${destination.toLowerCase()}`;
        const distance = routeEstimate.station_distances_ls?.[key];
        const distanceLabel = Number.isFinite(distance)
          ? `${distance.toLocaleString(undefined, { maximumFractionDigits: 2 })} ls from host star`
          : "Distance from host star unknown";
        return `<li>${escapeHtml(mission.name || "Mission")} - ${escapeHtml(destination)} - <span class="route-stop-sub">${distanceLabel}</span> - ${escapeHtml(mission.mission_type || "Mission")}</li>`;
      }).join("")}${!stop.missions.length ? '<li>No matching active missions; destination remains in the running route until replanned at landing.</li>' : ''}</ul>
    </div>
    ${stop.manual_landing ? '<span class="route-manual-status">Manual land</span>' : ""}
  </li>`).join("");
  if (!stops.length && !pending) {
    list.innerHTML = '<li class="field-hint">No active mission destinations with a known system.</li>';
  }
  const modeLabel = field("route-mode").value === "economical" ? "Fuel economy (shortest distance estimate)" : "Fastest (fewest estimated jumps, then distance)";
  const planSummary = routePlan.distance != null
    ? `${modeLabel} · ${routePlan.distance} Ly${routePlan.jumps != null ? ` · ≥${routePlan.jumps} jumps` : " · laden range unavailable; using distance"} · ${routePlan.exact ? "complete route comparison" : "approximate route search"}`
    : `Using mission expiry order; coordinates unavailable for ${routePlan.missing.join(", ")}`;
  const status = currentRoutine.active_routine_name === "mission_route"
    ? (currentRoutine.haul_stop_requested ? "Route will stop at the current destination." : currentRoutine.haul_paused ? (currentRoutine.mission_route_at_stop ? `At destination. Previewing the recalculated remaining route with current missions. Resume refreshes once more and applies it before departure. ${planSummary}.` : "Automation paused in flight. Resume continues to the current destination; either Stop cancels without resuming inputs.") : currentRoutine.haul_pause_requested ? "Pausing automation…" : "Showing the executing route. Manual landing/alignment may be needed at marked stops.")
    : `${stops.length} unique destination stop${stops.length === 1 ? "" : "s"} · ${planSummary}. Jump counts are lower bounds; station approaches add time.`;
  text("route-status", status + (pending ? ` ${pending} additional destination${pending === 1 ? '' : 's'} will be included when you resume after landing.` : ""));
  field("route-mode").disabled = active;
  const operator = window.missionClientRole === "active_operator";
  field("route-start").disabled = active || !stops.length || !operator;
  field("route-pause").disabled = !active || !operator || currentRoutine.haul_pause_requested || currentRoutine.haul_paused;
  field("route-resume").disabled = resuming || !active || !operator || (!currentRoutine.haul_pause_requested && !currentRoutine.haul_paused);
  field("route-stop").disabled = !active || !operator || currentRoutine.haul_stop_requested;
  field("route-stop").textContent = "Stop after landing";
  field("route-hard-stop").disabled = !active || !operator;
}

function renderCargoManifest(ship) {
  const inventory = Array.isArray(ship?.cargo_inventory) ? ship.cargo_inventory : [];
  const items = inventory.filter((item) => item && typeof item === "object").map((item) => ({
    name: String(item.Name_Localised || item.Name || "Unknown cargo"),
    count: Number(item.Count),
  })).filter((item) => Number.isFinite(item.count) && item.count > 0);
  cargoTonnes = items.reduce((total, item) => total + item.count, 0);
  text("cargo-weight", `${cargoTonnes.toLocaleString()} t`);
  const capacity = Number(ship?.cargo_capacity);
  text("cargo-capacity", Number.isFinite(capacity) && capacity > 0 ? `${capacity.toLocaleString()} t` : "—");
  const ladenRange = ship?.laden_jump_range_ly;
  text("cargo-range", Number.isFinite(ladenRange) && ladenRange > 0 ? `${ladenRange} Ly` : "—");
  const list = field("cargo-items");
  list.innerHTML = items.length
    ? items.map((item) => `<li><span class="summary-label">${escapeHtml(item.name)}</span><span class="summary-value mono">Qty: ${item.count.toLocaleString()} t</span></li>`).join("")
    : '<li class="cargo-manifest-empty">No cargo items in the hold.</li>';
  if (cargoRefreshTimer !== null) window.clearTimeout(cargoRefreshTimer);
  cargoRefreshTimer = window.setTimeout(() => { cargoRefreshTimer = null; refresh(); }, 250);
}

function sendCommand(messageType, payload) {
  if (!socket || socket.readyState !== WebSocket.OPEN) return Promise.reject(new Error("Operator connection is not ready."));
  const messageId = `web-missions-${commandSequence++}`;
  return new Promise((resolve, reject) => {
    const timeout = window.setTimeout(() => { pendingCommands.delete(messageId); reject(new Error("Timed out waiting for backend response.")); }, 60000);
    pendingCommands.set(messageId, { resolve, reject, timeout });
    socket.send(JSON.stringify({ message_type: messageType, message_id: messageId, payload }));
  });
}
const pendingCommands = new Map();

function refresh() {
  if (!refreshTask) refreshTask = loadMissionData().finally(() => { refreshTask = null; });
  return refreshTask;
}

async function refreshNow() {
  if (refreshTask) await refreshTask;
  return refresh();
}

async function loadMissionData() {
  const params = new URLSearchParams();
  params.set("resolve_coordinates", "1");
  window.EDCRNode.addTo(params);
  if (token) params.set(AUTH_PARAM, token);
  if (cargoTonnes !== null) params.set("cargo_tonnes", String(cargoTonnes));
  try {
    const response = await fetch(`/api/transport-missions?${params}`, { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const payload = await response.json();
    const missions = payload.missions || [];
    shipEstimate = payload.ship_estimate || null;
    routeEstimate = payload.route_estimate || { origin: null, origin_station: null, coordinates: {}, station_distances_ls: {} };
    text("cargo-current-range", shipEstimate?.laden_jump_range_ly == null ? "—" : `${shipEstimate.laden_jump_range_ly} Ly`);
    activeMissions = missions.filter((mission) => String(mission.status || "").startsWith("Active"));
    renderRoute();
    return true;
  } catch (error) {
    text("route-status", `Mission data unavailable: ${error.message}.`);
    return false;
  }
}

function connect() {
  connection.cancelRetry();
  if (socket) { const previous = socket; socket = null; previous.close(); }
  if (!token) return;
  const params = new URLSearchParams({ client_name: "web-missions" });
  params.set(AUTH_PARAM, token);
  window.EDCRNode.addTo(params);
  const ws = connection.connect(sessionUrl(params, window.location));
  socket = ws;
  ws.addEventListener("message", (event) => {
    if (socket !== ws) return;
    const message = JSON.parse(event.data);
    const payload = message.payload || {};
    const pending = pendingCommands.get(message.correlation_message_id);
    if (pending) {
      window.clearTimeout(pending.timeout);
      pendingCommands.delete(message.correlation_message_id);
      if (message.message_type === "response.error") pending.reject(new Error(payload.error_message || "Backend command failed."));
      else pending.resolve(payload);
    }
    if (message.message_type === "control_room.hydrate") {
      const status = payload.server_status || {};
      text("target-label", status.input_target_summary || WEB_CONFIG.inputTargetSummary || "-");
      renderCargoManifest(payload.ship || {});
      currentRoutine = payload.routine || currentRoutine;
      renderRoute();
    }
    if (message.message_type === "routine.updated") {
      currentRoutine = payload;
      renderRoute();
    }
    if (message.message_type === "event.connection_ready") { text("role-label", String(payload.client_role || "observer").replace(/_/g, " ")); window.missionClientRole = payload.client_role || "observer"; renderRoute(); }
  });
  ws.addEventListener("close", () => {
    if (socket !== ws) return;
    text("role-label", "disconnected");
    connection.retry(connect, 3000);
  });
}

field("access-token").value = token;
field("save-token").addEventListener("click", () => {
  token = field("access-token").value.trim();
  try { window.localStorage.setItem(TOKEN_KEY, token); } catch (error) { /* This tab still works. */ }
  connect();
  refreshNow();
});
field("refresh").addEventListener("click", refreshNow);
field("route-mode").value = "fastest";
field("route-mode").addEventListener("change", renderRoute);
field("route-start").addEventListener("click", async () => {
  const stops = missionStops().map((stop) => ({ system: stop.system, station: stop.station, manual_landing: stop.manual_landing }));
  if (window.missionClientRole !== "active_operator") { text("route-status", "Connect as active operator to start this route."); return; }
  try { await sendCommand("command.dispatch_mission_route", { stops, raw_command: `web mission route (${stops.length} stops)` }); }
  catch (error) { text("route-status", `Route could not start: ${error.message}`); }
});
field("route-pause").addEventListener("click", () => sendCommand("command.submit_input", { raw_input: "pause", skip_delay: true }).catch((error) => text("route-status", error.message)));
field("route-resume").addEventListener("click", async () => {
  if (resuming) return;
  resuming = true;
  renderRoute();
  try {
    if (currentRoutine.mission_route_at_stop) {
      if (!await refreshNow()) throw new Error("Could not refresh missions; the route remains paused.");
      const stops = missionStops().map(({system, station, manual_landing}) => ({system, station, manual_landing}));
      if (routePlan.missing.length) throw new Error(`Waiting for coordinates: ${routePlan.missing.join(", ")}. Refresh and Resume when available; route remains paused.`);
      await sendCommand("command.dispatch_mission_route", {stops, skip_delay: true, raw_command: "web replan and resume mission route"});
    } else {
      await sendCommand("command.submit_input", {raw_input: "resume", skip_delay: true});
    }
  } catch (error) { text("route-status", error.message); }
  finally { resuming = false; field("route-resume").disabled = !currentRoutine.haul_paused; }
});
field("route-stop").addEventListener("click", () => sendCommand("command.cancel_active_routine", { mode: "after_run" }).catch((error) => text("route-status", error.message)));
field("route-hard-stop").addEventListener("click", () => sendCommand("command.cancel_active_routine", { mode: "now" }).catch((error) => text("route-status", error.message)));
text("host-label", WEB_CONFIG.hostLabel || window.location.host || "-");
text("target-label", WEB_CONFIG.inputTargetSummary || "-");
text("role-label", WEB_CONFIG.sessionRole || "observer");
text("status-runtime", WEB_CONFIG.runtimePlatform || "-");
text("status-journal", WEB_CONFIG.journalStatus || "-");
text("status-input-target", WEB_CONFIG.inputTargetSummary || "-");
text("status-version", WEB_CONFIG.serverVersion ? `${WEB_CONFIG.serverVersion}${WEB_CONFIG.serverCommit ? ` (${WEB_CONFIG.serverCommit})` : ""}` : "-");
connect();
refresh();
window.setInterval(refresh, 30000);

import { commandError, withInputGate } from "./lib/input-gate.js";
import { createSessionConnection, sessionUrl } from "./lib/socket.js";
import { escapeHtml } from "./lib/dom.js";
import {sourceMissions, legTrade} from "./lib/mission-sourcing.js";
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
let refreshController = null;
let resuming = false;
const connection = createSessionConnection({
  openSocket: url => new WebSocket(url),
  schedule: (callback, delay) => window.setTimeout(callback, delay),
  cancel: timer => window.clearTimeout(timer),
});
let socket = null;

let cargoTonnes = null;
let shipState = {};
let shipKey = null;
let revision = 0;
let preview = {
  activeMissions: [], shipEstimate: null, routeEstimate: {coordinates: {}},
  routePlan: {stops: [], distance: null, missing: []}, mode: "fastest",
  shopping: {actions: [], notes: [], tradeSpace: 0}, markets: {}, revision: -1,
};
async function lookupCommodity(context,signal,carriers,commodity,system,radius,name) {
  signal.throwIfAborted();
  const params = new URLSearchParams();
  for (const key of ["node", AUTH_PARAM]) if (context.has(key)) params.set(key,context.get(key));
  for (const [key,value] of Object.entries({commodity, system, radius_ly:String(radius), min_supply:"1", nearest:"1", carriers:carriers?"1":"0", commodity_name:name})) params.set(key,value);
  const response=await fetch("/api/cheapest-markets?"+params,{cache:"no-store",signal});
  if (!response.ok) throw new Error("Market lookup failed");
  return response.json();
}
let cargoRefreshTimer = null;
let currentRoutine = { routine_active: false, active_routine_name: null, haul_paused: false, haul_pause_requested: false };
let commandSequence = 1;


function buildPlan(rows, routeEstimate, shipEstimate, mode, returns = []) {
  const seen = new Map();
  for (const mission of rows) {
    if (missionExclusion(mission)) continue;
    const system = String(mission.destination_system || "").trim();
    const station = String(mission.destination_station || mission.destination_settlement || "").trim();
    if (!system) continue;
    const key = `${system.toLowerCase()}\u0000${station.toLowerCase()}`;
    if (!seen.has(key)) seen.set(key, { system, station, missions: [], manual_landing: false });
    const stop = seen.get(key);
    stop.missions.push(mission);
    if (isPlanetaryMission(mission)) stop.manual_landing = true;
  }
  const routePlan = planMissionStops([...seen.values()], routeEstimate,
    Number(shipEstimate?.laden_jump_range_ly), mode);
  if (returns.length) {
    const stops = routePlan.stops;
    for (const {mission,home,pickupIds} of returns) {
      const lastPickup = stops.reduce((last,s,i)=>pickupIds.includes(stopKey(s)) ? i : last,-1);
      let visit = stops.find((s,i)=>i>lastPickup && stopKey(s)===stopKey(home));
      const handIn = {...mission,name:"Return "+mission.commodity+" · "+mission.name,destination_system:home.system,destination_station:home.station};
      if (!visit) {
        visit = {...home,missions:[],manual_landing:false};
        const point = s => routeEstimate.coordinates?.[s?.system?.toLowerCase()];
        const dist = (a,b) => Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z);
        const homePoint = point(home);
        let best = Infinity, insert = stops.length;
        for (let i=lastPickup+1; homePoint && i<=stops.length; i++) {
          const before = point(i ? stops[i-1] : {system:routeEstimate.origin});
          const after = point(stops[i]);
          if (!before || (i<stops.length && !after)) continue;
          const extra = dist(before,homePoint) + (after ? dist(homePoint,after)-dist(before,after) : 0);
          if (extra<best) { best=extra; insert=i; }
        }
        stops.splice(insert,0,visit);
      }
      visit.missions.push(handIn);
    }
    let previous = routeEstimate.coordinates?.[routeEstimate.origin?.toLowerCase()];
    let total = 0, jumps = 0;
    for (const stop of stops) {
      const point = routeEstimate.coordinates?.[stop.system.toLowerCase()];
      if (!point && !routePlan.missing.includes(stop.system)) routePlan.missing.push(stop.system);
      const ly = point && previous ? Math.hypot(point.x-previous.x,point.y-previous.y,point.z-previous.z) : null;
      stop.estimated_leg_ly = ly===null ? null : Number(ly.toFixed(2));
      stop.estimated_jumps = ly!==null && shipEstimate?.laden_jump_range_ly>0 ? Math.ceil(ly/shipEstimate.laden_jump_range_ly) : null;
      total+=ly || 0; jumps+=stop.estimated_jumps || 0; previous=point;
    }
    routePlan.distance=routePlan.missing.length ? null : Number(total.toFixed(2));
    routePlan.jumps=routePlan.missing.length || !shipEstimate?.laden_jump_range_ly ? null : jumps;
    routePlan.exact=false;
  }
  return routePlan;
}

function renderRoute() {
  const {activeMissions, routeEstimate, shipEstimate, routePlan, shopping, markets, mode} = preview;
  const excluded = activeMissions.filter(m=>m.mission_type !== "Sourcing" && missionExclusion(m));
  text("shopping",shopping.notes.join(" · "));
  field("route-exclusions").innerHTML = excluded.map(mission =>
    `<li>${escapeHtml(mission.name || String(mission.mission_id))} — ${escapeHtml(missionExclusion(mission))}</li>`).join("");
  field("route-excluded").hidden = !excluded.length;
  const planned = routePlan.stops;
  const active = currentRoutine.routine_active && currentRoutine.active_routine_name === "mission_route";
  const landedPreview = active && currentRoutine.haul_paused && currentRoutine.mission_route_at_stop;
  const stops = active && !landedPreview ? executingStops(currentRoutine.mission_route_stops || [], planned,
    routeEstimate, Number(shipEstimate?.laden_jump_range_ly)) : planned;
  const trade = legTrade(markets,{system:routeEstimate.origin || "",station:routeEstimate.origin_station || ""},stops[0],shopping.tradeSpace,shopping.credits,shopping.reservedStock);
  const dockedTrade = (!shipState.status || shipState.status === "in_station") ? trade : "";
  text("leg-trade",dockedTrade); field("leg-trade").hidden = !dockedTrade;
  text("trade-status", dockedTrade ? "" : "No qualifying trade: check destination market coverage, cargo capacity and credits.");
  const included = new Set(stops.map(stopKey));
  const pendingStops = active && !landedPreview ? planned.filter(stop => !included.has(stopKey(stop))) : [];
  const pending = pendingStops.length;
  const list = field("route-stops");
  list.innerHTML = [...stops, ...pendingStops].map((stop, index) => `<li class="route-stop">
    <span class="route-stop-number">${index < stops.length ? index + 1 : "+"}</span>
    <div>
      <div><span class="route-stop-title">${escapeHtml(stop.system)}${routeEstimate.neutron_systems?.includes(stop.system.toLowerCase()) ? " (Neutron Star)" : ""}</span> <span class="route-stop-sub">${index < stops.length ? `- ${stop.missions.length} mission${stop.missions.length === 1 ? "" : "s"} - <span title="Distance from the previous stop, or your current system for the first stop">${stop.estimated_leg_ly != null ? `${stop.estimated_leg_ly} Ly away` : "Distance unknown"}</span> - <span title="Estimated minimum jumps using the current cargo-adjusted range">${stop.estimated_jumps != null ? `${stop.estimated_jumps} jump${stop.estimated_jumps === 1 ? "" : "s"}` : "Jumps unknown"}</span>` : "- Pending replan after landing"}</span></div>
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
  const modeLabel = mode === "economical" ? "Fuel economy (shortest distance estimate)" : "Fastest (fewest estimated jumps, then distance)";
  const planSummary = routePlan.distance != null
    ? `${modeLabel} · ${routePlan.distance} Ly${routePlan.jumps != null ? ` · ≥${routePlan.jumps} jumps` : " · laden range unavailable; using distance"} · ${routePlan.exact ? "complete route comparison" : "approximate route search"}`
    : `Using mission expiry order; coordinates unavailable for ${routePlan.missing.join(", ")}`;
  const status = currentRoutine.active_routine_name === "mission_route"
    ? (currentRoutine.haul_stop_requested ? "Route will stop at the current destination." : currentRoutine.haul_paused ? (currentRoutine.mission_route_at_stop ? `At destination. Previewing the recalculated remaining route with current missions. Resume refreshes once more and applies it before departure. ${planSummary}.` : "Automation paused in flight. Resume continues to the current destination; either Stop cancels without resuming inputs.") : currentRoutine.haul_pause_requested ? "Pausing automation…" : "Showing the executing route. Manual landing/alignment may be needed at marked stops.")
    : `${stops.length} unique destination stop${stops.length === 1 ? "" : "s"} · ${planSummary}. Jump counts are lower bounds; station approaches add time.`;
  text("route-status", status + (pending ? ` ${pending} additional destination${pending === 1 ? '' : 's'} will be included when you resume after landing.` : ""));
  field("route-mode").disabled = active;
  const operator = window.missionClientRole === "active_operator";
  field("route-start").disabled = preview.revision !== revision || active || !stops.length || !operator;
  field("route-pause").disabled = !active || !operator || currentRoutine.haul_pause_requested || currentRoutine.haul_paused;
  field("route-resume").disabled = resuming || !active || !operator || (!currentRoutine.haul_pause_requested && !currentRoutine.haul_paused);
  field("route-stop").disabled = !active || !operator || currentRoutine.haul_stop_requested;
  field("route-stop").textContent = "Stop after landing";
  field("route-hard-stop").disabled = !active || !operator;
}

function renderCargoManifest(ship) {
  shipState = ship;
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
  const key = JSON.stringify([ship.commander, ship.ship_id, ship.system, ship.station, ship.status,
    ship.cargo_capacity, ship.cargo_count, ship.cargo_inventory, ship.credits, ladenRange]);
  if (key === shipKey) return;
  shipKey = key;
  revision++;
  if (cargoRefreshTimer !== null) window.clearTimeout(cargoRefreshTimer);
  cargoRefreshTimer = window.setTimeout(() => { cargoRefreshTimer = null; return refreshNow(); }, 250);
}

function sendCommand(messageType, payload) {
  return withInputGate(sendOnce, () => socket, messageType, payload);
}

function sendOnce(messageType, payload) {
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
  window.clearTimeout(cargoRefreshTimer);
  cargoRefreshTimer = null;
  revision++;
  renderRoute();
  refreshController?.abort();
  if (refreshTask) await refreshTask;
  return refresh();
}

async function refreshForResume() {
  for (let attempt = 0; attempt < 3; attempt++) {
    const task = refreshNow();
    const requestedRevision = revision;
    if (await task && preview.revision === revision) return true;
    if (requestedRevision === revision) return false;
  }
  return false;
}

function replanPreview() {
  const mode = field("route-mode").value;
  const {activeMissions, shopping, routeEstimate, shipEstimate} = preview;
  preview = {...preview, mode, routePlan: buildPlan([...activeMissions, ...shopping.actions],
    routeEstimate, shipEstimate, mode, shopping.returns)};
  renderRoute();
}

async function loadMissionData() {
  const controller = new AbortController();
  refreshController = controller;
  const {signal} = controller;
  const params = new URLSearchParams();
  const requestRevision = revision;
  const ship = shipState;
  const mode = field("route-mode").value;
  const carriers = field("source-carriers").value === "1";
  params.set("sourcing","1");
  params.set("resolve_coordinates", "1");
  window.EDCRNode.addTo(params);
  if (token) params.set(AUTH_PARAM, token);
  if (cargoTonnes !== null) params.set("cargo_tonnes", String(cargoTonnes));
  try {
    const response = await fetch(`/api/transport-missions?${params}`, { cache: "no-store", signal });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const payload = await response.json();
    const missions = payload.missions || [];
    if (requestRevision !== revision) return false;
    const shipEstimate = payload.ship_estimate || null;
    const routeEstimate = payload.route_estimate || {coordinates: {}, station_distances_ls: {}};
    const activeMissions = missions.filter(m => String(m.status || "").startsWith("Active"));
    const markets = payload.markets || {};
    const ordered = buildPlan(activeMissions, routeEstimate, shipEstimate, mode).stops;
    const shopping = await sourceMissions({
      missions: activeMissions, estimate: routeEstimate, markets, ship, carriers,
      lookup: (commodity, system, radius, name) => lookupCommodity(params, signal, carriers, commodity, system, radius, name),
      pad: shipEstimate?.required_pad || "L", ordered,
    });
    if (requestRevision !== revision) return false;
    const routePlan = buildPlan([...activeMissions, ...shopping.actions], routeEstimate,
      shipEstimate, mode, shopping.returns);
    const underway = currentRoutine.active_routine_name === "mission_route" && !currentRoutine.mission_route_at_stop;
    const next = underway ? currentRoutine.mission_route_stops?.[0] : routePlan.stops[0];
    if (next?.station && shopping.tradeSpace > 0 && !markets[stopKey(next)] && routeEstimate.origin_station) {
      params.set("market_system",next.system);
      params.set("market_station",next.station);
      try {
        const prices = await fetch("/api/transport-missions?"+params,{cache:"no-store",signal});
        if (prices.ok) Object.assign(markets,(await prices.json()).markets);
      } catch { /* Optional trade needs both markets. */ }
      if (requestRevision !== revision) return false;
    }
    preview = {activeMissions, shipEstimate, routeEstimate, routePlan, shopping, markets, mode, revision};
    text("cargo-current-range", shipEstimate?.laden_jump_range_ly == null ? "\u2014" : `${shipEstimate.laden_jump_range_ly} Ly`);
    replanPreview();
    return true;
  } catch (error) {
    if (requestRevision !== revision) return false;
    text("route-status", `Mission data unavailable: ${error.message}.`);
    return false;
  } finally {
    if (refreshController === controller) refreshController = null;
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
      if (message.message_type === "response.error") pending.reject(commandError(payload));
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
field("source-carriers").addEventListener("change",refreshNow);
field("refresh").addEventListener("click", refreshNow);
field("route-mode").value = "fastest";
field("route-mode").addEventListener("change", replanPreview);
field("route-start").addEventListener("click", async () => {
  if (preview.revision !== revision) { text("route-status", "Waiting for an updated route. Refresh before starting."); return; }
  const stops = preview.routePlan.stops.map((stop) => ({ system: stop.system, station: stop.station, manual_landing: stop.manual_landing }));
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
      if (!await refreshForResume()) throw new Error("Could not refresh missions; the route remains paused.");
      const stops = preview.routePlan.stops.map(({system, station, manual_landing}) => ({system, station, manual_landing}));
      const {routePlan} = preview;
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


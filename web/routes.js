const WEB_CONFIG = window.EDCR_WEB_CONFIG || {};
const TOKEN_STORAGE_KEY = "edcr.haul.accessToken";
const AUTH_QUERY_PARAMETER_NAME = WEB_CONFIG.authQueryParameterName || "access_token";
const SERVER_DEFAULT_ACCESS_TOKEN = WEB_CONFIG.defaultAccessToken || "";
const queryParams = new URLSearchParams(window.location.search);
const queryAccessToken = queryParams.get(AUTH_QUERY_PARAMETER_NAME) || queryParams.get("access_token") || "";
const cachedAccessToken = window.localStorage.getItem(TOKEN_STORAGE_KEY) || "";
let accessToken = queryAccessToken || cachedAccessToken || SERVER_DEFAULT_ACCESS_TOKEN;
let view = "near";
// Either a jump count (measured with the laden jump range) or a flat light-year range.
let range = { jumps: 4 };
let searchRequest = 0;
let searchTimer = null;
let shownRoutes = [];
let defaultRangeLabel = "";
let lastListener = null;
let lastSnapshotFetch = null;
let eddnOffLogged = false;
const EDDN_LOG_LIMIT = 60;

const FIELD_PARAMS = [
  ["route-system", "system"],
  ["route-laden", "laden_jump_range_ly"],
  ["route-capacity", "capacity"],
  ["route-min-supply", "min_supply"],
  ["route-station-ls", "max_station_distance_ls"],
  ["route-age", "max_age_hours"]
];
// Filters with a tick box; unticked sends `any`, which turns the filter off instead of using the haul_search value.
const FILTER_TOGGLES = ["route-min-supply", "route-station-ls", "route-age"];
const FILTER_TOGGLE_STORAGE_PREFIX = "edcr.routes.filter.";

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    "\"": "&quot;",
    "'": "&#39;"
  }[char]));
}

function setText(id, value) {
  const element = document.getElementById(id);
  if (element) {
    element.textContent = value;
  }
}

function serverVersionLabel(version, commit) {
  if (!version) {
    return "-";
  }
  return commit ? `${version} (${commit})` : version;
}

function applyWebConfigLabels() {
  setText("host-label", WEB_CONFIG.hostLabel || window.location.host || "-");
  setText("status-runtime", WEB_CONFIG.runtimePlatform || "-");
  setText("status-journal", WEB_CONFIG.journalStatus || "-");
  setText("status-input-target", WEB_CONFIG.inputTargetSummary || "-");
  setText("status-version", serverVersionLabel(WEB_CONFIG.serverVersion, WEB_CONFIG.serverCommit));
}

function millions(value) {
  return `${(Number(value || 0) / 1e6).toFixed(1)}M`;
}

function count(value) {
  return Number(value || 0).toLocaleString();
}

function duration(seconds) {
  const minutes = Math.floor(seconds / 60);
  return `${minutes}:${String(Math.round(seconds % 60)).padStart(2, "0")}`;
}

function ageLabel(seconds) {
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} min`;
  const hours = Math.round(minutes / 60);
  return hours < 48 ? `${hours} h` : `${Math.round(hours / 24)} d`;
}

async function fetchJson(path, params = {}) {
  const url = new URL(path, window.location.origin);
  Object.entries(params).forEach(([key, value]) => url.searchParams.set(key, value));
  if (accessToken) url.searchParams.set(AUTH_QUERY_PARAMETER_NAME, accessToken);
  // On a hub, read the node picked in the sidebar (nav.js); hub-owned reads ignore it.
  window.EDCRNode.addTo(url.searchParams);
  const response = await fetch(url, { method: "GET" });
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.detail || `HTTP ${response.status}`);
  return payload;
}

function clockTime(seconds) {
  return new Date(seconds * 1000).toLocaleTimeString([], { hour12: false });
}

function appendLog(text) {
  const log = document.getElementById("activity-list");
  if (log.dataset.started !== "yes") {
    log.innerHTML = "";
    log.dataset.started = "yes";
  }
  const item = document.createElement("div");
  item.className = "activity-row";
  item.innerHTML = `<div class="activity-time mono">${escapeHtml(clockTime(Date.now() / 1000))}</div>` +
    `<div class="activity-text">${escapeHtml(text)}</div>`;
  log.prepend(item);
  while (log.children.length > EDDN_LOG_LIMIT) log.lastElementChild.remove();
}

// One line per check: what arrived since the last check, then the database totals.
function statusLogLine(listener, store) {
  const state = listener.connected ? "connected" : "disconnected";
  const delta = (key) => listener[key] - (lastListener ? lastListener[key] : listener[key]);
  const since = lastListener
    ? `+${count(delta("messages"))} msgs, +${count(delta("markets"))} market updates`
    : `${count(listener.messages)} msgs, ${count(listener.markets)} market updates`;
  const errors = lastListener && delta("errors") > 0 ? `, +${count(delta("errors"))} errors` : "";
  const reconnect = lastListener && delta("reconnects") > 0 ? ", reconnected" : "";
  const newest = store.newest_market_at == null ? "-" : clockTime(store.newest_market_at);
  return `${state}: ${since}${errors}${reconnect} | db ${count(store.markets)} markets, ` +
    `${count(store.prices)} prices, ${count(store.systems)} systems, newest ${newest}`;
}

function applyEddnStatus(status) {
  const snapshot = status.snapshot;
  const hasSnapshot = snapshot && snapshot.mode !== "off";
  const snapshotAge = hasSnapshot && snapshot.newest_market_at
    ? `${ageLabel(Math.max(0, Date.now() / 1000 - Date.parse(snapshot.newest_market_at) / 1000))} old`
    : "awaiting data";
  if (hasSnapshot && snapshot.last_fetch_at != null && snapshot.last_fetch_at !== lastSnapshotFetch) {
    appendLog(`Market snapshot: ${snapshot.file}, data ${snapshotAge}, ${count(snapshot.markets_imported)} markets and ${count(snapshot.prices_imported)} prices imported`);
    lastSnapshotFetch = snapshot.last_fetch_at;
  }
  if (!status.listener && (hasSnapshot || status.store.markets > 0)) {
    setText("eddn-label", `snapshot only, ${count(status.store.markets)} markets${hasSnapshot ? `, ${snapshotAge}` : ""}${status.hub ? ` (hub ${status.hub})` : ""}`);
    lastListener = null;
    return;
  }
  if (!status.listener) {
    setText("eddn-label", status.hub ? `off on hub ${status.hub}` : "off");
    if (!eddnOffLogged) appendLog(status.hub
      ? `EDDN is off on hub ${status.hub}; enable it on the hub.`
      : "EDDN is off; use Enable EDDN above the search area.");
    eddnOffLogged = true;
    return;
  }
  eddnOffLogged = false;
  const state = status.listener.connected ? "live" : "disconnected";
  setText("eddn-label", `${state}, ${count(status.store.markets)} markets${status.hub ? ` (hub ${status.hub})` : ""}${hasSnapshot ? `, snapshot ${snapshotAge}` : ""}`);
  appendLog(statusLogLine(status.listener, status.store));
  lastListener = status.listener;
}

window.addEventListener("edcr:eddn-status", (event) => applyEddnStatus(event.detail));
const eddnStatus = window.EDCREddnStatus.create({ accessToken: () => accessToken });
async function refreshStatus() {
  try {
    await eddnStatus.refresh();
  } catch (error) {
    setText("eddn-label", "unavailable");
    appendLog(`Status check failed: ${error.message}`);
  }
}

// Frontier's `CarrierDockingAccess` values, as the carrier management screen words them.
const CARRIER_ACCESS_LABELS = {
  all: "Open to all",
  squadron: "Squadron only",
  friends: "Friends only",
  squadronfriends: "Squadron + friends",
  none: "No access"
};

function carrierAccessLabel(access) {
  if (!access) return "access unknown";
  return CARRIER_ACCESS_LABELS[access] || access;
}

function stationCell(station) {
  // A carrier's station name is its callsign; its display name is user-set, so it is escaped below like the rest.
  const name = station.carrier_name ? `${station.carrier_name} (${station.station})` : station.station;
  const access = station.is_carrier ? station.carrier_access : "";
  // The title line says only open or closed; the line below spells out why a carrier is closed, or that we don't know.
  // `ly_from_system` is the distance from the current (or searched) system; null when it has no coordinates.
  const tags = [
    station.ly_from_system == null ? null : `${station.ly_from_system.toFixed(1)} Ly`,
    access ? (access === "all" ? "open" : "closed") : null
  ].filter(Boolean).join(" · ");
  const details = [
    station.system,
    station.allegiance
      ? `${station.allegiance}${station.allegiance_source === "system" ? " (system)" : ""}`
      : "allegiance unknown",
    station.dist_ls == null ? null : `${count(Math.round(station.dist_ls))} Ls`,
    station.is_carrier && access !== "all" ? carrierAccessLabel(access) : null
  ].filter(Boolean).join(" · ");
  const tag = tags ? ` <span class="route-tag">${escapeHtml(tags)}</span>` : "";
  return `${window.EDCRStation.surfaceMark(station.type, station.is_surface)}${escapeHtml(name)}${tag}<span class="route-sub">${escapeHtml(details)}</span>`;
}

function legCell(leg) {
  if (!leg) {
    return `<span class="route-sub">empty</span>`;
  }
  const prices = `${count(leg.buy_price)} → ${count(leg.sell_price)} (+${count(leg.profit_per_ton)}/t) × ${count(leg.tons)} t`;
  const market = `Sup ${count(leg.supply)} · Dem ${count(leg.demand)}`;
  return `${escapeHtml(leg.name)}<span class="route-sub nowrap">${escapeHtml(prices)}</span><span class="route-sub nowrap">${escapeHtml(market)}</span>`;
}

// /haul imports a route from its #route= fragment once it connects, as /markets does.
function haulUrl(tradeRoute) {
  return `/haul#route=${encodeURIComponent(JSON.stringify(tradeRoute))}`;
}

// Which trip time set the estimate used (`time_model` from /api/time-model); see /config.
function timeModelLabel(timeModel) {
  if (!timeModel) return "";
  const active = timeModel.active;
  if (active.scope === "ship") return `trip time fitted for ${active.label || "this ship"}`;
  if (active.scope === "pooled") return "trip time fitted on every ship";
  return timeModel.source === "fitted" ? "configured trip time (too few legs to fit)" : "configured trip time";
}

const LEFT_OUT_FIELDS = {
  station_distance: "route-station-ls", age: "route-age", carriers: "route-carriers",
  carrier_access: "route-carriers-open", surface: "route-surface", allegiance: "route-allegiances"
};
const LEFT_OUT_TOOLTIP = "Each market counts only against its first failed filter; a market over both the age and distance limits counts only as age.";

function renderFilterCounts(counts) {
  Object.entries(LEFT_OUT_FIELDS).forEach(([reason, field]) => {
    const hint = document.getElementById(`${field}-left-out`);
    const total = counts[reason] || 0;
    hint.textContent = total > 0 ? `${count(total)} left out` : "";
    hint.title = LEFT_OUT_TOOLTIP;
  });
}

function setSearchBusy(busy) {
  const button = document.getElementById("routes-search");
  button.disabled = busy;
  button.setAttribute("aria-busy", String(busy));
  const table = document.getElementById("route-table");
  table.classList.toggle("searching", busy);
  table.inert = busy;
}

// Counts use the first failed market filter, before route pairing and ranking.
function marketsLeftOutLabel(payload) {
  const filters = payload.query.filters;
  const labels = {
    age: `older than ${count(filters.max_age_s / 3600)} h`,
    coordinates: "missing coordinates",
    carriers: "fleet carriers excluded",
    construction_depot: "construction depots",
    departed_carrier: "departed carriers",
    carrier_access: "carriers not open to all",
    pad: `pad smaller than ${filters.min_pad} or unknown`,
    surface: "surface stations excluded",
    station_distance: `over ${count(filters.max_station_distance_ls)} Ls`,
    no_trade_prices: `no usable buy/sell prices (min export supply ${count(filters.min_supply)})`,
  };
  return Object.entries(payload.markets_left_out || {})
    .filter(([reason, total]) => total > 0 && !LEFT_OUT_FIELDS[reason])
    .map(([reason, total]) => `${count(total)} left out: ${labels[reason] || reason}`)
    .join("; ");
}

function renderAllegiances(values) {
  const choices = document.getElementById("route-allegiances");
  const existing = new Set(Array.from(choices.querySelectorAll("input"), (input) => input.value));
  values.forEach((value) => {
    if (existing.has(value)) return;
    const label = document.createElement("label");
    label.innerHTML = `<input type="checkbox" value="${escapeHtml(value)}"> ${escapeHtml(value)}`;
    choices.appendChild(label);
    existing.add(value);
  });
}

function renderRoutes(payload) {
  renderAllegiances(payload.allegiances || []);
  const table = document.getElementById("route-table");
  const query = payload.query;
  const rangeSource = payload.range_source;
  if (rangeSource) {
    const ship = rangeSource.source === "laden" && rangeSource.ship ? `, ${rangeSource.ship}` : "";
    const label = `${query.laden_jump_range_ly.toFixed(1)} Ly ${rangeSource.source}${ship}`;
    setText("route-laden-source", label);
    if (rangeSource.source !== "entered") {
      defaultRangeLabel = label;
      document.getElementById("route-laden").placeholder = label;
    }
  }
  const reach = range.jumps ? `${query.jumps} jumps (${query.max_route_ly.toFixed(1)} Ly)` : `${query.max_route_ly} Ly`;
  const away = payload.distance_system ? ` (Ly away from ${payload.distance_system})` : "";
  const where = query.view === "near" ? `near ${query.system}${away}` : `anywhere${away}`;
  const source = payload.hub ? ` via hub ${payload.hub}` : "";
  const timing = timeModelLabel(payload.time_model);
  renderFilterCounts(payload.markets_left_out || {});
  const leftOut = marketsLeftOutLabel(payload);
  setText("routes-status", `${payload.routes.length} routes ${where}, ${reach}, from ${count(payload.markets_considered)} markets${source}${leftOut ? `; ${leftOut}` : ""}${timing ? `; ${timing}` : ""}`);
  if (!payload.routes.length) {
    table.innerHTML = `<p class="empty-note">No profitable round trips match these filters.</p>`;
    return;
  }
  shownRoutes = payload.routes;
  const rows = payload.routes.map((route, index) => `
    <tr>
      <td data-label="Stations"><div>${stationCell(route.station_1)}</div><div>${stationCell(route.station_2)}</div></td>
      <td data-label="Out">${legCell(route.outbound)}</td>
      <td data-label="Back">${legCell(route.inbound)}</td>
      <td data-label="Per hour" class="profit">${millions(route.profit_per_hour)}</td>
      <td data-label="Per trip">${millions(route.profit_per_trip)}</td>
      <td data-label="Jumps">${route.jumps}<span class="route-sub">${route.distance_ly} Ly</span></td>
      <td data-label="Est. trip">${duration(route.trip_s)}</td>
      <td data-label="Data age">${ageLabel(Math.max(route.station_1.age_s, route.station_2.age_s))}</td>
      <td data-label="Haul">${route.trade_route
        ? `<div class="route-actions">
            <a class="btn" href="${escapeHtml(haulUrl(route.trade_route))}">Open in haul</a>
            <button class="btn" type="button" data-copy-route="${index}">Copy</button>
          </div>`
        : `<span class="route-sub">name unknown</span>`}</td>
    </tr>`).join("");
  table.innerHTML = `
    <table class="route-table">
      <thead><tr>
        <th>Stations</th><th>Out (1 → 2)</th><th>Back (2 → 1)</th>
        <th>Per hour</th><th>Per trip</th><th>Jumps</th><th>Est. trip</th><th>Data age</th><th>Haul</th>
      </tr></thead>
      <tbody>${rows}</tbody>
    </table>`;
}

async function search() {
  const request = ++searchRequest;
  const params = { view };
  FIELD_PARAMS.forEach(([id, key]) => {
    if (FILTER_TOGGLES.includes(id) && !document.getElementById(`${id}-on`).checked) {
      params[key] = "any";
      return;
    }
    const value = document.getElementById(id).value.trim();
    if (value) params[key] = value;
  });
  if (view === "global") delete params.system;
  if (range.jumps) params.jumps = range.jumps;
  if (range.ly) params.max_route_ly = range.ly;
  params.allegiances = Array.from(document.querySelectorAll("#route-allegiances input:checked"), (input) => input.value).join(",");
  params.surface = document.getElementById("route-surface").checked ? "yes" : "no";
  params.carriers = document.getElementById("route-carriers").checked ? "yes" : "no";
  params.carrier_access = document.getElementById("route-carriers-open").checked ? "all" : "any";
  window.clearInterval(searchTimer);
  renderFilterCounts({});
  setSearchBusy(true);
  const started = performance.now();
  const tick = () => {
    if (request === searchRequest) {
      setText("routes-status", `Searching… ${Math.floor((performance.now() - started) / 1000)} s`);
    }
  };
  tick();
  searchTimer = window.setInterval(tick, 1000);
  try {
    const payload = await fetchJson("/api/eddn-routes", params);
    if (request === searchRequest) renderRoutes(payload);
  } catch (error) {
    if (request !== searchRequest) return;
    setText("routes-status", `Search failed: ${error.message}`);
    document.getElementById("route-table").innerHTML = `<p class="empty-note">${escapeHtml(error.message)}</p>`;
  } finally {
    if (request === searchRequest) {
      window.clearInterval(searchTimer);
      searchTimer = null;
      setSearchBusy(false);
    }
  }
}

// Copies the route as JSON for the /haul "Copy / paste route" box.
async function copyRoute(button) {
  const route = shownRoutes[Number(button.dataset.copyRoute)];
  const text = JSON.stringify(route.trade_route, null, 2);
  try {
    await navigator.clipboard.writeText(text);
  } catch (error) {
    // Plain-http LAN pages have no clipboard API; fall back to a selected textarea.
    const area = document.createElement("textarea");
    area.value = text;
    document.body.appendChild(area);
    area.select();
    document.execCommand("copy");
    area.remove();
  }
  button.textContent = "Copied";
}

function pressOnly(selector, button) {
  document.querySelectorAll(selector).forEach((item) => item.setAttribute("aria-pressed", String(item === button)));
}

applyWebConfigLabels();
// Search responses show the viewed ship range; other blank fields use these server defaults.
[
  ["route-capacity", "cargoCapacity", "ship"],
  ["route-min-supply", "minSupply", "haul search"], ["route-station-ls", "maxStationDistanceLs", "haul search"],
  ["route-age", "maxPriceAgeHours", "haul search"]
].forEach(([id, key, source]) => {
  const value = (WEB_CONFIG.webDefaults || {})[key];
  if (value) document.getElementById(id).placeholder = `${value} (${source})`;
});
FILTER_TOGGLES.forEach((id) => {
  const toggle = document.getElementById(`${id}-on`);
  try {
    toggle.checked = window.localStorage.getItem(`${FILTER_TOGGLE_STORAGE_PREFIX}${id}`) !== "off";
  } catch (error) {
    // Storage can be blocked; the filter then starts on.
  }
  document.getElementById(id).disabled = !toggle.checked;
  toggle.addEventListener("change", () => {
    document.getElementById(id).disabled = !toggle.checked;
    try {
      window.localStorage.setItem(`${FILTER_TOGGLE_STORAGE_PREFIX}${id}`, toggle.checked ? "on" : "off");
    } catch (error) {
      // Not remembered; the search below still uses the new state.
    }
    search();
  });
});
// Start from the haul search surface choice (`use_surface_stations`) so surface ports are not hidden by default.
document.getElementById("route-surface").checked = (WEB_CONFIG.webDefaults || {}).allowPlanetary === "true";
// "Open to all only" narrows the carriers, so it only applies while carriers are shown.
const carriersToggle = document.getElementById("route-carriers");
const carriersOpenToggle = document.getElementById("route-carriers-open");
const syncCarriersOpen = () => { carriersOpenToggle.disabled = !carriersToggle.checked; };
syncCarriersOpen();
carriersToggle.addEventListener("change", syncCarriersOpen);
document.getElementById("access-token").value = accessToken;
document.getElementById("save-token").addEventListener("click", () => {
  accessToken = document.getElementById("access-token").value.trim();
  if (accessToken) {
    window.localStorage.setItem(TOKEN_STORAGE_KEY, accessToken);
  } else {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
  refreshStatus();
  search();
});
document.querySelectorAll("[data-view]").forEach((button) => button.addEventListener("click", () => {
  view = button.dataset.view;
  pressOnly("[data-view]", button);
  search();
}));
document.querySelectorAll("[data-jumps], [data-range]").forEach((button) => button.addEventListener("click", () => {
  range = button.dataset.jumps ? { jumps: Number(button.dataset.jumps) } : { ly: Number(button.dataset.range) };
  pressOnly("[data-jumps], [data-range]", button);
  search();
}));
document.getElementById("route-allegiances").addEventListener("change", search);
document.getElementById("routes-search").addEventListener("click", search);
document.getElementById("route-laden").addEventListener("input", (event) => {
  if (!event.target.value.trim()) setText("route-laden-source", defaultRangeLabel);
});
document.getElementById("route-table").addEventListener("click", (event) => {
  const button = event.target.closest("[data-copy-route]");
  if (button) copyRoute(button);
});
refreshStatus();
search();
window.setInterval(refreshStatus, 10000);

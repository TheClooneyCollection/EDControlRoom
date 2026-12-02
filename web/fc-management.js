import { createSessionConnection, sessionUrl } from "./lib/socket.js";
import { escapeHtml } from "./lib/dom.js";

// Carrier management is read-only. The selected node supplies targets; the hub supplies the facts.
(() => {
  const config = window.EDCR_WEB_CONFIG || {};
  const authParam = config.authQueryParameterName || "access_token";
  const tokenKey = "edcr.haul.accessToken";
  const query = new URLSearchParams(window.location.search);
  let token = query.get(authParam) || query.get("access_token") || window.localStorage.getItem(tokenKey) || config.defaultAccessToken || "";
  const connection = createSessionConnection({
    openSocket: url => new WebSocket(url),
    schedule: (callback, delay) => window.setTimeout(callback, delay),
    cancel: timer => window.clearTimeout(timer),
  });
  let socket = null;

  let targets = null;
  let carriers = [];
  let requestVersion = 0;
  const labels = { current: "Current system", haul_from: "Haul from", haul_to: "Haul to" };
  const content = document.getElementById("fleet-carrier-content");
  const setText = (id, text) => { document.getElementById(id).textContent = text; };
  const age = (stamp) => stamp == null ? "time unknown" : `${Math.max(0, Math.floor((Date.now() / 1000 - stamp) / 60))} min ago`;
  const amount = (value, unit, reason) => value == null ? escapeHtml(reason) : `${escapeHtml(typeof value === "number" ? Math.round(value * 10) / 10 : value)} ${unit}`;
  const copyButton = (system) => system ? `<button class="btn" type="button" data-copy-system="${escapeHtml(system)}">Copy system</button>` : "";

  function jumpLine(jump) {
    if (!jump) return "Idle";
    const destination = jump.system + (jump.body && jump.body !== jump.system ? ` (${jump.body})` : "");
    if (jump.departs_at == null) return `Jumping to ${destination}; departure time unknown`;
    const seconds = Math.ceil(jump.departs_at - Date.now() / 1000);
    if (seconds <= 0) return `Should have arrived at ${destination}; no journal has seen it yet`;
    return `Jumping to ${destination} in ${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
  }

  function targetHtml(target) {
    const reason = target.reason || "Not available";
    const tritium = target.distance_ly === 0 && target.tritium == null && !target.reason
      ? "Already in this system" : amount(target.tritium, "t estimated", reason);
    return `<div class="carrier-target"><strong>${escapeHtml(labels[target.label] || target.label)}</strong>
      <div>${escapeHtml(target.system)} ${copyButton(target.system)}</div>
      <p class="carrier-note">Distance: ${amount(target.distance_ly, "Ly", reason)} · Tritium: ${tritium}</p>
      ${(target.warnings || []).map((warning) => `<p class="carrier-warning">${escapeHtml(warning)}</p>`).join("")}</div>`;
  }

  function fuelHtml(fuel) {
    if (!fuel) return '<p class="carrier-note">No CarrierStats yet: open carrier management once</p>';
    return `<div class="mini-metrics">
      <div class="metric"><div class="metric-label">Depot tritium</div><div class="metric-value">${amount(fuel.fuel_level, "t", "Fuel level unknown")}</div></div>
      <div class="metric"><div class="metric-label">Used space</div><div class="metric-value">${amount(fuel.used_space, "t", "Used space missing from CarrierStats")}</div></div>
      <div class="metric"><div class="metric-label">Current range</div><div class="metric-value">${amount(fuel.jump_range_curr, "Ly", "Current range missing from CarrierStats")}</div></div>
      <div class="metric"><div class="metric-label">Max range</div><div class="metric-value">${amount(fuel.jump_range_max, "Ly", "Max range missing from CarrierStats")}</div></div>
      </div><p class="carrier-note">read ${age(fuel.read_at)}</p>
      ${fuel.moved_since ? '<p class="carrier-warning">Carrier has jumped since; numbers are stale</p>' : ""}`;
  }

  function render(targetPayload, targetError) {
    if (!carriers.length) {
      content.innerHTML = '<p class="carrier-note">No fleet carrier in the journal yet. CarrierStats (open carrier management once) or CarrierBuy is needed.</p>';
      return;
    }
    const rows = new Map((targetPayload.carriers || []).map((item) => [item.carrier_id, item.targets]));
    content.innerHTML = carriers.map((carrier, index) => `<section class="panel carrier">
      <div class="panel-body">
        <h2>${escapeHtml(carrier.name || "Fleet carrier")} <span class="mono">${escapeHtml(carrier.callsign || "Callsign unknown")}</span></h2>
        <div>${escapeHtml(carrier.system || "Carrier position unknown")} ${copyButton(carrier.system)}</div>
        <p class="carrier-note">${escapeHtml(carrier.body || "Body unknown")} · located ${age(carrier.located_at)}</p>
        <p data-jump="${index}">${escapeHtml(jumpLine(carrier.pending_jump))}</p>
        <h3>Fuel and range</h3>${fuelHtml(carrier.fuel)}
        <h3>Targets</h3>
        ${targetError ? `<p class="carrier-warning">${escapeHtml(targetError)}</p>` : (rows.get(carrier.carrier_id) || []).map(targetHtml).join("")}
        ${targets === null ? '<p class="carrier-note">Waiting for node state.</p>' : !targets.current ? '<p class="carrier-note">Current system unknown on this node</p>' : ""}
        ${targets !== null && !targets.haul_from && !targets.haul_to ? '<div class="carrier-target">No haul route selected on this node</div>' : ""}
      </div></section>`).join("");
  }

  async function getJson(path, params) {
    const url = new URL(path, window.location.origin);
    if (token) url.searchParams.set(authParam, token);
    for (const [key, value] of Object.entries(params)) if (value) url.searchParams.set(key, value);
    const response = await fetch(url);
    const body = await response.json().catch(() => null);
    if (!response.ok) throw new Error((body && body.detail) || `HTTP ${response.status}`);
    return body;
  }

  async function refresh() {
    const version = ++requestVersion;
    const [positions, estimates] = await Promise.allSettled([
      getJson("/api/fleet-carriers", {}), getJson("/api/fleet-carrier-targets", targets || {})
    ]);
    if (version !== requestVersion) return;
    if (positions.status === "rejected") {
      carriers = [];
      content.innerHTML = "";
      setText("fleet-carrier-status", `Unavailable: ${positions.reason.message}`);
      return;
    }
    carriers = positions.value.carriers || [];
    setText("fleet-carrier-status", positions.value.hub ? `from ${positions.value.hub}` : "Journal");
    render(estimates.status === "fulfilled" ? estimates.value : {},
      estimates.status === "rejected" ? `Targets unavailable: ${estimates.reason.message}` : "");
  }

  function hydrate(payload) {
    const status = payload.server_status || {};
    setText("status-runtime", status.runtime_platform || config.runtimePlatform || "-");
    setText("status-journal", status.journal_source_status || config.journalStatus || "-");
    setText("status-input-target", status.input_target_summary || config.inputTargetSummary || "-");
    setText("target-label", status.input_target_summary || config.inputTargetSummary || "-");
    setText("status-version", status.server_version ? status.server_version + (status.server_commit ? ` (${status.server_commit})` : "") : "-");
    setText("connection-status", "Targets follow the selected node.");
    const route = payload.selected_trade_route || {};
    const next = { current: (payload.ship || {}).system || "", haul_from: route.from_system || "", haul_to: route.to_system || "" };
    if (JSON.stringify(next) !== JSON.stringify(targets)) {
      targets = next;
      refresh();
    }
  }

  function connect() {
    connection.cancelRetry();
    if (socket) { const previous = socket; socket = null; previous.close(); }
    if (!token) { setText("connection-status", "Enter and save an access token to view node targets."); return; }
    const params = new URLSearchParams({ client_name: "web-fc-management" });
    params.set(authParam, token);
    window.EDCRNode.addTo(params);
    const ws = connection.connect(sessionUrl(params, window.location));
    socket = ws;
    ws.addEventListener("message", (event) => {
      if (socket !== ws) return;
      const message = JSON.parse(event.data);
      if (message.message_type === "control_room.hydrate") hydrate(message.payload || {});
      if (message.message_type === "event.connection_ready") setText("role-label", String(message.payload.client_role || "observer").replace(/_/g, " "));
    });
    ws.addEventListener("close", () => {
      if (socket !== ws) return;
      setText("role-label", "disconnected");
      setText("connection-status", "Node disconnected; targets reflect the last received state.");
      connection.retry(connect, 3000);
    });
  }

  content.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-copy-system]");
    if (!button) return;
    try {
      try { await navigator.clipboard.writeText(button.dataset.copySystem); }
      catch (error) {
        const area = document.createElement("textarea");
        area.value = button.dataset.copySystem;
        document.body.appendChild(area);
        area.select();
        try { if (!document.execCommand("copy")) throw new Error("Copy failed"); }
        finally { area.remove(); }
      }
      button.textContent = "Copied";
    } catch (error) { button.textContent = "Copy failed; select system text"; }
  });
  setText("host-label", config.hostLabel || window.location.host || "-");
  setText("target-label", config.inputTargetSummary || "-");
  setText("role-label", config.sessionRole || "observer");
  document.getElementById("access-token").value = token;
  document.getElementById("save-token").addEventListener("click", () => {
    token = document.getElementById("access-token").value.trim();
    if (token) window.localStorage.setItem(tokenKey, token);
    else window.localStorage.removeItem(tokenKey);
    targets = null;
    connect();
    refresh();
  });
  connect();
  refresh();
  window.setInterval(refresh, 60000);
  window.setInterval(() => {
    content.querySelectorAll("[data-jump]").forEach((element) => {
      element.textContent = jumpLine(carriers[Number(element.dataset.jump)].pending_jump);
    });
  }, 1000);
})();

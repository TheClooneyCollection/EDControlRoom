import { createSessionConnection, sessionUrl } from "./lib/socket.js";
import { escapeHtml } from "./lib/dom.js";

const config = window.EDCR_WEB_CONFIG || {};
const authParam = config.authQueryParameterName || "access_token";
const tokenKey = "edcr.haul.accessToken";
const query = new URLSearchParams(window.location.search);
if (query.has("node")) window.EDCRNode.choose(query.get("node") || "");
let token = query.get(authParam) || query.get("access_token") || config.defaultAccessToken || "";
try { token = query.get(authParam) || query.get("access_token") || localStorage.getItem(tokenKey) || token; } catch { /* Private window. */ }
const field = id => document.getElementById(id);
const text = (id, value) => { field(id).textContent = value; };
const connection = createSessionConnection({ openSocket: url => new WebSocket(url), schedule: (fn, delay) => window.setTimeout(fn, delay), cancel: timer => window.clearTimeout(timer) });
let socket = null;
let requestNumber = 0;
let controller = null;
let lastSystem;

const percent = value => value == null ? "—" : `${Number(value).toLocaleString(undefined, { maximumFractionDigits: 2 })}%`;
const score = value => value == null ? "—" : Number(value).toLocaleString(undefined, { maximumFractionDigits: 2 });
function table(headers, rows, empty) {
  if (!rows.length) return `<p class="field-hint">${escapeHtml(empty)}</p>`;
  return `<div class="history-table-scroll"><table class="history-table standings-table"><thead><tr>${headers.map(h => `<th scope="col">${escapeHtml(h)}</th>`).join("")}</tr></thead><tbody>${rows.join("")}</tbody></table></div>`;
}
const cells = values => `<tr>${values.map(v => `<td>${escapeHtml(v)}</td>`).join("")}</tr>`;
function render(data) {
  text("current-system", `Current system · ${data.system || "Unknown"}`);
  text("standings-status", "Latest recorded standings · refreshes every 5 seconds. Values update when the game writes journal events.");
  text("factions-updated", `Current System standings: ${data.system || "Unknown"}`);
  field("reputation").innerHTML = table(["Superpower", "Standing", "Reputation"], (data.reputation || []).map(r => cells([r.name, r.standing, score(r.value)])), "No reputation recorded.");
  field("factions").innerHTML = table(["Faction", "Allegiance", "Standing", "Reputation"], (data.factions || []).map(r => cells([r.name, r.allegiance, r.standing, score(r.value)])), "No factions recorded for the current system yet.");
  field("ranks").innerHTML = table(["Discipline / Navy", "Current rank", "Progress to next rank"], (data.ranks || []).map(r => cells([r.category, r.rank, percent(r.progress)])), "No ranks recorded.");
  field("permits").innerHTML = (data.permits || []).length ? `<ul class="permit-grid">${data.permits.map(p => {
    const status = p.status === "Confirmed" ? "Confirmed" : "Rank inferred";
    const detail = [status, p.requirement, p.awarded_at].filter(Boolean).join(" · ");
    const label = p.current ? `<strong>${escapeHtml(p.system)}</strong>` : escapeHtml(p.system);
    return `<li data-system="${escapeHtml(p.system)}" tabindex="0" aria-label="${escapeHtml(`${p.system} · ${detail}`)}" title="${escapeHtml(detail)}. Double-click, tap or press Enter to fill Controls → Nav">${label}<small class="permit-status">${escapeHtml(status)}</small></li>`;
  }).join("")}</ul>` : '<p class="field-hint">No permits recorded yet.</p>';
}
async function refresh() {
  const serial = ++requestNumber;
  if (controller) controller.abort();
  controller = new AbortController();
  const params = new URLSearchParams(); window.EDCRNode.addTo(params); if (token) params.set(authParam, token);
  try {
    const response = await fetch(`/api/standings?${params}`, { cache: "no-store", signal: controller.signal });
    if (!response.ok) {
      const detail = await response.json().then(body => body.detail).catch(() => null);
      if (response.status === 404) {
        if (serial === requestNumber) {
          render({ reputation: [], factions: [], ranks: [], permits: [] });
          text("standings-status", detail || "No journal events for this node yet.");
        }
        return;
      }
      throw new Error(detail || `HTTP ${response.status}`);
    }
    const data = await response.json();
    if (serial === requestNumber) render(data);
  } catch (error) {
    if (serial === requestNumber && error.name !== "AbortError") text("standings-status", `Standings unavailable: ${error.message}. Any displayed values are from the last successful read.`);
  }
}
function navigate(system) {
  const params = new URLSearchParams({ nav_system: system, node: window.EDCRNode.id() });
  if (token) params.set(authParam, token);
  window.location.assign(`/controls?${params}#nav-title`);
}
field("permits").addEventListener("dblclick", event => {
  const row = event.target.closest("[data-system]");
  if (row) navigate(row.dataset.system);
});
field("permits").addEventListener("pointerup", event => {
  if (event.pointerType !== "touch") return;
  const item = event.target.closest("[data-system]");
  if (item) navigate(item.dataset.system);
});
field("permits").addEventListener("keydown", event => {
  const item = event.target.closest("[data-system]");
  if (item && event.key === "Enter") navigate(item.dataset.system);
});
function connect() {
  connection.cancelRetry();
  if (socket) { const old = socket; socket = null; old.close(); }
  const params = new URLSearchParams({ client_name: "web-standings" });
  if (token) params.set(authParam, token);
  window.EDCRNode.addTo(params);
  const ws = connection.connect(sessionUrl(params, window.location)); socket = ws;
  ws.addEventListener("message", event => {
    if (socket !== ws) return;
    const message = JSON.parse(event.data), payload = message.payload || {};
    if (message.message_type === "event.connection_ready") text("role-label", String(payload.client_role || "observer").replaceAll("_", " "));
    if (message.message_type === "control_room.hydrate") {
      text("target-label", payload.server_status?.input_target_summary || config.inputTargetSummary || "-");
      const system = payload.ship?.system;
      if (system && system !== lastSystem) { lastSystem = system; refresh(); }
    }
  });
  ws.addEventListener("close", () => { if (socket !== ws) return; text("role-label", "disconnected"); connection.retry(connect, 3000); });
}
field("access-token").value = token;
field("save-token").addEventListener("click", () => {
  token = field("access-token").value.trim();
  try { localStorage.setItem(tokenKey, token); } catch { /* This tab still works. */ }
  connect(); refresh();
});
field("refresh").addEventListener("click", refresh);
text("host-label", config.hostLabel || window.location.host || "-");
text("target-label", config.inputTargetSummary || "-");
text("role-label", config.sessionRole || "observer");
text("status-runtime", config.runtimePlatform || "-");
text("status-journal", config.journalStatus || "-");
text("status-input-target", config.inputTargetSummary || "-");
text("status-version", config.serverVersion ? `${config.serverVersion}${config.serverCommit ? ` (${config.serverCommit})` : ""}` : "-");
connect(); refresh(); window.setInterval(refresh, 5000);

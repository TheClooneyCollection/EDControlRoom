const WEB_CONFIG = window.EDCR_WEB_CONFIG || {};
const TOKEN_KEY = "edcr.haul.accessToken";
const AUTH_PARAM = WEB_CONFIG.authQueryParameterName || "access_token";
const query = new URLSearchParams(window.location.search);
let token = query.get(AUTH_PARAM) || query.get("access_token") || WEB_CONFIG.defaultAccessToken || "";
try { token = query.get(AUTH_PARAM) || query.get("access_token") || window.localStorage.getItem(TOKEN_KEY) || WEB_CONFIG.defaultAccessToken || ""; } catch (error) { /* Private window. */ }
const field = (id) => document.getElementById(id);
const text = (id, value) => { field(id).textContent = value; };
let refreshing = false;
let completedMissions = [];
let shownCompleted = 0;
const INITIAL_COMPLETED = 5;
const MORE_COMPLETED = 10;

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
}

function credit(value) {
  return value == null ? "—" : `${Number(value).toLocaleString()} Cr`;
}

function expiry(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function missionRows(missions) {
  return missions.map((mission) => `<tr>
    <td>${escapeHtml(mission.status || "Unknown")}</td><td>${escapeHtml(mission.name)}</td><td>${escapeHtml(mission.destination_system || "—")}</td>
    <td>${escapeHtml(mission.destination_station || "—")}</td><td>${escapeHtml(mission.target_faction || mission.faction || "—")}</td>
    <td>${escapeHtml(expiry(mission.expiry))}</td><td class="numeric">${escapeHtml(credit(mission.completion_reward ?? mission.reward))}</td>
  </tr>`).join("");
}

function missionTable(missions) {
  return `<div class="mission-table-scroll"><table class="mission-table"><thead><tr><th>Status</th><th>Mission</th><th>System</th><th>Station</th><th>Faction</th><th>Expires</th><th>Reward</th></tr></thead><tbody>${missionRows(missions)}</tbody></table></div>`;
}

function renderCompleted() {
  const next = Math.min(shownCompleted + MORE_COMPLETED, completedMissions.length);
  const rows = completedMissions.slice(shownCompleted, next);
  shownCompleted = next;
  field("completed-mission-rows").insertAdjacentHTML("beforeend", missionRows(rows));
  const more = field("completed-more");
  more.hidden = shownCompleted >= completedMissions.length;
  more.textContent = `Show 10 more (${completedMissions.length - shownCompleted} remaining)`;
}

function renderMissions(missions) {
  const previouslyShown = shownCompleted || INITIAL_COMPLETED;
  const active = missions.filter((mission) => String(mission.status || "").startsWith("Active"));
  completedMissions = missions.filter((mission) => !String(mission.status || "").startsWith("Active"));
  shownCompleted = Math.min(previouslyShown, completedMissions.length);
  field("active-missions").innerHTML = active.length ? missionTable(active) : '<p class="field-hint">No active transport missions.</p>';
  field("completed-missions").innerHTML = completedMissions.length
    ? '<div class="mission-table-scroll"><table class="mission-table"><thead><tr><th>Status</th><th>Mission</th><th>System</th><th>Station</th><th>Faction</th><th>Expires</th><th>Reward</th></tr></thead><tbody id="completed-mission-rows"></tbody></table></div>'
    : '<p class="field-hint">No completed transport missions.</p>';
  if (completedMissions.length) {
    field("completed-mission-rows").innerHTML = missionRows(completedMissions.slice(0, shownCompleted));
    field("completed-more").hidden = shownCompleted >= completedMissions.length;
    field("completed-more").textContent = `Show 10 more (${completedMissions.length - shownCompleted} remaining)`;
  } else field("completed-more").hidden = true;
}

async function refresh() {
  if (refreshing) return;
  refreshing = true;
  const params = new URLSearchParams();
  window.EDCRNode.addTo(params);
  if (query.has("node")) params.set("node", query.get("node"));
  if (token) params.set(AUTH_PARAM, token);
  text("mission-status", "Reading mission history…");
  try {
    const response = await fetch(`/api/transport-missions?${params}`);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const payload = await response.json();
    const missions = payload.missions || [];
    renderMissions(missions);
    if (!missions.length) {
      text("mission-status", "No courier or data courier missions found in the journal history.");
      return;
    }
    const activeCount = missions.filter((mission) => String(mission.status || "").startsWith("Active")).length;
    text("mission-status", `${missions.length} transport mission${missions.length === 1 ? "" : "s"} in history · ${activeCount} active · refreshes every 30 seconds.`);
  } catch (error) {
    text("mission-status", `Mission data unavailable: ${error.message}.`);
  } finally {
    refreshing = false;
  }
}

field("access-token").value = token;
field("save-token").addEventListener("click", () => {
  token = field("access-token").value.trim();
  try { window.localStorage.setItem(TOKEN_KEY, token); } catch (error) { /* This tab still works. */ }
  refresh();
});
field("refresh").addEventListener("click", refresh);
field("completed-more").addEventListener("click", renderCompleted);
text("host-label", WEB_CONFIG.hostLabel || window.location.host || "-");
text("status-runtime", WEB_CONFIG.runtimePlatform || "-");
text("status-journal", WEB_CONFIG.journalStatus || "-");
text("status-input-target", WEB_CONFIG.inputTargetSummary || "-");
text("status-version", WEB_CONFIG.serverVersion ? `${WEB_CONFIG.serverVersion}${WEB_CONFIG.serverCommit ? ` (${WEB_CONFIG.serverCommit})` : ""}` : "-");
if (query.get("node")) window.EDCRNode.choose(query.get("node"));
refresh();
window.setInterval(refresh, 30000);

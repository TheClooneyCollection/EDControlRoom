// Fleet carrier card on the travel page: where our carriers are, from the hub's journal events
// (`GET /api/fleet-carriers`). The hub answers whichever node is picked, so friends get one answer.
(() => {
  const WEB_CONFIG = window.EDCR_WEB_CONFIG || {};
  const TOKEN_STORAGE_KEY = "edcr.haul.accessToken";
  const AUTH_QUERY_PARAMETER_NAME = WEB_CONFIG.authQueryParameterName || "access_token";
  const REFRESH_MS = 60000;
  const ACCESS_LABELS = {
    all: "everyone",
    squadronfriends: "squadron and friends",
    friends: "friends",
    squadron: "squadron",
    none: "nobody"
  };

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (char) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;"
    }[char]));
  }

  function accessToken() {
    const params = new URLSearchParams(window.location.search);
    return params.get(AUTH_QUERY_PARAMETER_NAME) || params.get("access_token") ||
      window.localStorage.getItem(TOKEN_STORAGE_KEY) || WEB_CONFIG.defaultAccessToken || "";
  }

  function when(seconds) {
    if (seconds == null) return "-";
    return new Date(seconds * 1000).toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
  }

  // The line a friend needs: what to search for in the galaxy map and where it is.
  function shareText(carrier) {
    const label = carrier.name ? `${carrier.name} (${carrier.callsign})` : carrier.callsign;
    const where = carrier.system || "an unknown system";
    const access = ACCESS_LABELS[carrier.docking_access];
    return `${label} is at ${where}.` + (access ? ` Docking open to ${access}.` : "");
  }

  async function copy(text, button) {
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

  function pendingLine(jump) {
    if (!jump) return "";
    const departs = jump.departs_at;
    const past = departs != null && departs * 1000 < Date.now();
    const target = escapeHtml(jump.body || jump.system);
    return `<div class="carrier-note">${past
      ? `Jump to <strong>${target}</strong> was due ${escapeHtml(when(departs))}; no journal has seen it arrive, so it is most likely there now.`
      : `Jumping to <strong>${target}</strong>, departs ${escapeHtml(when(departs))}.`}</div>`;
  }

  function carrierHtml(carrier, index) {
    const body = carrier.body && carrier.body !== carrier.system ? carrier.body : "";
    return `<div class="carrier">
      <div class="mini-metrics">
        <div class="metric">
          <div class="metric-label">Carrier</div>
          <div class="metric-value">${escapeHtml(carrier.name || "-")}</div>
        </div>
        <div class="metric">
          <div class="metric-label">Callsign</div>
          <div class="metric-value mono">${escapeHtml(carrier.callsign || "-")}</div>
        </div>
        <div class="metric">
          <div class="metric-label">System</div>
          <div class="metric-value">${escapeHtml(carrier.system || "not seen yet")}${body ? ` <span class="carrier-body">${escapeHtml(body)}</span>` : ""}</div>
        </div>
        <div class="metric">
          <div class="metric-label">Docking</div>
          <div class="metric-value">${escapeHtml(ACCESS_LABELS[carrier.docking_access] || carrier.docking_access || "-")}</div>
        </div>
      </div>
      ${pendingLine(carrier.pending_jump)}
      <div class="carrier-note">Position as of ${escapeHtml(when(carrier.located_at))}. Search the callsign in the galaxy map to find it.</div>
      <div class="deal-actions">
        <button class="btn" type="button" data-carrier-copy="${index}">Copy for friends</button>
        <button class="btn" type="button" data-carrier-callsign="${index}">Copy callsign</button>
      </div>
    </div>`;
  }

  async function refresh() {
    const status = document.getElementById("fleet-carrier-status");
    const content = document.getElementById("fleet-carrier-content");
    if (!status || !content) return;
    const url = new URL("/api/fleet-carriers", window.location.origin);
    const token = accessToken();
    if (token) url.searchParams.set(AUTH_QUERY_PARAMETER_NAME, token);
    let payload;
    try {
      const response = await fetch(url);
      payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || `HTTP ${response.status}`);
    } catch (error) {
      status.textContent = "Unavailable";
      content.innerHTML = `<div class="carrier-note">${escapeHtml(error.message)}</div>`;
      return;
    }
    const carriers = payload.carriers || [];
    status.textContent = payload.hub ? `from ${payload.hub}` : "Journal";
    if (!carriers.length) {
      content.innerHTML = `<div class="carrier-note">No fleet carrier in the journal yet. It shows up after a session with <code>CarrierStats</code> (open the carrier management screen once).</div>`;
      return;
    }
    content.innerHTML = carriers.map(carrierHtml).join("");
    content.querySelectorAll("[data-carrier-copy]").forEach((button) => {
      button.addEventListener("click", () => copy(shareText(carriers[Number(button.dataset.carrierCopy)]), button));
    });
    content.querySelectorAll("[data-carrier-callsign]").forEach((button) => {
      button.addEventListener("click", () => copy(carriers[Number(button.dataset.carrierCallsign)].callsign || "", button));
    });
  }

  refresh();
  window.setInterval(refresh, REFRESH_MS);
})();

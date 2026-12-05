import shutil
import unittest
from pathlib import Path

from tests.node_flow import NodeFlow


class TransportMissionsWebTests(unittest.TestCase):
    def test_page_copy_and_banner_match_mission_log(self):
        root = Path(__file__).resolve().parents[1]
        html = (root / "web" / "missions.html").read_text(encoding="utf-8")
        script = (root / "web" / "missions.js").read_text(encoding="utf-8")
        self.assertIn('class="banner"', html)
        self.assertIn("<title>ED Control Room - Missions Overview</title>", html)
        self.assertIn('class="topbar-title">Missions Overview', html)
        self.assertIn("Active and completed mission history.", html)
        self.assertNotIn(
            "Enter and save an access token to view mission history.", html + script
        )

    def test_page_header_uses_shared_session_chips_and_token_control(self):
        root = Path(__file__).resolve().parents[1]
        html = (root / "web" / "missions.html").read_text(encoding="utf-8")
        header = html.split('<header class="topbar">', 1)[1].split("</header>", 1)[0]
        for label in (
            "host-label",
            "target-label",
            "role-label",
            "access-token",
            "save-token",
        ):
            self.assertIn(f'id="{label}"', header)
        self.assertIn('class="token-control"', header)
        self.assertIn('class="token-button"', header)
        self.assertIn('class="brand-sub">haul control', html)

    def test_missions_has_its_own_overview_group(self):
        root = Path(__file__).resolve().parents[1]
        nav = (root / "web" / "nav.js").read_text(encoding="utf-8")
        _, missions = nav.split('label: "Missions"', 1)
        missions = missions.split('label: "Setup"', 1)[0]
        self.assertIn('href: "/missions", label: "Overview"', missions)
        self.assertIn('href: "/wayfinder", label: "Wayfinder"', missions)

    def test_wayfinder_separates_route_planning_from_mission_history(self):
        root = Path(__file__).resolve().parents[1]
        html = (root / "web" / "wayfinder.html").read_text(encoding="utf-8")
        script = (root / "web" / "wayfinder.js").read_text(encoding="utf-8")
        self.assertIn('<div class="topbar-title">Wayfinder</div>', html)
        self.assertIn('id="route-stops"', html)
        self.assertLess(
            html.index('aria-labelledby="route-title"'),
            html.index('aria-labelledby="missions-title"'),
        )
        self.assertNotIn('id="completed-missions"', html)
        self.assertIn("stop.missions.map((mission)", script)
        self.assertIn("[...stops, ...pendingStops].map", script)
        self.assertIn("Pending replan after landing", script)
        self.assertIn(
            "active && currentRoutine.haul_paused && currentRoutine.mission_route_at_stop",
            script,
        )
        self.assertIn("active && !landedPreview ? executingStops", script)
        self.assertLess(
            html.index('aria-labelledby="cargo-title"'),
            html.index('aria-labelledby="route-title"'),
        )
        for element_id in (
            "cargo-weight",
            "cargo-capacity",
            "cargo-range",
            "cargo-items",
        ):
            self.assertIn(f'id="{element_id}"', html)
        self.assertIn("ship?.cargo_inventory", script)
        self.assertIn('params.set("cargo_tonnes", String(cargoTonnes))', script)
        self.assertIn('message.message_type === "control_room.hydrate"', script)
        self.assertIn('id="route-hard-stop"', html)
        self.assertIn('title="Immediately stop the mission route.', html)
        self.assertIn(
            'sendCommand("command.cancel_active_routine", { mode: "now" })', script
        )
        self.assertIn('class="route-manual-status">Manual land</span>', script)
        self.assertIn(
            'const settlement = String(mission.destination_settlement || "").trim();',
            script,
        )
        self.assertIn("return Boolean(settlement || (!station && body));", script)
        self.assertIn("manual_landing: stop.manual_landing", script)
        self.assertNotIn("Manual handoff", html + script)
        self.assertNotIn('type="checkbox"', html)
        self.assertIn("height: 152px", html)
        self.assertIn("overflow-y: auto", html)
        self.assertIn("Qty: ${item.count.toLocaleString()} t", script)
        self.assertIn('class="summary-label" id="cargo-title"', html)
        self.assertIn('class="summary-value mono" id="cargo-weight"', html)

    @unittest.skipUnless(
        shutil.which("node"), "Node.js is needed for the browser fixture"
    )
    def test_page_escapes_renders_incrementally_and_keeps_rows_on_http_error(self):
        FLOW.assert_passes(self)


FLOW_SCRIPT = r"""
const assert = require("node:assert/strict");
const elements = new Map();
const get = id => {
  if (!elements.has(id)) {
    const element = {textContent: "", _html: "", value: "", hidden: false,
      addEventListener(k, fn) {this[k] = fn;}, insertAdjacentHTML(position, html) {this.innerHTML += html;}};
    Object.defineProperty(element, "innerHTML", {get() {return this._html;}, set(value) {
      this._html = value;
      if (id === "completed-missions" && value.includes('id="completed-mission-rows"')) get("completed-mission-rows")._html = "";
    }});
    elements.set(id, element);
  }
  return elements.get(id);
};
const sockets = [];
const timers = new Map();
class WebSocket {
  constructor(url) {this.url = url; sockets.push(this);}
  addEventListener(kind, fn) {this["on" + kind] = fn;}
  close() {this.closed = true; this.emitClose();}
  emitClose() {this.onclose();}
  emit(type, payload) {this.onmessage({data: JSON.stringify({message_type: type, payload})});}
}
let mode = "missions";
let lastUrl = "";
const mission = {status: "Active", name: "<b>Courier</b>", destination_system: "Sol", destination_station: "Galileo",
  target_faction: "<img src=x onerror=alert(1)>", expiry: "2026-12-02T12:00:00Z", reward: 12345};
Object.assign(globalThis, {URLSearchParams, Date, WebSocket, document: {getElementById: get},
  window: {EDCR_WEB_CONFIG: {defaultAccessToken: "default-token"}, location: {search: "?node=url-node", protocol: "https:", host: "fixture", origin: "http://fixture"},
    localStorage: {getItem() {return "saved-token";}, setItem() {}}, EDCRNode: {addTo(params) {params.set("node", "picked-node");}},
    setInterval() {}, setTimeout(fn, delay) {timers.set(1, {fn, delay}); return 1;},
    clearTimeout(id) {timers.delete(id);}},
  fetch: async url => {
    assert.match(url, /^\/api\/transport-missions\?/);
    lastUrl = url;
    if (mode === "error") return {ok: false, status: 502, json: async () => {throw new Error("must not parse error response");}};
    const missions = mode === "empty" ? [] : (mode === "many" || mode === "few")
      ? Array.from({length: mode === "few" ? 2 : 16}, (_, i) => ({...mission, status: "Completed", name: `Courier ${i}`})) : [mission];
    return {ok: true, status: 200, json: async () => ({missions})};
  }
});
await import(pathToFileURL("web/missions.js"));
const settle = () => new Promise(resolve => setImmediate(resolve));
(async () => {
  await settle(); await settle();
  assert.match(lastUrl, /access_token=saved-token/);
  assert.match(lastUrl, /node=picked-node/);
  const session = new URL(sockets[0].url);
  assert.equal(session.protocol, "wss:");
  assert.equal(session.pathname, "/session");
  assert.equal(session.searchParams.get("client_name"), "web-missions");
  assert.equal(session.searchParams.get("access_token"), "saved-token");
  assert.equal(session.searchParams.get("node"), "picked-node");
  sockets[0].emit("control_room.hydrate", {server_status: {input_target_summary: "Elite target"}});
  sockets[0].emit("event.connection_ready", {client_role: "active_operator"});
  assert.equal(get("target-label").textContent, "Elite target");
  assert.equal(get("role-label").textContent, "active operator");
  sockets[0].emitClose();
  assert.equal(get("role-label").textContent, "disconnected");
  assert.equal(timers.get(1).delay, 3000);
  const retry = timers.get(1).fn;
  timers.delete(1);
  retry();
  assert.equal(sockets.length, 2);
  sockets[0].emit("event.connection_ready", {client_role: "stale"});
  assert.equal(get("role-label").textContent, "disconnected");
  sockets[1].emit("event.connection_ready", {client_role: "observer"});
  assert.equal(get("role-label").textContent, "observer");
  assert.match(get("active-missions").innerHTML, /&lt;b&gt;Courier&lt;\/b&gt;/);
  assert.match(get("active-missions").innerHTML, /&lt;img src=x onerror=alert\(1\)&gt;/);
  assert.doesNotMatch(get("active-missions").innerHTML, /<img src=x/);
  mode = "empty";
  await get("refresh").click(); await settle();
  assert.match(get("mission-status").textContent, /No mission history found/);
  assert.match(get("active-missions").innerHTML, /No active missions/);
  mode = "many";
  await get("refresh").click(); await settle();
  assert.equal((get("completed-mission-rows").innerHTML.match(/<tr>/g) || []).length, 5);
  await get("completed-more").click();
  assert.equal((get("completed-mission-rows").innerHTML.match(/<tr>/g) || []).length, 15);
  await get("completed-more").click();
  assert.equal((get("completed-mission-rows").innerHTML.match(/<tr>/g) || []).length, 16);
  assert.equal(get("completed-more").hidden, true);
  mode = "many";
  await get("refresh").click(); await settle();
  assert.equal((get("completed-mission-rows").innerHTML.match(/<tr>/g) || []).length, 16);
  mode = "error";
  await get("refresh").click(); await settle();
  assert.match(get("mission-status").textContent, /Mission data unavailable: HTTP 502/);
  assert.equal((get("completed-mission-rows").innerHTML.match(/<tr>/g) || []).length, 16);
  mode = "few";
  await get("refresh").click(); await settle();
  assert.equal((get("completed-mission-rows").innerHTML.match(/<tr>/g) || []).length, 2);
  mode = "many";
  await get("refresh").click(); await settle();
  assert.equal((get("completed-mission-rows").innerHTML.match(/<tr>/g) || []).length, 5);
  get("access-token").value = "replacement";
  get("save-token").click(); await settle();
  assert.equal(sockets.length, 3);
  assert.equal(new URL(sockets[2].url).searchParams.get("access_token"), "replacement");
  get("access-token").value = "";
  get("save-token").click(); await settle();
  assert.equal(sockets.length, 3);
  assert.equal(sockets[2].closed, true);
  assert.equal(timers.size, 0);
})().catch(error => {console.error(error); process.exitCode = 1;});
"""
FLOW = NodeFlow(FLOW_SCRIPT, module=True)


if __name__ == "__main__":
    unittest.main()

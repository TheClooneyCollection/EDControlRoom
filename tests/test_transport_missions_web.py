import shutil
import subprocess
import unittest
from pathlib import Path


class TransportMissionsWebTests(unittest.TestCase):
    def test_page_copy_and_banner_match_mission_log(self):
        root = Path(__file__).resolve().parents[1]
        html = (root / "web" / "missions.html").read_text(encoding="utf-8")
        script = (root / "web" / "missions.js").read_text(encoding="utf-8")
        self.assertIn('class="banner"', html)
        self.assertIn("Active and completed Mission logs.", html)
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

    def test_missions_is_in_ship_group_after_carrier(self):
        root = Path(__file__).resolve().parents[1]
        nav = (root / "web" / "nav.js").read_text(encoding="utf-8")
        haul, ship = nav.split('label: "Ship"', 1)
        ship = ship.split('label: "Setup"', 1)[0]
        self.assertNotIn('href: "/missions"', haul)
        self.assertIn('href: "/missions"', ship)
        self.assertLess(
            ship.index('href: "/fleet-carrier"'), ship.index('href: "/missions"')
        )

    @unittest.skipUnless(
        shutil.which("node"), "Node.js is needed for the browser fixture"
    )
    def test_page_escapes_renders_incrementally_and_keeps_rows_on_http_error(self):
        script = r"""
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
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
const context = vm.createContext({URLSearchParams, Date, WebSocket, document: {getElementById: get},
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
vm.runInContext(fs.readFileSync("web/missions.js", "utf8"), context);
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
  timers.get(1).fn();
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
  assert.match(get("mission-status").textContent, /No courier or data courier missions found/);
  assert.match(get("active-missions").innerHTML, /No active transport missions/);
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
        result = subprocess.run(
            [shutil.which("node"), "-e", script],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()

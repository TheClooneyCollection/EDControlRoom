from pathlib import Path
import shutil
import subprocess
import unittest


class TransportMissionsWebTests(unittest.TestCase):
    def test_page_copy_and_banner_match_mission_log(self):
        root = Path(__file__).resolve().parents[1]
        html = (root / "web" / "missions.html").read_text(encoding="utf-8")
        script = (root / "web" / "missions.js").read_text(encoding="utf-8")
        self.assertIn('class="banner"', html)
        self.assertIn("Active and completed Mission logs.", html)
        self.assertNotIn("Enter and save an access token to view mission history.", html + script)

    @unittest.skipUnless(shutil.which("node"), "Node.js is needed for the browser fixture")
    def test_page_escapes_renders_incrementally_and_keeps_rows_on_http_error(self):
        script = r'''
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
let mode = "missions";
let lastUrl = "";
const mission = {status: "Active", name: "<b>Courier</b>", destination_system: "Sol", destination_station: "Galileo",
  target_faction: "<img src=x onerror=alert(1)>", expiry: "2026-12-02T12:00:00Z", reward: 12345};
const context = vm.createContext({URLSearchParams, Date, document: {getElementById: get},
  window: {EDCR_WEB_CONFIG: {defaultAccessToken: "default-token"}, location: {search: "", host: "fixture", origin: "http://fixture"},
    localStorage: {getItem() {return "saved-token";}, setItem() {}}, EDCRNode: {addTo() {}}, setInterval() {}},
  fetch: async url => {
    assert.match(url, /^\/api\/transport-missions\?/);
    lastUrl = url;
    if (mode === "error") return {ok: false, status: 502, json: async () => {throw new Error("must not parse error response");}};
    const missions = mode === "empty" ? [] : mode === "many"
      ? Array.from({length: 16}, (_, i) => ({...mission, status: "Completed", name: `Courier ${i}`})) : [mission];
    return {ok: true, status: 200, json: async () => ({missions})};
  }
});
vm.runInContext(fs.readFileSync("web/missions.js", "utf8"), context);
const settle = () => new Promise(resolve => setImmediate(resolve));
(async () => {
  await settle(); await settle();
  assert.match(lastUrl, /access_token=saved-token/);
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
})().catch(error => {console.error(error); process.exitCode = 1;});
'''
        result = subprocess.run(
            [shutil.which("node"), "-e", script],
            cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()

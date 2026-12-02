"""Config page: read, edit, save and reopen the selected node's key timings."""

import shutil
import tomllib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tests.node_flow import NodeFlow
from tests.shared_loop import TestClient
from tests.test_hub import TOKEN, server

PAGE = {"access_token": TOKEN}
FIELD = "hold.minimum_action_seconds"


class InputTimingPageTests(unittest.TestCase):
    def test_edit_preserves_other_config_and_reopens_exact_values(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "config.toml"
            path.write_text(
                "# operator note\n[controls.hold]\nminimum_action_seconds = 0.123456\n"
                '[control_room]\nhome_system = "Sol"\n',
                encoding="utf-8",
            )
            with TestClient(server(config_file=path)) as client:
                shown = client.get("/api/input-timing", params=PAGE).json()
                self.assertEqual(shown["configured"][FIELD], 0.123456)
                self.assertEqual(shown["configured"]["market.nav_delay_seconds"], 0.1)
                saved = client.post(
                    "/api/input-timing",
                    params=PAGE,
                    json={FIELD: 0.001, "market.nav_delay_seconds": 10},
                )
                self.assertEqual(saved.status_code, 200)
                self.assertTrue(saved.json()["restart_required"])
                self.assertEqual(saved.json()["configured"][FIELD], 0.001)
                self.assertEqual(
                    saved.json()["configured"]["market.nav_delay_seconds"], 10
                )
                self.assertEqual(
                    client.get("/api/input-timing", params=PAGE).json(), saved.json()
                )
                self.assertIn("Key timing", client.get("/config", params=PAGE).text)
            content = path.read_text(encoding="utf-8")
            self.assertIn("# operator note", content)
            self.assertEqual(
                tomllib.loads(content)["control_room"]["home_system"], "Sol"
            )

    def test_launch_retries_default_to_three_and_save_only_nonnegative_integers(self):
        field = "undock.launch_retry_attempts"
        with TemporaryDirectory() as directory:
            path = Path(directory) / "config.toml"
            with TestClient(server(config_file=path)) as client:
                shown = client.get("/api/input-timing", params=PAGE).json()
                self.assertEqual(shown["configured"][field], 3)
                for value in [0, 5]:
                    response = client.post(
                        "/api/input-timing", params=PAGE, json={field: value}
                    )
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.json()["configured"][field], value)
                    self.assertTrue(response.json()["restart_required"])
                    stored = tomllib.loads(path.read_text(encoding="utf-8"))[
                        "controls"
                    ]["undock"]["launch_retry_attempts"]
                    self.assertIs(type(stored), int)
                    self.assertEqual(stored, value)
                original = path.read_text(encoding="utf-8")
                for value in [True, False, 0.0, 3.0, 1.5, -1, "3", None]:
                    with self.subTest(value=value):
                        response = client.post(
                            "/api/input-timing", params=PAGE, json={field: value}
                        )
                        self.assertEqual(response.status_code, 400)
                        self.assertIn("integer", response.json()["detail"])
                        self.assertEqual(path.read_text(encoding="utf-8"), original)
                self.assertEqual(
                    client.get("/api/input-timing", params=PAGE).json()["configured"][
                        field
                    ],
                    5,
                )

    def test_invalid_updates_leave_file_untouched_and_auth_is_required(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "config.toml"
            original = "[controls.hold]\nminimum_action_seconds = 0.2\n"
            path.write_text(original, encoding="utf-8")
            with TestClient(server(config_file=path)) as client:
                for body in (
                    {FIELD: value} for value in [0, -1, 0.0001, 11, True, "0.2", None]
                ):
                    with self.subTest(body=body):
                        self.assertEqual(
                            client.post(
                                "/api/input-timing", params=PAGE, json=body
                            ).status_code,
                            400,
                        )
                for body in [{}, [], {"unknown": 1}, {FIELD: 1, "unknown": 2}]:
                    self.assertEqual(
                        client.post(
                            "/api/input-timing", params=PAGE, json=body
                        ).status_code,
                        400,
                    )
                for method in ["GET", "POST"]:
                    self.assertEqual(
                        client.request(method, "/api/input-timing").status_code, 401
                    )
                self.assertEqual(
                    client.post(
                        "/api/input-timing", params=PAGE, content="{"
                    ).status_code,
                    400,
                )
            self.assertEqual(path.read_text(encoding="utf-8"), original)

    def test_unsupported_toml_layout_is_reported_without_corrupting_file(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "config.toml"
            original = "[controls.hold]\nminimum_action_seconds=0.2\n"
            path.write_text(original, encoding="utf-8")
            with TestClient(server(config_file=path)) as client:
                response = client.post(
                    "/api/input-timing", params=PAGE, json={FIELD: 0.3}
                )
                self.assertEqual(response.status_code, 400)
            self.assertEqual(path.read_text(encoding="utf-8"), original)

    def test_no_config_file_reports_unavailable(self):
        with TestClient(server()) as client:
            self.assertEqual(
                client.get("/api/input-timing", params=PAGE).status_code, 503
            )
            self.assertEqual(
                client.post(
                    "/api/input-timing", params=PAGE, json={FIELD: 1}
                ).status_code,
                503,
            )

    def test_non_finite_numbers_and_write_failure_are_reported(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "config.toml"
            with TestClient(server(config_file=path)) as client:
                for literal in ["NaN", "Infinity", "-Infinity", "1e999"]:
                    response = client.post(
                        "/api/input-timing",
                        params=PAGE,
                        content='{"hold.minimum_action_seconds":' + literal + "}",
                    )
                    self.assertEqual(response.status_code, 400)
                self.assertFalse(path.exists())
            with TestClient(server(config_file=Path(directory))) as client:
                self.assertEqual(
                    client.get("/api/input-timing", params=PAGE).status_code, 500
                )
                self.assertEqual(
                    client.post(
                        "/api/input-timing", params=PAGE, json={FIELD: 1}
                    ).status_code,
                    500,
                )

    def test_browser_saves_to_selected_node_and_keeps_edits_on_error(self):
        if not shutil.which("node"):
            self.skipTest("Node.js is needed for the browser fixture")
        BROWSER_RUN.assert_passes(self)


BROWSER_FLOW = r"""
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const elements = new Map();
const get = id => {
  if (!elements.has(id)) elements.set(id, {value: '', innerHTML: '', textContent: '',
    addEventListener(k, fn) {this[k] = fn;}});
  return elements.get(id);
};
const requests = [];
let failure = false;
let valid = true;
const input = {dataset: {timing: 'hold.minimum_action_seconds'}, value: '0.123456', reportValidity() {return valid;}};
const retryInput = {dataset: {timing: 'undock.launch_retry_attempts'}, value: '0', reportValidity() {return true;}};
Object.assign(globalThis, {URL, URLSearchParams,
  document: {getElementById: get, querySelectorAll: selector => selector === '[data-timing]' ? [input, retryInput] : []},
  window: {location: {search: '', origin: 'http://fixture'}, localStorage: {getItem() {return '';}, setItem() {}, removeItem() {}},
    EDCRNode: {addTo(params) {params.set('node', 'peer');}}},
  fetch: async (url, options) => {
    requests.push({url, options});
    if (url.pathname !== '/api/input-timing') return {ok: false, json: async () => ({detail: 'No trip model'})};
    return {ok: !failure, json: async () => failure ? {detail: 'Node is offline'} : {
      fields: [{name: 'hold.minimum_action_seconds', label: 'Key press duration'}, {name: 'undock.launch_retry_attempts', label: 'Launch retries (0 disables)', integer: true}],
      configured: {'hold.minimum_action_seconds': 0.123456, 'undock.launch_retry_attempts': 3}, min_seconds: 0.001, max_seconds: 10}};
  }
});
await import(pathToFileURL('web/config.js'));
const settle = () => new Promise(resolve => setImmediate(resolve));
(async () => {
  await settle();
  assert.match(get('input-timing-rows').innerHTML, /0.123456/);
  assert.match(get('input-timing-rows').innerHTML, /step="1"[\s\S]*min="0"/);
  assert.equal(get('input-timing-save').disabled, false);
  await get('input-timing-save').click();
  const saved = requests.at(-1);
  assert.equal(saved.url.searchParams.get('node'), 'peer');
  assert.equal(saved.options.method, 'POST');
  assert.equal(JSON.parse(saved.options.body)['hold.minimum_action_seconds'], 0.123456);
  assert.equal(JSON.parse(saved.options.body)['undock.launch_retry_attempts'], 0);
  assert.match(get('input-timing-status').textContent, /Restart/);
  valid = false;
  const count = requests.length;
  await get('input-timing-save').click();
  assert.equal(requests.length, count);
  valid = true;
  failure = true;
  await get('input-timing-save').click();
  assert.equal(get('input-timing-status').textContent, 'Node is offline');
  assert.equal(input.value, '0.123456');
  assert.equal(get('input-timing-save').disabled, false);
  await import(pathToFileURL('web/config.js') + '?reload');
  await settle();
  assert.equal(get('input-timing-save').disabled, true);
  assert.equal(get('input-timing-rows').innerHTML, '');
})().catch(error => { console.error(error); process.exit(1); });
"""
BROWSER_RUN = NodeFlow(BROWSER_FLOW, module=True)

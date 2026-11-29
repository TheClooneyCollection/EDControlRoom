"""EDDN banner flows through the shipped browser module's DOM and HTTP boundaries."""
from pathlib import Path
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which("node"), "Node is required for web behavior checks")
class EddnStatusWebTests(unittest.TestCase):
    def test_off_snapshot_peer_enable_failure_and_retry(self):
        result = subprocess.run(
            [shutil.which("node"), "-e", WEB_FLOW],
            cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


WEB_FLOW = r'''
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const elements = {};
for (const id of ['eddn-banner', 'eddn-message', 'eddn-enable', 'eddn-error']) {
  elements[id] = {hidden: true, textContent: '', dataset: {}, handlers: {},
    addEventListener(type, fn) {this.handlers[type] = fn;}};
}
let status = {snapshot: {mode: 'off'}, store: {markets: 0}};
let failure = null;
let unavailable = false;
const requests = [];
let observed;
const window = {dispatchEvent: event => {observed = event.detail;}, location: new URL('http://test/haul?node=peer'),
  EDCR_WEB_CONFIG: {authQueryParameterName: 'token'}};
vm.runInNewContext(fs.readFileSync('web/eddn-status.js', 'utf8'), {
  window, URL, CustomEvent: function(type, init) {this.detail = init.detail;}, document: {getElementById: id => elements[id]},
  fetch: async (url, options) => {
    requests.push({url, ...options});
    if (unavailable) throw Error('offline');
    if (options.method === 'POST' && failure) return {ok: false, json: async () => ({message: failure})};
    return {ok: true, json: async () => status};
  }
});
const banner = elements['eddn-banner'], message = elements['eddn-message'];
const button = elements['eddn-enable'], error = elements['eddn-error'];
const client = window.EDCREddnStatus.create({accessToken: () => 'secret'});
(async () => {
  await client.refresh();
  assert.equal(banner.hidden, false); assert.equal(button.hidden, false);
  assert.match(message.textContent, /Searching needs EDDN/);
  assert.equal(requests[0].url.pathname, '/api/eddn-status');
  assert.equal(requests[0].url.searchParams.get('token'), 'secret');
  assert.equal(requests[0].url.searchParams.has('node'), false);
  for (const snapshot of [{mode: 'off'}, {mode: 'startup'}]) {
    status = {snapshot, store: {markets: snapshot.mode === 'off' ? 12 : 0}};
    await client.refresh();
    assert.match(message.textContent, /Snapshot only, no live updates/);
  }
  status = {hub: '<Hub>', store: {markets: 0}, snapshot: {mode: 'off'}};
  await client.refresh();
  assert.equal(button.hidden, true);
  assert.match(message.textContent, /off on hub <Hub>/);
  assert.match(message.textContent, /Enable it on the hub/);
  status = {store: {markets: 0}, snapshot: {mode: 'off'}};
  await client.refresh();
  for (failure of ['Enable EDDN on the hub', 'No configuration file', 'Permission denied']) {
    await button.handlers.click();
    assert.match(error.textContent, new RegExp(failure));
    assert.equal(button.disabled, false); assert.equal(banner.hidden, false);
  }
  failure = null;
  status = {...status, listener: {connected: false}};
  await button.handlers.click();
  assert.equal(banner.hidden, true); assert.equal(error.textContent, '');
  assert.equal(observed, status);
  assert.equal(requests.at(-1).method, 'POST');
  assert.equal(requests.at(-1).url.pathname, '/api/eddn');
  assert.equal(requests.at(-1).body, undefined);
  assert.equal(requests.at(-1).url.searchParams.get('token'), 'secret');
  unavailable = true;
  await assert.rejects(client.refresh(), /offline/);
  assert.equal(banner.hidden, false); assert.equal(button.hidden, true);
  assert.match(message.textContent, /status unavailable: offline/);
  unavailable = false;
  await client.refresh(); assert.equal(banner.hidden, true);
  for (const [page, script] of [['haul-v1.html', 'haul-ui.js'], ['routes.html', 'routes.js']]) {
    const html = fs.readFileSync('web/' + page, 'utf8');
    assert.ok(html.indexOf('/assets/eddn-status.js') < html.indexOf('/assets/' + script));
    assert.match(html, /id="eddn-banner"/);
  }
})().catch(error => {console.error(error); process.exitCode = 1;});
'''

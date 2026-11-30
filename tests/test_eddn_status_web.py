"""EDDN banner flows through the shipped browser module's DOM and HTTP boundaries."""
from pathlib import Path
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which("node"), "Node is required for web behavior checks")
class EddnStatusWebTests(unittest.TestCase):
    def test_database_export_import_confirmation_errors_and_retry(self):
        result = subprocess.run(
            [shutil.which("node"), "-e", DATABASE_FLOW],
            cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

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
    status = {snapshot, store: {markets: 12}};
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


DATABASE_FLOW = r'''
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync('web/routes.html', 'utf8');
const elements = {};
for (const match of html.matchAll(/<[^>]+id="(eddn-[^"]+)"[^>]*>/g)) {
  elements[match[1]] = {hidden: /\bhidden\b/.test(match[0]), checked: /\bchecked\b/.test(match[0]),
    textContent: '', dataset: {}, handlers: {}, files: [], clicks: 0,
    click() { this.clicks++; }, addEventListener(type, fn) {this.handlers[type] = fn;}};
}
assert.match(html, /Merge this file into the market database\? Newer local markets are kept, and a backup is written first\./);
assert.match(html, /type="file" id="eddn-import-file" accept=".gz" hidden/);
const el = id => elements['eddn-' + id];
let status = {database_io: true, listener: {}, store: {markets: 0}};
const requests = [], downloads = [], revoked = [];
let failure = null, offline = false, release;
const observedProgress = [];
let pause = false, observed, statusOffline = false;
const summary = {imported: {markets: 1, prices: 2, systems: 3, stations: 4, carriers: 5, services: 6},
  skipped_old: 7, backup: 'data/markets.pre-import.bak', duration_s: 1.25};
let blob = null;
class BrowserBlob {constructor(chunks, options) {this.chunks = chunks; this.options = options; blob = this;}}
class BrowserURL extends URL {}
BrowserURL.createObjectURL = value => {assert.equal(value, blob); return 'blob:snapshot';};
BrowserURL.revokeObjectURL = value => revoked.push(value);
const timers = [], cleared = [], uploads = [];
let clock = 0, contentLength = '3145728';
class FakeXHR {
  constructor() {this.upload = {}; this.headers = {}; uploads.push(this);}
  open(method, url) {this.method = method; this.url = new URL(url);}
  setRequestHeader(name, value) {this.headers[name] = value;}
  async send(body) {
    this.body = body;
    if (pause) await new Promise(resolve => {release = resolve;});
    if (offline) return this.onerror();
    this.upload.onprogress({lengthComputable: true, loaded: 1572864, total: 3145728});
    this.upload.onprogress({lengthComputable: false});
    this.upload.onload();
    if (failure) {
      this.status = failure.code;
      this.responseText = failure.plainText ? 'Unexpected token' : JSON.stringify(failure.body);
    } else {
      this.status = 200; this.responseText = JSON.stringify(summary);
    }
    this.onload();
  }
}
const window = {location: new URL('http://test/routes?node=peer'),
  EDCR_WEB_CONFIG: {authQueryParameterName: 'token'},
  dispatchEvent: event => {observed = event.detail;}};
vm.runInNewContext(fs.readFileSync('web/eddn-status.js', 'utf8'), {
  window, URL: BrowserURL, Blob: BrowserBlob, XMLHttpRequest: FakeXHR, setTimeout: fn => fn(),
  setInterval: fn => {timers.push(fn); return timers.length;}, clearInterval: id => cleared.push(id),
  Date: {now: () => clock},
  CustomEvent: function(type, init) {this.detail = init.detail;},
  document: {getElementById: id => elements[id], body: {appendChild() {}},
    createElement: tag => {assert.equal(tag, 'a'); return {
      click() {downloads.push({href: this.href, download: this.download});}, remove() {}
    };}},
  fetch: async (url, options) => {
    requests.push({url, ...options});
    if (pause) await new Promise(resolve => {release = resolve;});
    if (offline || (statusOffline && url.pathname === '/api/eddn-status')) throw Error('offline');
    if (failure && url.pathname === '/api/eddn-export') return {ok: false, status: failure.code, json: async () => {
      if (failure.plainText) throw new SyntaxError('Unexpected token');
      return failure.body;
    }};
    if (url.pathname === '/api/eddn-export') {
      const chunks = [{length: 1048576}, {length: 2097152}];
      return {ok: true, body: {getReader: () => ({read: async () => {
        if (pause) await new Promise(resolve => {release = resolve;});
        const value = chunks.shift();
        if (value) observedProgress.push(el('database-result').textContent);
        return value ? {done: false, value} : {done: true};
      }})},
        headers: {get: name => name === 'Content-Length' ? contentLength : (assert.equal(name, 'Content-Disposition'),
          'attachment; filename="markets-20261130.sqlite3.gz"')}};
    }
    return {ok: true, json: async () => status};
  }
});
const client = window.EDCREddnStatus.create({accessToken: () => 'secret'});
const click = id => el(id).handlers.click();
const file = {name: '<market>.sqlite3.gz'};
function chooseFile() {
  el('import-file').files = [file];
  el('import-file').handlers.change();
}
(async () => {
  assert.equal(el('database').hidden, true);
  for (const availability of [false, undefined, true]) {
    status.database_io = availability;
    await client.refresh();
    assert.equal(el('database').hidden, availability !== true);
  }
  assert.equal(el('export-services').checked, true);
  for (const include of [true, false]) {
    el('export-services').checked = include;
    pause = true;
    const exporting = click('export');
    assert.equal(el('export').textContent, 'Exporting…');
    assert.equal(el('database-result').textContent, 'Preparing file... 0:00');
    observedProgress.length = 0;
    assert.equal(el('import').disabled, true);
    const count = requests.length;
    await click('export'); await click('import');
    assert.equal(requests.length, count);
    pause = false; release(); await exporting;
    assert.equal(observedProgress[1], 'Downloading 1.0 / 3.0 MB');
    assert.equal(el('database-result').textContent, 'Exported markets-20261130.sqlite3.gz');
    assert.equal(cleared.length, timers.length);
    assert.equal(requests.at(-1).url.searchParams.get('services'), include ? '1' : '0');
    assert.equal(downloads.at(-1).download, 'markets-20261130.sqlite3.gz');
    assert.equal(downloads.at(-1).href, 'blob:snapshot');
    assert.equal(blob.chunks.length, 2);
    assert.equal(el('export').disabled, false);
  }
  assert.equal(revoked.length, 2);
  await click('import');
  assert.equal(el('import-file').clicks, 1);
  const before = requests.length;
  chooseFile();
  assert.equal(el('import-confirm').hidden, false);
  assert.equal(el('import-name').textContent, file.name);
  assert.equal(el('import-file').value, '');
  assert.equal(requests.length, before);
  await click('import-cancel'); await click('import-merge');
  assert.equal(requests.length, before);
  assert.equal(el('import-confirm').hidden, true);
  chooseFile();
  for (failure of [
    {code: 400, body: {message: 'Invalid gzip'}},
    {code: 409, body: {message: 'An import or export is already running'}},
    {code: 413, body: {detail: 'File too large'}},
    {code: 503, body: {}},
  ]) {
    await click('import-merge');
    assert.equal(el('database-error').hidden, false);
    assert.match(el('database-error').textContent,
      new RegExp(failure.body.message || failure.body.detail || 'HTTP 503'));
    assert.equal(el('import-confirm').hidden, false);
    assert.equal(el('import').disabled, false);
  }
  await click('export');
  assert.match(el('database-error').textContent, /HTTP 503/);
  for (const code of [500, 413]) {
    failure = {code, plainText: true};
    await click('export');
    assert.equal(el('database-error').textContent, `Could not export market database: HTTP ${code}`);
    assert.equal(el('export').disabled, false);
    await click('import-merge');
    assert.equal(el('database-error').textContent, `Could not import market database: HTTP ${code}`);
    assert.equal(el('import').disabled, false);
  }
  failure = null;
  offline = true;
  await click('export');
  assert.match(el('database-error').textContent, /offline/);
  await click('import-merge');
  assert.equal(el('database-error').textContent, 'Could not import market database: network error');
  assert.equal(el('database-result').textContent, '');
  offline = false;
  pause = true;
  const importing = click('import-merge');
  assert.equal(el('import').textContent, 'Importing…');
  assert.equal(el('export').disabled, true);
  assert.equal(el('import-cancel').disabled, true);
  const upload = uploads.at(-1);
  assert.equal(el('database-result').textContent, 'Uploading 0%');
  assert.equal(upload.body, file);
  assert.equal(upload.headers['Content-Type'], 'application/gzip');
  assert.equal(upload.method, 'POST');
  assert.equal(upload.url.pathname, '/api/eddn-import');
  assert.equal(upload.url.searchParams.get('token'), 'secret');
  const timersBefore = timers.length;
  status = {...status, store: {markets: 1}};
  pause = false; release(); await importing;
  assert.equal(timers.length, timersBefore + 1);
  assert.equal(cleared.length, timers.length);
  assert.equal(requests.at(-1).url.pathname, '/api/eddn-status');
  assert.equal(observed.store.markets, 1);
  assert.equal(el('import-confirm').hidden, true);
  assert.equal(el('database-error').hidden, true);
  assert.equal(el('import').textContent, 'Import');
  assert.equal(el('export').disabled, false);
  for (const text of ['1 markets', '2 prices', '3 systems', '4 stations', '5 carriers',
    '6 station services', 'Skipped too old: 7', summary.backup, '1.3 s']) {
    assert.ok(el('database-result').textContent.includes(text), text);
  }
  for (const request of requests) {
    assert.equal(request.url.searchParams.get('token'), 'secret');
    assert.equal(request.url.searchParams.has('node'), false);
  }
  chooseFile();
  statusOffline = true;
  await click('import-merge');
  assert.equal(el('database').hidden, false);
  assert.match(el('database-result').textContent, /Imported 1 markets/);
  assert.match(el('database-error').textContent, /refresh EDDN status after import: offline/);
  statusOffline = false;
  status.database_io = false;
  await client.refresh();
  const count = requests.length;
  await click('export'); await click('import'); await click('import-merge');
  assert.equal(requests.length, count);
})().catch(error => {console.error(error); process.exitCode = 1;});
'''

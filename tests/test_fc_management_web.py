from pathlib import Path
import shutil
import subprocess
import unittest


class CarrierManagementPageTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js is needed for the browser fixture")
    def test_view_carrier_change_route_copy_and_recover_from_failure(self):
        script = r'''
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const elements = new Map();
const get = id => {
  if (!elements.has(id)) elements.set(id, {textContent: "", innerHTML: "", value: "", addEventListener(k, fn) {this[k] = fn;}, querySelectorAll() {return [];}});
  return elements.get(id);
};
const timers = new Map();
const requests = [];
const sockets = [];
let copied = "";
let failure = "";
let empty = false;
const carrier = {carrier_id: 1, name: '<script>unsafe</script>', callsign: 'ABC-123', system: 'Sol', body: 'Earth', located_at: 940,
  pending_jump: {system: 'A&B', body: 'A&B 1', departs_at: 1061},
  fuel: {fuel_level: 20, used_space: 9000, jump_range_curr: 100, jump_range_max: 500, read_at: 880, moved_since: true}};
let clock = 1000000;
class Socket {
  constructor(url) {this.url = url; sockets.push(this);}
  addEventListener(k, fn) {this[k] = fn;}
  close() {this.closeEvent?.();}
}
const context = vm.createContext({URL, URLSearchParams, Date: {now: () => clock}, WebSocket: Socket,
  navigator: {clipboard: {writeText: async text => {copied = text;}}},
  document: {getElementById: get},
  window: {EDCR_WEB_CONFIG: {defaultAccessToken: 'token'}, location: {search: '', host: 'fixture', origin: 'http://fixture', protocol: 'http:'},
    localStorage: {getItem() {return '';}, setItem() {}, removeItem() {}}, EDCRNode: {addTo(p) {p.set('node', 'peer');}},
    setInterval(fn, ms) {timers.set(ms, fn);}, setTimeout() {}, clearTimeout() {}},
  fetch: async url => {
    requests.push(url);
    const positions = url.pathname === '/api/fleet-carriers';
    const failed = failure === 'all' || (!positions && failure === 'targets');
    const rows = ['current', 'haul_from', 'haul_to'].filter(label => url.searchParams.has(label)).map(label => ({label, system: url.searchParams.get(label), distance_ly: 600, tritium: null, reason: 'No mass <known>', warnings: ['Over 500 Ly']}));
    return {ok: !failed, status: 503, json: async () => failed ? {detail: 'Hub offline'} : {carriers: empty ? [] : positions ? [carrier] : [{carrier_id: 1, targets: rows}]}};
  }
});
vm.runInContext(fs.readFileSync('web/fc-management.js', 'utf8'), context);
const settle = () => new Promise(resolve => setImmediate(resolve));
const hydrate = payload => sockets.at(-1).message({data: JSON.stringify({message_type: 'control_room.hydrate', payload})});
(async () => {
  await settle();
  const html = () => get('fleet-carrier-content').innerHTML;
  assert.match(sockets[0].url, /node=peer/);
  assert.match(html(), /&lt;script&gt;/);
  assert.doesNotMatch(html(), /<script>/);
  assert.match(html(), /1:01/);
  assert.match(html(), /numbers are stale/);
  assert.match(html(), /located 1 min ago/);
  hydrate({ship: {system: 'Current & Co'}});
  await settle();
  assert.match(html(), /No haul route selected on this node/);
  assert.match(html(), /Current &amp; Co/);
  assert.match(html(), /No mass &lt;known&gt;/);
  assert.match(html(), /Over 500 Ly/);
  assert.equal(requests.at(-1).searchParams.get('current'), 'Current & Co');
  assert.equal(requests.at(-1).searchParams.has('node'), false);
  hydrate({ship: {system: 'Sol'}, selected_trade_route: {from_system: 'A', to_system: 'B'}});
  await settle();
  assert.equal(requests.at(-1).searchParams.get('haul_to'), 'B');
  assert.match(html(), /Haul from/);
  assert.doesNotMatch(html(), /No haul route selected/);
  const button = {dataset: {copySystem: 'A&B'}, textContent: ''};
  await get('fleet-carrier-content').click({target: {closest: () => button}});
  assert.equal(copied, 'A&B');
  assert.equal(button.textContent, 'Copied');
  const jump = {dataset: {jump: '0'}, textContent: ''};
  get('fleet-carrier-content').querySelectorAll = () => [jump];
  clock = 1061000;
  timers.get(1000)();
  assert.match(jump.textContent, /Should have arrived at A&B/);
  failure = 'targets';
  await timers.get(60000)();
  assert.match(html(), /Targets unavailable: Hub offline/);
  assert.match(html(), /ABC-123/);
  failure = 'all';
  await timers.get(60000)();
  assert.equal(html(), '');
  assert.match(get('fleet-carrier-status').textContent, /Unavailable: Hub offline/);
  failure = '';
  carrier.fuel = null;
  carrier.pending_jump = null;
  await timers.get(60000)();
  assert.match(html(), /No CarrierStats yet/);
  assert.match(html(), /Idle/);
  empty = true;
  await timers.get(60000)();
  assert.match(html(), /CarrierBuy is needed/);
})().catch(error => {console.error(error); process.exitCode = 1;});
'''
        result = subprocess.run(
            [shutil.which("node"), "-e", script],
            cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

"""Route allegiance choices through the shipped page's DOM and HTTP boundaries."""
from pathlib import Path
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which("node"), "Node is required for web behavior checks")
class RoutesAllegianceWebTests(unittest.TestCase):
    def test_select_multiple_clear_keep_unknown_and_show_exclusions(self):
        result = subprocess.run([shutil.which("node"), "-e", FLOW],
                                cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


FLOW = r'''
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync('web/routes.html', 'utf8');
function element() {
  return {value: '', checked: false, disabled: false, innerHTML: '', textContent: '', dataset: {}, handlers: {},
    classList: {toggle() {}}, setAttribute() {}, addEventListener(type, fn) {this.handlers[type] = fn;}};
}
const elements = {};
for (const match of html.matchAll(/<[^>]+id="([^"]+)"[^>]*>/g)) elements[match[1]] = element();
const choices = [];
const addedLabels = [];
const group = elements['route-allegiances'];
const groupHtml = html.slice(html.indexOf('id="route-allegiances"'), html.indexOf('None selected:'));
for (const match of groupHtml.matchAll(/value="([^"]+)"/g)) choices.push({...element(), value: match[1]});
assert.deepEqual(choices.map(i => i.value), ['Federation', 'Empire', 'Alliance', 'Independent']);
group.querySelectorAll = () => choices;
group.appendChild = label => {
  addedLabels.push(label.innerHTML);
  choices.push({...element(), value: label.innerHTML.match(/value="([^"]+)"/)[1]});
};
const document = {getElementById: id => elements[id], createElement: element,
  querySelectorAll: selector => selector === '#route-allegiances input:checked' ? choices.filter(i => i.checked) : []};
const requests = [];
const station = {station: 'Port', system: 'Sol', type: 'CraterPort', allegiance: 'Federation', allegiance_source: 'system'};
let payload = {query: {view: 'global', jumps: 4, max_route_ly: 68.8, laden_jump_range_ly: 17.2, filters: {}},
  range_source: {source: 'laden', ship: 'Panther Mk II'}, markets_considered: 2, markets_left_out: {}, allegiances: ['PilotsFederation'],
  routes: [{station_1: station, station_2: {...station, type: 'Coriolis', allegiance: null}, trip_s: 600}]};
const window = {location: new URL('http://test/routes'), EDCR_WEB_CONFIG: {},
  localStorage: {getItem: () => null}, addEventListener() {}, setInterval() {}, clearInterval() {},
  EDCREddnStatus: {create: () => ({refresh: async () => {}})}, EDCRNode: {addTo() {}}};
vm.runInNewContext(fs.readFileSync('web/station-marker.js', 'utf8'), {window});
vm.runInNewContext(fs.readFileSync('web/routes.js', 'utf8'), {window, document, URL, URLSearchParams,
  performance: {now: () => 0}, fetch: async url => {requests.push(url); return {ok: true, json: async () => payload};}});
(async () => {
  await new Promise(setImmediate);
  assert.equal(requests.at(-1).searchParams.get('allegiances'), '');
  assert.equal(elements['route-laden-source'].textContent, '17.2 Ly laden, Panther Mk II');
  assert.equal(elements['route-laden'].value, '');
  assert.equal(requests.at(-1).searchParams.has('laden_jump_range_ly'), false);
  assert.ok(choices.some(i => i.value === 'PilotsFederation'));
  assert.match(elements['route-table'].innerHTML, /Federation \(system\)/);
  assert.match(elements['route-table'].innerHTML, /allegiance unknown/);
  assert.equal((elements['route-table'].innerHTML.match(/🪐/g) || []).length, 1);
  assert.match(elements['route-table'].innerHTML, /Surface station \(CraterPort\)/);
  for (const type of ['CraterOutpost', 'CraterPort', 'SurfaceStation', 'OnFootSettlement'])
    assert.match(window.EDCRStation.surfaceMark(type), /🪐/);
  for (const type of ['Coriolis', 'FleetCarrier', '', undefined])
    assert.equal(window.EDCRStation.surfaceMark(type), '');
  assert.match(window.EDCRStation.surfaceMark('<unsafe>"', true), /&lt;unsafe&gt;&quot;/);
  assert.equal(window.EDCRStation.surfaceMark('', false), '');
  choices[0].checked = true;
  choices[1].checked = true;
  payload.markets_left_out = {allegiance: 3};
  await group.handlers.change();
  assert.equal(requests.at(-1).searchParams.get('allegiances'), 'Federation,Empire');
  assert.equal(elements['route-allegiances-left-out'].textContent, '3 left out');
  assert.equal(choices.length, 5);
  choices.forEach(i => {i.checked = false;});
  choices[4].checked = true;
  await group.handlers.change();
  assert.equal(requests.at(-1).searchParams.get('allegiances'), 'PilotsFederation');
  choices[4].checked = false;
  payload.markets_left_out = {};
  payload.routes[0].station_1.allegiance = '<Empire>';
  await group.handlers.change();
  assert.equal(requests.at(-1).searchParams.get('allegiances'), '');
  assert.equal(elements['route-allegiances-left-out'].textContent, '');
  assert.match(elements['route-table'].innerHTML, /&lt;Empire&gt;/);
  payload.allegiances.push('x" onmouseover="y');
  payload.routes[0].station_1 = {...station, allegiance: 'Empire', allegiance_source: 'station'};
  await group.handlers.change();
  assert.equal(addedLabels.at(-1), '<input type="checkbox" value="x&quot; onmouseover=&quot;y"> x&quot; onmouseover=&quot;y');
  assert.match(elements['route-table'].innerHTML, /Empire/);
  assert.doesNotMatch(elements['route-table'].innerHTML, /Empire \(system\)/);
  elements['route-laden'].value = '40';
  payload.query.laden_jump_range_ly = 40;
  payload.range_source = {source: 'entered'};
  await elements['routes-search'].handlers.click();
  assert.equal(requests.at(-1).searchParams.get('laden_jump_range_ly'), '40');
  assert.equal(elements['route-laden-source'].textContent, '40.0 Ly entered');
  elements['route-laden'].value = '';
  elements['route-laden'].handlers.input({target: elements['route-laden']});
  assert.equal(elements['route-laden'].placeholder, '17.2 Ly laden, Panther Mk II');
  assert.equal(elements['route-laden-source'].textContent, '17.2 Ly laden, Panther Mk II');
  payload.query.laden_jump_range_ly = 22;
  payload.range_source = {source: 'configured'};
  await elements['routes-search'].handlers.click();
  assert.equal(requests.at(-1).searchParams.has('laden_jump_range_ly'), false);
  assert.equal(elements['route-laden-source'].textContent, '22.0 Ly configured');
  elements['route-laden'].value = '40';
  payload.query.laden_jump_range_ly = 40;
  payload.range_source = {source: 'entered'};
  await elements['routes-search'].handlers.click();
  elements['route-laden'].value = '';
  elements['route-laden'].handlers.input({target: elements['route-laden']});
  assert.equal(elements['route-laden'].placeholder, '22.0 Ly configured');
  assert.equal(elements['route-laden-source'].textContent, '22.0 Ly configured');
  payload.routes = [];
  payload.markets_left_out = {allegiance: 5};
  await group.handlers.change();
  assert.match(elements['route-table'].innerHTML, /No profitable round trips/);
  assert.equal(elements['route-allegiances-left-out'].textContent, '5 left out');
})().catch(error => {console.error(error); process.exitCode = 1;});
'''

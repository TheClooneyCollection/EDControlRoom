"""Standings handles empty journal history without retaining old permit rows."""

import unittest

from tests.node_flow import NodeFlow

WEB_FLOW = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const elements = {};
for (const id of ['current-system', 'standings-status', 'factions-updated',
  'reputation', 'factions', 'ranks', 'permits', 'access-token', 'save-token',
  'refresh', 'host-label', 'target-label', 'role-label', 'status-runtime',
  'status-journal', 'status-input-target', 'status-version']) {
  elements[id] = {textContent: '', innerHTML: '', value: '', handlers: {},
    addEventListener(type, fn) {this.handlers[type] = fn;}};
}
const window = {EDCR_WEB_CONFIG: {}, EDCRNode: {addTo() {}, id: () => ''},
  location: {search: '', host: 'test', origin: 'http://test'},
  setInterval() {}, setTimeout() {}, clearTimeout() {}};
const socket = {addEventListener() {}, close() {}};
let reply = {ok: true, json: async () => ({system: 'Sol', reputation: [],
  factions: [], ranks: [], permits: [{system: 'Sol', status: 'Confirmed'}]})};
let source = fs.readFileSync('web/standings.js', 'utf8');
source = source.replace(/^import .*;\r?\n/gm, '');
vm.runInNewContext(source, {window, document: {getElementById: id => elements[id]},
  URLSearchParams, AbortController, fetch: async () => reply,
  createSessionConnection: () => ({cancelRetry() {}, connect: () => socket, retry() {}}),
  sessionUrl: () => '', escapeHtml: value => String(value), WebSocket: function() {}});
(async () => {
  await new Promise(setImmediate);
  assert.match(elements.permits.innerHTML, /Sol/);
  reply = {ok: false, status: 404,
    json: async () => ({detail: 'No journal events for node new'})};
  await elements.refresh.handlers.click();
  assert.match(elements['standings-status'].textContent, /No journal events for node new/);
  assert.match(elements.permits.innerHTML, /No permits recorded yet/);
  assert.doesNotMatch(elements.permits.innerHTML, /Sol/);
  reply = {ok: false, status: 503,
    json: async () => ({detail: 'Cannot read journal history'})};
  await elements.refresh.handlers.click();
  assert.match(elements['standings-status'].textContent, /Cannot read journal history/);
})().catch(error => {console.error(error); process.exitCode = 1;});
"""


WEB_RUN = NodeFlow(WEB_FLOW)


class StandingsWebTests(unittest.TestCase):
    def test_empty_history_clears_stale_rows_and_shows_api_detail(self):
        WEB_RUN.assert_passes(self)

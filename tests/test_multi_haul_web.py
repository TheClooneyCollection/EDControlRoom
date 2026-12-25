import unittest

from tests.node_flow import NodeFlow


class MultiHaulWebTests(unittest.TestCase):
    def test_start_sends_pasted_route_and_shows_rejection_then_acceptance(self):
        START.assert_passes(self)


START = NodeFlow(
    r"""
const assert = require('node:assert/strict');
const html = require('node:fs').readFileSync('web/multi-haul.html', 'utf8');
const elements = Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(m => [
  m[1], {value: '', addEventListener(type, handler) { this[type] = handler; }}
]));
globalThis.document = {getElementById: id => elements[id], querySelectorAll: () => []};
globalThis.window = {
  location: new URL('http://localhost/?access_token=test'),
  localStorage: {getItem: () => null}, EDCRNode: {addTo() {}},
  setTimeout, clearTimeout
};
const sent = [];
let receive;
globalThis.WebSocket = class {
  static OPEN = 1;
  readyState = 1;
  addEventListener(type, handler) { if (type === 'message') receive = handler; }
  send(data) { sent.push(JSON.parse(data)); }
};
await import('./web/multi-haul.js');
const button = elements['start-multi-haul'], status = elements['multi-start-status'];
const start = () => button.click({currentTarget: button});
elements['multi-search-form'].submit({preventDefault() {}});
await start();
assert.equal(sent.length, 0);
assert.match(status.textContent, /Paste route JSON/);
const source = JSON.stringify({job: 'trip', state: 'completed', status: 'ok', result: [{
  source: {system: 'Sol', station: 'Galileo'}, destination: {system: 'Lave', station: 'Lave Station'},
  commodities: [{name: 'Gold', amount: 10}]
}]});
elements['multi-source'].value = source;
for (const [type, payload, expected] of [
  ['response.error', {error_message: 'Busy'}, 'Busy'],
  ['response.success', {message_text: 'Accepted'}, 'Accepted']
]) {
  const pending = start();
  const message = sent.at(-1);
  assert.equal(message.message_type, 'command.dispatch_multi_leg_haul');
  assert.deepEqual(message.payload.params, {source});
  assert.ok(button.disabled);
  receive({data: JSON.stringify({message_type: type, correlation_message_id: message.message_id, payload})});
  await pending;
  assert.equal(status.textContent, expected);
  assert.equal(button.disabled, false);
}
""",
    module=True,
)

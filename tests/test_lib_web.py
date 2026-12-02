import unittest

from tests.node_flow import NodeFlow


class SharedWebLibraryTests(unittest.TestCase):
    def test_format_labels_and_cancel_or_run_session_retries(self):
        FLOW.assert_passes(self)


FLOW = NodeFlow(
    r"""
const assert = require('node:assert/strict');
const {escapeHtml} = await import(pathToFileURL('web/lib/dom.js'));
const {formatCredits, formatCompactCredits, roleLabel, serverVersionLabel, numberLabel, ageLabel}
  = await import(pathToFileURL('web/lib/format.js'));
const {createSessionConnection, sessionUrl} = await import(pathToFileURL('web/lib/socket.js'));
for (const [value, expected] of [[null, ''], [0, '0'], [`&<>"'`, '&amp;&lt;&gt;&quot;&#39;']]) {
  assert.equal(escapeHtml(value), expected);
}
assert.equal(formatCredits(1200), `${(1200).toLocaleString()} CR`);
for (const [value, expected] of [[0, '0 CR'], [999, '999 CR'], [1200, '1.2k CR'],
  [1200000, '1.2m CR'], [-1250000000, '-1.25b CR']]) assert.equal(formatCompactCredits(value), expected);
assert.equal(roleLabel('active_operator'), 'active operator');
assert.equal(roleLabel(null), 'observer');
assert.equal(serverVersionLabel('', 'abc'), '-');
assert.equal(serverVersionLabel('1.2', 'abc'), '1.2 (abc)');
assert.equal(numberLabel(null), '?');
for (const [value, expected] of [[null, 'unknown'], [59, '0 min'], [3600, '1 h'], [172800, '2 d']]) {
  assert.equal(ageLabel(value), expected);
}
const params = new URLSearchParams({client_name: 'web-test', access_token: 'a&b', node: 'peer'});
const url = sessionUrl(params, {protocol: 'https:', host: 'fixture:8080'});
assert.equal(new URL(url).protocol, 'wss:');
assert.equal(new URL(url).pathname, '/session');
assert.equal(new URL(url).searchParams.get('access_token'), 'a&b');
assert.equal(new URL(url).searchParams.get('node'), 'peer');
assert.match(sessionUrl(params, {protocol: 'http:', host: 'fixture'}), /^ws:/);
const pending = new Map();
const opened = [];
let next = 0;
const connection = createSessionConnection({
  openSocket: url => {const socket = {url}; opened.push(socket); return socket;},
  schedule: (fn, delay) => {const id = next++; pending.set(id, {fn, delay}); return id;},
  cancel: id => pending.delete(id),
});
assert.equal(connection.connect(url).url, url);
connection.retry(() => connection.connect(url), 3000);
assert.equal(connection.retryPending, true);
connection.cancelRetry();
assert.equal(pending.size, 0);
assert.equal(connection.retryPending, false);
connection.retry(() => {
  assert.equal(connection.retryPending, false);
  connection.connect(url);
}, 1000);
assert.equal(pending.get(1).delay, 1000);
pending.get(1).fn();
assert.equal(opened.length, 2);
assert.equal(connection.retryPending, false);
// A failed reconnect may schedule another retry; that new retry stays pending.
connection.retry(() => {
  connection.connect(url);
  connection.retry(() => connection.connect(url), 3000);
}, 1000);
pending.get(2).fn();
assert.equal(opened.length, 3);
assert.equal(connection.retryPending, true);
connection.cancelRetry();
assert.equal(pending.has(3), false);
assert.equal(connection.retryPending, false);
""",
    module=True,
)

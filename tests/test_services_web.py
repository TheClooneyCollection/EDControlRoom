import unittest

from tests.node_flow import NodeFlow


class ServicesWebTests(unittest.TestCase):
    def test_search_custom_service_and_escape_station_results(self):
        FLOW.assert_passes(self)


FLOW = NodeFlow(
    r"""
const assert = require("node:assert/strict");
const elements = new Map();
const get = id => {
  if (!elements.has(id)) elements.set(id, {value: "", textContent: "", innerHTML: "", options: [],
    addEventListener(type, fn) {this[type] = fn;}});
  return elements.get(id);
};
const requests = [];
let ok = true;
Object.assign(globalThis, {
  document: {getElementById: get},
  window: {location: {search: "?service=custom-service&node=peer", origin: "http://fixture"},
    localStorage: {getItem: () => "", setItem() {}}, EDCRNode: {choose() {}, addTo(p) {p.set("node", "peer");}}},
  fetch: async url => {requests.push(url); return {ok, json: async () => ok ? {
    service: "custom-service", total: 1, hub_known: 2, query: {reference_system: "Sol", radius_ly: 100, pad: "L"},
    stations: [{station_name: '<img src="x">', system_name: "A&B", station_type: "Port", source: "hub"}],
    hidden: {carrier: 3}, spansh: {error: "Timed out"}
  } : {detail: "Hub offline"}};}
});
await import(pathToFileURL("web/services.js"));
const settle = () => new Promise(setImmediate);
await settle();
assert.equal(get("service").value, "custom");
assert.equal(get("custom-service").value, "custom-service");
assert.equal(get("custom-service-field").hidden, false);
assert.equal(requests[0].searchParams.get("node"), "peer");
assert.match(get("results").innerHTML, /&lt;img src=&quot;x&quot;&gt;/);
assert.match(get("results").innerHTML, /A&amp;B/);
assert.match(get("hidden-counts").textContent, /3 carriers hidden/);
assert.equal(get("spansh-status").textContent, "Spansh: Timed out");
get("radius_ly").value = "200";
get("services-form").submit({preventDefault() {}});
await settle();
assert.equal(requests.at(-1).searchParams.get("radius_ly"), "200");
ok = false;
get("services-form").submit({preventDefault() {}});
await settle();
assert.equal(get("results").innerHTML, "");
assert.match(get("results-status").textContent, /Hub offline/);
assert.equal(get("search").disabled, false);
""",
    module=True,
)

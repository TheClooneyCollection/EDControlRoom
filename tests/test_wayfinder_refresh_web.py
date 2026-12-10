import unittest

from tests.node_flow import NodeFlow


class WayfinderRefreshWebTests(unittest.TestCase):
    def test_manual_refresh_waits_for_inflight_fetch_and_shows_new_mission(self):
        FLOW.assert_passes(self)


FLOW = NodeFlow(
    r"""
const assert = require("node:assert/strict");
const elements = new Map();
const get = id => {
  if (!elements.has(id)) elements.set(id, {
    value: "", textContent: "", innerHTML: "", disabled: false,
    addEventListener(kind, callback) { this[kind] = callback; },
  });
  return elements.get(id);
};
const requests = [];
let socket;
class WebSocket {
  constructor() { socket = this; }
  addEventListener(kind, callback) { this[kind] = callback; }
}
Object.assign(globalThis, {
  document: { getElementById: get }, WebSocket,
  window: {
    EDCR_WEB_CONFIG: { defaultAccessToken: "test-token" },
    location: { search: "", protocol: "http:", host: "localhost", origin: "http://localhost" },
    localStorage: { getItem() { return null; } },
    EDCRNode: { addTo() {} },
    setTimeout() { return 1; }, clearTimeout() {}, setInterval() {},
  },
  fetch: (url, options) => new Promise(resolve => requests.push({ url, options, resolve })),
});
await import(pathToFileURL("web/wayfinder.js"));
assert.equal(requests.length, 1);
socket.message({ data: JSON.stringify({ message_type: "control_room.hydrate", payload: {
  ship: {}, routine: { routine_active: true, active_routine_name: "mission_route",
    haul_paused: true, mission_route_at_stop: true,
    mission_route_stops: [{ system: "Old", station: "Port" }] },
} }) });
const clicked = get("refresh").click();
assert.equal(requests.length, 1);
const reply = missions => ({ ok: true, json: async () => ({ missions,
  route_estimate: { origin: "Tum", coordinates: {
    tum: { x: 0, y: 0, z: 0 }, old: { x: 20, y: 0, z: 0 },
    new: { x: 2, y: 0, z: 0 },
  }, station_distances_ls: {} },
  ship_estimate: { laden_jump_range_ly: 10 },
}) });
requests[0].resolve(reply([]));
await new Promise(resolve => setImmediate(resolve));
assert.equal(requests.length, 2);
assert.equal(requests[1].options.cache, "no-store");
requests[1].resolve(reply([
  { status: "Active", name: "New courier", mission_type: "Courier",
    destination_system: "New", destination_station: "Gateway" },
  { status: "Active", name: "Old courier", mission_type: "Courier",
    destination_system: "Old", destination_station: "Port" },
]));
await clicked;
const displayed = get("route-stops").innerHTML;
assert.match(displayed, /New courier/);
assert.ok(displayed.indexOf("New courier") < displayed.indexOf("Old courier"));
assert.match(get("route-status").textContent, /Previewing the recalculated remaining route/);
""",
    module=True,
)

import unittest

from tests.node_flow import NodeFlow


class WayfinderRefreshWebTests(unittest.TestCase):
    def test_refresh_publishes_complete_plans_and_rejects_stale_results(self):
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
const commands = [];
let socket, timer;
class WebSocket {
  static OPEN = 1;
  readyState = 1;
  constructor() { socket = this; }
  addEventListener(kind, callback) { this[kind] = callback; }
  send(raw) {
    const message = JSON.parse(raw);
    commands.push(message);
    queueMicrotask(() => this.message({data:JSON.stringify({
      message_type:"response.ok", correlation_message_id:message.message_id,
    })}));
  }
}
Object.assign(globalThis, {
  document: { getElementById: get }, WebSocket,
  window: {
    EDCR_WEB_CONFIG: { defaultAccessToken: "test-token" },
    location: { search: "", protocol: "http:", host: "localhost", origin: "http://localhost" },
    localStorage: { getItem() { return null; } },
    EDCRNode: { addTo(params) { params.set("node","test-peer"); } },
    setTimeout(fn) { timer = fn; return 1; }, clearTimeout() { timer = null; }, setInterval() {},
  },
  fetch: (url, options) => new Promise((resolve,reject) => {
    options.signal?.throwIfAborted();
    options.signal?.addEventListener("abort",()=>reject(options.signal.reason),{once:true});
    requests.push({ url, options, resolve });
  }),
});
await import(pathToFileURL("web/wayfinder.js"));
assert.equal(requests.length, 1);
socket.message({ data: JSON.stringify({ message_type: "control_room.hydrate", payload: {
  ship: { cargo_inventory: [], cargo_capacity: 20, credits: 10000 }, routine: { routine_active: true, active_routine_name: "mission_route",
    haul_paused: true, mission_route_at_stop: true,
    mission_route_stops: [{ system: "Old", station: "Port" }] },
} }) });
const clicked = get("refresh").click();
assert.equal(requests.length, 1);
const reply = missions => ({ ok: true, json: async () => ({ missions,
  route_estimate: { origin: "Tum", origin_station: "Station B", coordinates: {
    tum: { x: 0, y: 0, z: 0 }, old: { x: 20, y: 0, z: 0 },
    straße: { x: 2, y: 0, z: 0 },
  }, station_distances_ls: {}, neutron_systems: ["straße"] },
  markets: {
    ["tum\0station b"]: {prices:{tea:{buy:3,stock:20},gold:{buy:90,stock:15}}},
    ["straße\0gateway"]: {prices:{palladium:{buy:20,stock:8},tea:{sell:10,demand:15},gold:{sell:100,demand:1}}},
  },
  ship_estimate: { laden_jump_range_ly: 10 },
}) });
requests[0].resolve(reply([]));
await new Promise(resolve => setImmediate(resolve));
assert.equal(requests.length, 2);
assert.equal(requests[1].options.cache, "no-store");
requests[1].resolve(reply([
  { status:"Active", mission_type:"Sourcing", name:"Source palladium", commodity:"Palladium", cargo_tonnes:8,
    issuer_system:"Tum", issuer_station:"Station B", route_exclusion_reason:"Plan pickup" },
  { status: "Active", name: "New courier", mission_type: "Courier",
    destination_system: "Straße", destination_station: "Gateway" },
  { status: "Active", name: "Old courier", mission_type: "Courier",
    destination_system: "Old", destination_station: "Port" },
]));
await clicked;
const displayed = get("route-stops").innerHTML;
assert.match(displayed, /New courier/);
assert.match(displayed, /Straße \(Neutron Star\)<\/span>/);
assert.doesNotMatch(displayed, /Old \(Neutron Star\)/);
assert.match(displayed, /Buy 8 t of Palladium/);
assert.ok(displayed.indexOf("Buy 8 t") < displayed.indexOf("Return Palladium"));
assert.match(get("leg-trade").textContent,/Buy 12 t of Tea.*84 Cr/);
assert.ok(displayed.indexOf("New courier") < displayed.indexOf("Old courier"));
assert.match(get("route-status").textContent, /Previewing the recalculated remaining route/);

const tick = () => new Promise(resolve => setImmediate(resolve));
const hydrate = (cargo_inventory, extra = {}) => socket.message({data: JSON.stringify({
  message_type:"control_room.hydrate",
  payload:{ship:{cargo_inventory, cargo_capacity:20, credits:10000,...extra}},
})});
const sourcing = {status:"Active", mission_type:"Sourcing", name:"Source tea",
  commodity:"Tea", cargo_tonnes:20, issuer_system:"Tum", issuer_station:"Station B",
  route_exclusion_reason:"Plan pickup"};
const pending = get("refresh").click();
requests[2].resolve(reply([{...sourcing, commodity:"Silver"}]));
await tick();
assert.match(requests[3].url, /cheapest-markets/);
const marketParams = new URL(requests[3].url,"http://localhost").searchParams;
assert.equal(marketParams.get("node"),"test-peer");
assert.equal(marketParams.get("access_token"),"test-token");
for (const key of ["sourcing","resolve_coordinates","cargo_tonnes"]) assert.equal(marketParams.has(key),false);
hydrate([]);
assert.equal(timer, null);
assert.equal(get("route-stops").innerHTML, displayed);
hydrate([{Name:"silver", Count:20}]);
assert.equal(get("route-stops").innerHTML, displayed);
const updated = timer();
assert.equal(requests[3].options.signal.aborted,true);
requests[3].resolve({ok:true,json:async()=>({offers:[
  {system_name:"Tum",station_name:"Station B",buy_price:1,supply:20}
]})});
assert.equal(await pending,false);
await tick();
assert.match(requests.at(-1).url,/cargo_tonnes=20/);
requests.at(-1).resolve(reply([{...sourcing, commodity:"Silver"}]));
await updated;
assert.match(get("shopping").textContent,/Hand in 20 t of Silver/);

// Failed mission refresh retains the complete previous plan and blocks Start.
const beforeFailure = get("route-stops").innerHTML;
const failed = get("refresh").click();
requests.at(-1).resolve({ok:false,status:503});
assert.equal(await failed,false);
assert.equal(get("route-stops").innerHTML,beforeFailure);
assert.equal(get("route-start").disabled,true);
await get("route-start").click();
assert.match(get("route-status").textContent,/Waiting for an updated route/);

// Publish only after delayed sourcing completes, including explicit failure notes.
hydrate([]);
const recovering = timer();
requests.at(-1).resolve(reply([{...sourcing,commodity:"Silver"}]));
await tick();
assert.match(requests.at(-1).url,/cheapest-markets/);
hydrate([]);
assert.equal(timer,null);
assert.equal(get("route-stops").innerHTML,beforeFailure);
for (let i=0;i<3;i++) {
  requests.at(-1).resolve({ok:false,status:503});
  await tick();
}
assert.equal(await recovering,true);
assert.match(get("shopping").textContent,/market lookup unavailable/);
assert.match(get("shopping").textContent,/outstanding/);

// Resume retries a hydrate-invalidated load and dispatches only the fresh plan.
const courier = {status:"Active", name:"New courier", mission_type:"Courier",
  destination_system:"Straße", destination_station:"Gateway"};
window.missionClientRole = "active_operator";
const resume = get("route-resume").click();
const stale = requests.at(-1);
hydrate([{Name:"silver",Count:1}],{credits:11000,status:"in_station",station:"Station B"});
stale.resolve(reply([{...courier,destination_system:"Old"}]));
await tick();
assert.notEqual(requests.at(-1),stale);
assert.equal(commands.length,0);
requests.at(-1).resolve(reply([courier]));
await resume;
assert.equal(commands.length,1);
assert.equal(commands[0].message_type,"command.dispatch_mission_route");
assert.deepEqual(commands[0].payload.stops,[{system:"Straße",station:"Gateway",manual_landing:false}]);
assert.equal(timer,null);

// Repeated churn stops after three attempts; genuine failures do not retry.
const bounded = get("route-resume").click();
const firstAttempt = requests.length;
for (let i=0;i<3;i++) {
  hydrate([],{credits:12000+i});
  requests.at(-1).resolve(reply([courier]));
  await tick();
}
await bounded;
assert.equal(requests.length,firstAttempt+2);
assert.equal(commands.length,1);
assert.match(get("route-status").textContent,/route remains paused/);
const unavailable = get("route-resume").click();
const failedCount = requests.length;
requests.at(-1).resolve({ok:false,status:503});
await unavailable;
assert.equal(requests.length,failedCount);
assert.equal(commands.length,1);

// Mode-only changes rebuild a valid cached preview without any endpoint request.
socket.message({data:JSON.stringify({message_type:"routine.updated",payload:{routine_active:false}})});
const fresh = get("refresh").click();
requests.at(-1).resolve(reply([courier]));
await fresh;
const modeCount = requests.length;
get("route-mode").value = "economical";
get("route-mode").change();
assert.equal(requests.length,modeCount);
assert.match(get("route-status").textContent,/Fuel economy/);
assert.equal(get("route-start").disabled,false);
// A refresh in progress must publish using the most recently selected mode.
const changing = get("refresh").click();
get("route-mode").value = "fastest";
get("route-mode").change();
assert.equal(get("route-start").disabled,true);
requests.at(-1).resolve(reply([courier]));
await changing;
assert.match(get("route-status").textContent,/Fastest/);
assert.equal(get("route-start").disabled,false);

const {sourceMissions} = await import(pathToFileURL("web/lib/mission-sourcing.js"));
for (const first of ["A","B"]) {
  const callbacks = {};
  const plan = sourceMissions({missions:[sourcing], estimate:{origin:"A",coordinates:{}},
    markets:{}, ship:{cargo_inventory:[],cargo_capacity:20}, ordered:[{system:"B",station:"Port"}],
    lookup:(key,system,radius)=>radius === 0 ? new Promise(resolve => callbacks[system]=resolve) : {offers:[]}});
  for (const system of [first,first==="A"?"B":"A"]) {
    callbacks[system]({offers:[{system_name:system,station_name:"Shop",buy_price:1,supply:20}]});
  }
  assert.equal((await plan).actions[0].destination_system,"A");
}
""",
    module=True,
)

import unittest

from tests.node_flow import NodeFlow


class MissionPlannerTests(unittest.TestCase):
    def test_complete_route_modes_and_missing_data(self):
        FLOW.assert_passes(self)


FLOW = NodeFlow(
    r"""
const assert = require("node:assert/strict");
const {planMissionStops} = await import(pathToFileURL("web/lib/mission-planner.js"));
const {executingStops} = await import(pathToFileURL("web/lib/mission-route-view.js"));
const live = executingStops([{system:'B', station:'Port'}, {system:'A', station:'Port'}],
  [{system:'C',station:'Port',missions:[{name:'New'}]}, {system:'A',station:'Port',missions:[{name:'A'}]},
   {system:'B',station:'Port',missions:[{name:'B'}]}],
  {origin:'O', coordinates:{o:{x:0,y:0,z:0}, b:{x:3,y:0,z:0}, a:{x:7,y:0,z:0}}}, 2);
assert.deepEqual(live.map(s=>s.system), ['B','A']);
assert.deepEqual(live.map(s=>s.estimated_leg_ly), [3,4]);
assert.deepEqual(live.map(s=>s.estimated_jumps), [2,2]);
assert.equal(live[0].missions[0].name, 'B');
assert.equal(executingStops([{system:'B',station:'Port'}], [], {}, 2)[0].missions.length, 0);
const stops = ["A", "B", "C"].map(system => ({system, station: system}));
const estimate = {origin: "O", coordinates: {
  o: {x:0,y:0,z:0}, a: {x:10,y:0,z:0}, b: {x:1,y:12,z:0}, c: {x:0,y:8,z:0}
}};
const fastest = planMissionStops(stops, estimate, 8);
assert.deepEqual(fastest.stops.map(s => s.system), ["C", "B", "A"]);
assert.equal(fastest.jumps, 4);
const economy = planMissionStops(stops, estimate, 8, "economical");
assert.deepEqual(economy.stops.map(s => s.system), ["A", "C", "B"]);
assert.equal(economy.jumps, 5);
assert.ok(economy.distance < fastest.distance);
// Independently enumerate every order and compare both lexicographic objectives.
const perms = xs => xs.length ? xs.flatMap((x, i) => perms(xs.filter((_, j) => i !== j)).map(t => [x, ...t])) : [[]];
const cost = order => {
  let p = estimate.coordinates.o, distance = 0, jumps = 0;
  for (const s of order) {
    const q = estimate.coordinates[s.system.toLowerCase()];
    const d = Math.hypot(p.x-q.x, p.y-q.y, p.z-q.z);
    distance += d; jumps += Math.ceil(d/8); p=q;
  }
  return {distance, jumps};
};
for (const p of perms(stops)) {
  const c = cost(p);
  assert.ok(c.jumps >= fastest.jumps);
  if(c.jumps === fastest.jumps) assert.ok(c.distance + 1e-9 >= cost(fastest.stops).distance);
  assert.ok(c.distance + 1e-9 >= cost(economy.stops).distance);
}
const noRange = planMissionStops(stops, estimate, NaN);
assert.equal(noRange.jumps, null);
assert.deepEqual(noRange.stops.map(s => s.system), economy.stops.map(s => s.system));
const missing = planMissionStops([...stops, {system:"Unknown",station:"Port"}], estimate, 8);
assert.deepEqual(missing.missing, ["Unknown"]);
assert.equal(missing.stops.length, 4);
assert.equal(missing.distance, null);
const duplicate = planMissionStops([...stops, {system:"A",station:"Second"}], estimate, 8);
assert.equal(duplicate.jumps, fastest.jumps);
assert.equal(duplicate.stops.length, 4);
assert.equal(duplicate.stops.at(-1).estimated_jumps, 0);
// More than twelve systems uses the bounded search and retains every mission.
const many = Array.from({length:13}, (_,i) => ({system:`S${i}`,station:"Port"}));
const large = {origin:"O", coordinates:{o:{x:0,y:0,z:0}}};
many.forEach((s,i) => large.coordinates[s.system.toLowerCase()] = {x:i+1,y:0,z:0});
const approximate = planMissionStops(many,large,8);
assert.equal(approximate.exact,false);
assert.equal(new Set(approximate.stops.map(s=>s.system)).size,13);
""",
    module=True,
)

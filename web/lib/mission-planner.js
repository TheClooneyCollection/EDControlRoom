// Open route: start at the current system and finish at the final mission.
// Jump counts are lower bounds: intermediate stars and permits are not modelled.
export function planMissionStops(stops, estimate, ladenRange, mode = "fastest") {
  const coordinates = estimate.coordinates || {};
  const point = (system) => coordinates[system.toLowerCase()];
  const valid = (p) => p && [p.x, p.y, p.z].every(Number.isFinite);
  const missing = [...new Set([estimate.origin || "Current system", ...stops.map(s => s.system)]
    .filter(system => !valid(point(system))))];
  if (missing.length) return { stops, missing, distance: null, jumps: null, exact: false };
  const groups = new Map();
  for (const stop of stops) {
    const key = stop.system.toLowerCase();
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(stop);
  }
  const systems = [...groups.keys()];
  const origin = point(estimate.origin);
  const distance = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
  const rangeKnown = Number.isFinite(ladenRange) && ladenRange > 0;
  const leg = (a, b) => {
    const ly = distance(a, b);
    return { distance: ly, jumps: rangeKnown ? Math.ceil(ly / ladenRange) : 0 };
  };
  const edges = systems.map(a => systems.map(b => leg(point(a), point(b))));
  const starts = systems.map(a => leg(origin, point(a)));
  const better = (a, b) => !b || (mode === "fastest" && rangeKnown && a.jumps !== b.jumps
    ? a.jumps < b.jumps : a.distance < b.distance - 1e-9);
  const add = (a, b) => ({distance: a.distance + b.distance, jumps: a.jumps + b.jumps});
  let order = [];
  const n = systems.length;
  const exact = n <= 12;
  if (n && exact) {
    // Held–Karp compares whole routes without a factorial search.
    const states = Array.from({length: 1 << n}, () => new Map());
    for (let i = 0; i < n; i++) states[1 << i].set(i, {...starts[i], previous: -1});
    for (let mask = 1; mask < states.length; mask++) {
      for (const [last, cost] of states[mask]) {
        for (let next = 0; next < n; next++) {
          if (mask & (1 << next)) continue;
          const nextMask = mask | (1 << next);
          const candidate = add(cost, edges[last][next]);
          if (better(candidate, states[nextMask].get(next))) {
            states[nextMask].set(next, {...candidate, previous: last});
          }
        }
      }
    }
    let last = -1;
    let best;
    for (const [i, cost] of states.at(-1)) {
      if (better(cost, best)) { best = cost; last = i; }
    }
    let mask = (1 << n) - 1;
    while (last >= 0) {
      order.unshift(last);
      const previous = states[mask].get(last).previous;
      mask ^= 1 << last;
      last = previous;
    }
  } else if (n) {
    // Bounded fallback for large mission sets, followed by whole-route improvements.
    const remaining = new Set(systems.map((_, i) => i));
    while (remaining.size) {
      let next;
      for (const i of remaining) {
        const cost = order.length ? edges[order.at(-1)][i] : starts[i];
        const best = next === undefined ? null : order.length ? edges[order.at(-1)][next] : starts[next];
        if (better(cost, best)) next = i;
      }
      order.push(next);
      remaining.delete(next);
    }
    const score = route => route.reduce((total, i, index) => add(total, index ? edges[route[index - 1]][i] : starts[i]), {distance: 0, jumps: 0});
    for (let pass = 0; pass < 5; pass++) {
      let improved = false;
      for (let a = 0; a < n - 1; a++) for (let b = a + 1; b < n; b++) {
        const candidate = [...order.slice(0, a), ...order.slice(a, b + 1).reverse(), ...order.slice(b + 1)];
        if (better(score(candidate), score(order))) { order = candidate; improved = true; }
      }
      if (!improved) break;
    }
  }
  const ordered = [];
  let current = origin;
  let totalDistance = 0;
  let totalJumps = 0;
  for (const index of order) {
    const system = systems[index];
    const systemStops = [...groups.get(system)];
    // Star-relative station distances only approximate approach ordering, not travel time.
    const stationDistance = stop => estimate.station_distances_ls?.[`${system}\u0000${stop.station.toLowerCase()}`];
    systemStops.sort((a, b) => (stationDistance(a) ?? Infinity) - (stationDistance(b) ?? Infinity));
    for (const stop of systemStops) {
      const cost = leg(current, point(system));
      ordered.push({...stop, system_leg_ly: cost.distance, estimated_leg_ly: Number(cost.distance.toFixed(2)),
        estimated_jumps: rangeKnown ? cost.jumps : null, station_distance_ls: stationDistance(stop)});
      totalDistance += cost.distance;
      totalJumps += cost.jumps;
      current = point(system);
    }
  }
  return {stops: ordered, missing: [], distance: Number(totalDistance.toFixed(1)),
    jumps: rangeKnown ? totalJumps : null, exact};
}

export const stopKey = stop => `${stop.system.toLowerCase()}\u0000${stop.station.toLowerCase()}`;

// Preserve the executing order. Fresh mission data supplies labels, never a new order.
export function executingStops(submitted, planned, estimate, range) {
  const byKey = new Map(planned.map(stop => [stopKey(stop), stop]));
  let previous = estimate.coordinates?.[estimate.origin?.toLowerCase()];
  return submitted.map(stop => {
    const point = estimate.coordinates?.[stop.system.toLowerCase()];
    const valid = p => p && [p.x, p.y, p.z].every(Number.isFinite);
    const distance = valid(previous) && valid(point)
      ? Math.hypot(point.x - previous.x, point.y - previous.y, point.z - previous.z) : null;
    previous = point;
    return {...stop, missions: byKey.get(stopKey(stop))?.missions || [],
      estimated_leg_ly: distance === null ? null : Number(distance.toFixed(2)),
      estimated_jumps: distance !== null && range > 0 ? Math.ceil(distance / range) : null};
  });
}

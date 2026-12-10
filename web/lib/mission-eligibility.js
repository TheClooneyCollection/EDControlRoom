export function missionExclusion(mission) {
  if (mission.route_exclusion_reason) return mission.route_exclusion_reason;
  if (!String(mission.destination_system || '').trim()) return 'Destination system unavailable in journal history';
  if (mission.destination_body && !mission.destination_station && !mission.destination_settlement)
    return 'Body-only destination: manual surface travel required; no docking target';
  return null;
}

export function isPlanetaryMission(mission) {
  return Boolean(String(mission.destination_settlement || '').trim());
}

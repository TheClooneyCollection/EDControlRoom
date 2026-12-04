# Missions and Wayfinder

The Missions sidebar section has two pages. Overview shows active and completed transport missions. Wayfinder plans and runs an ordered route for active courier and item-delivery missions.

## Plan a route

Wayfinder starts from the selected ship's current system. Fastest is selected whenever the page opens. It minimises estimated jumps using current cargo mass, then total system-to-system distance. Fuel economy is optional and minimises total distance as a fuel-saving approximation.

The planner compares complete routes for up to 12 destination systems. Larger sets use an approximate search. Multiple mission destinations in one system are kept together. Their distance from the arrival star provides an approximate local order.

System coordinates come from the local market database, with cached EDSM lookups for missing systems. On a hub, the hub resolves coordinates for the selected node. Unresolved coordinates are named in the banner and the missions remain visible in expiry order.

Missing destination distances are also looked up automatically during each Wayfinder mission refresh, including newly accepted missions. EDSM station lists cover stations and settlements; body-only destinations use its bodies endpoint. Exact system and destination names are matched. Known local distances take priority. Results are cached for an hour, with failed or empty lookups retried after five minutes. Destinations absent from the data still display an unknown distance.

Each stop shows its destination system, mission count, incoming distance and estimated jumps. The first leg starts at the current system. Mission rows show the job title, destination and distance from the host star when available.

## Cargo information

The cargo manifest uses the ship's Cargo.json inventory and shows quantities. Four item rows are visible, with scrolling for additional items. The information bar shows cargo weight, hold capacity, Max laden jump and Current jump distance.

Max laden jump uses the existing full-hold estimate. Current jump distance uses current cargo mass and assumes a full main fuel tank. Cargo changes refresh the estimate and the preview route.

## Run the route

Start route submits the displayed order and uses the shared travel and haul departure helpers. From a station, this includes launch, galaxy-map routing, station-clearance waiting, full throttle, boosting while mass locked and FSD engagement once the route is confirmed.

The pilot handles required alignment and supercruise-assist interaction. Planetary settlement destinations, or body-only destinations, show Manual land and wait for a Docked event. Surface approach and landing need pilot input.

At intermediate stops, the route pauses for mission hand-in and accepting further work. Pause suspends automation immediately at the next control/poll checkpoint, without changing the ship's flight state. Resume continues the submitted order; paused time is excluded from routine timeouts. Stop after landing resumes a suspended approach if needed and ends the route at its current destination; when already paused at a stop, it ends without departing. The separate Stop button cancels the mission routine immediately, including while paused.

To include newly accepted missions or change the submitted order, stop while docked, refresh the preview and start the updated route. The running routine keeps its submitted stop list even if the page's preview refreshes.

## Estimate limits

Jump counts are lower bounds based on straight-line distance and current laden range. Intermediate stars, permits, fuel stops and approach time can increase actual travel time. Station distance from the host star does not describe the full geometry between stations.

Fuel economy does not calculate fuel tonnes or change the galaxy map's routing settings. Select Economical routes in the game when desired. Cargo-adjusted estimates use a full fuel tank and do not predict unloading at future stops.

Restart Control Room after installing this update so the standalone mission API receives the journal writer's stable node ID for location, mission and ship-range lookups.

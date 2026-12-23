# Missions and Wayfinder

The Missions sidebar section has two pages. Overview shows active and completed missions from all families. Wayfinder automates courier, delivery, mining, on-foot, commute, and passenger VIP destinations. Assassination, donations, battle, sightseeing and unknown families remain visible with exclusion reasons. Assassination is deferred because the target system alone omits the issuing-station turn-in. Missing systems and body-only targets are also listed with reasons; body-only surface travel is manual. System-only stops hand off on arrival without requiring docking; complete the objective manually before resuming.

## Plan a route

Wayfinder adds **(Neutron Star)** beside a system name when EDSM lists a primary or secondary neutron star. Refresh after the background lookup finishes. An unlabelled stop may have incomplete data. The label leaves route order and jump estimates unchanged.

Wayfinder starts from the selected ship's current system. Fastest is selected whenever the page opens. It minimises estimated jumps using current cargo mass, then total system-to-system distance. Fuel economy is optional and minimises total distance as a fuel-saving approximation.

The planner compares complete routes for up to 12 destination systems. Larger sets use an approximate search. Multiple mission destinations in one system are kept together. Their distance from the arrival star provides an approximate local order.

System coordinates come from the local market database and EDSM caches. Missing external data is fetched in the background, so slow EDSM requests do not block peer links or Resume's mission refresh. Later refreshes pick up results. On a hub, enrichment is performed for the selected node. Until coordinates are available, the banner names missing systems and planning uses visible expiry order rather than a distance-optimised route.

Missing destination distances are also looked up automatically during each Wayfinder mission refresh, including newly accepted missions. EDSM station lists cover stations and settlements; body-only destinations use its bodies endpoint. Exact system and destination names are matched. Known local distances take priority. Results are cached for an hour, with failed or empty lookups retried after five minutes. Destinations absent from the data still display an unknown distance.

Each stop shows its destination system, mission count, incoming distance and estimated jumps. The first leg starts at the current system. Mission rows show the job title, destination and distance from the host star when available.

## Cargo information

The cargo manifest uses the ship's Cargo.json inventory and shows quantities. Four item rows are visible, with scrolling for additional items. The information bar shows cargo weight, hold capacity, Max laden jump and Current jump distance.

Max laden jump uses the existing full-hold estimate. Current jump distance uses current cargo mass and assumes a full main fuel tank. Cargo changes refresh the estimate and the preview route.

## Run the route

Start route submits the displayed order and uses the shared travel and haul departure helpers. From a station, this includes launch, galaxy-map routing, station-clearance waiting, full throttle, boosting while mass locked and FSD engagement once the route is confirmed.

The pilot handles required alignment and supercruise-assist interaction. Settlement destinations show Manual land and wait for Docked; surface approach and landing need pilot input. Body-only destinations are listed as manual work outside the automated route, because landing on terrain does not produce the station docking event this routine requires.

At intermediate stops, the route pauses for mission hand-in and accepting further work. Wayfinder's Resume refreshes active missions and cargo estimates, recalculates the remaining order from your current location, and replaces the remaining route before departure. A failed refresh leaves it paused. If no missions remain, Resume ends the route. Use the Wayfinder button for landed replanning; a plain text resume at that handoff keeps the route paused and directs you to the page.

While the ship is in flight, the active list follows the backend's executing order, including after browser reconnection or when viewing a peer. Newly accepted destinations appear below those stops as Pending replan after landing. At a landed pause, Wayfinder shows the fully recalculated remaining order with current missions. Resume refreshes again and applies that order before departure. Stops without matching active missions stay visible during flight until replanning removes them.

Refresh requests a new mission read even if a previous read is still in progress. The journal writer normally updates the mission database within five seconds, so a refresh made immediately after accepting a mission may need another refresh once that update arrives.

Pause blocks the next key press or wait. An input already dispatched may finish first. The ship keeps its current flight state. If you pause between a launch menu check and its key press, Resume checks GuiFocus again before sending that key. Paused time is excluded from routine timeouts. Resume in flight keeps the destination. Stop after landing finishes the current destination while running (system-only stops finish at system arrival). If paused, either Stop cancels without resuming inputs.

System-only stops also use the Wayfinder Resume button to refresh and replan after arrival; docking is not required. Station and settlement stops still require docking before a replacement route is accepted.

## Estimate limits

Jump counts are lower bounds based on straight-line distance and current laden range. Intermediate stars, permits, fuel stops and approach time can increase actual travel time. Station distance from the host star does not describe the full geometry between stations.

Fuel economy does not calculate fuel tonnes or change the galaxy map's routing settings. Select Economical routes in the game when desired. Cargo-adjusted estimates use a full fuel tank and do not predict unloading at future stops.

Restart Control Room after installing this update so the standalone mission API receives the journal writer's stable node ID for location, mission and ship-range lookups.

At a stop, Resume waits for a complete coordinate plan. If coordinates are missing, refresh and retry Resume after enrichment completes. If launch-menu focus changes during a pause, automation stops safely; confirm the menu before restarting.

## Sourcing at a mission stop

When docked, accept missions and use Refresh to preview the new itinerary. Resume at a landed handoff reads the missions and markets again before departure. Newly accepted jobs appear after journal ingestion, normally within five seconds.

Wayfinder combines outstanding purchases by commodity and accounts for eligible cargo aboard and recorded depot deliveries. It checks the current station and existing mission destinations first, then other markets in those systems and nearby sellers through the hub and Spansh. The initial nearby search covers 100 Ly and expands when reported supply is short. The sourcing selector includes fleet carriers on request. Buy the displayed quantities manually and refresh after trading. Issuer returns follow their pickups. Missing data and outstanding quantities appear beside the route.

At a station, the optional trade line shows the highest estimated total profit for the next station using reported stock, demand, spare hold space and known credits. Mission purchases take priority. An empty recommendation means there is no qualifying deal in the available data. A separate status explains the missing recommendation. Markets older than 168 hours and skipped sellers show reasons.

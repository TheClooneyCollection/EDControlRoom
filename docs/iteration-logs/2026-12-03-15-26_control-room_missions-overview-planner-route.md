# Iteration Log

- Area: `control-room`
- Title: `missions-overview-planner-route`
- Started: `2026-12-03 15:26`

## Summary

- Built the first working Missions Overview route planner and dispatcher on the V2 branch.

## Changes

- Added `Mission_Delivery*` journal mission support beside courier missions, with destination body, commodity, and any journal-provided cargo count.
- Added nearest-neighbour ordering from cached EDDN star coordinates and station distance-to-arrival when available, with mission-order fallback, plus current Cargo manifest mass (adjusted for later market trades) and Loadout-based laden range estimate.
- Added an authenticated `command.dispatch_mission_route` path. The route uses haul transit, waits for `Docked` after manual handoffs, pauses at intermediate stops for mission actions, supports pause/resume, and stops after the current stop.
- Reworked `/missions` into a responsive navigation-style planner, per-stop manual handoff controls, route actions, and the existing mission history tables. Updated protocol schema and control-room status.

## Follow-ups

- The active routine runs a route snapshot; missions accepted while it runs need a refresh and a new route. Per-leg replanning after delivery and station-to-station distance facts remain future work; current course is an approximate star-distance estimate.
- The full unittest suite and schema/web flow checks pass. `ruff check`, iteration-log validation, and `git diff --check` pass.

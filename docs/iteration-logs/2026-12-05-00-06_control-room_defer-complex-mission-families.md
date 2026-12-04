# Iteration Log

- Area: `control-room`
- Title: `defer-complex-mission-families`
- Started: `2026-12-05 00:06`

## Summary

- Deferred Sourcing, Battle, and Sightseeing missions from Overview and Wayfinder pending objective and route handling.

## Changes

- Commented out their family classifications and updated the mission family test and Wayfinder guide.
- Full suite passed with 1473 tests and 7 skips in 7.283 seconds. Lint and type checks passed; the suite remains above the repository timing target, with EDDN store and market snapshot tests among the slowest.

## Follow-ups

- Model sourcing and combat objective locations separately from turn-in destinations, and sightseeing's possible multiple waypoints before enabling these families.

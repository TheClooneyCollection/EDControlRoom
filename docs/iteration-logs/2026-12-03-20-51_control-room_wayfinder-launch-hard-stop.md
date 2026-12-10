# Iteration Log

- Area: `control-room`
- Title: `wayfinder-launch-hard-stop`
- Started: `2026-12-03 20:51`

## Summary

- Fixed Wayfinder Start so each mission stop enters the existing travel launch and galaxy-map route flow; added an immediate route hard stop.

## Changes

- Mission routes call `travel_to_station`, which shares guarded undock, route plotting and FSD departure; manual landing mode waits for docking as before.
- Added `wait_for_manual_landing` support to shared travel transit and a hard-stop control that sends the existing immediate routine cancellation command.

## Follow-ups

- Live validation still needed for docked launch, galaxy-map plotting, station alignment and immediate stop in-game.

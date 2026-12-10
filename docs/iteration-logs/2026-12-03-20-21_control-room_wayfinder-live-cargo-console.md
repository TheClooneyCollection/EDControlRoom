# Iteration Log

- Area: `control-room`
- Title: `wayfinder-live-cargo-console`
- Started: `2026-12-03 20:21`

## Summary

- Wayfinder now shows the live cargo manifest, total hold weight/capacity and laden max jump range, updating from ship hydrate data after cargo events.

## Changes

- Sends the live manifest weight to the mission estimate endpoint so range is recalculated for current cargo, including when a peer is viewed through a hub.
- Added checks for manifest display, hydration refresh and range calculation from the live manifest weight.

## Follow-ups

- Confirm the console updates after buying cargo and after other cargo-hold changes in a live game session.

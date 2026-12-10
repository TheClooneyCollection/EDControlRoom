# Iteration Log

- Area: `control-room`
- Title: `wayfinder-planetary-manual-land-status`
- Started: `2026-12-03 21:02`

## Summary

- Replaced Wayfinder's manual-handoff checkbox with a `Manual land` status derived from planetary settlement destinations, matching haul's manual landing wait.

## Changes

- Added the official `DestinationSettlement` mission field; settlements (or body-only destinations) pass `manual_landing=true` to shared travel transit, which waits for the pilot's `Docked` event.
- Nonplanetary stops remain on the normal station docking path. Intermediate route pauses for mission actions remain unchanged.

## Follow-ups

- Live-validate a surface destination handoff in-game.

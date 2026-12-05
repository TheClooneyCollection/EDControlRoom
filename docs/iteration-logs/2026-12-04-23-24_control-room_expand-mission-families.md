# Iteration Log

- Area: `control-room`
- Title: `expand-mission-families`
- Started: `2026-12-04 23:24`

## Summary

- Expanded journal mission tracking and Wayfinder route input to all destination-bearing families observed in local journals, excluding donations.

## Changes

- Classified courier, delivery, sourcing, assassination, battle, mining, on-foot, commute, passenger VIP, and sightseeing missions. Displayed family at the end of mission rows.
- System-only destinations participate in ordering; the routine travels to their system and pauses at intermediate stops.
- Full suite passed with 1473 tests and 7 skips in 9.008 seconds. The suite exceeds the repository timing target; the timing report found EDDN store and market snapshot tests among the slowest.

## Follow-ups

- Validate live behavior for missions whose objective and turn-in locations differ, especially sourcing, battle, and sightseeing.

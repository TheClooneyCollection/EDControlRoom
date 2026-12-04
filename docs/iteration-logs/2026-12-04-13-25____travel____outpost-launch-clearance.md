# Iteration Log

- Area: `travel`
- Title: `outpost-launch-clearance`
- Started: `2026-12-04 13:25`

## Summary

- Fixed outpost departures waiting indefinitely before throttle/boost in the shared Wayfinder/haul/travel launch path.

## Changes

- Live journal confirmed `StationType=Outpost` and DockingComputer → Exploration at Hawking Terminal and Dobrovolski Terminal. The carrier-only control-return predicate rejected that event.
- Accept this cue for explicit Outpost types, retaining enclosed/unknown station guards and existing carrier behavior. Updated timeout classification and progress wording.
- Regression exercises queued control-return events, real throttle/boost processing and FSD handoff; enclosed/unknown types must time out without accelerating.
- Full suite passed: 1,465 tests, 7 skipped, 7.199s. Strict per-test runtime target remains exceeded; timing report identifies existing database/migration work as the largest hotspots.
- Ruff and configured Pyright pass. Timing rerun passed in 7.692s after one intermittent market-import test failure on its initial run.

## Follow-ups

- Restart Control Room and live-retest an outpost departure. No live input or server restart was performed during this fix.

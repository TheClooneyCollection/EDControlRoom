# Iteration Log

- Area: `control-room`
- Title: `pause-input-and-coordinate-gates`
- Started: `2026-12-13 16:17`

## Summary

- Restore input pause safety and prevent landed Resume from using incomplete coordinate plans.

## Changes

- Control calls wait for resume even when arrival polling skips sleepers. A token pause generation invalidates launch-focus confirmation; the input gate rechecks focus and fails safely if the menu changed.
- Landed Resume stays paused while coordinates are missing, with a named-system message.
- Completed mission rows omit automation hints; background refresh documents dropped busy requests. Historical logs remove personal mission names and stale workspace notes.
- Added zero-delay arrival input gating and launch focus revalidation regression tests.

- Validation: full suite passed 1489 tests (7 skipped) in 6.724s; budget 1.0423s exceeded. Timing report run to identify hotspots.

## Follow-ups

- Live flight validation after restart remains pending.

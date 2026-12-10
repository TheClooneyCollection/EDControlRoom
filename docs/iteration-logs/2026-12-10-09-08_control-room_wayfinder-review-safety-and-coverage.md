# Iteration Log

- Area: `control-room`
- Title: `wayfinder-review-safety-and-coverage`
- Started: `2026-12-10 09:08`

## Summary

- Addressed nine Wayfinder review findings covering pause safety, non-station destinations, mission visibility, missing documentation history and test gaps.

## Changes

- Deferred stop cancels a paused mission worker without resuming automation; running routes retain boundary stops. System-only arrivals now permit replan/resume without Docked, while station destinations retain the docking guard.
- Body-only targets are visibly deferred for manual surface travel instead of being passed as station names. Overview retains unsupported and unknown families; Wayfinder lists their reasons plus missing-system snapshot rows, rather than silently omitting them.
- Restored the displaced Missions/hub/peer/paging/M25 surface-marker status details from `3f600aa^` into the area archive.
- Added WS malformed-stop/normalisation/manual-landing/stop-count tests, travel-failure no-arrival/no-replan checks, cargo validation for negative/nonfinite/bool/text input, peer cargo forwarding, system-only resumption and frontend exclusion coverage.
- Full suite passed: 1,498 tests, 7 skipped, 6.146s. Ruff, configured Pyright and JS syntax passed. Timing report passed in 6.698s; existing 0.0007s/test target remains exceeded (database/migration tests lead).
- Offline Chromium verified five visible Overview missions and four reasoned Wayfinder exclusions alongside one routable stop at desktop/mobile widths. No live flight inputs or server restart.

## Follow-ups

- Restart Control Room and refresh pages before live validation. Unrelated standings/runtime edits and earlier untracked iteration logs were present/changed concurrently and have been preserved.

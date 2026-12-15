# Iteration Log

- Area: `control-room`
- Title: `standings-empty-history-and-permit-evidence`
- Started: `2026-12-13 12:45`

## Summary

- Clarified empty Standings history and preserved journal evidence when permits are also confirmed.

## Changes

- A 404 from `/api/standings` now clears old standings and displays the API's no-events detail as an empty state; other API errors also display their detail.
- Journal permit awards retain their recorded date and requirement when a manual confirmation names the same system. Confirmations still establish a permit when no award exists.
- Updated the earlier iteration log with the final passing branch test result and moved the displaced M31 status block beneath the archive introduction.
- Full isolated branch suite: 1498 tests, OK (7 skipped); Ruff, Pyright and JavaScript syntax checks pass. The timing report remains above the repository target.

## Follow-ups

- Current all-node journal replay was reported at about 50 ms for roughly 92k rows. If the hub store grows substantially, consider FID-node filtering or caching by max rowid; no performance change was needed now.

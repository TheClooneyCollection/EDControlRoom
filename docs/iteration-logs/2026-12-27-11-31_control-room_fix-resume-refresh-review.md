# Iteration Log

- Area: `control-room`
- Title: `fix-resume-refresh-review`
- Started: `2026-12-27 11:31`

## Summary

- Address PR #33 review: landed Resume tolerates ship hydrates during refresh without dispatching a stale route.

## Changes

- Retry revision-invalidated Resume refreshes up to three attempts; genuine failures and continued churn remain paused.
- Abort superseded mission, sourcing and optional trade requests; subsequent sourcing lookups check the aborted signal before fetching.
- Mode changes rebuild the committed preview locally and are retained when an in-flight refresh publishes. Preserve stale Start guards.
- Cheapest-market lookups copy only node/auth context plus lookup parameters.
- Extended offline browser flow checks hydrate-during-Resume dispatch, retry exhaustion, endpoint failures, cancellation, mode changes and query scoping.
- Validation: 1,504 Windows unittest tests passed (7 skipped) in 11.856 s; Ruff format/check, Pyright and Node syntax passed. Timing exceeds the 1.0528 s budget; required hotspot report run separately.
- Isolated PR-head snapshot used because the user checkout has unrelated changes and local Git transport fails. Test environment uses a writable TEMP directory, clears host SSLKEYLOGFILE, and restores hash-verified local LFS images; no environment changes are included in the PR.

## Follow-ups

- Live hub/in-game validation and existing full-suite timing follow-ups remain. Publish only the Wayfinder implementation/test and maintained handoff/log/archive files to the existing PR branch.

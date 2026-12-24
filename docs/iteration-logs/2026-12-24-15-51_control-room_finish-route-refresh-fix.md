# Iteration Log

- Area: `control-room`
- Title: `finish-route-refresh-fix`
- Started: `2026-12-24 15:51`

## Summary

- GitHub inspection found neutron-star PR #32 but no route-refresh fix PR. Resumed the existing isolated `fix/wayfinder-route-refresh` worktree from main `b010997`.

## Changes

- Missions, coordinates, sourcing, trade markets and route now publish as one completed preview after revision validation. Renders reuse that plan during pending lookups instead of recomputing from partial state.
- Unchanged hydrates do not trigger sourcing. Relevant ship changes debounce a refresh and invalidate older results; manual refresh and the existing 30-second poll remain available and requests coalesce.
- Market lookups capture request context and carrier settings. Equal-ranked sellers use normalized system/station identity as their final tie-break. Start rejects an invalidated preview; landed Resume refreshes before dispatch and in-flight execution ordering is retained.
- Offline regression covers delayed sourcing with hydrate, unchanged hydrates, cargo changes during fetch, stale-result rejection, mission/market failures, stale Start and reversed seller completion order.
- Full Windows suite: 1,504 tests, seven skipped, passed in 9.047 s. Ruff format/check and Pyright passed. Cleared host SSLKEYLOGFILE for tests because its antivirus device path caused eight unrelated permission errors; used ordinary Windows TEMP/TMP and a writable uv cache.

## Follow-ups

- Full-suite runtime remains above the 1.0528 s repository budget. Timing report passed in 8.963 s; existing permit CLI startup (0.193 s) and snapshot/migration tests led the report. Live hub/peer validation remains pending. Seller selection remains greedy; this fixes refresh consistency, not global pickup/delivery optimization.
- Local Git metadata is read-only and gh cannot reach GitHub; use the available GitHub connector to publish the reviewed change as a separate PR.

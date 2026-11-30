# Iteration Log

- Area: `eddn`
- Title: `store-allegiance-and-routes-filter`
- Started: `2026-11-30 13:09`

## Summary

- EDDN journal/1 `SystemAllegiance` and `StationAllegiance` are now stored, and `/routes` can filter by allegiance.

## Changes

- Store schema v2: first `MIGRATIONS` step adds `allegiance TEXT` to `system` and `station`. Tested by upgrading a frozen real v1 database. Upserts keep a known value instead of overwriting it with NULL.
- Parsing: empty or invalid allegiance becomes None. The own-journal path shares the same code.
- Market snapshot import accepts both v1 (no column) and v2 files.
- `/routes`: station allegiance falls back to system allegiance. The multi-select filter applies to both ends. Unknown allegiance is kept and marked "allegiance unknown", exclusions are counted, and each end shows its allegiance.
- Full suite 1465 tests in 1.766 s. Main alone was already 1456 tests in 1.563 s, above the 0.0007 s per test target, mostly existing web fixtures.

## Follow-ups

- The migration goes live on the VPS on push; check the listener after the deploy.

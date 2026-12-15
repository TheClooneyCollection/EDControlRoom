# Iteration Log

- Area: `control-room`
- Title: `synthetic-standings-fixtures-and-rebase`
- Started: `2026-12-15 23:18`

## Summary

- Replaced Standings fixture values with plainly synthetic examples and refreshed the PR base.

## Changes

- Changed the rank/progress/reputation fixture to illustrative 12/34/56 values with matching Harmless/Cadet/Friendly assertions, and replaced the user-like manually confirmed permit name with an example name.
- Tracked journal permit awards explicitly so manual confirmations preserve their award details without depending on display copy.
- Rebuilt the Standings PR history so the older fixture values are not in its ancestry; rebased onto the current mission-tracker PR head and regenerated the iteration archive.
- The rebased suite passed 1514 tests (7 skipped); the required timing report passed but remains above the repository's per-test runtime target.

## Follow-ups

- If PR #29 receives further commits, rebase Standings onto its final head before landing.

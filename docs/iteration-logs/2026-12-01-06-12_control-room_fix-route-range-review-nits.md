# Iteration Log

- Area: `control-room`
- Title: `fix-route-range-review-nits`
- Started: `2026-12-01 06:12`

## Summary

- Address the four M20 route-range review nits without changing server range precedence.

## Changes

- Correct the route input module description and remove the unused haul `ship_range=1` query parameter; no server reader remains.
- Keep the latest default laden/ship or configured label as the range placeholder; clearing an entered override restores the source label immediately, without another search.
- Add an explicit hub/viewed-peer missing-range regression test, remove obsolete flag fixtures, and exercise immediate clearing for both default sources in the shipped-page DOM flow.
- Targeted suite: 74 tests passed. Full suite: 1469 tests in 1.295s, OK (one skipped).
- Timing report: 1.232s, dominated by existing Node process startup checks. Unchanged origin/main measured with changes stashed: 1468 tests in 1.218s, also above its 1.0276s budget.

## Follow-ups

- Full-suite timing remains above the 0.0007s/test budget (changed suite allowance 1.0283s); reported to the interface for separate performance work. No live server or game checks performed.
- Immediate fallback uses the latest default returned by the page search; fresh ship/config changes resolve at the next search.

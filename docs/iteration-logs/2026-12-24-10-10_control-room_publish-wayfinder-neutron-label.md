# Iteration Log

- Area: `control-room`
- Title: `publish-wayfinder-neutron-label`
- Started: `2026-12-24 10:10`

## Summary

- Isolated the neutron-star label on main b010997, preserving newer sourcing and mission handling.

## Changes

- Transferred lookup, API, display and regression coverage. Documented incomplete coverage.
- Ruff, Pyright and Node syntax passed using the existing project environment. Windows ran 1,508 tests in 6.452 s with 7 skipped.

## Follow-ups

- Above the 1.056 s budget. Timing report passed in 6.208 s with snapshot import and permit CLI startup slowest. Live Wayfinder verification remains pending.

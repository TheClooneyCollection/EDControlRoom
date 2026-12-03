# Iteration Log

- Area: `control-room`
- Title: `mission-laden-weight-planning`
- Started: `2026-12-03 12:09`

## Summary

- Updated the mission planner mockup and handoff to account for aggregate cargo mass affecting jump range.

## Changes

- The route preview shows total cargo mass and estimated laden range without listing item counts; remaining legs should be re-estimated when cargo changes.
- Confirmed the repo already tracks aggregate cargo count and computes full-hold range from Loadout; current-cargo per-leg range and item-delivery mission tracking are still future work.

## Follow-ups

- Include commodity-delivery missions and calculate each planned jump range from the expected cargo load on that leg.

# Iteration Log

- Area: `control-room`
- Title: `wayfinder-route-priorities`
- Started: `2026-12-03 22:08`

## Summary

- Wayfinder defaults to Fastest (fewest estimated jumps using current laden range, distance breaks ties); Fuel economy is an explicit opt-in shortest-distance estimate.

-

## Changes

- Compare complete open routes with Held-Karp for up to 12 systems; use nearest-neighbour plus bounded route reversals above that size. Group stations in each system and preserve every mission when coordinates are incomplete.
- Separate interstellar Ly/jump estimates from station distance-to-arrival; station distances only approximate same-system stop order.
- Add hub/standalone EDSM coordinate lookups only when Wayfinder requests them; batch missing names and cache successes/failures with a bounded cache and request timeout. Overview remains local-only.
- Fuel economy minimises distance as a proxy, not fuel tonnes; the page explains that the pilot controls the galaxy-map Fastest/Economical setting. No automated map setting selection is implemented.
- New checks compare both route objectives against exhaustive permutations, exercise missing coordinates, same-system grouping and larger routes, and mock EDSM cache/failure behaviour.

-

## Validation

- Full suite: 1,458 tests, 7 skipped, passed in 7.432s. Timing report passed (7.218s); the repo's strict per-test target is still exceeded, with existing store/migration tests leading the report.
- Changed Python files pass Ruff; both JavaScript modules pass syntax checks; git diff whitespace check passes.
- Targeted Pyright could not run: dependency download failed certificate validation (UnknownIssuer), including outside the sandbox.

## Follow-ups

- Live-validate EDSM-assisted planning and both priorities in-game. Jump counts remain lower bounds without intermediate-star/permit routing; actual travel time and fuel use are not predicted.

-

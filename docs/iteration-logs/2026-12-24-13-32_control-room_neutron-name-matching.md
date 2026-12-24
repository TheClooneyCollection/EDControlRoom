# Iteration Log

- Area: `control-room`
- Title: `neutron-name-matching`
- Started: `2026-12-24 13:32`

## Summary

- Wayfinder now labels confirmed systems whose lowercase spelling differs from Python casefold.

## Changes

- Keep one casefolded EDSM lookup and return lowercase keys for each requested spelling. Python and browser tests cover Straße.
- Corrected the draft neutron label log to point to the publication results.
- Ruff and Pyright passed. The suite passed in 1.380 s (1,509 tests, one skipped).

## Follow-ups

- The suite exceeded the 1.056 s budget. The timing report passed in 1.383 s with permit CLI startup and snapshot import slowest.

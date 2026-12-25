# Iteration Log

- Area: `haul`
- Title: `snapshot-route-names`
- Started: `2026-12-25 14:02`

## Summary

- Chrome with a synthetic 200 t ship, no recent markets and the public snapshot returned 50 routes on /haul. All 50 were disabled before the fix. All 50 became selectable and selecting one enabled Start, Track only and Set destination.

## Changes

- Bundled 447 English names from Apache-2.0 EDCD/EDDI and retained its license and attribution. FDevIDs had no declared license. Search and recommendations prefer observed localised names and normalise journal keys. Added API and precedence coverage.

## Follow-ups

- New or unmatched commodities still require a localised market entry. No live game input was exercised.

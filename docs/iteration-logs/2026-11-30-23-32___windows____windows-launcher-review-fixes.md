# Iteration Log

- Area: `windows`
- Title: `windows-launcher-review-fixes`
- Started: `2026-11-30 23:32`

## Summary

- Applied launcher review feedback; Windows execution remains untested.

## Changes

- Failed pulls now warn and launch the existing checkout; failed explicit dependency sync still prevents launch. Native Git/uv calls use Continue and exit-code checks, with Stop restored afterward.
- Excluded connect (requires a target) from supported modes and updated the static parity check.
- A hidden Relaunched switch limits reopening to once; cleanup excludes the bootstrap parent, waits briefly after taskkill, and child startup reports early exit codes after two seconds while keeping R/Q available.
- Installation instructions use short bullets and explain the dedicated window, supported modes, fallback behavior and using Q instead of the close button.
- Full suite passed: 1468 tests in 1.254s, 1 skipped. Timing exceeds the 1.0276s budget; the required timing report was rerun. Existing web tests remain the main hotspots.

## Follow-ups

- Validate PowerShell parsing and live Windows process/window behavior, offline startup, sync failure and early child exit before describing the launcher as Windows-tested.

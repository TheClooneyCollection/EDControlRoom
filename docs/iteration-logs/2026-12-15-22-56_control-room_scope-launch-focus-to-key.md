# Iteration Log

- Area: `control-room`
- Title: `scope-launch-focus-to-key`
- Started: `2026-12-15 22:56`

## Summary

- Late Undocked events no longer leave a launch-menu check on the next flight input.

## Changes

- Worker controls scope pause revalidation to each launch key and clear it even on failure. Docking uses the supplied controls without importing Control Room.
- Resume retries transient status rewrites and stops before input if focus cannot be confirmed. Updated the Wayfinder guide and tooltip.
- Tests cover both late-event paths, subsequent throttle after pause, changed focus, and transient and persistent JSON errors. Ruff and Pyright passed. Full suite ran 1490 tests with 7 skips and no failures in 8.311s, over the 1.043s target.

## Follow-ups

- Verify late launch and pause during station clearance in flight.

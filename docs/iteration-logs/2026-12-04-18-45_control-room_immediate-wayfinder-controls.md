# Iteration Log

- Area: `control-room`
- Title: `immediate-wayfinder-controls`
- Started: `2026-12-04 18:45`

## Summary

- Wayfinder now pauses automation immediately and offers a consistently labelled Stop after landing, while retaining emergency Stop.

## Changes

- Added a cancellable pause gate to routine tokens and existing control/poll/sleep checkpoints. Mission-route deadlines and sleep delays exclude suspended time. Haul retains its existing station-boundary pause behavior.
- Deferred mission stop resumes an in-flight pause to finish landing, or exits an existing station handoff without departure. Added token, command and route-boundary regression coverage.
- Left controls/cargo now occupy an independent flex stack; responsive action buttons fill each row. Offline Chromium checks at 1600/1024/768/390px with long mission lists confirmed a fixed 18px panel gap, filled button rows and no page overflow. Updated Wayfinder PR screenshots.
- Full suite passed: 1,469 tests, 7 skipped, 7.186s. Ruff, JS syntax and configured Pyright pass. Timing rerun passed in 7.678s; pre-existing strict runtime target remains exceeded, led by database/migration tests.

## Follow-ups

- Restart Control Room and live-check pause/resume and Stop after landing. No live game inputs or server restart were performed. DockingRequested-before-DockingDenied handling remains a separate known issue.

# Iteration Log

- Area: `control-room`
- Title: `transport-mission-tracker-fixes`
- Started: `2026-12-02 15:40`

## Summary

- Corrected local-node selection, snapshot-only active mission visibility, and regression coverage for the transport mission tracker.

## Changes

- Requests without `node` now query the hub's `registry.local.node_id` or a peer's `hello.node_id`; explicit node selections still pass through.
- `Missions.Active` entries for courier types now create labeled fallback rows when `MissionAccepted` is absent; `Expires` becomes an absolute expiry using the snapshot timestamp.
- Added a `/missions` browser-flow test for mission/faction escaping, empty results, and hub errors.
- Added a fake-drive-root regression test for `C:\SteamLibrary\steamapps\common\Elite Dangerous\...`; added the explicit SteamLibrary preset path while retaining the drive-root recursive-scan skip.
- Focused suites: 11 tests passed. Full suite: 1520 tests in 6.794s, OK (6 skipped). Timing report: 1520 tests in 6.288s; the slowest was an existing haul web test (0.141s), followed by existing database/web tests.

## Follow-ups

- Restart the Control Room server before checking the updated `/missions` behavior live.

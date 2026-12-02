# Iteration Log

- Area: `control-room`
- Title: `transport-mission-tracking`
- Started: `2026-12-02 00:24`

## Summary

- Added a read-only Control Room transport mission log for active and completed courier/data-courier missions, using the journal store so history from before server startup is included.

## Changes

- Added `edcr/transport_missions.py` to reconstruct per-node courier history from acceptance, redirect, terminal and `Missions` events. Snapshots reconcile only missions accepted or ended before the snapshot; later mission events remain authoritative.
- Added authenticated `GET /api/transport-missions`, hub forwarding with optional node filtering, and `/missions` with status, destination, expiry, reward, completed reward and 30-second refresh.
- Live journal DB check exposed an ordering bug: the latest older `Missions` snapshot marked two later Caerus acceptances inactive. Timestamp-aware reconciliation now returns both as Active and retains earlier completed missions in the log.
- Fixed Windows preset discovery to avoid a recursive search from the `C:\` drive root, which stalled an existing CLI test. This is isolated in a separate commit from the mission feature.
- Focused suites: transport missions, 8 tests passed; bindings CLI, 9 tests passed.
- Full suite: `uv run python -m unittest discover -s tests`, 1517 tests in 8.339s, OK (6 skipped). Required timing report completed: 1517 in 8.446s; slowest were existing web and snapshot tests.

## Follow-ups

- Restart the Control Room server, then live-check `/missions`. The local journal database currently confirms the two Caerus courier missions as active; the standalone `tools/watch_journal.py` probe does not populate that database.
- Confirm how Elite reports cargo delivery mission types and objective progress before widening beyond courier missions.

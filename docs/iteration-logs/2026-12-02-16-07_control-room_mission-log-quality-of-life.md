# Iteration Log

- Area: `control-room`
- Title: `mission-log-quality-of-life`
- Started: `2026-12-02 16:07`

## Summary

- Improved the transport mission view so refreshes preserve useful rows and long completed histories load in small, user-controlled batches.

## Changes

- Added separate active and completed sections; the completed list starts with 5 rows and appends at most 10 on each More click.
- Kept the displayed rows on temporary errors and show HTTP status without attempting to parse an error body as JSON.
- Aligned token precedence with other pages (query, local storage, default), added the access-token hint, and updated the page subtitle.
- Treat blank/whitespace `node` filters as absent; snapshot `Failed` IDs now retain the Failed status.
- Added regression coverage for failures, blank node filtering, token precedence, retained rows and incremental pagination.
- Full suite passed with `uv run python -m unittest discover -s tests`: 1,527 tests in 6.784s (6 skipped). `python3` resolved to the Windows Store alias in this environment, so the equivalent uv-managed `python` entrypoint was used.
- Required timing report completed; 1,527 tests in 6.192s. Slowest were the existing EDDN snapshot import (0.133s) and the mission web flow (0.132s).

## Follow-ups

- Live-check `/missions` after server restart, including completed-list pagination and snapshot `Failed` rows.

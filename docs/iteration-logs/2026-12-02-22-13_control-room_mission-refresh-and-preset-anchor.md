# Iteration Log

- Area: `control-room`
- Title: `mission-refresh-and-preset-anchor`
- Started: `2026-12-02 22:13`

## Summary

- Kept expanded completed mission rows stable across refreshes, removed a test-only optional preset-discovery parameter, and captured three representative `/missions` screenshots for PR #27.

## Changes

- `renderMissions` now preserves the expanded completed count and clamps it to the refreshed history length.
- `_control_schemes_dirs` requires an explicit `Path` anchor; the production caller supplies the bindings path anchor and the fake-drive test supplies its fixture root.
- Captured active/completed, empty, and HTTP 502 states with labeled fixture data in `docs/pr-screenshots/`.
- Full suite: `uv run python -m unittest discover -s tests`, 1,527 tests in 8.818s, OK (6 skipped).
- Timing report completed: 1,527 tests in 7.721s; slowest were the EDDN snapshot import (0.144s) and mission web flow (0.137s).

## Follow-ups

- Live-check `/missions` after server restart; screenshots are fixture previews and do not replace a live operator check.

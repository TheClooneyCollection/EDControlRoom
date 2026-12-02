# Iteration Log

- Area: `docs`
- Title: `stale-tui-comments`
- Started: `2026-12-02 22:27`

## Summary

- Reword stale TUI/Textual comments and docstrings for the web-only Control Room; no behavior changes.

## Changes

- Updated haul history, haul start readiness, peer station facts, NodeLoop, and standalone terminal bindings viewer descriptions.
- Also removed stale TUI references in server/broker voice-muting comments; retained the intentional Textual import regression guard.
- Validation: 1446 tests passed (1 skipped, 1.103s); Ruff format/check passed; Pyright reported 0 errors and warnings.

## Follow-ups

- Full-suite runtime exceeds the 1.0122s budget. Required timing report passed (1.092s); largest hotspots were EDDN store snapshot import (0.017s) and migrations (0.013s). Performance work remains separate from this comment-only cleanup.

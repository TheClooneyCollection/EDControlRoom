# Iteration Log

- Area: `control-room`
- Title: `codebase-health-part-1`
- Started: `2026-12-02 14:52`

## Summary

- M30 Parts A-C and review follow-ups are implemented on the mission branch; integration and CI remain pending.

## Changes

- Ruff is pinned in dev dependencies; Tests runs lint and format checks with the existing Discord failure notifier. The per-file baseline in pyproject.toml is shrink-only.
- Server areas register routes through ServerContext and register(ctx); server/app.py preserves order with _ROUTE_ORDER. Web assets are served by extension; shared web/lib ES modules and tokens/components CSS retain the no-build runtime.
- Patched both eddn_api and markets_api config readers in two hub tests; both pass with cwd set to an empty temporary directory.
- Socket retry callbacks clear the expired timer before reconnecting. Behavior tests cover pending state and scheduling another retry; the missions flow now removes fired fake timers like the browser.
- Full suite: 1535 tests, 1 skipped, passing in 1.228s after the retry fix; ruff lint and format checks pass. Iteration archive regenerated and filenames validated.

## Follow-ups

- Pyright basic on leaf modules, then tests/builders.py and splitting test_control_room.py.
- The pre-M30 timing gap remains: roughly 1.2-1.5s versus the 1.0745s budget for 1535 tests. Required timing diagnostics identify SQLite migration/snapshot tests among the slowest; no performance rewrite in this slice.
- Known nits: logger category remains edcr.control_room.server.app; haul-ui.css contains two compatibility @imports. Browser visual checks and integrated CI remain to be confirmed.

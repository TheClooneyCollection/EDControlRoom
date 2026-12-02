# Iteration Log

- Area: `ci-release`
- Title: `codebase-health-part-2`
- Started: `2026-12-02 15:34`

## Summary

- M31 (plan 0031) landed in three parts with no behavior change: logger names and CSS links, pyright on leaf modules in CI, and a split of the control room tests.
- Test count stayed at 1535. The local suite runs about 1.3-1.5 s against a 1.0745 s budget; main was already over it before M31 (see Follow-ups).

## Changes

- Server modules log under `__name__`; the `assertLogs` calls point at the emitting module. `tests/test_route_compare_endpoint.py` needed the same change, and the database test stays on `server.app` because `app.py` emits that line.
- Eleven pages link `tokens.css` and `components.css`; `web/haul-ui.css` is deleted.
- `typecheck` dependency group with `pyright[nodejs]==1.1.414`, `[tool.pyright]` with an explicit 23-file include, a step in the existing `lint` job, and a Lint line in AGENTS.md. The suspected `fleet_carrier.py` bug was a false alarm: a guard above it already returns None.
- `tests/builders.py`, `tests/control_room_harness.py`, and eight `tests/test_control_room_*.py` files replace `tests/test_control_room.py`. The ruff B023 per-file ignore moved to `test_control_room_dispatch.py`.

## Follow-ups

- The unittest runtime budget was already exceeded on main (SQLite migration and snapshot tests lead the timing report); M31 did not change it.
- Widening pyright needs typed JSON boundaries first (research 0012 step 6).

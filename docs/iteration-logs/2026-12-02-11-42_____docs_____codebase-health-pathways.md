# Iteration Log

- Area: `docs`
- Title: `codebase-health-pathways`
- Started: `2026-12-02 11:42`

## Summary

- Three read-only researchers surveyed the web app, the two `app.py` files and engineering standards. Result: `docs/research/0012-codebase-health-pathways.md`.
- Correction: the ~3000-line "server" is `edcr/control_room/server/app.py` (3523 lines, Starlette); `edcr/control_room/app.py` (2618) is the Textual TUI.
- Decision so far: no React or build step. The user asked to record the pathways before choosing a first step.

## Changes

- Added `docs/research/0012-codebase-health-pathways.md` (web pathways, server split plan, TUI slim-down, standards gaps, recommended order).

## Follow-ups

- Recommended first steps: ruff in CI, then `ServerContext` and the first extracted server module.

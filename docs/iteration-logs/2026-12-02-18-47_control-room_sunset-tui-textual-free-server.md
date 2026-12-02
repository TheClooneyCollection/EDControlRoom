# Iteration Log

- Area: `control-room`
- Title: `sunset-tui-textual-free-server`
- Started: `2026-12-02 18:47`

## Summary

M32 completes plan 0020 steps 1-9: web-only Control Room with a Textual-free core, routine runner and journal watcher. No arguments serves `local` and prints the URL. `connect`, terminal prompts/replay and the update check are gone. Plan 0008 is superseded; no snapshot protocol, data-source hydrate messages and explicit execution intents carry over.

## Changes

Single noisy unittest runs reported by each step worker (after = final reviewed state); these are not controlled performance comparisons. Every row represents the output `Ran N tests in Xs`. Baseline and all final runs exceeded the 0.0007 s/test budget.

| Step | Commits | Before | After |
| --- | --- | --- | --- |
| 1: remove connect | `accef95` | Ran 1535 tests in 1.385s | Ran 1493 tests in 1.362s |
| 2: runner | `a0ab134` | Ran 1493 tests in 1.288s | Ran 1502 tests in 1.266s |
| 3: routines | `d062424` | Ran 1502 tests in 1.263s | Ran 1517 tests in 1.226s |
| 4: watcher | `a56daf5` | Ran 1517 tests in 1.273s | Ran 1524 tests in 1.132s |
| 5: no TUI | `959d199` | Ran 1524 tests in 1.207s | Ran 1525 tests in 1.226s |
| 6: core | `a14ffb2`, `78275f3`, `9b23082` | Ran 1525 tests in 1.166s | Ran 1480 tests in 1.099s |
| 7: prompts/replay | `0eb8105` | Ran 1480 tests in 1.140s | Ran 1445 tests in 1.191s |
| 8: dependency | `4e4ca8a` | Ran 1445 tests in 1.141s | Ran 1446 tests in 1.147s |
| 9: docs/plans | This documentation commit | Ran 1446 tests in 1.362s | Ran 1446 tests in 1.276s |

- Commit identities checked with `git log --oneline origin/main..HEAD`; steps 1-4 were already on `origin/main` at `a56daf5`, so their hashes were checked in the preceding history too.
- Interim caveat: between steps 3 and 5, the TUI ran routine callbacks off the Textual loop. Step 5 removed the TUI, ending that interim condition.
- Decision A boundary shift: step 6 stripped widget access from prompts/replay/backend/interfaces before dropping host stubs; step 7 deleted remaining terminal state and verbs. `PromptState` keeps only `haul_params`; rename later. `home set <system>` now runs through the server.
- Step 9 marks 0008 superseded and 0020 built, updates Control Room/travel/haul status and the index, and archives displaced feature detail. AGENTS.md/CLAUDE.md contain no stale TUI/Textual rule; their `ship_controls.py` instructions remain correct and unchanged. Corrected the NodeLoop docstring and removed the old `control-room.png` screenshot; only historical plan 0006 referenced it, now annotated.
- Validation: `uv run python3 -m unittest discover -s tests` passes (1446 tests, one skipped); `uv run ruff format .` leaves 880 files unchanged, `uv run ruff check .` passes, and `uv run --group typecheck pyright` reports zero errors/warnings. Iteration filenames validated and archive regenerated.
- Timing report: 1446 tests in 1.228s; the preceding full-suite result of 1.276s is the budget check (limit 1.0122s). EDDN store/migration and market snapshot tests remain the main hotspots; no performance implementation changes in this docs step.

## Follow-ups

- **PENDING after step 9, before merging:** live Stop now, Stop after run, pause/resume on `/haul` and a hub page viewing a peer. This session did not perform that check.
- Keep `NodeLoop` until the live check; simplify later. Keep saved command history/default haul/hydrate history so old state loads; remove in a follow-up. Rename the reduced `PromptState` later.
- Profile and fix remaining test performance separately; compare wall-clock repeated file runs before optimizing. No push, version change or release in step 9.

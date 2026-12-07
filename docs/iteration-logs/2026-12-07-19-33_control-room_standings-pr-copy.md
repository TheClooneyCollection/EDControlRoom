# Iteration Log

- Area: `control-room`
- Title: `standings-pr-copy`
- Started: `2026-12-07 19:33`

## Summary

- Removed helper text under Reputation and Ranks; factions now says Current System standings followed by the current system. Added the requested permit double-click destination hint.

## Changes

- Preparing a separate Standings PR against codex/mission-tracker-v2, which is still open as PR 29. Only Standings code/docs and this chat's December 7 logs are included; older pending notes and mixed runtime status changes remain local.
- Final full suite passes: 1486 tests in 9.535s (7 skipped), above the 1.0402s budget. Ruff format/check, Pyright, JS syntax and offline browser checks pass. Documented the session-start limitation for rank progress and reputation.

## Follow-ups

- Live game/session reload checks remain; no server restart requested. Confirmed permit runtime data stays in the local journal database and is not part of Git.

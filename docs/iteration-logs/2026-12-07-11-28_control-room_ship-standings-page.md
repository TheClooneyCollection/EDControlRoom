# Iteration Log

- Area: `control-room`
- Title: `ship-standings-page`
- Started: `2026-12-07 11:28`

## Summary

- Added SHIP / Standings on branch `codex/ship-standings`, branched from the existing mission-tracker-v2 checkout. No live server restart, deployment, game commands, commit or push.

## Changes

- `/standings` reuses the shared sidebar, topbar, session/token chips, banner, panels and history-table CSS. Ordered tables show superpower reputation bands/scores, current-system minor factions, named career/navy ranks and recorded percentage progress, then permit awards.
- Authenticated `/api/standings` reads a single node's stored journal on the hub/standalone; peers request their own history from the hub. Unknown values remain unknown; system changes clear old factions; promotions discard the old rank's percentage; a changed Commander identity clears prior standings. Polls every 5 seconds with recorded timestamps, no-cache fetches and stale-data messaging on errors.
- Permit awards come from MissionCompleted.PermitsAwarded. Current-system entries are bold; double-click or the keyboard/touch Nav button opens Controls with nav_system prefilled and preserves the node/token. No navigation command is sent automatically.
- Full suite: 1482 tests in 10.014s, OK (7 skipped), above 1.0374s budget. Required timing report: 9.538s; slowest existing cases included destination-distance retry (0.222s), EDDN snapshot import (0.171s), migrations (0.143s), coordinate retry (0.132s). No unrelated timing optimization attempted. Ruff format/check and Pyright pass; JS syntax passes.
- Offline Playwright checks pass for desktop plus widths 1024/768/390, escaping, current permit emphasis, retained rows/error warning, and double-click into Controls with no flight command. Local previews: artifacts/standings-desktop.png and standings-mobile.png. Permit interaction uses synthetic awards, to exercise the interaction independently of live history.

## Permit-source findings

- Inspected journal exports, local settings/cache files and readable installation logs/configuration. No complete owned-permit inventory was found.
- Network timing logs show a request to the game-server permits resource, but contain no response payload or usable local inventory.
- Frontier Journal Manual v38 documents PermitsAwarded, not a full permit snapshot: https://hosting.zaonce.net/community/journal/v38/Journal_Manual_v38.pdf (sections 8.22, 3.13, 15.1).
- Community-maintained CAPI endpoint/profile documentation has no permit-list field: https://github.com/Athanasius/fd-api/blob/main/docs/FrontierDevelopments-CAPI-endpoints.md. No authenticated account API was queried.

## Follow-ups

- User asked whether the game records permits anywhere instead of choosing the optional manual-entry path. Retain clearly labeled recorded awards only; complete inventory remains unavailable from verified readable sources. No inferred rank-based permits or manual list added.
- Restart the desired Control Room instance when ready to view the new route. Live in-game jump/promotion checks remain; offline and endpoint checks are complete.

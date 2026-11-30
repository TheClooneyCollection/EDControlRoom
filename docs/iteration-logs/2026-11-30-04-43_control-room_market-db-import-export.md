# Iteration Log

- Area: `control-room`
- Title: `market-db-import-export`
- Started: `2026-11-30 04:43`

## Summary

M16 (plan 0026): `/routes` EDDN listener panel gets Export and Import buttons for the market database, so sharing a snapshot no longer needs the terminal. Built as five parts on one branch (A snapshot functions, B store backup, C endpoints, D page, E docs), integrated by cherry-pick.

## Changes

- `edcr/market_snapshot.py`: `write_snapshot(include_services=)`, `write_export_file`, `import_file` (gunzip, `quick_check`, schema check, `migrate_file` for older, backup, newest-wins merge, `skipped_old` count), `FileImport`, `NewerSchema` (409), `BadSnapshot` (400). CLI `write` gains `--no-services`.
- `EddnStore.backup_to`: `VACUUM INTO` a temp sibling, atomic replace; the server keeps one `<db>.pre-import.bak`.
- `GET /api/eddn-export?services=1|0` and `POST /api/eddn-import` (raw gzip body, 512 MB cap, one job at a time, peer 409 naming the hub, 503 without a store); `/api/eddn-status` carries `database_io`. Errors are `{"detail": ...}`.
- `web/routes.html`, `web/eddn-status.js`: Export, Include station services, Import with inline confirm and result line; hidden when `database_io` is false.
- `docs/user/trade-routes.md`: button path first, CLI second.

## Follow-ups

- Not tried in a live browser or against a real 30 MB snapshot; no pre-existing older-schema fixture exists (`SCHEMA_VERSION` is 1), so the migrate branch only delegates to `migrate_file`.
- Full-suite time was already over the 0.0007 s/test budget before this mission (about 1.3 s for 1450 tests); existing web fixtures dominate.

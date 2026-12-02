# 0026: Market Database Import and Export Buttons

## Status

Decisions from the user 2026-11-30 (via main, user AFK); points marked *defaulted, confirm* still need the user's nod. Built 2026-11-30 (M16), on main, including export/import progress. `FileImport` also carries `skipped_old`.

## Why

Sharing market data today means running `tools/market_snapshot.py write` and `fetch "file://…"` in a terminal ([trade-routes.md](../user/trade-routes.md#sharing-a-snapshot-as-files)). Two buttons on `/routes` should do the same from the browser.

## Findings (2026-11-30)

- `write_snapshot(db_path, out_dir, now=)` (`edcr/market_snapshot.py`) makes a `VACUUM INTO` copy of the live WAL store, stamps `user_version = SCHEMA_VERSION` and gzips it as `markets-<time>.sqlite3.gz` plus `manifest.json`. The copy holds every table: systems, stations, markets, prices, carriers, station services.
- `EddnStore.import_database(path, min_updated_at=)` (`edcr/eddn/store.py:260`) merges newest-wins in one transaction under the store lock, keeps pending listener writes, skips station services when the snapshot has no `station_services_seen` table, and rejects any schema other than `SCHEMA_VERSION`. `migrate_file(path)` upgrades an older copy first; `fetch_and_import` does this when `manifest["schema"] < SCHEMA_VERSION`.
- `SnapshotRefresh.import_database` (`edcr/market_snapshot_refresh.py:41`) guards against importing into a store that shutdown already closed. A web import needs the same guard.
- `POST /api/eddn` (`edcr/control_room/server/app.py:1170`) is the model for auth, the peer 409 naming the hub, and the 503 when the server lacks what it needs. `/routes` has the EDDN banner and listener panel (`web/routes.html:189`, `web/eddn-status.js`).
- No multipart parser is installed (Starlette needs `python-multipart`), so the upload sends the file as the raw request body.

## Decisions (from the user)

- Data: the EDDN market store only. No haul history, no journal events, no recent markets.
- Station services are optional: an export-time checkbox, *Include station services*.
- Buttons live on `/routes`.
- Import merges, newest wins. It never replaces the store.
- Hub and standalone only. A peer hides the buttons, and its endpoints answer 409 naming the hub, like `POST /api/eddn`.

## Defaulted, confirm

1. File format: export downloads the single `markets-<time>.sqlite3.gz`, no manifest. Import accepts that file and also one taken from a CLI export folder. The schema is read from the file's `user_version`, so no manifest is needed.
2. Checkbox default: station services included (checked), since the CLI export includes them.
3. Age floor: import uses the same `eddn.max_age_days` (7 days) floor as snapshot fetch, so stale markets are skipped. The result names how many were skipped.
4. Backup: before merging, the server writes `<db>.pre-import.bak` with `VACUUM INTO`, replacing the previous one (one backup kept). The merge itself is already one transaction, so a failed import leaves the store untouched.
5. Listener: stays running. The store lock already serializes the import with listener writes; no stop is needed for a merge.
6. Size cap: uploads over 512 MB (compressed) get 413. The file is streamed to a temp file, never held in memory.
7. Validation: gunzip, `PRAGMA quick_check`, then schema: older runs `migrate_file`, newer gets 409 "This file is from a newer EDCR; update this hub first", 0 or unknown gets 400.
8. One import or export at a time per server: a second request gets 409 "An import or export is already running".
9. Result shown inline under the buttons: imported markets, prices, systems, stations, carriers, station services, skipped-too-old count, backup path, duration. Errors show in the banner's alert style.

## Rejected

- Replace mode: the user chose merge only, and replace would need the listener stopped.
- Forwarding uploads from a peer to the hub: a peer has no market store, and 30 MB through the hub link adds work for no gain.
- Haul history in the same file: it is the user's own profit data, different shape (JSONL), and not asked for.

## Design

### A. Snapshot functions (`edcr/market_snapshot.py`, `tests/test_market_snapshot.py`)

```python
def write_snapshot(db_path: Path, out_dir: Path, *, now: Callable[[], datetime],
                   include_services: bool) -> Manifest
    """include_services=False drops station_service and station_services_seen from the frozen copy."""

def write_export_file(db_path: Path, out_dir: Path, *, now: Callable[[], datetime],
                      include_services: bool) -> Path
    """write_snapshot into out_dir; return the .gz path. Caller owns and deletes out_dir."""

@dataclass(frozen=True)
class FileImport:
    counts: SnapshotImport
    schema: int                 # schema of the file before any migration
    backup: Path
    duration_s: float

class NewerSchema(ValueError): ...    # endpoint maps to 409
class BadSnapshot(ValueError): ...    # not gzip, not SQLite, quick_check failed, schema 0 / unknown: 400

def import_file(gz_path: Path, store: SnapshotStore, *, backup: Callable[[], Path],
                now: Callable[[], float], max_age_s: float) -> FileImport
    """Gunzip to a temp file, validate, migrate_file when older, call backup(), then store.import_database."""
```

The CLI `write` passes `include_services=True` (adds an `--no-services` flag). No change to `import_database`.

### B. Store backup (`edcr/eddn/store.py`, `tests/test_eddn_store.py`)

```python
def backup_to(self, path: Path) -> Path:
    """VACUUM INTO a temp file beside path under the store lock, then replace path atomically."""
```

### C. Server (`edcr/control_room/server/app.py`, `edcr/control_room/server/serve.py`, `tests/test_control_room_server*.py`)

- `create_app` gains two required parameters, wired in `serve.py` (None when the server has no market store):
  - `export_market_db: Callable[[bool], Path] | None`: `include_services` in, `.gz` path out.
  - `import_market_db: Callable[[Path], FileImport] | None`: uses the store's closed-store guard (shared with `SnapshotRefresh`), `backup_to(<db>.pre-import.bak)` and `eddn.max_age_days`.
- `GET /api/eddn-export?services=1|0` returns the file as `application/gzip` with `Content-Disposition: attachment; filename=markets-<time>.sqlite3.gz`, deleting the temp dir after sending.
- `POST /api/eddn-import` streams the raw body (`Content-Type: application/gzip`) to a temp file, then returns `{"imported": {...counts}, "skipped_old": int, "schema": int, "backup": str, "duration_s": float}`.
- Both: auth as other `/api/*`; peer 409 `"The market database lives on the hub; import/export on <hub name>"`; no store 503; busy 409; 413 over the cap; run off the event loop with `asyncio.to_thread`.
- `/api/eddn-status` gains `"database_io": bool` (true on hub/standalone with a store) so the page knows whether to show the buttons.

### D. Page (`web/routes.html`, `web/eddn-status.js`, `web/haul-ui.css` if needed)

- In the EDDN listener panel: *Export* button, *Include station services* checkbox (checked), *Import* button with a hidden `<input type=file accept=".gz">`. Shown only when `database_io` is true.
- Export: `fetch` the export URL, save the blob with the server's filename; button reads *Exporting…* while busy.
- Import: confirm text "Merge this file into the market database? Newer local markets are kept, and a backup is written first.", shown inline (no browser `confirm()`), then `fetch` POST with the file as the body; *Importing…* while busy; result line or error below.
- After import, refresh the EDDN chip and status at once.

### E. Docs (`docs/user/trade-routes.md`)

- "Sharing a snapshot as files" gains the button path first, CLI second; note the backup file and that a peer uses its hub's `/routes`.

## Parts

A and B are independent. C depends only on the signatures above and can start at once against them. D depends only on C's JSON shape. E can be written any time. One worker per part; the interface integrates. Tests: `uv run python3 -m unittest discover -s tests`, inside the per-test runtime budget (use small fixture stores, no real 30 MB files).

"""Write a verbatim market database snapshot, including every stored table.

Publish only from the VPS database holding EDDN data only, never a hub database:
privacy comes from the source database, not from stripping records here.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import shutil
import sqlite3
import zlib
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from time import perf_counter
from typing import ContextManager, Protocol, TypedDict, cast
from urllib.parse import urljoin
from urllib.request import Request

from edcr.eddn.store import SCHEMA_VERSION, SnapshotImport, migrate_file
from edcr.version import get_current_version

MAX_UNCOMPRESSED_BYTES = 4 * 1024**3


class Manifest(TypedDict):
    file: str
    created_at: str
    newest_market_at: str | None
    markets: int
    prices: int
    bytes: int
    sha256: str
    schema: int


def _utc(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def write_snapshot(
    db_path: Path, out_dir: Path, *, now: Callable[[], datetime], include_services: bool
) -> Manifest:
    """Copy a live WAL database read-only and describe the resulting frozen copy."""
    created = now()
    if created.utcoffset() is None:
        raise ValueError("Snapshot time must include a timezone")
    filename = f"markets-{created.astimezone(UTC):%Y%m%dT%H%MZ}.sqlite3.gz"
    out_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".market-snapshot-", dir=out_dir) as tmp:
        frozen = Path(tmp) / "markets.sqlite3"
        with closing(
            sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True)
        ) as source:
            version = source.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, SCHEMA_VERSION):
                raise ValueError(
                    f"Unsupported market schema {version}; expected {SCHEMA_VERSION}"
                )
            source.execute("VACUUM INTO ?", (str(frozen),))
        # Upgrade the disposable copy, never relabel an old shape or alter the live source.
        if version == 0:
            migrate_file(frozen)
        with closing(sqlite3.connect(frozen)) as snapshot:
            if not include_services:
                snapshot.execute("DROP TABLE IF EXISTS station_service")
                snapshot.execute("DROP TABLE IF EXISTS station_services_seen")
                snapshot.execute("VACUUM")
            markets, newest = snapshot.execute(
                "SELECT COUNT(*), MAX(updated_at) FROM market"
            ).fetchone()
            prices = snapshot.execute("SELECT COUNT(*) FROM price").fetchone()[0]
        compressed = Path(tmp) / filename
        with (
            frozen.open("rb") as input_file,
            gzip.open(compressed, "wb", compresslevel=9) as output,
        ):
            shutil.copyfileobj(input_file, output)
        with compressed.open("rb") as output:
            digest = hashlib.file_digest(output, "sha256").hexdigest()
        manifest = Manifest(
            file=filename,
            created_at=_utc(created),
            newest_market_at=None
            if newest is None
            else _utc(datetime.fromtimestamp(newest, UTC)),
            markets=markets,
            prices=prices,
            bytes=compressed.stat().st_size,
            sha256=digest,
            schema=SCHEMA_VERSION,
        )
        staged_manifest = Path(tmp) / "manifest.json"
        staged_manifest.write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
        compressed.replace(out_dir / filename)
        staged_manifest.replace(out_dir / "manifest.json")
    return manifest


def write_export_file(
    db_path: Path, out_dir: Path, *, now: Callable[[], datetime], include_services: bool
) -> Path:
    """Write an export in the caller-owned directory and return its gzip path."""
    manifest = write_snapshot(
        db_path, out_dir, now=now, include_services=include_services
    )
    return out_dir / manifest["file"]


def prune_snapshots(out_dir: Path, keep: int) -> None:
    """Keep the newest timestamped artifacts after their manifest is published."""
    if keep < 1:
        raise ValueError("keep must be a positive integer")
    for old in sorted(out_dir.glob("markets-*.sqlite3.gz"), reverse=True)[keep:]:
        old.unlink()


class DownloadStream(Protocol):
    def read(self, size: int = -1) -> bytes: ...


UrlOpen = Callable[[Request], ContextManager[DownloadStream]]


def _snapshot_request(url: str) -> Request:
    return Request(
        url, headers={"User-Agent": f"EDControlRoom/{get_current_version()}"}
    )


@dataclass(frozen=True)
class FetchResult:
    file: str
    created_at: str
    newest_market_at: str | None
    bytes: int
    counts: SnapshotImport
    seconds: float


def read_manifest(url: str, *, urlopen: UrlOpen) -> Manifest:
    """Reject incompatible or malformed metadata before requesting its artifact."""
    with urlopen(_snapshot_request(url)) as response:
        value = json.loads(response.read())
    if not isinstance(value, dict):
        raise ValueError("Snapshot manifest must be an object")
    if type(value.get("schema")) is int and value["schema"] > SCHEMA_VERSION:
        raise ValueError(
            f"VPS snapshot schema {value['schema']} is newer than this hub ({SCHEMA_VERSION}); update the hub"
        )
    if type(value.get("schema")) is not int or value["schema"] < 1:
        raise ValueError(
            f"Unsupported market schema {value.get('schema')}; expected {SCHEMA_VERSION}"
        )
    for key in ("markets", "prices", "bytes"):
        if type(value.get(key)) is not int or value[key] < 0:
            raise ValueError(f"Invalid manifest {key}")
    if not isinstance(value.get("file"), str) or not value["file"]:
        raise ValueError("Invalid manifest file")
    digest = value.get("sha256")
    if (
        not isinstance(digest, str)
        or len(digest) != 64
        or any(c not in "0123456789abcdefABCDEF" for c in digest)
    ):
        raise ValueError("Invalid manifest sha256")
    for key in ("created_at", "newest_market_at"):
        timestamp = value.get(key)
        if key == "newest_market_at" and key in value and timestamp is None:
            continue
        if (
            not isinstance(timestamp, str)
            or datetime.fromisoformat(timestamp.replace("Z", "+00:00")).utcoffset()
            is None
        ):
            raise ValueError(f"Invalid manifest {key}")
    return cast(Manifest, value)


def download_snapshot(
    manifest: Manifest, base_url: str, dest_dir: Path, *, urlopen: UrlOpen
) -> Path:
    """Hash the compressed stream while decompressing; return only a verified file."""
    digest = hashlib.sha256()
    size = 0

    class HashingReader:
        def __init__(self, stream: DownloadStream) -> None:
            self.stream = stream

        def read(self, count: int = -1) -> bytes:
            nonlocal size
            data = self.stream.read(count)
            digest.update(data)
            size += len(data)
            return data

    dest_dir.mkdir(parents=True, exist_ok=True)
    temporary = NamedTemporaryFile(
        prefix=".market-import-", suffix=".sqlite3", dir=dest_dir, delete=False
    )
    path = Path(temporary.name)
    try:
        with temporary as output:
            with urlopen(
                _snapshot_request(urljoin(base_url, manifest["file"]))
            ) as response:
                with gzip.GzipFile(
                    fileobj=HashingReader(response), mode="rb"
                ) as source:
                    shutil.copyfileobj(source, output, length=1024 * 1024)
            if digest.hexdigest() != manifest["sha256"].lower():
                raise ValueError("Snapshot sha256 mismatch")
            if size != manifest["bytes"]:
                raise ValueError("Snapshot byte count mismatch")
    except BaseException:
        # The context closes first, including on flush errors, for Windows unlink.
        path.unlink(missing_ok=True)
        raise
    return path


class SnapshotStore(Protocol):
    def import_database(
        self, path: Path, *, min_updated_at: float
    ) -> SnapshotImport: ...


@dataclass(frozen=True)
class FileImport:
    counts: SnapshotImport
    schema: int
    backup: Path
    duration_s: float
    skipped_old: int


class NewerSchema(ValueError):
    """The uploaded file requires a newer EDCR."""


class BadSnapshot(ValueError):
    """The uploaded file is not a supported, intact market snapshot."""


# import_database uses SELECT * for these tables, so column order is part of
# the snapshot format. Keep this contract aligned with the store migration ladder.
_IMPORT_COLUMNS = {
    "system": ("address", "name", "x", "y", "z", "updated_at", "allegiance"),
    "station": (
        "market_id",
        "system_address",
        "system_name",
        "name",
        "type",
        "dist_ls",
        "max_pad",
        "updated_at",
        "allegiance",
    ),
    "market": ("market_id", "system_name", "station_name", "is_carrier", "updated_at"),
    "price": ("market_id", "commodity", "buy", "sell", "supply", "demand"),
    "carrier_access": ("market_id", "access", "updated_at"),
    "carrier_name": ("callsign", "name", "updated_at"),
    "carrier_seen": ("callsign", "system_address", "seen_at"),
    "carrier_scan": ("system_address", "scanned_at"),
}
_SERVICE_COLUMNS = {
    "station_services_seen": ("market_id", "updated_at"),
    "station_service": ("service", "market_id"),
}


def _validate_import_tables(db: sqlite3.Connection) -> None:
    tables = {
        row[0]
        for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    expected = dict(_IMPORT_COLUMNS)
    if tables.intersection(_SERVICE_COLUMNS):
        expected.update(_SERVICE_COLUMNS)
    for table, columns in expected.items():
        if table not in tables:
            raise BadSnapshot(f"Snapshot is missing table {table}")
        info = db.execute(f'PRAGMA table_xinfo("{table}")').fetchall()
        if tuple(row[1] for row in info) != columns or any(row[6] for row in info):
            raise BadSnapshot(f"Invalid snapshot columns in {table}")


def import_file(
    gz_path: Path,
    store: SnapshotStore,
    *,
    backup: Callable[[], Path],
    now: Callable[[], float],
    max_age_s: float,
) -> FileImport:
    """Validate a disposable copy, back up the live store, then merge newest wins."""
    started = now()
    min_updated_at = started - max_age_s
    with TemporaryDirectory(prefix="market-file-import-") as tmp:
        path = Path(tmp) / "markets.sqlite3"
        try:
            with gzip.open(gz_path, "rb") as source, path.open("wb") as output:
                size = 0
                while chunk := source.read(
                    min(1024 * 1024, MAX_UNCOMPRESSED_BYTES - size + 1)
                ):
                    size += len(chunk)
                    if size > MAX_UNCOMPRESSED_BYTES:
                        raise BadSnapshot(
                            f"Snapshot exceeds the {MAX_UNCOMPRESSED_BYTES}-byte uncompressed limit"
                        )
                    output.write(chunk)
        except (gzip.BadGzipFile, EOFError, zlib.error) as error:
            raise BadSnapshot("Invalid or incomplete gzip snapshot") from error
        try:
            with closing(sqlite3.connect(path)) as db:
                if db.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                    raise BadSnapshot("Snapshot integrity check failed")
                schema = db.execute("PRAGMA user_version").fetchone()[0]
            if schema > SCHEMA_VERSION:
                raise NewerSchema(
                    "This file is from a newer EDCR; update this hub first"
                )
            if schema < 1:
                raise BadSnapshot(f"Unsupported market schema {schema}")
            if schema < SCHEMA_VERSION:
                try:
                    migrate_file(path)
                except ValueError as error:
                    raise BadSnapshot(str(error)) from error
            with closing(sqlite3.connect(path)) as db:
                _validate_import_tables(db)
                skipped_old = db.execute(
                    "SELECT COUNT(*) FROM market WHERE updated_at < ?",
                    (min_updated_at,),
                ).fetchone()[0]
        except sqlite3.DatabaseError as error:
            raise BadSnapshot("Invalid SQLite market snapshot") from error
        backup_path = backup()
        counts = store.import_database(path, min_updated_at=min_updated_at)
    return FileImport(counts, schema, backup_path, now() - started, skipped_old)


def fetch_and_import(
    manifest_url: str,
    store: SnapshotStore,
    *,
    urlopen: UrlOpen,
    now: Callable[[], float],
    max_age_s: float,
    known_file: str | None,
) -> FetchResult | None:
    manifest = read_manifest(manifest_url, urlopen=urlopen)
    if manifest["file"] == known_file:
        return None
    return import_snapshot(
        manifest, manifest_url, store, urlopen=urlopen, now=now, max_age_s=max_age_s
    )


def import_snapshot(
    manifest: Manifest,
    manifest_url: str,
    store: SnapshotStore,
    *,
    urlopen: UrlOpen,
    now: Callable[[], float],
    max_age_s: float,
) -> FetchResult:
    started = perf_counter()
    with TemporaryDirectory(prefix="market-import-") as tmp:
        path = download_snapshot(manifest, manifest_url, Path(tmp), urlopen=urlopen)
        if manifest["schema"] < SCHEMA_VERSION:
            migrate_file(path)
        counts = store.import_database(path, min_updated_at=now() - max_age_s)
    return FetchResult(
        manifest["file"],
        manifest["created_at"],
        manifest["newest_market_at"],
        manifest["bytes"],
        counts,
        perf_counter() - started,
    )

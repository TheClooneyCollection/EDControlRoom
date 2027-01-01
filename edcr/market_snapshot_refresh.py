"""Background startup gap filling and periodic hosted market snapshots."""

from __future__ import annotations

import threading
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from edcr.eddn.store import EddnStore, SnapshotImport
from edcr.market_snapshot import UrlOpen, import_snapshot, read_manifest


class _Stopped(Exception):
    pass


class SnapshotRefresh:
    """Own the worker and synchronize shutdown with database access."""

    def __init__(
        self,
        store: EddnStore,
        stop: threading.Event,
        status: dict[str, Any],
        listener_on: Callable[[], bool],
    ):
        self._listener_on = listener_on
        self._store = store
        self._stop = stop
        self._status = status
        self._lock = threading.Lock()
        self._database_lock = threading.Lock()
        self._thread: threading.Thread | None = None

    def status(self) -> dict[str, Any]:
        with self._lock:
            status = dict(self._status)
        if status["url"] and self._listener_on():
            status.update(mode="startup_only", next_check_at=None)
        return status

    def _update(self, **values: Any) -> None:
        with self._lock:
            self._status.update(values)

    def import_database(self, path: Path, *, min_updated_at: float) -> SnapshotImport:
        # Downloads can finish after shutdown. Never let them use a closed store.
        with self._database_lock:
            if self._stop.is_set():
                raise _Stopped()
            return self._store.import_database(path, min_updated_at=min_updated_at)

    def stop(self) -> None:
        self._stop.set()
        # An import already in progress must finish before the owner closes SQLite.
        with self._database_lock:
            pass
        if self._thread is not None:
            self._thread.join(timeout=0.2)
        self._update(next_check_at=None)


def start_snapshot_refresh(
    store: EddnStore,
    *,
    manifest_url: str,
    refresh_s: float,
    listener_on: Callable[[], bool],
    max_age_s: float,
    urlopen: UrlOpen,
    now: Callable[[], float],
    log: Callable[[str], None],
    stop: threading.Event,
) -> SnapshotRefresh:
    mode = "off" if not manifest_url else "startup_only" if listener_on() else "timer"
    refresh = SnapshotRefresh(
        store,
        stop,
        {
            "url": manifest_url,
            "mode": mode,
            "last_check_at": None,
            "last_fetch_at": None,
            "file": None,
            "snapshot_created_at": None,
            "newest_market_at": None,
            "markets_imported": 0,
            "prices_imported": 0,
            "next_check_at": None,
            "skip_reason": None,
            "error": None,
        },
        listener_on,
    )

    def skip(reason: str) -> None:
        refresh._update(skip_reason=reason, error=None)
        log(f"Market snapshot: skipped: {reason}")

    def check(*, startup: bool) -> None:
        refresh._update(last_check_at=now(), skip_reason=None)
        try:
            manifest = read_manifest(manifest_url, urlopen=urlopen)
            if stop.is_set():
                return
            if manifest["file"] == refresh.status()["file"]:
                skip(f"already imported {manifest['file']}")
                return
            if startup:
                with refresh._database_lock:
                    if stop.is_set():
                        return
                    counts = store.counts()
                # A few live listener writes can make a nearly empty database look fresh.
                if (
                    counts.markets * 2 >= manifest["markets"]
                    and counts.newest_market_at is not None
                    and now() - counts.newest_market_at <= 3600
                ):
                    skip(f"local {counts.markets:,} of {manifest['markets']:,} markets")
                    return
            result = import_snapshot(
                manifest,
                manifest_url,
                refresh,
                urlopen=urlopen,
                now=now,
                max_age_s=max_age_s,
            )
            if stop.is_set():
                return
            fetched_at = now()
            refresh._update(
                error=None,
                last_fetch_at=fetched_at,
                file=result.file,
                snapshot_created_at=result.created_at,
                newest_market_at=result.newest_market_at,
                markets_imported=result.counts.markets,
                prices_imported=result.counts.prices,
            )
            age = (
                "unknown"
                if result.newest_market_at is None
                else f"{max(0, fetched_at - datetime.fromisoformat(result.newest_market_at.replace('Z', '+00:00')).timestamp()) / 3600:.1f} h"
            )
            log(
                f"Market snapshot: {result.file}, {result.bytes / 1_000_000:.1f} MB, data {age} old, "
                f"{result.counts.markets} markets and {result.counts.prices} prices imported in {result.seconds:.1f} s"
            )
        except _Stopped:
            return
        except Exception as exc:
            if not stop.is_set():
                message = " ".join(str(exc).splitlines())
                refresh._update(error=message)
                log(f"Warning: Market snapshot: {message}")

    def run() -> None:
        try:
            if stop.is_set():
                return
            check(startup=True)
            if listener_on():
                return
            while not stop.is_set():
                refresh._update(next_check_at=now() + refresh_s)
                if stop.wait(refresh_s) or listener_on():
                    break
                check(startup=False)
        except Exception as exc:
            if not stop.is_set():
                message = " ".join(str(exc).splitlines())
                refresh._update(error=message)
                log(f"Warning: Market snapshot: {message}")
        finally:
            refresh._update(next_check_at=None)

    if manifest_url:
        refresh._thread = threading.Thread(
            target=run, name="market-snapshot", daemon=True
        )
        refresh._thread.start()
    return refresh

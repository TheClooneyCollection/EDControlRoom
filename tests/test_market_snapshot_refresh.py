import gzip
import hashlib
import io
import json
import sqlite3
import threading
import unittest
from contextlib import closing
from types import SimpleNamespace

from edcr.eddn.store import SCHEMA_VERSION, EddnStore, SnapshotImport
from edcr.market_snapshot_refresh import start_snapshot_refresh
from edcr.version import get_current_version
from tests.test_eddn import memory_store
from tests.test_market_snapshot_fetch import market, packed


class ControlledStop:
    def __init__(self, steps=()):
        self.steps = iter(steps)
        self.stopped = False
        self.finished = threading.Event()
        self.waits = []

    def is_set(self):
        return self.stopped

    def set(self):
        self.stopped = True

    def wait(self, seconds):
        self.waits.append(seconds)
        step = next(self.steps, None)
        if step is None:
            self.set()
            self.finished.set()
            return True
        step()
        return False


class RecordingStore:
    def __init__(self, newest=None):
        self.newest = newest
        self.imported = []

    def counts(self):
        return SimpleNamespace(
            markets=int(self.newest is not None), newest_market_at=self.newest
        )

    def import_database(self, path, *, min_updated_at):
        self.imported.append((path.read_bytes(), min_updated_at))
        return SnapshotImport(markets=2, prices=3, stations=0, systems=0, carriers=0)


class SnapshotRefreshTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with closing(sqlite3.connect(":memory:")) as connection:
            EddnStore(connection, backup=lambda start, target: None)
            cls.database = connection.serialize()
        cls.payload = gzip.compress(cls.database)

    def start(
        self,
        *,
        listener=False,
        newest=None,
        store=None,
        markets=2,
        steps=(),
        fail=False,
        stop_download=False,
        url="https://example.invalid/manifest.json",
    ):
        self.clock = 10000.0
        self.filename = "first.sqlite3.gz"
        self.requests = []
        self.user_agents = []
        self.logs = []
        self.logged = threading.Event()
        self.store = store if store is not None else RecordingStore(newest)
        self.stop = ControlledStop(steps)
        self.fail = fail

        def open_url(request):
            self.user_agents.append(request.get_header("User-agent"))
            url = request.full_url
            self.requests.append(url)
            if self.fail:
                raise OSError("offline\nretry later")
            if url.endswith("manifest.json"):
                return io.BytesIO(
                    json.dumps(
                        dict(
                            file=self.filename,
                            created_at="1970-01-01T02:00:00Z",
                            newest_market_at="1970-01-01T02:00:00Z",
                            markets=markets,
                            prices=3,
                            bytes=len(self.payload),
                            sha256=hashlib.sha256(self.payload).hexdigest(),
                            schema=SCHEMA_VERSION,
                        )
                    ).encode()
                )
            if stop_download:
                self.stop.set()
                self.stop.finished.set()
            return io.BytesIO(self.payload)

        def log(line):
            self.logs.append(line)
            self.logged.set()

        refresh = start_snapshot_refresh(
            self.store,
            manifest_url=url,
            refresh_s=30,
            listener_on=listener if callable(listener) else lambda: listener,
            max_age_s=1000,
            urlopen=open_url,
            now=lambda: self.clock,
            log=log,
            stop=self.stop,
        )
        self.addCleanup(refresh.stop)
        return refresh

    def test_enabling_listener_during_timer_wait_stops_further_downloads(self):
        active = []
        refresh = self.start(
            listener=lambda: bool(active), steps=(lambda: active.append(True),)
        )
        refresh._thread.join(2)
        self.assertFalse(refresh._thread.is_alive())
        self.assertEqual(len(self.requests), 2)  # Only the startup manifest and data.
        self.assertEqual(refresh.status()["mode"], "startup_only")
        self.assertIsNone(refresh.status()["next_check_at"])

    def test_listener_fills_startup_gap_without_timer(self):
        refresh = self.start(listener=True)
        self.assertTrue(self.logged.wait(2))
        refresh.stop()
        self.assertEqual(
            self.user_agents, [f"EDControlRoom/{get_current_version()}"] * 2
        )
        self.assertEqual(self.stop.waits, [])
        status = refresh.status()
        self.assertEqual(
            (status["mode"], status["next_check_at"]), ("startup_only", None)
        )
        self.assertEqual(
            (status["markets_imported"], status["prices_imported"]), (2, 3)
        )
        self.assertEqual(len(self.store.imported), 1)
        self.assertIn("2 markets and 3 prices imported", self.logs[0])

    def test_sparse_startup_fills_gaps_and_preserves_live_prices(self):
        store = memory_store()
        self.addCleanup(store.close)
        store.save([market(timestamp=9999, names=("platinum",))])
        self.payload = gzip.compress(
            packed([market(key, timestamp=9500) for key in (1, 2, 3)])
        )
        refresh = self.start(listener=True, store=store, markets=3)
        self.assertTrue(self.logged.wait(2))
        self.assertEqual(refresh.status()["markets_imported"], 2)
        self.assertEqual(store.counts().markets, 3)
        self.assertEqual(
            store._db.execute(
                "SELECT commodity FROM price WHERE market_id=1"
            ).fetchall(),
            [("platinum",)],
        )

    def test_fresh_startup_at_half_or_more_checks_only_manifest(self):
        for markets in (1, 2):
            refresh = self.start(listener=True, newest=9999, markets=markets)
            self.assertTrue(self.logged.wait(2))
            refresh.stop()
            self.assertEqual(self.requests, ["https://example.invalid/manifest.json"])
            reason = f"local 1 of {markets} markets"
            self.assertEqual(refresh.status()["skip_reason"], reason)
            self.assertEqual(refresh.status()["last_check_at"], 10000)
            self.assertEqual(self.logs, [f"Market snapshot: skipped: {reason}"])

    def test_stale_startup_imports_despite_full_coverage(self):
        self.start(listener=True, newest=6399, markets=1)
        self.assertTrue(self.logged.wait(2))
        self.assertEqual(len(self.store.imported), 1)

    def test_disabled_url_does_not_check(self):
        refresh = self.start(listener=True, url="")
        self.assertIsNone(refresh.status()["last_check_at"])
        self.assertEqual(self.requests, [])
        self.assertEqual(self.logs, [])

    def test_offline_listener_startup_warns_and_finishes(self):
        refresh = self.start(listener=True, newest=9999, fail=True)
        refresh._thread.join(2)
        self.assertFalse(refresh._thread.is_alive())
        self.assertEqual(refresh.status()["error"], "offline retry later")
        self.assertEqual(self.logs, ["Warning: Market snapshot: offline retry later"])

    def test_timer_imports_after_startup_coverage_skip(self):
        refresh = self.start(newest=9999, steps=(lambda: None,))
        self.assertTrue(self.stop.finished.wait(2))
        self.assertEqual(len(self.store.imported), 1)
        self.assertIsNone(refresh.status()["skip_reason"])

    def test_same_file_reports_skip(self):
        refresh = self.start(steps=(lambda: None,))
        self.assertTrue(self.stop.finished.wait(2))
        self.assertEqual(len(self.requests), 3)
        reason = "already imported first.sqlite3.gz"
        self.assertEqual(refresh.status()["skip_reason"], reason)
        self.assertEqual(self.logs[-1], f"Market snapshot: skipped: {reason}")

    def test_timer_skips_same_file_then_imports_changed_file(self):
        def unchanged():
            self.clock += 30

        def changed():
            self.clock += 30
            self.filename = "second.sqlite3.gz"

        refresh = self.start(steps=(unchanged, changed))
        self.assertTrue(self.stop.finished.wait(2))
        refresh.stop()
        self.assertEqual(len(self.store.imported), 2)
        self.assertEqual(len(self.logs), 3)
        self.assertIsNone(refresh.status()["skip_reason"])
        self.assertEqual(sum(url.endswith("manifest.json") for url in self.requests), 3)
        self.assertEqual(refresh.status()["file"], "second.sqlite3.gz")
        self.assertEqual(refresh.status()["last_fetch_at"], 10060)

    def test_offline_timer_reports_warning_and_recovers_next_interval(self):
        def recover():
            self.fail = False
            self.clock += 30

        refresh = self.start(fail=True, steps=(recover,))
        self.assertTrue(self.stop.finished.wait(2))
        refresh.stop()
        self.assertIn("Warning: Market snapshot: offline retry later", self.logs)
        self.assertIsNone(refresh.status()["error"])
        self.assertEqual(len(self.store.imported), 1)

    def test_shutdown_during_download_never_imports_into_the_closed_store(self):
        refresh = self.start(listener=True, stop_download=True)
        self.assertTrue(self.stop.finished.wait(2))
        refresh.stop()
        self.assertEqual(self.store.imported, [])
        self.assertEqual(self.logs, [])
        self.assertIsNone(refresh.status()["last_fetch_at"])

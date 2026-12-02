from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from edcr.eddn.store import EddnStore, SCHEMA_VERSION, migrate


# Frozen production v1 schema: do not derive migration fixtures from the current schema.
V1_SCHEMA = """
CREATE TABLE IF NOT EXISTS system (
    address INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    x REAL NOT NULL,
    y REAL NOT NULL,
    z REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS system_name ON system (name COLLATE NOCASE);
CREATE TABLE IF NOT EXISTS station (
    market_id INTEGER PRIMARY KEY,
    system_address INTEGER NOT NULL,
    system_name TEXT NOT NULL,
    name TEXT NOT NULL,
    type TEXT NOT NULL,
    dist_ls REAL,
    max_pad TEXT NOT NULL,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS station_services_seen (
    market_id INTEGER PRIMARY KEY,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS station_service (
    service TEXT NOT NULL,
    market_id INTEGER NOT NULL,
    PRIMARY KEY (service, market_id)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS market (
    market_id INTEGER PRIMARY KEY,
    system_name TEXT NOT NULL,
    station_name TEXT NOT NULL,
    is_carrier INTEGER NOT NULL,
    updated_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS market_updated_at ON market (updated_at);
CREATE TABLE IF NOT EXISTS price (
    market_id INTEGER NOT NULL,
    commodity TEXT NOT NULL,
    buy INTEGER NOT NULL,
    sell INTEGER NOT NULL,
    supply INTEGER NOT NULL,
    demand INTEGER NOT NULL,
    PRIMARY KEY (market_id, commodity)
) WITHOUT ROWID;
-- Only some commodity messages carry a carrier's access, so the last one seen is kept apart from the market row.
CREATE TABLE IF NOT EXISTS carrier_access (
    market_id INTEGER PRIMARY KEY,
    access TEXT NOT NULL,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS carrier_name (
    callsign TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    updated_at REAL NOT NULL
);
-- Where each carrier's signal was last seen, and when our own journal last listed every carrier in a system.
CREATE TABLE IF NOT EXISTS carrier_seen (
    callsign TEXT PRIMARY KEY,
    system_address INTEGER NOT NULL,
    seen_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS carrier_scan (
    system_address INTEGER PRIMARY KEY,
    scanned_at REAL NOT NULL
);
"""


class StoreMigrationTests(unittest.TestCase):
    def test_fresh_store_has_allegiance_without_backup(self):
        with closing(sqlite3.connect(":memory:")) as db:
            EddnStore(db, backup=lambda *_: self.fail("Fresh database needs no backup"))
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 2)
            for table in ("system", "station"):
                self.assertIn(
                    "allegiance",
                    [row[1] for row in db.execute(f"PRAGMA table_info({table})")],
                )

    def test_open_migrates_genuine_v1_and_unversioned_rows_with_backup(self):
        for version in (0, 1):
            with self.subTest(version=version), TemporaryDirectory() as tmp:
                path = Path(tmp) / "market.sqlite3"
                with closing(sqlite3.connect(path)) as db:
                    db.executescript(V1_SCHEMA)
                    db.execute(f"PRAGMA user_version={version}")
                    db.execute("INSERT INTO system VALUES (7, 'Sol', 1, 2, 3, 100)")
                    db.execute(
                        "INSERT INTO station VALUES (1, 7, 'Sol', 'Port', 'Ocellus', 50, 'L', 100)"
                    )
                    db.commit()
                with closing(EddnStore.open(path)) as store:
                    self.assertEqual(
                        (store.counts().systems, store.counts().stations), (1, 1)
                    )
                with closing(sqlite3.connect(path)) as db:
                    self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 2)
                    self.assertEqual(
                        db.execute("SELECT * FROM system").fetchall(),
                        [(7, "Sol", 1, 2, 3, 100, None)],
                    )
                    self.assertEqual(
                        db.execute("SELECT * FROM station").fetchall(),
                        [(1, 7, "Sol", "Port", "Ocellus", 50, "L", 100, None)],
                    )
                with closing(sqlite3.connect(str(path) + ".pre-v2")) as backup:
                    self.assertEqual(
                        backup.execute("PRAGMA user_version").fetchone()[0], version
                    )
                    self.assertEqual(
                        backup.execute("SELECT name FROM system").fetchall(), [("Sol",)]
                    )
                    self.assertNotIn(
                        "allegiance",
                        [
                            row[1]
                            for row in backup.execute("PRAGMA table_info(station)")
                        ],
                    )

    def test_steps_preserve_data_and_backup_contains_original_shape(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript(
                "CREATE TABLE data (value); INSERT INTO data VALUES (7); PRAGMA user_version=1;"
            )
            backups = []
            migrate(
                db,
                target=3,
                migrations={
                    1: lambda db: db.execute("ALTER TABLE data ADD COLUMN extra"),
                    2: lambda db: db.execute("UPDATE data SET extra=value+1"),
                },
                backup=lambda start, end: backups.append((start, end, db.serialize())),
            )
            self.assertEqual(db.execute("SELECT * FROM data").fetchall(), [(7, 8)])
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 3)
            self.assertEqual([(a, b) for a, b, _ in backups], [(1, 3)])
            with closing(sqlite3.connect(":memory:")) as original:
                original.deserialize(backups[0][2])
                self.assertEqual(
                    original.execute("SELECT * FROM data").fetchall(), [(7,)]
                )

    def test_failed_step_rolls_back_ddl_and_keeps_last_completed_version(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("PRAGMA user_version=1")

            def fail(db):
                db.execute("ALTER TABLE data ADD COLUMN lost")
                raise RuntimeError("broken step")

            with self.assertRaisesRegex(RuntimeError, "broken step"):
                migrate(
                    db,
                    target=3,
                    migrations={
                        1: lambda db: db.execute("CREATE TABLE data (value)"),
                        2: fail,
                    },
                    backup=lambda *_: None,
                )
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 2)
            self.assertEqual(
                [row[1] for row in db.execute("PRAGMA table_info(data)")], ["value"]
            )

    def test_newer_database_and_missing_ladder_fail_before_backup(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute(f"PRAGMA user_version={SCHEMA_VERSION + 1}")
            with self.assertRaisesRegex(ValueError, "newer than this code"):
                EddnStore(db, backup=lambda *_: self.fail("Must not back up"))
            with self.assertRaisesRegex(ValueError, "Missing market schema migration"):
                migrate(
                    db,
                    target=SCHEMA_VERSION + 2,
                    migrations={},
                    backup=lambda *_: self.fail("Must not back up"),
                )

    def test_backup_failure_leaves_database_at_original_version(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("PRAGMA user_version=1")

            def fail(*_):
                raise OSError("disk full")

            with self.assertRaisesRegex(OSError, "disk full"):
                migrate(
                    db,
                    target=2,
                    migrations={1: lambda db: db.execute("CREATE TABLE data (value)")},
                    backup=fail,
                )
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 1)
            self.assertEqual(
                db.execute("SELECT name FROM sqlite_master").fetchall(), []
            )

    def test_open_keeps_one_backup_with_pre_migration_data(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "market.sqlite3"
            with closing(sqlite3.connect(path)) as db:
                db.executescript(V1_SCHEMA + "PRAGMA user_version=1;")
            old = Path(str(path) + ".pre-v1")
            old.write_bytes(b"old backup")
            with (
                patch("edcr.eddn.store.SCHEMA_VERSION", 2),
                patch(
                    "edcr.eddn.store.MIGRATIONS",
                    {1: lambda db: db.execute("CREATE TABLE added (value)")},
                ),
            ):
                with closing(EddnStore.open(path)):
                    pass
            self.assertFalse(old.exists())
            with closing(sqlite3.connect(str(path) + ".pre-v2")) as backup:
                self.assertEqual(backup.execute("PRAGMA user_version").fetchone()[0], 1)
                self.assertIsNone(
                    backup.execute(
                        "SELECT name FROM sqlite_master WHERE name='added'"
                    ).fetchone()
                )

    def test_retry_after_partial_upgrade_preserves_original_backup(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "market.sqlite3"
            with closing(sqlite3.connect(path)) as db:
                db.executescript(V1_SCHEMA + "PRAGMA user_version=1;")

            def fail(db):
                raise RuntimeError("second step fails")

            with (
                patch("edcr.eddn.store.SCHEMA_VERSION", 3),
                patch(
                    "edcr.eddn.store.MIGRATIONS",
                    {
                        1: lambda db: db.execute("CREATE TABLE added (value)"),
                        2: fail,
                    },
                ),
            ):
                with self.assertRaisesRegex(RuntimeError, "second step fails"):
                    EddnStore.open(path)
            backup_path = Path(str(path) + ".pre-v3")
            original = backup_path.read_bytes()
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 2)
            with (
                patch("edcr.eddn.store.SCHEMA_VERSION", 3),
                patch(
                    "edcr.eddn.store.MIGRATIONS",
                    {
                        2: lambda db: db.execute("INSERT INTO added VALUES (42)"),
                    },
                ),
                closing(EddnStore.open(path)) as store,
            ):
                self.assertEqual(
                    store._db.execute("PRAGMA user_version").fetchone()[0], 3
                )
            self.assertEqual(backup_path.read_bytes(), original)
            with closing(sqlite3.connect(backup_path)) as db:
                self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 1)

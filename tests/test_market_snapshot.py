import gzip
import hashlib
import io
import json
import sqlite3
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

import edcr.market_snapshot as snapshot_module
from edcr.eddn.messages import CarrierSighting, CommodityPrice, MarketSnapshot
from edcr.eddn.store import SCHEMA_VERSION, EddnStore
from edcr.market_snapshot import (
    BadSnapshot,
    NewerSchema,
    import_file,
    write_export_file,
    write_snapshot,
)
from tests.test_eddn import memory_store
from tools.market_snapshot import main

NOW = datetime(2026, 11, 15, 13, 30, tzinfo=timezone(timedelta(hours=2)))


class MarketSnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Snapshot cases need a database file, not repeated disk schema creation.
        with closing(memory_store()) as store:
            cls.empty_database = store._db.serialize()

    def test_operator_snapshots_a_live_store_and_gets_a_matching_manifest(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            database = root / "market #1.sqlite3"
            with closing(EddnStore.open(database)) as store:
                store.save(
                    [
                        MarketSnapshot(
                            i,
                            "Sol",
                            f"Station {i}",
                            False,
                            NOW.timestamp() - i,
                            (CommodityPrice("gold", 10, 20, 30, 40),),
                            "",
                        )
                        for i in (1, 2)
                    ]
                    + [CarrierSighting("ABC-123", 1, NOW.timestamp(), True)]
                )
                manifest = write_snapshot(
                    database, root / "out", now=lambda: NOW, include_services=True
                )
                self.assertEqual(manifest["file"], "markets-20261115T1130Z.sqlite3.gz")
                artifact = root / "out" / manifest["file"]
                data = artifact.read_bytes()
                restored = root / "restored.sqlite3"
                restored.write_bytes(gzip.decompress(data))
                with closing(sqlite3.connect(restored)) as db:
                    self.assertEqual(
                        db.execute("SELECT COUNT(*) FROM market").fetchone()[0], 2
                    )
                    self.assertEqual(
                        db.execute("SELECT COUNT(*) FROM price").fetchone()[0], 2
                    )
                    self.assertEqual(
                        db.execute("PRAGMA user_version").fetchone()[0], SCHEMA_VERSION
                    )
                    self.assertEqual(
                        db.execute("SELECT COUNT(*) FROM carrier_scan").fetchone()[0], 1
                    )
                self.assertEqual(
                    manifest,
                    {
                        "file": artifact.name,
                        "created_at": "2026-11-15T11:30:00Z",
                        "newest_market_at": "2026-11-15T11:29:59Z",
                        "markets": 2,
                        "prices": 2,
                        "bytes": len(data),
                        "sha256": hashlib.sha256(data).hexdigest(),
                        "schema": SCHEMA_VERSION,
                    },
                )
                self.assertEqual(
                    json.loads((root / "out" / "manifest.json").read_text()), manifest
                )
                self.assertEqual(
                    sorted(p.name for p in (root / "out").iterdir()),
                    sorted([artifact.name, "manifest.json"]),
                )

    def test_empty_store_and_cli_write_produce_a_manifest(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            database = root / "markets.sqlite3"
            database.write_bytes(self.empty_database)
            manifest = write_snapshot(
                database, root / "out", now=lambda: NOW, include_services=True
            )
            self.assertEqual(
                (manifest["markets"], manifest["prices"], manifest["newest_market_at"]),
                (0, 0, None),
            )
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                result = main(["write", str(database), str(root / "cli")])
            self.assertEqual(result, 0)
            self.assertEqual(
                json.loads(stdout.getvalue()),
                json.loads((root / "cli" / "manifest.json").read_text()),
            )
            self.assertIn("0 markets, 0 prices,", stderr.getvalue())

    def test_cli_write_retains_requested_snapshots_and_unrelated_files(self) -> None:
        for keep in (None, 1, 2, 5):
            with self.subTest(keep=keep), TemporaryDirectory() as tmp:
                root = Path(tmp)
                database = root / "markets.sqlite3"
                database.write_bytes(self.empty_database)
                out = root / "out"
                out.mkdir()
                old_names = [
                    f"markets-20000101T0{hour}00Z.sqlite3.gz" for hour in range(3)
                ]
                for name in old_names:
                    (out / name).write_bytes(b"old")
                (out / "notes.txt").write_text("keep me", encoding="utf-8")
                args = ["write", str(database), str(out)]
                if keep is not None:
                    args.extend(["--keep", str(keep)])
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    self.assertEqual(main(args), 0)
                manifest = json.loads((out / "manifest.json").read_text())
                expected = sorted(old_names + [manifest["file"]])
                if keep is not None:
                    expected = expected[-keep:]
                self.assertEqual(
                    sorted(p.name for p in out.glob("markets-*.sqlite3.gz")), expected
                )
                artifact = (out / manifest["file"]).read_bytes()
                self.assertEqual(
                    hashlib.sha256(artifact).hexdigest(), manifest["sha256"]
                )
                self.assertEqual((out / "notes.txt").read_text(), "keep me")

    def test_cli_write_rejects_invalid_retention_before_writing(self) -> None:
        for keep in ("0", "-1", "bad", "1.5"):
            with self.subTest(keep=keep), TemporaryDirectory() as tmp:
                out = Path(tmp) / "out"
                stderr = io.StringIO()
                with redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                    main(
                        [
                            "write",
                            str(Path(tmp) / "missing.sqlite3"),
                            str(out),
                            "--keep",
                            keep,
                        ]
                    )
                self.assertEqual(error.exception.code, 2)
                self.assertIn("must be a positive integer", stderr.getvalue())
                self.assertFalse(out.exists())

    def test_failed_write_keeps_existing_manifest_and_snapshots(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            old = root / "markets-20000101T0000Z.sqlite3.gz"
            old.write_bytes(b"old")
            pointer = root / "manifest.json"
            pointer.write_text(json.dumps({"file": old.name}), encoding="utf-8")
            with redirect_stderr(io.StringIO()):
                result = main(
                    ["write", str(root / "missing.sqlite3"), str(root), "--keep", "1"]
                )
            self.assertEqual(result, 1)
            self.assertEqual(old.read_bytes(), b"old")
            self.assertEqual(json.loads(pointer.read_text()), {"file": old.name})

    def test_incompatible_database_is_refused_without_publishing(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            database = root / "markets.sqlite3"
            database.write_bytes(self.empty_database)
            with closing(sqlite3.connect(database)) as db:
                db.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
            # Opening a future database must not relabel it as the current schema.
            with self.assertRaisesRegex(ValueError, "newer than this code"):
                EddnStore.open(database).close()
            with self.assertRaisesRegex(ValueError, "Unsupported market schema"):
                write_snapshot(
                    database, root / "out", now=lambda: NOW, include_services=True
                )
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                self.assertEqual(main(["write", str(database), str(root / "out")]), 1)
            self.assertIn("Unsupported market schema", stderr.getvalue())
            self.assertEqual(list((root / "out").iterdir()), [])

    def test_legacy_unstamped_store_is_copied_without_changing_source(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            database = root / "markets.sqlite3"
            database.write_bytes(self.empty_database)
            with closing(sqlite3.connect(database)) as db:
                db.execute("ALTER TABLE system DROP COLUMN allegiance")
                db.execute("ALTER TABLE station DROP COLUMN allegiance")
                db.execute("PRAGMA user_version = 0")
                db.execute("INSERT INTO system VALUES (7, 'Sol', 1, 2, 3, 950)")
                db.execute(
                    "INSERT INTO station VALUES (1, 7, 'Sol', 'Port', 'Ocellus', 50, 'L', 950)"
                )
                db.commit()
            original = database.read_bytes()
            manifest = write_snapshot(
                database, root / "out", now=lambda: NOW, include_services=True
            )
            self.assertEqual(manifest["schema"], SCHEMA_VERSION)
            self.assertEqual(database.read_bytes(), original)
            with closing(memory_store()) as target:
                result = import_file(
                    root / "out" / manifest["file"],
                    target,
                    backup=lambda: root / "backup",
                    now=lambda: 1000,
                    max_age_s=100,
                )
                self.assertEqual(
                    (result.counts.systems, result.counts.stations), (1, 1)
                )
                self.assertEqual(
                    target._db.execute(
                        "SELECT name, allegiance FROM system"
                    ).fetchall(),
                    [("Sol", None)],
                )
                self.assertEqual(
                    target._db.execute(
                        "SELECT name, allegiance FROM station"
                    ).fetchall(),
                    [("Port", None)],
                )
            with closing(sqlite3.connect(database)) as db:
                self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 0)
            copy = root / "copy.sqlite3"
            copy.write_bytes(
                gzip.decompress((root / "out" / manifest["file"]).read_bytes())
            )
            with closing(sqlite3.connect(copy)) as db:
                self.assertEqual(
                    db.execute("PRAGMA user_version").fetchone()[0], SCHEMA_VERSION
                )
            EddnStore.open(database).close()
            with closing(sqlite3.connect(database)) as db:
                self.assertEqual(
                    db.execute("PRAGMA user_version").fetchone()[0], SCHEMA_VERSION
                )

    def test_export_services_are_optional_and_source_keeps_them(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            database = root / "source.sqlite3"
            database.write_bytes(self.empty_database)
            with closing(sqlite3.connect(database)) as db:
                db.execute("INSERT INTO station_services_seen VALUES (1, 100)")
                db.execute(
                    "INSERT INTO station_service (market_id, service) VALUES (1, 'service-marker-not-for-export')"
                )
                db.commit()
            for include in (True, False):
                with self.subTest(include=include):
                    artifact = write_export_file(
                        database,
                        root / str(include),
                        now=lambda: NOW,
                        include_services=include,
                    )
                    restored = root / "restored.sqlite3"
                    raw = gzip.decompress(artifact.read_bytes())
                    self.assertEqual(b"service-marker-not-for-export" in raw, include)
                    restored.write_bytes(raw)
                    with closing(sqlite3.connect(restored)) as db:
                        tables = {
                            row[0]
                            for row in db.execute(
                                "SELECT name FROM sqlite_master WHERE type='table'"
                            )
                        }
                        self.assertEqual("station_services_seen" in tables, include)
                        self.assertEqual("station_service" in tables, include)
                        self.assertIn("market", tables)
                        if include:
                            self.assertEqual(
                                db.execute(
                                    "SELECT service FROM station_service"
                                ).fetchall(),
                                [("service-marker-not-for-export",)],
                            )
            with closing(sqlite3.connect(database)) as db:
                self.assertEqual(
                    db.execute("SELECT service FROM station_service").fetchall(),
                    [("service-marker-not-for-export",)],
                )
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(
                    main(["write", str(database), str(root / "cli"), "--no-services"]),
                    0,
                )
            manifest = json.loads((root / "cli" / "manifest.json").read_text())
            restored.write_bytes(
                gzip.decompress((root / "cli" / manifest["file"]).read_bytes())
            )
            with closing(sqlite3.connect(restored)) as db:
                self.assertEqual(
                    db.execute(
                        "SELECT name FROM sqlite_master WHERE name='station_service'"
                    ).fetchall(),
                    [],
                )

    def test_import_v1_snapshot_upgrades_before_validation_and_preserves_rows(self):
        self.check_allegiance_snapshot_import(version=1)

    def test_import_v2_snapshot_keeps_allegiance_and_schema_version(self):
        self.check_allegiance_snapshot_import(version=2)

    def check_allegiance_snapshot_import(self, *, version):
        from tests.test_eddn_store_migrations import V1_SCHEMA

        with TemporaryDirectory() as tmp, closing(memory_store()) as target:
            root = Path(tmp)
            source = root / "source.db"
            with closing(sqlite3.connect(source)) as db:
                db.executescript(V1_SCHEMA)
                db.execute(f"PRAGMA user_version={version}")
                db.execute("INSERT INTO system VALUES (7, 'Sol', 1, 2, 3, 950)")
                db.execute(
                    "INSERT INTO station VALUES (1, 7, 'Sol', 'Port', 'Ocellus', 50, 'L', 950)"
                )
                if version == 2:
                    db.execute("ALTER TABLE system ADD COLUMN allegiance TEXT")
                    db.execute("ALTER TABLE station ADD COLUMN allegiance TEXT")
                    db.execute("UPDATE system SET allegiance='Federation'")
                    db.execute("UPDATE station SET allegiance='Independent'")
                db.commit()
            original = source.read_bytes()
            artifact = root / "snapshot.gz"
            artifact.write_bytes(gzip.compress(original))
            result = import_file(
                artifact,
                target,
                backup=lambda: root / "backup",
                now=lambda: 1000,
                max_age_s=100,
            )
            self.assertEqual(
                (result.counts.systems, result.counts.stations, result.schema),
                (1, 1, version),
            )
            self.assertEqual(target._db.execute("PRAGMA user_version").fetchone(), (2,))
            self.assertEqual(
                target._db.execute("SELECT name, allegiance FROM system").fetchall(),
                [("Sol", "Federation" if version == 2 else None)],
            )
            self.assertEqual(
                target._db.execute("SELECT name, allegiance FROM station").fetchall(),
                [("Port", "Independent" if version == 2 else None)],
            )
            self.assertEqual(source.read_bytes(), original)

    def test_import_merges_newest_markets_keeps_backup_and_reports_age_floor(
        self,
    ) -> None:
        with (
            TemporaryDirectory() as tmp,
            closing(memory_store()) as source,
            closing(memory_store()) as target,
        ):
            root = Path(tmp)

            def market(identifier, timestamp, price):
                return MarketSnapshot(
                    identifier,
                    "Sol",
                    f"Station {identifier}",
                    False,
                    timestamp,
                    (CommodityPrice("gold", price, 20, 30, 40),),
                    "",
                )

            source.save([market(1, 950, 10), market(2, 899, 20), market(3, 900, 30)])
            target.save([market(1, 990, 40)])
            database = root / "source.sqlite3"
            database.write_bytes(source._db.serialize())
            backup_path = root / "before.sqlite3"

            def backup():
                backup_path.write_bytes(target._db.serialize())
                return backup_path

            artifact = write_export_file(
                database, root / "export", now=lambda: NOW, include_services=False
            )
            original = artifact.read_bytes()
            times = iter([1000.0, 1000.25])
            result = import_file(
                artifact, target, backup=backup, now=lambda: next(times), max_age_s=100
            )
            self.assertEqual(
                (result.counts.markets, result.counts.prices, result.counts.services),
                (1, 1, 0),
            )
            self.assertEqual(
                (result.schema, result.backup, result.duration_s, result.skipped_old),
                (SCHEMA_VERSION, backup_path, 0.25, 1),
            )
            self.assertEqual(
                target._db.execute(
                    "SELECT market_id, buy FROM price ORDER BY market_id"
                ).fetchall(),
                [(1, 40), (3, 30)],
            )
            with closing(sqlite3.connect(backup_path)) as db:
                self.assertEqual(
                    db.execute("SELECT market_id FROM market").fetchall(), [(1,)]
                )
            self.assertEqual(artifact.read_bytes(), original)

    def test_bad_uploads_are_rejected_before_backup_or_merge(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            database = root / "source.sqlite3"
            database.write_bytes(self.empty_database)
            versions = {}
            for version in (0, -1, SCHEMA_VERSION + 1):
                with closing(sqlite3.connect(database)) as db:
                    db.execute(f"PRAGMA user_version = {version}")
                versions[version] = gzip.compress(database.read_bytes())
            cases = [
                (b"not gzip", BadSnapshot),
                (gzip.compress(b"not sqlite"), BadSnapshot),
                (gzip.compress(self.empty_database)[:-8], BadSnapshot),
                (versions[0], BadSnapshot),
                (versions[-1], BadSnapshot),
                (versions[SCHEMA_VERSION + 1], NewerSchema),
            ]

            def unexpected_backup():
                self.fail("Invalid input must not back up the live store")

            with closing(memory_store()) as target:
                for data, error in cases:
                    with self.subTest(error=error, size=len(data)):
                        artifact = root / "upload.gz"
                        artifact.write_bytes(data)
                        with self.assertRaises(error):
                            import_file(
                                artifact,
                                target,
                                backup=unexpected_backup,
                                now=lambda: 1000,
                                max_age_s=100,
                            )
                        self.assertEqual(
                            target._db.execute(
                                "SELECT COUNT(*) FROM market"
                            ).fetchone(),
                            (0,),
                        )

    def test_backup_failure_leaves_target_untouched(self) -> None:
        with TemporaryDirectory() as tmp, closing(memory_store()) as target:
            root = Path(tmp)
            artifact = root / "upload.gz"
            artifact.write_bytes(gzip.compress(self.empty_database))
            target.save([MarketSnapshot(1, "Sol", "Station", False, 990, (), "")])

            def failed_backup():
                raise OSError("disk full")

            with self.assertRaisesRegex(OSError, "disk full"):
                import_file(
                    artifact,
                    target,
                    backup=failed_backup,
                    now=lambda: 1000,
                    max_age_s=100,
                )
            self.assertEqual(
                target._db.execute("SELECT market_id FROM market").fetchall(), [(1,)]
            )

    def test_sqlite_integrity_failure_is_rejected_before_backup(self) -> None:
        with TemporaryDirectory() as tmp, closing(memory_store()) as target:
            root = Path(tmp)
            database = root / "broken.sqlite3"
            database.write_bytes(self.empty_database)
            with closing(sqlite3.connect(database)) as db:
                db.execute("CREATE TABLE broken (value INTEGER CHECK(value > 0))")
                db.execute("PRAGMA ignore_check_constraints = ON")
                db.execute("INSERT INTO broken VALUES (-1)")
                db.commit()
            artifact = root / "broken.gz"
            artifact.write_bytes(gzip.compress(database.read_bytes()))

            def unexpected_backup():
                self.fail("Failed integrity check must not back up the live store")

            with self.assertRaisesRegex(BadSnapshot, "integrity check"):
                import_file(
                    artifact,
                    target,
                    backup=unexpected_backup,
                    now=lambda: 1000,
                    max_age_s=100,
                )

    def test_invalid_tables_and_columns_are_rejected_before_backup(self) -> None:
        changes = [
            "DROP TABLE price",
            "ALTER TABLE market RENAME COLUMN updated_at TO wrong_name",
            "ALTER TABLE carrier_seen ADD COLUMN extra TEXT",
            "DROP TABLE station_service",
            "DROP TABLE station_services_seen",
            "ALTER TABLE station_service RENAME COLUMN service TO wrong_name",
            "DROP TABLE system; CREATE VIEW system AS SELECT 1 AS address",
        ]
        with TemporaryDirectory() as tmp, closing(memory_store()) as target:
            root = Path(tmp)
            backup_path = root / "backup.sqlite3"
            backup_path.write_bytes(b"previous backup")

            def unexpected_backup():
                self.fail("Invalid tables must not replace the previous backup")

            for change in changes:
                with self.subTest(change=change):
                    database = root / "broken.sqlite3"
                    database.write_bytes(self.empty_database)
                    with closing(sqlite3.connect(database)) as db:
                        db.executescript(change)
                    artifact = root / "broken.gz"
                    artifact.write_bytes(gzip.compress(database.read_bytes()))
                    with self.assertRaises(BadSnapshot):
                        import_file(
                            artifact,
                            target,
                            backup=unexpected_backup,
                            now=lambda: 1000,
                            max_age_s=100,
                        )
                    self.assertEqual(backup_path.read_bytes(), b"previous backup")

    def test_live_store_errors_propagate_unchanged_after_backup(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            artifact = root / "upload.gz"
            artifact.write_bytes(gzip.compress(self.empty_database))
            backup_path = root / "backup.sqlite3"

            def backup():
                backup_path.write_bytes(b"backup")
                return backup_path

            for message in ("database is locked", "database or disk is full"):
                with self.subTest(message=message):
                    failure = sqlite3.OperationalError(message)
                    paths = []

                    class UnavailableStore:
                        def import_database(self, path, *, min_updated_at):
                            paths.append(path)
                            raise failure

                    with self.assertRaises(sqlite3.OperationalError) as caught:
                        import_file(
                            artifact,
                            UnavailableStore(),
                            backup=backup,
                            now=lambda: 1000,
                            max_age_s=100,
                        )
                    self.assertIs(caught.exception, failure)
                    self.assertEqual(backup_path.read_bytes(), b"backup")
                    self.assertFalse(paths[0].exists())

    def test_uncompressed_size_limit_accepts_boundary_and_rejects_one_byte_over(
        self,
    ) -> None:
        previous_limit = snapshot_module.MAX_UNCOMPRESSED_BYTES
        self.addCleanup(
            setattr, snapshot_module, "MAX_UNCOMPRESSED_BYTES", previous_limit
        )
        self.assertEqual(previous_limit, 4 * 1024**3)
        with TemporaryDirectory() as tmp, closing(memory_store()) as target:
            root = Path(tmp)
            artifact = root / "upload.gz"
            artifact.write_bytes(gzip.compress(self.empty_database))
            snapshot_module.MAX_UNCOMPRESSED_BYTES = len(self.empty_database)
            result = import_file(
                artifact,
                target,
                backup=lambda: root / "backup",
                now=lambda: 1000,
                max_age_s=100,
            )
            self.assertEqual(result.counts.markets, 0)
            snapshot_module.MAX_UNCOMPRESSED_BYTES -= 1

            def unexpected_backup():
                self.fail("Oversized uploads must not back up the store")

            with self.assertRaisesRegex(BadSnapshot, "uncompressed limit"):
                import_file(
                    artifact,
                    target,
                    backup=unexpected_backup,
                    now=lambda: 1000,
                    max_age_s=100,
                )

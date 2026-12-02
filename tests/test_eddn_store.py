"""Services have their own freshness clock across live updates and snapshots."""

from contextlib import closing
from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from edcr.ardent import ArdentLookup
from edcr.eddn.messages import StationInfo, StationTypeSeen, parse_eddn_message
from edcr.eddn.store import EddnStore
from tests.test_eddn import commodity_envelope, docked_envelope


class StationServicesStoreTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.store = EddnStore(self.db, backup=lambda start, target: None)
        self.addCleanup(self.store.close)
        self.station = StationInfo(
            1, 7, "Sol", "Port", "Ocellus", 50, "L", 100, ("dock", "shipyard")
        )

    def services(self, market_id=1):
        return self.db.execute(
            "SELECT service FROM station_service WHERE market_id=? ORDER BY service",
            (market_id,),
        ).fetchall()

    def test_listener_open_restores_missing_service_tables(self):
        self.db.executescript(
            "DROP TABLE station_service; DROP TABLE station_services_seen;"
        )
        EddnStore(self.db, backup=lambda start, target: None)
        self.assertEqual(self.db.execute("PRAGMA user_version").fetchone(), (2,))
        for event in ("Docked", "Location"):
            self.store.save(
                parse_eddn_message(
                    docked_envelope(
                        event=event,
                        Docked=True,
                        MarketID=1,
                        StationServices=["techBroker", "Dock", "dock"],
                    )
                )
            )
            self.assertEqual(self.services(), [("dock",), ("techbroker",)])

    def test_newest_services_replace_the_whole_list_and_empty_clears_it(self):
        self.store.apply(self.station)
        self.assertFalse(
            self.store.apply(
                replace(self.station, timestamp=99, services=("outfitting",))
            )
        )
        self.assertEqual(self.services(), [("dock",), ("shipyard",)])
        self.assertTrue(
            self.store.apply(
                replace(self.station, timestamp=101, services=("Dock", "dock"))
            )
        )
        self.assertEqual(self.services(), [("dock",)])
        self.store.apply(replace(self.station, timestamp=101, services=()))
        self.assertEqual(self.services(), [])
        self.assertEqual(
            self.db.execute("SELECT updated_at FROM station_services_seen").fetchone(),
            (101,),
        )

    def test_ardent_and_station_type_updates_preserve_services_and_their_clock(self):
        self.store.apply(self.station)
        rows = [
            {
                "marketId": 1,
                "systemAddress": 7,
                "systemName": "Sol",
                "stationName": "Port",
                "stationType": "Coriolis",
                "updatedAt": "2026-11-27T00:00:00Z",
            }
        ]
        lookup = ArdentLookup(
            lambda url, timeout: rows,
            now=lambda: 0,
            save=self.store.save,
            log=lambda message: None,
        )
        self.assertEqual(lookup(1, "Port", "Sol").station_type, "Coriolis")
        self.assertEqual(self.services(), [("dock",), ("shipyard",)])
        self.assertTrue(
            self.store.apply(
                replace(self.station, timestamp=101, services=("outfitting",))
            )
        )
        self.assertEqual(self.services(), [("outfitting",)])
        self.assertEqual(
            self.db.execute("SELECT type FROM station").fetchone(), ("Coriolis",)
        )
        self.store.apply(StationTypeSeen(1, "Sol", "Port", "Outpost", 2_000_000_000))
        self.assertEqual(self.services(), [("outfitting",)])
        self.assertEqual(
            self.db.execute("SELECT updated_at FROM station_services_seen").fetchone(),
            (101,),
        )

    def test_missing_list_and_market_pruning_leave_services_intact(self):
        self.store.apply(self.station)
        self.store.apply(replace(self.station, timestamp=101, services=None))
        self.store.prune(older_than=200)
        self.assertEqual(self.services(), [("dock",), ("shipyard",)])
        self.assertEqual(
            self.db.execute("SELECT updated_at FROM station_services_seen").fetchone(),
            (100,),
        )

    def test_v1_snapshot_without_service_tables_still_imports(self):
        self.store.apply(self.station)
        with (
            TemporaryDirectory() as directory,
            closing(sqlite3.connect(":memory:")) as source,
        ):
            snapshot = EddnStore(source, backup=lambda start, target: None)
            snapshot.save(
                [replace(self.station, timestamp=200, type="Coriolis", services=None)]
            )
            source.executescript(
                "DROP TABLE station_service; DROP TABLE station_services_seen;"
            )
            path = Path(directory) / "old.sqlite3"
            path.write_bytes(source.serialize())
            result = self.store.import_database(path, min_updated_at=0)
        self.assertEqual((result.stations, result.services), (1, 0))
        self.assertEqual(self.services(), [("dock",), ("shipyard",)])

    def test_snapshot_merges_only_newer_service_lists_including_empty_and_new_stations(
        self,
    ):
        self.store.save([replace(self.station, market_id=mid) for mid in range(1, 5)])
        # Station metadata is newer than service data; it must not block services import.
        self.store.apply(replace(self.station, timestamp=300, services=None))
        with (
            TemporaryDirectory() as directory,
            closing(sqlite3.connect(":memory:")) as source,
        ):
            snapshot = EddnStore(source, backup=lambda start, target: None)
            snapshot.save(
                [
                    replace(self.station, timestamp=101, services=("repair",)),
                    replace(
                        self.station, market_id=2, timestamp=99, services=("repair",)
                    ),
                    replace(
                        self.station, market_id=3, timestamp=100, services=("repair",)
                    ),
                    replace(self.station, market_id=4, timestamp=101, services=()),
                    replace(
                        self.station, market_id=5, timestamp=50, services=("refuel",)
                    ),
                ]
            )
            path = Path(directory) / "new.sqlite3"
            path.write_bytes(source.serialize())
            result = self.store.import_database(path, min_updated_at=1000)
            self.assertEqual(result.services, 3)
            self.assertEqual(
                self.store.import_database(path, min_updated_at=1000).services, 0
            )
        self.assertEqual(self.services(), [("repair",)])
        self.assertEqual(self.services(2), [("dock",), ("shipyard",)])
        self.assertEqual(self.services(3), [("dock",), ("shipyard",)])
        self.assertEqual(self.services(4), [])
        self.assertEqual(self.services(5), [("refuel",)])
        self.assertEqual(
            self.db.execute(
                "SELECT updated_at FROM station WHERE market_id=1"
            ).fetchone(),
            (300,),
        )

    def test_broken_services_snapshot_rolls_back_other_imported_facts(self):
        self.store.apply(self.station)
        with (
            TemporaryDirectory() as directory,
            closing(sqlite3.connect(":memory:")) as source,
        ):
            snapshot = EddnStore(source, backup=lambda start, target: None)
            snapshot.save([replace(self.station, timestamp=200, type="Coriolis")])
            source.execute("DROP TABLE station_service")
            source.commit()
            path = Path(directory) / "broken.sqlite3"
            path.write_bytes(source.serialize())
            with self.assertRaises(sqlite3.OperationalError):
                self.store.import_database(path, min_updated_at=0)
            self.assertEqual(
                self.db.execute("SELECT type FROM station").fetchone(), ("Ocellus",)
            )
            self.assertEqual(self.services(), [("dock",), ("shipyard",)])


class StoreBackupTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "market's backup.sqlite3"
        self.db = sqlite3.connect(":memory:")
        self.store = EddnStore(self.db, backup=lambda start, target: None)
        self.addCleanup(self.store.close)
        self.updates = parse_eddn_message(
            docked_envelope(StationServices=["dock", "repair"])
        )
        self.updates += parse_eddn_message(commodity_envelope())
        for update in self.updates:
            self.store.apply(update)

    def test_backup_contains_pending_rows_and_schema_in_a_valid_sqlite_file(self):
        self.assertEqual(self.store.backup_to(self.path), self.path)
        with closing(sqlite3.connect(self.path)) as backup:
            self.assertEqual(backup.execute("PRAGMA quick_check").fetchall(), [("ok",)])
            self.assertEqual(
                backup.execute("PRAGMA user_version").fetchone(),
                self.db.execute("PRAGMA user_version").fetchone(),
            )
            tables = self.db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
            for (table,) in tables:
                with self.subTest(table=table):
                    self.assertEqual(
                        backup.execute(f'SELECT * FROM "{table}"').fetchall(),
                        self.db.execute(f'SELECT * FROM "{table}"').fetchall(),
                    )
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_second_backup_replaces_the_previous_snapshot(self):
        self.store.backup_to(self.path)
        for update in parse_eddn_message(commodity_envelope(market_id=42)):
            self.store.apply(update)
        self.store.backup_to(self.path)
        with closing(sqlite3.connect(self.path)) as backup:
            self.assertEqual(
                backup.execute("SELECT COUNT(*) FROM market").fetchone(), (2,)
            )
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_failed_vacuum_keeps_old_backup_and_removes_temporary_file(self):
        self.store.backup_to(self.path)
        previous = self.path.read_bytes()
        # SQLite denies VACUUM's internal ATTACH, exercising an actual database failure.
        self.db.set_authorizer(lambda *args: sqlite3.SQLITE_DENY)
        try:
            with self.assertRaises(sqlite3.DatabaseError):
                self.store.backup_to(self.path)
        finally:
            self.db.set_authorizer(None)
        self.assertEqual(self.path.read_bytes(), previous)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])


class AllegianceStoreTests(unittest.TestCase):
    def test_newer_facts_replace_allegiance_but_unknown_and_older_facts_preserve_it(
        self,
    ):
        with closing(sqlite3.connect(":memory:")) as db:
            store = EddnStore(db, backup=lambda *_: self.fail("Fresh database"))
            for minute, fields, expected in (
                (0, {}, (None, None)),
                (
                    1,
                    {
                        "SystemAllegiance": "Federation",
                        "StationAllegiance": "Independent",
                    },
                    ("Federation", "Independent"),
                ),
                (2, {}, ("Federation", "Independent")),
                (
                    3,
                    {"SystemAllegiance": "", "StationAllegiance": ""},
                    ("Federation", "Independent"),
                ),
                (
                    1,
                    {"SystemAllegiance": "Alliance", "StationAllegiance": "Alliance"},
                    ("Federation", "Independent"),
                ),
                (
                    4,
                    {"SystemAllegiance": "Empire", "StationAllegiance": "Empire"},
                    ("Empire", "Empire"),
                ),
            ):
                with self.subTest(minute=minute, fields=fields):
                    store.save(
                        parse_eddn_message(
                            docked_envelope(
                                timestamp=f"2026-11-10T14:0{minute}:00Z", **fields
                            )
                        )
                    )
                    self.assertEqual(
                        (
                            db.execute("SELECT allegiance FROM system").fetchone()[0],
                            db.execute("SELECT allegiance FROM station").fetchone()[0],
                        ),
                        expected,
                    )

    def test_snapshot_imports_between_new_and_migrated_stores_preserve_allegiance(self):
        from tests.test_eddn_store_migrations import V1_SCHEMA

        for migrated_source in (False, True):
            with (
                self.subTest(migrated_source=migrated_source),
                TemporaryDirectory() as tmp,
            ):
                source_path, target_path = (
                    Path(tmp) / name for name in ("source.db", "target.db")
                )
                with closing(
                    sqlite3.connect(source_path if migrated_source else target_path)
                ) as legacy:
                    legacy.executescript(V1_SCHEMA + "PRAGMA user_version=1;")
                with (
                    closing(EddnStore.open(source_path)) as source,
                    closing(EddnStore.open(target_path)) as target,
                ):
                    for minute, fields, expected in (
                        (
                            0,
                            {
                                "SystemAllegiance": "Federation",
                                "StationAllegiance": "Independent",
                            },
                            ("Federation", "Independent"),
                        ),
                        (1, {}, ("Federation", "Independent")),
                        (
                            2,
                            {
                                "SystemAllegiance": "Empire",
                                "StationAllegiance": "Alliance",
                            },
                            ("Empire", "Alliance"),
                        ),
                    ):
                        source.save(
                            parse_eddn_message(
                                docked_envelope(
                                    timestamp=f"2026-11-10T14:0{minute}:00Z", **fields
                                )
                            )
                        )
                        # A snapshot with unknown allegiance must preserve the target's known facts.
                        if minute == 1:
                            with closing(sqlite3.connect(source_path)) as db:
                                db.execute("UPDATE system SET allegiance=NULL")
                                db.execute("UPDATE station SET allegiance=NULL")
                                db.commit()
                        target.import_database(source_path, min_updated_at=0)
                        with closing(sqlite3.connect(target_path)) as db:
                            self.assertEqual(
                                (
                                    db.execute(
                                        "SELECT allegiance FROM system"
                                    ).fetchone()[0],
                                    db.execute(
                                        "SELECT allegiance FROM station"
                                    ).fetchone()[0],
                                ),
                                expected,
                            )

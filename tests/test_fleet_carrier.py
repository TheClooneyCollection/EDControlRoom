from __future__ import annotations

from dataclasses import replace
import json
import sqlite3
import unittest

from edcr.fleet_carrier import (
    CarrierFuel,
    CarrierPosition,
    PendingJump,
    carrier_positions,
    estimate_tritium,
    jump_target,
    read_carrier_positions,
    read_system_coords,
)
from edcr.journal_store import JournalLine, JournalStore

CARRIER = 3705353216


def line(timestamp: str, event: str, **fields: object) -> str:
    return json.dumps({"timestamp": timestamp, "event": event, **fields})


def stats(timestamp: str, access: str = "all") -> str:
    return line(
        timestamp,
        "CarrierStats",
        CarrierID=CARRIER,
        CarrierType="FleetCarrier",
        Callsign="N1L-LHM",
        Name="MR.CLOONEY'S FC",
        DockingAccess=access,
    )


def location(timestamp: str, system: str, address: int, body_id: int) -> str:
    return line(
        timestamp,
        "CarrierLocation",
        CarrierID=CARRIER,
        CarrierType="FleetCarrier",
        StarSystem=system,
        SystemAddress=address,
        BodyID=body_id,
    )


def jump_request(
    timestamp: str, system: str, address: int, body: str, body_id: int, departs: str
) -> str:
    return line(
        timestamp,
        "CarrierJumpRequest",
        CarrierID=CARRIER,
        CarrierType="FleetCarrier",
        SystemName=system,
        Body=body,
        SystemAddress=address,
        BodyID=body_id,
        DepartureTime=departs,
    )


def epoch(timestamp: str) -> float:
    from datetime import datetime

    return datetime.fromisoformat(timestamp.replace("Z", "+00:00")).timestamp()


class FleetCarrierPositionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.store = JournalStore(self.db)

    def journal(self, node: str, file: str, *lines: str) -> None:
        self.store.add(
            node,
            file,
            [JournalLine(number, text) for number, text in enumerate(lines, 1)],
        )

    def test_a_jump_seen_from_two_nodes_puts_the_carrier_on_the_requested_body(
        self,
    ) -> None:
        self.journal(
            "mac",
            "Journal.1.log",
            stats("2026-11-27T16:30:00Z", access="friends"),
            location("2026-11-27T23:15:10Z", "HIP 105202", 1968965667187, 1),
        )
        # Another node opens docking to everyone, asks for a jump, and sees the carrier arrive.
        self.journal(
            "forge",
            "Journal.2.log",
            line(
                "2026-11-28T19:00:00Z",
                "CarrierDockingPermission",
                CarrierID=CARRIER,
                DockingAccess="all",
            ),
            jump_request(
                "2026-11-28T19:40:08Z",
                "Col 285 Sector AR-M d7-70",
                2415625505155,
                "Col 285 Sector AR-M d7-70 A 1",
                4,
                "2026-11-28T19:56:10Z",
            ),
            location(
                "2026-11-28T19:56:11Z", "Col 285 Sector AR-M d7-70", 2415625505155, 4
            ),
            # A carrier we only visited never shows up.
            location("2026-11-28T20:00:00Z", "Elsewhere", 1, 0).replace(
                str(CARRIER), "42"
            ),
        )

        self.assertEqual(
            read_carrier_positions(self.db),
            [
                CarrierPosition(
                    carrier_id=CARRIER,
                    carrier_type="FleetCarrier",
                    callsign="N1L-LHM",
                    name="MR.CLOONEY'S FC",
                    docking_access="all",
                    system="Col 285 Sector AR-M d7-70",
                    body="Col 285 Sector AR-M d7-70 A 1",
                    located_at=epoch("2026-11-28T19:56:11Z"),
                    pending_jump=None,
                )
            ],
        )

    def test_a_jump_not_seen_arriving_stays_pending_until_cancelled(self) -> None:
        self.journal(
            "forge",
            "Journal.1.log",
            stats("2026-11-28T19:00:00Z"),
            location("2026-11-28T19:01:00Z", "HIP 105202", 1968965667187, 1),
            jump_request(
                "2026-11-28T19:40:08Z",
                "Sol",
                10477373803,
                "Sol",
                0,
                "2026-11-28T19:56:10Z",
            ),
        )
        [pending] = read_carrier_positions(self.db)
        self.journal(
            "forge",
            "Journal.2.log",
            line("2026-11-28T19:45:00Z", "CarrierJumpCancelled", CarrierID=CARRIER),
        )
        [cancelled] = read_carrier_positions(self.db)

        self.assertEqual((pending.system, pending.body), ("HIP 105202", None))
        self.assertEqual(
            pending.pending_jump,
            PendingJump(
                system="Sol", body="Sol", departs_at=epoch("2026-11-28T19:56:10Z")
            ),
        )
        self.assertIsNone(cancelled.pending_jump)

    def test_no_carrier_events_means_no_carriers(self) -> None:
        self.journal(
            "forge",
            "Journal.1.log",
            line("2026-11-28T19:00:00Z", "Docked", StationName="Galileo"),
        )
        self.assertEqual(read_carrier_positions(self.db), [])


class CarrierManagementTests(unittest.TestCase):
    def carrier(self, **changes: object) -> CarrierPosition:
        base = CarrierPosition(
            CARRIER,
            "FleetCarrier",
            "ABC-123",
            "Home",
            "all",
            "Sol",
            None,
            1.0,
            None,
            CarrierFuel(100, 500.0, 500.0, 1000, 2.0, False),
        )
        return replace(base, **changes)

    def test_fuel_stays_fresh_at_login_then_goes_stale_after_moving_until_stats_refresh(
        self,
    ) -> None:
        events = [
            (
                1.0,
                {"event": "CarrierLocation", "CarrierID": CARRIER, "StarSystem": "Sol"},
            ),
            (
                2.0,
                {
                    "event": "CarrierStats",
                    "CarrierID": CARRIER,
                    "FuelLevel": 100,
                    "JumpRangeCurr": 490.5,
                    "JumpRangeMax": 500,
                    "SpaceUsage": {"TotalCapacity": 25000, "FreeSpace": 24000},
                },
            ),
            (
                3.0,
                {"event": "CarrierLocation", "CarrierID": CARRIER, "StarSystem": "SOL"},
            ),
            (
                4.0,
                {
                    "event": "CarrierLocation",
                    "CarrierID": CARRIER,
                    "StarSystem": "Achenar",
                },
            ),
            (
                5.0,
                {"event": "CarrierLocation", "CarrierID": CARRIER, "StarSystem": "Sol"},
            ),
            (6.0, {"event": "CarrierStats", "CarrierID": CARRIER, "FuelLevel": 80}),
        ]
        fuel = CarrierFuel(100, 490.5, 500.0, 1000, 2.0, False)
        self.assertEqual(carrier_positions(events[:3])[0].fuel, fuel)
        self.assertEqual(
            carrier_positions(events[:5])[0].fuel, replace(fuel, moved_since=True)
        )
        self.assertEqual(
            carrier_positions(events)[0].fuel,
            CarrierFuel(80, None, None, None, 6.0, False),
        )

    def test_buy_identifies_a_carrier_without_inventing_fuel(self) -> None:
        [carrier] = carrier_positions(
            [(1, {"event": "CarrierBuy", "CarrierID": CARRIER})]
        )
        self.assertIsNone(carrier.fuel)

    def test_first_location_after_stats_does_not_claim_a_jump(self) -> None:
        [carrier] = carrier_positions(
            [
                (1, {"event": "CarrierStats", "CarrierID": CARRIER, "FuelLevel": 100}),
                (
                    2,
                    {
                        "event": "CarrierLocation",
                        "CarrierID": CARRIER,
                        "StarSystem": "Sol",
                    },
                ),
            ]
        )
        self.assertFalse(carrier.fuel.moved_since)

    def test_tritium_uses_mass_and_rounds_up(self) -> None:
        for distance, mass, expected in [
            (0, 0, 5),
            (1, 0, 6),
            (500, 0, 68),
            (500, 25000, 130),
        ]:
            with self.subTest(distance=distance, mass=mass):
                self.assertEqual(estimate_tritium(distance, mass), expected)

    def test_target_reports_distance_and_both_warnings_without_hiding_an_unreachable_target(
        self,
    ) -> None:
        carrier = self.carrier(fuel=CarrierFuel(10, None, None, 1000, 1, True))
        result = jump_target(
            "haul_to",
            "Achenar",
            carrier=carrier,
            carrier_coords=(0, 0, 0),
            target_coords=(0, 0, 600),
        )
        self.assertEqual(
            (result.distance_ly, result.tritium, result.reason), (600, 84, None)
        )
        self.assertEqual(
            result.warnings, ("Over 500 Ly", "Needs ~84 t tritium, depot has 10 t")
        )

    def test_same_system_needs_neither_coordinates_nor_stats(self) -> None:
        result = jump_target(
            "current",
            "SOL",
            carrier=self.carrier(fuel=None),
            carrier_coords=None,
            target_coords=None,
        )
        self.assertEqual(
            (result.distance_ly, result.tritium, result.warnings, result.reason),
            (0, None, (), None),
        )

    def test_missing_data_reports_the_first_reason_and_keeps_known_distance(
        self,
    ) -> None:
        for carrier, origin, target, distance, reason in [
            (self.carrier(system=None), None, None, None, "Carrier position unknown"),
            (self.carrier(), None, None, None, "No coordinates for Sol"),
            (self.carrier(), (0, 0, 0), None, None, "No coordinates for Achenar"),
            (
                self.carrier(fuel=None),
                (0, 0, 0),
                (3, 4, 0),
                5,
                "No CarrierStats yet: open carrier management once",
            ),
            (
                self.carrier(fuel=CarrierFuel(10, None, None, None, 1, False)),
                (0, 0, 0),
                (3, 4, 0),
                5,
                "CarrierStats missing space usage",
            ),
        ]:
            with self.subTest(reason=reason):
                result = jump_target(
                    "haul_from",
                    "Achenar",
                    carrier=carrier,
                    carrier_coords=origin,
                    target_coords=target,
                )
                self.assertEqual(
                    (result.reason, result.distance_ly, result.tritium),
                    (reason, distance, None),
                )

    def test_exact_range_and_enough_fuel_have_no_warnings(self) -> None:
        result = jump_target(
            "current",
            "Achenar",
            carrier=self.carrier(),
            carrier_coords=(0, 0, 0),
            target_coords=(300, 400, 0),
        )
        self.assertEqual(
            (result.distance_ly, result.tritium, result.warnings), (500, 71, ())
        )


class SystemCoordinatesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.journal = sqlite3.connect(":memory:")
        self.market = sqlite3.connect(":memory:")
        self.addCleanup(self.journal.close)
        self.addCleanup(self.market.close)
        self.store = JournalStore(self.journal)
        self.market.execute("CREATE TABLE system (name TEXT, x REAL, y REAL, z REAL)")

    def test_market_wins_and_newest_valid_journal_position_fills_missing_names(
        self,
    ) -> None:
        self.market.execute("INSERT INTO system VALUES ('Sol', 0, 0, 0)")
        events = [
            line(
                "2026-11-28T00:00:00Z", "Location", StarSystem="SOL", StarPos=[9, 9, 9]
            ),
            line(
                "2026-11-28T00:00:01Z",
                "FSDJump",
                StarSystem="Achenar",
                StarPos=[1, 2, 3],
            ),
            line(
                "2026-11-28T00:00:02Z",
                "CarrierJump",
                StarSystem="ACHENAR",
                StarPos=[4, 5, 6],
            ),
            line(
                "2026-11-28T00:00:03Z",
                "Location",
                StarSystem="Achenar",
                StarPos=["bad", 2, 3],
            ),
            line(
                "2026-11-28T00:00:04Z", "Location", StarSystem="Achenar", StarPos=[1, 2]
            ),
        ]
        self.store.add(
            "mac",
            "Journal.1.log",
            [JournalLine(n, body) for n, body in enumerate(events, 1)],
        )
        self.assertEqual(
            read_system_coords(
                self.journal, self.market, iter(["sol", "aCHENAR", "Unknown"])
            ),
            {"sol": (0, 0, 0), "aCHENAR": (4, 5, 6)},
        )
        self.assertEqual(
            read_system_coords(self.journal, None, ["Sol"]), {"Sol": (9, 9, 9)}
        )
        self.assertEqual(read_system_coords(self.journal, None, []), {})

    def test_malformed_stored_events_do_not_prevent_coordinate_lookup(self) -> None:
        self.journal.executemany(
            "INSERT INTO journal_event VALUES ('mac', 'log', ?, ?, 'Location', ?)",
            [
                (1, 1, "{bad"),
                (2, 2, "[]"),
                (3, 3, '{"StarSystem": 42, "StarPos": [1, 2, 3]}'),
            ],
        )
        self.assertEqual(read_system_coords(self.journal, None, ["Unknown"]), {})


if __name__ == "__main__":
    unittest.main()

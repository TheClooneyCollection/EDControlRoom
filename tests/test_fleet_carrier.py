from __future__ import annotations

import json
import sqlite3
import unittest

from edcr.fleet_carrier import CarrierPosition, PendingJump, read_carrier_positions
from edcr.journal_store import JournalLine, JournalStore

CARRIER = 3705353216


def line(timestamp: str, event: str, **fields: object) -> str:
    return json.dumps({"timestamp": timestamp, "event": event, **fields})


def stats(timestamp: str, access: str = "all") -> str:
    return line(timestamp, "CarrierStats", CarrierID=CARRIER, CarrierType="FleetCarrier", Callsign="N1L-LHM",
                Name="MR.CLOONEY'S FC", DockingAccess=access)


def location(timestamp: str, system: str, address: int, body_id: int) -> str:
    return line(timestamp, "CarrierLocation", CarrierID=CARRIER, CarrierType="FleetCarrier", StarSystem=system,
                SystemAddress=address, BodyID=body_id)


def jump_request(timestamp: str, system: str, address: int, body: str, body_id: int, departs: str) -> str:
    return line(timestamp, "CarrierJumpRequest", CarrierID=CARRIER, CarrierType="FleetCarrier", SystemName=system,
                Body=body, SystemAddress=address, BodyID=body_id, DepartureTime=departs)


def epoch(timestamp: str) -> float:
    from datetime import datetime
    return datetime.fromisoformat(timestamp.replace("Z", "+00:00")).timestamp()


class FleetCarrierPositionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.store = JournalStore(self.db)

    def journal(self, node: str, file: str, *lines: str) -> None:
        self.store.add(node, file, [JournalLine(number, text) for number, text in enumerate(lines, 1)])

    def test_a_jump_seen_from_two_nodes_puts_the_carrier_on_the_requested_body(self) -> None:
        self.journal("mac", "Journal.1.log",
                     stats("2026-11-27T16:30:00Z", access="friends"),
                     location("2026-11-27T23:15:10Z", "HIP 105202", 1968965667187, 1))
        # Another node opens docking to everyone, asks for a jump, and sees the carrier arrive.
        self.journal("forge", "Journal.2.log",
                     line("2026-11-28T19:00:00Z", "CarrierDockingPermission", CarrierID=CARRIER, DockingAccess="all"),
                     jump_request("2026-11-28T19:40:08Z", "Col 285 Sector AR-M d7-70", 2415625505155,
                                  "Col 285 Sector AR-M d7-70 A 1", 4, "2026-11-28T19:56:10Z"),
                     location("2026-11-28T19:56:11Z", "Col 285 Sector AR-M d7-70", 2415625505155, 4),
                     # A carrier we only visited never shows up.
                     location("2026-11-28T20:00:00Z", "Elsewhere", 1, 0).replace(str(CARRIER), "42"))

        self.assertEqual(read_carrier_positions(self.db), [CarrierPosition(
            carrier_id=CARRIER, carrier_type="FleetCarrier", callsign="N1L-LHM", name="MR.CLOONEY'S FC",
            docking_access="all", system="Col 285 Sector AR-M d7-70", body="Col 285 Sector AR-M d7-70 A 1",
            located_at=epoch("2026-11-28T19:56:11Z"), pending_jump=None,
        )])

    def test_a_jump_not_seen_arriving_stays_pending_until_cancelled(self) -> None:
        self.journal("forge", "Journal.1.log",
                     stats("2026-11-28T19:00:00Z"),
                     location("2026-11-28T19:01:00Z", "HIP 105202", 1968965667187, 1),
                     jump_request("2026-11-28T19:40:08Z", "Sol", 10477373803, "Sol", 0, "2026-11-28T19:56:10Z"))
        [pending] = read_carrier_positions(self.db)
        self.journal("forge", "Journal.2.log",
                     line("2026-11-28T19:45:00Z", "CarrierJumpCancelled", CarrierID=CARRIER))
        [cancelled] = read_carrier_positions(self.db)

        self.assertEqual((pending.system, pending.body), ("HIP 105202", None))
        self.assertEqual(pending.pending_jump, PendingJump(system="Sol", body="Sol",
                                                           departs_at=epoch("2026-11-28T19:56:10Z")))
        self.assertIsNone(cancelled.pending_jump)

    def test_no_carrier_events_means_no_carriers(self) -> None:
        self.journal("forge", "Journal.1.log", line("2026-11-28T19:00:00Z", "Docked", StationName="Galileo"))
        self.assertEqual(read_carrier_positions(self.db), [])


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import json
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from edcr.hub.protocol import REQUEST_STANDINGS, LinkReply
from edcr.journal_store import JournalLine, JournalStore
from edcr.permits import NAVY_PERMITS, confirm_permits, rank_permits
from edcr.standings import read_standings, standing
from tests.shared_loop import TestClient
from tests.test_control_room_server import _base_data_read_model
from tests.test_hub import HUB_NODE, PEER_NODE, TOKEN, rig, server


def line(index: int, event: str, **values: object) -> JournalLine:
    return JournalLine(
        index,
        json.dumps(
            {"timestamp": f"2026-12-01T00:00:{index:02d}Z", "event": event, **values}
        ),
    )


class StandingsTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.store = JournalStore(self.db)
        self.addCleanup(self.db.close)

    def test_latest_rank_and_progress_are_independent_and_node_scoped(self):
        self.store.add(
            "a",
            "Journal.log",
            [
                line(1, "Rank", Combat=1, Federation=8),
                line(2, "Progress", Combat=70, Federation=100),
                line(3, "Reputation", Federation=98.0709),
                line(4, "Promotion", Federation=9),
            ],
        )
        self.store.add("b", "Journal.log", [line(5, "Rank", Combat=8)])
        data = read_standings(self.db, "a")
        ranks = {r["category"]: r for r in data["ranks"]}
        self.assertEqual(ranks["Combat"]["rank"], "Mostly Harmless")
        self.assertEqual(ranks["Combat"]["progress"], 70)
        self.assertEqual(ranks["Federation"]["rank"], "Lt. Commander")
        self.assertIsNone(ranks["Federation"]["progress"])
        self.assertEqual(data["reputation"][0]["standing"], "Allied")
        self.assertIsNone(data["reputation"][1]["value"])

    def test_each_navy_permit_requires_achieved_rank(self):
        for category, threshold, system in NAVY_PERMITS:
            with self.subTest(system=system):
                self.assertNotIn(
                    system, [p[0] for p in rank_permits({category: threshold - 1})]
                )
                self.assertIn(
                    system, [p[0] for p in rank_permits({category: threshold})]
                )
        self.store.add(
            "a",
            "Journal.log",
            [
                line(1, "Rank", Federation=3),
                line(2, "Progress", Federation=100),
                line(3, "Reputation", Federation=100),
            ],
        )
        self.assertEqual(read_standings(self.db, "a")["permits"], [])
        self.store.add("a", "Journal.log", [line(4, "Promotion", Federation=4)])
        self.assertEqual(read_standings(self.db, "a")["permits"][0]["system"], "Sol")

    def test_elite_careers_unlock_shinrarta_but_cqc_is_not_prestige(self):
        for category in ("Combat", "Trade", "Explore", "Soldier", "Exobiologist"):
            self.assertEqual(rank_permits({category: 7}), [])
            self.assertEqual(rank_permits({category: 8})[0][0], "Shinrarta Dezhra")
        self.assertEqual(rank_permits({"CQC": 8}), [])

    def test_confirmations_survive_reopen_and_follow_commander_not_node(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "journal.db"
            store = JournalStore.open(path)
            store.add(
                "a",
                "Journal.log",
                [
                    line(1, "Commander", FID="one"),
                    line(2, "Rank", Federation=4),
                    line(3, "MissionCompleted", PermitsAwarded=["SOL"]),
                    line(4, "Location", StarSystem="Sol"),
                ],
            )
            store.add("b", "Journal.log", [line(1, "Commander", FID="two")])
            store.add("c", "Journal.log", [line(1, "Commander", FID="one")])
            store.close()
            db = sqlite3.connect(path)
            confirm_permits(db, "one", ["Sol", "HIP 22460"], "2026-12-07T00:00:00Z")
            confirm_permits(db, "one", ["sol"], "2026-12-07T00:00:00Z")
            db.close()
            db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
            try:
                permits = read_standings(db, "a")["permits"]
                self.assertEqual(len(permits), 2)
                self.assertEqual(permits[1]["requirement"], "Commander confirmed")
                self.assertTrue(permits[1]["current"])
                self.assertEqual(read_standings(db, "b")["permits"], [])
                self.assertEqual(len(read_standings(db, "c")["permits"]), 2)
            finally:
                db.close()

    def test_new_awards_and_rank_unlocks_merge_without_duplicates(self):
        self.store.add(
            "a",
            "Journal.log",
            [
                line(1, "Rank", Federation=9),
                line(2, "MissionCompleted", PermitsAwarded=["SOL", "Sirius"]),
            ],
        )
        permits = read_standings(self.db, "a")["permits"]
        self.assertEqual(len(permits), 7)
        self.assertNotIn("Hors", [p["system"] for p in permits])
        self.assertEqual(
            next(p for p in permits if p["system"] == "SOL")["requirement"],
            "Permit award recorded",
        )
        self.store.add("a", "Journal.log", [line(3, "Promotion", Federation=10)])
        self.assertIn(
            "Hors", [p["system"] for p in read_standings(self.db, "a")["permits"]]
        )

    def test_system_change_discards_old_factions_and_carrier_jump_refreshes(self):
        self.store.add(
            "a",
            "Journal.log",
            [
                line(
                    1,
                    "Location",
                    StarSystem="Sol",
                    Factions=[{"Name": "Earth", "MyReputation": 50}],
                ),
                line(2, "FSDJump", StarSystem="Empty"),
            ],
        )
        self.assertEqual(read_standings(self.db, "a")["factions"], [])
        self.store.add(
            "a",
            "Journal.log",
            [
                line(
                    3,
                    "CarrierJump",
                    StarSystem="Achenar",
                    Factions=[{"Name": "Empire", "MyReputation": -95}],
                ),
                line(4, "Docked", StarSystem="Achenar"),
            ],
        )
        data = read_standings(self.db, "a")
        self.assertEqual(data["system"], "Achenar")
        self.assertEqual(data["factions"][0]["standing"], "Hostile")

    def test_permit_awards_deduplicate_and_mark_current_system(self):
        self.store.add(
            "a",
            "Journal.log",
            [
                line(1, "MissionCompleted", PermitsAwarded=["Sol", "Achenar"]),
                line(2, "MissionCompleted", PermitsAwarded=["Sol"]),
                line(3, "Location", StarSystem="sol"),
            ],
        )
        data = read_standings(self.db, "a")
        self.assertEqual([p["system"] for p in data["permits"]], ["Achenar", "Sol"])
        self.assertTrue(data["permits"][1]["current"])
        self.assertFalse(data["permits"][0]["current"])
        self.assertEqual(read_standings(self.db, "unknown")["permits"], [])

    def test_commander_change_clears_previous_identity(self):
        self.store.add(
            "a",
            "Journal.log",
            [
                line(1, "Commander", FID="one"),
                line(2, "Rank", Combat=8),
                line(3, "MissionCompleted", PermitsAwarded=["Sol"]),
                line(4, "Commander", FID="two"),
            ],
        )
        data = read_standings(self.db, "a")
        self.assertEqual(data["ranks"][0]["rank"], "Unknown")
        self.assertEqual(data["permits"], [])

    def test_missing_malformed_and_future_values_remain_honest(self):
        self.store.add(
            "a",
            "Journal.log",
            [
                line(1, "Rank", Combat=99, Trade=10, CQC=True),
                line(2, "Progress", Combat=101, Trade=0, CQC="50"),
                line(3, "Reputation", Empire=float("nan")),
            ],
        )
        data = read_standings(self.db, "a")
        self.assertEqual(data["ranks"][0]["rank"], "Rank 99")
        self.assertIsNone(data["ranks"][0]["progress"])
        self.assertEqual(data["ranks"][1]["rank"], "Elite II")
        self.assertEqual(data["ranks"][1]["progress"], 0)
        self.assertIsNone(data["reputation"][1]["value"])
        self.assertEqual(
            [standing(v) for v in (-100, -90, -35, 4, 35, 90)],
            ["Hostile", "Unfriendly", "Neutral", "Cordial", "Friendly", "Allied"],
        )


class StandingsApiTests(unittest.TestCase):
    def test_auth_hub_selected_node_and_local_identity(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "journal.sqlite3"
            store = JournalStore.open(path)
            store.add(
                HUB_NODE.node_id, "Journal.log", [line(1, "Location", StarSystem="Sol")]
            )
            store.add(
                "other", "Journal.log", [line(1, "Location", StarSystem="Achenar")]
            )
            store.close()
            hub = rig(self)
            app = server(
                journal_events_file=path,
                hub_side=hub.hub_side(),
                data_provider=_base_data_read_model,
            )
            with TestClient(app) as client:
                self.assertEqual(client.get("/api/standings").status_code, 401)
                self.assertEqual(
                    client.get("/api/standings", params={"access_token": TOKEN}).json()[
                        "system"
                    ],
                    "Sol",
                )
                response = client.get(
                    "/api/standings", params={"access_token": TOKEN, "node": "other"}
                )
                self.assertEqual(response.json()["system"], "Achenar")
                self.assertEqual(response.headers["cache-control"], "no-store")
                self.assertIn("Commander standings", client.get("/standings").text)
                self.assertEqual(client.get("/assets/standings.js").status_code, 200)
                self.assertEqual(
                    app.state.link_handlers[REQUEST_STANDINGS](
                        {"node_id": "other"}
                    ).body["system"],
                    "Achenar",
                )
                self.assertEqual(
                    app.state.link_handlers[REQUEST_STANDINGS]({}).status, 400
                )
            with TestClient(
                server(journal_events_file=path, local_journal_node_id="other")
            ) as client:
                response = client.get(
                    "/api/standings",
                    params={"access_token": TOKEN, "node": HUB_NODE.node_id},
                )
                self.assertEqual(response.json()["system"], "Achenar")

    def test_peer_reads_its_own_history_from_hub(self):
        class Peer:
            hub_label = "Home"
            request_timeout_s = 1.0
            hello = PEER_NODE

            def request(self, kind, body, *, timeout_s):
                self.received = kind, body
                return LinkReply(200, {"system": "Sol"})

        peer = Peer()
        with TestClient(server(peer_link=peer)) as client:
            response = client.get(
                "/api/standings", params={"access_token": TOKEN, "node": "unrelated"}
            )
        self.assertEqual(response.json()["system"], "Sol")
        self.assertEqual(
            peer.received, (REQUEST_STANDINGS, {"node_id": PEER_NODE.node_id})
        )

    def test_missing_store_is_unavailable_not_empty_permits(self):
        with TestClient(server(local_journal_node_id="local")) as client:
            self.assertEqual(
                client.get(
                    "/api/standings", params={"access_token": TOKEN}
                ).status_code,
                503,
            )

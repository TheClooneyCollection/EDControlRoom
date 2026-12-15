from __future__ import annotations

import json
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from edcr.control_room.server.standings_api import answer_standings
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
    def test_missing_fid_event_keeps_known_fid_and_name_only_switches(self):
        self.store.add(
            "a",
            "Journal.log",
            [
                line(1, "Commander", FID="one", Name="A"),
                line(2, "MissionCompleted", PermitsAwarded=["Sol"]),
                line(3, "Commander", Name="A"),
                line(4, "MissionCompleted", PermitsAwarded=["Sirius"]),
            ],
        )
        self.assertEqual(
            {p["system"] for p in read_standings(self.db, "a")["permits"]},
            {"Sol", "Sirius"},
        )
        self.store.add(
            "b",
            "Journal.b",
            [
                line(1, "Commander", Name="A"),
                line(2, "MissionCompleted", PermitsAwarded=["Achenar"]),
                line(3, "Commander", Name="A"),
                line(4, "MissionCompleted", PermitsAwarded=["Facece"]),
                line(5, "Commander", Name="B"),
                line(6, "MissionCompleted", PermitsAwarded=["Vega"]),
            ],
        )
        self.assertEqual(
            [p["system"] for p in read_standings(self.db, "b")["permits"]], ["Vega"]
        )

    def test_confirmations_follow_returning_commander_on_one_node(self):
        self.store.add(
            "a",
            "Journal.log",
            [
                line(1, "Commander", FID="one"),
                line(2, "Commander", FID="two"),
                line(3, "Commander", FID="one"),
            ],
        )
        confirm_permits(self.db, "one", ["Sol"], "2026-12-01")
        confirm_permits(self.db, "two", ["Vega"], "2026-12-01")
        self.assertEqual(
            [p["system"] for p in read_standings(self.db, "a")["permits"]], ["Sol"]
        )

    def test_same_fid_combines_nodes_in_event_time_order(self):
        self.store.add(
            "a",
            "Journal.a",
            [
                line(1, "Commander", FID="one"),
                line(2, "Rank", Federation=3),
                line(3, "Progress", Federation=100),
            ],
        )
        self.store.add(
            "b",
            "Journal.b",
            [
                line(4, "Commander", FID="one"),
                line(5, "Promotion", Federation=4),
                line(6, "MissionCompleted", PermitsAwarded=["Sirius"]),
                line(7, "Progress", Federation=20),
                line(8, "Location", StarSystem="Sol"),
            ],
        )
        self.store.add(
            "c",
            "Journal.c",
            [
                line(9, "Commander", FID="two", Name="Same name"),
                line(10, "Rank", Federation=14),
                line(11, "MissionCompleted", PermitsAwarded=["Other"]),
            ],
        )
        data = read_standings(self.db, "a")
        self.assertEqual(data, read_standings(self.db, "b"))
        fed = next(r for r in data["ranks"] if r["category"] == "Federation")
        self.assertEqual((fed["code"], fed["progress"]), (4, 20))
        self.assertEqual({p["system"] for p in data["permits"]}, {"Sol", "Sirius"})
        self.assertEqual(data["system"], "Sol")

    def test_returning_commander_keeps_earlier_awards_and_excludes_other_login(self):
        self.store.add(
            "a",
            "Journal.log",
            [
                line(1, "Commander", FID="one"),
                line(2, "MissionCompleted", PermitsAwarded=["Sol"]),
                line(3, "Rank", Combat=2),
                line(4, "Commander", FID="two"),
                line(5, "MissionCompleted", PermitsAwarded=["Other"]),
                line(6, "Rank", Combat=5),
                line(7, "Commander", FID="one"),
            ],
        )
        data = read_standings(self.db, "a")
        self.assertEqual(data["ranks"][0]["code"], 2)
        self.assertEqual([p["system"] for p in data["permits"]], ["Sol"])

    def test_missing_fid_does_not_merge_by_name_or_claim_prior_events(self):
        self.store.add(
            "a",
            "Journal.a",
            [
                line(1, "MissionCompleted", PermitsAwarded=["Unattributed"]),
                line(2, "Commander", FID="one", Name="Shared"),
            ],
        )
        self.store.add(
            "b",
            "Journal.b",
            [
                line(3, "Commander", Name="Shared"),
                line(4, "MissionCompleted", PermitsAwarded=["Anonymous"]),
            ],
        )
        self.assertEqual(read_standings(self.db, "a")["permits"], [])
        self.assertEqual(
            [p["system"] for p in read_standings(self.db, "b")["permits"]],
            ["Anonymous"],
        )

    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.store = JournalStore(self.db)
        self.addCleanup(self.db.close)

    def test_latest_rank_and_progress_are_independent_and_node_scoped(self):
        # Deliberately synthetic 12/34/56 values, unrelated to a commander.
        self.store.add(
            "a",
            "Journal.log",
            [
                line(1, "Rank", Combat=0, Federation=1),
                line(2, "Progress", Combat=12, Federation=34),
                line(3, "Reputation", Federation=56),
                line(4, "Promotion", Federation=2),
            ],
        )
        self.store.add("b", "Journal.log", [line(5, "Rank", Combat=4)])
        data = read_standings(self.db, "a")
        ranks = {r["category"]: r for r in data["ranks"]}
        self.assertEqual(ranks["Combat"]["rank"], "Harmless")
        self.assertEqual(ranks["Combat"]["progress"], 12)
        self.assertEqual(ranks["Federation"]["rank"], "Cadet")
        self.assertIsNone(ranks["Federation"]["progress"])
        self.assertEqual(data["reputation"][0]["standing"], "Friendly")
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
            confirm_permits(
                db, "one", ["Sol", "Example Permit Alpha"], "2026-12-07T00:00:00Z"
            )
            confirm_permits(db, "one", ["sol"], "2026-12-07T00:00:00Z")
            db.close()
            db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
            try:
                permits = read_standings(db, "a")["permits"]
                self.assertEqual(len(permits), 2)
                self.assertEqual(permits[0]["requirement"], "Commander confirmed")
                self.assertEqual(permits[0]["awarded_at"], "2026-12-07T00:00:00Z")
                self.assertEqual(permits[1]["requirement"], "Permit award recorded")
                self.assertEqual(permits[1]["awarded_at"], "2026-12-01T00:00:03Z")
                self.assertEqual(permits[1]["status"], "Confirmed")
                self.assertTrue(permits[1]["current"])
                self.assertEqual(read_standings(db, "b")["permits"], [])
                self.assertEqual(len(read_standings(db, "c")["permits"]), 2)
            finally:
                db.close()

    def test_confirm_permits_rejects_blank_fields_without_writing(self):
        for commander, systems, stamp in (
            (" ", ["Sol"], "2026-12-01"),
            ("one", [" "], "2026-12-01"),
            ("one", ["Sol"], ""),
        ):
            with self.subTest(commander=commander, systems=systems, stamp=stamp):
                with self.assertRaises(ValueError):
                    confirm_permits(self.db, commander, systems, stamp)
        self.assertIsNone(
            self.db.execute(
                "SELECT 1 FROM sqlite_master WHERE name='confirmed_permit'"
            ).fetchone()
        )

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
    def test_missing_store_precedes_missing_node_and_invalid_sqlite_is_unavailable(
        self,
    ):
        absent = answer_standings(
            SimpleNamespace(journal_events_file=None), {"node_id": None}
        )
        self.assertEqual(absent.status, 503)
        self.assertIn("not available yet", absent.body["detail"])
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid.sqlite3"
            path.write_text("not sqlite", encoding="utf-8")
            corrupt = answer_standings(
                SimpleNamespace(journal_events_file=path), {"node_id": "a"}
            )
            self.assertEqual(corrupt.status, 503)
            self.assertIn("Cannot read", corrupt.body["detail"])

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
                missing = client.get(
                    "/api/standings", params={"access_token": TOKEN, "node": "stale"}
                )
                self.assertEqual(missing.status_code, 404)
                self.assertIn(
                    "No journal events for node stale", missing.json()["detail"]
                )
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
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertEqual(
            peer.received, (REQUEST_STANDINGS, {"node_id": PEER_NODE.node_id})
        )

    def test_missing_store_is_unavailable_not_empty_permits(self):
        with TestClient(server(local_journal_node_id="local")) as client:
            response = client.get("/api/standings", params={"access_token": TOKEN})
            self.assertEqual(response.status_code, 503)
            self.assertIn("not available yet", response.json()["detail"])

    def test_unreadable_store_returns_503(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid.sqlite3"
            path.write_text("not a sqlite database", encoding="utf-8")
            with TestClient(
                server(journal_events_file=path, local_journal_node_id="local")
            ) as client:
                response = client.get("/api/standings", params={"access_token": TOKEN})
            self.assertEqual(response.status_code, 503)
            self.assertIn("Cannot read journal history", response.json()["detail"])

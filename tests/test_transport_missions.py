from __future__ import annotations

import json
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from edcr.control_room.server import pages as server_pages
from edcr.hub.protocol import REQUEST_TRANSPORT_MISSIONS, LinkReply
from edcr.journal_store import JournalLine, JournalStore
from edcr.transport_missions import read_transport_missions
from tests.shared_loop import TestClient
from tests.test_control_room_server import _base_data_read_model
from tests.test_hub import HUB_NODE, PEER_NODE, TOKEN, rig, server


def line(number: int, event: str, **values: object) -> JournalLine:
    return JournalLine(
        number,
        json.dumps(
            {"timestamp": f"2026-12-01T00:00:{number:02d}Z", "event": event, **values}
        ),
    )


class TransportMissionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.store = JournalStore(self.db)

    def tearDown(self) -> None:
        self.db.close()

    def test_lists_active_courier_missions_from_old_journal_history(self) -> None:
        self.store.add(
            "node-a",
            "Journal.old.log",
            [
                line(
                    1,
                    "MissionAccepted",
                    MissionID=101,
                    Name="Mission_Courier_Expansion",
                    LocalisedName="Expansion Data Couriering",
                    Faction="Flotta Stellare",
                    TargetFaction="Power",
                    DestinationSystem="LP 417-213",
                    DestinationStation="Bacon Station",
                    Expiry="2026-12-02T11:17:42Z",
                    Reward=29923,
                ),
                line(
                    2,
                    "Missions",
                    Active=[
                        {"MissionID": 101, "Name": "Mission_Courier_Expansion_name"}
                    ],
                    Complete=[],
                    Failed=[],
                ),
            ],
        )
        [mission] = read_transport_missions(self.db, "node-a")
        self.assertEqual(mission["mission_id"], 101)
        self.assertEqual(mission["name"], "Expansion Data Couriering")
        self.assertEqual(mission["destination_system"], "LP 417-213")
        self.assertEqual(mission["destination_station"], "Bacon Station")
        self.assertEqual(mission["reward"], 29923)

    def test_only_courier_missions_are_included_and_snapshots_mark_inactive(
        self,
    ) -> None:
        self.store.add(
            "node-a",
            "Journal.log",
            [
                line(
                    1,
                    "MissionAccepted",
                    MissionID=1,
                    Name="Mission_Courier",
                    LocalisedName="Courier Job",
                ),
                line(
                    2,
                    "MissionAccepted",
                    MissionID=2,
                    Name="Mission_Delivery",
                    LocalisedName="Deliver cargo",
                ),
                line(
                    3,
                    "MissionAccepted",
                    MissionID=3,
                    Name="Mission_Courier_Expansion",
                    LocalisedName="Data Courier",
                ),
                line(4, "Missions", Active=[{"MissionID": 1}], Complete=[2], Failed=[]),
            ],
        )
        missions = read_transport_missions(self.db)
        self.assertEqual([mission["mission_id"] for mission in missions], [1, 3])
        self.assertEqual(
            [mission["status"] for mission in missions], ["Active", "Not active"]
        )

    def test_missions_snapshots_reconcile_each_node_independently(self) -> None:
        self.store.add(
            "node-a",
            "Journal.a.log",
            [
                line(
                    1,
                    "MissionAccepted",
                    MissionID=1,
                    Name="Mission_Courier",
                    LocalisedName="Courier A",
                ),
                line(2, "Missions", Active=[{"MissionID": 1}], Complete=[], Failed=[]),
            ],
        )
        self.store.add(
            "node-b",
            "Journal.b.log",
            [
                line(
                    1,
                    "MissionAccepted",
                    MissionID=2,
                    Name="Mission_Courier",
                    LocalisedName="Courier B",
                ),
                line(2, "Missions", Active=[{"MissionID": 2}], Complete=[], Failed=[]),
            ],
        )
        self.assertEqual(
            [mission["name"] for mission in read_transport_missions(self.db)],
            ["Courier A", "Courier B"],
        )

    def test_acceptance_after_latest_snapshot_remains_active(self) -> None:
        self.store.add(
            "node-a",
            "Journal.log",
            [
                line(1, "Missions", Active=[], Complete=[], Failed=[]),
                line(
                    2,
                    "MissionAccepted",
                    MissionID=4,
                    Name="Mission_Courier",
                    LocalisedName="New courier",
                ),
            ],
        )
        [mission] = read_transport_missions(self.db, "node-a")
        self.assertEqual(mission["status"], "Active")

    def test_active_snapshot_shows_courier_without_accepted_event(self) -> None:
        self.store.add(
            "node-a",
            "Journal.log",
            [
                line(
                    1,
                    "Missions",
                    Active=[
                        {
                            "MissionID": 8,
                            "Name": "Mission_Courier_Expansion_name",
                            "Expires": 120,
                        }
                    ],
                    Complete=[],
                    Failed=[],
                ),
            ],
        )
        [mission] = read_transport_missions(self.db, "node-a")
        self.assertEqual(mission["status"], "Active (accept not in history)")
        self.assertEqual(mission["name"], "Courier Expansion")
        self.assertEqual(mission["expiry"], "2026-12-01T00:02:01Z")
        self.assertIsNone(mission["destination_station"])

    def test_snapshot_failed_list_marks_accepted_mission_failed(self) -> None:
        self.store.add(
            "node-a",
            "Journal.log",
            [
                line(
                    1,
                    "MissionAccepted",
                    MissionID=9,
                    Name="Mission_Courier",
                    LocalisedName="Failed courier",
                ),
                line(2, "Missions", Active=[], Complete=[], Failed=[9]),
            ],
        )
        [mission] = read_transport_missions(self.db, "node-a")
        self.assertEqual(mission["status"], "Failed")

    def test_completion_and_redirect_update_active_transport_mission(self) -> None:
        self.store.add(
            "node-a",
            "Journal.log",
            [
                line(
                    1,
                    "MissionAccepted",
                    MissionID=1,
                    Name="Mission_Courier",
                    LocalisedName="Courier Job",
                    DestinationSystem="Old System",
                    DestinationStation="Old Port",
                ),
                line(
                    2,
                    "MissionRedirected",
                    MissionID=1,
                    NewDestinationSystem="New System",
                    NewDestinationStation="New Port",
                ),
                line(
                    3,
                    "MissionAccepted",
                    MissionID=2,
                    Name="Mission_Courier",
                    LocalisedName="Courier Job",
                ),
                line(4, "MissionCompleted", MissionID=2),
            ],
        )
        missions = {
            mission["mission_id"]: mission
            for mission in read_transport_missions(self.db, "node-a")
        }
        self.assertEqual(missions[1]["destination_system"], "New System")
        self.assertEqual(missions[1]["destination_station"], "New Port")
        self.assertEqual(missions[2]["status"], "Completed")

    def test_completed_courier_stays_in_history_with_actual_reward(self) -> None:
        self.store.add(
            "node-a",
            "Journal.log",
            [
                line(
                    1,
                    "MissionAccepted",
                    MissionID=1,
                    Name="Mission_Courier",
                    LocalisedName="Courier to Sol",
                    Reward=20000,
                    DestinationSystem="Sol",
                    DestinationStation="Galileo",
                ),
                line(2, "MissionCompleted", MissionID=1, Reward=25000),
            ],
        )
        [mission] = read_transport_missions(self.db, "node-a")
        self.assertEqual(mission["status"], "Completed")
        self.assertEqual(mission["reward"], 20000)
        self.assertEqual(mission["completion_reward"], 25000)

    def test_node_filter_and_transport_missions_endpoint(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "journal.db"
            store = JournalStore.open(path)
            store.add(
                "node-a",
                "Journal.a.log",
                [
                    line(
                        1,
                        "MissionAccepted",
                        MissionID=1,
                        Name="Mission_Courier",
                        LocalisedName="Courier A",
                    )
                ],
            )
            store.add(
                "node-b",
                "Journal.b.log",
                [
                    line(
                        1,
                        "MissionAccepted",
                        MissionID=2,
                        Name="Mission_Courier",
                        LocalisedName="Courier B",
                    )
                ],
            )
            store.add(
                HUB_NODE.node_id,
                "Journal.hub.log",
                [
                    line(
                        1,
                        "MissionAccepted",
                        MissionID=3,
                        Name="Mission_Courier",
                        LocalisedName="Courier Hub",
                    )
                ],
            )
            store.close()
            hub = rig(self)
            with TestClient(
                server(journal_events_file=path, hub_side=hub.hub_side())
            ) as client:
                self.assertEqual(client.get("/api/transport-missions").status_code, 401)
                default_missions = client.get(
                    "/api/transport-missions", params={"access_token": TOKEN}
                ).json()["missions"]
                empty_node_missions = client.get(
                    "/api/transport-missions",
                    params={"access_token": TOKEN, "node": ""},
                ).json()["missions"]
                node_missions = client.get(
                    "/api/transport-missions",
                    params={"access_token": TOKEN, "node": "node-b"},
                ).json()["missions"]
            self.assertEqual(
                [mission["name"] for mission in default_missions], ["Courier Hub"]
            )
            self.assertEqual(empty_node_missions, default_missions)
            self.assertEqual(
                [mission["name"] for mission in node_missions], ["Courier B"]
            )
            with TestClient(server(journal_events_file=path)) as client:
                default_missions = client.get(
                    "/api/transport-missions", params={"access_token": TOKEN}
                ).json()["missions"]
                node_missions = client.get(
                    "/api/transport-missions",
                    params={"access_token": TOKEN, "node": "node-b"},
                ).json()["missions"]
            self.assertEqual(
                {mission["name"] for mission in default_missions},
                {"Courier A", "Courier B", "Courier Hub"},
            )
            self.assertEqual(node_missions, default_missions)

    def test_peer_ignores_selected_node_and_page_is_served(self) -> None:
        class Peer:
            hub_label = "Home"
            request_timeout_s = 1.0
            hello = PEER_NODE

            def __init__(self):
                self.requests = []

            def request(self, kind, body, *, timeout_s):
                self.requests.append((kind, body))
                return LinkReply(200, {"missions": []})

        peer = Peer()
        with TemporaryDirectory() as tmp:
            html = Path(tmp) / "missions.html"
            html.write_text("<html>Transport missions</html>", encoding="utf-8")
            (Path(tmp) / "missions.js").write_text(
                "window.setInterval(refresh, 30000);", encoding="utf-8"
            )
            with (
                patch.object(server_pages, "_MISSIONS_WEB_PATH", html),
                patch.object(server_pages, "_HAUL_WEB_ASSET_DIR", Path(tmp)),
                TestClient(
                    server(peer_link=peer, data_provider=_base_data_read_model)
                ) as client,
            ):
                page = client.get("/missions")
                script = client.get("/assets/missions.js")
                default_response = client.get(
                    "/api/transport-missions", params={"access_token": TOKEN}
                )
                response = client.get(
                    "/api/transport-missions",
                    params={"access_token": TOKEN, "node": "other"},
                )
            self.assertEqual(page.status_code, 200)
            self.assertIn("Transport missions", page.text)
            self.assertEqual(script.status_code, 200)
            self.assertIn("setInterval(refresh, 30000)", script.text)
            self.assertEqual(default_response.status_code, 200)
            self.assertEqual(response.status_code, 200)
        self.assertEqual(
            peer.requests,
            [
                (REQUEST_TRANSPORT_MISSIONS, {"node_id": PEER_NODE.node_id}),
                (REQUEST_TRANSPORT_MISSIONS, {"node_id": PEER_NODE.node_id}),
            ],
        )


if __name__ == "__main__":
    unittest.main()

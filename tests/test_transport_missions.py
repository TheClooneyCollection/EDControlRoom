from __future__ import annotations

import json
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from edcr.control_room.server import pages as server_pages
from edcr.control_room.server.missions_api import (
    _mission_ship_estimate,
    _route_estimate,
)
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
    def test_issuer_uses_latest_event_at_acceptance_and_excludes_flight_scan(self):
        self.store.add(
            "node-a",
            "Journal.log",
            [
                line(1, "Docked", StarSystem="Sol", StationName="Port"),
                line(2, "Undocked"),
                line(
                    3,
                    "MissionAccepted",
                    MissionID=99,
                    Name="Mission_Collect",
                    Commodity="Gold",
                    Count=4,
                ),
            ],
        )
        queries = []
        self.db.set_trace_callback(queries.append)
        try:
            mission = read_transport_missions(self.db, "node-a")[0]
        finally:
            self.db.set_trace_callback(None)
        self.assertIsNone(mission["issuer_station"])
        self.assertNotIn("'Docked'", queries[0])
        self.assertTrue(any("LIMIT 1" in q for q in queries))
        self.assertIn("manual hand-in", mission["route_exclusion_reason"])

    def test_new_source_at_second_station_retains_issuer_and_depot_progress(self):
        self.store.add(
            "node-a",
            "Journal.log",
            [
                line(1, "Docked", StarSystem="Sol", StationName="A"),
                line(
                    2,
                    "MissionAccepted",
                    MissionID=7,
                    Name="Mission_Collect",
                    Commodity="Gold",
                    Count=10,
                ),
                line(3, "Undocked", StationName="A"),
                line(4, "Docked", StarSystem="Sirius", StationName="B"),
                line(
                    5,
                    "MissionAccepted",
                    MissionID=8,
                    Name="Mission_Collect",
                    Commodity="Gold",
                    Count=20,
                ),
                line(6, "CargoDepot", MissionID=7, ItemsDelivered=4),
            ],
        )
        first, second = read_transport_missions(self.db, "node-a")
        self.assertEqual((first["issuer_station"], first["delivered"]), ("A", 4))
        self.assertEqual(
            (second["issuer_system"], second["issuer_station"]), ("Sirius", "B")
        )

    def test_count_precedes_amount_with_falsy_count_fallback(self):
        for index, (count, amount, expected) in enumerate(
            ((5, 8, 5), (0, 8, 8), (None, 8, 8), (False, 8, 8), (0, 0, None)), 1
        ):
            self.store.add(
                "node-a",
                "Journal.log",
                [
                    line(
                        index,
                        "MissionAccepted",
                        MissionID=index,
                        Name="Mission_Delivery",
                        Count=count,
                        Amount=amount,
                    )
                ],
            )
            rows = read_transport_missions(self.db, "node-a")
            self.assertEqual(
                next(m for m in rows if m["mission_id"] == index)["cargo_tonnes"],
                expected,
            )

    def test_snapshot_only_unsupported_and_unknown_missions_remain_visible(self):
        self.store.add(
            "node-a",
            "Journal.log",
            [
                line(
                    1,
                    "Missions",
                    Active=[
                        {"MissionID": 1, "Name": "Mission_Massacre"},
                        {"MissionID": 2, "Name": "Mission_UnknownFamily"},
                        {"MissionID": 3, "Name": "Mission_Courier"},
                    ],
                )
            ],
        )
        missions = read_transport_missions(self.db, "node-a")
        self.assertEqual(len(missions), 3)
        self.assertTrue(all(m["status"].startswith("Active") for m in missions))
        self.assertTrue(missions[0]["route_exclusion_reason"])
        self.assertTrue(missions[1]["route_exclusion_reason"])
        self.assertIsNone(missions[2]["destination_system"])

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

    def test_courier_and_delivery_missions_are_included_and_snapshots_mark_inactive(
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
        self.assertEqual([mission["mission_id"] for mission in missions], [1, 3, 2])
        self.assertEqual(
            [mission["status"] for mission in missions],
            ["Active", "Not active", "Not active"],
        )
        self.assertEqual(missions[2]["mission_type"], "Delivery")

    def test_all_families_remain_visible_with_automation_exclusions(self) -> None:
        families = {
            "Mission_Assassinate": "Assassination",
            "Mission_Mining_Expansion": "Mining",
            "Mission_OnFoot_Collect_MB": "On-foot",
            "Mission_PassengerBulk": "Commute",
            "Mission_PassengerVIP": "Passenger VIP",
        }
        events = [
            line(
                index,
                "MissionAccepted",
                MissionID=index,
                Name=name,
                DestinationSystem="Sol",
            )
            for index, name in enumerate(families, 1)
        ]
        for index, name in enumerate(
            (
                "Mission_Collect_RankFed",
                "Mission_MassacreWing",
                "Mission_Sightseeing",
                "Mission_Altruism",
            ),
            len(families) + 1,
        ):
            events.append(
                line(
                    index,
                    "MissionAccepted",
                    MissionID=index,
                    Name=name,
                    DestinationSystem="Sol",
                )
            )
        self.store.add("node-a", "Journal.log", events)
        missions = read_transport_missions(self.db, "node-a")
        self.assertEqual(len(missions), len(families) + 4)
        self.assertEqual(
            {
                mission["mission_type"]
                for mission in missions
                if not mission.get("route_exclusion_reason")
            },
            set(families.values()) - {"Assassination"},
        )
        self.assertEqual(
            sum(bool(m.get("route_exclusion_reason")) for m in missions), 5
        )

    def test_item_delivery_cargo_mass_is_reported_only_when_journal_has_it(
        self,
    ) -> None:
        self.store.add(
            "node-a",
            "Journal.log",
            [
                line(
                    1,
                    "MissionAccepted",
                    MissionID=22,
                    Name="Mission_Delivery",
                    Count=18,
                    Commodity="FoodCartridges",
                    DestinationSystem="Sol",
                    DestinationStation="Mars High",
                    DestinationSettlement="Al-Din Prospect",
                )
            ],
        )
        [mission] = read_transport_missions(self.db, "node-a")
        self.assertEqual(mission["cargo_tonnes"], 18.0)
        self.assertEqual(mission["commodity"], "FoodCartridges")
        self.assertEqual(mission["destination_settlement"], "Al-Din Prospect")

    def test_ship_estimate_applies_market_cargo_deltas_after_manifest(self) -> None:
        self.store.add(
            "node-a",
            "Journal.log",
            [
                line(
                    1,
                    "Loadout",
                    UnladenMass=100,
                    CargoCapacity=100,
                    MaxJumpRange=40,
                    FuelCapacity={"Main": 16},
                    Modules=[
                        {
                            "Slot": "FrameShiftDrive",
                            "Item": "int_hyperdrive_size5_class5",
                        }
                    ],
                ),
                line(
                    2,
                    "Cargo",
                    Count=18,
                    Inventory=[{"Name": "FoodCartridges", "Count": 18}],
                ),
                line(3, "MarketBuy", Count=12),
                line(4, "MarketSell", Count=5),
            ],
        )
        estimate = _mission_ship_estimate(self.db, "node-a")
        self.assertIsNotNone(estimate)
        assert estimate is not None
        self.assertEqual(estimate["cargo_tonnes"], 25)
        self.assertEqual(estimate["laden_jump_range_ly"], 29.79)
        live_manifest_estimate = _mission_ship_estimate(
            self.db, "node-a", cargo_tonnes=40
        )
        self.assertIsNotNone(live_manifest_estimate)
        assert live_manifest_estimate is not None
        self.assertEqual(live_manifest_estimate["cargo_tonnes"], 40)
        self.assertEqual(
            live_manifest_estimate["cargo_mass_source"], "live Cargo.json manifest"
        )
        self.assertLess(
            live_manifest_estimate["laden_jump_range_ly"],
            estimate["laden_jump_range_ly"],
        )

    def test_route_estimate_includes_current_and_destination_station_distances(
        self,
    ) -> None:
        self.store.add(
            "node-a",
            "Journal.log",
            [line(1, "Location", StarSystem="Sol", StationName="Mars High")],
        )
        with TemporaryDirectory() as tmp:
            market_path = Path(tmp) / "market.sqlite"
            facts = sqlite3.connect(market_path)
            facts.executescript(
                "CREATE TABLE system (name TEXT, x REAL, y REAL, z REAL, updated_at REAL);"
                "CREATE TABLE station (system_name TEXT, name TEXT, dist_ls REAL, updated_at REAL);"
            )
            facts.executemany(
                "INSERT INTO system VALUES (?, ?, ?, ?, ?)",
                [("Sol", 0, 0, 0, 1), ("Alpha Centauri", 4, 0, 0, 1)],
            )
            facts.executemany(
                "INSERT INTO station VALUES (?, ?, ?, ?)",
                [
                    ("Sol", "Mars High", 1200, 1),
                    ("Alpha Centauri", "Al-Din Prospect", 400, 1),
                ],
            )
            facts.commit()
            facts.close()
            estimate = _route_estimate(
                self.db,
                market_path,
                "node-a",
                [
                    {
                        "status": "Active",
                        "destination_system": "Alpha Centauri",
                        "destination_station": "Al-Din Prospect",
                    }
                ],
            )
        self.assertEqual(estimate["origin"], "Sol")
        self.assertEqual(estimate["origin_station"], "Mars High")
        self.assertEqual(
            estimate["coordinates"]["alpha centauri"], {"x": 4.0, "y": 0.0, "z": 0.0}
        )
        self.assertEqual(
            estimate["station_distances_ls"]["alpha centauri\u0000al-din prospect"],
            400.0,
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
            with TestClient(
                server(journal_events_file=path, local_journal_node_id="node-a")
            ) as client:
                default_missions = client.get(
                    "/api/transport-missions", params={"access_token": TOKEN}
                ).json()["missions"]
                node_missions = client.get(
                    "/api/transport-missions",
                    params={"access_token": TOKEN, "node": "node-b"},
                ).json()["missions"]
            self.assertEqual(
                {mission["name"] for mission in default_missions},
                {"Courier A"},
            )
            self.assertEqual(node_missions, default_missions)

    def test_standalone_uses_local_journal_identity_for_planning(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "journal.db"
            store = JournalStore.open(path)
            store.add(
                "local",
                "Journal.local.log",
                [
                    line(
                        1, "Location", StarSystem="Tiamat", StationName="Born Gateway"
                    ),
                    line(
                        2,
                        "Loadout",
                        MaxJumpRange=30,
                        UnladenMass=100,
                        CargoCapacity=20,
                        FuelCapacity={"Main": 8},
                        Modules=[],
                    ),
                    line(
                        3,
                        "MissionAccepted",
                        MissionID=1,
                        Name="Mission_Courier",
                        DestinationSystem="Oto",
                    ),
                ],
            )
            store.add(
                "other",
                "Journal.other.log",
                [
                    line(4, "Location", StarSystem="Sol"),
                    line(
                        5,
                        "MissionAccepted",
                        MissionID=2,
                        Name="Mission_Courier",
                        DestinationSystem="Sol",
                    ),
                ],
            )
            store.close()
            with TestClient(
                server(journal_events_file=path, local_journal_node_id="local")
            ) as client:
                response = client.get(
                    "/api/transport-missions",
                    params={"access_token": TOKEN, "node": "other"},
                )
            self.assertEqual(response.status_code, 200)
            payload = response.json()
            self.assertEqual(payload["route_estimate"]["origin"], "Tiamat")
            self.assertEqual(
                payload["route_estimate"]["origin_station"], "Born Gateway"
            )
            self.assertGreater(payload["ship_estimate"]["laden_jump_range_ly"], 0)
            self.assertEqual(
                [m["destination_system"] for m in payload["missions"]], ["Oto"]
            )

    def test_wayfinder_refresh_resolves_new_mission_distances(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "journal.db"
            store = JournalStore.open(path)
            try:
                store.add(
                    "local",
                    "Journal.log",
                    [
                        line(
                            1,
                            "MissionAccepted",
                            MissionID=1,
                            Name="Mission_Courier",
                            DestinationSystem="Erne",
                            DestinationStation="Fisher Orbital",
                        ),
                        line(
                            2,
                            "MissionAccepted",
                            MissionID=2,
                            Name="Mission_Courier",
                            DestinationSystem="Borr",
                            DestinationStation="Armstrong City",
                        ),
                    ],
                )

                def estimate(*args):
                    return {
                        "origin": "Erne",
                        "origin_station": None,
                        "coordinates": {},
                        "station_distances_ls": {"erne\u0000fisher orbital": 19.15},
                    }

                with (
                    patch(
                        "edcr.control_room.server.missions_api.cached_neutron_systems",
                        return_value=["borr"],
                    ) as neutron_lookup,
                    patch(
                        "edcr.control_room.server.missions_api._route_estimate",
                        side_effect=estimate,
                    ),
                    patch(
                        "edcr.control_room.server.missions_api.cached_system_coordinates",
                        return_value={},
                    ),
                    patch(
                        "edcr.control_room.server.missions_api.cached_destination_distances",
                        side_effect=[
                            {"borr\u0000armstrong city": 1271},
                            {
                                "borr\u0000armstrong city": 1271,
                                "lhs 1617\u0000behring station": 3405.4,
                            },
                        ],
                    ) as lookup,
                    TestClient(
                        server(journal_events_file=path, local_journal_node_id="local")
                    ) as client,
                ):
                    params = {"access_token": TOKEN}
                    client.get("/api/transport-missions", params=params)
                    lookup.assert_not_called()
                    params["resolve_coordinates"] = "1"
                    first = client.get("/api/transport-missions", params=params).json()
                    self.assertEqual(
                        first["route_estimate"]["neutron_systems"], ["borr"]
                    )
                    self.assertIn("Borr", neutron_lookup.call_args.args[0])
                    self.assertEqual(
                        first["route_estimate"]["station_distances_ls"],
                        {
                            "erne\u0000fisher orbital": 19.15,
                            "borr\u0000armstrong city": 1271,
                        },
                    )
                    self.assertEqual(
                        lookup.call_args.args[0],
                        [("Borr", "Armstrong City", "stations")],
                    )
                    store.add(
                        "local",
                        "Journal.log",
                        [
                            line(
                                3,
                                "MissionAccepted",
                                MissionID=3,
                                Name="Mission_Courier",
                                DestinationSystem="LHS 1617",
                                DestinationStation="Behring Station",
                            )
                        ],
                    )
                    second = client.get("/api/transport-missions", params=params).json()
                    self.assertEqual(
                        second["route_estimate"]["station_distances_ls"][
                            "lhs 1617\u0000behring station"
                        ],
                        3405.4,
                    )
                    self.assertIn(
                        ("LHS 1617", "Behring Station", "stations"),
                        lookup.call_args.args[0],
                    )
            finally:
                store.close()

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
                resolved_response = client.get(
                    "/api/transport-missions",
                    params={
                        "access_token": TOKEN,
                        "node": "other",
                        "resolve_coordinates": "1",
                        "cargo_tonnes": "12.5",
                    },
                )
            self.assertEqual(page.status_code, 200)
            self.assertIn("Transport missions", page.text)
            self.assertEqual(script.status_code, 200)
            self.assertIn("setInterval(refresh, 30000)", script.text)
            self.assertEqual(default_response.status_code, 200)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(resolved_response.status_code, 200)

        self.assertEqual(
            peer.requests,
            [
                (REQUEST_TRANSPORT_MISSIONS, {"node_id": PEER_NODE.node_id}),
                (REQUEST_TRANSPORT_MISSIONS, {"node_id": PEER_NODE.node_id}),
                (
                    REQUEST_TRANSPORT_MISSIONS,
                    {
                        "node_id": PEER_NODE.node_id,
                        "resolve_coordinates": True,
                        "cargo_tonnes": 12.5,
                    },
                ),
            ],
        )

    def test_wayfinder_page_and_asset_are_served(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            page = root / "wayfinder.html"
            script = root / "wayfinder.js"
            page.write_text(
                '<html><script src="/assets/wayfinder.js"></script></html>',
                encoding="utf-8",
            )
            script.write_text("window.wayfinderLoaded = true;", encoding="utf-8")
            with (
                patch.object(server_pages, "_WAYFINDER_WEB_PATH", page),
                patch.object(server_pages, "_HAUL_WEB_ASSET_DIR", root),
                TestClient(server(data_provider=_base_data_read_model)) as client,
            ):
                response = client.get("/wayfinder")
                asset = client.get("/assets/wayfinder.js")
        self.assertEqual(response.status_code, 200)
        self.assertIn("/assets/wayfinder.js", response.text)
        self.assertEqual(asset.status_code, 200)
        self.assertIn("wayfinderLoaded", asset.text)


if __name__ == "__main__":
    unittest.main()

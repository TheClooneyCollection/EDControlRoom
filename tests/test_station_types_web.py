"""Station markers resolve names through the authenticated HTTP and hub surfaces."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from edcr.eddn.store import EddnStore
from edcr.hub.protocol import REQUEST_STATION_TYPES
from tests.shared_loop import TestClient
from tests.test_hub import GALILEO, SOL, TOKEN, rig, server


class StationTypesWebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.database = Path(cls.tmp.name) / "markets.sqlite3"
        store = EddnStore.open(cls.database)
        store.save(
            [
                SOL,
                GALILEO,
                replace(GALILEO, market_id=2, name="Ground", type="CraterPort"),
                replace(
                    GALILEO,
                    market_id=3,
                    name="Ground",
                    type="OnFootSettlement",
                    timestamp=GALILEO.timestamp + 1,
                ),
                replace(GALILEO, market_id=4, name="Unknown", type=""),
                replace(SOL, address=2, name="Elsewhere"),
                replace(
                    GALILEO,
                    market_id=5,
                    system_address=2,
                    system_name="Elsewhere",
                    name="Ground",
                    type="Ocellus",
                ),
            ]
        )
        store.close()
        cls.app = server(market_database_file=cls.database)

    def lookup(self, entries):
        return self.app.state.link_handlers[REQUEST_STATION_TYPES](
            {"stations": entries}
        )

    def test_surface_orbital_unknown_and_case_insensitive_names(self):
        with TestClient(self.app) as client:
            response = client.get(
                "/api/station-types",
                params=[
                    ("access_token", TOKEN),
                    ("system", "sOL"),
                    ("station", "gROUND"),
                    ("system", "Sol"),
                    ("station", "Galileo"),
                    ("system", "Sol"),
                    ("station", "Missing"),
                    ("system", "Sol"),
                    ("station", "Unknown"),
                    ("system", "Elsewhere"),
                    ("station", "Ground"),
                ],
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "stations": [
                    {
                        "system": "sOL",
                        "station": "gROUND",
                        "type": "OnFootSettlement",
                        "is_surface": True,
                    },
                    {
                        "system": "Sol",
                        "station": "Galileo",
                        "type": "Ocellus",
                        "is_surface": False,
                    },
                    {
                        "system": "Elsewhere",
                        "station": "Ground",
                        "type": "Ocellus",
                        "is_surface": False,
                    },
                ]
            },
        )

    def test_missing_database_and_empty_request_return_no_stations(self):
        for database in (None, Path(self.tmp.name) / "missing.sqlite3"):
            with self.subTest(database=database):
                app = server(market_database_file=database)
                reply = app.state.link_handlers[REQUEST_STATION_TYPES](
                    {"stations": [{"system": "Sol", "station": "Ground"}]}
                )
                self.assertEqual((reply.status, reply.body), (200, {"stations": []}))
        self.assertEqual(self.lookup([]).body, {"stations": []})

    def test_bad_link_bodies_and_unpaired_queries_are_rejected_and_auth_is_required(
        self,
    ):
        handler = self.app.state.link_handlers[REQUEST_STATION_TYPES]
        for body in (
            None,
            [],
            {},
            {"stations": "Sol"},
            {"stations": [None]},
            {"stations": [{"system": "Sol"}]},
            {"stations": [{"system": 1, "station": "Ground"}]},
        ):
            with self.subTest(body=body):
                self.assertEqual(handler(body).status, 400)
        with TestClient(self.app) as client:
            self.assertEqual(client.get("/api/station-types").status_code, 401)
            self.assertEqual(
                client.get(
                    "/api/station-types",
                    params={"access_token": TOKEN, "system": "Sol"},
                ).status_code,
                400,
            )

    def test_http_and_link_requests_are_capped_at_200_pairs(self):
        entry = {"system": "Sol", "station": "Ground"}
        self.assertEqual(len(self.lookup([entry] * 201).body["stations"]), 200)
        with TestClient(self.app) as client:
            response = client.get(
                "/api/station-types",
                params=[("access_token", TOKEN)]
                + [("system", "Sol"), ("station", "Ground")] * 201,
            )
        self.assertEqual(len(response.json()["stations"]), 200)

    def test_invalid_database_returns_service_unavailable(self):
        database = Path(self.tmp.name) / "broken.sqlite3"
        database.write_bytes(b"not sqlite")
        app = server(market_database_file=database)
        reply = app.state.link_handlers[REQUEST_STATION_TYPES](
            {"stations": [{"system": "Sol", "station": "Ground"}]}
        )
        self.assertEqual(reply.status, 503)
        self.assertIn("Cannot read the market database", reply.body["detail"])

    def test_peer_uses_hub_database_and_reports_link_loss(self):
        network = rig(self)
        hub = server(market_database_file=self.database, hub_side=network.hub_side())
        network.handlers.update(hub.state.link_handlers)
        network.attach()
        with TestClient(server(peer_link=network.peer)) as client:
            params = {
                "access_token": TOKEN,
                "system": "Sol",
                "station": "Ground",
                "node": "another-node",
            }
            response = client.get("/api/station-types", params=params)
            network.drop(network.links[-1])
            down = client.get("/api/station-types", params=params)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "hub": "Home",
                "stations": [
                    {
                        "system": "Sol",
                        "station": "Ground",
                        "type": "OnFootSettlement",
                        "is_surface": True,
                    },
                ],
            },
        )
        self.assertEqual(down.status_code, 502)

"""Carrier management HTTP and hub-link contract, independent of the model implementation."""

import os
import sqlite3
import unittest
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from edcr.control_room.server import markets_api as server_app
from edcr.control_room.server import pages as server_pages
from edcr.hub.protocol import REQUEST_CARRIER_TARGETS, HubUnreachable, LinkReply
from tests.shared_loop import TestClient
from tests.test_control_room_server import _base_data_read_model
from tests.test_hub import PEER_NODE, TOKEN, server


@dataclass(frozen=True)
class Target:
    label: str
    system: str
    distance_ly: float | None
    tritium: int | None
    warnings: tuple[str, ...]
    reason: str | None


@dataclass(frozen=True)
class Carrier:
    carrier_id: int
    system: str | None


class Peer:
    hello = PEER_NODE
    hub_label = "Home"
    request_timeout_s = 1.0

    def __init__(self, answer):
        self.answer = answer
        self.requests = []

    def request(self, kind, body, *, timeout_s):
        self.requests.append((kind, body))
        return self.answer(body)


class CarrierServerTests(unittest.TestCase):
    def test_peer_forwards_supplied_targets_in_order_and_reports_hub_failure(self):
        peer = Peer(
            lambda body: LinkReply(200, {"carriers": [{"carrier_id": 7, **body}]})
        )
        with TestClient(server(peer_link=peer)) as client:
            self.assertEqual(
                client.get("/api/fleet-carrier-targets?current=Sol").status_code, 401
            )
            response = client.get(
                "/api/fleet-carrier-targets",
                params={
                    "access_token": TOKEN,
                    "haul_to": "Achenar",
                    "haul_from": " ",
                    "current": "Sol",
                    "node": "remote",
                },
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["hub"], "Home")
            targets = [
                {"label": "current", "system": "Sol"},
                {"label": "haul_to", "system": "Achenar"},
            ]
            self.assertEqual(response.json()["carriers"][0]["targets"], targets)
            self.assertEqual(
                peer.requests, [(REQUEST_CARRIER_TARGETS, {"targets": targets})]
            )
            client.get("/api/fleet-carrier-targets", params={"access_token": TOKEN})
            self.assertEqual(peer.requests[-1][1], {"targets": []})

            def offline(body):
                raise HubUnreachable("link down")

            peer.answer = offline
            self.assertEqual(
                client.get(
                    "/api/fleet-carrier-targets", params={"access_token": TOKEN}
                ).status_code,
                502,
            )

    def test_hub_uses_its_stores_even_when_viewing_a_peer(self):
        with TemporaryDirectory() as tmp:
            journal = Path(tmp) / "journal.db"
            market = Path(tmp) / "market.db"
            for path in (journal, market):
                sqlite3.connect(path).close()
            reads = []

            def read_coords(journal_db, market_db, names):
                reads.append(
                    (
                        os.path.realpath(
                            journal_db.execute("PRAGMA database_list").fetchone()[2]
                        ),
                        None
                        if market_db is None
                        else os.path.realpath(
                            market_db.execute("PRAGMA database_list").fetchone()[2]
                        ),
                        names,
                    )
                )
                return {"SOL": (0, 0, 0), "achenar": (3, 4, 0)}

            def target(label, system, *, carrier, carrier_coords, target_coords):
                self.assertEqual(carrier_coords, (0, 0, 0))
                self.assertEqual(target_coords, (3, 4, 0))
                return Target(label, system, 5.0, 6, ("warning from model",), None)

            with (
                patch.object(
                    server_app, "read_carrier_positions", lambda db: [Carrier(7, "Sol")]
                ),
                patch.object(
                    server_app.fleet_carrier,
                    "read_system_coords",
                    read_coords,
                    create=True,
                ),
                patch.object(
                    server_app.fleet_carrier, "jump_target", target, create=True
                ),
            ):
                for market_path in (market, Path(tmp) / "missing.db", None):
                    app = server(
                        journal_events_file=journal, market_database_file=market_path
                    )
                    with TestClient(app) as client:
                        response = client.get(
                            "/api/fleet-carrier-targets",
                            params={
                                "access_token": TOKEN,
                                "current": "Achenar",
                                "haul_from": "Achenar",
                                "haul_to": "Achenar",
                                "node": "offline-peer",
                            },
                        )
                    self.assertEqual(response.status_code, 200)
                    [carrier] = response.json()["carriers"]
                    self.assertEqual(carrier["carrier_id"], 7)
                    self.assertEqual(
                        [t["label"] for t in carrier["targets"]],
                        ["current", "haul_from", "haul_to"],
                    )
                    self.assertEqual(
                        carrier["targets"][0],
                        {
                            "label": "current",
                            "system": "Achenar",
                            "distance_ly": 5.0,
                            "tritium": 6,
                            "warnings": ["warning from model"],
                            "reason": None,
                        },
                    )
                self.assertEqual(
                    [r[1] for r in reads], [os.path.realpath(market), None, None]
                )
                self.assertTrue(all(r[0] == os.path.realpath(journal) for r in reads))
                self.assertEqual(reads[0][2], ["Sol", "Achenar", "Achenar", "Achenar"])

    def test_missing_journal_empty_targets_invalid_requests_and_database_errors(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "events.db"
            handler = server(journal_events_file=path).state.link_handlers[
                REQUEST_CARRIER_TARGETS
            ]
            self.assertEqual(handler({"targets": []}).body, {"carriers": []})
            for body in (
                None,
                {},
                {"targets": "Sol"},
                {"targets": [None]},
                {"targets": [{"label": "other", "system": "Sol"}]},
                {"targets": [{"label": "current", "system": ""}]},
            ):
                self.assertEqual(handler(body).status, 400)
            path.write_text("not sqlite", encoding="utf-8")
            reply = handler({"targets": []})
            self.assertEqual(reply.status, 503)
            self.assertIn("detail", reply.body)

    def test_management_page_and_script_are_served(self):
        # Part C owns the real assets; temporary content checks this server's routing contract.
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            html = root / "fc-management.html"
            html.write_text(
                "<html>Carrier __CONTROL_ROOM_WEB_CONFIG__</html>", encoding="utf-8"
            )
            (root / "fc-management.js").write_text(
                "/* carrier management */", encoding="utf-8"
            )
            with (
                patch.object(server_pages, "_FC_MANAGEMENT_WEB_PATH", html),
                patch.object(server_pages, "_HAUL_WEB_ASSET_DIR", root),
                TestClient(server(data_provider=_base_data_read_model)) as client,
            ):
                page = client.get("/fleet-carrier")
                script = client.get("/assets/fc-management.js")
            self.assertEqual(page.status_code, 200)
            self.assertIn("Carrier", page.text)
            self.assertEqual(page.headers["cache-control"], "no-store")
            self.assertEqual(script.status_code, 200)
            self.assertIn("text/javascript", script.headers["content-type"])
            self.assertEqual(script.text, "/* carrier management */")

from __future__ import annotations

import asyncio
import json
import sqlite3
import unittest
import warnings
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

from tests.fixtures.eddn import unexpected_eddn_start

warnings.filterwarnings(
    "ignore",
    message=r"Using `httpx` with `starlette\.testclient` is deprecated; install `httpx2` instead\.",
)

from starlette.websockets import WebSocketDisconnect

from edcr.config import ConfigError, load_config, with_hub_role
from edcr.control_room.models import ShipState
from edcr.control_room.server.app import build_observer_server_app
from edcr.control_room.server.auth import SharedAccessTokenAuth
from edcr.control_room.server.broker import InMemoryObserverSessionBroker
from edcr.control_room.server.session_ws import _handle_session_message_async
from edcr.eddn.messages import CarrierName, CarrierSighting, StationInfo, SystemPosition
from edcr.eddn.route_query import parse_route_query, resolve_route_params
from edcr.eddn.routes import TimeModel
from edcr.eddn.store import EddnStore
from edcr.hub.history import CentralHistory, HubRuns
from edcr.hub.nodes import (
    BadItem,
    HubLinkSession,
    HubSide,
    NodeRegistry,
    store_link_item,
)
from edcr.hub.outbox import Outbox
from edcr.hub.peer import NodeHello, PeerLink, load_node_id, peer_link_url
from edcr.hub.protocol import (
    REQUEST_EDDN_STATUS,
    HubUnreachable,
    LinkClosed,
    LinkReply,
    decode_update,
    encode_update,
)
from edcr.hub.relay import HubRelay
from edcr.hub.voice import HubVoice, node_muter
from edcr.inara.trade_routes import TradeRoute, TradeRouteSearchResult
from edcr.journal_store import JournalLine, JournalStore
from edcr.journal_sync import JournalBatch, SyncPosition, read_batches
from edcr.recent_markets import (
    MarketSnapshot,
    save_recent_markets,
    snapshot_entry,
    snapshot_from_market_json,
)
from edcr.trip_time_fit import TripTimeModels
from tests.shared_loop import TestClient
from tests.test_eddn import memory_store, prices

TOKEN = "page-token"
HUB_TOKEN = "hub-token"
HUB_URL = "http://hub.local:8765"
NOW = 1794387600.0  # 2026-11-11T09:00:00Z
HUB_NODE = NodeHello(node_id="hub-node", name="Home", version="1.0.0")
PEER_NODE = NodeHello(node_id="peer-node", name="Deck", version="1.0.0")
SOL = SystemPosition(
    address=10477373803, name="Sol", x=0.0, y=0.0, z=0.0, timestamp=NOW - 60
)
GALILEO = StationInfo(
    market_id=128016640,
    system_address=10477373803,
    system_name="Sol",
    name="Galileo",
    type="Ocellus",
    dist_ls=505.0,
    max_pad="L",
    timestamp=NOW - 60,
)


class FakeClock:
    """Wall-clock seconds that move only when a test calls `advance`."""

    def __init__(self, now: float = NOW) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def setUpModule() -> None:
    from tests.fixtures.timezone import use_utc_timezone

    use_utc_timezone("edcr.control_room.server.session_ws")


def market(
    timestamp: str = "2026-11-10T14:00:00Z",
    market_id: int = 3229359104,
    station: str = "Galileo",
    system: str = "Sol",
    sell_gold: int = 9400,
) -> MarketSnapshot:
    snapshot = snapshot_from_market_json(
        {
            "timestamp": timestamp,
            "MarketID": market_id,
            "StationName": station,
            "StarSystem": system,
            "StationType": "Ocellus",
            "Items": [
                {
                    "Name": "$gold_name;",
                    "BuyPrice": 9500,
                    "SellPrice": sell_gold,
                    "Stock": 700,
                    "Demand": 900,
                }
            ],
        }
    )
    assert snapshot is not None
    return snapshot


def haul_run(
    ended_at: str,
    *,
    ship_id: int | None = 7,
    station_1: str = "Galileo",
    station_2: str = "Abraham",
    profit: int = 2_000_000,
    status: str = "completed",
) -> dict[str, Any]:
    row: dict[str, Any] = {
        "schema": 1,
        "kind": "two_way",
        "status": status,
        "started_at": "2026-11-10T08:00:00Z",
        "ended_at": ended_at,
        "duration_s": 1800.0,
        "cost": 1_000_000,
        "revenue": 1_000_000 + profit,
        "profit": profit,
        "legs": [],
        "route": {
            "station_1": station_1,
            "system_1": "Sol",
            "station_2": station_2,
            "system_2": "Sol",
        },
    }
    if ship_id is not None:
        row["ship"] = {
            "id": ship_id,
            "type": "cutter",
            "name": f"Ship {ship_id}",
            "laden_jump_range_ly": 20.0,
        }
    return row


@dataclass(frozen=True)
class Ledger:
    """Stands in for the journal trade ledger."""

    available: bool
    profit: int


def write_runs(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def memory_outbox() -> Outbox:
    return Outbox(sqlite3.connect(":memory:", check_same_thread=False), now=NOW)


def ship_data(system: str = "Sol", cargo_capacity: int = 784) -> object:
    return SimpleNamespace(ship=ShipState(system=system, cargo_capacity=cargo_capacity))


def server(**options: object):
    options.setdefault("start_eddn", unexpected_eddn_start)
    options.setdefault("data_provider", ship_data)
    options.setdefault("broker", InMemoryObserverSessionBroker())
    options.setdefault("command_handler", None)
    return build_observer_server_app(
        export_market_db=None,
        import_market_db=None,
        auth=SharedAccessTokenAuth(TOKEN),
        **options,
    )


def roundtrip(frame: Any) -> Any:
    """What the other end reads: frames must survive JSON."""
    return json.loads(json.dumps(frame))


class QuietRelay:
    """A peer relay for tests that do not look at hub pages."""

    def link_up(self, send: Callable[[dict[str, Any]], None]) -> None:
        pass

    def link_down(self) -> None:
        pass

    def on_frame(self, frame: dict[str, Any]) -> None:
        pass


class Loopback:
    """An in-memory link: the hub session answers inside `send`, straight into the peer."""

    def __init__(self, peer: PeerLink) -> None:
        self.peer = peer
        self.session: HubLinkSession
        self.sent: list[dict[str, Any]] = []
        self.up = True
        self.closed = False
        # Frames `receive` hands out before the link reports itself closed.
        self.incoming: list[dict[str, Any] | None] = []

    def send(self, frame: dict[str, Any]) -> None:
        if not self.up:
            raise LinkClosed("cable pulled")
        self.sent.append(roundtrip(frame))
        for reply in self.session.receive(roundtrip(frame)):
            self.peer.on_frame(roundtrip(reply))

    def down(self, frame: dict[str, Any]) -> None:
        """The hub sends a frame of its own (a relay frame) down to the peer."""
        if not self.up:
            raise LinkClosed("cable pulled")
        self.peer.on_frame(roundtrip(frame))

    def receive(self, timeout_s: float) -> dict[str, Any] | None:
        if self.incoming:
            return self.incoming.pop(0)
        raise LinkClosed("closed by the test")

    def close(self) -> None:
        self.closed = True


class Rig:
    """A hub (registry, store, link session) and a peer, joined by `Loopback` links."""

    def __init__(
        self,
        *,
        handlers: dict[str, Callable[[Any], LinkReply]] | None = None,
        store_item: Callable[[NodeHello, str, Any], None] | None = None,
        peer_relay: Any = None,
    ) -> None:
        self.clock = FakeClock()
        self.store = memory_store()
        self.hub_logs: list[str] = []
        self.peer_logs: list[str] = []
        self.registry = NodeRegistry(HUB_NODE, self.clock)
        self.tmp = TemporaryDirectory()
        self.tmp_path = Path(self.tmp.name)
        self.hub_runs = HubRuns.open(
            Path(self.tmp.name) / "hub_runs.jsonl", self.hub_logs.append
        )
        self.journal = JournalStore(sqlite3.connect(":memory:"))
        # The hub's own game's runs, which join the central view under its node id.
        self.own_runs = Path(self.tmp.name) / "own_runs.jsonl"
        self.history = CentralHistory(
            local=HUB_NODE, local_file=self.own_runs, runs=self.hub_runs
        )
        # The markets the hub listed on its Markets page.
        self.recorded_markets: list[Any] = []
        self.store_item = store_item or store_link_item(
            self.store,
            self.hub_runs,
            self.journal,
            self.recorded_markets.append,
            self.hub_logs.append,
        )
        self.handlers = handlers or {}
        self.outbox = memory_outbox()
        self.relay = HubRelay(
            log=self.hub_logs.append, read_timeout_s=10.0, slow_read_timeout_s=60.0
        )
        # What the hub speakers said, and the WAVs Piper made (bytes of the text, so tests read them).
        self.spoken: list[str] = []
        # Each mute the hub set on its own game.
        self.hub_mutes: list[bool] = []
        self.voice = HubVoice(
            local_node_id=HUB_NODE.node_id,
            settings_file=Path(self.tmp.name) / "voice.json",
            speak=lambda text: self.spoken.append(text) is None,
            synthesize=lambda text: f"WAV {text}".encode(),
            names=lambda node_id: (
                HUB_NODE.name
                if node_id == HUB_NODE.node_id
                else self.relay.name(node_id)
            ),
            set_muted=node_muter(
                HUB_NODE.node_id, self.hub_mutes.append, self.relay.send
            ),
            run_in_background=lambda work: work(),
            log=self.hub_logs.append,
        )
        self.peer = PeerLink(
            hello=PEER_NODE,
            hub_url=lambda: HUB_URL,
            outbox=self.outbox,
            relay=peer_relay or QuietRelay(),
            connect=self.connect,
            accept_hub=lambda hub_id, name, url: self.refuse_hub,
            now=self.clock,
            log=self.peer_logs.append,
            heartbeat_s=30.0,
            request_timeout_s=10.0,
            search_timeout_s=180.0,
        )
        self.links: list[Loopback] = []
        # What `accept_hub` answers on welcome: "" links, anything else refuses the hub.
        self.refuse_hub = ""

    def connect(self) -> Loopback:
        link = Loopback(self.peer)
        link.session = HubLinkSession(
            registry=self.registry,
            store_item=self.store_item,
            handlers=self.handlers,
            relay=self.relay,
            callout=self.voice.callout,
            linked=self.voice.node_linked,
            send=link.down,
            log=self.hub_logs.append,
        )
        self.links.append(link)
        return link

    def hub_side(self) -> HubSide:
        return HubSide(
            self.registry,
            self.store_item,
            HUB_TOKEN,
            self.history,
            self.relay,
            self.voice,
        )

    def attach(self) -> Loopback:
        link = self.connect()
        self.peer.attach(link)
        return link

    def drop(self, link: Loopback) -> None:
        link.up = False
        self.peer.detach(link, "cable pulled")
        link.session.close()

    def close(self) -> None:
        self.store.close()
        self.outbox.close()
        self.tmp.cleanup()


def rig(test: unittest.TestCase, **options: Any) -> Rig:
    made = Rig(**options)
    test.addCleanup(made.close)
    return made


class HubConfigTests(unittest.TestCase):
    def test_roles_names_and_tokens_are_validated(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            path.write_text("", encoding="utf-8")
            hub = load_config(path).hub
            self.assertEqual(
                (hub.role, hub.owns_data, hub.enabled, hub.name),
                ("standalone", True, False, ""),
            )
            self.assertEqual(
                (hub.outbox_file, hub.runs_file),
                (
                    Path(".control_room_hub_outbox.sqlite3"),
                    Path(".control_room_hub_runs.jsonl"),
                ),
            )
            self.assertEqual(
                (hub.timeout_s, hub.search_timeout_s, hub.heartbeat_s),
                (10.0, 180.0, 30.0),
            )

            path.write_text(
                '[hub]\nrole = "Hub"\ntoken = "t"\nname = " Home "\n', encoding="utf-8"
            )
            hub = load_config(path).hub
            self.assertEqual(
                (hub.role, hub.owns_data, hub.enabled, hub.name),
                ("hub", True, False, "Home"),
            )
            path.write_text(
                '[hub]\nrole = "peer"\nurl = "http://192.168.1.20:8765/"\ntoken = "t"\n'
                "outbox_file = 'q/outbox.sqlite3'\n",
                encoding="utf-8",
            )
            hub = load_config(path).hub
            self.assertEqual(
                (hub.url, hub.owns_data, hub.enabled, hub.outbox_file),
                ("http://192.168.1.20:8765", False, True, Path("q") / "outbox.sqlite3"),
            )
            # No url: the peer still links, to the hub it finds on the LAN.
            path.write_text('[hub]\nrole = "peer"\ntoken = "t"\n', encoding="utf-8")
            self.assertEqual(
                (load_config(path).hub.url, load_config(path).hub.enabled), ("", True)
            )

            for text, key in (
                ('[hub]\nrole = "server"\n', "hub.role"),
                ('[hub]\nurl = "http://192.168.1.20:8765"\n', "hub.url"),
                (
                    '[hub]\nrole = "peer"\nurl = "192.168.1.20"\ntoken = "t"\n',
                    "hub.url",
                ),
                ('[hub]\nrole = "hub"\n', "hub.token"),
                (
                    '[hub]\nrole = "peer"\nurl = "http://192.168.1.20:8765"\n',
                    "hub.token",
                ),
                ('[hub]\nrole = "peer"\n', "hub.token"),
                ("[hub]\ntimeout_s = 0\n", "hub.timeout_s"),
                ("[hub]\nheartbeat_s = -1\n", "hub.heartbeat_s"),
            ):
                with self.subTest(text=text):
                    path.write_text(text, encoding="utf-8")
                    with self.assertRaisesRegex(ConfigError, key):
                        load_config(path)

    def test_hub_and_peer_commands_set_the_role_and_fall_back_to_the_web_token(
        self,
    ) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            path.write_text("", encoding="utf-8")
            hub = with_hub_role(load_config(path), "hub", "edcr").hub
            self.assertEqual((hub.role, hub.token), ("hub", "edcr"))
            # A config token wins, and a config role is overridden.
            path.write_text('[hub]\nrole = "hub"\ntoken = "t"\n', encoding="utf-8")
            peer = with_hub_role(load_config(path), "peer", "edcr").hub
            self.assertEqual((peer.role, peer.token, peer.enabled), ("peer", "t", True))
            # A url only a peer uses still fails as a hub.
            path.write_text(
                '[hub]\nrole = "peer"\nurl = "http://192.168.1.20:8765"\ntoken = "t"\n',
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ConfigError, "hub.url"):
                with_hub_role(load_config(path), "hub", "edcr")

    def test_node_id_is_made_once_and_kept(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / ".control_room_node_id"
            ids = iter(["first", "second"])
            self.assertEqual(load_node_id(path, lambda: next(ids)), "first")
            self.assertEqual(load_node_id(path, lambda: next(ids)), "first")
            self.assertEqual(path.read_text(encoding="utf-8"), "first\n")

    def test_link_url_follows_the_hub_scheme(self) -> None:
        self.assertEqual(
            peer_link_url("http://hub.local:8765"), "ws://hub.local:8765/api/peer-link"
        )
        self.assertEqual(
            peer_link_url("https://hub.local"), "wss://hub.local/api/peer-link"
        )


class OutboxTests(unittest.TestCase):
    def test_items_keep_their_order_survive_a_restart_and_a_key_queues_once(
        self,
    ) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "outbox" / "hub.sqlite3"
            outbox = Outbox.open(path, now=NOW)
            first = outbox.add("market", {"n": 1}, key="a", now=NOW)
            second = outbox.add("station_facts", {"n": 2}, key="b", now=NOW)
            self.assertIsNone(outbox.add("market", {"n": 1}, key="a", now=NOW))
            outbox.close()

            # Closed before the directory goes: Windows cannot delete an open SQLite file.
            outbox = Outbox.open(path, now=NOW + 86400)
            try:
                self.assertEqual(
                    [
                        (item.seq, item.kind, item.body)
                        for item in outbox.pending(after=0)
                    ],
                    [(first, "market", {"n": 1}), (second, "station_facts", {"n": 2})],
                )
                outbox.remove(first)
                self.assertEqual(
                    [item.seq for item in outbox.pending(after=0)], [second]
                )
                self.assertEqual(outbox.pending(after=second), [])
                self.assertEqual(outbox.count(), 1)
            finally:
                outbox.close()

    def test_old_keys_are_forgotten_after_thirty_days_but_haul_run_keys_never(
        self,
    ) -> None:
        outbox = memory_outbox()
        self.addCleanup(outbox.close)
        outbox.add("market", {}, key="a", now=NOW)
        outbox.add("haul_run", {}, key="run", now=NOW, forever=True)
        later = NOW + 365 * 86400
        reopened = Outbox(outbox._db, now=later)
        self.assertIsNotNone(reopened.add("market", {}, key="a", now=later))
        self.assertIsNone(
            reopened.add("haul_run", {}, key="run", now=later, forever=True)
        )


class LinkTests(unittest.TestCase):
    def test_hello_registers_the_peer_and_a_drop_keeps_it_listed_offline(self) -> None:
        r = rig(self)
        link = r.attach()
        status = r.peer.status()
        self.assertEqual(
            (status["connected"], status["hub_name"], status["hub_version"]),
            (True, "Home", "1.0.0"),
        )
        self.assertEqual(
            link.sent[0],
            {
                "type": "hello",
                "node_id": "peer-node",
                "name": "Deck",
                "version": "1.0.0",
            },
        )
        self.assertEqual(
            [(n["name"], n["local"], n["connected"]) for n in r.registry.nodes()],
            [("Home", True, True), ("Deck", False, True)],
        )
        self.assertEqual(r.registry.connected_peers(), 1)

        r.clock.advance(90)
        r.drop(link)
        deck = r.registry.nodes()[1]
        self.assertEqual(
            (deck["connected"], deck["last_contact_at"]),
            (False, "2026-11-11T09:00:00Z"),
        )
        self.assertEqual(
            r.registry.nodes()[0]["last_contact_at"], "2026-11-11T09:01:30Z"
        )
        self.assertEqual(r.peer.status()["connected"], False)
        self.assertEqual(r.peer.status()["last_error"], "cable pulled")
        self.assertEqual(
            r.hub_logs,
            [
                "Peer Deck connected (node peer-node, version 1.0.0)",
                "Peer Deck disconnected",
            ],
        )
        self.assertEqual(
            r.peer_logs,
            [
                "Hub link up: Home (hub.local:8765); sending 0 queued item(s)",
                "Hub link to Home lost: cable pulled; redialling",
            ],
        )

    def test_a_replaced_connection_closing_late_leaves_the_node_online(self) -> None:
        r = rig(self)
        old = r.connect()
        old.session.receive({"type": "hello", "node_id": "peer-node", "name": "Deck"})
        r.attach()
        old.session.close()
        self.assertTrue(r.registry.nodes()[1]["connected"])

    def test_the_hub_refuses_peers_without_hello_or_with_its_own_node_id(self) -> None:
        r = rig(self)
        for frames, detail in (
            ([{"type": "ping"}], "say hello first"),
            ([{"type": "hello", "node_id": " "}], "hello needs a node_id"),
            (
                [{"type": "hello", "node_id": "hub-node"}],
                "this peer has the hub's own node id",
            ),
            ([[1, 2]], "frames must be JSON objects"),
        ):
            with self.subTest(detail=detail):
                session = r.connect().session
                [reply] = session.receive(frames[0])
                self.assertEqual(reply["type"], "error")
                self.assertIn(detail, reply["detail"])
                self.assertTrue(session.closed)
        self.assertEqual(len(r.registry.nodes()), 1)

    def test_a_refused_hello_ends_the_connection_with_the_reason(self) -> None:
        r = rig(self)
        r.peer.hello = HUB_NODE
        link = r.connect()
        self.assertFalse(r.peer.serve(link))
        self.assertTrue(link.closed)
        self.assertIn("own node id", r.peer.status()["last_error"])

    def test_a_journal_carrier_batch_goes_up_whole(self) -> None:
        r = rig(self)
        # One batch shares its timestamp, so the outbox tells its items apart by callsign.
        r.peer.enqueue_station_facts(
            [
                CarrierSighting(
                    callsign=callsign,
                    system_address=4207155286746,
                    timestamp=1.0,
                    complete=True,
                )
                for callsign in ("Q8N-BVT", "K9N-54Y")
            ]
        )
        self.assertEqual(r.peer.status()["outbox_pending"], 2)
        r.attach()
        self.assertEqual(
            r.store._db.execute(
                "SELECT callsign FROM carrier_seen ORDER BY callsign"
            ).fetchall(),
            [("K9N-54Y",), ("Q8N-BVT",)],
        )

    def test_outbox_drains_in_order_on_connect_and_new_items_go_out_at_once(
        self,
    ) -> None:
        r = rig(self)
        r.peer.enqueue_markets(
            (
                market("2026-11-10T14:00:00Z"),
                market("2026-11-10T13:00:00Z", 1, "Abraham"),
            )
        )
        r.peer.enqueue_station_facts([SOL, GALILEO])
        r.peer.enqueue_station_facts([SOL])  # the journal replay at the next start
        self.assertEqual(r.peer.status()["outbox_pending"], 4)

        link = r.attach()
        self.assertEqual(
            [(f["type"], f.get("kind")) for f in link.sent[1:]],
            [
                ("item", "market"),
                ("item", "market"),
                ("item", "station_facts"),
                ("item", "station_facts"),
            ],
        )
        self.assertEqual(r.outbox.count(), 0)
        self.assertEqual(r.store.counts().markets, 2)
        self.assertEqual((r.store.counts().systems, r.store.counts().stations), (1, 1))

        r.peer.enqueue_market(market("2026-11-10T15:00:00Z", sell_gold=9900))
        self.assertEqual(link.sent[-1]["type"], "item")
        self.assertEqual(r.outbox.count(), 0)
        self.assertEqual(prices(r.store)[-1][3], 9900)
        self.assertEqual(
            r.peer_logs[0],
            "Hub link up: Home (hub.local:8765); sending 4 queued item(s)",
        )

    def test_items_wait_while_the_hub_is_away_and_a_failed_store_is_sent_again_next_time(
        self,
    ) -> None:
        failures = [sqlite3.OperationalError("database is locked")]
        r = rig(self)
        real_store = r.store_item

        def flaky_store(node: NodeHello, kind: str, body: Any) -> None:
            if failures:
                raise failures.pop()
            real_store(node, kind, body)

        r.store_item = flaky_store
        link = r.attach()
        r.drop(link)
        r.peer.enqueue_market(market())
        self.assertEqual(r.outbox.count(), 1)

        r.attach()
        self.assertEqual(r.outbox.count(), 1)  # nacked: kept
        self.assertIn(
            "could not store outbox item 1: database is locked", r.peer_logs[-1]
        )
        r.attach()
        self.assertEqual((r.outbox.count(), r.store.counts().markets), (0, 1))

    def test_hub_stores_idempotently_newest_wins_and_drops_bad_items(self) -> None:
        store = memory_store()
        self.addCleanup(store.close)
        logs: list[str] = []
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        listed: list[Any] = []
        store_item = store_link_item(
            store,
            HubRuns.open(Path(tmp.name) / "runs.jsonl", logs.append),
            JournalStore(sqlite3.connect(":memory:")),
            listed.append,
            logs.append,
        )
        newer = market("2026-11-10T15:00:00Z", sell_gold=9900)
        store_item(PEER_NODE, "market", roundtrip(snapshot_entry(newer)))
        store_item(PEER_NODE, "market", roundtrip(snapshot_entry(newer)))
        store_item(
            PEER_NODE,
            "market",
            roundtrip(snapshot_entry(market("2026-11-10T14:00:00Z"))),
        )
        store_item(PEER_NODE, "station_facts", roundtrip(encode_update(GALILEO)))
        older = replace(GALILEO, type="Coriolis", timestamp=NOW - 600)
        store_item(PEER_NODE, "station_facts", roundtrip(encode_update(older)))

        self.assertEqual(prices(store), [(3229359104, "gold", 9500, 9900, 700, 900)])
        self.assertEqual(
            store._db.execute("SELECT type FROM station").fetchall(), [("Ocellus",)]
        )
        self.assertEqual(
            logs,
            [
                "Market DB peer market Galileo: written",
                "Market DB peer market Galileo: already in the DB",
                "Market DB peer market Galileo: already in the DB",
            ],
        )
        # Every market is also offered to the Markets page list, which keeps the newest per station.
        self.assertEqual(
            [snapshot.timestamp for snapshot in listed],
            ["2026-11-10T15:00:00Z", "2026-11-10T15:00:00Z", "2026-11-10T14:00:00Z"],
        )
        for kind, body in (
            ("market", {"station": "x"}),
            ("station_facts", {"kind": "planet"}),
            ("haul_run", {"schema": 1}),
            ("haul_run", [1]),
        ):
            with self.subTest(kind=kind), self.assertRaises(BadItem):
                store_item(PEER_NODE, kind, body)
        # A kind this hub does not know yet comes from a newer peer: refused, not dropped, so it is sent again.
        with self.assertRaises(LookupError) as raised:
            store_item(PEER_NODE, "ship", {})
        self.assertNotIsInstance(raised.exception, BadItem)

    def test_journal_lines_go_up_through_the_outbox_and_land_under_the_peers_node_id(
        self,
    ) -> None:
        r = rig(self)
        journals = r.tmp_path / "journals"
        journals.mkdir()
        name = "Journal.2026-11-10T080000.01.log"
        (journals / name).write_text(
            "".join(
                json.dumps({"timestamp": f"2026-11-10T08:00:0{i}Z", "event": event})
                + "\n"
                for i, event in enumerate(
                    ["Fileheader", "ReceiveText", "Undocked", "FSDJump", "Docked"]
                )
            ),
            encoding="utf-8",
        )
        # The backfill queues while the hub is away, in batches.
        for batch in read_batches(journals, {}, batch_lines=2):
            r.peer.enqueue_journal(batch)
        self.assertEqual(r.outbox.count(), 2)
        link = r.attach()
        self.assertEqual(
            [f.get("kind") for f in link.sent[1:]], ["journal_events", "journal_events"]
        )
        self.assertEqual(r.outbox.count(), 0)
        stored = r.journal._db.execute(
            "SELECT node_id, line, event FROM journal_event ORDER BY line"
        ).fetchall()
        self.assertEqual(
            stored,
            [
                (PEER_NODE.node_id, 1, "Fileheader"),
                (PEER_NODE.node_id, 3, "Undocked"),
                (PEER_NODE.node_id, 4, "FSDJump"),
                (PEER_NODE.node_id, 5, "Docked"),
            ],
        )
        # A batch queued again (its sync state lost) is not sent twice.
        r.peer.enqueue_journal(next(read_batches(journals, {}, batch_lines=2)))
        self.assertEqual(len(link.sent), 3)
        for body in (
            {"file": "notes.txt", "lines": []},
            {"file": name, "lines": [["1", "{}"]]},
            [name],
        ):
            with self.subTest(body=body), self.assertRaises(BadItem):
                r.store_item(PEER_NODE, "journal_events", body)

    def test_journal_batch_that_cannot_be_queued_raises_so_the_sync_retries(
        self,
    ) -> None:
        r = rig(self)
        r.outbox._db.close()
        batch = JournalBatch(
            "Journal.2026-11-10T080000.01.log", (), SyncPosition(1, 10)
        )
        with self.assertRaises(OSError):
            r.peer.enqueue_journal(batch)

    def test_finished_runs_go_up_once_and_join_the_hubs_own_under_its_node_id(
        self,
    ) -> None:
        r = rig(self)
        first, second = (
            haul_run("2026-11-10T09:00:00Z"),
            haul_run("2026-11-10T10:00:00Z", status="aborted"),
        )
        # The first start with a link backfills the whole file while the hub is away.
        r.peer.enqueue_runs([first, second])
        self.assertEqual(r.outbox.count(), 2)
        link = r.attach()
        self.assertEqual(
            [f.get("kind") for f in link.sent[1:]], ["haul_run", "haul_run"]
        )
        self.assertEqual(r.outbox.count(), 0)

        # Every later start and file change rescans the file: only the new run goes up.
        third = haul_run("2026-11-10T11:00:00Z")
        r.peer.enqueue_runs([first, second, third])
        self.assertEqual(len(link.sent), 4)
        # A run delivered twice (its ack lost) is stored once.
        r.peer._enqueue("haul_run", first, key="replayed")
        write_runs(r.own_runs, [haul_run("2026-11-10T09:00:00Z")])

        rows, skipped = r.history.rows()
        self.assertEqual(skipped, 0)
        self.assertEqual(
            [(row["node"], row["ended_at"]) for row in rows],
            [
                ({"id": "hub-node", "name": "Home"}, "2026-11-10T09:00:00Z"),
                ({"id": "peer-node", "name": "Deck"}, "2026-11-10T09:00:00Z"),
                ({"id": "peer-node", "name": "Deck"}, "2026-11-10T10:00:00Z"),
                ({"id": "peer-node", "name": "Deck"}, "2026-11-10T11:00:00Z"),
            ],
        )
        self.assertEqual(
            r.hub_logs.count(
                "Haul history: run from Deck (completed, ended 2026-11-10T09:00:00Z)"
            ),
            1,
        )
        # The file survives a hub restart and still knows what it has.
        reopened = HubRuns.open(r.hub_runs.path, r.hub_logs.append)
        self.assertFalse(reopened.add(PEER_NODE, first))
        self.assertTrue(reopened.add(replace(PEER_NODE, node_id="other"), first))

    def test_failure_and_warning_details_survive_peer_outbox_and_hub_restart(
        self,
    ) -> None:
        r = rig(self)
        row = haul_run("2026-11-10T10:00:00Z", status="aborted")
        row["warnings"] = ["docking_pad_full", "under_attack"]
        row["failure"] = {
            "step": "dock",
            "action": "Dock",
            "reason": "retry budget exhausted",
            "gui_focus": 0,
            "status_flags": {"docked": False, "supercruise": False},
            "warning_ids": list(row["warnings"]),
        }
        r.peer.enqueue_runs([row])
        self.assertEqual(r.outbox.count(), 1)
        r.attach()
        self.assertEqual(r.outbox.count(), 0)
        reopened = HubRuns.open(r.hub_runs.path, r.hub_logs.append)
        stored, skipped = reopened.rows()
        self.assertEqual(skipped, 0)
        self.assertEqual(stored[0]["failure"], row["failure"])
        visible, _ = r.history.rows()
        self.assertEqual(visible[0]["failure"], row["failure"])
        self.assertEqual(visible[0]["warnings"], row["warnings"])
        self.assertEqual(visible[0]["node"]["id"], PEER_NODE.node_id)

    def test_a_bad_item_is_dropped_with_a_log_on_both_sides(self) -> None:
        r = rig(self)
        r.peer._enqueue("market", {"station": "x"}, key="bad")
        r.attach()
        self.assertEqual(r.outbox.count(), 0)
        self.assertIn(
            "dropped outbox item 1: not a recent market entry", r.peer_logs[-1]
        )
        self.assertIn("dropped outbox item 1", r.hub_logs[-1])

    def test_facts_survive_json_both_ways(self) -> None:
        carrier = CarrierName(callsign="Q8N-BVT", name="GONDAMON", timestamp=1.0)
        sighting = CarrierSighting(
            callsign="Q8N-BVT",
            system_address=4207155286746,
            timestamp=1.0,
            complete=True,
        )
        for update in (SOL, GALILEO, carrier, sighting):
            self.assertEqual(decode_update(roundtrip(encode_update(update))), update)
        self.assertIsNone(decode_update({"kind": "system", "address": 1}))

    def test_requests_get_answers_and_fail_fast_when_the_link_is_down_or_silent(
        self,
    ) -> None:
        r = rig(
            self,
            handlers={
                REQUEST_EDDN_STATUS: lambda body: LinkReply(
                    200, {"enabled": True, "asked": body}
                ),
                "boom": lambda body: 1 / 0,
            },
        )
        with self.assertRaisesRegex(HubUnreachable, "not connected to the hub"):
            r.peer.request(REQUEST_EDDN_STATUS, {}, timeout_s=1.0)
        link = r.attach()
        self.assertEqual(
            r.peer.request(REQUEST_EDDN_STATUS, {"x": 1}, timeout_s=1.0),
            LinkReply(200, {"enabled": True, "asked": {"x": 1}}),
        )
        self.assertEqual(r.peer.request("routes?", {}, timeout_s=1.0).status, 404)
        self.assertEqual(
            r.peer.request("boom", {}, timeout_s=1.0),
            LinkReply(500, {"detail": "division by zero"}),
        )

        link.session = SimpleNamespace(
            receive=lambda frame: [], close=link.session.close
        )  # the hub stops answering
        with self.assertRaisesRegex(HubUnreachable, "no answer in 0.001 s"):
            r.peer.request(REQUEST_EDDN_STATUS, {}, timeout_s=0.001)
        r.drop(link)
        with self.assertRaisesRegex(
            HubUnreachable, "not connected to the hub: cable pulled"
        ):
            r.peer.request(REQUEST_EDDN_STATUS, {}, timeout_s=1.0)

    def test_quiet_link_pings_then_gives_up_after_two_heartbeats(self) -> None:
        r = rig(self)
        link = r.connect()
        clock = r.clock
        hub_session = link.session
        # The hub welcomes the peer, then goes quiet.
        link.session = SimpleNamespace(
            receive=lambda frame: (
                hub_session.receive(frame) if frame["type"] == "hello" else []
            )
        )

        def receive(timeout_s: float) -> dict[str, Any] | None:
            clock.advance(timeout_s)
            return None

        link.receive = receive  # type: ignore[method-assign]
        self.assertTrue(r.peer.serve(link))
        self.assertEqual([frame["type"] for frame in link.sent], ["hello", "ping"])
        self.assertEqual(r.peer.status()["last_error"], "no answer for 60 s")
        self.assertTrue(link.closed)

    def test_run_redials_with_backoff_and_starts_over_after_a_good_connection(
        self,
    ) -> None:
        r = rig(self)
        attempts: list[str] = ["refused", "refused", "ok", "refused", "refused"]
        waits: list[float] = []

        def connect() -> Loopback:
            if attempts.pop(0) == "refused":
                raise OSError("connection refused")
            return r.connect()

        r.peer._connect = connect

        def wait(seconds: float) -> bool:
            waits.append(seconds)
            return not attempts

        r.peer.run(wait)
        self.assertEqual(waits, [1.0, 2.0, 1.0, 2.0, 5.0])
        self.assertEqual(
            r.peer_logs,
            [
                "Hub link to hub.local:8765 failed: connection refused; redialling with backoff",
                "Hub link up: Home (hub.local:8765); sending 0 queued item(s)",
                "Hub link to Home lost: closed by the test; redialling",
                "Hub link to hub.local:8765 failed: connection refused; redialling with backoff",
            ],
        )


class LinkedServerTests(unittest.TestCase):
    """A peer server asking a real hub app through a link session, no sockets."""

    @classmethod
    def setUpClass(cls) -> None:
        # Files the tests only read, made once for the class.
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.database = Path(tmp.name) / "markets.sqlite3"
        store = EddnStore.open(cls.database)
        store.save(
            [
                SOL,
                GALILEO,
                CarrierName(callsign="Q8N-BVT", name="GONDAMON", timestamp=1.0),
            ]
        )
        store.close()
        cls.recent = Path(tmp.name) / "recent.json"
        save_recent_markets(
            cls.recent,
            (
                market(market_id=GALILEO.market_id),
                market(market_id=2, station="Abraham"),
            ),
        )

    def setUp(self) -> None:
        self.r = rig(self)
        self.hub_app = server(
            market_database_file=self.database,
            hub_side=self.r.hub_side(),
            eddn_status=lambda: {"enabled": True, "store": {"markets": 3}},
            ardent_lookup=None,
        )
        self.r.handlers.update(self.hub_app.state.link_handlers)

    def peer_app(self, **options: Any):
        return server(peer_link=self.r.peer, recent_markets_file=self.recent, **options)

    def test_routes_status_and_best_deal_facts_come_from_the_hub_with_this_ships_inputs(
        self,
    ) -> None:
        saved = {
            "max_route_distance_ly": "17.2",
            "min_supply": "5000",
            "use_surface_stations": "no",
        }
        asked: list[dict[str, str]] = []
        real_parse = parse_route_query

        def spy(params, **inputs):
            asked.append(dict(params))
            return real_parse(params, **inputs)

        self.r.attach()
        peer = self.peer_app(
            data_provider=lambda: ship_data(system="Achenar", cargo_capacity=720)
        )
        params = {"access_token": TOKEN}
        with (
            patch(
                "edcr.control_room.server.eddn_api.load_haul_search_config",
                return_value=saved,
            ),
            patch(
                "edcr.control_room.server.markets_api.load_haul_search_config",
                return_value=saved,
            ),
            patch(
                "edcr.control_room.server.eddn_api.parse_route_query", side_effect=spy
            ),
            TestClient(peer) as client,
        ):
            routes = client.get(
                "/api/eddn-routes", params={**params, "jumps": "2", "min_supply": "any"}
            )
            status = client.get("/api/eddn-status", params=params)
            deal = client.get(
                "/api/market-compare", params={**params, "x": GALILEO.market_id, "y": 2}
            )
            self.r.drop(self.r.links[-1])
            down = client.get("/api/eddn-routes", params=params)
            deal_down = client.get(
                "/api/market-compare", params={**params, "x": GALILEO.market_id, "y": 2}
            )

        self.assertEqual(asked[0]["system"], "Achenar")
        self.assertEqual(
            (asked[0]["capacity"], asked[0]["laden_jump_range_ly"]), ("720", "17.2")
        )
        self.assertEqual(routes.json()["hub"], "Home")
        self.assertEqual(
            status.json(),
            {
                "enabled": True,
                "store": {"markets": 3},
                "hub": "Home",
                "database_io": False,
            },
        )
        galileo = deal.json()["trip"]["stations"]["x"]
        self.assertEqual(
            (galileo["dist_ls"], galileo["station_type"], galileo["coords_source"]),
            (505.0, "Ocellus", "store"),
        )
        self.assertEqual(
            (deal.json()["trip"]["hub"], deal.json()["trip"]["hint"]), ("Home", None)
        )
        self.assertEqual(down.status_code, 502)
        self.assertEqual(
            down.json()["detail"],
            "Hub Home is unreachable: not connected to the hub: cable pulled",
        )
        self.assertEqual(
            deal_down.json()["trip"]["hint"],
            "Hub Home is unreachable: not connected to the hub: cable pulled",
        )

    def test_the_trip_time_model_comes_from_the_hub_for_this_ship(self) -> None:
        hub_model = TimeModel(docked_s=0.0)
        hub_models = TripTimeModels(
            configured=hub_model,
            source="config",
            fit_days=14.0,
            fit_ship="current",
            connect=None,
            clock=lambda: 0.0,
        )
        hub_app = server(
            market_database_file=self.database,
            hub_side=self.r.hub_side(),
            ardent_lookup=None,
            time_models=hub_models,
        )
        self.r.handlers.update(hub_app.state.link_handlers)
        self.r.attach()
        flying = lambda: SimpleNamespace(
            ship=ShipState(system="Sol", cargo_capacity=784, ship_id=9)
        )
        params = {"access_token": TOKEN}
        with (
            patch(
                "edcr.control_room.server.eddn_api.load_haul_search_config",
                return_value={},
            ),
            patch(
                "edcr.control_room.server.markets_api.load_haul_search_config",
                return_value={},
            ),
            TestClient(self.peer_app(data_provider=flying)) as client,
        ):
            model = client.get("/api/time-model", params=params).json()
            save = client.post(
                "/api/time-model", params=params, json={"source": "fitted"}
            )
            routes = client.get(
                "/api/eddn-routes",
                params={**params, "view": "global", "max_age_hours": "any"},
            )
            deal = client.get(
                "/api/market-compare", params={**params, "x": GALILEO.market_id, "y": 2}
            )
            self.r.drop(self.r.links[-1])
            deal_down = client.get(
                "/api/market-compare", params={**params, "x": GALILEO.market_id, "y": 2}
            )

        self.assertEqual(
            (
                model["ship_id"],
                model["configured"]["docked_s"],
                model["active"]["scope"],
            ),
            (9, 0.0, "config"),
        )
        self.assertEqual(routes.json()["time_model"]["ship_id"], 9)
        # The peer's page shows the hub's settings but saves nothing; they are changed on the hub.
        self.assertEqual((model["editable"], model["hub"]), (False, "Home"))
        self.assertEqual(save.status_code, 409)
        self.assertEqual(hub_models.source, "config")
        self.assertEqual(
            deal.json()["trip"]["time_model"]["configured"]["docked_s"], 0.0
        )
        # Without the hub the peer falls back to its own configured model.
        self.assertEqual(
            deal_down.json()["trip"]["time_model"]["configured"]["docked_s"],
            TimeModel().docked_s,
        )

    def test_best_deal_prices_come_from_the_hub_store_when_newer_than_the_visit(
        self,
    ) -> None:
        from edcr.eddn.messages import CommodityPrice
        from edcr.eddn.messages import MarketSnapshot as EddnMarket
        from edcr.market_compare import snapshot_epoch

        # EDDN saw Galileo the day after the peer docked there (`market()`): gold is cheaper now.
        seen = EddnMarket(
            market_id=GALILEO.market_id,
            system_name="Sol",
            station_name="Galileo",
            is_carrier=False,
            timestamp=snapshot_epoch("2026-11-11T14:00:00Z"),
            carrier_access="",
            prices=(
                CommodityPrice(name="gold", buy=1000, sell=0, supply=50, demand=0),
            ),
        )
        with TemporaryDirectory() as tmp:
            database = Path(tmp) / "markets.sqlite3"
            store = EddnStore.open(database)
            store.save([SOL, GALILEO, seen])
            store.close()
            hub_app = server(
                market_database_file=database,
                hub_side=self.r.hub_side(),
                ardent_lookup=None,
            )
            self.r.handlers.update(hub_app.state.link_handlers)
            self.r.attach()
            params = {"access_token": TOKEN, "x": GALILEO.market_id, "y": 2}
            with TestClient(self.peer_app()) as peer:
                deal = peer.get("/api/market-compare", params=params).json()
                self.r.drop(self.r.links[-1])
                deal_down = peer.get("/api/market-compare", params=params).json()
            bad = hub_app.state.link_handlers["market_prices"]({"market_ids": "3"})

        [out] = deal["outbound"]
        # The hub's prices, named as the peer's own visit names the commodity (`market()` has no localised name).
        self.assertEqual(
            (out["name"], out["buy_price"], out["stock"], out["sell_price"]),
            ("gold", 1000, 50, 9400),
        )
        self.assertEqual(
            deal["prices"]["x"],
            {
                "market_id": GALILEO.market_id,
                "source": "eddn",
                "prices_at": "2026-11-11T14:00:00Z",
            },
        )
        self.assertEqual(
            (deal["prices"]["y"]["source"], deal["prices"]["hint"]), ("visit", None)
        )
        # Without the hub the peer compares its own visits and says so.
        self.assertEqual(deal_down["outbound"], [])
        self.assertEqual(
            deal_down["prices"]["hint"],
            "Hub Home is unreachable: not connected to the hub: cable pulled",
        )
        self.assertEqual(bad.status, 400)

    def test_carrier_names_come_from_the_hub_store(self) -> None:
        self.r.attach()
        params = [
            ("access_token", TOKEN),
            ("callsign", "Q8N-BVT"),
            ("callsign", "K9N-54Y"),
        ]
        with TestClient(self.hub_app) as hub, TestClient(self.peer_app()) as peer:
            on_hub = hub.get("/api/carrier-names", params=params)
            on_peer = peer.get("/api/carrier-names", params=params)
            self.r.drop(self.r.links[-1])
            down = peer.get("/api/carrier-names", params=params)

        # Only callsigns with a known name come back.
        self.assertEqual(on_hub.json(), {"names": {"Q8N-BVT": "GONDAMON"}})
        self.assertEqual(
            (on_peer.json()["names"], on_peer.json()["hub"]),
            ({"Q8N-BVT": "GONDAMON"}, "Home"),
        )
        self.assertEqual(down.status_code, 502)
        self.assertEqual(
            self.hub_app.state.link_handlers["carrier_names"](
                {"callsigns": "Q8N-BVT"}
            ).status,
            400,
        )

    def test_fleet_carriers_come_from_the_hubs_journal_events(self) -> None:
        with TemporaryDirectory() as tmp:
            events = Path(tmp) / "journal.sqlite3"
            journal = JournalStore.open(events)
            journal.add(
                "forge",
                "Journal.1.log",
                [
                    JournalLine(
                        1,
                        json.dumps(
                            {
                                "timestamp": "2026-11-28T19:40:11Z",
                                "event": "CarrierStats",
                                "CarrierID": 7,
                                "Callsign": "N1L-LHM",
                                "DockingAccess": "all",
                            }
                        ),
                    ),
                    JournalLine(
                        2,
                        json.dumps(
                            {
                                "timestamp": "2026-11-28T19:56:11Z",
                                "event": "CarrierLocation",
                                "CarrierID": 7,
                                "StarSystem": "Col 285 Sector AR-M d7-70",
                                "SystemAddress": 2415625505155,
                                "BodyID": 0,
                            }
                        ),
                    ),
                ],
            )
            journal.close()
            hub_app = server(journal_events_file=events, hub_side=self.r.hub_side())
            self.r.handlers.update(hub_app.state.link_handlers)
            self.r.attach()
            params = {"access_token": TOKEN}
            with TestClient(hub_app) as hub, TestClient(self.peer_app()) as peer:
                on_hub = hub.get("/api/fleet-carriers", params=params).json()
                on_peer = peer.get("/api/fleet-carriers", params=params).json()
            missing = server(journal_events_file=Path(tmp) / "none.sqlite3")
            with TestClient(missing) as alone:
                empty = alone.get("/api/fleet-carriers", params=params).json()

        [carrier] = on_hub["carriers"]
        self.assertEqual(
            (carrier["callsign"], carrier["system"], carrier["docking_access"]),
            ("N1L-LHM", "Col 285 Sector AR-M d7-70", "all"),
        )
        self.assertEqual(
            (on_peer["carriers"], on_peer["hub"]), (on_hub["carriers"], "Home")
        )
        self.assertEqual(empty, {"carriers": []})

    def test_history_and_measured_profit_come_from_the_hubs_central_history(
        self,
    ) -> None:
        write_runs(
            self.r.own_runs,
            [haul_run("2026-11-10T09:00:00Z", ship_id=7, profit=1_000_000)],
        )
        self.r.peer.enqueue_runs(
            [
                haul_run("2026-11-10T10:00:00Z", ship_id=8, profit=3_000_000),
                haul_run("2026-11-10T11:00:00Z", ship_id=None, profit=5_000_000),
            ]
        )
        self.r.attach()
        params = {"access_token": TOKEN, "window": "all"}
        with (
            patch(
                "edcr.control_room.server.markets_api.journal_trade_ledger",
                return_value=Ledger(True, 1),
            ) as ledger,
            TestClient(self.hub_app) as hub,
            TestClient(self.peer_app(journal_dir=Path("journals"))) as peer,
        ):
            every = hub.get("/api/haul-stats", params=params).json()
            deck = hub.get(
                "/api/haul-stats", params={**params, "node": "peer-node"}
            ).json()
            ship_8 = hub.get("/api/haul-stats", params={**params, "ship": "8"}).json()
            from_peer = peer.get("/api/haul-stats", params=params).json()
            from_peer_hub_node = peer.get(
                "/api/haul-stats", params={**params, "node": "hub-node"}
            ).json()
            deal = peer.get(
                "/api/market-compare",
                params={
                    "access_token": TOKEN,
                    "x": GALILEO.market_id,
                    "y": 2,
                    "window": "all",
                },
            ).json()
            self.r.drop(self.r.links[-1])
            down = peer.get("/api/haul-stats", params=params)
            deal_down = peer.get(
                "/api/market-compare",
                params={"access_token": TOKEN, "x": GALILEO.market_id, "y": 2},
            )

        self.assertEqual(
            (every["runs"]["all_in"]["count"], every["runs"]["all_in"]["profit"]),
            (3, 9_000_000),
        )
        self.assertEqual(
            [(n["name"], n["local"]) for n in every["nodes"]],
            [("Home", True), ("Deck", False)],
        )
        self.assertEqual([s["id"] for s in every["ships"]], [7, 8])
        self.assertEqual(
            (deck["node"], deck["runs"]["all_in"]["profit"]), ("peer-node", 8_000_000)
        )
        self.assertEqual((ship_8["ship"], ship_8["runs"]["all_in"]["count"]), (8, 1))
        # The peer shows the hub's answer with its own journal ledger, and none for another node's runs.
        self.assertEqual(
            (from_peer["hub"], from_peer["runs"]["all_in"]["count"]), ("Home", 3)
        )
        self.assertEqual(
            (from_peer["journal"], from_peer["journal_node"]),
            ({"available": True, "profit": 1}, "Deck"),
        )
        self.assertEqual(
            (
                from_peer_hub_node["journal"],
                from_peer_hub_node["runs"]["all_in"]["count"],
            ),
            (None, 1),
        )
        self.assertEqual(ledger.call_count, 1)
        # This ship is unknown, so Best deal counts every node's runs on the pair.
        self.assertEqual(
            (
                deal["measured"]["runs"],
                deal["measured"]["profit"],
                deal["measured_hint"],
            ),
            (3, 9_000_000, None),
        )
        self.assertEqual(down.status_code, 502)
        self.assertEqual(
            down.json()["detail"],
            "Hub Home is unreachable: not connected to the hub: cable pulled",
        )
        self.assertIsNone(deal_down.json()["measured"])
        self.assertEqual(
            deal_down.json()["measured_hint"],
            "Hub Home is unreachable: not connected to the hub: cable pulled",
        )

    def test_measured_requests_are_checked_and_filter_by_ship(self) -> None:
        answer = self.hub_app.state.link_handlers["measured"]
        write_runs(
            self.r.own_runs,
            [
                haul_run("2026-11-10T09:00:00Z", ship_id=7),
                haul_run("2026-11-10T10:00:00Z", ship_id=8),
            ],
        )
        pair = [
            {"station": "Abraham", "system": "Sol"},
            {"station": "Galileo", "system": "Sol"},
        ]
        found = answer({"stations": pair, "ship_id": 8, "window": "all"})
        self.assertEqual((found.status, found.body["measured"]["runs"]), (200, 1))
        for body in (
            [],
            {"stations": pair[:1], "window": "all"},
            {"stations": pair, "ship_id": "8", "window": "all"},
            {"stations": pair, "window": "week"},
        ):
            with self.subTest(body=body):
                self.assertEqual(answer(body).status, 400)
        self.assertEqual(
            self.hub_app.state.link_handlers["haul_stats"]({"ship": "Cutter"}).status,
            400,
        )

    def test_haul_search_runs_on_the_hub_and_reports_it_unreachable(self) -> None:
        result = TradeRouteSearchResult(
            system_name="Sol",
            query_url="https://inara.cz/x",
            searched_at="",
            routes=(
                TradeRoute(
                    index=1,
                    from_station="A",
                    from_system="Sol",
                    to_station="B",
                    to_system="Alioth",
                ),
            ),
        )

        def search() -> dict[str, Any]:
            return asyncio.run(
                _handle_session_message_async(
                    {
                        "message_type": "command.search_haul_routes",
                        "message_id": "m1",
                        "payload": {
                            "max_route_distance_ly": "40 ly",
                            "use_surface_stations": "no",
                        },
                    },
                    session_id="s",
                    client_role="active_operator",
                    command_handler=None,
                    broker=InMemoryObserverSessionBroker(),
                    data_provider=ship_data,
                    peer_link=self.r.peer,
                )
            )

        with (
            patch(
                "edcr.control_room.server.haul_search.search_trade_routes",
                return_value=result,
            ) as inara,
            patch(
                "edcr.control_room.server.haul_search.save_haul_search_config"
            ) as save_defaults,
        ):
            self.r.attach()
            found = search()
            self.r.drop(self.r.links[-1])
            down = search()

        self.assertEqual(
            save_defaults.call_count, 2
        )  # only the peer's own form defaults, never the hub's
        self.assertEqual(found["payload"]["result"]["hub"], "Home")
        self.assertEqual(found["payload"]["result"]["routes"][0]["to_system"], "Alioth")
        self.assertEqual(
            inara.call_args.kwargs["query_params"]["cargo_capacity"], "784"
        )
        self.assertEqual(down["payload"]["error_code"], "hub_unreachable")
        self.assertIn("Hub Home is unreachable", down["payload"]["error_message"])

    def test_a_bad_search_from_a_peer_is_refused_by_the_hub(self) -> None:
        answer = self.hub_app.state.link_handlers["haul_search"]
        with (
            patch(
                "edcr.control_room.server.haul_search.search_trade_routes",
                side_effect=RuntimeError("Inara is down"),
            ),
            self.assertLogs("edcr.control_room.server.haul_search", "ERROR"),
        ):
            not_an_object = answer([])
            failed = answer({})
        self.assertEqual(
            (not_an_object.status, not_an_object.body["error_code"]),
            (400, "invalid_search"),
        )
        self.assertEqual(
            (failed.status, failed.body),
            (502, {"detail": "Inara is down", "error_code": "haul_search_failed"}),
        )
        self.assertEqual(
            self.hub_app.state.link_handlers["station_facts"](
                {"stations": [{}]}
            ).status,
            400,
        )

    def test_hub_status_and_nodes_for_each_role(self) -> None:
        self.r.attach()
        params = {"access_token": TOKEN}
        peer_broker = InMemoryObserverSessionBroker()
        with (
            TestClient(self.hub_app) as hub,
            TestClient(self.peer_app(broker=peer_broker)) as peer,
            TestClient(server()) as standalone,
        ):
            hub_status = hub.get("/api/hub-status", params=params).json()
            nodes = hub.get("/api/nodes", params=params)
            peer_status = peer.get("/api/hub-status", params=params).json()
            # The hub voices the peer: its own pages say it is muted, and stop saying so once unmuted.
            peer_broker.mute_callouts(True)
            muted = peer.get("/api/hub-status", params=params).json()["muted"]
            peer_broker.mute_callouts(False)
            unmuted = peer.get("/api/hub-status", params=params).json()["muted"]
            alone = standalone.get("/api/hub-status", params=params).json()
            not_a_hub = peer.get("/api/nodes", params=params)
            unauthorized = hub.get("/api/nodes")
            gone = [
                hub.post("/api/markets", json={}).status_code,
                hub.get("/api/hub-ping").status_code,
                hub.post("/api/haul-search", json={}).status_code,
            ]

        self.assertEqual(
            hub_status,
            {
                "configured": True,
                "role": "hub",
                "node_id": "hub-node",
                "node_name": "Home",
                "peers_connected": 1,
                "muted": False,
            },
        )
        self.assertEqual(
            [node["name"] for node in nodes.json()["nodes"]], ["Home", "Deck"]
        )
        self.assertEqual(
            {
                key: peer_status[key]
                for key in (
                    "role",
                    "connected",
                    "hub_name",
                    "host",
                    "outbox_pending",
                    "node_name",
                    "muted",
                )
            },
            {
                "role": "peer",
                "connected": True,
                "hub_name": "Home",
                "host": "hub.local:8765",
                "outbox_pending": 0,
                "node_name": "Deck",
                "muted": False,
            },
        )
        self.assertEqual((muted, unmuted), (True, False))
        self.assertEqual(alone, {"configured": False, "role": "standalone"})
        self.assertEqual((not_a_hub.status_code, unauthorized.status_code), (404, 401))
        self.assertEqual(gone, [404, 404, 404])

    def test_the_websocket_endpoint_needs_the_hub_token_and_carries_frames(
        self,
    ) -> None:
        self.r.handlers.clear()
        entry = roundtrip(snapshot_entry(market()))
        with TestClient(self.hub_app) as client:
            for headers in ({}, {"Authorization": f"Bearer {TOKEN}"}):
                with (
                    self.subTest(headers=headers),
                    self.assertRaises(WebSocketDisconnect),
                ):
                    with client.websocket_connect("/api/peer-link", headers=headers):
                        pass
            with client.websocket_connect(
                "/api/peer-link", headers={"Authorization": f"Bearer {HUB_TOKEN}"}
            ) as ws:
                ws.send_json(
                    {
                        "type": "hello",
                        "node_id": "peer-node",
                        "name": "Deck",
                        "version": "1.0.0",
                    }
                )
                welcome = ws.receive_json()
                ws.send_json(
                    {"type": "item", "seq": 7, "kind": "market", "body": entry}
                )
                ack = ws.receive_json()
                ws.send_json(
                    {"type": "request", "id": "1", "kind": "eddn_status", "body": {}}
                )
                response = ws.receive_json()
                ws.send_json({"type": "ping"})
                pong = ws.receive_json()
            with (
                TestClient(server()) as standalone,
                self.assertRaises(WebSocketDisconnect),
            ):
                with standalone.websocket_connect("/api/peer-link"):
                    pass

        self.assertEqual(
            welcome,
            {
                "type": "welcome",
                "node_id": "hub-node",
                "name": "Home",
                "version": "1.0.0",
            },
        )
        self.assertEqual(ack, {"type": "ack", "seq": 7})
        self.assertEqual(self.r.store.counts().markets, 1)
        self.assertEqual(
            response,
            {
                "type": "response",
                "id": "1",
                "status": 200,
                "body": {
                    "enabled": True,
                    "store": {"markets": 3},
                    "database_io": False,
                },
            },
        )
        self.assertEqual(pong, {"type": "pong"})
        self.assertFalse(self.r.registry.nodes()[1]["connected"])

    def test_peer_route_request_does_not_inherit_hub_defaults_for_fields_the_peer_left_empty(
        self,
    ) -> None:
        with patch(
            "edcr.control_room.server.eddn_api.load_haul_search_config",
            return_value={"min_supply": "9999"},
        ):
            reply = self.hub_app.state.link_handlers["eddn_routes"](
                {"view": "global", "max_age_hours": "any"}
            )
        self.assertEqual(reply.status, 200)
        query = reply.body["query"]
        self.assertEqual(
            (query["system"], query["capacity"], query["filters"]["min_supply"]),
            ("", 0, 0),
        )

    def test_resolved_params_parse_the_same_on_a_hub_without_defaults(self) -> None:
        saved = {
            "max_route_distance_ly": "17.2",
            "min_supply": "5000",
            "min_landing_pad": "medium",
            "use_surface_stations": "yes_with_odyssey",
            "max_price_age_hours": "8",
            "max_station_distance_ls": "1000",
        }
        for params in (
            {},
            {"jumps": "2", "pad": "S", "max_age_hours": "any"},
            {"view": "global", "system": "Lave"},
            {"carriers": "yes", "carrier_access": "any"},
        ):
            here = parse_route_query(
                params, search_defaults=saved, current_system="Sol", cargo_capacity=720
            )
            resolved = resolve_route_params(
                params, search_defaults=saved, current_system="Sol", cargo_capacity=720
            )
            self.assertEqual(
                parse_route_query(
                    resolved, search_defaults={}, current_system="", cargo_capacity=0
                ),
                here,
            )

    def test_eddn_status_script_is_served(self) -> None:
        with TestClient(server()) as client:
            script = client.get("/assets/eddn-status.js")
        self.assertEqual(script.status_code, 200)
        self.assertIn("javascript", script.headers["content-type"])

    def test_every_page_with_a_sidebar_loads_the_hub_chip(self) -> None:
        with TestClient(server()) as client:
            script = client.get("/assets/hub-status.js")
            pages = {
                path: client.get(path, params={"access_token": TOKEN}).text
                for path in (
                    "/haul",
                    "/multi-haul",
                    "/controls",
                    "/markets",
                    "/routes",
                    "/config",
                )
            }
        self.assertIn("/api/hub-status", script.text)
        for path, page in pages.items():
            with self.subTest(path=path):
                self.assertIn('id="hub-chip" hidden', page)
                self.assertIn('src="/assets/hub-status.js"', page)


if __name__ == "__main__":
    unittest.main()

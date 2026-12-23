import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from edcr.sourcing_markets import station_markets
from tests.node_flow import NodeFlow


class SourcingReviewTests(unittest.TestCase):
    def test_nearest_and_spansh_sort(self):
        from dataclasses import replace

        from edcr.cheapest_markets import merge_offers
        from edcr.spansh_stations import spansh_search_body
        from tests.test_cheapest_markets import OFFER, QUERY

        query = replace(QUERY, nearest=True)
        far = replace(OFFER, market_id=2, distance_ly=20, buy_price=1)
        rows, count = merge_offers([far, OFFER], [], query, {})
        self.assertEqual([r.market_id for r in rows], [1, 2])
        self.assertEqual(count, 2)
        self.assertEqual(
            spansh_search_body(query, "Tritium")["sort"],
            [{"distance": {"direction": "asc"}}],
        )

    def test_commodity_name_validation_and_point_enrichment(self):
        from dataclasses import replace
        from types import SimpleNamespace

        from edcr.control_room.server import eddn_api
        from tests.test_cheapest_markets import OFFER

        ctx = SimpleNamespace(market_database_file=Path(__file__), spansh_post=None)
        self.assertEqual(
            eddn_api.answer_cheapest_markets(ctx, {"commodity_name": 3}).status, 400
        )
        with (
            patch.object(eddn_api.markets_api, "read_recent_markets", return_value=[]),
            patch.object(
                eddn_api,
                "hub_system_coordinates",
                side_effect=lambda db, system: (1, 2, 3) if system == "Sol" else None,
            ),
            patch.object(
                eddn_api,
                "query_hub_store",
                return_value=(
                    [OFFER, replace(OFFER, market_id=2, system_name="Sirius")],
                    {},
                    {},
                ),
            ),
            patch.object(
                eddn_api,
                "cached_system_coordinates",
                return_value={"sirius": {"x": 4, "y": 5, "z": 6}},
            ),
            patch.object(
                eddn_api, "search_cheapest", return_value=([], 0, 0)
            ) as search,
        ):
            reply = eddn_api.answer_cheapest_markets(
                ctx,
                {
                    "commodity": "tritium",
                    "commodity_name": "Tritium display",
                    "nearest": "1",
                    "system": "Sol",
                },
            )
            self.assertEqual(search.call_args.args[1], "Tritium display")
            self.assertEqual(reply.body["name"], "Tritium display")
            self.assertEqual(reply.body["offers"][0]["point"], {"x": 1, "y": 2, "z": 3})
            self.assertEqual(reply.body["offers"][1]["point"], {"x": 4, "y": 5, "z": 6})

    def test_market_station_validation_and_peer_forwarding(self):
        import asyncio
        from types import SimpleNamespace
        from unittest.mock import AsyncMock

        from starlette.requests import Request
        from starlette.responses import JSONResponse

        from edcr.control_room.server.missions_api import (
            answer_transport_missions,
            transport_missions_endpoint,
        )
        from edcr.hub.protocol import REQUEST_TRANSPORT_MISSIONS

        for target in (None, 3, "", "a" * 201):
            reply = answer_transport_missions(
                SimpleNamespace(), {"market_system": "Sol", "market_station": target}
            )
            self.assertEqual(reply.status, 400)
        response = JSONResponse({"markets": {}})
        ctx = SimpleNamespace(
            require_http_auth=lambda request: None,
            peer_link=object(),
            ask_hub=AsyncMock(return_value=response),
        )
        request = Request(
            {"type": "http", "query_string": b"market_system=Sol&market_station=Port"}
        )
        self.assertIs(asyncio.run(transport_missions_endpoint(ctx, request)), response)
        ctx.ask_hub.assert_awaited_once_with(
            REQUEST_TRANSPORT_MISSIONS,
            {"market_system": "Sol", "market_station": "Port"},
        )

    def test_missing_database_and_status(self):
        self.assertEqual(station_markets(None, [{}], {}), {})

    def test_cutoff_carrier_and_pad(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "markets.db"
            with sqlite3.connect(path) as db:
                db.executescript(
                    "CREATE TABLE market(market_id INTEGER,system_name TEXT,station_name TEXT,is_carrier INTEGER,updated_at REAL); CREATE TABLE station(market_id INTEGER,max_pad TEXT); CREATE TABLE price(market_id INTEGER,commodity TEXT,buy INTEGER,sell INTEGER,supply INTEGER,demand INTEGER); INSERT INTO market VALUES(1,'Sol','Port',1,100); INSERT INTO station VALUES(1,'M'); INSERT INTO price VALUES(1,'gold',10,20,3,4);"
                )
            db.close()
            with patch(
                "edcr.sourcing_markets.time.time", return_value=100 + 168 * 3600
            ):
                result = station_markets(
                    path, [{}], {"origin": "Sol", "origin_station": "Port"}
                )["sol\0port"]
                self.assertTrue(result["carrier"])
                self.assertEqual(result["pad"], "M")
                self.assertEqual(result["prices"]["gold"]["stock"], 3)
            with patch(
                "edcr.sourcing_markets.time.time", return_value=101 + 168 * 3600
            ):
                result = station_markets(
                    path, [], {"origin": "Sol", "origin_station": "Port"}
                )["sol\0port"]
                self.assertEqual(result["prices"], {})
                self.assertIn("168", result["reason"])

    def test_constraints_and_lookup_failure(self):
        FLOW.assert_passes(self)


FLOW = NodeFlow(
    r"""
const assert=require("node:assert/strict");
const {sourceMissions}=await import(pathToFileURL("web/lib/mission-sourcing.js"));
const mission={mission_type:"Sourcing",name:"Job",commodity:"Gold",cargo_tonnes:10,issuer_system:"Sol",issuer_station:"Home"};
const base={missions:[mission],estimate:{origin:"Sol",origin_station:"Port",coordinates:{}},markets:{},ship:{cargo_inventory:[],cargo_capacity:10,credits:100},pad:"L",carriers:false,ordered:[]};
let calls=[];
let result=await sourceMissions({...base,lookup:async(k,s,r)=>{calls.push(r);throw Error("offline");}});
assert.deepEqual(calls,[0,100,""]);
assert.ok(result.notes.some(n=>n.includes("unavailable")));
result=await sourceMissions({...base,ship:{...base.ship,cargo_inventory:[{Name:"Gold",Count:6}]},missions:[{...mission,delivered:4}],lookup:async()=>{throw Error("unexpected");}});
assert.equal(result.actions.length,1);
assert.match(result.actions[0].name,/Hand in 6/);
const prices={gold:{buy:10,stock:30}};
result=await sourceMissions({...base,missions:[{...mission,cargo_tonnes:8},{...mission,cargo_tonnes:8}],markets:{"sol\0port":{prices,pad:"L"}},lookup:async()=>({offers:[]})});
assert.equal(result.reservedStock.gold,10);
assert.equal(result.credits,0);
assert.equal(result.tradeSpace,0);
result=await sourceMissions({...base,lookup:async()=>({offers:[
 {system_name:"Sol",station_name:"Small",max_pad:"S",buy_price:10,supply:10},
 {system_name:"Sol",station_name:"Carrier",is_carrier:true,buy_price:10,supply:10},
 {system_name:"Sol",station_name:"Empty",buy_price:10,supply:0}
]})});
for(const reason of ["pad","carrier","price/supply"]) assert.ok(result.notes.some(n=>n.includes("skipped: "+reason)));
""",
    module=True,
)

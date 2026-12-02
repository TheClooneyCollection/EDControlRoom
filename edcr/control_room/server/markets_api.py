from __future__ import annotations

import asyncio
import logging
import sqlite3
from collections.abc import Mapping
from contextlib import closing
from dataclasses import asdict, replace
from datetime import datetime
from functools import partial
from typing import Any

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import BaseRoute, Route

from edcr import fleet_carrier
from edcr.control_room.haul_tracking import parse_credit_amount
from edcr.control_room.server import app as _app
from edcr.control_room.server import haul_search
from edcr.control_room.server import time_model as time_model_api
from edcr.control_room.server.context import ServerContext, link_reply_response
from edcr.eddn.route_query import (
    laden_jump_range,
)
from edcr.eddn.routes import SURFACE_TYPES
from edcr.fleet_carrier import read_carrier_positions
from edcr.haul_history import load_runs, parse_window, summarize
from edcr.haul_search_config import (
    HaulSearchConfigError,
    load_haul_search_config,
)
from edcr.hub.history import (
    ALL,
    filter_runs,
    history_options,
    parse_node_filter,
    parse_ship_filter,
)
from edcr.hub.peer import hub_unreachable_detail, with_hub_source
from edcr.hub.protocol import (
    REQUEST_CARRIER_NAMES,
    REQUEST_CARRIER_TARGETS,
    REQUEST_FLEET_CARRIERS,
    REQUEST_HAUL_STATS,
    REQUEST_MARKET_PRICES,
    REQUEST_MEASURED,
    REQUEST_STATION_FACTS,
    REQUEST_STATION_TYPES,
    HubUnreachable,
    LinkReply,
)
from edcr.hub.relay import (
    NodeOffline,
)
from edcr.journal_trade_ledger import journal_trade_ledger
from edcr.market_compare import PricedMarket, compare_markets, pick_prices
from edcr.market_db import StoredPrices, read_stored_prices
from edcr.platform.local_time import SystemLocalTimezone
from edcr.recent_markets import (
    MarketItem,
    MarketSnapshot,
    load_recent_markets,
    market_items,
)
from edcr.trade_trip import (
    FactLookup,
    StationFacts,
    StationName,
    estimate_trip,
    gather_facts,
    measured_route,
    route_profit_per_hour,
    store_lookup,
    with_inara_dist_ls,
)

logger = logging.getLogger("edcr.control_room.server.app")


def read_history(ctx: ServerContext) -> tuple[list[dict[str, Any]], int]:
    """Hub: every node's runs, tagged with their node. Standalone: this server's own file."""
    if ctx.hub_side is not None:
        return ctx.hub_side.history.rows()
    return load_runs(ctx.haul_runs_file) if ctx.haul_runs_file is not None else ([], 0)


def answer_haul_stats(ctx: ServerContext, body: Any) -> LinkReply:
    """Haul history for a window, node and ship, from the history this server owns; peers ask it too."""
    if not isinstance(body, dict):
        return LinkReply(400, {"detail": "body must be a JSON object"})
    window = str(body.get("window") or "today")
    try:
        since, until, label = parse_window(window, datetime.now(SystemLocalTimezone()))
        node = parse_node_filter(str(body.get("node") or ""))
        ship = parse_ship_filter(str(body.get("ship") or ""))
    except ValueError as exc:
        return LinkReply(400, {"detail": str(exc)})
    try:
        rows, skipped = partial(read_history, ctx)()
    except (OSError, ValueError) as exc:
        return LinkReply(503, {"detail": f"Cannot read haul statistics: {exc}"})
    runs = summarize(
        filter_runs(rows, node=node, ship=ship), since, until, skipped_lines=skipped
    )
    return LinkReply(
        200,
        {
            "window": window,
            "label": label,
            "since": since.isoformat() if since is not None else None,
            "until": until.isoformat(),
            "node": node,
            "ship": ship if ship is not None else ALL,
            "runs": asdict(runs),
            **history_options(rows, ctx.own_node if ctx.hub_side is not None else None),
        },
    )


def own_journal(ctx: ServerContext, window: str) -> dict[str, Any] | None:
    """The trade ledger from this machine's own journals, or None without one."""
    since, until, _ = parse_window(window, datetime.now(SystemLocalTimezone()))
    ledger = (
        journal_trade_ledger(ctx.journal_dir, since, until)
        if ctx.journal_dir is not None
        else None
    )
    return asdict(ledger) if ledger is not None and ledger.available else None


def with_journal(
    ctx: ServerContext,
    payload: dict[str, Any],
    window: str,
    node: str,
    viewed: str | None,
) -> dict[str, Any]:
    """The trade ledger of the node a page looks at (`viewed`, a peer, or this machine for None):
    shown for every node or that one only. A peer's ledger comes over the link."""
    if viewed is not None:
        assert ctx.hub_side.relay is not None
        journal = None
        if node in {ALL, viewed}:
            try:
                reply = ctx.hub_side.relay.read(
                    viewed, "/api/journal-ledger", {"window": window}
                )
            except NodeOffline:
                reply = LinkReply(502, None)
            journal = (
                reply.body.get("journal")
                if reply.status == 200 and isinstance(reply.body, dict)
                else None
            )
        return {
            **payload,
            "journal": journal,
            "journal_node": ctx.hub_side.relay.name(viewed),
        }
    ours = node == ALL or (ctx.own_node is not None and node == ctx.own_node.node_id)
    return {
        **payload,
        "journal": partial(own_journal, ctx)(window) if ours else None,
        "journal_node": ctx.own_node.name if ctx.own_node is not None else None,
    }


async def journal_ledger(ctx: ServerContext, params: Mapping[str, str]) -> JSONResponse:
    """This machine's journal ledger for a window: a hub page looking at this peer asks for it."""
    window = params.get("window", "today")
    try:
        return JSONResponse(
            {
                "window": window,
                "journal": await asyncio.to_thread(partial(own_journal, ctx), window),
            }
        )
    except ValueError as exc:
        return JSONResponse({"detail": str(exc)}, status_code=400)
    except OSError as exc:
        return JSONResponse(
            {"detail": f"Cannot read the journal ledger: {exc}"}, status_code=503
        )


async def haul_stats_endpoint(ctx: ServerContext, request: Request) -> JSONResponse:
    auth_failure = ctx.require_http_auth(request)
    if auth_failure is not None:
        return auth_failure
    params = request.query_params
    body = {
        "window": params.get("window", "today"),
        "node": params.get("node", ALL),
        "ship": params.get("ship", ALL),
    }
    try:
        parse_window(body["window"], datetime.now(SystemLocalTimezone()))
        node = parse_node_filter(body["node"])
        parse_ship_filter(body["ship"])
    except ValueError as exc:
        return JSONResponse({"detail": str(exc)}, status_code=400)
    if ctx.peer_link is not None:
        # A peer owns no history to show: the hub has every node's runs, this one's included.
        try:
            reply = await asyncio.to_thread(
                ctx.peer_link.request,
                REQUEST_HAUL_STATS,
                body,
                timeout_s=ctx.peer_link.request_timeout_s,
            )
        except HubUnreachable as exc:
            label = ctx.peer_link.hub_label
            return JSONResponse(
                {"detail": hub_unreachable_detail(label, exc), "hub": label},
                status_code=502,
            )
        reply = LinkReply(
            reply.status, with_hub_source(reply.body, ctx.peer_link.hub_label)
        )
    else:
        reply = await asyncio.to_thread(partial(answer_haul_stats, ctx), body)
    if reply.status != 200 or not isinstance(reply.body, dict):
        return link_reply_response(reply)
    try:
        # `node` is the history filter; `view_node` is the node the page looks at (its ledger).
        viewed = ctx.viewed_node({"node": params.get("view_node", "")})
        return JSONResponse(
            await asyncio.to_thread(
                partial(with_journal, ctx), reply.body, body["window"], node, viewed
            )
        )
    except (OSError, ValueError) as exc:
        return JSONResponse(
            {"detail": f"Cannot read haul statistics: {exc}"}, status_code=503
        )


def read_recent_markets(ctx: ServerContext) -> tuple[MarketSnapshot, ...]:
    return (
        load_recent_markets(ctx.recent_markets_file)
        if ctx.recent_markets_file is not None
        else ()
    )


async def recent_markets(ctx: ServerContext, request: Request) -> JSONResponse:
    """The Markets page list: on a hub every node's markets, which peers push up (never relayed)."""
    auth_failure = ctx.require_http_auth(request)
    if auth_failure is not None:
        return auth_failure
    snapshots = await asyncio.to_thread(partial(read_recent_markets, ctx))
    ship = ctx.viewed_ship(request.query_params)
    return JSONResponse(
        {
            "cargo_capacity": _cargo_capacity(ship),
            # The ship's laden range from its Loadout: Best deal's blank-field range.
            "laden_jump_range_ly": getattr(ship, "laden_jump_range_ly", None),
            "markets": [_market_snapshot_payload(snapshot) for snapshot in snapshots],
        }
    )


async def market_compare(ctx: ServerContext, request: Request) -> JSONResponse:
    """Best deal between two listed markets, for the Markets page's ship (`viewed_ship`)."""
    auth_failure = ctx.require_http_auth(request)
    if auth_failure is not None:
        return auth_failure
    params = request.query_params
    ship = ctx.viewed_ship(params)
    try:
        market_x_id = int(params.get("x", ""))
        market_y_id = int(params.get("y", ""))
        capacity_raw = (params.get("capacity") or "").strip()
        cargo_capacity = int(capacity_raw) if capacity_raw else _cargo_capacity(ship)
    except ValueError:
        return JSONResponse(
            {"detail": "x and y must be market ids; capacity must be a whole number"},
            status_code=400,
        )
    if cargo_capacity < 0:
        return JSONResponse(
            {"detail": "capacity must not be negative"}, status_code=400
        )
    try:
        search_defaults = await asyncio.to_thread(load_haul_search_config)
    except (OSError, HaulSearchConfigError):
        search_defaults = {}
    ship_laden = getattr(ship, "laden_jump_range_ly", None)
    try:
        laden = laden_jump_range(
            params, search_defaults=search_defaults, ship_laden_ly=ship_laden
        )
        # The current ship's range, even when the page overrides it, so measured runs compare against it.
        current_laden = laden_jump_range(
            {}, search_defaults=search_defaults, ship_laden_ly=ship_laden
        )
    except ValueError:
        return JSONResponse(
            {"detail": "laden_jump_range_ly must be a positive number"},
            status_code=400,
        )
    window = params.get("window") or _app.MEASURED_WINDOW_DEFAULT
    if window not in _app.MEASURED_WINDOWS:
        return JSONResponse(
            {"detail": f"window must be one of {', '.join(_app.MEASURED_WINDOWS)}"},
            status_code=400,
        )
    since, until, _ = parse_window(window, datetime.now(SystemLocalTimezone()))

    def compare() -> dict[str, Any] | None:
        snapshots = partial(read_recent_markets, ctx)()
        by_id = {snapshot.market_id: snapshot for snapshot in snapshots}
        market_x = by_id.get(market_x_id)
        market_y = by_id.get(market_y_id)
        if market_x is None or market_y is None:
            return None
        # The EDDN store may have seen either market since we last docked there; the newer prices win.
        names = {
            item.commodity: item.name
            for snapshot in snapshots
            for item in market_items(snapshot)
        }
        stored, hint = partial(read_market_prices, ctx)(
            [market_x_id, market_y_id], names
        )
        priced_x = pick_prices(market_x, stored.get(market_x_id))
        priced_y = pick_prices(market_y, stored.get(market_y_id))
        comparison = compare_markets(priced_x.items, priced_y.items, cargo_capacity)
        return {
            **asdict(comparison),
            "prices": {
                "x": _priced_market_payload(priced_x),
                "y": _priced_market_payload(priced_y),
                "hint": hint,
            },
            **partial(read_trip, ctx)(
                market_x, market_y, laden, getattr(ship, "ship_id", None)
            ),
            **partial(read_measured, ctx)(
                market_x, market_y, ship, current_laden, window, since, until
            ),
        }

    payload = await asyncio.to_thread(compare)
    if payload is None:
        return JSONResponse(
            {"detail": "market is not in the recent markets list"}, status_code=404
        )
    return JSONResponse(payload)


def read_market_prices(
    ctx: ServerContext, market_ids: list[int], names: dict[str, str]
) -> tuple[dict[int, StoredPrices], str | None]:
    """EDDN prices for these markets from this server's store, or from the hub on a peer, and a hint
    when they cannot be known (the comparison then uses our own visits alone)."""
    if ctx.peer_link is not None:
        try:
            reply = ctx.peer_link.request(
                REQUEST_MARKET_PRICES,
                {"market_ids": market_ids},
                timeout_s=ctx.peer_link.request_timeout_s,
            )
            return _stored_prices_from_payload(reply.body["markets"], names), None
        except (HubUnreachable, KeyError, TypeError, ValueError) as exc:
            return {}, hub_unreachable_detail(ctx.peer_link.hub_label, exc)
    if ctx.market_database_file is None:
        return {}, "EDDN prices come from the hub."
    return read_stored_prices(ctx.market_database_file, market_ids, names), None


def read_station_facts(
    ctx: ServerContext,
    stations: list[dict[str, Any]],
) -> tuple[list[StationFacts], str | None]:
    """Station facts here, or from the hub on a peer, and a hint when they cannot be known."""
    if ctx.peer_link is not None:
        try:
            reply = ctx.peer_link.request(
                REQUEST_STATION_FACTS,
                {"stations": stations},
                timeout_s=ctx.peer_link.request_timeout_s,
            )
            return [
                StationFacts(
                    **{**entry, "coords": haul_search._coords(entry.get("coords"))}
                )
                for entry in reply.body["stations"]
            ], None
        except (HubUnreachable, KeyError, TypeError) as exc:
            hint = hub_unreachable_detail(ctx.peer_link.hub_label, exc)
            return [
                gather_facts(
                    int(s["market_id"]), str(s["station"]), str(s["system"]), []
                )
                for s in stations
            ], hint
    # A peer without a hub address yet (discovery comes later) owns no station facts.
    hint = (
        "Station facts come from the hub." if ctx.market_database_file is None else None
    )
    return partial(station_facts, ctx)(stations), hint


async def haul_trips(ctx: ServerContext, request: Request) -> JSONResponse:
    """EDCR's own trip time and profit per hour for `/haul`'s Inara routes, for the viewed ship
    (`viewed_ship`), beside Inara's figures. Body: {"routes": [{from_station, from_system, to_station,
    to_system, from_station_distance, to_station_distance, profit_per_trip, profit_per_hour}, ...]}."""
    auth_failure = ctx.require_http_auth(request)
    if auth_failure is not None:
        return auth_failure
    try:
        body = await request.json()
    except ValueError:
        body = None
    routes = body.get("routes") if isinstance(body, dict) else None
    keys = ("from_station", "from_system", "to_station", "to_system")
    if (
        not isinstance(routes, list)
        or len(routes) > HAUL_TRIPS_LIMIT
        or not all(
            isinstance(route, dict)
            and all(isinstance(route.get(key), str) for key in keys)
            for route in routes
        )
    ):
        return JSONResponse(
            {
                "detail": f'body must be {{"routes": [...]}} with at most {HAUL_TRIPS_LIMIT} routes naming '
                "from/to station and system"
            },
            status_code=400,
        )
    ship = ctx.viewed_ship(request.query_params)
    ship_laden = getattr(ship, "laden_jump_range_ly", None)
    try:
        search_defaults = await asyncio.to_thread(load_haul_search_config)
    except (OSError, HaulSearchConfigError):
        search_defaults = {}
    laden = laden_jump_range(
        {}, search_defaults=search_defaults, ship_laden_ly=ship_laden
    )
    ship_id = getattr(ship, "ship_id", None)

    def estimate() -> dict[str, Any]:
        # Inara gives no market ids; the store and Ardent match the stations by name.
        stations = [
            {
                "market_id": 0,
                "station": route[f"{end}_station"],
                "system": route[f"{end}_system"],
            }
            for route in routes
            for end in ("from", "to")
        ]
        facts, hint = (
            partial(read_station_facts, ctx)(stations) if stations else ([], None)
        )
        time_model, time_model_payload = partial(time_model_api._read_time_model, ctx)(
            ship_id
        )
        trips = []
        for i, route in enumerate(routes):
            x, y = (
                with_inara_dist_ls(
                    facts[2 * i + n], route.get(f"{end}_station_distance")
                )
                for n, end in enumerate(("from", "to"))
            )
            found = estimate_trip(
                x, y, laden_jump_range_ly=laden, time_model=time_model
            )
            per_trip = parse_credit_amount(route.get("profit_per_trip"))
            inara_per_hour = parse_credit_amount(route.get("profit_per_hour"))
            trips.append(
                {
                    **asdict(found),
                    "profit_per_hour": route_profit_per_hour(per_trip, found.trip_s),
                    "inara_profit_per_hour": inara_per_hour,
                    # Inara's own trip time, from its profit per trip and per hour.
                    "inara_trip_s": round(per_trip * 3600 / inara_per_hour)
                    if per_trip and inara_per_hour
                    else None,
                }
            )
        name = (getattr(ship, "ship_name", None) or "").strip()
        return {
            "trips": trips,
            "ship": {
                "id": ship_id,
                "type": getattr(ship, "ship_type", None),
                "name": name or None,
                # A blank in-game name falls back to type and ident as the trip time fit knows the ship.
                "label": name
                or time_model_payload.get("ship_label")
                or getattr(ship, "ship_type", None),
                "laden_jump_range_ly": laden,
            },
            "time_model": time_model_payload,
            "hint": hint,
        }

    return JSONResponse(await asyncio.to_thread(estimate))


def read_trip(
    ctx: ServerContext,
    market_x: MarketSnapshot,
    market_y: MarketSnapshot,
    laden: float,
    ship_id: int | None,
) -> dict[str, Any]:
    """Estimated trip time (station facts, here or from the hub) and measured haul profit per hour."""
    stations = [
        {"market_id": m.market_id, "station": m.station, "system": m.system}
        for m in (market_x, market_y)
    ]
    facts, hint = partial(read_station_facts, ctx)(stations)
    time_model, time_model_payload = partial(time_model_api._read_time_model, ctx)(
        ship_id
    )
    estimate = estimate_trip(
        facts[0], facts[1], laden_jump_range_ly=laden, time_model=time_model
    )
    trip: dict[str, Any] = {
        **asdict(estimate),
        "time_model": time_model_payload,
        "stations": {"x": asdict(facts[0]), "y": asdict(facts[1])},
        "hint": hint,
    }
    if ctx.peer_link is not None:
        trip["hub"] = ctx.peer_link.hub_label
    return {"trip": trip}


def read_measured(
    ctx: ServerContext,
    market_x: MarketSnapshot,
    market_y: MarketSnapshot,
    ship: Any,
    current_laden: float,
    window: str,
    since: datetime | None,
    until: datetime,
) -> dict[str, Any]:
    """Measured profit per hour for the current ship: every node's runs on a hub, this server's own
    standalone, and the hub's answer on a peer."""
    ship_id = getattr(ship, "ship_id", None)
    measured = None
    hint = None
    if ctx.peer_link is not None:
        body = {
            "stations": [
                {"station": m.station, "system": m.system} for m in (market_x, market_y)
            ],
            "ship_id": ship_id,
            "window": window,
        }
        try:
            reply = ctx.peer_link.request(
                REQUEST_MEASURED, body, timeout_s=ctx.peer_link.request_timeout_s
            )
            measured = reply.body["measured"] if reply.status == 200 else None
            if reply.status != 200:
                hint = f"Hub {ctx.peer_link.hub_label}: {reply.body.get('detail')}"
        except (HubUnreachable, KeyError, TypeError, AttributeError) as exc:
            hint = hub_unreachable_detail(ctx.peer_link.hub_label, exc)
    else:
        try:
            rows, _ = partial(read_history, ctx)()
            found = measured_route(
                rows, market_x, market_y, ship_id=ship_id, since=since, until=until
            )
            measured = asdict(found) if found is not None else None
        except (OSError, ValueError):
            measured = None
    return {
        "measured": measured,
        "measured_hint": hint,
        "measured_window": window,
        "measured_ship": {
            "id": ship_id,
            "type": getattr(ship, "ship_type", None),
            "name": getattr(ship, "ship_name", None),
            "laden_jump_range_ly": current_laden,
        },
    }


def station_facts(
    ctx: ServerContext, stations: list[dict[str, Any]]
) -> list[StationFacts]:
    """Facts from this server's store, then Ardent for what it lacks; a peer's requests land here too."""
    store = None
    if ctx.market_database_file is not None and ctx.market_database_file.exists():
        try:
            store = sqlite3.connect(
                f"file:{ctx.market_database_file}?mode=ro", uri=True
            )
        except sqlite3.Error:
            store = None
    try:
        sources: list[tuple[str, FactLookup]] = []
        if store is not None:
            sources.append(("store", store_lookup(store)))
        if ctx.ardent_lookup is not None:
            # Asked only for what the store lacks; a failed lookup just leaves "-".
            sources.append(("ardent", ctx.ardent_lookup))
        return [
            gather_facts(
                int(s["market_id"]), str(s["station"]), str(s["system"]), sources
            )
            for s in stations
        ]
    finally:
        if store is not None:
            store.close()


def answer_station_facts(ctx: ServerContext, body: Any) -> LinkReply:
    entries = body.get("stations") if isinstance(body, dict) else None
    if not isinstance(entries, list) or not all(
        isinstance(entry, dict) and {"market_id", "station", "system"} <= entry.keys()
        for entry in entries
    ):
        return LinkReply(
            400,
            {
                "detail": 'body must be {"stations": [{market_id, station, system}, ...]}'
            },
        )
    return LinkReply(
        200,
        {"stations": [asdict(facts) for facts in partial(station_facts, ctx)(entries)]},
    )


def answer_market_prices(ctx: ServerContext, body: Any) -> LinkReply:
    """EDDN prices by market id from this server's store, for a peer's Best deal."""
    market_ids = body.get("market_ids") if isinstance(body, dict) else None
    if not isinstance(market_ids, list) or not all(
        isinstance(market_id, int) for market_id in market_ids
    ):
        return LinkReply(
            400, {"detail": 'body must be {"market_ids": [market_id, ...]}'}
        )
    names = {
        item.commodity: item.name
        for snapshot in partial(read_recent_markets, ctx)()
        for item in market_items(snapshot)
    }
    try:
        stored = read_stored_prices(ctx.market_database_file, market_ids, names)
    except sqlite3.Error as exc:
        return LinkReply(503, {"detail": f"Cannot read the market database: {exc}"})
    return LinkReply(
        200,
        {
            "markets": {
                str(market_id): {
                    "updated_at": prices.updated_at,
                    "items": [asdict(item) for item in prices.items],
                }
                for market_id, prices in stored.items()
            }
        },
    )


def answer_carrier_names(ctx: ServerContext, body: Any) -> LinkReply:
    """Fleet carrier display names by callsign, from this server's store; a peer's requests land here too."""
    callsigns = body.get("callsigns") if isinstance(body, dict) else None
    if not isinstance(callsigns, list) or not all(
        isinstance(callsign, str) for callsign in callsigns
    ):
        return LinkReply(400, {"detail": 'body must be {"callsigns": [callsign, ...]}'})
    if (
        ctx.market_database_file is None
        or not ctx.market_database_file.exists()
        or not callsigns
    ):
        return LinkReply(200, {"names": {}})
    try:
        store = sqlite3.connect(f"file:{ctx.market_database_file}?mode=ro", uri=True)
    except sqlite3.Error as exc:
        return LinkReply(503, {"detail": f"Cannot read the market database: {exc}"})
    try:
        marks = ",".join("?" * len(callsigns))
        rows = store.execute(
            f"SELECT callsign, name FROM carrier_name WHERE callsign IN ({marks})",
            callsigns,
        )
        return LinkReply(200, {"names": dict(rows.fetchall())})
    except sqlite3.Error as exc:
        return LinkReply(503, {"detail": f"Cannot read the market database: {exc}"})
    finally:
        store.close()


async def carrier_names_endpoint(ctx: ServerContext, request: Request) -> JSONResponse:
    """`?callsign=Q8N-BVT&callsign=...` -> {"names": {callsign: name}}; only callsigns with a known name."""
    auth_failure = ctx.require_http_auth(request)
    if auth_failure is not None:
        return auth_failure
    body = {"callsigns": request.query_params.getlist("callsign")[:200]}
    if ctx.peer_link is not None:
        return await ctx.ask_hub(REQUEST_CARRIER_NAMES, body)
    return link_reply_response(
        await asyncio.to_thread(partial(answer_carrier_names, ctx), body)
    )


def answer_station_types(ctx: ServerContext, body: Any) -> LinkReply:
    """Station types by system/name pair, answered from the hub's market store."""
    entries = body.get("stations") if isinstance(body, dict) else None
    if not isinstance(entries, list) or not all(
        isinstance(entry, dict)
        and isinstance(entry.get("system"), str)
        and isinstance(entry.get("station"), str)
        for entry in entries
    ):
        return LinkReply(
            400, {"detail": 'body must be {"stations": [{system, station}, ...]}'}
        )
    if (
        ctx.market_database_file is None
        or not ctx.market_database_file.exists()
        or not entries
    ):
        return LinkReply(200, {"stations": []})
    try:
        with closing(
            sqlite3.connect(f"file:{ctx.market_database_file}?mode=ro", uri=True)
        ) as store:
            stations = []
            for entry in entries[:200]:
                row = store.execute(
                    "SELECT station.type FROM station JOIN system ON station.system_address = system.address"
                    " WHERE system.name = ? COLLATE NOCASE AND station.name = ? COLLATE NOCASE"
                    " ORDER BY station.updated_at DESC LIMIT 1",
                    (entry["system"], entry["station"]),
                ).fetchone()
                if row and row[0]:
                    stations.append(
                        {
                            "system": entry["system"],
                            "station": entry["station"],
                            "type": row[0],
                            "is_surface": row[0] in SURFACE_TYPES,
                        }
                    )
            return LinkReply(200, {"stations": stations})
    except sqlite3.Error as exc:
        return LinkReply(503, {"detail": f"Cannot read the market database: {exc}"})


async def station_types_endpoint(ctx: ServerContext, request: Request) -> JSONResponse:
    auth_failure = ctx.require_http_auth(request)
    if auth_failure is not None:
        return auth_failure
    systems = request.query_params.getlist("system")
    stations = request.query_params.getlist("station")
    if len(systems) != len(stations):
        return JSONResponse(
            {"detail": "system and station must be paired by position"},
            status_code=400,
        )
    body = {
        "stations": [
            {"system": system, "station": station}
            for system, station in zip(systems[:200], stations[:200], strict=False)
        ]
    }
    if ctx.peer_link is not None:
        return await ctx.ask_hub(REQUEST_STATION_TYPES, body)
    return link_reply_response(
        await asyncio.to_thread(partial(answer_station_types, ctx), body)
    )


def answer_fleet_carriers(ctx: ServerContext, body: Any) -> LinkReply:
    """Where our fleet carriers are, from every node's journal events; a peer's requests land here too."""
    if ctx.journal_events_file is None or not ctx.journal_events_file.exists():
        return LinkReply(200, {"carriers": []})
    try:
        db = sqlite3.connect(f"file:{ctx.journal_events_file}?mode=ro", uri=True)
    except sqlite3.Error as exc:
        return LinkReply(503, {"detail": f"Cannot read the journal events: {exc}"})
    try:
        return LinkReply(
            200,
            {"carriers": [asdict(position) for position in read_carrier_positions(db)]},
        )
    except sqlite3.Error as exc:
        return LinkReply(503, {"detail": f"Cannot read the journal events: {exc}"})
    finally:
        db.close()


async def fleet_carriers_endpoint(ctx: ServerContext, request: Request) -> JSONResponse:
    """{"carriers": [...]}: the hub answers from its own store whichever node a page picked."""
    auth_failure = ctx.require_http_auth(request)
    if auth_failure is not None:
        return auth_failure
    if ctx.peer_link is not None:
        return await ctx.ask_hub(REQUEST_FLEET_CARRIERS, {})
    return link_reply_response(
        await asyncio.to_thread(partial(answer_fleet_carriers, ctx), {})
    )


def answer_carrier_targets(ctx: ServerContext, body: Any) -> LinkReply:
    """The hub computes jump targets from its stores, independent of the viewed node."""
    targets = body.get("targets") if isinstance(body, dict) else None
    labels = ("current", "haul_from", "haul_to")
    if (
        not isinstance(targets, list)
        or len(targets) > len(labels)
        or not all(
            isinstance(target, dict)
            and target.get("label") in labels
            and isinstance(target.get("system"), str)
            and target["system"].strip()
            for target in targets
        )
    ):
        return LinkReply(
            400,
            {"detail": "body must contain targets with label and nonempty system"},
        )
    if ctx.journal_events_file is None or not ctx.journal_events_file.exists():
        return LinkReply(200, {"carriers": []})
    journal_db = None
    market_db = None
    try:
        journal_db = sqlite3.connect(
            f"file:{ctx.journal_events_file}?mode=ro", uri=True
        )
        carriers = read_carrier_positions(journal_db)
        if ctx.market_database_file is not None and ctx.market_database_file.exists():
            market_db = sqlite3.connect(
                f"file:{ctx.market_database_file}?mode=ro", uri=True
            )
        names = [carrier.system for carrier in carriers if carrier.system]
        names.extend(target["system"] for target in targets)
        coords = {
            name.casefold(): value
            for name, value in fleet_carrier.read_system_coords(
                journal_db, market_db, names
            ).items()
        }
        return LinkReply(
            200,
            {
                "carriers": [
                    {
                        "carrier_id": carrier.carrier_id,
                        "targets": [
                            asdict(
                                fleet_carrier.jump_target(
                                    target["label"],
                                    target["system"],
                                    carrier=carrier,
                                    carrier_coords=coords.get(
                                        (carrier.system or "").casefold()
                                    ),
                                    target_coords=coords.get(
                                        target["system"].casefold()
                                    ),
                                )
                            )
                            for target in targets
                        ],
                    }
                    for carrier in carriers
                ]
            },
        )
    except sqlite3.Error as exc:
        return LinkReply(503, {"detail": f"Cannot read carrier target data: {exc}"})
    finally:
        if market_db is not None:
            market_db.close()
        if journal_db is not None:
            journal_db.close()


async def carrier_targets_endpoint(
    ctx: ServerContext, request: Request
) -> JSONResponse:
    auth_failure = ctx.require_http_auth(request)
    if auth_failure is not None:
        return auth_failure
    body = {
        "targets": [
            {"label": label, "system": system}
            for label in ("current", "haul_from", "haul_to")
            if (system := request.query_params.get(label, "").strip())
        ]
    }
    if ctx.peer_link is not None:
        return await ctx.ask_hub(REQUEST_CARRIER_TARGETS, body)
    return link_reply_response(
        await asyncio.to_thread(partial(answer_carrier_targets, ctx), body)
    )


def answer_measured(ctx: ServerContext, body: Any) -> LinkReply:
    """A peer's Best deal measured profit per hour, from the central history."""
    stations = body.get("stations") if isinstance(body, dict) else None
    if (
        not isinstance(stations, list)
        or len(stations) != 2
        or not all(
            isinstance(entry, dict)
            and isinstance(entry.get("station"), str)
            and isinstance(entry.get("system"), str)
            for entry in stations
        )
    ):
        return LinkReply(
            400,
            {
                "detail": 'body must be {"stations": [{station, system}, {station, system}], ...}'
            },
        )
    ship_id = body.get("ship_id")
    window = body.get("window")
    if (
        ship_id is not None
        and (not isinstance(ship_id, int) or isinstance(ship_id, bool))
    ) or window not in _app.MEASURED_WINDOWS:
        return LinkReply(
            400,
            {
                "detail": f"ship_id must be a number or null, window one of {', '.join(_app.MEASURED_WINDOWS)}"
            },
        )
    since, until, _ = parse_window(window, datetime.now(SystemLocalTimezone()))
    x, y = (StationName(entry["station"], entry["system"]) for entry in stations)
    try:
        rows, _ = partial(read_history, ctx)()
    except (OSError, ValueError) as exc:
        return LinkReply(503, {"detail": f"Cannot read haul history: {exc}"})
    found = measured_route(rows, x, y, ship_id=ship_id, since=since, until=until)
    return LinkReply(200, {"measured": asdict(found) if found is not None else None})


HAUL_TRIPS_LIMIT = 100


def _ship_id_value(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _ship_cargo_capacity(data: object) -> int:
    return _cargo_capacity(getattr(data, "ship", None))


def _cargo_capacity(ship: object) -> int:
    cargo_capacity = getattr(ship, "cargo_capacity", None)
    return (
        cargo_capacity if isinstance(cargo_capacity, int) and cargo_capacity > 0 else 0
    )


def _priced_market_payload(priced: PricedMarket) -> dict[str, Any]:
    return {
        "market_id": priced.market_id,
        "source": priced.source,
        "prices_at": priced.prices_at,
    }


def _stored_prices_from_payload(
    markets: Any, names: dict[str, str]
) -> dict[int, StoredPrices]:
    """The hub's `answer_market_prices` body, with this node's own commodity names where it has them."""
    if not isinstance(markets, dict):
        raise TypeError("markets must be an object")
    stored = {}
    for market_id, entry in markets.items():
        items = tuple(
            replace(MarketItem(**item), name=names.get(item["commodity"], item["name"]))
            for item in entry["items"]
        )
        stored[int(market_id)] = StoredPrices(
            market_id=int(market_id), updated_at=float(entry["updated_at"]), items=items
        )
    return stored


def _market_snapshot_payload(snapshot: MarketSnapshot) -> dict[str, Any]:
    return {
        "market_id": snapshot.market_id,
        "station": snapshot.station,
        "system": snapshot.system,
        "station_type": snapshot.station_type,
        "timestamp": snapshot.timestamp,
        "items": [asdict(item) for item in market_items(snapshot)],
    }


def register(ctx: ServerContext) -> list[BaseRoute]:
    return [
        Route("/api/haul-stats", partial(haul_stats_endpoint, ctx)),
        Route("/api/recent-markets", partial(recent_markets, ctx)),
        Route("/api/market-compare", partial(market_compare, ctx)),
        Route("/api/haul-trips", partial(haul_trips, ctx), methods=["POST"]),
        Route("/api/carrier-names", partial(carrier_names_endpoint, ctx)),
        Route("/api/station-types", partial(station_types_endpoint, ctx)),
        Route("/api/fleet-carriers", partial(fleet_carriers_endpoint, ctx)),
        Route("/api/fleet-carrier-targets", partial(carrier_targets_endpoint, ctx)),
    ]

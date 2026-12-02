from __future__ import annotations

import asyncio
import json
import logging
import math
import sqlite3
import time
from collections.abc import Callable, Mapping
from dataclasses import replace
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any

from edcr.control_room.server import (
    eddn_api,
    haul_search,
    hub_api,
    markets_api,
    session_ws,
)
from edcr.control_room.server import route_compare as route_compare_api
from edcr.control_room.server.context import (
    NodeLoop,
    ServerContext,
    link_reply_response,
)
from edcr.control_room.server.haul_search import _coords as _coords
from edcr.control_room.server.haul_search import (
    _haul_search_error_response as _haul_search_error_response,
)
from edcr.control_room.server.haul_search import (
    _haul_search_from_payload as _haul_search_from_payload,
)
from edcr.control_room.server.haul_search import (
    _haul_search_query_params as _haul_search_query_params,
)
from edcr.control_room.server.haul_search import (
    _haul_search_response as _haul_search_response,
)
from edcr.control_room.server.haul_search import (
    _haul_search_success_response as _haul_search_success_response,
)
from edcr.control_room.server.haul_search import _HaulSearch as _HaulSearch
from edcr.control_room.server.haul_search import _HaulSearchError as _HaulSearchError
from edcr.control_room.server.haul_search import (
    _inara_access_check_detail as _inara_access_check_detail,
)
from edcr.control_room.server.haul_search import _numberish_string as _numberish_string
from edcr.control_room.server.haul_search import _payload_string as _payload_string
from edcr.control_room.server.haul_search import (
    _route_matches_destination as _route_matches_destination,
)
from edcr.control_room.server.haul_search import _run_haul_search as _run_haul_search
from edcr.control_room.server.haul_search import (
    _run_hub_haul_search as _run_hub_haul_search,
)
from edcr.control_room.server.haul_search import (
    _save_haul_search_defaults as _save_haul_search_defaults,
)
from edcr.control_room.server.haul_search import (
    _trade_route_to_payload as _trade_route_to_payload,
)
from edcr.control_room.server.markets_api import HAUL_TRIPS_LIMIT as HAUL_TRIPS_LIMIT
from edcr.control_room.server.markets_api import _cargo_capacity as _cargo_capacity
from edcr.control_room.server.markets_api import (
    _market_snapshot_payload as _market_snapshot_payload,
)
from edcr.control_room.server.markets_api import (
    _priced_market_payload as _priced_market_payload,
)
from edcr.control_room.server.markets_api import (
    _ship_cargo_capacity as _ship_cargo_capacity,
)
from edcr.control_room.server.markets_api import _ship_id_value as _ship_id_value
from edcr.control_room.server.markets_api import (
    _stored_prices_from_payload as _stored_prices_from_payload,
)
from edcr.control_room.server.route_compare import (
    RouteCompareError as RouteCompareError,
)
from edcr.control_room.server.route_compare import (
    _cache_comparison_spansh_route as _cache_comparison_spansh_route,
)
from edcr.control_room.server.route_compare import (
    _publish_spansh_route_ready as _publish_spansh_route_ready,
)
from edcr.control_room.server.route_compare import (
    _spansh_route_error as _spansh_route_error,
)
from edcr.control_room.server.route_compare import (
    build_and_cache_live_comparison as build_and_cache_live_comparison,
)
from edcr.control_room.server.route_compare import (
    fetch_and_cache_spansh_route as fetch_and_cache_spansh_route,
)
from edcr.control_room.server.session_ws import NODE_RETRY_S as NODE_RETRY_S
from edcr.control_room.server.session_ws import (
    _active_spansh_route_payload as _active_spansh_route_payload,
)
from edcr.control_room.server.session_ws import (
    _command_execution_failed_error as _command_execution_failed_error,
)
from edcr.control_room.server.session_ws import (
    _handle_dispatch_route_all_in_one_async as _handle_dispatch_route_all_in_one_async,
)
from edcr.control_room.server.session_ws import (
    _handle_search_haul_routes_message_async as _handle_search_haul_routes_message_async,
)
from edcr.control_room.server.session_ws import (
    _handle_session_message as _handle_session_message,
)
from edcr.control_room.server.session_ws import (
    _handle_session_message_async as _handle_session_message_async,
)
from edcr.control_room.server.session_ws import (
    _persist_route_state as _persist_route_state,
)
from edcr.control_room.server.session_ws import (
    _publish_route_hydrate as _publish_route_hydrate,
)
from edcr.control_room.server.session_ws import (
    _receive_session_messages as _receive_session_messages,
)
from edcr.control_room.server.session_ws import _response_error as _response_error
from edcr.control_room.server.session_ws import (
    _send_session_messages as _send_session_messages,
)
from edcr.control_room.server.session_ws import (
    _server_hydrate_data as _server_hydrate_data,
)
from edcr.control_room.server.session_ws import (
    _transport_unavailable_error as _transport_unavailable_error,
)
from edcr.control_room.server.session_ws import (
    node_offline_message as node_offline_message,
)
from edcr.control_room.server.session_ws import (
    session_start_messages as session_start_messages,
)

if TYPE_CHECKING:
    from edcr.market_snapshot import FileImport

logger = logging.getLogger(__name__)

from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from edcr.config import (
    TIME_MODEL_SOURCES,
    ConfigError,
    save_time_model,
)
from edcr.control_room.protocol import (
    SUPPORTED_COMMAND_MESSAGE_TYPES as SUPPORTED_COMMAND_MESSAGE_TYPES,
)
from edcr.control_room.protocol import (
    SUPPORTED_EVENT_MESSAGE_TYPES as SUPPORTED_EVENT_MESSAGE_TYPES,
)
from edcr.control_room.protocol import (
    SUPPORTED_MESSAGE_TYPES as SUPPORTED_MESSAGE_TYPES,
)
from edcr.control_room.protocol import (
    SUPPORTED_RESPONSE_MESSAGE_TYPES as SUPPORTED_RESPONSE_MESSAGE_TYPES,
)
from edcr.control_room.server import pages
from edcr.control_room.server.auth import ObserverServerAuth
from edcr.control_room.server.broker import InMemoryObserverSessionBroker
from edcr.control_room.server.commands import (
    ObserverSessionCommandHandler,
)
from edcr.control_room.server.pages import (
    _BROWSER_PROBE_PATH as _BROWSER_PROBE_PATH,
)
from edcr.control_room.server.pages import (
    _CHEAPEST_WEB_PATH as _CHEAPEST_WEB_PATH,
)
from edcr.control_room.server.pages import (
    _CONFIG_WEB_PATH as _CONFIG_WEB_PATH,
)
from edcr.control_room.server.pages import (
    _CONTROLS_WEB_PATH as _CONTROLS_WEB_PATH,
)
from edcr.control_room.server.pages import (
    _FC_MANAGEMENT_WEB_PATH as _FC_MANAGEMENT_WEB_PATH,
)
from edcr.control_room.server.pages import (
    _HAUL_WEB_ASSET_DIR as _HAUL_WEB_ASSET_DIR,
)
from edcr.control_room.server.pages import (
    _HAUL_WEB_CONFIG_SENTINEL as _HAUL_WEB_CONFIG_SENTINEL,
)
from edcr.control_room.server.pages import (
    _HAUL_WEB_PATH as _HAUL_WEB_PATH,
)
from edcr.control_room.server.pages import (
    _MARKETS_WEB_PATH as _MARKETS_WEB_PATH,
)
from edcr.control_room.server.pages import (
    _MESSAGE_SCHEMA_PATH as _MESSAGE_SCHEMA_PATH,
)
from edcr.control_room.server.pages import (
    _MISSIONS_WEB_PATH as _MISSIONS_WEB_PATH,
)
from edcr.control_room.server.pages import (
    _MULTI_HAUL_WEB_PATH as _MULTI_HAUL_WEB_PATH,
)
from edcr.control_room.server.pages import (
    _ROUTES_WEB_PATH as _ROUTES_WEB_PATH,
)
from edcr.control_room.server.pages import (
    _SERVICES_WEB_PATH as _SERVICES_WEB_PATH,
)
from edcr.control_room.server.pages import (
    _TRAVEL_WEB_PATH as _TRAVEL_WEB_PATH,
)
from edcr.control_room.server.pages import (
    BROWSER_PROBE_URL_PATH as BROWSER_PROBE_URL_PATH,
)
from edcr.control_room.server.pages import (
    CHEAPEST_WEB_URL_PATH as CHEAPEST_WEB_URL_PATH,
)
from edcr.control_room.server.pages import (
    CONFIG_WEB_URL_PATH as CONFIG_WEB_URL_PATH,
)
from edcr.control_room.server.pages import (
    CONTROL_ROOM_BROWSER_PROBE_HTML as CONTROL_ROOM_BROWSER_PROBE_HTML,
)
from edcr.control_room.server.pages import (
    CONTROL_ROOM_MESSAGE_SCHEMA as CONTROL_ROOM_MESSAGE_SCHEMA,
)
from edcr.control_room.server.pages import (
    CONTROLS_WEB_URL_PATH as CONTROLS_WEB_URL_PATH,
)
from edcr.control_room.server.pages import (
    FC_MANAGEMENT_WEB_URL_PATH as FC_MANAGEMENT_WEB_URL_PATH,
)
from edcr.control_room.server.pages import (
    HAUL_WEB_ASSET_URL_PATH as HAUL_WEB_ASSET_URL_PATH,
)
from edcr.control_room.server.pages import (
    HAUL_WEB_ENTRY_URL_PATH as HAUL_WEB_ENTRY_URL_PATH,
)
from edcr.control_room.server.pages import (
    HAUL_WEB_URL_PATH as HAUL_WEB_URL_PATH,
)
from edcr.control_room.server.pages import (
    MARKETS_WEB_URL_PATH as MARKETS_WEB_URL_PATH,
)
from edcr.control_room.server.pages import (
    MESSAGE_SCHEMA_URL_PATH as MESSAGE_SCHEMA_URL_PATH,
)
from edcr.control_room.server.pages import (
    MISSIONS_WEB_URL_PATH as MISSIONS_WEB_URL_PATH,
)
from edcr.control_room.server.pages import (
    MULTI_HAUL_WEB_URL_PATH as MULTI_HAUL_WEB_URL_PATH,
)
from edcr.control_room.server.pages import (
    ROUTES_WEB_URL_PATH as ROUTES_WEB_URL_PATH,
)
from edcr.control_room.server.pages import (
    SERVICES_WEB_URL_PATH as SERVICES_WEB_URL_PATH,
)
from edcr.control_room.server.pages import (
    TRAVEL_WEB_URL_PATH as TRAVEL_WEB_URL_PATH,
)
from edcr.control_room.server.pages import (
    _haul_web_config as _haul_web_config,
)
from edcr.control_room.server.pages import (
    _render_controls_web_html as _render_controls_web_html,
)
from edcr.control_room.server.pages import (
    _render_haul_web_html as _render_haul_web_html,
)
from edcr.control_room.server.pages import (
    _render_multi_haul_web_html as _render_multi_haul_web_html,
)
from edcr.control_room.server.pages import (
    _render_web_html as _render_web_html,
)
from edcr.control_room.server.peer_recommendations import PeerRecommendations
from edcr.eddn.routes import TimeModel
from edcr.hub.nodes import HubSide
from edcr.hub.peer import PeerLink
from edcr.hub.protocol import (
    REQUEST_CARRIER_NAMES,
    REQUEST_CARRIER_TARGETS,
    REQUEST_CHEAPEST_MARKETS,
    REQUEST_EDDN_ROUTES,
    REQUEST_EDDN_STATUS,
    REQUEST_FLEET_CARRIERS,
    REQUEST_HAUL_SEARCH,
    REQUEST_HAUL_STATS,
    REQUEST_MARKET_PRICES,
    REQUEST_MEASURED,
    REQUEST_NEAREST_SERVICES,
    REQUEST_STATION_FACTS,
    REQUEST_STATION_TYPES,
    REQUEST_TIME_MODEL,
    REQUEST_TRANSPORT_MISSIONS,
    HubUnreachable,
    LinkReply,
)
from edcr.hub.relay import (
    NODE_ACTIONS,
    NODE_READS,
)
from edcr.route_recommend_night import NightMode
from edcr.spansh_stations import (
    PostJson,
    post_json,
)
from edcr.trade_trip import (
    FactLookup,
)
from edcr.transport_missions import read_transport_missions
from edcr.trip_time_fit import (
    FitShip,
    TripTimeModels,
    model_from_payload,
    parse_fit_ship,
)


def build_observer_server_app(
    *,
    start_eddn: Callable[[], None],
    # Export returns a file in its own temporary directory; the response owns cleanup.
    export_market_db: Callable[[bool], Path] | None,
    import_market_db: Callable[[Path], FileImport] | None,
    database_upload_limit: int = 512 * 1024 * 1024,
    data_provider: Callable[[], object],
    command_handler: ObserverSessionCommandHandler | None,
    broker: InMemoryObserverSessionBroker,
    auth: ObserverServerAuth,
    web_default_access_token: str = "",
    journal_dir: Path | None = None,
    haul_runs_file: Path | None = None,
    recent_markets_file: Path | None = None,
    eddn_status: Callable[[], dict[str, Any]] | None = None,
    market_database_file: Path | None = None,
    # Hub and standalone: every node's journal events (`edcr.journal_store`); None on a peer.
    journal_events_file: Path | None = None,
    # The trip time model: configured, or fitted per ship from the journal store. None keeps the defaults.
    time_models: TripTimeModels | None = None,
    # Where `POST /api/time-model` saves the trip time settings; None cannot save them.
    config_file: Path | None = None,
    ardent_lookup: FactLookup | None = None,
    # Peer role: the link to the hub, which answers searches, routes and station facts.
    peer_link: PeerLink | None = None,
    # Hub role: the nodes that said hello, where their outbox items go and the token they present.
    hub_side: HubSide | None = None,
    peer_recommendations: PeerRecommendations | None = None,
    # Better routes callouts quiet at night; None: no switch on the haul page.
    night_mode: NightMode | None = None,
    spansh_post: PostJson = post_json,
    route_compare_navroute_wait_seconds: float = 6.0,
    route_compare_compare_retry_attempts: int = 3,
) -> Starlette:
    if time_models is None:
        time_models = TripTimeModels(
            configured=TimeModel(),
            source="config",
            fit_days=14.0,
            fit_ship="current",
            connect=None,
            clock=time.time,
        )

    ctx = ServerContext(
        start_eddn=start_eddn,
        export_market_db=export_market_db,
        import_market_db=import_market_db,
        database_upload_limit=database_upload_limit,
        data_provider=data_provider,
        command_handler=command_handler,
        broker=broker,
        auth=auth,
        web_default_access_token=web_default_access_token,
        journal_dir=journal_dir,
        haul_runs_file=haul_runs_file,
        recent_markets_file=recent_markets_file,
        eddn_status=eddn_status,
        market_database_file=market_database_file,
        journal_events_file=journal_events_file,
        time_models=time_models,
        config_file=config_file,
        ardent_lookup=ardent_lookup,
        peer_link=peer_link,
        hub_side=hub_side,
        peer_recommendations=peer_recommendations,
        night_mode=night_mode,
        spansh_post=spansh_post,
        route_compare_navroute_wait_seconds=route_compare_navroute_wait_seconds,
        route_compare_compare_retry_attempts=route_compare_compare_retry_attempts,
        node_loop=NodeLoop(),
        database_io_lock=asyncio.Lock(),
        eddn_enable_lock=asyncio.Lock(),
        node_reads={},
        node_actions={},
        link_handlers={},
    )

    run_command = partial(hub_api.run_command, ctx)
    stop_routine = partial(hub_api.stop_routine, ctx)
    input_timing_read = partial(hub_api.input_timing_read, ctx)
    input_timing_save = partial(hub_api.input_timing_save, ctx)
    node_action_endpoint = partial(hub_api.node_action_endpoint, ctx)
    answer_node_action = partial(hub_api.answer_node_action, ctx)
    node_read_endpoint = partial(hub_api.node_read_endpoint, ctx)
    answer_node_read = partial(hub_api.answer_node_read, ctx)

    answer_eddn_status = partial(eddn_api.answer_eddn_status, ctx)
    answer_peer_eddn_routes = partial(eddn_api.answer_peer_eddn_routes, ctx)
    answer_cheapest_markets = partial(eddn_api.answer_cheapest_markets, ctx)
    answer_nearest_services = partial(eddn_api.answer_nearest_services, ctx)

    answer_haul_stats = partial(markets_api.answer_haul_stats, ctx)
    journal_ledger = partial(markets_api.journal_ledger, ctx)
    answer_station_facts = partial(markets_api.answer_station_facts, ctx)
    answer_market_prices = partial(markets_api.answer_market_prices, ctx)
    answer_carrier_names = partial(markets_api.answer_carrier_names, ctx)
    answer_station_types = partial(markets_api.answer_station_types, ctx)
    answer_fleet_carriers = partial(markets_api.answer_fleet_carriers, ctx)
    answer_carrier_targets = partial(markets_api.answer_carrier_targets, ctx)
    answer_measured = partial(markets_api.answer_measured, ctx)
    read_time_model = partial(_read_time_model, ctx)

    route_compare = partial(route_compare_api.route_compare, ctx)
    route_compare_config = partial(route_compare_api.route_compare_config, ctx)
    spansh_route = partial(route_compare_api.spansh_route, ctx)

    answer_haul_search = partial(haul_search.answer_haul_search, ctx)

    answer_node_command = partial(session_ws.answer_node_command, ctx)
    open_node_session = partial(session_ws.open_node_session, ctx)

    # This server's own node: the hub's local node, or the peer itself; a standalone server has none.
    own_node = (
        hub_side.registry.local
        if hub_side is not None
        else peer_link.hello
        if peer_link is not None
        else None
    )

    def answer_time_model(body: Any) -> LinkReply:
        """A peer's trip time model for its ship."""
        if not isinstance(body, dict):
            return LinkReply(400, {"detail": "body must be a JSON object"})
        try:
            view = (
                parse_fit_ship(body["view"]) if body.get("view") is not None else None
            )
        except ValueError as exc:
            return LinkReply(400, {"detail": str(exc)})
        return LinkReply(
            200, ctx.time_models.payload(_ship_id_value(body.get("ship_id")), view)
        )

    async def time_model_endpoint(params: Mapping[str, str]) -> JSONResponse:
        """Both trip time sets for the viewed node's ship, and which is in use; `fit=` shows another fit.
        The hub answers for any node itself, since it keeps every node's journal events."""
        try:
            view = parse_fit_ship(params["fit"]) if params.get("fit") else None
        except ValueError as exc:
            return JSONResponse({"detail": str(exc)}, status_code=400)
        ship_id = _ship_id_value(getattr(ctx.viewed_ship(params), "ship_id", None))
        payload = await asyncio.to_thread(lambda: read_time_model(ship_id, view)[1])
        return JSONResponse(payload)

    def answer_transport_missions(body: Any) -> LinkReply:
        """Courier mission history from the stored journal events."""
        if not isinstance(body, dict):
            return LinkReply(400, {"detail": "body must be an object"})
        node_id = body.get("node_id")
        if node_id is not None and (
            not isinstance(node_id, str) or not node_id.strip()
        ):
            return LinkReply(400, {"detail": "node_id must be a nonempty string"})
        if ctx.journal_events_file is None or not ctx.journal_events_file.exists():
            return LinkReply(200, {"missions": []})
        try:
            db = sqlite3.connect(f"file:{ctx.journal_events_file}?mode=ro", uri=True)
        except sqlite3.Error as exc:
            return LinkReply(503, {"detail": f"Cannot read the journal events: {exc}"})
        try:
            return LinkReply(200, {"missions": read_transport_missions(db, node_id)})
        except sqlite3.Error as exc:
            return LinkReply(503, {"detail": f"Cannot read the journal events: {exc}"})
        finally:
            db.close()

    async def transport_missions_endpoint(request: Request) -> JSONResponse:
        auth_failure = ctx.require_http_auth(request)
        if auth_failure is not None:
            return auth_failure
        node_id = own_node.node_id if own_node is not None else None
        if ctx.peer_link is not None:
            return await ctx.ask_hub(REQUEST_TRANSPORT_MISSIONS, {"node_id": node_id})
        if ctx.hub_side is not None:
            node_id = (request.query_params.get("node") or "").strip() or node_id
        return link_reply_response(
            await asyncio.to_thread(answer_transport_missions, {"node_id": node_id})
        )

    ctx.link_handlers.update(
        {
            REQUEST_HAUL_SEARCH: answer_haul_search,
            REQUEST_EDDN_ROUTES: answer_peer_eddn_routes,
            REQUEST_CHEAPEST_MARKETS: answer_cheapest_markets,
            REQUEST_NEAREST_SERVICES: answer_nearest_services,
            REQUEST_TIME_MODEL: answer_time_model,
            REQUEST_EDDN_STATUS: answer_eddn_status,
            REQUEST_STATION_FACTS: answer_station_facts,
            REQUEST_HAUL_STATS: answer_haul_stats,
            REQUEST_MEASURED: answer_measured,
            REQUEST_CARRIER_NAMES: answer_carrier_names,
            REQUEST_STATION_TYPES: answer_station_types,
            REQUEST_FLEET_CARRIERS: answer_fleet_carriers,
            REQUEST_TRANSPORT_MISSIONS: answer_transport_missions,
            REQUEST_CARRIER_TARGETS: answer_carrier_targets,
            REQUEST_MARKET_PRICES: answer_market_prices,
        }
    )

    # Plan 0015 step 5: a hub page looks at one node with `?node=<node_id>`; the hub's own game needs none.

    # Page reads that answer for the node a page looks at; a hub relays them to a peer, and the peer
    # answers them here too. Hub-owned data (history, EDDN status, hub status) is not among them.
    ctx.node_reads.update(
        {
            "/api/route-compare": route_compare,
            "/api/route-compare/config": route_compare_config,
            "/api/spansh-route": spansh_route,
            "/api/journal-ledger": journal_ledger,
            "/api/input-timing": input_timing_read,
        }
    )
    assert ctx.node_reads.keys() == NODE_READS
    # Page actions that run on the node a page drives (plan 0015 step 6); the body is JSON.
    ctx.node_actions.update(
        {
            "/api/command": run_command,
            "/api/stop": stop_routine,
            "/api/input-timing": input_timing_save,
        }
    )
    assert ctx.node_actions.keys() == NODE_ACTIONS

    # Hub pages' work on this peer runs on one loop, as a local page's runs on the server's.

    async def time_model_route(request: Request) -> JSONResponse:
        """GET: both trip time sets for the viewed node's ship. POST: save the configured set and which set
        is used, into `config.toml`, live. Only the server that keeps the journal events saves them."""
        auth_failure = ctx.require_http_auth(request)
        if auth_failure is not None:
            return auth_failure
        if request.method == "GET":
            response = await time_model_endpoint(request.query_params)
            if response.status_code != 200:
                return response
            # Whether this server's page may save; a peer's answer from its hub says "hub".
            return JSONResponse(
                {**json.loads(bytes(response.body)), "editable": ctx.peer_link is None}
            )
        if ctx.peer_link is not None:
            return JSONResponse(
                {
                    "detail": f"The trip time settings live on the hub {ctx.peer_link.hub_label}; "
                    "change them on its /config page"
                },
                status_code=409,
            )
        if ctx.config_file is None:
            return JSONResponse(
                {"detail": "This server has no config file to save to"}, status_code=503
            )
        try:
            body = await request.json()
            model, source, fit_ship = _time_model_update(
                body,
                ctx.time_models.configured,
                ctx.time_models.source,
                ctx.time_models.fit_ship,
            )
        except ValueError as exc:
            return JSONResponse(
                {"detail": str(exc) or "body must be JSON"}, status_code=400
            )
        try:
            await asyncio.to_thread(
                save_time_model, ctx.config_file, model, source, fit_ship
            )
        except (OSError, ConfigError) as exc:
            return JSONResponse(
                {"detail": f"Cannot save {ctx.config_file}: {exc}"}, status_code=500
            )
        ctx.time_models.set_configured(model, source, fit_ship)
        return JSONResponse(
            {
                **await asyncio.to_thread(ctx.time_models.payload, ctx.own_ship_id()),
                "editable": True,
            }
        )

    page_routes = pages.register(ctx)
    session_ws_routes = session_ws.register(ctx)
    haul_search.register(ctx)
    route_compare_api.register(ctx)
    markets_api_routes = markets_api.register(ctx)
    eddn_api_routes = eddn_api.register(ctx)
    hub_api_routes = hub_api.register(ctx)
    app = Starlette(
        routes=[
            hub_api_routes[0],
            hub_api_routes[1],
            hub_api_routes[2],
            *page_routes[:-2],
            Route("/api/route-compare", node_read_endpoint("/api/route-compare")),
            Route(
                "/api/route-compare/config",
                node_read_endpoint("/api/route-compare/config"),
            ),
            Route("/api/spansh-route", node_read_endpoint("/api/spansh-route")),
            markets_api_routes[0],
            markets_api_routes[1],
            markets_api_routes[2],
            markets_api_routes[3],
            eddn_api_routes[0],
            eddn_api_routes[1],
            eddn_api_routes[2],
            eddn_api_routes[3],
            markets_api_routes[4],
            markets_api_routes[5],
            markets_api_routes[6],
            Route("/api/transport-missions", transport_missions_endpoint),
            markets_api_routes[7],
            eddn_api_routes[4],
            eddn_api_routes[5],
            eddn_api_routes[6],
            Route("/api/input-timing", node_read_endpoint("/api/input-timing")),
            Route(
                "/api/input-timing",
                node_action_endpoint("/api/input-timing", empty_body=None),
                methods=["POST"],
            ),
            Route("/api/time-model", time_model_route, methods=["GET", "POST"]),
            hub_api_routes[3],
            hub_api_routes[4],
            hub_api_routes[5],
            hub_api_routes[6],
            Route(
                "/api/command",
                node_action_endpoint("/api/command", empty_body=None),
                methods=["POST"],
            ),
            Route(
                "/api/stop",
                node_action_endpoint("/api/stop", empty_body={}),
                methods=["POST"],
            ),
            *page_routes[-2:],
            session_ws_routes[0],
            hub_api_routes[7],
            hub_api_routes[8],
        ]
    )
    # The hub's answers to peer requests, so tests drive a link session without a socket.
    app.state.link_handlers = ctx.link_handlers
    # A peer answers hub pages' channels and reads with these (`edcr.hub.relay.PeerRelay`).
    app.state.answer_node_read = answer_node_read
    app.state.answer_node_command = answer_node_command
    app.state.answer_node_action = answer_node_action
    app.state.open_node_session = open_node_session
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    async def _log_unhandled_exception(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception(
            "unhandled exception on %s %s", request.method, request.url.path
        )
        return JSONResponse({"detail": "internal server error"}, status_code=500)

    app.add_exception_handler(Exception, _log_unhandled_exception)
    return app


# Seconds between a hub page's tries to reach a node that is offline.


# Best deal's measured profit per hour window choices (haul_history.parse_window labels).
MEASURED_WINDOWS = ("48h", "7d", "30d", "all")
MEASURED_WINDOW_DEFAULT = "7d"


def _time_model_update(
    body: Any, configured: TimeModel, source: str, fit_ship: FitShip
) -> tuple[TimeModel, str, FitShip]:
    """The configured trip time set, source and fit after a `POST /api/time-model` body; fields left out stay."""
    if not isinstance(body, dict):
        raise ValueError("body must be a JSON object")
    source = body.get("source", source)
    if source not in TIME_MODEL_SOURCES:
        raise ValueError(f"source must be one of {', '.join(TIME_MODEL_SOURCES)}")
    values = body.get("configured", {})
    if not isinstance(values, dict):
        raise ValueError("configured must be an object of trip time fields")
    unknown = sorted(set(values) - set(TimeModel.__dataclass_fields__))
    if unknown:
        raise ValueError(f"Unknown trip time fields: {', '.join(unknown)}")
    for name, value in values.items():
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value < 0
        ):
            raise ValueError(f"{name} must be zero or a positive number")
    fit_ship = parse_fit_ship(body.get("fit_ship", fit_ship))
    return (
        replace(configured, **{name: float(value) for name, value in values.items()}),
        source,
        fit_ship,
    )


def _read_time_model(
    ctx: ServerContext, ship_id: int | None, view: FitShip | None = None
) -> tuple[TimeModel, dict[str, Any]]:
    """The trip time model for the ship and its `/api/time-model` payload (`view`: another fit to show);
    a peer asks its hub, which keeps the journal events and the settings, and falls back to its own
    configured model."""
    if ctx.peer_link is not None:
        try:
            reply = ctx.peer_link.request(
                REQUEST_TIME_MODEL,
                {"ship_id": ship_id, "view": view},
                timeout_s=ctx.peer_link.request_timeout_s,
            )
            model = (
                model_from_payload(reply.body.get("active"))
                if reply.status == 200
                else None
            )
            if model is not None:
                return model, {**reply.body, "hub": ctx.peer_link.hub_label}
        except (HubUnreachable, AttributeError):
            pass
    return ctx.time_models.active(ship_id).model, ctx.time_models.payload(ship_id, view)

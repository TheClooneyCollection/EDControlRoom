from __future__ import annotations

import asyncio
import json
import logging
import math
import sqlite3
import time
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import replace
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any

from edcr.control_room.server import eddn_api, haul_search, markets_api, session_ws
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
from starlette.routing import Route, WebSocketRoute
from starlette.websockets import WebSocket, WebSocketDisconnect

from edcr.config import (
    TIME_MODEL_SOURCES,
    ConfigError,
    save_time_model,
)
from edcr.control_room.protocol import (
    ACCESS_TOKEN_QUERY_PARAMETER,
    build_remote_observer_capabilities_payload,
    hydrate_message,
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
from edcr.control_room.server.auth import ObserverServerAuth, SharedAccessTokenAuth
from edcr.control_room.server.broker import InMemoryObserverSessionBroker
from edcr.control_room.server.commands import (
    ObserverSessionCommandHandler,
)
from edcr.control_room.server.input_timing import save_input_timing, timing_payload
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
from edcr.hub.nodes import HubLinkSession, HubSide, RequestHandler
from edcr.hub.peer import PeerLink
from edcr.hub.protocol import (
    PEER_LINK_PATH,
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
    NodeOffline,
    node_state,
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
    )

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

    async def health(request):
        data = ctx.data_provider()
        auth_description = ctx.auth.describe()
        return JSONResponse(
            {
                "status": "ok",
                "server_name": data.server_status.server_name,
                "server_version": data.server_status.server_version,
                "server_commit": data.server_status.server_commit,
                "observer_mode": True,
                "authentication_required": auth_description.authentication_required,
            }
        )

    async def capabilities(request):
        auth_failure = ctx.require_http_auth(request)
        if auth_failure is not None:
            return auth_failure
        data = ctx.data_provider()
        auth_description = ctx.auth.describe()
        return JSONResponse(
            build_remote_observer_capabilities_payload(
                capability_names=data.server_status.capability_names,
                server_version=data.server_status.server_version,
                authentication_required=auth_description.authentication_required,
                authentication_scheme=auth_description.authentication_scheme,
                authentication_supported_transports=auth_description.supported_transports,
                authentication_query_parameter_name=auth_description.query_parameter_name,
                message_schema_url=MESSAGE_SCHEMA_URL_PATH,
                browser_probe_url=BROWSER_PROBE_URL_PATH,
            )
        )

    async def hydrate(request):
        auth_failure = ctx.require_http_auth(request)
        if auth_failure is not None:
            return auth_failure
        return JSONResponse(
            hydrate_message(
                _server_hydrate_data(ctx.data_provider(), broker=ctx.broker)
            )
        )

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

    async def hub_status_endpoint(request: Request) -> JSONResponse:
        auth_failure = ctx.require_http_auth(request)
        if auth_failure is not None:
            return auth_failure
        # `muted`: the hub voices this node's callouts, so its own pages say why they are quiet.
        if ctx.peer_link is not None:
            return JSONResponse(
                {
                    **await asyncio.to_thread(ctx.peer_link.status),
                    "muted": ctx.broker.callouts_muted,
                }
            )
        if ctx.hub_side is not None:
            local = ctx.hub_side.registry.local
            return JSONResponse(
                {
                    "configured": True,
                    "role": "hub",
                    "node_id": local.node_id,
                    "node_name": local.name,
                    "peers_connected": ctx.hub_side.registry.connected_peers(),
                    "muted": ctx.broker.callouts_muted,
                }
            )
        return JSONResponse({"configured": False, "role": "standalone"})

    async def nodes_endpoint(request: Request) -> JSONResponse:
        auth_failure = ctx.require_http_auth(request)
        if auth_failure is not None:
            return auth_failure
        if ctx.hub_side is None:
            return JSONResponse({"detail": "Only a hub lists nodes"}, status_code=404)
        nodes = ctx.hub_side.registry.nodes()
        local_state = await asyncio.to_thread(lambda: node_state(ctx.data_provider()))
        return JSONResponse(
            {
                "nodes": [
                    {**node, "state": local_state} if node["local"] else node
                    for node in nodes
                ]
            }
        )

    async def recommend_night_endpoint(request: Request) -> JSONResponse:
        """Night mode for Better routes callouts on this server; POST {"enabled": bool} switches it."""
        auth_failure = ctx.require_http_auth(request)
        if auth_failure is not None:
            return auth_failure
        if ctx.night_mode is None:
            return JSONResponse(
                {"detail": "Night mode is not available"}, status_code=404
            )
        if request.method == "GET":
            return JSONResponse(ctx.night_mode.settings())
        try:
            return JSONResponse(ctx.night_mode.update(await request.json()))
        except ValueError as exc:
            return JSONResponse(
                {"detail": str(exc) or "body must be JSON"}, status_code=400
            )

    async def hub_voice_endpoint(request: Request) -> JSONResponse:
        """Which node the hub voices and whether its speakers are on (plan 0015 step 7); POST changes them."""
        auth_failure = ctx.require_http_auth(request)
        if auth_failure is not None:
            return auth_failure
        if ctx.hub_side is None:
            return JSONResponse({"detail": "Only a hub voices nodes"}, status_code=404)
        if request.method == "GET":
            return JSONResponse(ctx.hub_side.voice.settings())
        try:
            return JSONResponse(ctx.hub_side.voice.update(await request.json()))
        except ValueError as exc:
            return JSONResponse(
                {"detail": str(exc) or "body must be JSON"}, status_code=400
            )

    async def hub_voice_listen(websocket: WebSocket) -> None:
        """A hub page listening: the voice settings, then every voiced callout (text, WAV or null)."""
        if not ctx.auth.is_websocket_authorized(websocket):
            await websocket.close(code=4401, reason="authentication required")
            return
        if ctx.hub_side is None:
            await websocket.close(code=4404, reason="not a hub")
            return
        await websocket.accept()
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        remove = ctx.hub_side.voice.add_listener(
            lambda message: loop.call_soon_threadsafe(queue.put_nowait, message)
        )

        async def send() -> None:
            while True:
                await websocket.send_json(await queue.get())

        async def receive() -> None:
            # Only to notice the page going away.
            while True:
                await websocket.receive_text()

        tasks = {asyncio.create_task(send()), asyncio.create_task(receive())}
        try:
            done, pending_tasks = await asyncio.wait(
                tasks, return_when=asyncio.FIRST_COMPLETED
            )
            for task in pending_tasks:
                task.cancel()
            for task in done:
                task.result()
        except (WebSocketDisconnect, RuntimeError):
            pass
        finally:
            for task in tasks:
                task.cancel()
            remove()

    link_handlers: dict[str, RequestHandler] = {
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

    async def peer_link_endpoint(websocket: WebSocket) -> None:
        """A peer's link (plan 0015): hub only, hub token required."""
        if ctx.hub_side is None:
            await websocket.close(code=4404, reason="not a hub")
            return
        if not SharedAccessTokenAuth(ctx.hub_side.token).is_websocket_authorized(
            websocket
        ):
            await websocket.close(code=4401, reason="hub token required")
            return
        await websocket.accept()
        loop = asyncio.get_running_loop()
        send_lock = asyncio.Lock()
        requests: set[asyncio.Task[None]] = set()

        async def send(frames: list[dict[str, Any]]) -> None:
            async with send_lock:
                for frame in frames:
                    await websocket.send_json(frame)

        def send_soon(frame: dict[str, Any]) -> None:
            """Queue a relay frame (channel or read) from any thread; a closed socket just drops it."""
            future = asyncio.run_coroutine_threadsafe(send([frame]), loop)
            future.add_done_callback(lambda done: done.cancelled() or done.exception())

        session = HubLinkSession(
            registry=ctx.hub_side.registry,
            store_item=ctx.hub_side.store_item,
            handlers=link_handlers,
            relay=ctx.hub_side.relay,
            callout=ctx.hub_side.voice.callout,
            linked=ctx.hub_side.voice.node_linked,
            send=send_soon,
            log=logging.getLogger("edcr.hub").info,
        )

        async def answer(frame: dict[str, Any]) -> None:
            await send(await asyncio.to_thread(session.receive, frame))

        try:
            while not session.closed:
                frame = await websocket.receive_json()
                if (
                    session.hello is not None
                    and isinstance(frame, dict)
                    and frame.get("type") == "request"
                ):
                    # Searches take minutes; answer them alongside acks and pings.
                    task = asyncio.create_task(answer(frame))
                    requests.add(task)
                    task.add_done_callback(requests.discard)
                    continue
                await send(await asyncio.to_thread(session.receive, frame))
            await websocket.close(code=4400)
        except (WebSocketDisconnect, ValueError, RuntimeError):
            pass
        finally:
            for task in requests:
                task.cancel()
            session.close()

    async def run_command(body: Any) -> JSONResponse:
        raw_input = body.get("raw_input") if isinstance(body, dict) else None
        if not isinstance(raw_input, str) or not raw_input.strip():
            return JSONResponse(
                {"detail": "raw_input must be a non-empty command string"},
                status_code=400,
            )
        skip_delay = body.get("skip_delay")
        if skip_delay is not None and not isinstance(skip_delay, bool):
            return JSONResponse(
                {"detail": "skip_delay must be true or false"}, status_code=400
            )
        if ctx.command_handler is None:
            return JSONResponse(
                {"detail": "command execution is not available on this server"},
                status_code=503,
            )
        raw_input = raw_input.strip()
        try:
            # Same synchronous call as the websocket command.submit_input path.
            accepted = ctx.command_handler.submit_input(
                raw_input, skip_delay=skip_delay
            )
        except Exception as exc:
            logger.exception("submit_input dispatch failed")
            return JSONResponse(
                {"detail": str(exc) or "command execution failed"}, status_code=500
            )
        routine = ctx.data_provider().routine
        payload = {
            "accepted": accepted,
            "raw_input": raw_input,
            "routine_active": routine.routine_active,
            "active_routine_name": routine.active_routine_name,
        }
        if not accepted:
            busy_name = routine.active_routine_name or "a routine"
            payload["detail"] = (
                f"Refused: {busy_name} is already running. Stop it or wait for it to finish."
            )
            return JSONResponse(payload, status_code=409)
        return JSONResponse(payload)

    async def stop_routine(body: Any) -> JSONResponse:
        mode = body.get("mode", "now") if isinstance(body, dict) else None
        if mode not in {"now", "after_run"}:
            return JSONResponse(
                {"detail": "mode must be now or after_run"}, status_code=400
            )
        if ctx.command_handler is None:
            return JSONResponse(
                {"detail": "command execution is not available on this server"},
                status_code=503,
            )
        data = ctx.data_provider()
        routine = data.routine
        tracking = data.haul_session.tracking and data.haul_session.active
        if not routine.routine_active and not tracking:
            return JSONResponse(
                {
                    "accepted": False,
                    "routine_active": False,
                    "active_routine_name": None,
                    "detail": "No routine is running.",
                },
                status_code=409,
            )
        ctx.command_handler.cancel_active_routine(stop_mode=mode)
        after = ctx.data_provider().routine
        return JSONResponse(
            {
                "accepted": True,
                "mode": mode,
                "stopped_routine_name": routine.active_routine_name
                if routine.routine_active
                else "haul tracking",
                "routine_active": after.routine_active,
                "active_routine_name": after.active_routine_name,
            }
        )

    # Plan 0015 step 5: a hub page looks at one node with `?node=<node_id>`; the hub's own game needs none.
    relay = hub_side.relay if hub_side is not None else None

    async def input_timing_read(params: Mapping[str, str]) -> JSONResponse:
        if ctx.config_file is None:
            return JSONResponse(
                {"detail": "This node has no config file"}, status_code=503
            )
        try:
            return JSONResponse(
                await asyncio.to_thread(timing_payload, ctx.config_file)
            )
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            return JSONResponse(
                {"detail": f"Cannot read input timing: {exc}"}, status_code=500
            )

    async def input_timing_save(body: Any) -> JSONResponse:
        if ctx.config_file is None:
            return JSONResponse(
                {"detail": "This node has no config file to save to"}, status_code=503
            )
        try:
            return JSONResponse(
                await asyncio.to_thread(save_input_timing, ctx.config_file, body)
            )
        except ValueError as exc:
            return JSONResponse({"detail": str(exc)}, status_code=400)
        except (OSError, TypeError, AttributeError) as exc:
            return JSONResponse(
                {"detail": f"Cannot save input timing: {exc}"}, status_code=500
            )

    # Page reads that answer for the node a page looks at; a hub relays them to a peer, and the peer
    # answers them here too. Hub-owned data (history, EDDN status, hub status) is not among them.
    node_reads: dict[str, Callable[[Mapping[str, str]], Awaitable[JSONResponse]]] = {
        "/api/route-compare": route_compare,
        "/api/route-compare/config": route_compare_config,
        "/api/spansh-route": spansh_route,
        "/api/journal-ledger": journal_ledger,
        "/api/input-timing": input_timing_read,
    }
    assert node_reads.keys() == NODE_READS
    # Page actions that run on the node a page drives (plan 0015 step 6); the body is JSON.
    node_actions: dict[str, Callable[[Any], Awaitable[JSONResponse]]] = {
        "/api/command": run_command,
        "/api/stop": stop_routine,
        "/api/input-timing": input_timing_save,
    }
    assert node_actions.keys() == NODE_ACTIONS

    def node_action_endpoint(
        path: str, *, empty_body: object | None
    ) -> Callable[[Request], Awaitable[JSONResponse]]:
        """POST `path` here, or on the node a hub page drives. `empty_body` stands in for no body (None: required)."""
        act = node_actions[path]

        async def endpoint(request: Request) -> JSONResponse:
            auth_failure = ctx.require_http_auth(request)
            if auth_failure is not None:
                return auth_failure
            body = empty_body
            if body is None or await request.body():
                try:
                    body = await request.json()
                except ValueError:
                    return JSONResponse(
                        {"detail": "body must be JSON"}, status_code=400
                    )
            node_id = ctx.viewed_node(request.query_params)
            if node_id is None:
                return await act(body)
            assert relay is not None
            try:
                reply = await asyncio.to_thread(relay.act, node_id, path, body)
            except NodeOffline as exc:
                return JSONResponse(
                    {
                        "detail": f"Node {relay.name(node_id)} is unreachable: {exc}",
                        "node": node_id,
                    },
                    status_code=502,
                )
            return link_reply_response(reply)

        return endpoint

    # Hub pages' work on this peer runs on one loop, as a local page's runs on the server's.

    def answer_node_action(path: str, body: Any) -> LinkReply:
        """A hub page's command or stop on this peer, as if posted here (called off the loop)."""
        response = ctx.node_loop.run(node_actions[path](body))
        return LinkReply(response.status_code, json.loads(bytes(response.body)))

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

    def node_read_endpoint(path: str) -> Callable[[Request], Awaitable[JSONResponse]]:
        read = node_reads[path]

        async def endpoint(request: Request) -> JSONResponse:
            auth_failure = ctx.require_http_auth(request)
            if auth_failure is not None:
                return auth_failure
            node_id = ctx.viewed_node(request.query_params)
            if node_id is None:
                return await read(request.query_params)
            assert relay is not None
            params = {
                key: value
                for key, value in request.query_params.items()
                if key not in {"node", ACCESS_TOKEN_QUERY_PARAMETER}
            }
            try:
                reply = await asyncio.to_thread(relay.read, node_id, path, params)
            except NodeOffline as exc:
                name = relay.name(node_id)
                return JSONResponse(
                    {"detail": f"Node {name} is unreachable: {exc}", "node": node_id},
                    status_code=502,
                )
            return link_reply_response(reply)

        return endpoint

    def answer_node_read(path: str, params: dict[str, str]) -> LinkReply:
        """A hub page's read on this peer, called off the loop (it may ask the hub in turn)."""
        response = ctx.node_loop.run(node_reads[path](params))
        return LinkReply(response.status_code, json.loads(bytes(response.body)))

    page_routes = pages.register(ctx)
    session_ws_routes = session_ws.register(ctx)
    haul_search.register(ctx)
    route_compare_api.register(ctx)
    markets_api_routes = markets_api.register(ctx)
    eddn_api_routes = eddn_api.register(ctx)
    app = Starlette(
        routes=[
            Route("/health", health),
            Route("/capabilities", capabilities),
            Route("/hydrate", hydrate),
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
            Route("/api/hub-status", hub_status_endpoint),
            Route("/api/nodes", nodes_endpoint),
            Route("/api/hub-voice", hub_voice_endpoint, methods=["GET", "POST"]),
            Route(
                "/api/recommend-night",
                recommend_night_endpoint,
                methods=["GET", "POST"],
            ),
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
            WebSocketRoute(PEER_LINK_PATH, peer_link_endpoint),
            WebSocketRoute("/api/hub-voice/listen", hub_voice_listen),
        ]
    )
    # The hub's answers to peer requests, so tests drive a link session without a socket.
    app.state.link_handlers = link_handlers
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

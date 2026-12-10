from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any

from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from edcr.control_room.server import (
    eddn_api,
    haul_search,
    hub_api,
    markets_api,
    missions_api,
    pages,
    session_ws,
    standings_api,
    time_model,
)
from edcr.control_room.server import route_compare as route_compare_api
from edcr.control_room.server.auth import ObserverServerAuth
from edcr.control_room.server.broker import InMemoryObserverSessionBroker
from edcr.control_room.server.commands import (
    ObserverSessionCommandHandler,
)
from edcr.control_room.server.context import (
    NodeLoop,
    ServerContext,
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
    REQUEST_STANDINGS,
    REQUEST_STATION_FACTS,
    REQUEST_STATION_TYPES,
    REQUEST_TIME_MODEL,
    REQUEST_TRANSPORT_MISSIONS,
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
from edcr.trip_time_fit import (
    TripTimeModels,
)

if TYPE_CHECKING:
    from edcr.market_snapshot import FileImport

logger = logging.getLogger(__name__)

_ROUTE_ORDER = (
    "/health",
    "/capabilities",
    "/hydrate",
    "/schema/control_room_message.json",
    "/browser-probe",
    "/",
    "/haul",
    "/multi-haul",
    "/controls",
    "/markets",
    "/cheapest",
    "/services",
    "/routes",
    "/travel",
    "/fleet-carrier",
    "/missions",
    "/standings",
    "/wayfinder",
    "/config",
    "/api/route-compare",
    "/api/route-compare/config",
    "/api/spansh-route",
    "/api/haul-stats",
    "/api/recent-markets",
    "/api/market-compare",
    "/api/haul-trips",
    "/api/eddn-status",
    "/api/eddn-export",
    "/api/eddn-import",
    "/api/eddn",
    "/api/carrier-names",
    "/api/station-types",
    "/api/fleet-carriers",
    "/api/transport-missions",
    "/api/standings",
    "/api/fleet-carrier-targets",
    "/api/eddn-routes",
    "/api/cheapest-markets",
    "/api/nearest-services",
    "/api/input-timing",
    "/api/time-model",
    "/api/hub-status",
    "/api/nodes",
    "/api/hub-voice",
    "/api/recommend-night",
    "/api/command",
    "/api/stop",
    "/assets/",
    "/favicon.ico",
    "/session",
    "/api/peer-link",
    "/api/hub-voice/listen",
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
    local_journal_node_id: str | None = None,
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
        local_journal_node_id=local_journal_node_id,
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
        own_node=(
            hub_side.registry.local
            if hub_side is not None
            else peer_link.hello
            if peer_link is not None
            else None
        ),
        node_loop=NodeLoop(),
        database_io_lock=asyncio.Lock(),
        eddn_enable_lock=asyncio.Lock(),
        node_reads={},
        node_actions={},
        link_handlers={},
    )

    ctx.link_handlers.update(
        {
            REQUEST_HAUL_SEARCH: partial(haul_search.answer_haul_search, ctx),
            REQUEST_EDDN_ROUTES: partial(eddn_api.answer_peer_eddn_routes, ctx),
            REQUEST_CHEAPEST_MARKETS: partial(eddn_api.answer_cheapest_markets, ctx),
            REQUEST_NEAREST_SERVICES: partial(eddn_api.answer_nearest_services, ctx),
            REQUEST_TIME_MODEL: partial(time_model.answer_time_model, ctx),
            REQUEST_EDDN_STATUS: partial(eddn_api.answer_eddn_status, ctx),
            REQUEST_STATION_FACTS: partial(markets_api.answer_station_facts, ctx),
            REQUEST_HAUL_STATS: partial(markets_api.answer_haul_stats, ctx),
            REQUEST_MEASURED: partial(markets_api.answer_measured, ctx),
            REQUEST_CARRIER_NAMES: partial(markets_api.answer_carrier_names, ctx),
            REQUEST_STATION_TYPES: partial(markets_api.answer_station_types, ctx),
            REQUEST_FLEET_CARRIERS: partial(markets_api.answer_fleet_carriers, ctx),
            REQUEST_STANDINGS: partial(standings_api.answer_standings, ctx),
            REQUEST_TRANSPORT_MISSIONS: partial(
                missions_api.answer_transport_missions, ctx
            ),
            REQUEST_CARRIER_TARGETS: partial(markets_api.answer_carrier_targets, ctx),
            REQUEST_MARKET_PRICES: partial(markets_api.answer_market_prices, ctx),
        }
    )

    # Page reads that answer for the node a page looks at; a hub relays them to a peer, and the peer
    # answers them here too. Hub-owned data (history, EDDN status, hub status) is not among them.
    ctx.node_reads.update(
        {
            "/api/route-compare": partial(route_compare_api.route_compare, ctx),
            "/api/route-compare/config": partial(
                route_compare_api.route_compare_config, ctx
            ),
            "/api/spansh-route": partial(route_compare_api.spansh_route, ctx),
            "/api/journal-ledger": partial(markets_api.journal_ledger, ctx),
            "/api/input-timing": partial(hub_api.input_timing_read, ctx),
        }
    )
    assert ctx.node_reads.keys() == NODE_READS
    # Page actions that run on the node a page drives (plan 0015 step 6); the body is JSON.
    ctx.node_actions.update(
        {
            "/api/command": partial(hub_api.run_command, ctx),
            "/api/stop": partial(hub_api.stop_routine, ctx),
            "/api/input-timing": partial(hub_api.input_timing_save, ctx),
        }
    )
    assert ctx.node_actions.keys() == NODE_ACTIONS

    # Registration is grouped by area; preserve the existing public route order.
    routes = [
        *pages.register(ctx),
        *session_ws.register(ctx),
        *haul_search.register(ctx),
        *route_compare_api.register(ctx),
        *markets_api.register(ctx),
        *eddn_api.register(ctx),
        *hub_api.register(ctx),
        *time_model.register(ctx),
        *missions_api.register(ctx),
        *standings_api.register(ctx),
    ]
    order = {path: index for index, path in enumerate(_ROUTE_ORDER)}
    routes.sort(
        key=lambda route: order[
            "/assets/" if route.path.startswith("/assets/") else route.path
        ]
    )
    app = Starlette(routes=routes)
    # The hub's answers to peer requests, so tests drive a link session without a socket.
    app.state.link_handlers = ctx.link_handlers
    # A peer answers hub pages' channels and reads with these (`edcr.hub.relay.PeerRelay`).
    app.state.answer_node_read = partial(hub_api.answer_node_read, ctx)
    app.state.answer_node_command = partial(session_ws.answer_node_command, ctx)
    app.state.answer_node_action = partial(hub_api.answer_node_action, ctx)
    app.state.open_node_session = partial(session_ws.open_node_session, ctx)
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

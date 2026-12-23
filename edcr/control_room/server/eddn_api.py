from __future__ import annotations

import asyncio
import json
import logging
import shutil
import sqlite3
import tempfile
import time
from collections.abc import Callable, Mapping
from contextlib import closing
from dataclasses import asdict
from functools import partial
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, Response
from starlette.routing import BaseRoute, Route

from edcr.cheapest_markets import (
    CheapestResult,
    UnknownSystemError,
    cheapest_payload,
    hub_system_coordinates,
    merge_offers,
    parse_cheapest_query,
    query_hub_store,
)
from edcr.config import (
    ConfigError,
    save_eddn_enabled,
)
from edcr.control_room.server import markets_api
from edcr.control_room.server.context import ServerContext, link_reply_response
from edcr.control_room.server.route_inputs import with_ship_laden_range
from edcr.eddn.route_query import (
    RouteQueryError,
    parse_route_query,
    resolve_route_params,
    run_route_query,
)
from edcr.haul_search_config import (
    HaulSearchConfigError,
    load_haul_search_config,
)
from edcr.hub.protocol import (
    REQUEST_CHEAPEST_MARKETS,
    REQUEST_EDDN_ROUTES,
    REQUEST_EDDN_STATUS,
    REQUEST_NEAREST_SERVICES,
    LinkReply,
)
from edcr.market_snapshot_refresh import _Stopped
from edcr.recent_markets import (
    market_items,
)
from edcr.ship_types import ship_pad_size, ship_type_name
from edcr.spansh_stations import (
    lookup_system_coordinates,
    search_cheapest,
    search_service,
)
from edcr.station_services import (
    SERVICE_LABELS,
    merge_stations,
    parse_service_query,
    query_hub_services,
    services_payload,
)
from edcr.system_coordinates import cached_system_coordinates

logger = logging.getLogger(__name__)


def answer_eddn_status(ctx: ServerContext, _body: Any) -> LinkReply:
    status = ctx.eddn_status() if ctx.eddn_status is not None else {"enabled": False}
    return LinkReply(
        200,
        {
            **status,
            "database_io": ctx.peer_link is None
            and ctx.export_market_db is not None
            and ctx.import_market_db is not None,
        },
    )


async def eddn_status_endpoint(ctx: ServerContext, request: Request) -> JSONResponse:
    auth_failure = ctx.require_http_auth(request)
    if auth_failure is not None:
        return auth_failure
    if ctx.peer_link is not None:
        response = await ctx.ask_hub(REQUEST_EDDN_STATUS, {})
        payload = json.loads(response.body)
        return JSONResponse(
            {**payload, "database_io": False}, status_code=response.status_code
        )
    return link_reply_response(
        await asyncio.to_thread(partial(answer_eddn_status, ctx), {})
    )


def database_io_failure(
    ctx: ServerContext, request: Request, available: bool
) -> JSONResponse | None:
    failure = ctx.require_http_auth(request)
    if failure is not None:
        return failure
    if ctx.peer_link is not None:
        return JSONResponse(
            {
                "detail": "The market database lives on the hub; import/export on "
                + ctx.peer_link.hub_label
            },
            status_code=409,
        )
    if not available:
        return JSONResponse(
            {"detail": "This server has no market store"}, status_code=503
        )
    if ctx.database_io_lock.locked():
        return JSONResponse(
            {"detail": "An import or export is already running"}, status_code=409
        )
    return None


async def database_work(
    ctx: ServerContext, callback: Callable[..., Any], *args: Any
) -> Any:
    # Keep temporary files alive until their worker finishes, even if HTTP is cancelled.
    task = asyncio.create_task(asyncio.to_thread(callback, *args))
    try:
        return await asyncio.shield(task)
    except asyncio.CancelledError:
        try:
            await task
        finally:
            raise


class ExportResponse(FileResponse):
    def __init__(self, ctx: ServerContext, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.ctx = ctx

    async def __call__(self, scope, receive, send):
        try:
            await super().__call__(scope, receive, send)
        finally:
            try:
                await asyncio.to_thread(shutil.rmtree, Path(self.path).parent)
            finally:
                self.ctx.database_io_lock.release()


async def eddn_export_endpoint(ctx: ServerContext, request: Request) -> Response:
    failure = database_io_failure(ctx, request, ctx.export_market_db is not None)
    if failure is not None:
        return failure
    services = request.query_params.get("services", "1")
    if services not in ("0", "1"):
        return JSONResponse({"detail": "services must be 1 or 0"}, status_code=400)
    await ctx.database_io_lock.acquire()
    task = asyncio.create_task(asyncio.to_thread(ctx.export_market_db, services == "1"))
    try:
        path = await asyncio.shield(task)
        return ExportResponse(
            ctx, path, media_type="application/gzip", filename=path.name
        )
    except asyncio.CancelledError:
        try:
            path = await task
            await asyncio.to_thread(shutil.rmtree, path.parent)
        finally:
            ctx.database_io_lock.release()
        raise
    except Exception as exc:
        ctx.database_io_lock.release()
        return JSONResponse(
            {"detail": f"Cannot export market database: {exc}"}, status_code=500
        )


async def eddn_import_endpoint(ctx: ServerContext, request: Request) -> JSONResponse:
    failure = database_io_failure(ctx, request, ctx.import_market_db is not None)
    if failure is not None:
        return failure
    async with ctx.database_io_lock:
        length = request.headers.get("content-length")
        if length is not None:
            try:
                oversized = int(length) > ctx.database_upload_limit
            except ValueError:
                return JSONResponse(
                    {"detail": "Invalid Content-Length"}, status_code=400
                )
            if oversized:
                return JSONResponse(
                    {"detail": "Upload exceeds the compressed size limit"},
                    status_code=413,
                )
        with tempfile.TemporaryDirectory(prefix="edcr-import-") as directory:
            path = Path(directory) / "upload.sqlite3.gz"
            try:
                with path.open("wb") as output:
                    size = 0
                    async for chunk in request.stream():
                        size += len(chunk)
                        if size > ctx.database_upload_limit:
                            return JSONResponse(
                                {"detail": "Upload exceeds the compressed size limit"},
                                status_code=413,
                            )
                        await database_work(ctx, output.write, chunk)
                result = await database_work(ctx, ctx.import_market_db, path)
                return JSONResponse(
                    {
                        "imported": asdict(result.counts),
                        "skipped_old": result.skipped_old,
                        "schema": result.schema,
                        "backup": str(result.backup),
                        "duration_s": result.duration_s,
                    }
                )
            except ValueError as exc:
                from edcr.market_snapshot import BadSnapshot, NewerSchema

                if isinstance(exc, (NewerSchema, BadSnapshot)):
                    return JSONResponse(
                        {"detail": str(exc)},
                        status_code=409 if isinstance(exc, NewerSchema) else 400,
                    )
                raise
            except _Stopped:
                return JSONResponse(
                    {
                        "detail": "Cannot import market database: Market store is shutting down"
                    },
                    status_code=500,
                )
            except (OSError, RuntimeError, sqlite3.Error) as exc:
                return JSONResponse(
                    {"detail": f"Cannot import market database: {exc}"},
                    status_code=500,
                )


async def enable_eddn_endpoint(ctx: ServerContext, request: Request) -> JSONResponse:
    auth_failure = ctx.require_http_auth(request)
    if auth_failure is not None:
        return auth_failure
    if ctx.peer_link is not None:
        return JSONResponse(
            {"detail": "EDDN listens on the hub; enable it on the hub"},
            status_code=409,
        )
    if ctx.config_file is None:
        return JSONResponse(
            {"detail": "This server has no config file to save to"}, status_code=503
        )
    async with ctx.eddn_enable_lock:
        status = await asyncio.to_thread(partial(answer_eddn_status, ctx), {})
        if status.body.get("enabled"):
            return link_reply_response(status)
        try:
            await asyncio.to_thread(save_eddn_enabled, ctx.config_file)
            await asyncio.to_thread(ctx.start_eddn)
        except (OSError, ConfigError, RuntimeError) as exc:
            return JSONResponse(
                {"detail": f"Cannot enable EDDN: {exc}"}, status_code=500
            )
        return link_reply_response(
            await asyncio.to_thread(partial(answer_eddn_status, ctx), {})
        )


def route_ship_inputs(ctx: ServerContext) -> dict[str, Any]:
    data = ctx.data_provider()
    try:
        search_defaults = load_haul_search_config()
    except (OSError, HaulSearchConfigError):
        search_defaults = {}
    return {
        "search_defaults": search_defaults,
        "current_system": getattr(getattr(data, "ship", None), "system", None) or "",
        "cargo_capacity": markets_api._ship_cargo_capacity(data),
    }


def answer_peer_eddn_routes(ctx: ServerContext, body: Any) -> LinkReply:
    """A peer's route search, its params resolved for its ship, and its ShipID for the trip time."""
    if not isinstance(body, dict):
        return LinkReply(400, {"detail": "route params must be an object"})
    params = dict(body)
    return answer_eddn_routes(
        ctx,
        params,
        markets_api._ship_id_value(params.pop("ship_id", None)),
        {"search_defaults": {}, "current_system": "", "cargo_capacity": 0},
    )


def answer_eddn_routes(
    ctx: ServerContext, params: Any, ship_id: int | None, ship_inputs: dict[str, Any]
) -> LinkReply:
    """Routes from this server's market store."""
    if not isinstance(params, dict):
        return LinkReply(400, {"detail": "route params must be an object"})
    if ctx.market_database_file is None:
        return LinkReply(
            404,
            {"detail": "This peer has no market database; the hub serves routes"},
        )
    if not ctx.market_database_file.exists():
        return LinkReply(404, {"detail": "The market database has no data yet"})
    try:
        query = parse_route_query(
            {str(k): str(v) for k, v in params.items()}, **ship_inputs
        )
    except ValueError as exc:
        return LinkReply(400, {"detail": str(exc)})
    names = {
        item.commodity: item.name
        for snapshot in markets_api.read_recent_markets(ctx)
        for item in market_items(snapshot)
    }
    active = ctx.time_models.active(ship_id)
    try:
        payload = run_route_query(
            ctx.market_database_file,
            query,
            time_model=active.model,
            display_names=names,
            now=time.time(),
        )
    except RouteQueryError as exc:
        return LinkReply(404, {"detail": str(exc)})
    except sqlite3.Error as exc:
        return LinkReply(503, {"detail": f"Cannot read the market database: {exc}"})
    return LinkReply(200, {**payload, "time_model": ctx.time_models.payload(ship_id)})


async def eddn_routes(ctx: ServerContext, query: Mapping[str, str]) -> JSONResponse:
    ship = ctx.viewed_ship(query)
    params = with_ship_laden_range(query, ship)
    source = (
        "entered"
        if (query.get("laden_jump_range_ly") or "").strip()
        else "laden"
        if (params.get("laden_jump_range_ly") or "").strip()
        else "configured"
    )
    response = await resolved_eddn_routes(ctx, params)
    if response.status_code == 200:
        payload = json.loads(response.body)
        payload["range_source"] = {
            "source": source,
            "ship": getattr(ship, "ship_name", None)
            or ship_type_name(getattr(ship, "ship_type", None) or ""),
        }
        return JSONResponse(payload)
    return response


async def resolved_eddn_routes(
    ctx: ServerContext, params: dict[str, str]
) -> JSONResponse:
    if ctx.peer_link is not None:
        # The hub answers for this ship and this server's search settings, not its own.
        ship_inputs = await asyncio.to_thread(partial(route_ship_inputs, ctx))
        body = {
            **resolve_route_params(params, **ship_inputs),
            "ship_id": ctx.own_ship_id(),
        }
        return await ctx.ask_hub(REQUEST_EDDN_ROUTES, body)
    ship_inputs = await asyncio.to_thread(partial(route_ship_inputs, ctx))
    ship_id = ctx.own_ship_id()
    node_id = ctx.viewed_node(params)
    if node_id is not None:
        assert ctx.hub_side is not None
        node = next(
            (
                item
                for item in ctx.hub_side.registry.nodes()
                if item["node_id"] == node_id
            ),
            None,
        )
        if node is None or not node["connected"]:
            name = node["name"] if node is not None else node_id
            return JSONResponse(
                {
                    "detail": f"Node {name} is unreachable: not linked to the hub",
                    "node": node_id,
                },
                status_code=502,
            )
        state = node["state"]
        needs_current_system = (params.get("view") or "near").strip() in {
            "",
            "near",
        } and not (params.get("system") or "").strip()
        if (
            not isinstance(state, dict)
            or not isinstance(state.get("ship"), dict)
            or "cargo_capacity" not in state["ship"]
            or (
                needs_current_system
                and not isinstance(state.get("current_system"), str)
            )
        ):
            return JSONResponse(
                {
                    "detail": "Node route inputs are unavailable; update/reconnect the peer and wait for its state.",
                    "node": node_id,
                },
                status_code=409,
            )
        ship = state["ship"]
        ship_inputs["current_system"] = (
            state.get("current_system")
            if isinstance(state.get("current_system"), str)
            else ""
        )
        ship_inputs["cargo_capacity"] = markets_api._cargo_capacity(
            SimpleNamespace(cargo_capacity=ship["cargo_capacity"])
        )
        ship_id = markets_api._ship_id_value(ship.get("id"))
    return link_reply_response(
        await asyncio.to_thread(
            partial(answer_eddn_routes, ctx), params, ship_id, ship_inputs
        )
    )


async def eddn_routes_endpoint(ctx: ServerContext, request: Request) -> JSONResponse:
    auth_failure = ctx.require_http_auth(request)
    if auth_failure is not None:
        return auth_failure
    return await eddn_routes(ctx, request.query_params)


def answer_cheapest_markets(ctx: ServerContext, body: Any) -> LinkReply:
    """Resolved peer or local filters; only the hub/standalone owns these sources."""
    if not isinstance(body, dict) or any(not isinstance(v, str) for v in body.values()):
        return LinkReply(
            400, {"detail": "cheapest params must be an object of strings"}
        )
    try:
        query = parse_cheapest_query(
            body, current_system="", cargo_capacity=0, ship_pad="L"
        )
    except ValueError as exc:
        return LinkReply(400, {"detail": str(exc)})
    if ctx.market_database_file is None or not ctx.market_database_file.exists():
        return LinkReply(404, {"detail": "The market database has no data yet"})
    names = {
        item.commodity: item.name
        for snapshot in markets_api.read_recent_markets(ctx)
        for item in market_items(snapshot)
    }
    name = (
        names.get(query.commodity)
        or body.get("commodity_name")
        or query.commodity.title()
    )
    now = time.time()
    spansh, count, errors = [], None, []
    try:
        reference = hub_system_coordinates(
            ctx.market_database_file, query.reference_system
        )
        if query.reference_system and reference is None and query.use_spansh:
            try:
                reference = lookup_system_coordinates(
                    query.reference_system, ctx.spansh_post
                )
            except Exception as exc:
                errors.append(str(exc) or type(exc).__name__)
        hub, hidden, hidden_markets = query_hub_store(
            ctx.market_database_file,
            query,
            now=now,
            reference_coordinates=reference,
        )
    except UnknownSystemError:
        return LinkReply(404, {"detail": "Unknown system"})
    except sqlite3.Error as exc:
        return LinkReply(503, {"detail": f"Cannot read the market database: {exc}"})
    if query.use_spansh:
        try:
            spansh, count, skipped = search_cheapest(
                query, name, ctx.spansh_post, now=now
            )
            if skipped:
                errors.append(f"{skipped} Spansh rows skipped")
        except Exception as exc:
            errors.append(str(exc) or type(exc).__name__)
    offers, total = merge_offers(hub, spansh, query, hidden_markets)
    result = CheapestResult(offers, hidden, count, "; ".join(errors), total)
    payload = cheapest_payload(result, query, name, now=now)
    if query.nearest:
        points = {
            system_name: hub_system_coordinates(ctx.market_database_file, system_name)
            for system_name in {o.system_name for o in offers}
        }
        cached = cached_system_coordinates(
            [system_name for system_name, point in points.items() if point is None]
        )
        for offer in payload["offers"]:
            system_name = offer["system_name"]
            point = points[system_name]
            offer["point"] = (
                dict(zip(("x", "y", "z"), point, strict=False))
                if point
                else cached.get(system_name.casefold())
            )
    return LinkReply(200, payload)


async def cheapest_markets_endpoint(
    ctx: ServerContext, request: Request
) -> JSONResponse:
    auth_failure = ctx.require_http_auth(request)
    if auth_failure is not None:
        return auth_failure
    params = dict(request.query_params)
    inputs = await asyncio.to_thread(partial(route_ship_inputs, ctx))
    ship_type = (
        getattr(getattr(ctx.data_provider(), "ship", None), "ship_type", "") or ""
    )
    node_id = ctx.viewed_node(params)
    if node_id is not None:
        assert ctx.hub_side is not None
        node = next(
            (
                item
                for item in ctx.hub_side.registry.nodes()
                if item["node_id"] == node_id
            ),
            None,
        )
        if node is None or not node["connected"]:
            name = node["name"] if node is not None else node_id
            return JSONResponse(
                {
                    "detail": f"Node {name} is unreachable: not linked to the hub",
                    "node": node_id,
                },
                status_code=502,
            )
        state = node["state"]
        if (
            not isinstance(state, dict)
            or not isinstance(state.get("ship"), dict)
            or "cargo_capacity" not in state["ship"]
            or (
                "system" not in params
                and not isinstance(state.get("current_system"), str)
            )
        ):
            return JSONResponse(
                {
                    "detail": "Node market inputs are unavailable; update/reconnect the peer and wait for its state.",
                    "node": node_id,
                },
                status_code=409,
            )
        ship = state["ship"]
        inputs["current_system"] = state.get("current_system") or ""
        inputs["cargo_capacity"] = markets_api._cargo_capacity(
            SimpleNamespace(cargo_capacity=ship["cargo_capacity"])
        )
        ship_type = ship.get("type") or ""
    fallback = (
        str(inputs["search_defaults"].get("min_landing_pad") or "L").strip().upper()
    )
    fallback = {"SMALL": "S", "MEDIUM": "M", "LARGE": "L", "ANY": "S"}.get(
        fallback, fallback
    )
    try:
        query = parse_cheapest_query(
            params,
            current_system=inputs["current_system"],
            cargo_capacity=inputs["cargo_capacity"],
            ship_pad=ship_pad_size(ship_type) or fallback,
        )
    except ValueError as exc:
        return JSONResponse({"detail": str(exc)}, status_code=400)
    body = {
        "commodity": query.commodity,
        "system": query.reference_system,
        "radius_ly": "" if query.radius_ly is None else str(query.radius_ly),
        "min_supply": str(query.min_supply),
        "pad": query.pad,
        "max_age_hours": str(query.max_age_hours),
        "carriers": str(int(query.include_carriers)),
        "spansh": str(int(query.use_spansh)),
    }
    if query.nearest:
        body.update(nearest="1", commodity_name=params.get("commodity_name", ""))
    if ctx.peer_link is not None:
        return await ctx.ask_hub(REQUEST_CHEAPEST_MARKETS, body)
    return link_reply_response(
        await asyncio.to_thread(partial(answer_cheapest_markets, ctx), body)
    )


def answer_nearest_services(ctx: ServerContext, body: Any) -> LinkReply:
    """Resolve service stations on the hub, including requests from peers."""
    if not isinstance(body, dict) or any(not isinstance(v, str) for v in body.values()):
        return LinkReply(400, {"detail": "service params must be an object of strings"})
    try:
        query = parse_service_query(body, current_system="", ship_pad="L")
    except ValueError as exc:
        return LinkReply(400, {"detail": str(exc)})
    if ctx.market_database_file is None or not ctx.market_database_file.exists():
        return LinkReply(404, {"detail": "The market database has no data yet"})
    error = ""
    try:
        origin = hub_system_coordinates(
            ctx.market_database_file, query.reference_system
        )
        if origin is None and query.use_spansh:
            try:
                origin = lookup_system_coordinates(
                    query.reference_system, ctx.spansh_post
                )
            except Exception as exc:
                error = f"Cannot resolve system coordinates: {exc}"
        if origin is None and not query.use_spansh:
            return LinkReply(404, {"detail": "Unknown system"})
        if origin is None and not error:
            error = "No coordinates found for reference system"
        hub, hidden = query_hub_services(ctx.market_database_file, query, origin)
        with closing(
            sqlite3.connect(
                ctx.market_database_file.resolve().as_uri() + "?mode=ro", uri=True
            )
        ) as store:
            hub_known = store.execute(
                "SELECT COUNT(*) FROM station_services_seen"
            ).fetchone()[0]
    except sqlite3.Error as exc:
        return LinkReply(503, {"detail": f"Cannot read the market database: {exc}"})
    spansh, count = [], None
    label = SERVICE_LABELS.get(query.service)
    asked = query.use_spansh and label is not None
    if asked:
        try:
            spansh, count = search_service(query, label, ctx.spansh_post)
        except Exception as exc:
            error = "; ".join(filter(None, (error, str(exc) or type(exc).__name__)))
    elif query.use_spansh:
        error = "; ".join(
            filter(
                None,
                (
                    error,
                    f"No Spansh service name is known for {query.service}; searched hub only",
                ),
            )
        )
    stations, spansh_hidden, total = merge_stations(hub, spansh, query)
    for reason, dropped in spansh_hidden.items():
        hidden[reason] += dropped
    return LinkReply(
        200,
        services_payload(
            stations,
            query,
            hidden,
            hub_known,
            total=total,
            spansh_asked=asked,
            spansh_count=count,
            spansh_error=error,
            now=time.time(),
        ),
    )


async def nearest_services_endpoint(
    ctx: ServerContext, request: Request
) -> JSONResponse:
    auth_failure = ctx.require_http_auth(request)
    if auth_failure is not None:
        return auth_failure
    params = dict(request.query_params)
    inputs = await asyncio.to_thread(partial(route_ship_inputs, ctx))
    ship_type = (
        getattr(getattr(ctx.data_provider(), "ship", None), "ship_type", "") or ""
    )
    node_id = ctx.viewed_node(params)
    if node_id is not None:
        assert ctx.hub_side is not None
        node = next(
            (
                item
                for item in ctx.hub_side.registry.nodes()
                if item["node_id"] == node_id
            ),
            None,
        )
        if node is None or not node["connected"]:
            name = node["name"] if node is not None else node_id
            return JSONResponse(
                {
                    "detail": f"Node {name} is unreachable: not linked to the hub",
                    "node": node_id,
                },
                status_code=502,
            )
        state = node["state"]
        if (
            not isinstance(state, dict)
            or not isinstance(state.get("ship"), dict)
            or (
                "system" not in params
                and not isinstance(state.get("current_system"), str)
            )
        ):
            return JSONResponse(
                {
                    "detail": "Node service inputs are unavailable; update/reconnect the peer and wait for its state.",
                    "node": node_id,
                },
                status_code=409,
            )
        ship = state["ship"]
        inputs["current_system"] = state.get("current_system") or ""
        ship_type = ship.get("type") or ""
    fallback = (
        str(inputs["search_defaults"].get("min_landing_pad") or "L").strip().upper()
    )
    fallback = {"SMALL": "S", "MEDIUM": "M", "LARGE": "L", "ANY": "S"}.get(
        fallback, fallback
    )
    try:
        query = parse_service_query(
            params,
            current_system=inputs["current_system"],
            ship_pad=ship_pad_size(ship_type) or fallback,
        )
    except ValueError as exc:
        return JSONResponse({"detail": str(exc)}, status_code=400)
    body = {
        "service": query.service,
        "system": query.reference_system,
        "radius_ly": "" if query.radius_ly is None else str(query.radius_ly),
        "pad": query.pad,
        "carriers": str(int(query.include_carriers)),
        "spansh": str(int(query.use_spansh)),
    }
    if ctx.peer_link is not None:
        return await ctx.ask_hub(REQUEST_NEAREST_SERVICES, body)
    return link_reply_response(
        await asyncio.to_thread(partial(answer_nearest_services, ctx), body)
    )


def register(ctx: ServerContext) -> list[BaseRoute]:
    return [
        Route("/api/eddn-status", partial(eddn_status_endpoint, ctx)),
        Route("/api/eddn-export", partial(eddn_export_endpoint, ctx)),
        Route("/api/eddn-import", partial(eddn_import_endpoint, ctx), methods=["POST"]),
        Route("/api/eddn", partial(enable_eddn_endpoint, ctx), methods=["POST"]),
        Route("/api/eddn-routes", partial(eddn_routes_endpoint, ctx)),
        Route("/api/cheapest-markets", partial(cheapest_markets_endpoint, ctx)),
        Route("/api/nearest-services", partial(nearest_services_endpoint, ctx)),
    ]

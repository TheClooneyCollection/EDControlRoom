from __future__ import annotations

import asyncio
import logging
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import httpx
from starlette.responses import JSONResponse
from starlette.routing import BaseRoute, Route

from edcr.control_room.protocol import (
    build_announcement_event,
)
from edcr.control_room.server import hub_api
from edcr.control_room.server.broker import InMemoryObserverSessionBroker
from edcr.control_room.server.context import ServerContext
from edcr.routing.comparison import RouteComparison
from edcr.routing.route_cache import RouteRequestKey
from edcr.routing.types import SpanshMetadata
from edcr.routing.web import (
    available_fixtures,
    build_live_comparison,
    comparison_to_payload,
    load_fixture_comparison,
    route_payload,
)
from edcr.spansh_router import plot_route
from edcr.tts import AnnouncementId

logger = logging.getLogger("edcr.control_room.server.app")


async def route_compare(ctx: ServerContext, params: Mapping[str, str]) -> JSONResponse:
    fixture_name = params.get("fixture")
    if fixture_name:
        try:
            comparison = await asyncio.to_thread(load_fixture_comparison, fixture_name)
        except ValueError as exc:
            return JSONResponse(
                {
                    "detail": str(exc),
                    "available_fixtures": list(available_fixtures()),
                },
                status_code=400,
            )
        _publish_spansh_route_ready(ctx.broker, comparison)
        route_id = _cache_comparison_spansh_route(ctx.broker, comparison, range_ly=0.0)
        payload = comparison_to_payload(comparison)
        payload["route_id"] = route_id
        return JSONResponse(payload)

    source_system = (params.get("from") or "").strip()
    destination_system = (params.get("to") or "").strip()
    range_raw = params.get("range")
    if not source_system or not destination_system or not range_raw:
        return JSONResponse(
            {"detail": "from, to, and range are required (or pass fixture=<name>)"},
            status_code=400,
        )
    try:
        range_ly = float(range_raw)
        efficiency = int(params.get("efficiency", "60"))
        supercharge_multiplier = int(params.get("supercharge_multiplier", "4"))
    except ValueError as exc:
        return JSONResponse(
            {"detail": f"invalid numeric parameter: {exc}"}, status_code=400
        )
    try:
        payload = await asyncio.to_thread(
            build_and_cache_live_comparison,
            broker=ctx.broker,
            journal_dir=ctx.journal_dir,
            source_system=source_system,
            destination_system=destination_system,
            range_ly=range_ly,
            efficiency=efficiency,
            supercharge_multiplier=supercharge_multiplier,
        )
    except RouteCompareError as exc:
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    return JSONResponse(payload)


async def route_compare_config(
    ctx: ServerContext, _params: Mapping[str, str]
) -> JSONResponse:
    return JSONResponse(
        {
            "navroute_wait_seconds": ctx.route_compare_navroute_wait_seconds,
            "compare_retry_attempts": ctx.route_compare_compare_retry_attempts,
        }
    )


async def spansh_route(ctx: ServerContext, params: Mapping[str, str]) -> JSONResponse:
    source_system = (params.get("from") or "").strip()
    destination_system = (params.get("to") or "").strip()
    range_raw = params.get("range")
    if not source_system or not destination_system or not range_raw:
        return JSONResponse(
            {"detail": "from, to, and range are required"},
            status_code=400,
        )
    try:
        range_ly = float(range_raw)
        efficiency = int(params.get("efficiency", "60"))
        supercharge_multiplier = int(params.get("supercharge_multiplier", "4"))
    except ValueError as exc:
        return JSONResponse(
            {"detail": f"invalid numeric parameter: {exc}"}, status_code=400
        )
    try:
        _, route_id, payload = await asyncio.to_thread(
            fetch_and_cache_spansh_route,
            broker=ctx.broker,
            source_system=source_system,
            destination_system=destination_system,
            range_ly=range_ly,
            efficiency=efficiency,
            supercharge_multiplier=supercharge_multiplier,
        )
    except RouteCompareError as exc:
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    return JSONResponse(payload)


class RouteCompareError(Exception):
    def __init__(self, *, status_code: int, detail: str, retryable: bool) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail
        self.retryable = retryable


def _spansh_route_error(exc: httpx.HTTPStatusError) -> RouteCompareError:
    """Turn a Spansh HTTP error into an actionable web/API error."""
    response = exc.response
    upstream_error: str | None = None
    try:
        payload = response.json()
        if isinstance(payload, dict) and isinstance(payload.get("error"), str):
            upstream_error = payload["error"]
    except (ValueError, TypeError):
        pass

    if upstream_error == "Could not find finishing system":
        detail = "Spansh says could not find target system"
    elif upstream_error:
        detail = f"Spansh says: {upstream_error}"
    else:
        detail = f"Spansh route request failed: {exc}"
    status_code = response.status_code if response.status_code < 500 else 502
    return RouteCompareError(status_code=status_code, detail=detail, retryable=False)


def fetch_and_cache_spansh_route(
    *,
    broker: InMemoryObserverSessionBroker,
    source_system: str,
    destination_system: str,
    range_ly: float,
    efficiency: int,
    supercharge_multiplier: int,
) -> tuple[Any, str, dict[str, Any]]:
    try:
        spansh = plot_route(
            source_system=source_system,
            destination_system=destination_system,
            range_ly=range_ly,
            efficiency=efficiency,
            supercharge_multiplier=supercharge_multiplier,
        )
    except httpx.HTTPStatusError as exc:
        logger.exception("spansh route fetch failed; response=%s", exc.response.text)
        raise _spansh_route_error(exc) from exc
    except Exception as exc:
        logger.exception("spansh route fetch failed")
        raise RouteCompareError(
            status_code=502,
            detail=f"spansh route fetch failed: {exc}",
            retryable=True,
        ) from exc
    request_key = RouteRequestKey(
        source_system=spansh.source_system,
        destination_system=spansh.destination_system,
        range_ly=range_ly,
        efficiency=efficiency,
        supercharge_multiplier=supercharge_multiplier,
    )
    route_id = broker.server_state.cache_spansh_route(spansh, request_key=request_key)
    payload = {"spansh": route_payload(spansh), "route_id": route_id}
    return spansh, route_id, payload


def build_and_cache_live_comparison(
    *,
    broker: InMemoryObserverSessionBroker,
    journal_dir: Path | None,
    source_system: str,
    destination_system: str,
    range_ly: float,
    efficiency: int,
    supercharge_multiplier: int,
) -> dict[str, Any]:
    if journal_dir is None:
        raise RouteCompareError(
            status_code=503,
            detail="server has no journal_dir configured; live comparison unavailable",
            retryable=False,
        )
    try:
        comparison = build_live_comparison(
            journal_dir=journal_dir,
            source_system=source_system,
            destination_system=destination_system,
            range_ly=range_ly,
            efficiency=efficiency,
            supercharge_multiplier=supercharge_multiplier,
        )
    except FileNotFoundError as exc:
        raise RouteCompareError(
            status_code=404,
            detail="NavRoute.json not found; plot a route in game first",
            retryable=True,
        ) from exc
    except httpx.HTTPStatusError as exc:
        logger.exception(
            "Spansh route comparison failed; response=%s", exc.response.text
        )
        raise _spansh_route_error(exc) from exc
    except Exception as exc:
        logger.exception("route comparison failed")
        raise RouteCompareError(
            status_code=502,
            detail=f"route comparison failed: {exc}",
            retryable=False,
        ) from exc
    _publish_spansh_route_ready(broker, comparison)
    route_id = _cache_comparison_spansh_route(broker, comparison, range_ly=range_ly)
    payload = comparison_to_payload(comparison)
    payload["route_id"] = route_id
    return payload


def _cache_comparison_spansh_route(
    broker: InMemoryObserverSessionBroker,
    comparison: RouteComparison,
    *,
    range_ly: float,
) -> str:
    metadata = comparison.spansh.metadata
    efficiency = metadata.efficiency if isinstance(metadata, SpanshMetadata) else 60
    supercharge_multiplier = (
        metadata.supercharge_multiplier if isinstance(metadata, SpanshMetadata) else 4
    )
    request_key = RouteRequestKey(
        source_system=comparison.spansh.source_system,
        destination_system=comparison.spansh.destination_system,
        range_ly=range_ly,
        efficiency=efficiency,
        supercharge_multiplier=supercharge_multiplier,
    )
    return broker.server_state.cache_spansh_route(
        comparison.spansh, request_key=request_key
    )


def _publish_spansh_route_ready(
    broker: InMemoryObserverSessionBroker,
    comparison: RouteComparison,
) -> None:
    message_values: dict[str, Any] = {
        "jump_summary": comparison.jump_summary,
        "neutron_summary": comparison.neutron_summary,
    }
    broker.publish_announcement(
        build_announcement_event(
            announcement_id=AnnouncementId.SPANSH_ROUTE_READY.value,
            message_text=comparison.tts_phrase,
            message_values=message_values,
        )
    )


def register(ctx: ServerContext) -> list[BaseRoute]:
    return [
        Route(
            "/api/route-compare", hub_api.node_read_endpoint(ctx, "/api/route-compare")
        ),
        Route(
            "/api/route-compare/config",
            hub_api.node_read_endpoint(ctx, "/api/route-compare/config"),
        ),
        Route(
            "/api/spansh-route", hub_api.node_read_endpoint(ctx, "/api/spansh-route")
        ),
    ]

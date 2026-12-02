from __future__ import annotations

import logging
import shlex
import socket
from dataclasses import asdict, dataclass
from typing import Any

from starlette.routing import BaseRoute

from edcr.control_room.server import app as _app
from edcr.control_room.server import session_ws
from edcr.control_room.server.context import ServerContext
from edcr.control_room.server.messages import protocol_message
from edcr.haul_search_config import (
    GENERATED_HAUL_SEARCH_FIELDS,
    HaulSearchConfigError,
    save_haul_search_config,
)
from edcr.hub.peer import PeerLink, hub_unreachable_detail, with_hub_source
from edcr.hub.protocol import (
    REQUEST_HAUL_SEARCH,
    HubUnreachable,
    LinkReply,
)
from edcr.inara.trade_routes import (
    InaraAccessCheck,
    TradeRoute,
    TradeRouteSearchResult,
    build_trade_routes_url,
    parse_surface_stations,
    search_trade_routes,
)

logger = logging.getLogger("edcr.control_room.server.app")


def answer_haul_search(ctx: ServerContext, body: Any) -> LinkReply:
    """A peer's Inara search; it runs here and leaves this server's `haul_search.toml` alone."""
    if not isinstance(body, dict):
        return LinkReply(
            400,
            {
                "detail": "body must be a JSON object",
                "error_code": "invalid_search",
            },
        )
    try:
        search = _haul_search_from_payload(body, data=ctx.data_provider())
        result = _run_haul_search(search, peer_link=None)
    except _HaulSearchError as exc:
        status_code = 400 if exc.error_code == "invalid_search" else 502
        return LinkReply(
            status_code, {"detail": exc.message, "error_code": exc.error_code}
        )
    return LinkReply(200, {"result": result})


@dataclass(frozen=True)
class _HaulSearch:
    system_name: str
    query_params: dict[str, str]
    destination_filter: str


class _HaulSearchError(Exception):
    def __init__(self, error_code: str, message: str) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.message = message


def _haul_search_from_payload(payload: dict[str, Any], *, data: object) -> _HaulSearch:
    """Read an Inara search request; origin and cargo fall back to this server's ship."""
    system_name = _payload_string(payload, "system_name") or _payload_string(
        payload, "origin"
    )
    if not system_name:
        system_name = (getattr(getattr(data, "ship", None), "system", "") or "").strip()
    if not system_name:
        raise _HaulSearchError("invalid_search", "Haul search needs an origin system.")
    try:
        query_params = _haul_search_query_params(payload, data=data)
    except ValueError as exc:
        raise _HaulSearchError("invalid_search", str(exc)) from exc
    destination_filter = _payload_string(payload, "destination") or _payload_string(
        payload, "destination_filter"
    )
    return _HaulSearch(system_name, query_params, destination_filter)


def _coords(value: object) -> tuple[float, float, float] | None:
    """Coordinates from JSON, where tuples arrive as lists."""
    if isinstance(value, (list, tuple)) and len(value) == 3:
        return (float(value[0]), float(value[1]), float(value[2]))
    return None


def _run_haul_search(
    search: _HaulSearch, *, peer_link: PeerLink | None
) -> dict[str, Any]:
    """Search Inara here, or ask the hub on a peer; blocks, so run it off the event loop."""
    if peer_link is not None:
        return _run_hub_haul_search(search, peer_link)
    try:
        result = search_trade_routes(
            search.system_name, query_params=search.query_params
        )
    except InaraAccessCheck as exc:
        _app.logger.warning("haul search stopped at Inara's access check")
        raise _HaulSearchError(
            "inara_access_check", _inara_access_check_detail(search)
        ) from exc
    except Exception as exc:
        _app.logger.exception("haul search failed")
        raise _HaulSearchError(
            "haul_search_failed", str(exc) or "Failed to search haul routes."
        ) from exc
    routes = list(result.routes)
    unfiltered_count = len(routes)
    if search.destination_filter:
        routes = [
            route
            for route in routes
            if _route_matches_destination(route, search.destination_filter)
        ]
    return _haul_search_response(
        result,
        routes=routes,
        unfiltered_count=unfiltered_count,
        use_surface_stations=search.query_params["use_surface_stations"],
    )


def _inara_access_check_detail(search: _HaulSearch) -> str:
    """What to do about Inara's access check: pass it once in a visible browser on the computer that
    searched, whose browser profile the headless searches then reuse."""
    url = build_trade_routes_url(search.system_name, query_params=search.query_params)
    return (
        f"Inara asked for an access check, which the background browser cannot pass. On {socket.gethostname()}, "
        "pass it once in a visible browser, then search again: "
        f"uv run python3 tools/scratch/scratch_inara_trade_routes.py --show-browser {shlex.quote(url)}"
    )


def _run_hub_haul_search(search: _HaulSearch, peer_link: PeerLink) -> dict[str, Any]:
    # The query params use the payload's own keys, so the hub reads them back unchanged.
    body = {
        **search.query_params,
        "system_name": search.system_name,
        "destination": search.destination_filter,
    }
    label = peer_link.hub_label
    try:
        reply = peer_link.request(
            REQUEST_HAUL_SEARCH, body, timeout_s=peer_link.search_timeout_s
        )
    except HubUnreachable as exc:
        raise _HaulSearchError(
            "hub_unreachable", hub_unreachable_detail(label, exc)
        ) from exc
    payload = reply.body if isinstance(reply.body, dict) else {}
    result = payload.get("result")
    if reply.status != 200 or not isinstance(result, dict):
        detail = payload.get("detail") or f"status {reply.status}"
        raise _HaulSearchError(
            str(payload.get("error_code") or "haul_search_failed"),
            f"Hub {label}: {detail}",
        )
    return with_hub_source(result, label)


def _haul_search_error_response(
    exc: _HaulSearchError, correlation_message_id: str | None
) -> dict[str, object]:
    return session_ws._response_error(
        exc.error_code,
        exc.message,
        retryable=True,
        correlation_message_id=correlation_message_id,
    )


def _haul_search_success_response(
    result: dict[str, Any], correlation_message_id: str | None
) -> dict[str, object]:
    return protocol_message(
        "response.success",
        {"accepted": True, "message_text": "Haul search complete.", "result": result},
        correlation_message_id=correlation_message_id,
    )


def _payload_string(payload: dict[str, Any], key: str) -> str:
    value = payload.get(key)
    if value is None:
        return ""
    return str(value).strip()


def _haul_search_query_params(
    payload: dict[str, Any],
    *,
    data: object,
) -> dict[str, str]:
    ship = getattr(data, "ship", None)
    cargo_capacity = _payload_string(payload, "cargo_capacity")
    if not cargo_capacity and ship is not None:
        cargo_capacity_value = getattr(ship, "cargo_capacity", 0)
        if cargo_capacity_value:
            cargo_capacity = str(cargo_capacity_value)

    order_by = _payload_string(payload, "order_by")
    if not order_by:
        metric = _payload_string(payload, "metric").lower()
        order_by = (
            "best_profit" if "trip" in metric else "best_profit_per_hour_estimate"
        )

    surface_stations = parse_surface_stations(
        _payload_string(payload, "use_surface_stations"), default="no"
    )
    if surface_stations is None:
        raise ValueError(
            "Surface stations must be no, yes_with_odyssey or yes_exclude_odyssey."
        )
    params: dict[str, str] = {
        "use_surface_stations": surface_stations,
    }
    if cargo_capacity:
        params["cargo_capacity"] = cargo_capacity
    route_distance = _numberish_string(
        _payload_string(payload, "max_route_distance_ly")
    )
    if route_distance:
        params["max_route_distance_ly"] = route_distance
    station_distance = _payload_string(payload, "max_station_distance_ls")
    if station_distance:
        params["max_station_distance_ls"] = _numberish_string(station_distance) or "any"
    min_supply = _numberish_string(_payload_string(payload, "min_supply"))
    if min_supply:
        params["min_supply"] = min_supply
    min_demand = _numberish_string(_payload_string(payload, "min_demand"))
    if min_demand:
        params["min_demand"] = min_demand
    if order_by:
        params["order_by"] = order_by
    return params


def _numberish_string(value: str) -> str:
    stripped = value.strip()
    if not stripped:
        return ""
    lowered = stripped.lower()
    if lowered == "any":
        return "any"
    first = stripped.split()[0].replace(",", "")
    return first if first else stripped


def _save_haul_search_defaults(query_params: dict[str, str]) -> None:
    try:
        save_haul_search_config(query_params, exclude=GENERATED_HAUL_SEARCH_FIELDS)
    except (OSError, HaulSearchConfigError):
        return None


def _route_matches_destination(route: TradeRoute, destination_filter: str) -> bool:
    needle = destination_filter.strip().lower()
    if not needle:
        return True
    haystack = " ".join(
        value
        for value in (
            route.to_station,
            route.to_system,
        )
        if value
    ).lower()
    return needle in haystack


def _haul_search_response(
    result: TradeRouteSearchResult,
    *,
    routes: list[TradeRoute],
    unfiltered_count: int,
    use_surface_stations: str,
) -> dict[str, Any]:
    return {
        "system_name": result.system_name,
        "query_url": result.query_url,
        "searched_at": result.searched_at,
        "route_count": len(routes),
        "unfiltered_route_count": unfiltered_count,
        "station_carrier_only": use_surface_stations == "no",
        "use_surface_stations": use_surface_stations,
        "routes": [_trade_route_to_payload(route) for route in routes],
    }


def _trade_route_to_payload(route: TradeRoute) -> dict[str, Any]:
    return asdict(route)


def register(ctx: ServerContext) -> list[BaseRoute]:
    return []

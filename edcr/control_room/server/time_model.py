from __future__ import annotations

import asyncio
import json
import logging
import math
from collections.abc import Mapping
from dataclasses import replace
from functools import partial
from typing import Any

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import BaseRoute, Route

from edcr.config import (
    TIME_MODEL_SOURCES,
    ConfigError,
    save_time_model,
)
from edcr.control_room.server import (
    markets_api,
)
from edcr.control_room.server.context import ServerContext
from edcr.eddn.routes import TimeModel
from edcr.hub.protocol import (
    REQUEST_TIME_MODEL,
    HubUnreachable,
    LinkReply,
)
from edcr.trip_time_fit import (
    FitShip,
    model_from_payload,
    parse_fit_ship,
)

logger = logging.getLogger("edcr.control_room.server.app")


def answer_time_model(ctx: ServerContext, body: Any) -> LinkReply:
    """A peer's trip time model for its ship."""
    if not isinstance(body, dict):
        return LinkReply(400, {"detail": "body must be a JSON object"})
    try:
        view = parse_fit_ship(body["view"]) if body.get("view") is not None else None
    except ValueError as exc:
        return LinkReply(400, {"detail": str(exc)})
    return LinkReply(
        200,
        ctx.time_models.payload(markets_api._ship_id_value(body.get("ship_id")), view),
    )


async def time_model_endpoint(
    ctx: ServerContext, params: Mapping[str, str]
) -> JSONResponse:
    """Both trip time sets for the viewed node's ship, and which is in use; `fit=` shows another fit.
    The hub answers for any node itself, since it keeps every node's journal events."""
    try:
        view = parse_fit_ship(params["fit"]) if params.get("fit") else None
    except ValueError as exc:
        return JSONResponse({"detail": str(exc)}, status_code=400)
    ship_id = markets_api._ship_id_value(
        getattr(ctx.viewed_ship(params), "ship_id", None)
    )
    payload = await asyncio.to_thread(lambda: _read_time_model(ctx, ship_id, view)[1])
    return JSONResponse(payload)


async def time_model_route(ctx: ServerContext, request: Request) -> JSONResponse:
    """GET: both trip time sets for the viewed node's ship. POST: save the configured set and which set
    is used, into `config.toml`, live. Only the server that keeps the journal events saves them."""
    auth_failure = ctx.require_http_auth(request)
    if auth_failure is not None:
        return auth_failure
    if request.method == "GET":
        response = await partial(time_model_endpoint, ctx)(request.query_params)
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


def register(ctx: ServerContext) -> list[BaseRoute]:
    return [
        Route(
            "/api/time-model", partial(time_model_route, ctx), methods=["GET", "POST"]
        ),
    ]

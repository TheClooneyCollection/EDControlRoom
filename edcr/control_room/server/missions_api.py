from __future__ import annotations

import asyncio
import logging
import sqlite3
from functools import partial
from typing import Any

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import BaseRoute, Route

from edcr.control_room.server.context import ServerContext, link_reply_response
from edcr.hub.protocol import (
    REQUEST_TRANSPORT_MISSIONS,
    LinkReply,
)
from edcr.transport_missions import read_transport_missions

logger = logging.getLogger("edcr.control_room.server.app")


def answer_transport_missions(ctx: ServerContext, body: Any) -> LinkReply:
    """Courier mission history from the stored journal events."""
    if not isinstance(body, dict):
        return LinkReply(400, {"detail": "body must be an object"})
    node_id = body.get("node_id")
    if node_id is not None and (not isinstance(node_id, str) or not node_id.strip()):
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


async def transport_missions_endpoint(
    ctx: ServerContext, request: Request
) -> JSONResponse:
    auth_failure = ctx.require_http_auth(request)
    if auth_failure is not None:
        return auth_failure
    node_id = ctx.own_node.node_id if ctx.own_node is not None else None
    if ctx.peer_link is not None:
        return await ctx.ask_hub(REQUEST_TRANSPORT_MISSIONS, {"node_id": node_id})
    if ctx.hub_side is not None:
        node_id = (request.query_params.get("node") or "").strip() or node_id
    return link_reply_response(
        await asyncio.to_thread(
            partial(answer_transport_missions, ctx), {"node_id": node_id}
        )
    )


def register(ctx: ServerContext) -> list[BaseRoute]:
    return [
        Route("/api/transport-missions", partial(transport_missions_endpoint, ctx)),
    ]

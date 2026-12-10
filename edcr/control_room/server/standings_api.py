from __future__ import annotations

import asyncio
import sqlite3
from functools import partial
from typing import Any

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import BaseRoute, Route

from edcr.control_room.server.context import ServerContext, link_reply_response
from edcr.hub.protocol import REQUEST_STANDINGS, LinkReply
from edcr.standings import read_standings


def answer_standings(ctx: ServerContext, body: Any) -> LinkReply:
    path = ctx.journal_events_file
    if path is None or not path.exists():
        return LinkReply(503, {"detail": "Journal history is not available yet"})
    if (
        not isinstance(body, dict)
        or not isinstance(body.get("node_id"), str)
        or not body["node_id"].strip()
    ):
        return LinkReply(400, {"detail": "node_id must be a nonempty string"})
    try:
        db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
        try:
            if (
                db.execute(
                    "SELECT 1 FROM journal_event WHERE node_id=? LIMIT 1",
                    (body["node_id"],),
                ).fetchone()
                is None
            ):
                return LinkReply(
                    404, {"detail": f"No journal events for node {body['node_id']}"}
                )
            return LinkReply(200, read_standings(db, body["node_id"]))
        finally:
            db.close()
    except sqlite3.Error:
        return LinkReply(503, {"detail": "Cannot read journal history"})


async def standings_endpoint(ctx: ServerContext, request: Request) -> JSONResponse:
    failure = ctx.require_http_auth(request)
    if failure is not None:
        return failure
    node_id = (
        ctx.own_node.node_id if ctx.own_node is not None else ctx.local_journal_node_id
    )
    if ctx.peer_link is not None:
        response = await ctx.ask_hub(REQUEST_STANDINGS, {"node_id": node_id})
        response.headers["Cache-Control"] = "no-store"
        return response
    if ctx.hub_side is not None:
        node_id = (request.query_params.get("node") or "").strip() or node_id
    response = link_reply_response(
        await asyncio.to_thread(answer_standings, ctx, {"node_id": node_id})
    )
    response.headers["Cache-Control"] = "no-store"
    return response


def register(ctx: ServerContext) -> list[BaseRoute]:
    return [Route("/api/standings", partial(standings_endpoint, ctx))]

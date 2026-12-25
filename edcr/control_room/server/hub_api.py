from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Awaitable, Callable, Mapping
from functools import partial
from typing import Any

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import BaseRoute, Route, WebSocketRoute
from starlette.websockets import WebSocket, WebSocketDisconnect

from edcr.control_room.input_gate import InputGateError
from edcr.control_room.protocol import (
    ACCESS_TOKEN_QUERY_PARAMETER,
    build_remote_observer_capabilities_payload,
    hydrate_message,
)
from edcr.control_room.server import (
    session_ws,
)
from edcr.control_room.server.auth import SharedAccessTokenAuth
from edcr.control_room.server.context import ServerContext, link_reply_response
from edcr.control_room.server.input_timing import save_input_timing, timing_payload
from edcr.control_room.server.pages import (
    BROWSER_PROBE_URL_PATH,
    MESSAGE_SCHEMA_URL_PATH,
)
from edcr.hub.nodes import HubLinkSession
from edcr.hub.protocol import (
    PEER_LINK_PATH,
    LinkReply,
)
from edcr.hub.relay import (
    NodeOffline,
    node_state,
)

logger = logging.getLogger(__name__)


async def health(ctx: ServerContext, request):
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


async def capabilities(ctx: ServerContext, request):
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


async def hydrate(ctx: ServerContext, request):
    auth_failure = ctx.require_http_auth(request)
    if auth_failure is not None:
        return auth_failure
    return JSONResponse(
        hydrate_message(
            session_ws._server_hydrate_data(ctx.data_provider(), broker=ctx.broker)
        )
    )


async def hub_status_endpoint(ctx: ServerContext, request: Request) -> JSONResponse:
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


async def nodes_endpoint(ctx: ServerContext, request: Request) -> JSONResponse:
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


async def recommend_night_endpoint(
    ctx: ServerContext, request: Request
) -> JSONResponse:
    """Night mode for Better routes callouts on this server; POST {"enabled": bool} switches it."""
    auth_failure = ctx.require_http_auth(request)
    if auth_failure is not None:
        return auth_failure
    if ctx.night_mode is None:
        return JSONResponse({"detail": "Night mode is not available"}, status_code=404)
    if request.method == "GET":
        return JSONResponse(ctx.night_mode.settings())
    try:
        return JSONResponse(ctx.night_mode.update(await request.json()))
    except ValueError as exc:
        return JSONResponse(
            {"detail": str(exc) or "body must be JSON"}, status_code=400
        )


async def hub_voice_endpoint(ctx: ServerContext, request: Request) -> JSONResponse:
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


async def hub_voice_listen(ctx: ServerContext, websocket: WebSocket) -> None:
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


async def peer_link_endpoint(ctx: ServerContext, websocket: WebSocket) -> None:
    """A peer's link (plan 0015): hub only, hub token required."""
    if ctx.hub_side is None:
        await websocket.close(code=4404, reason="not a hub")
        return
    if not SharedAccessTokenAuth(ctx.hub_side.token).is_websocket_authorized(websocket):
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
        handlers=ctx.link_handlers,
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


async def run_command(ctx: ServerContext, body: Any) -> JSONResponse:
    raw_input = body.get("raw_input") if isinstance(body, dict) else None
    ack = isinstance(body, dict) and body.get("command") == "ack_input"
    if not ack and (not isinstance(raw_input, str) or not raw_input.strip()):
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
    try:
        if ack:
            return JSONResponse(ctx.command_handler.ack_input(body.get("version")))
        raw_input = raw_input.strip()
        # Same synchronous call as the websocket command.submit_input path.
        accepted = ctx.command_handler.submit_input(raw_input, skip_delay=skip_delay)
    except InputGateError as exc:
        return JSONResponse(exc.payload, status_code=409)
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


async def stop_routine(ctx: ServerContext, body: Any) -> JSONResponse:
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


async def input_timing_read(
    ctx: ServerContext, params: Mapping[str, str]
) -> JSONResponse:
    if ctx.config_file is None:
        return JSONResponse({"detail": "This node has no config file"}, status_code=503)
    try:
        return JSONResponse(await asyncio.to_thread(timing_payload, ctx.config_file))
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        return JSONResponse(
            {"detail": f"Cannot read input timing: {exc}"}, status_code=500
        )


async def input_timing_save(ctx: ServerContext, body: Any) -> JSONResponse:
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


def node_action_endpoint(
    ctx: ServerContext, path: str, *, empty_body: object | None
) -> Callable[[Request], Awaitable[JSONResponse]]:
    """POST `path` here, or on the node a hub page drives. `empty_body` stands in for no body (None: required)."""
    act = ctx.node_actions[path]

    async def endpoint(request: Request) -> JSONResponse:
        auth_failure = ctx.require_http_auth(request)
        if auth_failure is not None:
            return auth_failure
        body = empty_body
        if body is None or await request.body():
            try:
                body = await request.json()
            except ValueError:
                return JSONResponse({"detail": "body must be JSON"}, status_code=400)
        node_id = ctx.viewed_node(request.query_params)
        if node_id is None:
            return await act(body)
        assert ctx.hub_side.relay is not None
        try:
            reply = await asyncio.to_thread(ctx.hub_side.relay.act, node_id, path, body)
        except NodeOffline as exc:
            return JSONResponse(
                {
                    "detail": f"Node {ctx.hub_side.relay.name(node_id)} is unreachable: {exc}",
                    "node": node_id,
                },
                status_code=502,
            )
        return link_reply_response(reply)

    return endpoint


def answer_node_action(ctx: ServerContext, path: str, body: Any) -> LinkReply:
    """A hub page's command or stop on this peer, as if posted here (called off the loop)."""
    response = ctx.node_loop.run(ctx.node_actions[path](body))
    return LinkReply(response.status_code, json.loads(bytes(response.body)))


def node_read_endpoint(
    ctx: ServerContext, path: str
) -> Callable[[Request], Awaitable[JSONResponse]]:
    read = ctx.node_reads[path]

    async def endpoint(request: Request) -> JSONResponse:
        auth_failure = ctx.require_http_auth(request)
        if auth_failure is not None:
            return auth_failure
        node_id = ctx.viewed_node(request.query_params)
        if node_id is None:
            return await read(request.query_params)
        assert ctx.hub_side.relay is not None
        params = {
            key: value
            for key, value in request.query_params.items()
            if key not in {"node", ACCESS_TOKEN_QUERY_PARAMETER}
        }
        try:
            reply = await asyncio.to_thread(
                ctx.hub_side.relay.read, node_id, path, params
            )
        except NodeOffline as exc:
            name = ctx.hub_side.relay.name(node_id)
            return JSONResponse(
                {"detail": f"Node {name} is unreachable: {exc}", "node": node_id},
                status_code=502,
            )
        return link_reply_response(reply)

    return endpoint


def answer_node_read(
    ctx: ServerContext, path: str, params: dict[str, str]
) -> LinkReply:
    """A hub page's read on this peer, called off the loop (it may ask the hub in turn)."""
    response = ctx.node_loop.run(ctx.node_reads[path](params))
    return LinkReply(response.status_code, json.loads(bytes(response.body)))


def register(ctx: ServerContext) -> list[BaseRoute]:
    return [
        Route("/health", partial(health, ctx)),
        Route("/capabilities", partial(capabilities, ctx)),
        Route("/hydrate", partial(hydrate, ctx)),
        Route("/api/hub-status", partial(hub_status_endpoint, ctx)),
        Route("/api/nodes", partial(nodes_endpoint, ctx)),
        Route(
            "/api/hub-voice", partial(hub_voice_endpoint, ctx), methods=["GET", "POST"]
        ),
        Route(
            "/api/recommend-night",
            partial(recommend_night_endpoint, ctx),
            methods=["GET", "POST"],
        ),
        WebSocketRoute(PEER_LINK_PATH, partial(peer_link_endpoint, ctx)),
        WebSocketRoute("/api/hub-voice/listen", partial(hub_voice_listen, ctx)),
        Route("/api/input-timing", node_read_endpoint(ctx, "/api/input-timing")),
        Route(
            "/api/input-timing",
            node_action_endpoint(ctx, "/api/input-timing", empty_body=None),
            methods=["POST"],
        ),
        Route(
            "/api/command",
            node_action_endpoint(ctx, "/api/command", empty_body=None),
            methods=["POST"],
        ),
        Route(
            "/api/stop",
            node_action_endpoint(ctx, "/api/stop", empty_body={}),
            methods=["POST"],
        ),
    ]

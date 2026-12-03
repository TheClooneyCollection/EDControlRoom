from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import Any

from starlette.routing import BaseRoute, WebSocketRoute
from starlette.websockets import WebSocket, WebSocketDisconnect

from edcr.control_room.protocol import (
    hydrate_message,
)
from edcr.control_room.protocol.data_messages import (
    CONTROL_ROOM_HYDRATE,
    control_room_data_message,
)
from edcr.control_room.routine_stop import normalize_routine_stop_mode
from edcr.control_room.server import haul_search, route_compare
from edcr.control_room.server.broker import InMemoryObserverSessionBroker
from edcr.control_room.server.commands import (
    ObserverSessionCommandHandler,
    trade_route_from_payload,
)
from edcr.control_room.server.context import ServerContext
from edcr.control_room.server.messages import protocol_message
from edcr.hub.peer import PeerLink
from edcr.hub.relay import (
    NodeOffline,
    relay_error,
)
from edcr.inara.trade_routes import (
    TradeRoute,
)
from edcr.platform.local_time import SystemLocalTimezone
from edcr.routing.web import (
    route_payload,
)

logger = logging.getLogger(__name__)


async def session(ctx: ServerContext, websocket: WebSocket) -> None:
    if not ctx.auth.is_websocket_authorized(websocket):
        await websocket.close(code=4401, reason="authentication required")
        return
    client_name = websocket.query_params.get("client_name", "observer-client")
    node_id = ctx.viewed_node(websocket.query_params)
    if node_id is not None:
        await relayed_session(ctx, websocket, node_id, client_name)
        return
    await websocket.accept()
    observer = ctx.broker.register_observer(client_name)
    try:
        for message in session_start_messages(
            observer.session_id,
            ctx.data_provider,
            ctx.broker,
            client_role=ctx.broker.current_session_role(observer.session_id),
        ):
            await websocket.send_json(message)
        sender = asyncio.create_task(_send_session_messages(websocket, observer))
        receiver = asyncio.create_task(
            _receive_session_messages(
                websocket,
                observer=observer,
                command_handler=ctx.command_handler,
                broker=ctx.broker,
                data_provider=ctx.data_provider,
                journal_dir=ctx.journal_dir,
                peer_link=ctx.peer_link,
                route_compare_navroute_wait_seconds=ctx.route_compare_navroute_wait_seconds,
                route_compare_compare_retry_attempts=ctx.route_compare_compare_retry_attempts,
            )
        )
        done, pending = await asyncio.wait(
            {sender, receiver},
            return_when=asyncio.FIRST_COMPLETED,
        )
        for task in pending:
            task.cancel()
        for task in done:
            task.result()
    except WebSocketDisconnect:
        pass
    finally:
        ctx.broker.unregister(observer.session_id)


def answer_node_command(
    ctx: ServerContext, channel_id: str, message: dict[str, Any]
) -> dict[str, Any] | None:
    """A hub page's session command on this peer, through the same handler as a local page's."""
    if message.get("message_type") == "command.request_active_operator":
        # Hub pages are not sessions on this server; they all drive it alike.
        return relay_error(
            message.get("message_id"),
            "unsupported_message_type",
            "Hub pages do not claim the operator role on a node.",
        )
    return ctx.node_loop.run(
        _handle_session_message_async(
            message,
            session_id=channel_id,
            client_role="active_operator",
            command_handler=ctx.command_handler,
            broker=ctx.broker,
            data_provider=ctx.data_provider,
            journal_dir=ctx.journal_dir,
            peer_link=ctx.peer_link,
            route_compare_navroute_wait_seconds=ctx.route_compare_navroute_wait_seconds,
            route_compare_compare_retry_attempts=ctx.route_compare_compare_retry_attempts,
        )
    )


def open_node_session(ctx: ServerContext, session_id: str) -> list[dict[str, Any]]:
    """The first messages of a hub page's channel on this peer, as a local page gets them."""
    # Hub pages drive the node (plan 0015), so they get the operator controls a local operator page gets.
    return session_start_messages(
        session_id, ctx.data_provider, ctx.broker, client_role="active_operator"
    )


@dataclass
class RelayedSessionState:
    """Mutable state shared by one channel pump and its command receiver."""

    channel_id: str | None
    latest_hydrate: dict[str, Any] | None
    client_role: str
    pending: dict[str, asyncio.TimerHandle]


async def relayed_session(
    ctx: ServerContext, websocket: WebSocket, node_id: str, client_name: str
) -> None:
    """Stream a peer's session to a hub page and send the page's commands to it. While the peer is
    away the page stays connected, is told so once, and gets a fresh hydrate when the peer links
    again. A command the peer does not answer in time, or that is cut off by the link closing,
    gets a `node_unreachable` error, so the page never waits on it."""
    assert ctx.hub_side.relay is not None
    await websocket.accept()
    loop = asyncio.get_running_loop()
    # Session messages, or the reason the channel ended (a str).
    queue: asyncio.Queue[dict[str, Any] | str] = asyncio.Queue()
    send_lock = asyncio.Lock()
    owned = (
        ctx.peer_recommendations
        if ctx.peer_recommendations is not None and ctx.peer_recommendations.owns
        else None
    )
    state = RelayedSessionState(None, None, "observer", {})
    # Commands sent to the node and not answered yet: message id -> their timeout.

    async def send(message: dict[str, Any]) -> None:
        async with send_lock:
            await websocket.send_json(message)

    def deliver(message: dict[str, Any]) -> None:
        loop.call_soon_threadsafe(queue.put_nowait, message)

    remove_recommend_listener = (
        owned.listen(node_id, lambda: deliver({"_recommendation_update": True}))
        if owned
        else None
    )

    def end(detail: str) -> None:
        loop.call_soon_threadsafe(queue.put_nowait, detail)

    def unreachable(message_id: str, detail: str) -> dict[str, Any]:
        return relay_error(
            message_id,
            "node_unreachable",
            f"Node {ctx.hub_side.relay.name(node_id)} is unreachable: {detail}",
        )

    def expire(message_id: str, timeout_s: float) -> None:
        if state.pending.pop(message_id, None) is not None:
            queue.put_nowait(unreachable(message_id, f"no answer in {timeout_s:g} s"))

    async def pump() -> None:
        told_offline = False
        while True:
            try:
                state.channel_id = ctx.hub_side.relay.open_channel(
                    node_id, client_name, deliver, end
                )
            except NodeOffline as exc:
                if not told_offline:
                    await send(
                        node_offline_message(ctx.hub_side.relay.name(node_id), str(exc))
                    )
                    told_offline = True
                await asyncio.sleep(NODE_RETRY_S)
                continue
            told_offline = False
            while True:
                item = await queue.get()
                if isinstance(item, str):
                    state.channel_id = None
                    for message_id, timer in list(state.pending.items()):
                        timer.cancel()
                        await send(unreachable(message_id, item))
                    state.pending.clear()
                    await send(
                        node_offline_message(ctx.hub_side.relay.name(node_id), item)
                    )
                    told_offline = True
                    break
                answered = item.get("correlation_message_id")
                timer = (
                    state.pending.pop(answered, None)
                    if isinstance(answered, str)
                    else None
                )
                if timer is not None:
                    timer.cancel()
                if item.get("_recommendation_update"):
                    if state.latest_hydrate is None:
                        continue
                    item = control_room_data_message(
                        CONTROL_ROOM_HYDRATE, state.latest_hydrate["payload"]
                    )
                elif item.get("message_type") == "control_room.hydrate" and owned:
                    state.latest_hydrate = item
                    owned.selection(
                        node_id, item["payload"].get("selected_trade_route")
                    )
                elif item.get("message_type") == "event.connection_ready":
                    state.client_role = item["payload"].get("client_role", "observer")
                if owned and item.get("message_type") == "control_room.hydrate":
                    item = {
                        **item,
                        "payload": {
                            **item["payload"],
                            "route_recommendations": owned.current(node_id),
                        },
                    }
                await send(item)
            await asyncio.sleep(NODE_RETRY_S)

    async def forward_commands() -> None:
        while True:
            message = await websocket.receive_json()
            if not isinstance(message, dict) or not str(
                message.get("message_type", "")
            ).startswith("command."):
                continue
            message_id = message.get("message_id")
            message_id = str(message_id) if message_id is not None else None
            if state.channel_id is None:
                if message_id is not None:
                    await send(unreachable(message_id, "not linked to the hub"))
                continue
            if (
                owned
                and message["message_type"] == "command.dismiss_route_recommendation"
            ):
                payload = message.get("payload")
                key = payload.get("key") if isinstance(payload, dict) else None
                if state.client_role != "active_operator":
                    await send(
                        relay_error(
                            message_id,
                            "active_operator_required",
                            "An active operator is required.",
                        )
                    )
                elif not isinstance(key, str) or not owned.dismiss(node_id, key):
                    await send(
                        relay_error(
                            message_id,
                            "invalid_command",
                            "Recommendation is no longer available.",
                        )
                    )
                else:
                    await send(
                        protocol_message(
                            "response.success",
                            {"accepted": True},
                            correlation_message_id=message_id,
                        )
                    )
                continue
            if message_id is not None:
                timeout_s = ctx.hub_side.relay.command_timeout_s(
                    str(message["message_type"])
                )
                state.pending[message_id] = loop.call_later(
                    timeout_s, expire, message_id, timeout_s
                )
            try:
                await asyncio.to_thread(
                    ctx.hub_side.relay.command, state.channel_id, message
                )
            except NodeOffline as exc:
                timer = (
                    state.pending.pop(message_id, None)
                    if message_id is not None
                    else None
                )
                if timer is not None:
                    timer.cancel()
                    await send(unreachable(message_id, str(exc)))

    tasks = {asyncio.create_task(pump()), asyncio.create_task(forward_commands())}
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
        for timer in state.pending.values():
            timer.cancel()
        if remove_recommend_listener is not None:
            remove_recommend_listener()
        if state.channel_id is not None:
            ctx.hub_side.relay.close_channel(state.channel_id)


NODE_RETRY_S = 2.0


def node_offline_message(node_name: str, detail: str) -> dict[str, Any]:
    """Tells a hub page the node it looks at went away, as an activity log line."""
    stamp = datetime.now(SystemLocalTimezone()).isoformat(timespec="seconds")
    return protocol_message(
        "event.activity_log_appended",
        {
            "entry": {
                "entry_id": f"node-offline-{time.time_ns()}",
                "timestamp": stamp,
                "message_text": f"Node {node_name} is offline ({detail}); showing it again when it links.",
                "severity": "error",
            }
        },
    )


def session_start_messages(
    session_id: str,
    data_provider: Callable[[], object],
    broker: InMemoryObserverSessionBroker,
    *,
    client_role: str,
) -> list[dict[str, Any]]:
    """What a session gets first: connection ready, then the hydrate."""
    data = data_provider()
    return [
        protocol_message(
            "event.connection_ready",
            {
                "session_id": session_id,
                "server_name": data.server_status.server_name,
                "server_version": data.server_status.server_version,
                "client_role": client_role,
                "capability_names": data.server_status.capability_names,
            },
        ),
        hydrate_message(_server_hydrate_data(data_provider(), broker=broker)),
    ]


def _response_error(
    error_code: str,
    error_message: str,
    *,
    retryable: bool,
    correlation_message_id: str | None,
) -> dict[str, object]:
    return protocol_message(
        "response.error",
        {
            "error_code": error_code,
            "error_message": error_message,
            "retryable": retryable,
        },
        correlation_message_id=correlation_message_id,
    )


def _server_hydrate_data(
    data: object,
    *,
    broker: InMemoryObserverSessionBroker,
) -> object:
    selected_trade_route = broker.server_state.selected_trade_route() or getattr(
        data, "selected_trade_route", None
    )
    running_trade_route = broker.server_state.running_trade_route() or getattr(
        data, "running_trade_route", None
    )
    active_spansh_route = _active_spansh_route_payload(broker)
    return replace(
        data,
        selected_trade_route=selected_trade_route,
        running_trade_route=running_trade_route,
        active_spansh_route=active_spansh_route,
        route_recommendations=broker.server_state.route_recommendations(),
    )


def _active_spansh_route_payload(
    broker: InMemoryObserverSessionBroker,
) -> dict[str, Any] | None:
    route_id = broker.server_state.active_spansh_route_id()
    if not route_id:
        return None
    route = broker.server_state.get_spansh_route(route_id)
    if route is None:
        return None
    return {"route_id": route_id, "route": route_payload(route)}


def _publish_route_hydrate(
    *,
    broker: InMemoryObserverSessionBroker,
    data_provider: Callable[[], object] | None,
) -> None:
    if data_provider is None:
        return
    broker.publish_data_message(
        hydrate_message(_server_hydrate_data(data_provider(), broker=broker))
    )


def _persist_route_state(
    command_handler: ObserverSessionCommandHandler | None,
    *,
    selected_trade_route: TradeRoute | None = None,
    running_trade_route: TradeRoute | None = None,
) -> None:
    if command_handler is None:
        return
    persist = getattr(command_handler, "persist_trade_route_state", None)
    if callable(persist):
        persist(
            selected_trade_route=selected_trade_route,
            running_trade_route=running_trade_route,
        )


async def _handle_search_haul_routes_message_async(
    message: dict[str, object],
    *,
    client_role: str,
    data_provider: Callable[[], object] | None,
    peer_link: PeerLink | None,
) -> dict[str, object]:
    message_id_value = message.get("message_id")
    correlation_message_id = (
        message_id_value if isinstance(message_id_value, str) else None
    )
    payload_value = message.get("payload", {})
    payload = payload_value if isinstance(payload_value, dict) else {}
    if data_provider is None:
        return _transport_unavailable_error(correlation_message_id)
    try:
        search = haul_search._haul_search_from_payload(payload, data=data_provider())
        await asyncio.to_thread(
            haul_search._save_haul_search_defaults, search.query_params
        )
        result = await asyncio.to_thread(
            haul_search._run_haul_search, search, peer_link=peer_link
        )
    except haul_search._HaulSearchError as exc:
        return haul_search._haul_search_error_response(exc, correlation_message_id)
    return haul_search._haul_search_success_response(result, correlation_message_id)


async def _handle_dispatch_route_all_in_one_async(
    message: dict[str, object],
    *,
    command_handler: ObserverSessionCommandHandler | None,
    broker: InMemoryObserverSessionBroker,
    journal_dir: Path | None,
    navroute_wait_seconds_default: float,
    compare_retry_attempts_default: int,
) -> dict[str, object]:
    message_id_value = message.get("message_id")
    correlation_message_id = (
        message_id_value if isinstance(message_id_value, str) else None
    )
    payload_value = message.get("payload", {})
    payload = payload_value if isinstance(payload_value, dict) else {}
    if command_handler is None:
        return _transport_unavailable_error(correlation_message_id)

    source_system = haul_search._payload_string(payload, "from")
    destination_system = haul_search._payload_string(payload, "to")
    if not source_system or not destination_system:
        return _response_error(
            "invalid_command",
            "Route all-in-one requires from and to system names.",
            retryable=True,
            correlation_message_id=correlation_message_id,
        )
    try:
        range_ly = float(payload["range"])
    except (KeyError, TypeError, ValueError):
        return _response_error(
            "invalid_command",
            "Route all-in-one requires numeric range.",
            retryable=True,
            correlation_message_id=correlation_message_id,
        )
    try:
        efficiency = int(payload.get("efficiency", 60))
        supercharge_multiplier = int(payload.get("supercharge_multiplier", 4))
    except (TypeError, ValueError):
        return _response_error(
            "invalid_command",
            "Route all-in-one efficiency and supercharge_multiplier must be integers.",
            retryable=True,
            correlation_message_id=correlation_message_id,
        )
    galaxy_map_settle_value = payload.get("galaxy_map_settle")
    if not isinstance(galaxy_map_settle_value, (int, float)):
        return _response_error(
            "invalid_command",
            "Route all-in-one requires a numeric galaxy_map_settle.",
            retryable=True,
            correlation_message_id=correlation_message_id,
        )
    galaxy_map_settle = float(galaxy_map_settle_value)
    haul_search._payload_string(payload, "station")

    navroute_wait_value = payload.get("navroute_wait_seconds")
    navroute_wait_seconds = (
        float(navroute_wait_value)
        if isinstance(navroute_wait_value, (int, float)) and navroute_wait_value >= 0
        else navroute_wait_seconds_default
    )
    compare_retry_value = payload.get("compare_retry_attempts")
    compare_retry_attempts = (
        int(compare_retry_value)
        if isinstance(compare_retry_value, int) and compare_retry_value >= 1
        else compare_retry_attempts_default
    )
    raw_command_value = payload.get("raw_command")
    raw_command = raw_command_value if isinstance(raw_command_value, str) else None
    skip_delay_value = payload.get("skip_delay")
    skip_delay = bool(skip_delay_value) if isinstance(skip_delay_value, bool) else False

    phases: list[dict[str, Any]] = []

    try:
        command_handler.dispatch_destination(
            destination_system,
            galaxy_map_settle,
            skip_delay=skip_delay,
            raw_command=raw_command,
        )
    except Exception as exc:
        logger.exception("route all-in-one: dispatch_destination failed")
        return _command_execution_failed_error(exc, correlation_message_id)
    phases.append(
        {
            "phase": "dispatch_destination",
            "status": "ok",
            "destination_system": destination_system,
        }
    )

    try:
        _spansh, spansh_route_id, spansh_payload = await asyncio.to_thread(
            route_compare.fetch_and_cache_spansh_route,
            broker=broker,
            source_system=source_system,
            destination_system=destination_system,
            range_ly=range_ly,
            efficiency=efficiency,
            supercharge_multiplier=supercharge_multiplier,
        )
    except route_compare.RouteCompareError as exc:
        phases.append(
            {"phase": "fetch_spansh", "status": "error", "detail": exc.detail}
        )
        return _response_error(
            "route_all_in_one_spansh_failed",
            exc.detail,
            retryable=exc.retryable,
            correlation_message_id=correlation_message_id,
        )
    phases.append(
        {
            "phase": "fetch_spansh",
            "status": "ok",
            "route_id": spansh_route_id,
            "waypoint_count": len(spansh_payload["spansh"]["waypoints"]),
        }
    )

    last_error: route_compare.RouteCompareError | None = None
    comparison_payload: dict[str, Any] | None = None
    for attempt in range(1, compare_retry_attempts + 1):
        await asyncio.sleep(navroute_wait_seconds)
        try:
            comparison_payload = await asyncio.to_thread(
                route_compare.build_and_cache_live_comparison,
                broker=broker,
                journal_dir=journal_dir,
                source_system=source_system,
                destination_system=destination_system,
                range_ly=range_ly,
                efficiency=efficiency,
                supercharge_multiplier=supercharge_multiplier,
            )
        except route_compare.RouteCompareError as exc:
            last_error = exc
            phases.append(
                {
                    "phase": "compare",
                    "status": "retryable"
                    if exc.retryable and attempt < compare_retry_attempts
                    else "error",
                    "attempt": attempt,
                    "detail": exc.detail,
                }
            )
            if not exc.retryable or attempt >= compare_retry_attempts:
                return _response_error(
                    "route_all_in_one_compare_failed",
                    exc.detail,
                    retryable=exc.retryable,
                    correlation_message_id=correlation_message_id,
                )
            continue
        phases.append({"phase": "compare", "status": "ok", "attempt": attempt})
        break

    if comparison_payload is None:
        detail = (
            last_error.detail if last_error else "route comparison did not complete"
        )
        return _response_error(
            "route_all_in_one_compare_failed",
            detail,
            retryable=True,
            correlation_message_id=correlation_message_id,
        )

    return protocol_message(
        "response.success",
        {
            "accepted": True,
            "message_text": "Route all-in-one complete.",
            "result": {
                "route_id": comparison_payload.get("route_id"),
                "comparison": comparison_payload,
                "phases": phases,
                "navroute_wait_seconds": navroute_wait_seconds,
                "compare_retry_attempts": compare_retry_attempts,
            },
        },
        correlation_message_id=correlation_message_id,
    )


async def _send_session_messages(websocket: WebSocket, observer) -> None:
    while True:
        message = await observer.queue.get()
        if "schema" in message:
            await websocket.send_json(message)
        else:
            await websocket.send_json(
                protocol_message(message["message_type"], message["payload"])
            )


async def _receive_session_messages(
    websocket: WebSocket,
    *,
    observer,
    command_handler: ObserverSessionCommandHandler | None,
    broker: InMemoryObserverSessionBroker,
    data_provider: Callable[[], object],
    journal_dir: Path | None,
    peer_link: PeerLink | None,
    route_compare_navroute_wait_seconds: float,
    route_compare_compare_retry_attempts: int,
) -> None:
    while True:
        message = await websocket.receive_json()
        response = await _handle_session_message_async(
            message,
            session_id=observer.session_id,
            client_role=broker.current_session_role(observer.session_id),
            command_handler=command_handler,
            broker=broker,
            data_provider=data_provider,
            journal_dir=journal_dir,
            peer_link=peer_link,
            route_compare_navroute_wait_seconds=route_compare_navroute_wait_seconds,
            route_compare_compare_retry_attempts=route_compare_compare_retry_attempts,
        )
        if response is None:
            continue
        await websocket.send_json(response)


async def _handle_session_message_async(
    message: dict[str, object],
    *,
    session_id: str,
    client_role: str,
    command_handler: ObserverSessionCommandHandler | None,
    broker: InMemoryObserverSessionBroker,
    data_provider: Callable[[], object] | None = None,
    journal_dir: Path | None = None,
    peer_link: PeerLink | None = None,
    route_compare_navroute_wait_seconds: float = 6.0,
    route_compare_compare_retry_attempts: int = 3,
) -> dict[str, object] | None:
    if message.get("message_type") == "command.search_haul_routes":
        return await _handle_search_haul_routes_message_async(
            message,
            client_role=client_role,
            data_provider=data_provider,
            peer_link=peer_link,
        )
    if message.get("message_type") == "command.dispatch_route_all_in_one":
        return await _handle_dispatch_route_all_in_one_async(
            message,
            command_handler=command_handler,
            broker=broker,
            journal_dir=journal_dir,
            navroute_wait_seconds_default=route_compare_navroute_wait_seconds,
            compare_retry_attempts_default=route_compare_compare_retry_attempts,
        )
    return _handle_session_message(
        message,
        session_id=session_id,
        client_role=client_role,
        command_handler=command_handler,
        broker=broker,
        data_provider=data_provider,
    )


def _handle_session_message(
    message: dict[str, object],
    *,
    session_id: str,
    client_role: str,
    command_handler: ObserverSessionCommandHandler | None,
    broker: InMemoryObserverSessionBroker,
    data_provider: Callable[[], object] | None = None,
) -> dict[str, object] | None:
    message_type = str(message.get("message_type", ""))
    message_id = message.get("message_id")
    correlation_message_id = str(message_id) if message_id is not None else None
    payload_value = message.get("payload", {})
    payload = payload_value if isinstance(payload_value, dict) else {}

    if message_type == "command.request_active_operator":
        broker.set_active_operator_session(session_id)
        return protocol_message(
            "response.success",
            {
                "accepted": True,
                "message_text": "Active operator role assigned.",
                "result": {"client_role": "active_operator"},
            },
            correlation_message_id=correlation_message_id,
        )

    if message_type == "command.submit_input":
        raw_input = payload.get("raw_input")
        if not isinstance(raw_input, str):
            return protocol_message(
                "response.error",
                {
                    "error_code": "invalid_command",
                    "error_message": "Command input must include raw_input text.",
                    "recommended_action": "Send a raw_input string.",
                    "retryable": True,
                },
                correlation_message_id=correlation_message_id,
            )
        if command_handler is None:
            return protocol_message(
                "response.error",
                {
                    "error_code": "active_operator_transport_unavailable",
                    "error_message": "Remote active-operator command execution is not available yet.",
                    "recommended_action": "Keep using embedded local mode for operator commands until promotion lands.",
                    "retryable": False,
                },
                correlation_message_id=correlation_message_id,
            )
        try:
            skip_delay_value = payload.get("skip_delay")
            skip_delay = (
                skip_delay_value if isinstance(skip_delay_value, bool) else None
            )
            command_handler.submit_input(raw_input, skip_delay=skip_delay)
        except Exception as exc:
            logger.exception("submit_input dispatch failed")
            return protocol_message(
                "response.error",
                {
                    "error_code": "command_execution_failed",
                    "error_message": str(exc) or "Remote command execution failed.",
                    "recommended_action": "Check the command and server activity log, then try again.",
                    "retryable": True,
                },
                correlation_message_id=correlation_message_id,
            )
        return protocol_message(
            "response.success",
            {
                "accepted": True,
                "message_text": "Command accepted.",
                "result": {"raw_input": raw_input},
            },
            correlation_message_id=correlation_message_id,
        )

    if message_type == "command.dispatch_destination":
        if command_handler is None:
            return _transport_unavailable_error(correlation_message_id)
        destination = payload.get("destination")
        galaxy_map_settle = payload.get("galaxy_map_settle")
        raw_command_value = payload.get("raw_command")
        raw_command = raw_command_value if isinstance(raw_command_value, str) else None
        if not isinstance(destination, str) or not destination.strip():
            return protocol_message(
                "response.error",
                {
                    "error_code": "invalid_command",
                    "error_message": "Destination dispatch commands must include a destination string.",
                    "recommended_action": "Send a non-empty destination value.",
                    "retryable": True,
                },
                correlation_message_id=correlation_message_id,
            )
        if not isinstance(galaxy_map_settle, (int, float)):
            return protocol_message(
                "response.error",
                {
                    "error_code": "invalid_command",
                    "error_message": "Destination dispatch commands must include a numeric galaxy_map_settle.",
                    "recommended_action": "Send a numeric galaxy_map_settle value.",
                    "retryable": True,
                },
                correlation_message_id=correlation_message_id,
            )
        try:
            skip_delay_value = payload.get("skip_delay")
            skip_delay = (
                bool(skip_delay_value) if isinstance(skip_delay_value, bool) else False
            )
            command_handler.dispatch_destination(
                destination.strip(),
                float(galaxy_map_settle),
                skip_delay=skip_delay,
                raw_command=raw_command,
            )
        except Exception as exc:
            logger.exception("dispatch_destination failed")
            return _command_execution_failed_error(exc, correlation_message_id)
        return protocol_message(
            "response.success",
            {
                "accepted": True,
                "message_text": "Destination routine accepted.",
                "result": {"destination": destination.strip()},
            },
            correlation_message_id=correlation_message_id,
        )

    if message_type == "command.dispatch_travel":
        if command_handler is None:
            return _transport_unavailable_error(correlation_message_id)
        system = payload.get("system")
        station = payload.get("station", "")
        raw_command_value = payload.get("raw_command")
        raw_command = raw_command_value if isinstance(raw_command_value, str) else None
        if not isinstance(system, str) or not system.strip():
            return protocol_message(
                "response.error",
                {
                    "error_code": "invalid_command",
                    "error_message": "Travel dispatch commands must include a system string.",
                    "recommended_action": "Send a non-empty destination system value.",
                    "retryable": True,
                },
                correlation_message_id=correlation_message_id,
            )
        if not isinstance(station, str):
            return protocol_message(
                "response.error",
                {
                    "error_code": "invalid_command",
                    "error_message": "Travel dispatch commands must include a station string when station is present.",
                    "recommended_action": "Send a station string or omit it for system-only travel.",
                    "retryable": True,
                },
                correlation_message_id=correlation_message_id,
            )
        try:
            skip_delay_value = payload.get("skip_delay")
            skip_delay = (
                bool(skip_delay_value) if isinstance(skip_delay_value, bool) else False
            )
            manual_landing_value = payload.get("manual_landing", payload.get("on_land"))
            manual_landing = (
                bool(manual_landing_value)
                if isinstance(manual_landing_value, bool)
                else False
            )
            command_handler.dispatch_travel(
                system=system.strip(),
                station=station.strip(),
                manual_landing=manual_landing,
                skip_delay=skip_delay,
                raw_command=raw_command,
            )
        except Exception as exc:
            logger.exception("dispatch_travel failed")
            return _command_execution_failed_error(exc, correlation_message_id)
        return protocol_message(
            "response.success",
            {
                "accepted": True,
                "message_text": "Travel routine accepted.",
                "result": {
                    "system": system.strip(),
                    "station": station.strip(),
                },
            },
            correlation_message_id=correlation_message_id,
        )

    if message_type == "command.dispatch_mission_route":
        if command_handler is None:
            return _transport_unavailable_error(correlation_message_id)
        raw_stops = payload.get("stops")
        if not isinstance(raw_stops, list) or not raw_stops:
            return protocol_message(
                "response.error",
                {
                    "error_code": "invalid_command",
                    "error_message": "Mission route needs a non-empty stops list.",
                    "retryable": True,
                },
                correlation_message_id=correlation_message_id,
            )
        stops: list[dict[str, object]] = []
        for raw_stop in raw_stops:
            if not isinstance(raw_stop, dict):
                return protocol_message(
                    "response.error",
                    {
                        "error_code": "invalid_command",
                        "error_message": "Every mission route stop must be an object.",
                        "retryable": True,
                    },
                    correlation_message_id=correlation_message_id,
                )
            system = raw_stop.get("system")
            station = raw_stop.get("station", "")
            manual = raw_stop.get("manual_landing", False)
            if (
                not isinstance(system, str)
                or not system.strip()
                or not isinstance(station, str)
                or not isinstance(manual, bool)
            ):
                return protocol_message(
                    "response.error",
                    {
                        "error_code": "invalid_command",
                        "error_message": "Stops require a system, optional station, and manual_landing boolean.",
                        "retryable": True,
                    },
                    correlation_message_id=correlation_message_id,
                )
            stops.append(
                {
                    "system": system.strip(),
                    "station": station.strip(),
                    "manual_landing": manual,
                }
            )
        try:
            command_handler.dispatch_mission_route(
                stops=stops,
                skip_delay=bool(payload.get("skip_delay", False)),
                raw_command=str(payload.get("raw_command") or "web mission route"),
            )
        except Exception as exc:
            logger.exception("dispatch_mission_route failed")
            return _command_execution_failed_error(exc, correlation_message_id)
        return protocol_message(
            "response.success",
            {
                "accepted": True,
                "message_text": "Mission route accepted.",
                "result": {"stop_count": len(stops)},
            },
            correlation_message_id=correlation_message_id,
        )

    if message_type == "command.dispatch_spansh_route":
        if command_handler is None:
            return _transport_unavailable_error(correlation_message_id)
        route_id_value = payload.get("route_id")
        if not isinstance(route_id_value, str) or not route_id_value.strip():
            return protocol_message(
                "response.error",
                {
                    "error_code": "invalid_command",
                    "error_message": "Spansh dispatch commands must include a route_id string.",
                    "recommended_action": "Run route compare first, then pass its route_id.",
                    "retryable": True,
                },
                correlation_message_id=correlation_message_id,
            )
        route = broker.server_state.get_spansh_route(route_id_value.strip())
        if route is None:
            return protocol_message(
                "response.error",
                {
                    "error_code": "invalid_command",
                    "error_message": "Spansh route no longer cached; run Compare again.",
                    "recommended_action": "Re-run route compare and dispatch with the new route_id.",
                    "retryable": True,
                },
                correlation_message_id=correlation_message_id,
            )
        station_value = payload.get("station", "")
        if not isinstance(station_value, str):
            return protocol_message(
                "response.error",
                {
                    "error_code": "invalid_command",
                    "error_message": "Spansh dispatch station must be a string when present.",
                    "recommended_action": "Send station as a string or omit it for system-only travel.",
                    "retryable": True,
                },
                correlation_message_id=correlation_message_id,
            )
        raw_command_value = payload.get("raw_command")
        raw_command = raw_command_value if isinstance(raw_command_value, str) else None
        try:
            skip_delay_value = payload.get("skip_delay")
            skip_delay = (
                bool(skip_delay_value) if isinstance(skip_delay_value, bool) else False
            )
            command_handler.dispatch_spansh_route(
                route=route,
                station=station_value.strip(),
                skip_delay=skip_delay,
                raw_command=raw_command,
            )
        except Exception as exc:
            logger.exception("dispatch_spansh_route failed")
            return _command_execution_failed_error(exc, correlation_message_id)
        broker.server_state.set_active_spansh_route(route_id_value.strip())
        _publish_route_hydrate(broker=broker, data_provider=data_provider)
        return protocol_message(
            "response.success",
            {
                "accepted": True,
                "message_text": "Spansh route dispatch accepted.",
                "result": {
                    "route_id": route_id_value.strip(),
                    "station": station_value.strip(),
                    "destination_system": route.destination_system,
                    "waypoint_count": len(route.waypoints),
                },
            },
            correlation_message_id=correlation_message_id,
        )

    if message_type == "command.dispatch_haul_loop":
        if command_handler is None:
            return _transport_unavailable_error(correlation_message_id)
        params_value = payload.get("params", {})
        if not isinstance(params_value, dict):
            return protocol_message(
                "response.error",
                {
                    "error_code": "invalid_command",
                    "error_message": "Haul dispatch commands must include a params mapping.",
                    "recommended_action": "Send string haul params as a JSON object.",
                    "retryable": True,
                },
                correlation_message_id=correlation_message_id,
            )
        raw_command_value = payload.get("raw_command")
        raw_command = raw_command_value if isinstance(raw_command_value, str) else None
        trade_route = trade_route_from_payload(payload.get("trade_route"))
        params_for_dispatch = {
            str(key): str(value) for key, value in params_value.items()
        }
        if (
            trade_route is not None
            and trade_route.profit_per_trip
            and not params_for_dispatch.get("route_profit_per_trip")
        ):
            params_for_dispatch["route_profit_per_trip"] = trade_route.profit_per_trip
        try:
            skip_delay_value = payload.get("skip_delay")
            skip_delay = (
                bool(skip_delay_value) if isinstance(skip_delay_value, bool) else False
            )
            command_handler.dispatch_haul_loop(
                params=params_for_dispatch,
                skip_delay=skip_delay,
                raw_command=raw_command,
            )
        except Exception as exc:
            logger.exception("dispatch_haul_loop failed")
            return _command_execution_failed_error(exc, correlation_message_id)
        if trade_route is not None:
            broker.server_state.set_selected_trade_route(trade_route)
            broker.server_state.set_running_trade_route(trade_route)
            _persist_route_state(
                command_handler,
                selected_trade_route=trade_route,
                running_trade_route=trade_route,
            )
            _publish_route_hydrate(broker=broker, data_provider=data_provider)
        return protocol_message(
            "response.success",
            {
                "accepted": True,
                "message_text": "Haul routine accepted.",
            },
            correlation_message_id=correlation_message_id,
        )

    if message_type == "command.dismiss_route_recommendation":
        key = payload.get("key")
        if not isinstance(
            key, str
        ) or not broker.server_state.dismiss_route_recommendation(key):
            return protocol_message(
                "response.error",
                {
                    "error_code": "invalid_command",
                    "error_message": "Recommendation is no longer available.",
                    "retryable": False,
                },
                correlation_message_id=correlation_message_id,
            )
        _publish_route_hydrate(broker=broker, data_provider=data_provider)
        return protocol_message(
            "response.success",
            {"accepted": True},
            correlation_message_id=correlation_message_id,
        )

    if message_type == "command.select_trade_route":
        trade_route = trade_route_from_payload(payload.get("route"))
        if trade_route is None:
            return protocol_message(
                "response.error",
                {
                    "error_code": "invalid_command",
                    "error_message": "Trade-route selection commands must include a valid route object.",
                    "recommended_action": "Send a route returned by command.search_haul_routes.",
                    "retryable": True,
                },
                correlation_message_id=correlation_message_id,
            )
        broker.server_state.set_selected_trade_route(trade_route)
        _persist_route_state(
            command_handler,
            selected_trade_route=trade_route,
        )
        _publish_route_hydrate(broker=broker, data_provider=data_provider)
        return protocol_message(
            "response.success",
            {
                "accepted": True,
                "message_text": "Trade route selection stored.",
                "result": {"route": haul_search._trade_route_to_payload(trade_route)},
            },
            correlation_message_id=correlation_message_id,
        )

    if message_type == "command.search_haul_routes":
        if data_provider is None:
            return _transport_unavailable_error(correlation_message_id)
        try:
            search = haul_search._haul_search_from_payload(
                payload, data=data_provider()
            )
            haul_search._save_haul_search_defaults(search.query_params)
            result = haul_search._run_haul_search(search, peer_link=None)
        except haul_search._HaulSearchError as exc:
            return haul_search._haul_search_error_response(exc, correlation_message_id)
        return haul_search._haul_search_success_response(result, correlation_message_id)

    if message_type == "command.cancel_active_routine":
        if command_handler is None:
            return protocol_message(
                "response.error",
                {
                    "error_code": "active_operator_transport_unavailable",
                    "error_message": "Remote active-operator routine control is not available yet.",
                    "recommended_action": "Keep using embedded local mode for operator routine control until promotion lands.",
                    "retryable": False,
                },
                correlation_message_id=correlation_message_id,
            )
        stop_mode = normalize_routine_stop_mode(payload.get("mode"))
        try:
            command_handler.cancel_active_routine(stop_mode=stop_mode)
        except Exception as exc:
            logger.exception("cancel_active_routine failed")
            return protocol_message(
                "response.error",
                {
                    "error_code": "command_execution_failed",
                    "error_message": str(exc) or "Remote routine cancellation failed.",
                    "recommended_action": "Check the server activity log, then try again.",
                    "retryable": True,
                },
                correlation_message_id=correlation_message_id,
            )
        return protocol_message(
            "response.success",
            {
                "accepted": True,
                "message_text": (
                    "Routine stop-after-run requested."
                    if stop_mode == "after_run"
                    else "Routine cancellation requested."
                ),
            },
            correlation_message_id=correlation_message_id,
        )
    return protocol_message(
        "response.error",
        {
            "error_code": "unsupported_message_type",
            "error_message": f"Unsupported message type: {message_type}",
            "recommended_action": "Use a supported command or upgrade the client.",
            "retryable": False,
        },
        correlation_message_id=correlation_message_id,
    )


def _transport_unavailable_error(
    correlation_message_id: str | None,
) -> dict[str, object]:
    return protocol_message(
        "response.error",
        {
            "error_code": "active_operator_transport_unavailable",
            "error_message": "Remote active-operator command execution is not available yet.",
            "recommended_action": "Keep using embedded local mode for operator commands until promotion lands.",
            "retryable": False,
        },
        correlation_message_id=correlation_message_id,
    )


def _command_execution_failed_error(
    exc: Exception,
    correlation_message_id: str | None,
) -> dict[str, object]:
    return protocol_message(
        "response.error",
        {
            "error_code": "command_execution_failed",
            "error_message": str(exc) or "Remote command execution failed.",
            "recommended_action": "Check the command and server activity log, then try again.",
            "retryable": True,
        },
        correlation_message_id=correlation_message_id,
    )


def register(ctx: ServerContext) -> list[BaseRoute]:
    return [
        WebSocketRoute("/session", partial(session, ctx)),
    ]

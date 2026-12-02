from __future__ import annotations

import asyncio
import threading
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

from edcr.hub.protocol import LinkReply

if TYPE_CHECKING:
    from edcr.market_snapshot import FileImport


from starlette.requests import Request
from starlette.responses import JSONResponse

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
from edcr.control_room.server.auth import ObserverServerAuth
from edcr.control_room.server.broker import InMemoryObserverSessionBroker
from edcr.control_room.server.commands import (
    ObserverSessionCommandHandler,
)
from edcr.control_room.server.peer_recommendations import PeerRecommendations
from edcr.hub.nodes import HubSide, RequestHandler
from edcr.hub.peer import PeerLink, hub_unreachable_detail, with_hub_source
from edcr.hub.protocol import (
    REQUEST_CHEAPEST_MARKETS,
    REQUEST_EDDN_ROUTES,
    REQUEST_NEAREST_SERVICES,
    HubUnreachable,
)
from edcr.route_recommend_night import NightMode
from edcr.spansh_stations import (
    PostJson,
)
from edcr.trade_trip import (
    FactLookup,
)
from edcr.trip_time_fit import (
    TripTimeModels,
)


class NodeLoop:
    """One long-lived event loop for the work a hub page runs on this peer (session commands, actions, reads).

    A local page's handlers run on the server's loop, and a routine they start (a Textual thread worker)
    lives on that loop. A fresh `asyncio.run` per relayed command would instead wait, as it closes its
    loop, for that routine thread to end, holding the hub page's channel (and its stop) for the whole run.
    Started on first use, so a server no hub page drives never starts it.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._loop: asyncio.AbstractEventLoop | None = None

    def run(self, work: Awaitable[Any]) -> Any:
        """Run `work` on the loop and wait for its result; never call this on the loop itself."""
        return asyncio.run_coroutine_threadsafe(work, self._started()).result()

    def _started(self) -> asyncio.AbstractEventLoop:
        with self._lock:
            if self._loop is None:
                loop = asyncio.new_event_loop()
                threading.Thread(
                    target=loop.run_forever, name="node-loop", daemon=True
                ).start()
                self._loop = loop
            return self._loop


@dataclass(frozen=True)
class ServerContext:
    """Per-server dependencies and shared node execution state."""

    start_eddn: Callable[[], None]
    export_market_db: Callable[[bool], Path] | None
    import_market_db: Callable[[Path], FileImport] | None
    database_upload_limit: int
    data_provider: Callable[[], object]
    command_handler: ObserverSessionCommandHandler | None
    broker: InMemoryObserverSessionBroker
    auth: ObserverServerAuth
    web_default_access_token: str
    journal_dir: Path | None
    haul_runs_file: Path | None
    recent_markets_file: Path | None
    eddn_status: Callable[[], dict[str, Any]] | None
    market_database_file: Path | None
    journal_events_file: Path | None
    time_models: TripTimeModels
    config_file: Path | None
    ardent_lookup: FactLookup | None
    peer_link: PeerLink | None
    hub_side: HubSide | None
    peer_recommendations: PeerRecommendations | None
    night_mode: NightMode | None
    spansh_post: PostJson
    route_compare_navroute_wait_seconds: float
    route_compare_compare_retry_attempts: int
    node_loop: NodeLoop
    database_io_lock: asyncio.Lock
    eddn_enable_lock: asyncio.Lock
    node_reads: dict[str, Callable[[Mapping[str, str]], Awaitable[JSONResponse]]]
    node_actions: dict[str, Callable[[Any], Awaitable[JSONResponse]]]
    link_handlers: dict[str, RequestHandler]

    @property
    def own_node(self):
        return (
            self.hub_side.registry.local
            if self.hub_side is not None
            else self.peer_link.hello
            if self.peer_link is not None
            else None
        )

    def unauthorized_response(self) -> JSONResponse:
        return JSONResponse(
            {"detail": "authentication required"},
            status_code=401,
            headers={"WWW-Authenticate": "Bearer"},
        )

    def require_http_auth(self, request: Request) -> JSONResponse | None:
        if self.auth.is_http_request_authorized(request):
            return None
        return self.unauthorized_response()

    def viewed_ship(self, params: Mapping[str, str]) -> Any:
        """The ship a page prices trips or fits trip time for: on a hub the picked node's, as it last
        reported it (so an offline node keeps its last ship), else this server's own."""
        node_id = self.viewed_node(params)
        reported = (
            self.hub_side.registry.last_ship(node_id)
            if self.hub_side is not None and node_id is not None
            else None
        )
        if reported is None:
            return getattr(self.data_provider(), "ship", None)
        return SimpleNamespace(
            ship_id=reported.get("id"),
            ship_type=reported.get("type"),
            ship_name=reported.get("name"),
            cargo_capacity=reported.get("cargo_capacity"),
            laden_jump_range_ly=reported.get("laden_jump_range_ly"),
        )

    def own_ship_id(self) -> int | None:
        return _ship_id_value(
            getattr(getattr(self.data_provider(), "ship", None), "ship_id", None)
        )

    async def ask_hub(self, kind: str, body: Any) -> JSONResponse:
        assert self.peer_link is not None
        try:
            reply = await asyncio.to_thread(
                self.peer_link.request,
                kind,
                body,
                timeout_s=(
                    self.peer_link.search_timeout_s
                    if kind
                    in {
                        REQUEST_EDDN_ROUTES,
                        REQUEST_CHEAPEST_MARKETS,
                        REQUEST_NEAREST_SERVICES,
                    }
                    else self.peer_link.request_timeout_s
                ),
            )
        except HubUnreachable as exc:
            label = self.peer_link.hub_label
            return JSONResponse(
                {"detail": hub_unreachable_detail(label, exc), "hub": label},
                status_code=502,
            )
        return JSONResponse(
            with_hub_source(reply.body, self.peer_link.hub_label),
            status_code=reply.status,
        )

    def viewed_node(self, params: Mapping[str, str]) -> str | None:
        """The peer a hub page looks at, or None for this server's own game (always on a peer or standalone)."""
        node_id = (params.get("node") or "").strip()
        if (
            self.hub_side is None
            or not node_id
            or node_id == self.hub_side.registry.local.node_id
        ):
            return None
        return node_id


def _ship_id_value(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def link_reply_response(reply: LinkReply) -> JSONResponse:
    return JSONResponse(reply.body, status_code=reply.status)

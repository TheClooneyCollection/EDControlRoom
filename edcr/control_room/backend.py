from __future__ import annotations

from collections.abc import Callable
from typing import Any, Protocol, TypeAlias

from edcr.control_room.protocol import (
    ActivityLogAppendedEvent,
    ActivityLogEntry,
    AnnouncementEvent,
    ControlRoomEventSink,
    DataUpdatedEvent,
)
from edcr.control_room.routine_stop import RoutineStopMode
from edcr.routing.types import Route
from edcr.trade_route import TradeRoute

ControlRoomBackendEvent: TypeAlias = (
    ActivityLogAppendedEvent | AnnouncementEvent | DataUpdatedEvent
)
ControlRoomBackendEventHandler: TypeAlias = Callable[[ControlRoomBackendEvent], None]


class ControlRoomBackend(ControlRoomEventSink, Protocol):
    def subscribe_events(
        self,
        handler: ControlRoomBackendEventHandler,
    ) -> Callable[[], None]: ...

    def submit_input(self, raw: str) -> None: ...

    def interrupt_active_routine(
        self, *, stop_mode: RoutineStopMode = "toggle"
    ) -> None: ...

    def dispatch_command(self, raw: str, *, skip_delay: bool | None = None) -> None: ...

    def dispatch_destination(
        self,
        destination: str,
        galaxy_map_settle: float,
        *,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None: ...

    def dispatch_multi_leg_haul(
        self,
        *,
        source: str,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> bool: ...

    def dispatch_haul_loop(
        self,
        *,
        params: dict[str, str] | None = None,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None: ...

    def dispatch_travel(
        self,
        *,
        system: str,
        station: str | None = None,
        manual_landing: bool = False,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None: ...

    def dispatch_mission_route(
        self,
        *,
        stops: list[dict[str, object]],
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None: ...

    def dispatch_spansh_route(
        self,
        *,
        route: Route,
        station: str = "",
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None: ...

    def load_trade_route(
        self,
        route: TradeRoute,
        *,
        raw_command: str | None = None,
    ) -> None: ...


class LocalBackendHost(Protocol):
    _facade: Any
    _config: Any
    _protocol_external_event_sink: ControlRoomEventSink | None
    _haul_params: dict[str, str]
    dependencies: Any

    def _log(self, msg: str) -> None: ...
    def _dispatch_command(
        self, raw: str, *, skip_delay: bool | None = None
    ) -> None: ...
    def _dispatch_haul_loop(
        self,
        *,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None: ...
    def _dispatch_travel(
        self,
        *,
        system: str,
        station: str | None = None,
        manual_landing: bool = False,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None: ...
    def _dispatch_dest(
        self,
        destination: str,
        galaxy_map_settle: float,
        *,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None: ...


class LocalControlRoomBackend(ControlRoomEventSink):
    def __init__(self, host: LocalBackendHost) -> None:
        self._host = host
        self._event_handlers: list[ControlRoomBackendEventHandler] = []

    def subscribe_events(
        self,
        handler: ControlRoomBackendEventHandler,
    ) -> Callable[[], None]:
        self._event_handlers.append(handler)

        def unsubscribe() -> None:
            try:
                self._event_handlers.remove(handler)
            except ValueError:
                return

        return unsubscribe

    def submit_input(self, raw: str) -> None:
        self.dispatch_command(raw)

    def interrupt_active_routine(
        self, *, stop_mode: RoutineStopMode = "toggle"
    ) -> None:
        self._host.dependencies.execution.cancel_active_routine(stop_mode=stop_mode)

    def dispatch_command(self, raw: str, *, skip_delay: bool | None = None) -> None:
        self._host.dependencies.execution.submit_command(raw, skip_delay=skip_delay)

    def dispatch_destination(
        self,
        destination: str,
        galaxy_map_settle: float,
        *,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        self._host.dependencies.execution.dispatch_destination(
            destination,
            galaxy_map_settle,
            skip_delay=skip_delay,
            raw_command=raw_command,
        )

    def dispatch_multi_leg_haul(
        self,
        *,
        source: str,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> bool:
        return self._host.dependencies.execution.dispatch_multi_leg_haul(
            source=source,
            skip_delay=skip_delay,
            raw_command=raw_command,
        )

    def dispatch_haul_loop(
        self,
        *,
        params: dict[str, str] | None = None,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        self._host.dependencies.execution.dispatch_haul_loop(
            params=params,
            skip_delay=skip_delay,
            raw_command=raw_command,
        )

    def dispatch_travel(
        self,
        *,
        system: str,
        station: str | None = None,
        manual_landing: bool = False,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        self._host.dependencies.execution.dispatch_travel(
            system=system,
            station=station,
            manual_landing=manual_landing,
            skip_delay=skip_delay,
            raw_command=raw_command,
        )

    def dispatch_mission_route(
        self,
        *,
        stops: list[dict[str, object]],
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        self._host.dependencies.execution.dispatch_mission_route(
            stops=stops, skip_delay=skip_delay, raw_command=raw_command
        )

    def dispatch_spansh_route(
        self,
        *,
        route: Route,
        station: str = "",
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        self._host.dependencies.execution.dispatch_spansh_route(
            route=route,
            station=station,
            skip_delay=skip_delay,
            raw_command=raw_command,
        )

    def load_trade_route(
        self,
        route: TradeRoute,
        *,
        raw_command: str | None = None,
    ) -> None:
        self._host.dependencies.execution.load_trade_route(
            route,
            raw_command=raw_command,
        )

    def publish_activity_log(self, entry: ActivityLogEntry) -> None:
        event = ActivityLogAppendedEvent(entry=entry)
        self._emit(event)
        external_sink = self._host._protocol_external_event_sink
        if external_sink is not None:
            external_sink.publish_activity_log(entry)

    def publish_announcement(self, event: AnnouncementEvent) -> None:
        self._emit(event)
        external_sink = self._host._protocol_external_event_sink
        if external_sink is not None:
            external_sink.publish_announcement(event)

    def publish_data_refresh(self) -> None:
        external_sink = self._host._protocol_external_event_sink
        if external_sink is not None:
            external_sink.publish_data_refresh()

    def _emit(self, event: ControlRoomBackendEvent) -> None:
        for handler in list(self._event_handlers):
            handler(event)

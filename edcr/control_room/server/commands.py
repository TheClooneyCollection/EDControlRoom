from __future__ import annotations

from typing import Protocol

from edcr.control_room.routine_stop import RoutineStopMode
from edcr.routing.types import Route
from edcr.trade_route import TradeRoute, manual_landing_from_payload


class ObserverSessionCommandHandler(Protocol):
    def ack_input(self, version: object) -> dict[str, object]: ...

    def submit_input(
        self, raw_input: str, *, skip_delay: bool | None = None
    ) -> bool: ...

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

    def cancel_active_routine(
        self, *, stop_mode: RoutineStopMode = "toggle"
    ) -> None: ...


def trade_route_from_payload(payload: object) -> TradeRoute | None:
    if not isinstance(payload, dict):
        return None
    try:
        index_value = payload.get("index", 0)
        index = int(index_value)
    except (TypeError, ValueError):
        return None
    from_station = payload.get("from_station")
    from_system = payload.get("from_system")
    to_station = payload.get("to_station")
    to_system = payload.get("to_system")
    if not all(
        isinstance(value, str) and value.strip()
        for value in (from_station, from_system, to_station, to_system)
    ):
        return None
    url_links_value = payload.get("url_links", ())
    if isinstance(url_links_value, list):
        url_links = tuple(str(value) for value in url_links_value)
    elif isinstance(url_links_value, tuple):
        url_links = tuple(str(value) for value in url_links_value)
    else:
        url_links = ()
    return TradeRoute(
        index=index,
        from_station=from_station,
        from_system=from_system,
        to_station=to_station,
        to_system=to_system,
        source_buy_commodity=_optional_str(payload.get("source_buy_commodity")),
        target_buy_commodity=_optional_str(payload.get("target_buy_commodity")),
        from_station_distance=_optional_str(payload.get("from_station_distance")),
        to_station_distance=_optional_str(payload.get("to_station_distance")),
        distance_from_system=_optional_str(payload.get("distance_from_system")),
        route_distance=_optional_str(payload.get("route_distance")),
        profit_per_unit=_optional_str(payload.get("profit_per_unit")),
        profit_per_trip=_optional_str(payload.get("profit_per_trip")),
        profit_per_hour=_optional_str(payload.get("profit_per_hour")),
        from_supply=_optional_str(payload.get("from_supply")),
        from_demand=_optional_str(payload.get("from_demand")),
        to_supply=_optional_str(payload.get("to_supply")),
        to_demand=_optional_str(payload.get("to_demand")),
        from_buy_price=_optional_str(payload.get("from_buy_price")),
        to_sell_price=_optional_str(payload.get("to_sell_price")),
        to_buy_price=_optional_str(payload.get("to_buy_price")),
        from_sell_price=_optional_str(payload.get("from_sell_price")),
        updated=_optional_str(payload.get("updated")),
        from_manual_landing=manual_landing_from_payload(payload, "from"),
        to_manual_landing=manual_landing_from_payload(payload, "to"),
        raw_text=str(payload.get("raw_text", "")),
        url_links=url_links,
    )


def _optional_str(value: object) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        value = str(value)
    return value or None

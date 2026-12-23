from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from edcr.haul_search_config import (
    DEFAULT_HAUL_SEARCH_DEFAULTS_PATH,
    load_haul_search_config,
)

DEFAULT_TRADE_ROUTE_SEARCH_PARAMS: dict[str, str] = load_haul_search_config(
    DEFAULT_HAUL_SEARCH_DEFAULTS_PATH
)

_SURFACE_STATIONS_ALIASES = {
    "no": "no",
    "n": "no",
    "yes": "yes_with_odyssey",
    "y": "yes_with_odyssey",
    "yes_with_odyssey": "yes_with_odyssey",
    "with_odyssey": "yes_with_odyssey",
    "odyssey": "yes_with_odyssey",
    "yes_exclude_odyssey": "yes_exclude_odyssey",
    "exclude_odyssey": "yes_exclude_odyssey",
    "without_odyssey": "yes_exclude_odyssey",
}


def parse_surface_stations(value: str, *, default: str) -> str | None:
    """Surface station choice (`no`, `yes_with_odyssey`, `yes_exclude_odyssey`), or None if unknown."""
    raw = value.strip().lower().replace(" ", "_").replace("-", "_")
    if not raw:
        return default
    return _SURFACE_STATIONS_ALIASES.get(raw)


@dataclass(frozen=True)
class TradeRoute:
    index: int
    from_station: str
    from_system: str
    to_station: str
    to_system: str
    source_buy_commodity: str | None = None
    target_buy_commodity: str | None = None
    from_station_distance: str | None = None
    to_station_distance: str | None = None
    distance_from_system: str | None = None
    route_distance: str | None = None
    profit_per_unit: str | None = None
    profit_per_trip: str | None = None
    profit_per_hour: str | None = None
    from_supply: str | None = None
    from_demand: str | None = None
    to_supply: str | None = None
    to_demand: str | None = None
    # Outbound buys at `from` and sells at `to`; the return leg buys at `to` and sells at `from`.
    from_buy_price: str | None = None
    to_sell_price: str | None = None
    to_buy_price: str | None = None
    from_sell_price: str | None = None
    updated: str | None = None
    from_manual_landing: bool = False
    to_manual_landing: bool = False
    raw_text: str = ""
    url_links: tuple[str, ...] = ()


def route_flag_from_payload(value: object) -> bool:
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() in {"1", "true", "yes", "y", "on"}


def manual_landing_from_payload(payload: Mapping[str, object], side: str) -> bool:
    """The `from` or `to` manual landing flag; `<side>_on_land` is its old name in saved routes."""
    return route_flag_from_payload(
        payload.get(f"{side}_manual_landing", payload.get(f"{side}_on_land"))
    )


@dataclass(frozen=True)
class TradeRouteSearchResult:
    system_name: str
    searched_at: str
    routes: tuple[TradeRoute, ...]


def trade_route_search_defaults() -> dict[str, str]:
    return dict(DEFAULT_TRADE_ROUTE_SEARCH_PARAMS)

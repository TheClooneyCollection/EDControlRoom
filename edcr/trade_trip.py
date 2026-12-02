"""Trip time and measured profit per hour for a Best deal station pair.

The estimate uses the same time model and jump count as `/routes`, so both pages agree.
Each station needs its system coordinates, distance from the star and station type; these
come from the market store (EDDN, our journal and Market.json), then Ardent for what is still missing.
Nothing is guessed: a missing input leaves the trip time unknown and names what is missing.
"""

from __future__ import annotations

import math
import re
import sqlite3
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any

from edcr.eddn.routes import SURFACE_TYPES, TimeModel, jump_count, round_trip_s
from edcr.recent_markets import MarketSnapshot

Coords = tuple[float, float, float]
_LS_DISTANCE = re.compile(r"(\d+(?:\.\d+)?)\s*ls", re.IGNORECASE)


@dataclass(frozen=True)
class PartialFacts:
    coords: Coords | None = None
    dist_ls: float | None = None
    station_type: str | None = None


@dataclass(frozen=True)
class StationFacts:
    station: str
    system: str
    coords: Coords | None
    coords_source: str | None
    dist_ls: float | None
    dist_ls_source: str | None
    station_type: str | None
    station_type_source: str | None


# Looks up what one source knows about a station: (market id, station name, system name).
FactLookup = Callable[[int, str, str], PartialFacts]


@dataclass(frozen=True)
class TripEstimate:
    laden_jump_range_ly: float
    distance_ly: float | None
    jumps: int | None
    trip_s: float | None
    missing: tuple[str, ...]


@dataclass(frozen=True)
class MeasuredRoute:
    runs: int
    profit: int
    duration_s: float
    profit_per_hour: int
    # Average loop time, in seconds.
    loop_s: int
    # Runs recorded before ship tracking: their ship is unknown.
    unknown_ship_runs: int
    # The laden range recorded on the newest run with ship data, so a ship that now jumps further shows.
    laden_jump_range_ly: float | None


def gather_facts(
    market_id: int, station: str, system: str, sources: Sequence[tuple[str, FactLookup]]
) -> StationFacts:
    """Fill each input from the first source that has it; later sources are asked only while one is missing."""
    found: dict[str, tuple[object, str]] = {}
    for name, lookup in sources:
        if len(found) == 3:
            break
        facts = lookup(market_id, station, system)
        for field in ("coords", "dist_ls", "station_type"):
            value = getattr(facts, field)
            if field not in found and value is not None and value != "":
                found[field] = (value, name)

    def pick(field: str) -> tuple[object, str | None]:
        return found.get(field, (None, None))

    coords, coords_source = pick("coords")
    dist_ls, dist_source = pick("dist_ls")
    station_type, type_source = pick("station_type")
    return StationFacts(
        station=station,
        system=system,
        coords=coords,
        coords_source=coords_source,  # type: ignore[arg-type]
        dist_ls=dist_ls,
        dist_ls_source=dist_source,  # type: ignore[arg-type]
        station_type=station_type,
        station_type_source=type_source,  # type: ignore[arg-type]
    )


def estimate_trip(
    x: StationFacts,
    y: StationFacts,
    *,
    laden_jump_range_ly: float,
    time_model: TimeModel,
) -> TripEstimate:
    """Round trip X -> Y -> X; `trip_s` is None while any input is missing."""
    same_system = x.system.casefold() == y.system.casefold()
    missing: list[str] = []
    for facts in (x, y) if not same_system else ():
        if facts.coords is None:
            missing.append(f"{facts.system} coordinates")
    for facts in (x, y):
        if facts.dist_ls is None:
            missing.append(f"{facts.station} distance from star")
        if not facts.station_type:
            missing.append(f"{facts.station} station type")
    distance: float | None = 0.0 if same_system else None
    if x.coords is not None and y.coords is not None and not same_system:
        distance = math.dist(x.coords, y.coords)
    jumps = (
        jump_count(x.system, y.system, distance, laden_jump_range_ly)
        if distance is not None
        else None
    )
    trip_s = None
    if not missing and jumps is not None:
        trip_s = round_trip_s(
            time_model,
            jumps,
            a_dist_ls=x.dist_ls,
            a_surface=x.station_type in SURFACE_TYPES,
            b_dist_ls=y.dist_ls,
            b_surface=y.station_type in SURFACE_TYPES,
        )
    return TripEstimate(
        laden_jump_range_ly=laden_jump_range_ly,
        distance_ly=round(distance, 2) if distance is not None else None,
        jumps=jumps,
        trip_s=round(trip_s) if trip_s is not None else None,
        missing=tuple(missing),
    )


def with_inara_dist_ls(facts: StationFacts, inara_distance: object) -> StationFacts:
    """Inara's own distance from the star (such as "1,234 Ls"), only where no other source had one."""
    if facts.dist_ls is not None or not isinstance(inara_distance, str):
        return facts
    match = _LS_DISTANCE.fullmatch(inara_distance.strip().replace(",", ""))
    if match is None:
        return facts
    return replace(facts, dist_ls=float(match.group(1)), dist_ls_source="inara")


def route_profit_per_hour(
    profit_per_trip: int | None, trip_s: float | None
) -> int | None:
    """Profit per hour from one round trip's profit and its estimated time; None while either is unknown."""
    if profit_per_trip is None or not trip_s:
        return None
    return round(profit_per_trip * 3600 / trip_s)


@dataclass(frozen=True)
class StationName:
    """A station by name, as a peer names Best deal's pair when it asks the hub for measured runs."""

    station: str
    system: str


def measured_route(
    rows: Iterable[dict[str, Any]],
    x: MarketSnapshot | StationName,
    y: MarketSnapshot | StationName,
    *,
    ship_id: int | None,
    since: datetime | None,
    until: datetime,
) -> MeasuredRoute | None:
    """Completed haul runs between the two stations, either direction, in the window, for one ship.

    Runs recorded before ship tracking count too and are reported as `unknown_ship_runs`.
    With no current ship id every run counts. None without any timed run.
    """
    pair = {x.station.casefold(), y.station.casefold()}
    if len(pair) != 2:
        return None
    systems = {
        x.station.casefold(): x.system.casefold(),
        y.station.casefold(): y.system.casefold(),
    }

    def on_pair(row: dict[str, Any]) -> bool:
        route = row.get("route") or {}
        ends = [
            (str(route.get(f"station_{i}") or ""), route.get(f"system_{i}"))
            for i in (1, 2)
        ]
        if {station.casefold() for station, _ in ends} != pair:
            return False
        # A recorded system must match too, so two same-named stations in different systems stay apart.
        return not any(
            system and str(system).casefold() != systems[station.casefold()]
            for station, system in ends
        )

    def flown_by(row: dict[str, Any]) -> bool:
        recorded = _ship_id(row)
        return ship_id is None or recorded is None or recorded == ship_id

    kept = [
        row
        for row in rows
        if row.get("status") == "completed"
        and _ended_within(row, since, until)
        and on_pair(row)
        and flown_by(row)
    ]
    profit = sum(
        int(row.get("revenue") or 0) - int(row.get("cost") or 0) for row in kept
    )
    duration = sum(float(row.get("duration_s") or 0) for row in kept)
    if not kept or duration <= 0:
        return None
    unknown = sum(1 for row in kept if _ship_id(row) is None)
    latest = max(
        (row for row in kept if _ship_id(row) is not None),
        key=lambda row: row["ended_at"],
        default=None,
    )
    laden = latest["ship"].get("laden_jump_range_ly") if latest is not None else None
    return MeasuredRoute(
        runs=len(kept),
        profit=profit,
        duration_s=duration,
        profit_per_hour=round(profit * 3600 / duration),
        loop_s=round(duration / len(kept)),
        unknown_ship_runs=unknown,
        laden_jump_range_ly=laden if isinstance(laden, (int, float)) else None,
    )


def _ship_id(row: dict[str, Any]) -> int | None:
    ship = row.get("ship")
    ship_id = ship.get("id") if isinstance(ship, dict) else None
    return (
        ship_id if isinstance(ship_id, int) and not isinstance(ship_id, bool) else None
    )


def _ended_within(row: dict[str, Any], since: datetime | None, until: datetime) -> bool:
    """The window test `haul_history.summarize` applies: ended_at, both ends inclusive."""
    try:
        ended = datetime.fromisoformat(str(row["ended_at"]).replace("Z", "+00:00"))
        return (
            ended.utcoffset() is not None
            and (since is None or ended >= since)
            and ended <= until
        )
    except (KeyError, ValueError):
        return False


def store_lookup(db: sqlite3.Connection) -> FactLookup:
    """The market store's station row (by market id, else by station and system name, as for an Inara
    route, which has no market id) and system coordinates (by address, else name).

    An unreadable store (such as one mid-migration) knows nothing, so the next source answers.
    """

    def lookup(market_id: int, station: str, system: str) -> PartialFacts:
        try:
            row = query(market_id, station, system)
        except sqlite3.Error:
            return PartialFacts()
        station_type, dist_ls, x, y, z = row
        return PartialFacts(
            coords=(x, y, z) if x is not None else None,
            dist_ls=dist_ls,
            station_type=station_type or None,
        )

    def query(market_id: int, station: str, system: str) -> tuple:
        return db.execute(
            "SELECT st.type, st.dist_ls, COALESCE(sa.x, sn.x), COALESCE(sa.y, sn.y), COALESCE(sa.z, sn.z)"
            " FROM (SELECT ? AS market_id, ? AS station, ? AS system_name) q"
            " LEFT JOIN station st ON st.market_id = COALESCE("
            "   (SELECT market_id FROM station WHERE market_id = q.market_id),"
            "   (SELECT market_id FROM station WHERE name = q.station COLLATE NOCASE"
            "     AND system_name = q.system_name COLLATE NOCASE ORDER BY updated_at DESC LIMIT 1))"
            " LEFT JOIN system sa ON sa.address = st.system_address"
            " LEFT JOIN system sn ON sn.name = q.system_name COLLATE NOCASE"
            " ORDER BY sn.updated_at DESC LIMIT 1",
            (market_id, station, system),
        ).fetchone()

    return lookup

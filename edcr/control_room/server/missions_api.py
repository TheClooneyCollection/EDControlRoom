from __future__ import annotations

import asyncio
import json
import logging
import math
import sqlite3
from collections.abc import Mapping
from functools import partial
from pathlib import Path
from typing import Any, TypedDict

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import BaseRoute, Route

from edcr.control_room.server import markets_api
from edcr.control_room.server.context import ServerContext, link_reply_response
from edcr.destination_distances import DestinationKind, cached_destination_distances
from edcr.hub.protocol import (
    REQUEST_TRANSPORT_MISSIONS,
    LinkReply,
)
from edcr.neutron_stars import cached_neutron_systems
from edcr.recent_markets import market_items
from edcr.ship_range import loadout_jump_range_for_cargo
from edcr.ship_types import ship_pad_size
from edcr.sourcing_markets import station_markets
from edcr.system_coordinates import cached_system_coordinates
from edcr.transport_missions import read_transport_missions

logger = logging.getLogger(__name__)


class MissionRouteEstimate(TypedDict):
    origin: str | None
    origin_station: str | None
    coordinates: dict[str, dict[str, float]]
    station_distances_ls: dict[str, float]
    neutron_systems: list[str]


def _named_station_markets(
    ctx: ServerContext, missions: list[dict[str, Any]], estimate: Mapping[str, Any]
) -> dict[str, Any]:
    markets = station_markets(ctx.market_database_file, missions, estimate)
    names = {
        item.commodity: item.name
        for snapshot in markets_api.read_recent_markets(ctx)
        for item in market_items(snapshot)
    }
    for market in markets.values():
        for commodity, price in market["prices"].items():
            price["name"] = names.get(commodity, commodity.title())
    return markets


def answer_transport_missions(ctx: ServerContext, body: Any) -> LinkReply:
    """Mission history from the stored journal events."""
    if not isinstance(body, dict):
        return LinkReply(400, {"detail": "body must be an object"})
    node_id = body.get("node_id")
    if node_id is not None and (not isinstance(node_id, str) or not node_id.strip()):
        return LinkReply(400, {"detail": "node_id must be a nonempty string"})
    if "market_station" in body:
        system, station = body.get("market_system"), body["market_station"]
        if not all(
            isinstance(value, str) and 0 < len(value) <= 200
            for value in (system, station)
        ):
            return LinkReply(400, {"detail": "Expected a system and station name"})
        try:
            return LinkReply(
                200,
                {
                    "markets": _named_station_markets(
                        ctx,
                        [],
                        {"origin": system, "origin_station": station},
                    )
                },
            )
        except sqlite3.Error as exc:
            return LinkReply(503, {"detail": f"Cannot read market prices: {exc}"})
    cargo_tonnes = body.get("cargo_tonnes")
    if cargo_tonnes is not None and (
        isinstance(cargo_tonnes, bool)
        or not isinstance(cargo_tonnes, (int, float))
        or not math.isfinite(cargo_tonnes)
        or cargo_tonnes < 0
    ):
        return LinkReply(400, {"detail": "cargo_tonnes must be a nonnegative number"})
    if ctx.journal_events_file is None or not ctx.journal_events_file.exists():
        return LinkReply(200, {"missions": []})
    try:
        db = sqlite3.connect(
            Path(ctx.journal_events_file).resolve().as_uri() + "?mode=ro", uri=True
        )
    except sqlite3.Error as exc:
        return LinkReply(503, {"detail": f"Cannot read the journal events: {exc}"})
    try:
        missions = read_transport_missions(db, node_id)
        ship = _mission_ship_estimate(db, node_id, cargo_tonnes=cargo_tonnes)
        route_estimate = _route_estimate(
            db, ctx.market_database_file, node_id, missions
        )
        if body.get("resolve_coordinates") is True:
            names = {
                str(mission.get("destination_system") or "").strip()
                for mission in missions
                if str(mission.get("status") or "").startswith("Active")
            }
            names.update(
                str(m["issuer_system"])
                for m in missions
                if m.get("issuer_system")
                and m.get("mission_type") == "Sourcing"
                and str(m.get("status")).startswith("Active")
            )
            names.add(str(route_estimate.get("origin") or ""))
            route_estimate["neutron_systems"] = cached_neutron_systems(sorted(names))
            points = route_estimate["coordinates"]
            missing = sorted(
                name for name in names if name and name.casefold() not in points
            )
            points.update(cached_system_coordinates(missing))
            distances = route_estimate["station_distances_ls"]
            destinations: list[tuple[str, str, DestinationKind]] = []
            for mission in missions:
                if not str(mission.get("status") or "").startswith("Active"):
                    continue
                system = str(mission.get("destination_system") or "").strip()
                station = str(
                    mission.get("destination_station")
                    or mission.get("destination_settlement")
                    or ""
                ).strip()
                destination = (
                    station or str(mission.get("destination_body") or "").strip()
                )
                key = f"{system.casefold()}\u0000{destination.casefold()}"
                if system and destination and key not in distances:
                    destinations.append(
                        (system, destination, "stations" if station else "bodies")
                    )
            distances.update(cached_destination_distances(destinations))
        return LinkReply(
            200,
            {
                "missions": missions,
                "ship_estimate": ship,
                "markets": _named_station_markets(ctx, missions, route_estimate)
                if body.get("sourcing")
                else {},
                "route_estimate": route_estimate,
            },
        )
    except sqlite3.Error as exc:
        return LinkReply(503, {"detail": f"Cannot read the journal events: {exc}"})
    finally:
        db.close()


def _mission_ship_estimate(
    db: sqlite3.Connection,
    node_id: str | None,
    *,
    cargo_tonnes: float | None = None,
) -> dict[str, object] | None:
    if not node_id:
        return None
    row = db.execute(
        "SELECT body FROM journal_event WHERE node_id=? AND event='Loadout' ORDER BY timestamp DESC, file DESC, line DESC LIMIT 1",
        (node_id,),
    ).fetchone()
    try:
        loadout = json.loads(row[0]) if row else None
    except (TypeError, ValueError):
        loadout = None
    cargo_row = db.execute(
        "SELECT timestamp, file, line, body FROM journal_event WHERE node_id=? AND event='Cargo' ORDER BY timestamp DESC, file DESC, line DESC LIMIT 1",
        (node_id,),
    ).fetchone()
    cargo_mass = None
    if cargo_row:
        try:
            cargo_event = json.loads(cargo_row[3])
        except (TypeError, ValueError):
            cargo_event = {}
        inventory = cargo_event.get("Inventory")
        if isinstance(inventory, list):
            cargo_mass = sum(
                float(item["Count"])
                for item in inventory
                if isinstance(item, dict)
                and isinstance(item.get("Count"), (int, float))
                and not isinstance(item.get("Count"), bool)
                and item["Count"] > 0
            )
        elif isinstance(cargo_event.get("Count"), (int, float)) and not isinstance(
            cargo_event.get("Count"), bool
        ):
            cargo_mass = max(0.0, float(cargo_event["Count"]))
        # Market trades after the last Cargo snapshot update the aggregate mass
        # incrementally; fold those journal deltas into the baseline.
        trades = db.execute(
            "SELECT timestamp, file, line, event, body FROM journal_event WHERE node_id=? AND event IN ('MarketBuy','MarketSell') AND timestamp>=? ORDER BY timestamp, file, line",
            (node_id, cargo_row[0]),
        ).fetchall()
        baseline_key = (cargo_row[0], cargo_row[1], cargo_row[2])
        for timestamp, source_file, line_number, event_name, body in trades:
            if (timestamp, source_file, line_number) <= baseline_key:
                continue
            try:
                count = json.loads(body).get("Count")
            except (TypeError, ValueError):
                continue
            if (
                cargo_mass is not None
                and isinstance(count, (int, float))
                and not isinstance(count, bool)
            ):
                delta = max(0.0, float(count))
                cargo_mass = max(
                    0.0, cargo_mass + (delta if event_name == "MarketBuy" else -delta)
                )
    if not isinstance(loadout, dict):
        return None
    manifest_mass = cargo_tonnes is not None
    if manifest_mass:
        cargo_mass = float(cargo_tonnes)
    estimate = loadout_jump_range_for_cargo(loadout, cargo_tonnes=cargo_mass)
    return {
        "required_pad": ship_pad_size(str(loadout.get("Ship") or "")),
        "cargo_tonnes": cargo_mass,
        "cargo_mass_source": "live Cargo.json manifest"
        if manifest_mass
        else "latest Cargo journal manifest"
        if cargo_mass is not None
        else None,
        "laden_jump_range_ly": estimate,
        "range_basis": "current cargo mass, full main fuel tank"
        if cargo_mass is not None
        else "full cargo hold, full main fuel tank",
    }


def _route_estimate(
    journal_db: sqlite3.Connection,
    market_path: Any,
    node_id: str | None,
    missions: list[dict[str, Any]],
) -> MissionRouteEstimate:
    """Return locally cached coordinates and star-relative station distances."""
    system_names = {
        str(mission.get("destination_system") or "").strip()
        for mission in missions
        if str(mission.get("status") or "").startswith("Active")
    }
    system_names.update(
        str(m["issuer_system"])
        for m in missions
        if m.get("issuer_system")
        and m.get("mission_type") == "Sourcing"
        and str(m.get("status")).startswith("Active")
    )
    origin = ""
    origin_station = ""
    if node_id:
        row = journal_db.execute(
            "SELECT body FROM journal_event WHERE node_id=? AND event IN ('Location','Docked','FSDJump','CarrierJump') ORDER BY timestamp DESC, file DESC, line DESC LIMIT 1",
            (node_id,),
        ).fetchone()
        if row:
            try:
                location = json.loads(row[0])
                origin = str(location.get("StarSystem") or "").strip()
                origin_station = str(location.get("StationName") or "").strip()
            except (TypeError, ValueError):
                origin = ""
    if origin:
        system_names.add(origin)
    points: dict[str, dict[str, float]] = {}
    station_distances: dict[str, float] = {}
    if market_path is not None and Path(market_path).exists():
        try:
            # This connection issues SELECTs only. A direct path works for Windows
            # paths that the SQLite `file:` URI parser fails to open in some builds.
            coords_db = sqlite3.connect(market_path)
            for system in system_names:
                row = coords_db.execute(
                    "SELECT x,y,z FROM system WHERE name=? COLLATE NOCASE ORDER BY updated_at DESC LIMIT 1",
                    (system,),
                ).fetchone()
                if row and all(isinstance(value, (int, float)) for value in row):
                    points[system.casefold()] = {
                        "x": float(row[0]),
                        "y": float(row[1]),
                        "z": float(row[2]),
                    }
            station_pairs = {
                (
                    str(mission.get("destination_system") or "").strip(),
                    str(
                        mission.get("destination_station")
                        or mission.get("destination_settlement")
                        or ""
                    ).strip(),
                )
                for mission in missions
                if str(mission.get("status") or "").startswith("Active")
                and mission.get("destination_system")
                and (
                    mission.get("destination_station")
                    or mission.get("destination_settlement")
                )
            }
            if origin and origin_station:
                station_pairs.add((origin, origin_station))
            for system, station in station_pairs:
                row = coords_db.execute(
                    "SELECT dist_ls FROM station WHERE system_name=? COLLATE NOCASE AND name=? COLLATE NOCASE ORDER BY updated_at DESC LIMIT 1",
                    (system, station),
                ).fetchone()
                if (
                    row
                    and isinstance(row[0], (int, float))
                    and math.isfinite(row[0])
                    and row[0] >= 0
                ):
                    station_distances[
                        f"{system.casefold()}\u0000{station.casefold()}"
                    ] = float(row[0])
            coords_db.close()
        except sqlite3.Error:
            try:
                coords_db.close()
            except (UnboundLocalError, sqlite3.Error):
                pass
    return {
        "origin": origin or None,
        "origin_station": origin_station or None,
        "coordinates": points,
        "station_distances_ls": station_distances,
        "neutron_systems": [],
    }


async def transport_missions_endpoint(
    ctx: ServerContext, request: Request
) -> JSONResponse:
    auth_failure = ctx.require_http_auth(request)
    if auth_failure is not None:
        return auth_failure
    if "market_station" in request.query_params:
        target = {
            key: request.query_params.get(key, "")
            for key in ("market_system", "market_station")
        }
        if ctx.peer_link is not None:
            return await ctx.ask_hub(REQUEST_TRANSPORT_MISSIONS, target)
        return link_reply_response(
            await asyncio.to_thread(answer_transport_missions, ctx, target)
        )
    cargo_tonnes: float | None = None
    cargo_tonnes_raw = request.query_params.get("cargo_tonnes")
    if cargo_tonnes_raw is not None:
        try:
            cargo_tonnes = float(cargo_tonnes_raw)
        except ValueError:
            return JSONResponse(
                {"detail": "cargo_tonnes must be a nonnegative number"},
                status_code=400,
            )
        if not math.isfinite(cargo_tonnes) or cargo_tonnes < 0:
            return JSONResponse(
                {"detail": "cargo_tonnes must be a nonnegative number"},
                status_code=400,
            )
    node_id = (
        ctx.own_node.node_id if ctx.own_node is not None else ctx.local_journal_node_id
    )
    resolve_coordinates = request.query_params.get("resolve_coordinates") == "1"
    if ctx.peer_link is not None:
        body: dict[str, Any] = {"node_id": node_id}
        if request.query_params.get("sourcing") == "1":
            body["sourcing"] = True
        if resolve_coordinates:
            body["resolve_coordinates"] = True
        if cargo_tonnes is not None:
            body["cargo_tonnes"] = cargo_tonnes
        return await ctx.ask_hub(REQUEST_TRANSPORT_MISSIONS, body)
    if ctx.hub_side is not None:
        node_id = (request.query_params.get("node") or "").strip() or node_id
    return link_reply_response(
        await asyncio.to_thread(
            partial(
                answer_transport_missions,
                ctx,
            ),
            {
                "node_id": node_id,
                "cargo_tonnes": cargo_tonnes,
                "resolve_coordinates": resolve_coordinates,
                "sourcing": request.query_params.get("sourcing") == "1",
            },
        )
    )


def register(ctx: ServerContext) -> list[BaseRoute]:
    return [
        Route("/api/transport-missions", partial(transport_missions_endpoint, ctx)),
    ]

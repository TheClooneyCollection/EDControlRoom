"""Where the commander's fleet carriers are, from the journal event store the hub (or standalone) owns.

`CarrierStats` names a carrier we own. `CarrierLocation` (at login and after each jump) says where it
is; `CarrierJumpRequest` names the body and a jump still to come, `CarrierJumpCancelled` drops it.
`CarrierJump` is left out: on foot or flying it carries no `CarrierID`, and `CarrierLocation` follows it.
"""

from __future__ import annotations

import json
import math
import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any

JUMP_RANGE_LY = 500.0
Coords = tuple[float, float, float]

_EVENTS = (
    "CarrierStats",
    "CarrierBuy",
    "CarrierLocation",
    "CarrierJumpRequest",
    "CarrierJumpCancelled",
    "CarrierDockingPermission",
)


@dataclass(frozen=True)
class PendingJump:
    system: str
    body: str | None
    departs_at: float | None


@dataclass(frozen=True)
class CarrierFuel:
    fuel_level: int
    jump_range_curr: float | None
    jump_range_max: float | None
    used_space: int | None
    read_at: float
    moved_since: bool


@dataclass(frozen=True)
class CarrierPosition:
    carrier_id: int
    carrier_type: str
    callsign: str | None
    name: str | None
    # "all", "squadronfriends", "friends", "squadron" or "none", as the journal writes it.
    docking_access: str | None
    system: str | None
    body: str | None
    # When the journal last said where it is.
    located_at: float | None
    # A jump asked for after that and not cancelled; once `departs_at` has passed it has most likely
    # happened without a journal seeing it arrive.
    pending_jump: PendingJump | None
    fuel: CarrierFuel | None = None


def _timestamp(text: Any) -> float | None:
    if not isinstance(text, str):
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def carrier_positions(
    events: Iterable[tuple[float, dict[str, Any]]],
) -> list[CarrierPosition]:
    """Each carrier we own (it has `CarrierStats` or `CarrierBuy`), from events in time order."""
    carriers: dict[int, dict[str, Any]] = {}
    owned: set[int] = set()
    for stamp, event in events:
        carrier_id = event.get("CarrierID")
        if not isinstance(carrier_id, int):
            continue
        state = carriers.setdefault(
            carrier_id,
            {
                "carrier_type": "FleetCarrier",
                "callsign": None,
                "name": None,
                "docking_access": None,
                "system": None,
                "system_address": None,
                "body_id": None,
                "body": None,
                "located_at": None,
                "pending": None,
                "bodies": {},
                "fuel": None,
            },
        )
        if isinstance(event.get("CarrierType"), str):
            state["carrier_type"] = event["CarrierType"]
        name = event.get("event")
        if name in {"CarrierStats", "CarrierBuy"}:
            owned.add(carrier_id)
            state["callsign"] = event.get("Callsign") or state["callsign"]
            state["name"] = event.get("Name") or state["name"]
        if name in {"CarrierStats", "CarrierDockingPermission"}:
            state["docking_access"] = (
                event.get("DockingAccess") or state["docking_access"]
            )
        if name == "CarrierStats" and isinstance(event.get("FuelLevel"), int):
            space = event.get("SpaceUsage")
            total = space.get("TotalCapacity") if isinstance(space, dict) else None
            free = space.get("FreeSpace") if isinstance(space, dict) else None
            state["fuel"] = CarrierFuel(
                fuel_level=event["FuelLevel"],
                jump_range_curr=_number(event.get("JumpRangeCurr")),
                jump_range_max=_number(event.get("JumpRangeMax")),
                used_space=total - free
                if isinstance(total, int) and isinstance(free, int)
                else None,
                read_at=stamp,
                moved_since=False,
            )
        if name == "CarrierJumpRequest":
            state["bodies"][(event.get("SystemAddress"), event.get("BodyID"))] = (
                event.get("Body")
            )
            state["pending"] = PendingJump(
                system=str(event.get("SystemName") or ""),
                body=event.get("Body"),
                departs_at=_timestamp(event.get("DepartureTime")),
            )
        elif name == "CarrierJumpCancelled":
            state["pending"] = None
        elif name == "CarrierLocation":
            fuel = state["fuel"]
            old_system, new_system = state["system"], event.get("StarSystem")
            if (
                fuel is not None
                and stamp > fuel.read_at
                and old_system
                and new_system
                and old_system.casefold() != new_system.casefold()
            ):
                state["fuel"] = replace(fuel, moved_since=True)
            state.update(
                system=event.get("StarSystem"),
                system_address=event.get("SystemAddress"),
                body_id=event.get("BodyID"),
                located_at=stamp,
            )
            # Arrived (or never left): a request to this spot is done.
            pending = state["pending"]
            if pending is not None and pending.system == state["system"]:
                state["pending"] = None
    positions = []
    for carrier_id in sorted(owned):
        state = carriers[carrier_id]
        positions.append(
            CarrierPosition(
                carrier_id=carrier_id,
                carrier_type=state["carrier_type"],
                callsign=state["callsign"],
                name=state["name"],
                docking_access=state["docking_access"],
                system=state["system"],
                body=state["bodies"].get((state["system_address"], state["body_id"])),
                located_at=state["located_at"],
                pending_jump=state["pending"],
                fuel=state["fuel"],
            )
        )
    return positions


def read_carrier_positions(db: sqlite3.Connection) -> list[CarrierPosition]:
    """Every node's carrier events, oldest first; one commander can play on several nodes."""
    marks = ",".join("?" * len(_EVENTS))
    rows = db.execute(
        f"SELECT timestamp, body FROM journal_event WHERE event IN ({marks}) ORDER BY timestamp, file, line",
        _EVENTS,
    ).fetchall()
    events = []
    for stamp, body in rows:
        try:
            event = json.loads(body)
        except ValueError:
            continue
        if isinstance(event, dict):
            events.append((float(stamp), event))
    return carrier_positions(events)


def _number(value: Any) -> float | None:
    return (
        float(value)
        if isinstance(value, (int, float)) and math.isfinite(value)
        else None
    )


def estimate_tritium(distance_ly: float, mass_t: int) -> int:
    """Community formula, rounded up; mass is used space plus depot fuel."""
    return math.ceil(5 + distance_ly * (25000 + mass_t) / 200000)


@dataclass(frozen=True)
class JumpTarget:
    label: str
    system: str
    distance_ly: float | None
    tritium: int | None
    warnings: tuple[str, ...]
    reason: str | None


def jump_target(
    label: str,
    system: str,
    *,
    carrier: CarrierPosition,
    carrier_coords: Coords | None,
    target_coords: Coords | None,
) -> JumpTarget:
    if not carrier.system:
        return JumpTarget(label, system, None, None, (), "Carrier position unknown")
    if carrier.system.casefold() == system.casefold():
        return JumpTarget(label, system, 0, None, (), None)
    if carrier_coords is None or target_coords is None:
        missing = carrier.system if carrier_coords is None else system
        return JumpTarget(
            label, system, None, None, (), f"No coordinates for {missing}"
        )
    distance = math.dist(carrier_coords, target_coords)
    warnings = ["Over 500 Ly"] if distance > JUMP_RANGE_LY else []
    fuel = carrier.fuel
    if fuel is None:
        return JumpTarget(
            label,
            system,
            distance,
            None,
            tuple(warnings),
            "No CarrierStats yet: open carrier management once",
        )
    if fuel.used_space is None:
        return JumpTarget(
            label,
            system,
            distance,
            None,
            tuple(warnings),
            "CarrierStats missing space usage",
        )
    tritium = estimate_tritium(distance, fuel.used_space + fuel.fuel_level)
    if tritium > fuel.fuel_level:
        warnings.append(f"Needs ~{tritium} t tritium, depot has {fuel.fuel_level} t")
    return JumpTarget(label, system, distance, tritium, tuple(warnings), None)


def _coords(value: Any) -> Coords | None:
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        return None
    numbers = tuple(_number(part) for part in value)
    if any(part is None for part in numbers):
        return None
    assert numbers[0] is not None and numbers[1] is not None and numbers[2] is not None
    return numbers[0], numbers[1], numbers[2]


def read_system_coords(
    journal_db: sqlite3.Connection,
    market_db: sqlite3.Connection | None,
    names: Iterable[str],
) -> dict[str, Coords]:
    """Case-insensitive lookup, returning requested spellings; market first, newest journal next."""
    requested = tuple(dict.fromkeys(names))
    found: dict[str, Coords] = {}
    if market_db is not None:
        for name in requested:
            row = market_db.execute(
                "SELECT x, y, z FROM system WHERE name = ? COLLATE NOCASE",
                (name,),
            ).fetchone()
            coords = _coords(tuple(row)) if row is not None else None
            if coords is not None:
                found[name.casefold()] = coords
    missing = {name.casefold() for name in requested} - found.keys()
    if missing:
        rows = journal_db.execute(
            "SELECT body FROM journal_event WHERE event IN ('FSDJump', 'Location', 'CarrierJump') "
            "ORDER BY timestamp DESC, file DESC, line DESC"
        )
        for (body,) in rows:
            try:
                event = json.loads(body)
            except ValueError:
                continue
            if not isinstance(event, dict) or not isinstance(
                event.get("StarSystem"), str
            ):
                continue
            key = event["StarSystem"].casefold()
            if key not in missing:
                continue
            coords = _coords(event.get("StarPos"))
            if coords is not None:
                found[key] = coords
                missing.remove(key)
                if not missing:
                    break
    return {
        name: found[name.casefold()] for name in requested if name.casefold() in found
    }

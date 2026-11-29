"""Where the commander's fleet carriers are, from the journal event store the hub (or standalone) owns.

`CarrierStats` names a carrier we own. `CarrierLocation` (at login and after each jump) says where it
is; `CarrierJumpRequest` names the body and a jump still to come, `CarrierJumpCancelled` drops it.
`CarrierJump` is left out: on foot or flying it carries no `CarrierID`, and `CarrierLocation` follows it.
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Iterable

_EVENTS = ("CarrierStats", "CarrierBuy", "CarrierLocation", "CarrierJumpRequest", "CarrierJumpCancelled",
           "CarrierDockingPermission")


@dataclass(frozen=True)
class PendingJump:
    system: str
    body: str | None
    departs_at: float | None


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


def _timestamp(text: Any) -> float | None:
    if not isinstance(text, str):
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def carrier_positions(events: Iterable[tuple[float, dict[str, Any]]]) -> list[CarrierPosition]:
    """Each carrier we own (it has `CarrierStats` or `CarrierBuy`), from events in time order."""
    carriers: dict[int, dict[str, Any]] = {}
    owned: set[int] = set()
    for stamp, event in events:
        carrier_id = event.get("CarrierID")
        if not isinstance(carrier_id, int):
            continue
        state = carriers.setdefault(carrier_id, {"carrier_type": "FleetCarrier", "callsign": None, "name": None,
                                                 "docking_access": None, "system": None, "system_address": None,
                                                 "body_id": None, "body": None, "located_at": None,
                                                 "pending": None, "bodies": {}})
        if isinstance(event.get("CarrierType"), str):
            state["carrier_type"] = event["CarrierType"]
        name = event.get("event")
        if name in {"CarrierStats", "CarrierBuy"}:
            owned.add(carrier_id)
            state["callsign"] = event.get("Callsign") or state["callsign"]
            state["name"] = event.get("Name") or state["name"]
        if name in {"CarrierStats", "CarrierDockingPermission"}:
            state["docking_access"] = event.get("DockingAccess") or state["docking_access"]
        if name == "CarrierJumpRequest":
            state["bodies"][(event.get("SystemAddress"), event.get("BodyID"))] = event.get("Body")
            state["pending"] = PendingJump(system=str(event.get("SystemName") or ""), body=event.get("Body"),
                                           departs_at=_timestamp(event.get("DepartureTime")))
        elif name == "CarrierJumpCancelled":
            state["pending"] = None
        elif name == "CarrierLocation":
            state.update(system=event.get("StarSystem"), system_address=event.get("SystemAddress"),
                         body_id=event.get("BodyID"), located_at=stamp)
            # Arrived (or never left): a request to this spot is done.
            pending = state["pending"]
            if pending is not None and pending.system == state["system"]:
                state["pending"] = None
    positions = []
    for carrier_id in sorted(owned):
        state = carriers[carrier_id]
        positions.append(CarrierPosition(
            carrier_id=carrier_id,
            carrier_type=state["carrier_type"],
            callsign=state["callsign"],
            name=state["name"],
            docking_access=state["docking_access"],
            system=state["system"],
            body=state["bodies"].get((state["system_address"], state["body_id"])),
            located_at=state["located_at"],
            pending_jump=state["pending"],
        ))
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

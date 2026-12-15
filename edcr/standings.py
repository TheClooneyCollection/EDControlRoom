"""Commander standings reconstructed across the hub's recorded journals.

Rank names and reputation bands: Frontier Journal Manual v38, sections 3.13/15.1.
Permit awards are historical evidence, not a complete inventory of owned permits.
"""

from __future__ import annotations

import json
import math
import sqlite3
from typing import Any

from edcr.permits import confirmed_permits, rank_permits

RANKS = {
    "Combat": "Harmless|Mostly Harmless|Novice|Competent|Expert|Master|Dangerous|Deadly|Elite",
    "Trade": "Penniless|Mostly Penniless|Peddler|Dealer|Merchant|Broker|Entrepreneur|Tycoon|Elite",
    "Explore": "Aimless|Mostly Aimless|Scout|Surveyor|Explorer|Pathfinder|Ranger|Pioneer|Elite",
    "Soldier": "Defenceless|Mostly Defenceless|Rookie|Soldier|Gunslinger|Warrior|Gladiator|Deadeye|Elite",
    "Exobiologist": "Directionless|Mostly Directionless|Compiler|Collector|Cataloguer|Taxonomist|Ecologist|Geneticist|Elite",
    "CQC": "Helpless|Mostly Helpless|Amateur|Semi Professional|Professional|Champion|Hero|Legend|Elite",
    "Federation": "None|Recruit|Cadet|Midshipman|Petty Officer|Chief Petty Officer|Warrant Officer|Ensign|Lieutenant|Lt. Commander|Post Commander|Post Captain|Rear Admiral|Vice Admiral|Admiral",
    "Empire": "None|Outsider|Serf|Master|Squire|Knight|Lord|Baron|Viscount|Count|Earl|Marquis|Duke|Prince|King",
}
LABELS = {
    "Trade": "Trading",
    "Explore": "Exploration",
    "Soldier": "Mercenary",
    "Exobiologist": "Exobiology",
}
EVENTS = (
    "Rank",
    "Progress",
    "Promotion",
    "Reputation",
    "Location",
    "FSDJump",
    "CarrierJump",
    "Docked",
    "MissionCompleted",
    "Commander",
)


def number(value: Any) -> float | None:
    if (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    ):
        return float(value)
    return None


def standing(value: float | None) -> str:
    if value is None:
        return "Unknown"
    for threshold, label in (
        (90, "Allied"),
        (35, "Friendly"),
        (4, "Cordial"),
        (-35, "Neutral"),
        (-90, "Unfriendly"),
    ):
        if value >= threshold:
            return label
    return "Hostile"


def rank_name(category: str, code: int | None) -> str:
    if code is None:
        return "Unknown"
    names = RANKS[category].split("|")
    if 0 <= code < len(names):
        return names[code]
    if category not in {"Federation", "Empire", "CQC"} and 9 <= code <= 13:
        return "Elite " + ("I", "II", "III", "IV", "V")[code - 9]
    return f"Rank {code}"


def _commander_events(
    db: sqlite3.Connection, node_id: str
) -> tuple[str | None, list[dict[str, Any]]]:
    """Attribute events to the commander active on their node at event time.

    FIDs join histories across nodes. Unidentified history stays node-local and
    is never assigned retroactively to a later login.
    """
    active: dict[str, str | None] = {}
    anonymous_names: dict[str, str | None] = {}
    histories: dict[tuple[str, str], list[dict[str, Any]]] = {}
    placeholders = ",".join("?" for _ in EVENTS)
    for source, body in db.execute(
        f"SELECT node_id, body FROM journal_event WHERE event IN ({placeholders}) "
        "ORDER BY timestamp, file, line, node_id",
        EVENTS,
    ):
        try:
            event = json.loads(body)
        except (ValueError, TypeError):
            continue
        if not isinstance(event, dict):
            continue
        if event.get("event") == "Commander":
            fid = event.get("FID")
            if isinstance(fid, str) and fid.strip():
                active[source] = fid
            elif not active.get(source):
                name = event.get("Name")
                name = name if isinstance(name, str) and name.strip() else None
                if anonymous_names.get(source) != name:
                    histories.pop(("node", source), None)
                anonymous_names[source] = name
            continue
        fid = active.get(source)
        key = ("fid", fid) if fid else ("node", source)
        histories.setdefault(key, []).append(event)
    commander = active.get(node_id)
    key = ("fid", commander) if commander else ("node", node_id)
    return commander, histories.get(key, [])


def read_standings(db: sqlite3.Connection, node_id: str) -> dict[str, Any]:
    ranks: dict[str, int] = {}
    progress: dict[str, float] = {}
    reputation: dict[str, float | None] = {}
    permits: dict[str, dict[str, Any]] = {}
    recorded_awards: set[str] = set()
    system = None
    factions: list[dict[str, Any]] = []
    stamps: dict[str, str] = {}
    commander, events = _commander_events(db, node_id)
    for event in events:
        name = event.get("event")
        stamp = event.get("timestamp")
        if name in {"Rank", "Promotion"}:
            for category in RANKS:
                code = event.get(category)
                if isinstance(code, int) and not isinstance(code, bool) and code >= 0:
                    if ranks.get(category) != code:
                        progress.pop(category, None)
                    ranks[category] = code
            stamps["ranks"] = stamp
        elif name == "Progress":
            for category in RANKS:
                value = number(event.get(category))
                if value is not None and 0 <= value <= 100:
                    progress[category] = value
            stamps["progress"] = stamp
        elif name == "Reputation":
            for power in ("Federation", "Empire", "Alliance", "Independent"):
                if power in event:
                    reputation[power] = number(event[power])
            stamps["reputation"] = stamp
        elif name in {"Location", "FSDJump", "CarrierJump", "Docked"}:
            destination = event.get("StarSystem")
            if isinstance(destination, str) and destination:
                if destination != system:
                    factions = []
                    stamps.pop("factions", None)
                system = destination
                if isinstance(event.get("Factions"), list):
                    factions = [
                        item for item in event["Factions"] if isinstance(item, dict)
                    ]
                    stamps["factions"] = stamp
                stamps["location"] = stamp
        elif name == "MissionCompleted":
            awards = event.get("PermitsAwarded", [])
            if isinstance(awards, list):
                for permit in awards:
                    if isinstance(permit, str) and permit.strip():
                        permit = permit.strip()
                        key = permit.casefold()
                        recorded_awards.add(key)
                        permits[key] = {
                            "system": permit,
                            "awarded_at": stamp,
                            "type": "System permit",
                            "requirement": "Permit award recorded",
                            "status": "Confirmed",
                        }
    for permit, category, threshold in rank_permits(ranks):
        permits.setdefault(
            permit.casefold(),
            {
                "system": permit,
                "type": "System permit",
                "requirement": f"{LABELS.get(category, category)} rank: {rank_name(category, threshold)}",
                "status": "Inferred",
            },
        )
    if isinstance(commander, str):
        for permit, stamp in confirmed_permits(db, commander):
            entry = permits.setdefault(permit.casefold(), {"system": permit})
            if permit.casefold() not in recorded_awards:
                entry.update(
                    {
                        "type": "System permit",
                        "requirement": "Commander confirmed",
                        "status": "Confirmed",
                        "awarded_at": stamp,
                    }
                )
    for permit in permits.values():
        permit.setdefault("type", "System permit")
        permit.setdefault("requirement", "Permit award recorded")
        permit.setdefault("status", "Confirmed")
    return {
        "system": system,
        "updated": stamps,
        "reputation": [
            {
                "name": power,
                "value": reputation.get(power),
                "standing": standing(reputation.get(power)),
            }
            for power in ("Federation", "Empire", "Alliance", "Independent")
        ],
        "factions": [
            {
                "name": f.get("Name", "Unknown"),
                "allegiance": f.get("Allegiance", "Unknown"),
                "value": number(f.get("MyReputation")),
                "standing": standing(number(f.get("MyReputation"))),
            }
            for f in factions
        ],
        "ranks": [
            {
                "category": LABELS.get(category, category),
                "rank": rank_name(category, ranks.get(category)),
                "progress": progress.get(category),
                "code": ranks.get(category),
            }
            for category in RANKS
        ],
        "permits": [
            {
                **permit,
                "current": bool(
                    system and permit["system"].casefold() == system.casefold()
                ),
            }
            for _, permit in sorted(permits.items())
        ],
    }

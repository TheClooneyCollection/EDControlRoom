"""Read transport mission history from stored Elite journal events."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime, timedelta
from typing import Any

_EVENTS = (
    "MissionAccepted",
    "CargoDepot",
    "MissionRedirected",
    "MissionCompleted",
    "MissionFailed",
    "MissionAbandoned",
    "Missions",
)
_TERMINAL = {
    "MissionCompleted": "Completed",
    "MissionFailed": "Failed",
    "MissionAbandoned": "Abandoned",
}


def _mission_type(event: dict[str, Any]) -> str:
    name = str(event.get("Name") or "").casefold()
    title = str(event.get("LocalisedName") or "").casefold()
    if "courier" in name or "courier" in title:
        return "Courier"
    families = (
        ("mission_delivery", "Delivery"),
        ("mission_transport", "Delivery"),
        ("mission_collect", "Sourcing"),
        ("mission_assassinate", "Assassination"),
        ("mission_massacre", "Battle"),
        ("mission_mining", "Mining"),
        ("mission_onfoot", "On-foot"),
        ("mission_passengerbulk", "Commute"),
        ("mission_passengervip", "Passenger VIP"),
        ("mission_sightseeing", "Sightseeing"),
        ("mission_altruism", "Donation"),
    )
    return next(
        (label for prefix, label in families if name.startswith(prefix)), "Other"
    )


def _snapshot_name(name: object) -> str:
    value = str(name or "Transport mission")
    if value.startswith("Mission_"):
        value = value[len("Mission_") :]
    if value.endswith("_name"):
        value = value[: -len("_name")]
    return value.replace("_", " ") or "Courier mission"


def read_transport_missions(
    db: sqlite3.Connection, node_id: str | None = None
) -> list[dict[str, Any]]:
    """Return courier mission history, optionally for one node, reconciled with Missions snapshots."""
    marks = ",".join("?" for _ in _EVENTS)
    if node_id:
        rows = db.execute(
            f"SELECT node_id, timestamp, event, body, file, line FROM journal_event WHERE node_id=? AND event IN ({marks}) "
            "ORDER BY timestamp, file, line",
            (node_id, *_EVENTS),
        ).fetchall()
    else:
        rows = db.execute(
            f"SELECT node_id, timestamp, event, body, file, line FROM journal_event WHERE event IN ({marks}) "
            "ORDER BY timestamp, file, line",
            _EVENTS,
        ).fetchall()
    missions_by_node: dict[str, dict[int, dict[str, Any]]] = {}
    active_ids_by_node: dict[str, set[int]] = {}
    failed_ids_by_node: dict[str, set[int]] = {}
    snapshot_stamp_by_node: dict[str, float] = {}
    status_stamp_by_node: dict[str, dict[int, float]] = {}
    for source_node, row_stamp, event_name, body, source_file, source_line in rows:
        missions = missions_by_node.setdefault(source_node, {})
        try:
            event = json.loads(body)
        except (TypeError, ValueError):
            continue
        mission_id = event.get("MissionID")
        if event_name == "CargoDepot":
            if mission_id in missions and isinstance(event.get("ItemsDelivered"), int):
                missions[mission_id]["delivered"] = event["ItemsDelivered"]
            continue
        if event_name == "Missions":
            active = event.get("Active")
            if isinstance(active, list):
                active_ids_by_node[source_node] = {
                    item["MissionID"]
                    for item in active
                    if isinstance(item, dict) and isinstance(item.get("MissionID"), int)
                }
                failed = event.get("Failed")
                failed_ids = (
                    {
                        item.get("MissionID") if isinstance(item, dict) else item
                        for item in failed
                    }
                    if isinstance(failed, list)
                    else set()
                )
                failed_ids = {
                    mission_id
                    for mission_id in failed_ids
                    if isinstance(mission_id, int)
                }
                failed_ids_by_node[source_node] = failed_ids
                snapshot_stamp_by_node[source_node] = row_stamp
                for item in active:
                    if not isinstance(item, dict) or not isinstance(
                        item.get("MissionID"), int
                    ):
                        continue
                    active_id = item["MissionID"]
                    mission = missions.get(active_id)
                    mission_type = _mission_type(item)
                    if mission is None and mission_type:
                        expiry = item.get("Expires")
                        expires_at = None
                        if isinstance(expiry, (int, float)) and not isinstance(
                            expiry, bool
                        ):
                            expires_at = (
                                (
                                    datetime.fromtimestamp(row_stamp, UTC)
                                    + timedelta(seconds=expiry)
                                )
                                .isoformat()
                                .replace("+00:00", "Z")
                            )
                        mission = {
                            "mission_id": active_id,
                            "node_id": source_node,
                            "name": _snapshot_name(item.get("Name")),
                            "destination_system": item.get("DestinationSystem"),
                            "destination_station": item.get("DestinationStation"),
                            "destination_settlement": item.get("DestinationSettlement"),
                            "destination_body": item.get("DestinationBody"),
                            "faction": None,
                            "target_faction": None,
                            "expiry": expires_at,
                            "reward": None,
                            "accepted_at": None,
                            "status": "Active (accept not in history)",
                            "mission_type": mission_type,
                            "cargo_tonnes": None,
                            "commodity": None,
                        }
                        missions[active_id] = mission
            continue
        if not isinstance(mission_id, int):
            continue
        mission_type = _mission_type(event)
        if event_name == "MissionAccepted" and mission_type:
            issuer = {}
            if mission_type == "Sourcing":
                row = db.execute(
                    "SELECT event, body FROM journal_event WHERE node_id=? "
                    "AND event IN ('Docked','Location','Undocked','FSDJump','CarrierJump') "
                    "AND (timestamp,file,line)<(?,?,?) ORDER BY timestamp DESC,file DESC,line DESC LIMIT 1",
                    (source_node, row_stamp, source_file, source_line),
                ).fetchone()
                if row:
                    try:
                        location = json.loads(row[1])
                        if row[0] == "Docked" or location.get("Docked") is True:
                            issuer = location
                    except (TypeError, ValueError):
                        pass
            missions[mission_id] = {
                "mission_id": mission_id,
                "node_id": source_node,
                "name": event.get("LocalisedName")
                or event.get("Name")
                or "Transport mission",
                "mission_type": mission_type,
                "issuer_system": issuer.get("StarSystem"),
                "issuer_station": issuer.get("StationName"),
                "commodity_key": event.get("Commodity"),
                # Don't infer requested mass from reward or total ship cargo.
                "cargo_tonnes": _positive_number(
                    event.get("Count") or event.get("Amount")
                ),
                "commodity": event.get("Commodity_Localised") or event.get("Commodity"),
                "faction": event.get("Faction"),
                "target_faction": event.get("TargetFaction"),
                "destination_system": event.get("DestinationSystem"),
                "destination_station": event.get("DestinationStation"),
                "destination_settlement": event.get("DestinationSettlement"),
                "destination_body": event.get("DestinationBody"),
                "expiry": event.get("Expiry"),
                "reward": event.get("Reward"),
                "accepted_at": event.get("timestamp"),
                "status": "Active",
            }
            status_stamp_by_node.setdefault(source_node, {})[mission_id] = row_stamp
        elif event_name == "MissionRedirected" and mission_id in missions:
            missions[mission_id]["destination_system"] = (
                event.get("NewDestinationSystem")
                or event.get("DestinationSystem")
                or missions[mission_id]["destination_system"]
            )
            missions[mission_id]["destination_station"] = (
                event.get("NewDestinationStation")
                or event.get("DestinationStation")
                or missions[mission_id]["destination_station"]
            )
            missions[mission_id]["destination_settlement"] = (
                event.get("NewDestinationSettlement")
                or event.get("DestinationSettlement")
                or missions[mission_id].get("destination_settlement")
            )
            missions[mission_id]["destination_body"] = (
                event.get("NewDestinationBody")
                or event.get("DestinationBody")
                or missions[mission_id].get("destination_body")
            )
        elif event_name in _TERMINAL and mission_id in missions:
            mission = missions[mission_id]
            mission["status"] = _TERMINAL[event_name]
            mission["ended_at"] = event.get("timestamp")
            status_stamp_by_node.setdefault(source_node, {})[mission_id] = row_stamp
            if event_name == "MissionCompleted":
                mission["completion_reward"] = event.get("Reward")

    mission_log = []
    for source_node, missions in missions_by_node.items():
        active_ids = active_ids_by_node.get(source_node)
        snapshot_stamp = snapshot_stamp_by_node.get(source_node)
        if active_ids is not None and snapshot_stamp is not None:
            for mission_id, mission in missions.items():
                # A snapshot only describes state at its own point in journal time. Keep later accepts
                # and completions authoritative until another Missions snapshot arrives.
                if (
                    status_stamp_by_node.get(source_node, {}).get(mission_id, 0)
                    > snapshot_stamp
                ):
                    continue
                if mission_id in active_ids:
                    if mission["status"] != "Active (accept not in history)":
                        mission["status"] = "Active"
                    mission.pop("ended_at", None)
                elif mission_id in failed_ids_by_node.get(source_node, set()):
                    mission["status"] = "Failed"
                    mission["ended_at"] = mission.get("ended_at") or (
                        datetime.fromtimestamp(snapshot_stamp, UTC)
                        .isoformat()
                        .replace("+00:00", "Z")
                    )
                elif mission["status"] in {"Active", "Active (accept not in history)"}:
                    mission["status"] = "Not active"
        mission_log.extend(missions.values())
    active = sorted(
        (mission for mission in mission_log if mission["status"].startswith("Active")),
        key=lambda mission: (
            str(mission.get("expiry") or "9999"),
            mission["mission_id"],
        ),
    )
    history = sorted(
        (
            mission
            for mission in mission_log
            if not mission["status"].startswith("Active")
        ),
        key=lambda mission: str(
            mission.get("ended_at") or mission.get("accepted_at") or ""
        ),
        reverse=True,
    )
    for mission in active + history:
        family = mission["mission_type"]
        if family in {
            "Assassination",
            "Sourcing",
            "Battle",
            "Sightseeing",
            "Donation",
            "Other",
        }:
            mission["route_exclusion_reason"] = (
                "Sourcing: purchase planning and manual hand-in required"
                if family == "Sourcing"
                else f"{family}: objective handling is not automated"
            )
    return active + history


def _positive_number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        return None
    return float(value)

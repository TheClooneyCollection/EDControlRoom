from __future__ import annotations

from typing import Any

_CARRIER_STATION_NAMES = {"fleet carrier", "stronghold carrier"}
_CARRIER_STATION_TYPES = {"fleetcarrier"}


def is_carrier_station(
    *, station_name: object = None, station_type: object = None
) -> bool:
    normalized_name = str(station_name or "").strip().lower()
    normalized_type = str(station_type or "").strip().lower()
    return (
        normalized_name in _CARRIER_STATION_NAMES
        or normalized_type in _CARRIER_STATION_TYPES
    )


def is_manual_launch_control_resumed_event(
    event: dict[str, Any],
    *,
    station_name: object = None,
    station_type: object = None,
) -> bool:
    # Outpost and Stronghold/Fleet Carrier launches hand control back with
    # Exploration instead of NoTrack. Keep enclosed stations on their clearance
    # cues so throttle/boost cannot start while still inside the station.
    return (
        event.get("event") == "Music"
        and event.get("MusicTrack") == "Exploration"
        and (
            str(station_type or "").strip().lower() == "outpost"
            or is_carrier_station(station_name=station_name, station_type=station_type)
        )
    )


def is_no_fire_zone_exited_event(event: dict[str, Any]) -> bool:
    # Combat music (e.g. Powerplay security attacking on launch) can replace
    # the NoTrack cue entirely; the station's no-fire-zone exit text still fires.
    return (
        event.get("event") == "ReceiveText"
        and event.get("Message") == "$STATION_NoFireZone_exited;"
    )


def is_player_under_attack_event(event: dict[str, Any]) -> bool:
    return event.get("event") == "UnderAttack" and event.get("Target") == "You"


def is_player_taking_damage_event(event: dict[str, Any]) -> bool:
    if event.get("event") == "ShieldState":
        return event.get("ShieldsUp") is False
    return (
        event.get("event") == "HullDamage"
        and event.get("PlayerPilot") is True
        and event.get("Fighter") is not True
    )

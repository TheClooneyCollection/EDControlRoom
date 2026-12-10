"""Travel routine launcher."""

from __future__ import annotations

from rich.markup import escape

from edcr.control_room.history import now_iso
from edcr.control_room.interfaces import TravelHost
from edcr.control_room.routine_runner import current_token
from edcr.control_room.routine_runtime_builder import build_routine_runtime
from edcr.control_room_state import CommandHistoryEntry
from edcr.routines import travel_to_station
from edcr.routines.mission_route import MissionRoutePlan, mission_route
from edcr.routines.transit import read_ship_position
from edcr.routines.travel import TravelDestination


def cmd_travel(
    app: TravelHost,
    rest: str,
    *,
    skip_delay: bool = False,
    raw_command: str | None = None,
) -> None:
    parsed = parse_travel_command(rest)
    if parsed is None:
        app._log("[red]Usage: travel <system> [/ <station>][/]")
        return
    system, station = parsed
    dispatch_travel(
        app,
        system=system,
        station=station,
        skip_delay=skip_delay,
        raw_command=raw_command,
    )


def parse_travel_command(rest: str) -> tuple[str, str] | None:
    raw = rest.strip()
    if not raw:
        return None
    if raw.startswith(("/", "|")):
        return None
    for separator in (" / ", " | ", " -- "):
        if separator in raw:
            system, station = raw.split(separator, 1)
            system = system.strip()
            station = station.strip()
            return (system, station) if system else None
    for separator in ("/", "|"):
        if raw.endswith(separator):
            system = raw[:-1].strip()
            return (system, "") if system else None
    return (raw, "")


def dispatch_travel(
    app: TravelHost,
    *,
    system: str,
    station: str | None = None,
    manual_landing: bool = False,
    skip_delay: bool = False,
    raw_command: str | None = None,
) -> None:
    if not app._check_routine_ready():
        return
    system = system.strip()
    station = "" if station is None else station.strip()
    if not system:
        app._log("[red]Travel needs a destination system.[/]")
        return

    progress = app._make_progress()
    controls = app._make_controls(progress)
    watcher = app._make_watcher()
    sleeper = app._make_sleeper()
    runtime = build_routine_runtime(
        app,
        controls=controls,
        watcher=watcher,
        sleeper=sleeper,
        time_fn=app._time_fn,
        progress_fn=progress,
        dock_timeout_s=app._config.controls.haul_dock_timeout_seconds,
        galaxy_map_settle_s=app._config.controls.galaxy_map_settle_seconds,
    )
    destination = TravelDestination(
        system=system, station=station, manual_landing=manual_landing
    )

    app._record_history_entry(
        CommandHistoryEntry(
            raw=raw_command
            or _travel_raw_command(
                system=system, station=station, skip_delay=skip_delay
            ),
            command="travel",
            params={
                "system": system,
                "station": station,
                "manual_landing": manual_landing,
            },
            timestamp=now_iso(),
        )
    )

    app._start_delayed_routine(
        description=_travel_description(system=system, station=station),
        start_message=_travel_start_message(system=system, station=station),
        skip_delay=skip_delay,
        fn=lambda: travel_to_station(runtime, destination=destination),
        active_routine_name="travel",
    )


def dispatch_mission_route(
    app: TravelHost,
    *,
    stops: list[dict[str, object]],
    skip_delay: bool = False,
    raw_command: str | None = None,
) -> None:
    destinations = tuple(
        TravelDestination(
            system=str(stop["system"]).strip(),
            station=str(stop.get("station") or "").strip(),
            manual_landing=bool(stop.get("manual_landing", False)),
        )
        for stop in stops
    )
    if any(not destination.system for destination in destinations):
        raise ValueError("Every mission destination needs a system.")
    if app._routine_active:
        plan = app._runtime_state.mission_route_plan
        if (
            app._active_routine_name != "mission_route"
            or plan is None
            or not app._haul_paused
            or app._haul_stop_requested
            or (
                plan.requires_docking
                and read_ship_position(app._journal_dir).status != "docked"
            )
        ):
            raise ValueError(
                "A mission route can only be updated while paused at its arrival boundary (docked for station stops)."
            )
        plan.replace_remaining(destinations)
        app._log(
            f"[green]Mission route replanned with {len(destinations)} remaining stops.[/]"
        )
        app._publish_protocol_data_refresh()
        app._resume_haul("Updated mission route", mission_plan_updated=True)
        return
    if not app._check_routine_ready():
        return
    if not destinations:
        raise ValueError("Mission route needs at least one destination system.")
    progress = app._make_progress()
    runtime = build_routine_runtime(
        app,
        controls=app._make_controls(progress),
        watcher=app._make_watcher(),
        sleeper=app._make_sleeper(),
        time_fn=lambda: app._time_fn() - current_token().paused_seconds,
        progress_fn=progress,
        dock_timeout_s=app._config.controls.haul_dock_timeout_seconds,
        galaxy_map_settle_s=app._config.controls.galaxy_map_settle_seconds,
    )
    app._record_history_entry(
        CommandHistoryEntry(
            raw=raw_command or f"web mission route ({len(destinations)} stops)",
            command="mission_route",
            params={"stops": len(destinations)},
            timestamp=now_iso(),
        )
    )
    app._clear_pending_haul_stop()
    plan = MissionRoutePlan(destinations)
    app._runtime_state.mission_route_plan = plan
    app._start_delayed_routine(
        description=f"mission route ({len(destinations)} stops)",
        start_message="Starting mission route with manual station and planetary handoffs.",
        skip_delay=skip_delay,
        fn=lambda: mission_route(
            runtime,
            plan=plan,
            pause_requested_fn=lambda: app._haul_pause_requested,
            pause_fn=app._wait_for_mission_route_resume,
            stop_requested_fn=lambda: app._haul_stop_requested,
            publish_fn=app._publish_protocol_data_refresh,
        ),
        active_routine_name="mission_route",
    )


def _travel_raw_command(*, system: str, station: str, skip_delay: bool) -> str:
    prefix = "!" if skip_delay else ""
    return (
        f"{prefix}travel {system} / {station}"
        if station
        else f"{prefix}travel {system}"
    )


def _travel_description(*, system: str, station: str) -> str:
    return f"travel {system} / {station}" if station else f"travel {system}"


def _travel_start_message(*, system: str, station: str) -> str:
    if station:
        return f"Starting travel assist to [cyan]{escape(station)}[/] in [cyan]{escape(system)}[/]"
    return f"Starting travel assist to [cyan]{escape(system)}[/]"

"""Travel routine launcher."""

from __future__ import annotations

from rich.markup import escape

from edcr.control_room.history import now_iso
from edcr.control_room.interfaces import TravelHost
from edcr.control_room.routine_runtime_builder import build_routine_runtime
from edcr.control_room_state import CommandHistoryEntry
from edcr.routines import travel_to_station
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

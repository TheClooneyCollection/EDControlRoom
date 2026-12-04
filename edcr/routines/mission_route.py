"""Journal-driven mission route with explicit station handoffs."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from edcr.actions import ActionDispatchResult
from edcr.routines._base import RoutineResult
from edcr.routines.runtime import RoutineRuntime
from edcr.routines.transit import read_ship_position
from edcr.routines.travel import TravelDestination, travel_to_station


def mission_route(
    runtime: RoutineRuntime,
    *,
    stops: Sequence[TravelDestination],
    pause_requested_fn: Callable[[], bool],
    pause_fn: Callable[[int], None],
    stop_requested_fn: Callable[[], bool],
) -> RoutineResult:
    """Visit ordered mission destinations, waiting for docking at every manual handoff."""
    if not stops:
        raise ValueError("Mission route needs at least one destination")
    result = RoutineResult(
        action="mission_route",
        dispatch=ActionDispatchResult(action="mission_route", status="ok"),
    )
    for index, destination in enumerate(stops, start=1):
        if stop_requested_fn():
            runtime.progress_fn(f"Mission route stopped before stop {index}.")
            return result
        if pause_requested_fn():
            pause_fn(index - 1)
            if stop_requested_fn():
                return result
        label = destination.label or destination.system
        runtime.progress_fn(f"Mission route {index}/{len(stops)}: {label}")
        position = read_ship_position(runtime.journal_dir)
        already_at_destination = (
            position.status == "docked"
            and position.system.casefold() == destination.system.casefold()
            and (
                not destination.station
                or position.station.casefold() == destination.station.casefold()
            )
        )
        if already_at_destination:
            runtime.progress_fn(f"Already docked at {label}; skipping transit.")
            result = RoutineResult(
                action="mission_route",
                dispatch=ActionDispatchResult(action="mission_route", status="ok"),
            )
        else:
            result = travel_to_station(
                runtime,
                destination=destination,
                wait_for_manual_landing=True,
                routine_name="mission route",
            )
        if result.dispatch.status != "ok":
            return result
        if stop_requested_fn():
            return result
        # Mission hand-in and newly accepted work are operator actions. Hold at
        # each intermediate stop so the route cannot leave before they finish.
        if index < len(stops):
            pause_fn(index)
    return RoutineResult(
        action="mission_route",
        dispatch=ActionDispatchResult(action="mission_route", status="ok"),
        details={"stops_completed": len(stops)},
    )

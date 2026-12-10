"""Journal-driven mission route with explicit station handoffs."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from threading import Lock

from edcr.actions import ActionDispatchResult
from edcr.routines._base import RoutineResult
from edcr.routines.runtime import RoutineRuntime
from edcr.routines.transit import read_ship_position
from edcr.routines.travel import TravelDestination, travel_to_station


class MissionRoutePlan:
    """Shared remaining route; replacement is allowed only at an arrival handoff."""

    def __init__(self, stops: Sequence[TravelDestination]) -> None:
        self._lock = Lock()
        self._remaining = list(stops)
        self._current: TravelDestination | None = None
        self._at_stop = False
        self.requires_docking = True

    def next_stop(self) -> TravelDestination | None:
        with self._lock:
            self._at_stop = False
            self._current = self._remaining.pop(0) if self._remaining else None
            if self._current is not None:
                self.requires_docking = bool(self._current.station)
            return self._current

    def arrived(self) -> None:
        with self._lock:
            self._current = None
            self._at_stop = True

    def replace_remaining(self, stops: Sequence[TravelDestination]) -> None:
        with self._lock:
            if not self._at_stop:
                raise ValueError(
                    "Mission route can only be replanned at an arrival handoff."
                )
            self._remaining = list(stops)

    def snapshot(self) -> tuple[list[dict[str, object]], bool]:
        with self._lock:
            stops = ([self._current] if self._current else []) + self._remaining
            return (
                [
                    {
                        "system": stop.system,
                        "station": stop.station,
                        "manual_landing": stop.manual_landing,
                    }
                    for stop in stops
                ],
                self._at_stop,
            )


def mission_route(
    runtime: RoutineRuntime,
    *,
    plan: MissionRoutePlan,
    pause_requested_fn: Callable[[], bool],
    pause_fn: Callable[[int], None],
    stop_requested_fn: Callable[[], bool],
    publish_fn: Callable[[], None],
) -> RoutineResult:
    """Visit destinations; system-only stops hand off after system arrival."""
    if not plan.snapshot()[0]:
        raise ValueError("Mission route needs at least one destination")
    result = RoutineResult(
        action="mission_route",
        dispatch=ActionDispatchResult(action="mission_route", status="ok"),
    )
    index = 0
    while True:
        index += 1
        if stop_requested_fn():
            runtime.progress_fn(f"Mission route stopped before stop {index}.")
            return result
        if pause_requested_fn():
            pause_fn(index - 1)
            if stop_requested_fn():
                return result
        destination = plan.next_stop()
        if destination is None:
            break
        publish_fn()
        label = destination.label or destination.system
        runtime.progress_fn(f"Mission route stop {index}: {label}")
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
        plan.arrived()
        publish_fn()
        if stop_requested_fn():
            return result
        # Mission hand-in and newly accepted work are operator actions. Hold at
        # each intermediate stop so the route cannot leave before they finish.
        if plan.snapshot()[0]:
            pause_fn(index)
    return RoutineResult(
        action="mission_route",
        dispatch=ActionDispatchResult(action="mission_route", status="ok"),
        details={"stops_completed": index - 1},
    )

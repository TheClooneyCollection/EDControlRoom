from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import call, patch

from edcr.actions import ActionDispatchResult
from edcr.routines._base import RoutineResult
from edcr.routines.mission_route import mission_route
from edcr.routines.travel import TravelDestination


class MissionRouteTests(unittest.TestCase):
    def test_stop_during_station_pause_never_departs(self) -> None:
        runtime = SimpleNamespace(progress_fn=lambda _: None, journal_dir=Path("."))
        stop = False

        def pause(index: int) -> None:
            nonlocal stop
            stop = True

        with patch("edcr.routines.mission_route.travel_to_station") as travel:
            result = mission_route(
                runtime,
                stops=(TravelDestination("Sol", "Mars High"),),
                pause_requested_fn=lambda: True,
                pause_fn=pause,
                stop_requested_fn=lambda: stop,
            )
        travel.assert_not_called()
        self.assertEqual(result.dispatch.status, "ok")

    def test_route_uses_manual_landing_transit_and_pauses_at_intermediate_stop(
        self,
    ) -> None:
        progress: list[str] = []
        pauses: list[int] = []
        runtime = SimpleNamespace(progress_fn=progress.append, journal_dir=Path("."))
        destinations = (
            TravelDestination("Alpha Centauri", "Al-Din Prospect", manual_landing=True),
            TravelDestination("Wolf 356", "Lomas Orbiter"),
        )
        result = RoutineResult(
            action="transit",
            dispatch=ActionDispatchResult(action="transit", status="ok"),
        )
        with (
            patch(
                "edcr.routines.mission_route.travel_to_station", return_value=result
            ) as travel,
            patch(
                "edcr.routines.mission_route.read_ship_position",
                return_value=SimpleNamespace(status="unknown", station="", system=""),
            ),
        ):
            route_result = mission_route(
                runtime,
                stops=destinations,
                pause_requested_fn=lambda: False,
                pause_fn=pauses.append,
                stop_requested_fn=lambda: False,
            )

        self.assertEqual(
            travel.call_args_list,
            [
                call(
                    runtime,
                    destination=destinations[0],
                    wait_for_manual_landing=True,
                    routine_name="mission route",
                ),
                call(
                    runtime,
                    destination=destinations[1],
                    wait_for_manual_landing=True,
                    routine_name="mission route",
                ),
            ],
        )
        self.assertEqual(pauses, [1])
        self.assertEqual(route_result.details["stops_completed"], 2)

    def test_pending_stop_finishes_after_current_destination(self) -> None:
        progress: list[str] = []
        runtime = SimpleNamespace(progress_fn=progress.append, journal_dir=Path("."))
        destinations = (TravelDestination("A"), TravelDestination("B"))
        result = RoutineResult(
            action="transit",
            dispatch=ActionDispatchResult(action="transit", status="ok"),
        )
        stop_checks = iter((False, True))
        with (
            patch(
                "edcr.routines.mission_route.travel_to_station", return_value=result
            ) as travel,
            patch(
                "edcr.routines.mission_route.read_ship_position",
                return_value=SimpleNamespace(status="unknown", station="", system=""),
            ),
        ):
            route_result = mission_route(
                runtime,
                stops=destinations,
                pause_requested_fn=lambda: False,
                pause_fn=lambda _: None,
                stop_requested_fn=lambda: next(stop_checks),
            )
        self.assertEqual(travel.call_count, 1)
        self.assertIs(route_result, result)

    def test_route_skips_transit_when_already_docked_at_first_destination(self) -> None:
        runtime = SimpleNamespace(progress_fn=lambda _: None, journal_dir=Path("."))
        destination = TravelDestination("Sol", "Mars High")
        with (
            patch(
                "edcr.routines.mission_route.read_ship_position",
                return_value=SimpleNamespace(
                    status="docked", system="Sol", station="Mars High"
                ),
            ),
            patch("edcr.routines.mission_route.travel_to_station") as travel,
        ):
            result = mission_route(
                runtime,
                stops=(destination,),
                pause_requested_fn=lambda: False,
                pause_fn=lambda _: None,
                stop_requested_fn=lambda: False,
            )
        travel.assert_not_called()
        self.assertEqual(result.details["stops_completed"], 1)


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import call, patch

from edcr.actions import ActionDispatchResult
from edcr.routines._base import RoutineResult
from edcr.routines.mission_route import MissionRoutePlan, mission_route
from edcr.routines.travel import TravelDestination


class MissionRouteTests(unittest.TestCase):
    def test_pause_then_resume_continues_same_destination(self):
        destination = TravelDestination("Sol", "Port")
        runtime = SimpleNamespace(journal_dir=Path("."), progress_fn=lambda _: None)
        paused = True

        def resume(index):
            nonlocal paused
            self.assertEqual(index, 0)
            paused = False

        with patch(
            "edcr.routines.mission_route.read_ship_position",
            return_value=SimpleNamespace(status="docked", system="Sol", station="Port"),
        ):
            result = mission_route(
                runtime,
                plan=MissionRoutePlan([destination]),
                pause_requested_fn=lambda: paused,
                pause_fn=resume,
                stop_requested_fn=lambda: False,
                publish_fn=lambda: None,
            )
        self.assertFalse(paused)
        self.assertEqual(result.details["stops_completed"], 1)

    def test_landed_replan_replaces_old_order_and_visits_new_missions(self) -> None:
        runtime = SimpleNamespace(progress_fn=lambda _: None, journal_dir=Path("."))
        a, b, c = (
            TravelDestination(name, "Port") for name in ("A", "Oduduro", "Tascheter")
        )
        plan = MissionRoutePlan((a, b))
        snapshots = []

        def pause(index: int) -> None:
            if index == 1:
                plan.replace_remaining((c, b))

        with (
            patch(
                "edcr.routines.mission_route.read_ship_position",
                return_value=SimpleNamespace(status="unknown"),
            ),
            patch(
                "edcr.routines.mission_route.travel_to_station",
                return_value=RoutineResult(
                    action="transit",
                    dispatch=ActionDispatchResult(action="transit", status="ok"),
                ),
            ) as travel,
        ):
            result = mission_route(
                runtime,
                plan=plan,
                pause_requested_fn=lambda: False,
                pause_fn=pause,
                stop_requested_fn=lambda: False,
                publish_fn=lambda: snapshots.append(plan.snapshot()),
            )
        self.assertEqual(
            [invocation.kwargs["destination"] for invocation in travel.call_args_list],
            [a, c, b],
        )
        self.assertEqual(result.details["stops_completed"], 3)
        self.assertEqual(snapshots[2][0][0]["system"], "Tascheter")
        self.assertEqual(plan.snapshot()[0], [])

    def test_replan_is_rejected_in_flight_and_can_clear_remaining_at_landing(
        self,
    ) -> None:
        plan = MissionRoutePlan((TravelDestination("A"), TravelDestination("B")))
        plan.next_stop()
        with self.assertRaises(ValueError):
            plan.replace_remaining((TravelDestination("C"),))
        self.assertEqual(plan.snapshot()[0][0]["system"], "A")
        plan.arrived()
        plan.replace_remaining(())
        self.assertIsNone(plan.next_stop())

    def test_stop_during_station_pause_never_departs(self) -> None:
        runtime = SimpleNamespace(progress_fn=lambda _: None, journal_dir=Path("."))
        stop = False

        def pause(index: int) -> None:
            nonlocal stop
            stop = True

        with patch("edcr.routines.mission_route.travel_to_station") as travel:
            result = mission_route(
                runtime,
                plan=MissionRoutePlan((TravelDestination("Sol", "Mars High"),)),
                publish_fn=lambda: None,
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
                plan=MissionRoutePlan(destinations),
                publish_fn=lambda: None,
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
                plan=MissionRoutePlan(destinations),
                publish_fn=lambda: None,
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
                plan=MissionRoutePlan((destination,)),
                publish_fn=lambda: None,
                pause_requested_fn=lambda: False,
                pause_fn=lambda _: None,
                stop_requested_fn=lambda: False,
            )
        travel.assert_not_called()
        self.assertEqual(result.details["stops_completed"], 1)


if __name__ == "__main__":
    unittest.main()

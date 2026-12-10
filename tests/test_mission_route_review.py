import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from edcr.actions import ActionDispatchResult
from edcr.control_room.server.missions_api import answer_transport_missions
from edcr.routines._base import RoutineResult
from edcr.routines.mission_route import MissionRoutePlan, mission_route
from edcr.routines.travel import TravelDestination
from tests.shared_loop import TestClient
from tests.test_control_room_server import (
    InMemoryObserverSessionBroker,
    _handle_session_message,
)
from tests.test_hub import TOKEN, server


class MissionRouteReviewTests(unittest.TestCase):
    def request(self, stops, role="active_operator"):
        handler = Mock()
        response = _handle_session_message(
            {
                "message_type": "command.dispatch_mission_route",
                "message_id": "review",
                "payload": {
                    "stops": stops,
                    "skip_delay": True,
                    "raw_command": "review route",
                },
            },
            session_id="review",
            client_role=role,
            command_handler=handler,
            broker=InMemoryObserverSessionBroker(),
        )
        return response, handler

    def test_ws_validates_mission_route_and_preserves_manual_landing(self):
        for stops in (
            None,
            "bad",
            {},
            [None],
            [{"system": " "}],
            [{"system": 1}],
            [{"system": "Sol", "station": 1}],
            [{"system": "Sol", "manual_landing": "yes"}],
        ):
            with self.subTest(stops=stops):
                response, handler = self.request(stops)
                self.assertEqual(response["message_type"], "response.error")
                handler.dispatch_mission_route.assert_not_called()
        response, handler = self.request(
            [
                {"system": " Sol ", "station": " Port ", "manual_landing": True},
                {"system": " Achenar "},
            ]
        )
        handler.dispatch_mission_route.assert_called_once_with(
            stops=[
                {"system": "Sol", "station": "Port", "manual_landing": True},
                {"system": "Achenar", "station": "", "manual_landing": False},
            ],
            skip_delay=True,
            raw_command="review route",
        )
        self.assertEqual(response["payload"]["result"]["stop_count"], 2)
        self.assertEqual(response["correlation_message_id"], "review")
        response, handler = self.request([])
        self.assertEqual(response["payload"]["result"]["stop_count"], 0)

    def test_travel_failure_never_marks_arrival_or_continues(self):
        plan = MissionRoutePlan(
            [TravelDestination("Sol", "Port"), TravelDestination("Achenar")]
        )
        failure = RoutineResult(
            action="travel",
            dispatch=ActionDispatchResult(
                action="travel", status="error", reason="test"
            ),
        )
        pause = Mock()
        with (
            patch(
                "edcr.routines.mission_route.read_ship_position",
                return_value=SimpleNamespace(status="normal_space"),
            ),
            patch(
                "edcr.routines.mission_route.travel_to_station", return_value=failure
            ) as travel,
        ):
            result = mission_route(
                SimpleNamespace(journal_dir=Path("."), progress_fn=lambda _: None),
                plan=plan,
                pause_requested_fn=lambda: False,
                pause_fn=pause,
                stop_requested_fn=lambda: False,
                publish_fn=lambda: None,
            )
        self.assertIs(result, failure)
        self.assertFalse(plan.snapshot()[1])
        pause.assert_not_called()
        travel.assert_called_once()
        with self.assertRaises(ValueError):
            plan.replace_remaining([])

    def test_cargo_validation_on_link_and_http(self):
        ctx = SimpleNamespace(journal_events_file=None)
        for cargo in (
            -1,
            float("nan"),
            float("inf"),
            -float("inf"),
            True,
            False,
            "abc",
        ):
            with self.subTest(cargo=cargo):
                self.assertEqual(
                    answer_transport_missions(ctx, {"cargo_tonnes": cargo}).status, 400
                )
        for cargo in (0, 12.5):
            self.assertEqual(
                answer_transport_missions(ctx, {"cargo_tonnes": cargo}).status, 200
            )
        with TestClient(server()) as client:
            for cargo in ("-1", "NaN", "inf", "-inf", "true", "false", "abc"):
                with self.subTest(query=cargo):
                    response = client.get(
                        "/api/transport-missions",
                        params={"access_token": TOKEN, "cargo_tonnes": cargo},
                    )
                    self.assertEqual(response.status_code, 400)

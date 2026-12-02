from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from edcr.actions import ActionDispatchResult
from edcr.control_room import error_text
from edcr.control_room.events import apply_ship_event
from edcr.control_room.failure_messages import (
    describe_routine_exception,
    describe_routine_failure,
)
from edcr.control_room.models import (
    ShipState,
)
from edcr.control_room.routine_runner import CancelToken, RoutineHandle
from edcr.control_room.workers import (
    run_routine_thread,
)
from edcr.platform.input.wine_helper import FOCUS_FAILED_MESSAGE, FocusFailed
from edcr.routines import RoutineResult
from tests.builders import (
    make_runtime_context as _make_context,
)
from tests.control_room_harness import (
    HarnessApp as _HarnessApp,
)
from tests.fixtures.routine_thread import QueuedThread


def setUpModule() -> None:
    from tests.fixtures.timezone import use_utc_timezone

    use_utc_timezone("edcr.control_room.core")


class ControlRoomEventReducerTests(unittest.TestCase):
    def test_undocked_waits_for_no_track_before_clearing_station(self) -> None:
        ship = ShipState(
            system="HIP 58412", station="Pawelczyk Dock", status="in_station"
        )

        apply_ship_event(ship, {"event": "Undocked", "StationName": "Pawelczyk Dock"})

        self.assertEqual(ship.status, "in_undocking")
        self.assertEqual(ship.station, "Pawelczyk Dock")

        apply_ship_event(ship, {"event": "Music", "MusicTrack": "DockingComputer"})

        self.assertEqual(ship.status, "in_undocking")
        self.assertEqual(ship.station, "Pawelczyk Dock")

        apply_ship_event(ship, {"event": "Music", "MusicTrack": "NoTrack"})

        self.assertEqual(ship.status, "in_space")
        self.assertIsNone(ship.station)

    def test_no_fire_zone_exit_clears_station_when_combat_music_replaces_no_track(
        self,
    ) -> None:
        ship = ShipState(
            system="Pegasi Sector KD-R b5-0",
            station="Voltaire Terminal",
            status="in_station",
        )

        apply_ship_event(
            ship, {"event": "Undocked", "StationName": "Voltaire Terminal"}
        )
        apply_ship_event(ship, {"event": "Music", "MusicTrack": "Combat_Dogfight"})

        self.assertEqual(ship.status, "in_undocking")

        apply_ship_event(
            ship,
            {
                "event": "ReceiveText",
                "Message": "$STATION_NoFireZone_exited;",
                "Channel": "npc",
            },
        )

        self.assertEqual(ship.status, "in_space")
        self.assertIsNone(ship.station)

    def test_carrier_exploration_marks_manual_launch_resume(self) -> None:
        ship = ShipState(
            system="HIP 17597", station="Stronghold Carrier", status="in_station"
        )

        apply_ship_event(
            ship,
            {
                "event": "Undocked",
                "StationName": "Stronghold Carrier",
                "StationType": "SurfaceStation",
            },
        )

        self.assertEqual(ship.status, "in_undocking")
        self.assertEqual(ship.station, "Stronghold Carrier")

        apply_ship_event(ship, {"event": "Music", "MusicTrack": "DockingComputer"})
        apply_ship_event(ship, {"event": "Music", "MusicTrack": "Exploration"})

        self.assertEqual(ship.status, "in_space")
        self.assertIsNone(ship.station)

    def _loadout_ev(self, item: str) -> dict:
        return {
            "event": "Loadout",
            "Ship": "anaconda",
            "CargoCapacity": 468,
            "MaxJumpRange": 50.0,
            "Modules": [{"Slot": "FrameShiftDrive", "Item": item}],
        }

    def test_apply_ship_event_fsd_standard(self) -> None:
        ship = ShipState()
        apply_ship_event(ship, self._loadout_ev("int_hyperdrive_size5_class3"))
        self.assertEqual(ship.fsd_type, "standard")
        self.assertEqual(ship.supercharge_multiplier, 4)

    def test_apply_ship_event_fsd_sco(self) -> None:
        ship = ShipState()
        apply_ship_event(
            ship, self._loadout_ev("int_hyperdrive_overcharge_size5_class5")
        )
        self.assertEqual(ship.fsd_type, "sco")
        self.assertEqual(ship.supercharge_multiplier, 4)

    def test_apply_ship_event_fsd_overcharge_mkii(self) -> None:
        ship = ShipState()
        apply_ship_event(
            ship,
            self._loadout_ev(
                "int_hyperdrive_overcharge_size8_class5_overchargebooster_mkii"
            ),
        )
        self.assertEqual(ship.fsd_type, "overcharge_mkii")
        self.assertEqual(ship.supercharge_multiplier, 6)

    def test_apply_ship_event_fsd_none_before_loadout(self) -> None:
        ship = ShipState()
        self.assertIsNone(ship.fsd_type)
        self.assertIsNone(ship.supercharge_multiplier)


class ControlRoomFailureMessageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.app = _HarnessApp(_make_context(Path(self.tmpdir.name)))

    def test_station_mismatch_includes_edit_guidance(self) -> None:
        result = RoutineResult(
            action="MarketBuy",
            dispatch=ActionDispatchResult(
                action="MarketBuy",
                status="error",
                reason=(
                    "Station check failed after 3 attempts: "
                    "Market.json is from 'Hsulong Orbital' but last Docked event is 'Jameson Memorial'"
                ),
            ),
        )

        message, suggestion = describe_routine_failure(result, self.app._config)

        self.assertIn("Station mismatch", message)
        self.assertIn("Hsulong Orbital", message)
        self.assertIn("Jameson Memorial", message)
        self.assertIn("market data indicates", message)
        self.assertIn("we are docked at", message)
        self.assertIsNotNone(suggestion)
        self.assertIn("Ctrl-R", suggestion or "")
        self.assertIn("press e to edit", suggestion or "")

    def test_wine_helper_focus_failure_names_input_and_recovery_commands(self) -> None:
        message, suggestion = describe_routine_exception(
            FocusFailed(FOCUS_FAILED_MESSAGE), self.app._config
        )

        self.assertEqual(message, f"Input to Elite failed: {FOCUS_FAILED_MESSAGE}")
        self.assertIn("set_input wine_helper", suggestion or "")
        self.assertIn("set_input foreground", suggestion or "")

    def test_unexpected_routine_exception_shows_its_error(self) -> None:
        message, suggestion = describe_routine_exception(
            ValueError("boom"), self.app._config
        )

        self.assertEqual(message, "Routine hit an unexpected error: boom.")
        self.assertIn("ACTIVITY", suggestion or "")

    def test_route_mismatch_includes_replay_guidance(self) -> None:
        result = RoutineResult(
            action="GalaxyMapOpen",
            dispatch=ActionDispatchResult(
                action="GalaxyMapOpen",
                status="error",
                reason="route mismatch: expected 'Sol', got 'Achenar'",
            ),
        )

        message, suggestion = describe_routine_failure(result, self.app._config)

        self.assertIn("Destination mismatch", message)
        self.assertIn("Sol", message)
        self.assertIn("Achenar", message)
        self.assertIsNotNone(suggestion)
        self.assertIn("Ctrl-R", suggestion or "")

    def test_market_target_mismatch_uses_operator_language(self) -> None:
        result = RoutineResult(
            action="MarketSell",
            dispatch=ActionDispatchResult(
                action="MarketSell",
                status="error",
                reason="'Gold Ore' not found in market list (first items: ['Bertrandite'])",
            ),
        )

        message, suggestion = describe_routine_failure(result, self.app._config)

        self.assertEqual(
            message,
            "Commodity mismatch: Gold Ore was not found in this station's market list.",
        )
        self.assertIsNotNone(suggestion)
        self.assertIn("commodity name", suggestion or "")

    def test_replaced_worker_leaves_the_newer_routine_state_alone(self) -> None:
        app = _HarnessApp(_make_context(Path(tempfile.mkdtemp())))

        worker = CancelToken()
        worker.cancel()

        newer_worker = RoutineHandle(CancelToken(), QueuedThread(lambda: None))
        app._routine_active = True
        app._active_routine_name = "haul"
        app._routine_worker = newer_worker

        with patch("edcr.control_room.workers.current_token", return_value=worker):
            run_routine_thread(app, lambda: None)

        self.assertIn("Routine cancelled.", "\n".join(app.logged))
        self.assertTrue(app._routine_active)
        self.assertEqual(app._active_routine_name, "haul")
        self.assertIs(app._routine_worker, newer_worker)

    def test_finished_worker_clears_its_own_routine_state(self) -> None:
        app = _HarnessApp(_make_context(Path(tempfile.mkdtemp())))

        worker = CancelToken()

        app._routine_active = True
        app._active_routine_name = "dock"
        app._routine_worker = RoutineHandle(worker, QueuedThread(lambda: None))

        with patch("edcr.control_room.workers.current_token", return_value=worker):
            run_routine_thread(app, lambda: None)

        self.assertFalse(app._routine_active)
        self.assertIsNone(app._active_routine_name)
        self.assertIsNone(app._routine_worker)

    def test_worker_logs_failed_reason_and_try_line(self) -> None:
        app = _HarnessApp(_make_context(Path(tempfile.mkdtemp())))

        worker = CancelToken()

        result = RoutineResult(
            action="MarketBuy",
            dispatch=ActionDispatchResult(
                action="MarketBuy",
                status="error",
                reason=(
                    "Station check failed after 3 attempts: "
                    "Market.json is from 'Hsulong Orbital' but last Docked event is 'Jameson Memorial'"
                ),
            ),
        )

        with patch("edcr.control_room.workers.current_token", return_value=worker):
            run_routine_thread(app, lambda: result)

        joined = "\n".join(app.logged)
        self.assertIn("Failed: MarketBuy -- Station mismatch", joined)
        self.assertIn("Try: Open replay history with Ctrl-R, press e to edit", joined)

    def test_controls_unavailable_uses_configured_message(self) -> None:
        self.app._controls = None

        ready = self.app._check_routine_ready()

        self.assertFalse(ready)
        self.assertIn(
            error_text.render(self.app._config, "controls_unavailable"),
            "\n".join(self.app.logged),
        )


if __name__ == "__main__":
    unittest.main()

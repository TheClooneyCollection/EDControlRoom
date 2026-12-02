from __future__ import annotations

import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from control_room import (
    _ALL_ROUTINE_ACTIONS,
    ControlRoomApp,
    _build_log_text,
    _cargo_summary_lines,
)
from edcr.actions import ActionDispatchResult
from edcr.config import (
    ControlRoomConfig,
)
from edcr.control_room.app import (
    _JOURNAL_ARTIFACT_LOG_FLUSH_EVERY,
)
from edcr.control_room.events import apply_ship_event
from edcr.control_room.models import (
    TradeRoutesData,
)
from edcr.control_room_state import CommandHistoryEntry
from edcr.haul_config import DEFAULT_HAUL_CONFIG_PATH
from edcr.inara.trade_routes import TradeRoute, TradeRouteSearchResult
from edcr.routines import RoutineResult
from edcr.tts import AnnouncementId
from tests.builders import (
    make_runtime_context as _make_context,
)
from tests.control_room_harness import (
    ActivityLogStub as _ActivityLogStub,
)
from tests.control_room_harness import (
    ArtifactLogHandleStub as _ArtifactLogHandleStub,
)
from tests.control_room_harness import (
    FakeTTS as _FakeTTS,
)
from tests.control_room_harness import (
    HarnessApp as _HarnessApp,
)
from tests.control_room_harness import (
    InputStub as _InputStub,
)
from tests.control_room_harness import (
    ShutdownHarnessApp as _ShutdownHarnessApp,
)


def setUpModule() -> None:
    from tests.fixtures.timezone import use_utc_timezone

    use_utc_timezone("edcr.control_room.app")


class ControlRoomBindingsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.app = _HarnessApp(_make_context(Path(self.tmpdir.name)))
        self.addCleanup(self._close_artifact_log)

    def _close_artifact_log(self) -> None:
        if self.app._journal_artifact_log_handle is not None:
            self.app._journal_artifact_log_handle.close()
            self.app._journal_artifact_log_handle = None

    def test_preloaded_actions_cover_mass_lock_escape(self) -> None:
        self.assertIn("SetSpeed100", _ALL_ROUTINE_ACTIONS)
        self.assertIn("UseBoostJuice", _ALL_ROUTINE_ACTIONS)

    def test_undock_command_uses_configured_timeouts(self) -> None:
        self.app._config = replace(
            self.app._config,
            controls=replace(
                self.app._config.controls,
                undock_launch_retry_attempts=0,
            ),
        )
        captured: dict[str, object] = {}

        self.app._controls = object()
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_sleeper = lambda: lambda _: None
        self.app._make_watcher = lambda: object()
        self.app._run_in_thread = lambda fn: fn()

        def fake_undock(controls, watcher, **kwargs):
            captured["controls"] = controls
            captured["watcher"] = watcher
            captured["kwargs"] = kwargs
            return None

        with patch("edcr.control_room.routines_station.undock", new=fake_undock):
            self.app._cmd_undock()

        self.assertEqual(captured["kwargs"]["launch_retry_attempts"], 0)
        self.assertEqual(captured["kwargs"]["undock_timeout_s"], 30.0)
        self.assertEqual(captured["kwargs"]["step_delay_s"], 0.3)

    def test_dock_command_passes_configured_supercruise_exit_settle(self) -> None:
        captured: dict[str, object] = {}

        self.app._controls = object()
        self.app._ship.status = "supercruise"
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_sleeper = lambda: lambda _: None
        self.app._make_watcher = lambda: object()
        self.app._run_in_thread = lambda fn: fn()

        def fake_dock(controls, watcher, **kwargs):
            captured["controls"] = controls
            captured["watcher"] = watcher
            captured["kwargs"] = kwargs
            return None

        with patch("edcr.control_room.routines_station.dock", new=fake_dock):
            self.app._cmd_dock()

        self.assertEqual(captured["kwargs"]["wait_for_supercruise_exit"], True)
        self.assertEqual(captured["kwargs"]["supercruise_exit_settle_s"], 3.0)
        self.assertEqual(captured["kwargs"]["step_delay_s"], 0.3)

    def test_dock_command_starts_immediately_from_normal_space(self) -> None:
        captured: dict[str, object] = {}

        self.app._controls = object()
        self.app._ship.status = "in_space"
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_sleeper = lambda: lambda _: None
        self.app._make_watcher = lambda: object()
        self.app._run_in_thread = lambda fn: fn()

        def fake_dock(controls, watcher, **kwargs):
            captured["controls"] = controls
            captured["watcher"] = watcher
            captured["kwargs"] = kwargs
            return None

        with patch("edcr.control_room.routines_station.dock", new=fake_dock):
            self.app._cmd_dock()

        self.assertEqual(captured["kwargs"]["wait_for_supercruise_exit"], False)

    def test_dest_dispatch_passes_fibonacci_settle_retries(self) -> None:
        captured: dict[str, object] = {}

        self.app._controls = object()
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_sleeper = lambda: lambda _: None
        self.app._run_in_thread = lambda fn: fn()

        def fake_set_destination(controls, **kwargs):
            captured["controls"] = controls
            captured["kwargs"] = kwargs
            return RoutineResult(
                action="GalaxyMapOpen",
                dispatch=ActionDispatchResult(action="GalaxyMapOpen", status="ok"),
            )

        with patch(
            "edcr.control_room.routines_nav.set_gal_map_destination",
            new=fake_set_destination,
        ):
            self.app._dependencies.execution.dispatch_destination(
                "Sol",
                2.0,
                raw_command="dest Sol",
            )

        self.assertEqual(captured["kwargs"]["map_settle_s"], 2.0)
        self.assertEqual(captured["kwargs"]["retry_map_settle_s"], (3.0, 5.0, 8.0))

    def test_buy_command_passes_tts_announcer_to_market_routine(self) -> None:
        captured: dict[str, object] = {}

        self.app._controls = object()
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_sleeper = lambda: lambda _: None
        self.app._make_watcher = lambda: object()
        self.app._run_in_thread = lambda fn: fn()

        def fake_market_buy(controls, watcher, **kwargs):
            captured["controls"] = controls
            captured["watcher"] = watcher
            captured["kwargs"] = kwargs
            return None

        with patch("edcr.control_room.routines_trade.market_buy", new=fake_market_buy):
            self.app._cmd_buy("aluminium 10")

        announce_fn = captured["kwargs"]["announce_fn"]
        self.assertIs(announce_fn.__self__, self.app)
        self.assertIs(announce_fn.__func__, self.app._announce_tts.__func__)
        self.assertEqual(captured["kwargs"]["buy_hold_segments"][0].function, "flat")
        self.assertEqual(captured["kwargs"]["buy_hold_segments"][1].function, "linear")
        self.assertEqual(captured["kwargs"]["critical_level_multiplier"], 10.0)

    def test_buy_command_defaults_multi_word_item_to_max(self) -> None:
        captured: dict[str, object] = {}

        self.app._controls = object()
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_sleeper = lambda: lambda _: None
        self.app._make_watcher = lambda: object()
        self.app._run_in_thread = lambda fn: fn()

        def fake_market_buy(controls, watcher, **kwargs):
            captured["kwargs"] = kwargs
            return None

        with patch("edcr.control_room.routines_trade.market_buy", new=fake_market_buy):
            self.app._cmd_buy("food cartridges")

        self.assertEqual(captured["kwargs"]["target"], "food cartridges")
        self.assertEqual(captured["kwargs"]["amount"], "MAX")

    def test_escape_command_calls_mass_lock_routine(self) -> None:
        captured: dict[str, object] = {}

        self.app._controls = object()
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_sleeper = lambda: lambda _: None
        self.app._run_in_thread = lambda fn: fn()

        def fake_escape_mass_lock(controls, **kwargs):
            captured["controls"] = controls
            captured["kwargs"] = kwargs
            return None

        with patch(
            "edcr.control_room.routines_movement.escape_mass_lock",
            new=fake_escape_mass_lock,
        ):
            self.app._cmd_escape()

        self.assertEqual(captured["kwargs"]["boost_delay_s"], 5.0)
        self.assertEqual(captured["kwargs"]["step_delay_s"], 0.3)

    def test_boost_command_dispatches_three_boosts(self) -> None:
        controls = object()
        dispatch = ActionDispatchResult(action="UseBoostJuice", status="ok")
        captured: dict[str, object] = {}

        class _BoostControls:
            def boost(
                self, repeat: int = 1, hold_s: float | None = None
            ) -> ActionDispatchResult:
                captured["repeat"] = repeat
                captured["hold_s"] = hold_s
                return dispatch

        self.app._controls = controls
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: _BoostControls()
        self.app._run_in_thread = lambda fn: fn()

        result = self.app._cmd_boost()

        self.assertIsNone(result)
        self.assertEqual(captured["repeat"], 3)
        self.assertIsNone(captured["hold_s"])
        self.assertIn("Boosting 3x...", self.app.logged)

    def test_boost_command_history_is_distinct_from_escape(self) -> None:
        called: list[str] = []
        self.app._cmd_boost = lambda **kwargs: called.append("boost")
        self.app._cmd_escape = lambda **kwargs: called.append("escape")

        self.app._dispatch_command("boost")
        self.app._dispatch_command("escape")

        self.assertEqual(called, ["boost", "escape"])
        self.assertEqual(self.app._saved_state.history[-2].command, "boost")
        self.assertEqual(self.app._saved_state.history[-1].command, "escape")

    def test_sell_all_falls_back_to_cargo_json_when_live_manifest_is_empty(
        self,
    ) -> None:
        cargo_path = Path(self.tmpdir.name) / "Cargo.json"
        cargo_path.write_text(
            json.dumps(
                {
                    "Inventory": [
                        {
                            "Name": "aluminium",
                            "Name_Localised": "Aluminium",
                            "Count": 12,
                            "Stolen": 0,
                        },
                    ]
                }
            )
        )

        captured_targets: list[str] = []
        self.app._controls = object()
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_sleeper = lambda: lambda _: None
        self.app._make_watcher = lambda: object()
        self.app._run_in_thread = lambda fn: fn()
        self.app._raise_if_worker_cancelled = lambda: None
        self.app.call_from_thread = lambda fn, *args, **kwargs: fn(*args, **kwargs)

        def fake_market_sell(controls, watcher, **kwargs):
            captured_targets.append(kwargs["target"])
            return RoutineResult(
                action="market_sell",
                dispatch=ActionDispatchResult(action="market_sell", status="ok"),
            )

        with patch(
            "edcr.control_room.routines_trade.market_sell", new=fake_market_sell
        ):
            self.app._sell_all()

        output = "\n".join(self.app.logged)
        self.assertEqual(captured_targets, ["Aluminium"])
        self.assertIn("sell-all is using Cargo.json as a fallback", output)
        self.assertIn("Sell-all complete", output)
        self.assertNotIn("Nothing sellable in cargo", output)

    def test_sell_all_skips_stale_manifest_after_full_sell_event(self) -> None:
        captured_targets: list[str] = []
        self.app._ship.cargo_count = 4
        self.app._ship.cargo_inventory = [
            {"Name": "gold", "Name_Localised": "Gold", "Count": 4, "Stolen": 0},
        ]
        (Path(self.tmpdir.name) / "Cargo.json").write_text(
            json.dumps({"Inventory": []}),
            encoding="utf-8",
        )
        self.app._controls = object()
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_sleeper = lambda: lambda _: None
        self.app._make_watcher = lambda: object()
        self.app._run_in_thread = lambda fn: fn()
        self.app._raise_if_worker_cancelled = lambda: None
        self.app.call_from_thread = lambda fn, *args, **kwargs: fn(*args, **kwargs)

        self.app._handle_event(
            {
                "event": "MarketSell",
                "Type": "gold",
                "Type_Localised": "Gold",
                "Count": 4,
                "TotalSale": 250_000,
            }
        )

        def fake_market_sell(controls, watcher, **kwargs):
            captured_targets.append(kwargs["target"])
            return RoutineResult(
                action="market_sell",
                dispatch=ActionDispatchResult(action="market_sell", status="ok"),
            )

        with patch(
            "edcr.control_room.routines_trade.market_sell", new=fake_market_sell
        ):
            self.app._sell_all()

        output = "\n".join(self.app.logged)
        self.assertEqual(captured_targets, [])
        self.assertIn("Nothing sellable is in cargo right now", output)

    def test_haul_dispatch_refuses_while_a_haul_is_paused(self) -> None:
        # Live 2026-11-14: Start route from a hub page over a paused haul started a second worker,
        # whose teardown of the first cleared the routine state, leaving a haul with no stop or resume.
        self.app._haul_params = {
            "station_1_buying": "Aluminium",
            "station_1": "Pawelczyk Dock",
            "station_1_system": "Sol",
            "station_2_buying": "Bertrandite",
            "station_2": "Trevithick Dock",
            "station_2_system": "Achenar",
        }
        self.app._controls = object()
        self.app._routine_active = True
        self.app._active_routine_name = "haul"
        self.app._haul_pause_requested = True
        self.app._haul_paused = True
        self.app._routine_worker = object()
        refusals_before = self.app._runtime_state.busy_refusals

        def fail_if_started(*args, **kwargs):
            raise AssertionError("a second haul loop must not start over a running one")

        with patch(
            "edcr.control_room.routines_haul.haul_loop_two_way", new=fail_if_started
        ):
            self.app._dispatch_haul_loop()

        self.assertTrue(self.app._routine_active)
        self.assertEqual(self.app._active_routine_name, "haul")
        self.assertTrue(self.app._haul_pause_requested)
        self.assertTrue(self.app._haul_paused)
        self.assertEqual(self.app._runtime_state.busy_refusals, refusals_before + 1)
        self.assertIn("A routine is already running", "\n".join(self.app.logged))
        self.assertNotIn("Starting haul loop:", "\n".join(self.app.logged))

    def test_haul_dispatch_does_not_require_starting_at_sell_station(self) -> None:
        captured: dict[str, object] = {}

        self.app._ship.status = "in_supercruise"
        self.app._ship.station = ""
        self.app._ship.system = "Sol"
        self.app._haul_params = {
            "station_1_buying": "Aluminium",
            "station_1": "Pawelczyk Dock",
            "station_1_system": "Sol",
            "station_2_buying": "Bertrandite",
            "station_2": "Trevithick Dock",
            "station_2_system": "Achenar",
            "route_profit_per_trip": "17,435,380 Cr",
            "galaxy_map_settle": "",
            "dock_timeout": "",
        }
        self.app._controls = object()
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_sleeper = lambda: lambda _: None
        self.app._make_watcher = lambda: object()
        self.app._run_in_thread = lambda fn: fn()

        def fake_haul_loop(runtime, *, route, stop_requested_fn=None, **kwargs):
            captured["runtime"] = runtime
            captured["route"] = route
            captured["stop_requested_fn"] = stop_requested_fn
            captured["kwargs"] = kwargs
            return RoutineResult(
                action="haul_loop",
                dispatch=ActionDispatchResult(action="haul_loop", status="ok"),
            )

        with patch(
            "edcr.control_room.routines_haul.haul_loop_two_way", new=fake_haul_loop
        ):
            self.app._dispatch_haul_loop()

        self.assertIn("runtime", captured)
        runtime = captured["runtime"]
        self.assertEqual(runtime.timing.undock_launch_retry_attempts, 3)
        self.assertEqual(runtime.timing.undock_timeout_s, 30.0)
        self.assertEqual(runtime.timing.undock_no_track_timeout_s, 600.0)
        self.assertEqual(runtime.timing.max_hold_s, 10.0)
        self.assertEqual(runtime.market.buy_top_up_max_attempts, 3)
        self.assertEqual(len(runtime.market.buy_hold_segments), 3)
        self.assertEqual(runtime.market.buy_hold_segments[0].function, "flat")
        self.assertEqual(runtime.market.sell_quantity_restore_taps, 5)
        self.assertFalse(captured["stop_requested_fn"]())
        self.app._haul_stop_requested = True
        self.assertTrue(captured["stop_requested_fn"]())
        pause_requested_fn = captured["kwargs"]["pause_requested_fn"]
        self.assertFalse(pause_requested_fn())
        self.app._haul_pause_requested = True
        self.assertTrue(pause_requested_fn())
        self.assertIn("pause_fn", captured["kwargs"])
        self.assertIn("Starting haul loop:", "\n".join(self.app.logged))
        self.assertEqual(self.app._active_routine_name, "haul")
        self.assertEqual(self.app._haul_stats.station_1_buying, "Aluminium")
        self.assertEqual(self.app._haul_stats.station_2_buying, "Bertrandite")
        self.assertEqual(self.app._haul_stats.expected_profit_per_trip, 17_435_380)
        self.assertEqual(
            self.app._haul_stats.expected_profit_per_trip_text, "17,435,380 Cr"
        )
        self.assertTrue(self.app._haul_stats.resumed_mid_run)

    def test_haul_dispatch_defaults_station_1_to_current_station(self) -> None:
        captured: dict[str, object] = {}

        self.app._ship.status = "in_station"
        self.app._ship.station = "Mystery Base"
        self.app._ship.system = "Sol"
        self.app._haul_params = {
            "station_1_buying": "Aluminium",
            "station_1": "",
            "station_1_system": "",
            "station_2_buying": "Bertrandite",
            "station_2": "Pawelczyk Dock",
            "station_2_system": "Achenar",
            "galaxy_map_settle": "",
            "dock_timeout": "",
        }
        self.app._controls = object()
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_sleeper = lambda: lambda _: None
        self.app._make_watcher = lambda: object()
        self.app._run_in_thread = lambda fn: fn()

        def fake_haul_loop(runtime, *, route, **kwargs):
            captured["route"] = route
            return RoutineResult(
                action="haul_loop",
                dispatch=ActionDispatchResult(action="haul_loop", status="ok"),
            )

        with patch(
            "edcr.control_room.routines_haul.haul_loop_two_way", new=fake_haul_loop
        ):
            self.app._dispatch_haul_loop()

        self.assertEqual(captured["route"].station_1.station, "Mystery Base")
        self.assertEqual(captured["route"].station_1.system, "Sol")
        self.assertFalse(captured["route"].station_1.manual_landing)
        self.assertIn(
            "Station 1 defaulting to current station", "\n".join(self.app.logged)
        )

    def test_haul_dispatch_allows_empty_station_2_buying(self) -> None:
        captured: dict[str, object] = {}

        self.app._ship.status = "in_station"
        self.app._ship.station = "Pawelczyk Dock"
        self.app._ship.system = "Sol"
        self.app._haul_params = {
            "station_1_buying": "Aluminium",
            "station_1": "Pawelczyk Dock",
            "station_1_system": "Sol",
            "station_2_buying": "",
            "station_2": "Trevithick Dock",
            "station_2_system": "Achenar",
            "galaxy_map_settle": "",
            "dock_timeout": "",
        }
        self.app._controls = object()
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_sleeper = lambda: lambda _: None
        self.app._make_watcher = lambda: object()
        self.app._run_in_thread = lambda fn: fn()

        def fake_haul_loop(runtime, *, route, **kwargs):
            captured["route"] = route
            return RoutineResult(
                action="haul_loop",
                dispatch=ActionDispatchResult(action="haul_loop", status="ok"),
            )

        with patch(
            "edcr.control_room.routines_haul.haul_loop_two_way", new=fake_haul_loop
        ):
            self.app._dispatch_haul_loop()

        self.assertEqual(captured["route"].station_2.buy_commodity, "")
        self.assertIn(
            "station 2 [cyan]Trevithick Dock[/]: [dim]no buy[/]",
            "\n".join(self.app.logged),
        )

    def test_haul_load_dispatches_from_config_file(self) -> None:
        captured: dict[str, object] = {}
        config_path = Path(self.tmpdir.name) / "haul-profile.toml"
        config_path.write_text(
            """
[haul]
galaxy_map_settle = 4.5
dock_timeout = 900.0

[haul.station_1]
buying = "Aluminium"
name = "Pawelczyk Dock"
system = "Sol"

[haul.station_2]
buying = "Bertrandite"
name = "Trevithick Dock"
system = "Achenar"
manual_landing = true
""".strip(),
            encoding="utf-8",
        )

        self.app._ship.status = "in_supercruise"
        self.app._controls = object()
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_sleeper = lambda: lambda _: None
        self.app._make_watcher = lambda: object()
        self.app._run_in_thread = lambda fn: fn()

        def fake_haul_loop(runtime, *, route, **kwargs):
            captured["runtime"] = runtime
            captured["route"] = route
            return RoutineResult(
                action="haul_loop",
                dispatch=ActionDispatchResult(action="haul_loop", status="ok"),
            )

        with patch(
            "edcr.control_room.routines_haul.haul_loop_two_way", new=fake_haul_loop
        ):
            self.app._cmd_haul(
                f"load {config_path}", raw_command=f"haul load {config_path}"
            )

        self.assertEqual(captured["route"].station_1.buy_commodity, "Aluminium")
        self.assertEqual(captured["route"].station_2.buy_commodity, "Bertrandite")
        self.assertEqual(captured["runtime"].timing.galaxy_map_settle_s, 4.5)
        self.assertEqual(captured["runtime"].timing.dock_timeout_s, 900.0)
        self.assertTrue(captured["route"].station_2.manual_landing)
        self.assertEqual(
            self.app._saved_state.history[-1].raw, f"haul load {config_path}"
        )
        self.assertIn("Loaded haul config", "\n".join(self.app.logged))

    def test_haul_load_without_path_uses_default_haul_toml(self) -> None:
        captured_paths: list[Path] = []

        def fake_load(path=DEFAULT_HAUL_CONFIG_PATH):
            captured_paths.append(Path(path))
            return {
                "station_1_buying": "Aluminium",
                "station_1": "Pawelczyk Dock",
                "station_1_system": "Sol",
                "station_1_manual_landing": "false",
                "station_2_buying": "Bertrandite",
                "station_2": "Trevithick Dock",
                "station_2_system": "Achenar",
                "station_2_manual_landing": "false",
                "galaxy_map_settle": "2.0",
                "dock_timeout": "1200.0",
            }

        self.app._controls = object()
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_sleeper = lambda: lambda _: None
        self.app._make_watcher = lambda: object()
        self.app._run_in_thread = lambda fn: fn()

        def fake_haul_loop(runtime, *, route, **kwargs):
            return RoutineResult(
                action="haul_loop",
                dispatch=ActionDispatchResult(action="haul_loop", status="ok"),
            )

        with (
            patch("edcr.control_room.routines_haul.load_haul_config", new=fake_load),
            patch(
                "edcr.control_room.routines_haul.haul_loop_two_way",
                new=fake_haul_loop,
            ),
        ):
            self.app._cmd_haul("load", raw_command="haul load")

        self.assertEqual(captured_paths, [DEFAULT_HAUL_CONFIG_PATH])

    def test_haul_load_reports_missing_file(self) -> None:
        self.app._controls = object()
        self.app._cmd_haul(
            "load missing-haul.toml", raw_command="haul load missing-haul.toml"
        )

        output = "\n".join(self.app.logged)
        self.assertIn("Haul config file not found", output)

    def test_haul_search_uses_all_at_once_prompt_and_ship_cargo_default(self) -> None:
        self.app._ship.system = "Praea Euq AK-A d25"
        self.app._ship.cargo_capacity = 460
        self.app._controls = object()
        self.app._run_in_thread = lambda fn: fn()

        result = TradeRouteSearchResult(
            system_name="Praea Euq AK-A d25",
            query_url="https://inara.cz/elite/market-traderoutes/?ps1=Praea+Euq+AK-A+d25",
            searched_at="2026-06-22T11:00:00Z",
            routes=(
                TradeRoute(
                    index=1,
                    from_station="Savitskaya Orbital",
                    from_system="TSONGORIS",
                    to_station="Scully-Power Station",
                    to_system="IX",
                    route_distance="33.08 Ly",
                    profit_per_unit="45,485 Cr",
                    profit_per_hour="88,275,035 Cr",
                    updated="4 hours ago",
                ),
            ),
        )

        with (
            patch(
                "edcr.control_room.routines_haul.search_trade_routes",
                return_value=result,
            ),
            patch(
                "edcr.control_room.routines_haul.save_haul_search_config"
            ) as save_defaults,
        ):
            self.app._cmd_haul("search", raw_command="haul search")
            self.assertEqual(self.app._prompt_state.haul_prompt_mode, "search")
            self.assertEqual(self.app._haul_prompt_step, "search_edit")
            self.assertIn(
                "near_system='Praea Euq AK-A d25'", self.app._command_input.value
            )
            self.assertIn("cargo_capacity=460", self.app._command_input.value)
            self.app._handle_haul_prompt(self.app._command_input.value)

        self.assertEqual(self.app._trade_routes.system_name, "Praea Euq AK-A d25")
        self.assertEqual(len(self.app._trade_routes.routes), 1)
        self.assertFalse(self.app._trade_routes.loading)
        self.assertIsNone(self.app._trade_routes.error)
        self.assertTrue(self.app._trade_route_picker_open)
        self.assertEqual(self.app._selected_trade_route_index, 1)
        self.assertEqual(self.app._saved_state.history[-1].params["mode"], "search")
        self.assertEqual(
            self.app._saved_state.history[-1].params["near_system"],
            "Praea Euq AK-A d25",
        )
        self.assertEqual(
            self.app._saved_state.history[-1].params["cargo_capacity"], "460"
        )
        save_defaults.assert_called_once()
        self.assertIn("max_route_distance_ly", save_defaults.call_args.args[0])
        self.assertEqual(save_defaults.call_args.kwargs["exclude"], ("cargo_capacity",))
        self.assertIn("Loaded 1 Inara route(s)", "\n".join(self.app.logged))

    def test_haul_search_accepts_any_for_max_station_distance(self) -> None:
        self.app._ship.system = "Ix"
        self.app._ship.cargo_capacity = 460
        self.app._controls = object()
        self.app._run_in_thread = lambda fn: fn()

        result = TradeRouteSearchResult(
            system_name="Ix",
            query_url="https://inara.cz/elite/market-traderoutes/?ps1=Ix&pi9=0",
            searched_at="2026-06-27T14:00:00Z",
            routes=(),
        )

        with (
            patch(
                "edcr.control_room.routines_haul.search_trade_routes",
                return_value=result,
            ),
            patch(
                "edcr.control_room.routines_haul.save_haul_search_config"
            ) as save_defaults,
        ):
            self.app._cmd_haul("search", raw_command="haul search")
            self.app._handle_haul_prompt(
                "near_system=Ix cargo_capacity=460 max_route_distance_ly=500 "
                "max_price_age_hours=8 min_landing_pad=large max_station_distance_ls=any "
                "use_surface_stations=no min_supply=5000 min_demand=5000 "
                "include_round_trips=true order_by=best_profit_per_hour_estimate"
            )

        self.assertEqual(
            self.app._saved_state.history[-1].params["max_station_distance_ls"],
            "any",
        )
        self.assertEqual(
            save_defaults.call_args.args[0]["max_station_distance_ls"],
            "any",
        )
        self.assertIn(
            "Max. station distance (Ls): [cyan]Any[/]", "\n".join(self.app.logged)
        )

    def test_haul_search_accepts_a_decimal_route_distance_saved_by_the_web_page(
        self,
    ) -> None:
        self.app._ship.system = "Ix"
        self.app._ship.cargo_capacity = 460
        self.app._controls = object()
        self.app._run_in_thread = lambda fn: fn()

        result = TradeRouteSearchResult(
            system_name="Ix",
            query_url="https://inara.cz/elite/market-traderoutes/?ps1=Ix&pi2=17.2",
            searched_at="2026-11-09T21:00:00Z",
            routes=(),
        )

        with (
            patch(
                "edcr.control_room.routines_haul.search_trade_routes",
                return_value=result,
            ),
            patch("edcr.control_room.routines_haul.save_haul_search_config"),
        ):
            self.app._cmd_haul("search", raw_command="haul search")
            self.app._handle_haul_prompt(
                "near_system=Ix cargo_capacity=460 max_route_distance_ly=17.2 "
                "max_price_age_hours=8 min_landing_pad=large max_station_distance_ls=1000 "
                "use_surface_stations=no min_supply=5000 min_demand=5000 "
                "include_round_trips=true order_by=best_profit_per_hour_estimate"
            )

        self.assertEqual(
            self.app._saved_state.history[-1].params["max_route_distance_ly"], "17.2"
        )
        self.assertNotIn("must be a number", "\n".join(self.app.logged))

    def test_haul_search_reports_missing_system_when_current_unknown(self) -> None:
        self.app._controls = object()

        self.app._cmd_haul("search", raw_command="haul search")

        self.assertIn("haul search needs a system name", "\n".join(self.app.logged))

    def test_haul_search_home_uses_saved_home_system(self) -> None:
        self.app._config = replace(
            self.app._config,
            control_room=replace(
                self.app._config.control_room,
                home_system="Achenar",
            ),
        )

        self.app._cmd_haul("search home", raw_command="haul search home")

        self.assertEqual(self.app._prompt_state.haul_prompt_mode, "search")
        self.assertEqual(self.app._haul_prompt_step, "search_edit")
        self.assertIn("near_system=Achenar", self.app._command_input.value)
        self.assertEqual(
            self.app._prompt_state.haul_prompt_raw_command, "haul search home"
        )

    def test_haul_search_home_requires_saved_home_system(self) -> None:
        self.app._cmd_haul("search home", raw_command="haul search home")

        self.assertIn("Home system is not set", "\n".join(self.app.logged))
        self.assertNotEqual(self.app._prompt_state.haul_prompt_mode, "search")

    def test_haul_search_url_fetches_directly(self) -> None:
        self.app._controls = object()
        self.app._run_in_thread = lambda fn: fn()

        result = TradeRouteSearchResult(
            system_name="Praea Euq AK-A d25",
            query_url="https://inara.cz/elite/market-traderoutes/?ps1=Praea+Euq+AK-A+d25&pi10=460",
            searched_at="2026-06-22T11:00:00Z",
            routes=(
                TradeRoute(
                    index=1,
                    from_station="Savitskaya Orbital",
                    from_system="TSONGORIS",
                    to_station="Scully-Power Station",
                    to_system="IX",
                ),
            ),
        )
        url = (
            "https://inara.cz/elite/market-traderoutes/?ps1=Praea+Euq+AK-A+d25"
            "&pi10=460&pi2=500&pi5=8&pi3=3&pi9=500&pi4=1&pi7=5000&pi12=5000&pi8=1&pi14=0&pi15=0&pi1=4"
        )

        with (
            patch(
                "edcr.control_room.routines_haul.search_trade_routes",
                return_value=result,
            ),
            patch(
                "edcr.control_room.routines_haul.save_haul_search_config"
            ) as save_defaults,
        ):
            self.app._cmd_haul(
                f"search url {url}", raw_command=f"haul search url {url}"
            )

        self.assertEqual(self.app._trade_routes.system_name, "Praea Euq AK-A d25")
        self.assertTrue(self.app._trade_route_picker_open)
        self.assertEqual(self.app._saved_state.history[-1].params["mode"], "search")
        self.assertEqual(
            self.app._saved_state.history[-1].params["near_system"],
            "Praea Euq AK-A d25",
        )
        self.assertEqual(
            self.app._saved_state.history[-1].params["order_by"],
            "best_profit_per_hour_estimate",
        )
        self.assertEqual(
            save_defaults.call_args.args[0]["max_route_distance_ly"], "500"
        )

    def test_haul_route_loads_trade_route_into_haul_prompt(self) -> None:
        self.app._trade_routes = TradeRoutesData(
            system_name="Praea Euq AK-A d25",
            routes=[
                TradeRoute(
                    index=2,
                    from_station="Savitskaya Orbital",
                    from_system="TSONGORIS",
                    to_station="Nyberg Vision",
                    to_system="NJOKUJINUN",
                    source_buy_commodity="Beryllium",
                    target_buy_commodity="Bauxite",
                )
            ],
        )

        self.app._cmd_haul("route 2", raw_command="haul route 2")

        self.assertEqual(self.app._haul_prompt_step, "station_1_buying")
        self.assertEqual(self.app._command_input.value, "Beryllium")
        self.assertEqual(
            self.app._prompt_state.haul_prompt_defaults["station_2_buying"], "Bauxite"
        )
        self.assertEqual(
            self.app._prompt_state.haul_prompt_defaults["station_1"],
            "Savitskaya Orbital",
        )
        self.assertEqual(
            self.app._prompt_state.haul_prompt_defaults["station_2"], "Nyberg Vision"
        )

    def test_haul_start_dispatches_selected_trade_route(self) -> None:
        route = TradeRoute(
            index=2,
            from_station="Savitskaya Orbital",
            from_system="TSONGORIS",
            to_station="Nyberg Vision",
            to_system="NJOKUJINUN",
            source_buy_commodity="Beryllium",
            target_buy_commodity="Bauxite",
            profit_per_trip="43.1m",
            from_manual_landing=True,
        )
        self.app._trade_routes = TradeRoutesData(
            system_name="Praea Euq AK-A d25",
            routes=[route],
        )
        self.app._selected_trade_route_index = 2

        with patch("edcr.control_room.routines_haul.dispatch_haul_loop") as dispatch:
            self.app._cmd_haul("start", raw_command="haul start")

        dispatch.assert_called_once()
        self.assertEqual(self.app._haul_params["station_1_buying"], "Beryllium")
        self.assertEqual(self.app._haul_params["station_1"], "Savitskaya Orbital")
        self.assertEqual(self.app._haul_params["station_2"], "Nyberg Vision")
        self.assertEqual(self.app._haul_params["route_profit_per_trip"], "43.1m")
        self.assertEqual(self.app._haul_params["station_1_manual_landing"], "true")
        self.assertEqual(self.app._haul_params["station_2_manual_landing"], "false")
        self.assertEqual(self.app._saved_state.selected_trade_route, route)

    def test_haul_track_counts_a_hand_flown_run_without_starting_a_routine(
        self,
    ) -> None:
        self.app._trade_routes = TradeRoutesData(
            system_name="Sol",
            routes=[
                TradeRoute(
                    index=1,
                    from_station="Pawelczyk Dock",
                    from_system="Sol",
                    to_station="Hutton Orbital",
                    to_system="Alpha Centauri",
                    source_buy_commodity="Aluminium",
                    target_buy_commodity="Bertrandite",
                    profit_per_trip="250,000 Cr",
                )
            ],
        )
        self.app._selected_trade_route_index = 1
        self.app._ship.status = "in_station"
        self.app._ship.station = "Pawelczyk Dock"
        self.app._ship.system = "Sol"
        self.app._time_fn = lambda: 100.0

        def no_routine(**kwargs: object) -> None:
            raise AssertionError("track only must not start a routine")

        self.app._start_delayed_routine = no_routine
        self.app._cmd_haul("track", raw_command="haul track")

        stats = self.app._haul_stats
        self.assertTrue(stats.active)
        self.assertTrue(stats.tracking)
        phases: list[tuple[object, object]] = []

        def step(ev: dict[str, object], station_before: str | None) -> None:
            self.app._handle_haul_event(ev, station_before=station_before)
            phases.append(
                (
                    self.app._runtime_state.haul_phase,
                    self.app._runtime_state.haul_phase_station_index,
                )
            )

        step(
            {"event": "MarketBuy", "TotalCost": 100_000, "Count": 128}, "Pawelczyk Dock"
        )
        self.app._ship.station = None
        step({"event": "Undocked", "StationName": "Pawelczyk Dock"}, "Pawelczyk Dock")
        step({"event": "StartJump", "JumpType": "Hyperspace"}, None)
        step({"event": "FSDJump", "StarSystem": "Alpha Centauri"}, None)
        step({"event": "Docked", "StationName": "Hutton Orbital"}, None)
        step({"event": "MarketSell", "TotalSale": 250_000}, "Hutton Orbital")
        step(
            {"event": "MarketBuy", "TotalCost": 50_000, "Count": 128}, "Hutton Orbital"
        )
        step({"event": "Undocked", "StationName": "Hutton Orbital"}, "Hutton Orbital")
        step({"event": "Docked", "StationName": "Pawelczyk Dock"}, None)
        step({"event": "MarketSell", "TotalSale": 200_000}, "Pawelczyk Dock")

        self.assertEqual(
            phases,
            [
                ("buy", 1),
                ("depart", 1),
                ("transit", 2),
                ("transit", 2),
                ("sell", 2),
                ("sell", 2),
                ("buy", 2),
                ("depart", 2),
                ("sell", 1),
                ("sell", 1),
            ],
        )
        self.assertEqual(stats.completed_runs, 1)
        self.assertEqual(stats.last_run_profit, 300_000)
        from edcr.haul_history import load_runs

        rows, _ = load_runs(self.app._config.control_room.haul_runs_file)
        self.assertEqual(rows[-1]["mode"], "tracked")

        self.app._dispatch_command("stop")

        self.assertFalse(stats.active)
        self.assertFalse(stats.tracking)
        self.assertIsNone(self.app._runtime_state.haul_phase)

    def test_every_routine_stop_ends_haul_tracking(self) -> None:
        self.app._trade_routes = TradeRoutesData(
            system_name="Sol",
            routes=[
                TradeRoute(
                    index=1,
                    from_station="Pawelczyk Dock",
                    from_system="Sol",
                    to_station="Hutton Orbital",
                    to_system="Alpha Centauri",
                    source_buy_commodity="Aluminium",
                    target_buy_commodity="",
                )
            ],
        )
        self.app._selected_trade_route_index = 1
        for mode in ("now", "after_run", "toggle"):
            self.app._cmd_haul("track", raw_command="haul track")
            self.assertTrue(self.app._haul_stats.tracking)

            self.app._cancel_active_routine("Web stop", stop_mode=mode)

            self.assertFalse(self.app._haul_stats.active, mode)
            self.assertFalse(self.app._haul_stats.tracking, mode)

    def test_haul_track_replays_a_real_hand_flown_journal(self) -> None:
        # Three loops from a real journal, cut down to the haul events and fields (no commander or chat data).
        from datetime import datetime

        fixture = (
            Path(__file__).resolve().parent
            / "fixtures"
            / "journal"
            / "two_way_haul_hand_flown.jsonl"
        )
        events = [
            json.loads(line)
            for line in fixture.read_text(encoding="utf-8").splitlines()
        ]
        clock = [0.0]
        self.app._time_fn = lambda: clock[0]
        self.app._ship.status = "in_station"
        self.app._ship.station = "Chauhan Dock"
        self.app._ship.system = "Crucis Sector FW-W b1-7"
        self.app._haul_params = {
            "station_1_buying": "Beryllium",
            "station_1": "Chauhan Dock",
            "station_1_system": "Crucis Sector FW-W b1-7",
            "station_2_buying": "Insulating Membrane",
            "station_2": "Sitterly Enterprise",
            "station_2_system": "Crucis Sector FW-W b1-7",
            "mode": "track",
        }
        self.app._facade.dispatch_haul_loop(skip_delay=True, raw_command="haul track")

        phases: list[str] = []
        for ev in events:
            clock[0] = datetime.fromisoformat(
                ev["timestamp"].replace("Z", "+00:00")
            ).timestamp()
            self.app._handle_event(ev)
            phase = f"{self.app._runtime_state.haul_phase}{self.app._runtime_state.haul_phase_station_index}"
            if not phases or phases[-1] != phase:
                phases.append(phase)

        loop = [
            "buy1",
            "depart1",
            "transit2",
            "sell2",
            "buy2",
            "depart2",
            "transit1",
            "sell1",
        ]
        self.assertEqual(phases, loop * 3)
        stats = self.app._haul_stats
        self.assertEqual(
            (stats.completed_runs, stats.accumulated_profit, stats.cargo_moved_t),
            (3, 151_505_250, 6_822),
        )
        from edcr.haul_history import load_runs

        rows, _ = load_runs(self.app._config.control_room.haul_runs_file)
        self.assertEqual(
            [
                (row["mode"], row["status"], row["profit"], round(row["duration_s"]))
                for row in rows
            ],
            [
                ("tracked", "completed", 50_503_266, 599),
                ("tracked", "completed", 50_500_992, 712),
                ("tracked", "completed", 50_500_992, 607),
            ],
        )

    def test_haul_track_refuses_while_a_routine_runs(self) -> None:
        self.app._haul_params = {
            "station_1_buying": "Aluminium",
            "station_1": "Pawelczyk Dock",
            "station_1_system": "Sol",
            "station_2_buying": "Bertrandite",
            "station_2": "Hutton Orbital",
            "station_2_system": "Alpha Centauri",
            "mode": "track",
        }
        self.app._routine_active = True
        refusals: list[str] = []
        self.app._refuse_busy = refusals.append

        self.app._facade.dispatch_haul_loop(skip_delay=True, raw_command="haul track")

        self.assertEqual(len(refusals), 1)
        self.assertFalse(self.app._haul_stats.active)

    def test_haul_dispatch_passes_manual_landing_flags(self) -> None:
        captured: dict[str, object] = {}

        self.app._ship.status = "in_station"
        self.app._haul_params = {
            "station_1_buying": "Aluminium",
            "station_1": "Pawelczyk Dock",
            "station_1_system": "Sol",
            "station_1_manual_landing": "false",
            "station_2_buying": "Bertrandite",
            "station_2": "Trevithick Dock",
            "station_2_system": "Achenar",
            "station_2_manual_landing": "true",
            "galaxy_map_settle": "",
            "dock_timeout": "",
        }
        self.app._controls = object()
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_sleeper = lambda: lambda _: None
        self.app._make_watcher = lambda: object()
        self.app._run_in_thread = lambda fn: fn()

        def fake_haul_loop(runtime, *, route, **kwargs):
            captured["route"] = route
            return RoutineResult(
                action="haul_loop",
                dispatch=ActionDispatchResult(action="haul_loop", status="ok"),
            )

        with patch(
            "edcr.control_room.routines_haul.haul_loop_two_way", new=fake_haul_loop
        ):
            self.app._dispatch_haul_loop()

        self.assertFalse(captured["route"].station_1.manual_landing)
        self.assertTrue(captured["route"].station_2.manual_landing)
        self.assertIn("station 2 landing: [cyan]manual[/]", "\n".join(self.app.logged))

    def test_multi_leg_haul_dispatch_loads_route_and_starts_routine(self) -> None:
        captured: dict[str, object] = {}
        definition = type(
            "_Def",
            (),
            {
                "route_name": "Fixture route",
                "total_legs": 2,
                "source_provider": "spansh",
            },
        )()

        self.app._controls = object()
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_sleeper = lambda: lambda _: None
        self.app._make_watcher = lambda: object()
        self.app._run_in_thread = lambda fn: fn()

        def fake_multi_leg_haul(runtime, **kwargs):
            captured["kwargs"] = kwargs
            return RoutineResult(
                action="multi_leg_haul",
                dispatch=ActionDispatchResult(action="multi_leg_haul", status="ok"),
            )

        with (
            patch(
                "edcr.control_room.routines_haul.load_multi_leg_haul_definition",
                return_value=definition,
            ),
            patch(
                "edcr.control_room.routines_haul.multi_leg_haul",
                new=fake_multi_leg_haul,
            ),
        ):
            self.app._cmd_multi_leg_haul(
                "fixture.json", raw_command="multi_leg_haul fixture.json"
            )

        self.assertEqual(captured["kwargs"]["definition"], definition)
        self.assertEqual(self.app._active_routine_name, "multi_leg_haul")
        self.assertIn("Starting multi-leg haul:", "\n".join(self.app.logged))

    def test_multi_leg_haul_requires_source_argument(self) -> None:
        self.app._controls = object()
        self.app._cmd_multi_leg_haul("", raw_command="multi_leg_haul")

        self.assertIn("Usage: multi_leg_haul", "\n".join(self.app.logged))

    def test_haul_confirm_no_cancels_launch(self) -> None:
        self.app.query_one = lambda *args, **kwargs: _InputStub()  # type: ignore[method-assign]
        self.app._haul_confirm_buy_station = "Mystery Base"

        self.app._handle_haul_confirm_prompt("no")

        self.assertEqual(self.app._haul_confirm_buy_station, "")
        self.assertIn("Haul launch cancelled", "\n".join(self.app.logged))

    def test_record_history_entry_trims_to_configured_limit(self) -> None:
        self.app._config = self.app._config.__class__(
            paths=self.app._config.paths,
            controls=self.app._config.controls,
            runtime=self.app._config.runtime,
            timing=self.app._config.timing,
            control_room=ControlRoomConfig(
                state_file=self.app._config.control_room.state_file,
                haul_runs_file=self.app._config.control_room.haul_runs_file,
                recent_markets_file=self.app._config.control_room.recent_markets_file,
                history_limit=2,
                activity_log_max_lines=self.app._config.control_room.activity_log_max_lines,
                command_delay_seconds=self.app._config.control_room.command_delay_seconds,
            ),
        )

        self.app._record_history_entry(
            CommandHistoryEntry(raw="dock", command="dock", timestamp="1")
        )
        self.app._record_history_entry(
            CommandHistoryEntry(raw="jump", command="jump", timestamp="2")
        )
        self.app._record_history_entry(
            CommandHistoryEntry(raw="undock", command="undock", timestamp="3")
        )

        self.assertEqual(
            [entry.raw for entry in self.app._saved_state.history], ["jump", "undock"]
        )
        self.assertEqual(self.app._history, ["jump", "undock"])

    def test_saved_haul_defaults_use_explicit_default_haul(self) -> None:
        self.app._saved_state.default_haul = {
            "station_1_buying": "Aluminium",
            "station_2": "Hutton Orbital",
            "galaxy_map_settle": "5.0",
        }
        self.app._ship.station = "Jameson Memorial"
        self.app._ship.system = "Shinrarta Dezhra"

        defaults = self.app._saved_haul_defaults()

        self.assertEqual(defaults["station_1_buying"], "Aluminium")
        self.assertEqual(defaults["station_2"], "Hutton Orbital")
        self.assertEqual(defaults["station_1"], "Jameson Memorial")
        self.assertEqual(defaults["station_1_system"], "Shinrarta Dezhra")
        self.assertEqual(defaults["galaxy_map_settle"], "5.0")

    def test_saved_haul_defaults_seed_can_clear_saved_text(self) -> None:
        self.app._saved_state.default_haul = {
            "station_1_buying": "Aluminium",
            "station_2_buying": "Bertrandite",
        }

        defaults = self.app._saved_haul_defaults({"station_2_buying": ""})

        self.assertEqual(defaults["station_1_buying"], "Aluminium")
        self.assertEqual(defaults["station_2_buying"], "")

    def test_start_haul_prompt_prefills_existing_answers_into_input(self) -> None:
        input_stub = _InputStub()
        self.app.query_one = lambda *args, **kwargs: input_stub  # type: ignore[method-assign]
        self.app._saved_state.default_haul = {
            "station_1_buying": "Aluminium",
            "station_1": "Pawelczyk Dock",
        }

        self.app._start_haul_prompt(
            commodity="",
            prompt_for_commodity=True,
            raw_command="haul",
        )

        self.assertEqual(self.app._haul_prompt_step, "station_1_buying")
        self.assertEqual(input_stub.value, "Aluminium")
        self.assertEqual(input_stub.cursor_position, len("Aluminium"))

    def test_haul_prompt_blank_input_clears_prefilled_station_2_buying(self) -> None:
        input_stub = _InputStub()
        self.app.query_one = lambda *args, **kwargs: input_stub  # type: ignore[method-assign]

        self.app._start_haul_prompt(
            commodity="",
            prompt_for_commodity=True,
            seed={
                "station_1_buying": "Aluminium",
                "station_1": "Pawelczyk Dock",
                "station_1_system": "Sol",
                "station_1_manual_landing": "false",
                "station_2_buying": "Bertrandite",
                "station_2": "Trevithick Dock",
                "station_2_system": "Achenar",
            },
            raw_command="haul",
        )

        self.assertEqual(input_stub.value, "Aluminium")
        self.app._handle_haul_prompt("Aluminium")
        self.assertEqual(input_stub.value, "Pawelczyk Dock")
        self.app._handle_haul_prompt("Pawelczyk Dock")
        self.assertEqual(input_stub.value, "Sol")
        self.app._handle_haul_prompt("Sol")
        self.assertEqual(self.app._haul_prompt_step, "station_1_manual_landing")
        self.app._handle_haul_prompt("no")
        self.assertEqual(input_stub.value, "Bertrandite")

        self.app._handle_haul_prompt("")

        self.assertEqual(self.app._haul_params["station_2_buying"], "")
        self.assertEqual(self.app._haul_prompt_step, "station_2")
        self.assertEqual(input_stub.value, "Trevithick Dock")

    def test_filtered_resume_entries_uses_prefix_match(self) -> None:
        self.app._saved_state.history = [
            CommandHistoryEntry(raw="dock", command="dock", timestamp="1"),
            CommandHistoryEntry(raw="dest Sol", command="dest", timestamp="2"),
            CommandHistoryEntry(raw="dest Colonia", command="dest", timestamp="3"),
            CommandHistoryEntry(raw="sell Aluminium", command="sell", timestamp="4"),
        ]

        self.app._resume_filter = "dest "
        labels = [item.label for item in self.app._filtered_resume_entries()]

        self.assertEqual(len(labels), 2)
        self.assertIn("dest Colonia", labels[0])
        self.assertIn("dest Sol", labels[1])

    def test_filtered_resume_entries_empty_filter_returns_full_history(self) -> None:
        self.app._saved_state.history = [
            CommandHistoryEntry(raw="dock", command="dock", timestamp="1"),
            CommandHistoryEntry(raw="jump", command="jump", timestamp="2"),
        ]

        self.app._resume_filter = ""
        raws = [item.entry.raw for item in self.app._filtered_resume_entries()]

        self.assertEqual(raws, ["jump", "dock"])

    def test_log_lines_use_fold_wrap(self) -> None:
        line = _build_log_text("A" * 200, timestamp="2026-06-30T16:44:02Z")

        self.assertFalse(line.no_wrap)
        self.assertEqual(line.overflow, "fold")
        self.assertTrue(line.plain.startswith("16:44:02  "))

    def test_log_lines_require_valid_timestamp(self) -> None:
        with self.assertRaisesRegex(ValueError, "must include a timestamp"):
            _build_log_text("hello", timestamp="")

    def test_activity_log_auto_follows_when_not_paused(self) -> None:
        activity = _ActivityLogStub()
        self.app.query_one = lambda selector, widget_type=None: activity  # type: ignore[method-assign]

        ControlRoomApp._log(self.app, "hello")

        self.assertNotIn("scroll_end", activity.writes[-1])
        self.assertEqual(activity.border_title, "ACTIVITY")

    def test_activity_log_title_reflects_paused_auto_follow(self) -> None:
        activity = _ActivityLogStub()
        self.app.query_one = lambda selector, widget_type=None: activity  # type: ignore[method-assign]
        activity.auto_scroll = False

        self.app._refresh_activity_title()

        self.assertEqual(activity.border_title, "ACTIVITY • AUTO-FOLLOW PAUSED")

    def test_cargo_summary_lines_limits_to_top_three(self) -> None:
        lines = _cargo_summary_lines(
            [
                {"Name": "gold", "Name_Localised": "Gold", "Count": 4},
                {"Name": "silver", "Name_Localised": "Silver", "Count": 10},
                {"Name": "palladium", "Name_Localised": "Palladium", "Count": 6},
                {"Name": "bertrandite", "Name_Localised": "Bertrandite", "Count": 2},
            ]
        )

        self.assertEqual(
            lines,
            [
                "10t Silver",
                "6t Palladium",
                "4t Gold",
            ],
        )

    def test_haul_stats_track_clean_cycle_profit_and_time(self) -> None:
        self.app._tts = _FakeTTS()
        apply_ship_event(
            self.app._ship,
            {
                "event": "Loadout",
                "Ship": "panthermkii",
                "ShipID": 9,
                "ShipName": "Hauler",
                "ShipIdent": "HL-09",
                "CargoCapacity": 1137,
                "MaxJumpRange": 29.390415,
                "UnladenMass": 1753.6,
                "FuelCapacity": {"Main": 128.0, "Reserve": 1.11},
                "Modules": [
                    {
                        "Slot": "FrameShiftDrive",
                        "Item": "int_hyperdrive_overcharge_size7_class5",
                    }
                ],
            },
        )
        self.app._ship.status = "in_station"
        self.app._ship.station = "Pawelczyk Dock"
        self.app._ship.credits = 1_000_000
        self.app._time_fn = lambda: 100.0
        self.app._start_haul_stats(
            tracking=False,
            station_1_buying="Aluminium",
            station_2_buying="Bertrandite",
            station_1="Pawelczyk Dock",
            station_2="Hutton Orbital",
            expected_profit_per_trip_text="250,000 Cr",
        )

        self.assertTrue(self.app._haul_stats.waiting_for_station_1_departure)
        self.assertEqual(self.app._haul_stats.current_run_started_at, 100.0)
        self.assertEqual(self.app._haul_stats.expected_profit_per_trip, 250_000)

        self.app._handle_haul_event(
            {"event": "MarketBuy", "TotalCost": 75_000, "Count": 96},
            station_before="Pawelczyk Dock",
        )
        self.assertEqual(self.app._haul_stats.current_run_profit, -75_000)
        self.assertEqual(self.app._haul_stats.cargo_moved_t, 96)
        self.app._handle_haul_event(
            {"event": "MarketBuy", "TotalCost": 25_000, "Count": 32},
            station_before="Pawelczyk Dock",
        )
        self.assertEqual(self.app._haul_stats.current_run_profit, -100_000)
        self.assertEqual(self.app._haul_stats.cargo_moved_t, 128)
        self.assertIsNone(self.app._haul_stats.current_run_started_at)

        self.app._time_fn = lambda: 110.0
        self.app._handle_haul_event(
            {"event": "Undocked"}, station_before="Pawelczyk Dock"
        )
        self.assertTrue(self.app._haul_stats.clean_run_active)
        self.assertEqual(self.app._haul_stats.current_run_started_at, 110.0)
        self.assertEqual(self.app._haul_stats.current_run_profit, -100_000)

        self.app._time_fn = lambda: 150.0
        self.app._handle_haul_event(
            {"event": "MarketSell", "TotalSale": 250_000},
            station_before="Hutton Orbital",
        )
        self.assertEqual(self.app._haul_stats.current_run_profit, 150_000)

        self.app._time_fn = lambda: 200.0
        self.app._handle_haul_event(
            {"event": "MarketBuy", "TotalCost": 250_000, "Count": 64},
            station_before="Hutton Orbital",
        )
        self.assertEqual(self.app._haul_stats.current_run_profit, -100_000)
        self.assertEqual(self.app._haul_stats.cargo_moved_t, 192)

        self.app._time_fn = lambda: 310.0
        self.app._handle_haul_event(
            {"event": "Docked", "StationName": "Pawelczyk Dock"}, station_before=None
        )
        self.assertTrue(self.app._haul_stats.docked_back_at_station_1)
        self.assertEqual(self.app._haul_stats.current_run_elapsed_s, 200.0)

        self.app._time_fn = lambda: 315.0
        self.app._handle_haul_event(
            {"event": "MarketSell", "TotalSale": 400_000},
            station_before="Pawelczyk Dock",
        )
        self.assertEqual(self.app._haul_stats.completed_runs, 1)
        self.assertEqual(self.app._haul_stats.last_run_profit, 300_000)
        from edcr.haul_history import load_runs

        rows, skipped = load_runs(self.app._config.control_room.haul_runs_file)
        self.assertEqual(skipped, 0)
        self.assertEqual((rows[-1]["cost"], rows[-1]["revenue"]), (350_000, 650_000))
        self.assertEqual(rows[-1]["mode"], "assisted")
        self.assertEqual(
            rows[-1]["ship"],
            {
                "id": 9,
                "type": "panthermkii",
                "name": "Hauler",
                "ident": "HL-09",
                "cargo_capacity": 1137,
                "max_jump_range_ly": 29.390415,
                "laden_jump_range_ly": 17.2,
            },
        )
        self.assertEqual(rows[-1]["profit"], self.app._haul_stats.last_run_profit)
        self.assertEqual(self.app._haul_stats.last_run_profit_delta, 50_000)
        self.assertEqual(self.app._haul_stats.accumulated_profit, 300_000)
        self.assertEqual(self.app._haul_stats.last_run_elapsed_s, 200.0)
        self.assertIsNone(self.app._haul_stats.current_run_started_at)
        self.assertTrue(self.app._haul_stats.waiting_for_station_1_departure)
        self.assertIn(
            (
                AnnouncementId.ROUTE_COMPLETE,
                {"cycle_count": 1, "total_profit_short": "300 thousand credits"},
            ),
            self.app._tts.calls,
        )
        self.assertIn(
            (
                AnnouncementId.ROUTE_PROFIT_DELTA,
                {"comparison_text": "50 thousand credits more"},
            ),
            self.app._tts.calls,
        )
        self.assertIn(
            "50 thousand credits more than expected", "\n".join(self.app.logged)
        )

        self.app._time_fn = lambda: 320.0
        self.app._handle_haul_event(
            {"event": "MarketBuy", "TotalCost": 125_000},
            station_before="Pawelczyk Dock",
        )
        self.assertEqual(self.app._haul_stats.current_run_profit, -125_000)

        self.app._handle_haul_event(
            {"event": "Undocked"}, station_before="Pawelczyk Dock"
        )
        self.assertTrue(self.app._haul_stats.clean_run_active)
        self.assertEqual(self.app._haul_stats.current_run_started_at, 320.0)
        self.assertEqual(self.app._haul_stats.current_run_profit, -125_000)

    def test_start_haul_stats_preserves_persisted_session_totals(self) -> None:
        self.app._ship.status = "in_station"
        self.app._ship.station = "Pawelczyk Dock"
        self.app._haul_stats.session_started_at = 25.0
        self.app._haul_stats.session_active = True
        self.app._haul_stats.accumulated_profit = 1_500_000
        self.app._haul_stats.cargo_moved_t = 784
        self.app._haul_stats.completed_runs = 4
        self.app._haul_stats.total_run_elapsed_s = 1200.0
        self.app._haul_stats.last_run_profit = 350_000
        self.app._haul_stats.last_run_elapsed_s = 180.0
        self.app._time_fn = lambda: 100.0

        self.app._start_haul_stats(
            tracking=False,
            station_1_buying="Aluminium",
            station_2_buying="Bertrandite",
            station_1="Pawelczyk Dock",
            station_2="Hutton Orbital",
        )

        self.assertEqual(self.app._haul_stats.session_started_at, 25.0)
        self.assertEqual(self.app._haul_stats.accumulated_profit, 1_500_000)
        self.assertEqual(self.app._haul_stats.cargo_moved_t, 784)
        self.assertEqual(self.app._haul_stats.completed_runs, 4)
        self.assertEqual(self.app._haul_stats.total_run_elapsed_s, 1200.0)
        self.assertEqual(self.app._haul_stats.last_run_profit, 350_000)
        self.assertEqual(self.app._haul_stats.last_run_elapsed_s, 180.0)

    def test_haul_stats_count_station_1_sell_before_clean_departure_in_session_only(
        self,
    ) -> None:
        self.app._ship.status = "in_station"
        self.app._ship.station = "Pawelczyk Dock"
        self.app._time_fn = lambda: 100.0
        self.app._start_haul_stats(
            tracking=False,
            station_1_buying="Aluminium",
            station_2_buying="Bertrandite",
            station_1="Pawelczyk Dock",
            station_2="Hutton Orbital",
        )

        self.app._handle_haul_event(
            {"event": "MarketSell", "TotalSale": 400_000},
            station_before="Pawelczyk Dock",
        )

        self.assertEqual(self.app._haul_stats.current_run_profit, 0)
        self.assertEqual(self.app._haul_stats.accumulated_profit, 400_000)
        self.assertEqual(self.app._haul_stats.completed_runs, 0)
        self.assertIn(
            "Station 1 sale ends a resumed run: profit counts in the session, not as a completed run.",
            "\n".join(self.app.logged),
        )

    def test_stopping_a_haul_keeps_its_totals_until_the_next_haul_starts_from_zero(
        self,
    ) -> None:
        self.app._ship.status = "in_station"
        self.app._ship.station = "Pawelczyk Dock"
        self.app._time_fn = lambda: 100.0
        route = dict(
            station_1_buying="Aluminium",
            station_2_buying="Bertrandite",
            station_1="Pawelczyk Dock",
            station_2="Hutton Orbital",
        )
        self.app._start_haul_stats(tracking=False, **route)
        self.app._handle_haul_event(
            {"event": "Undocked"}, station_before="Pawelczyk Dock"
        )
        self.app._handle_haul_event(
            {"event": "MarketSell", "TotalSale": 250_000},
            station_before="Hutton Orbital",
        )

        self.app._time_fn = lambda: 400.0
        self.app._stop_haul_stats()
        self.assertIn(
            "Haul session: 0 runs, 250,000 Cr in 05:00, average run —",
            "\n".join(self.app.logged),
        )
        self.assertEqual(self.app._haul_stats.accumulated_profit, 250_000)
        self.assertEqual(self.app._saved_state.session_profit, 250_000)

        self.app._time_fn = lambda: 500.0
        self.app._start_haul_stats(tracking=False, **route)
        self.assertEqual(
            (
                self.app._haul_stats.accumulated_profit,
                self.app._haul_stats.session_started_at,
            ),
            (0, 500.0),
        )

    def test_haul_stats_ignore_partial_resume_until_next_clean_departure(self) -> None:
        self.app._ship.status = "in_supercruise"
        self.app._time_fn = lambda: 50.0
        self.app._start_haul_stats(
            tracking=False,
            station_1_buying="Aluminium",
            station_2_buying="Bertrandite",
            station_1="Pawelczyk Dock",
            station_2="Hutton Orbital",
        )

        self.assertTrue(self.app._haul_stats.resumed_mid_run)
        self.assertEqual(self.app._haul_stats.current_run_started_at, 50.0)

        self.app._time_fn = lambda: 200.0
        self.app._handle_haul_event(
            {"event": "MarketSell", "TotalSale": 400_000},
            station_before="Pawelczyk Dock",
        )
        self.assertEqual(self.app._haul_stats.current_run_profit, 0)

        self.app._handle_haul_event(
            {"event": "Docked", "StationName": "Pawelczyk Dock"}, station_before=None
        )
        self.assertTrue(self.app._haul_stats.waiting_for_station_1_departure)
        self.assertFalse(self.app._haul_stats.clean_run_active)
        self.assertEqual(self.app._haul_stats.current_run_elapsed_s, 150.0)
        self.assertEqual(self.app._haul_stats.completed_runs, 0)

        self.app._handle_haul_event(
            {"event": "MarketBuy", "TotalCost": 175_000},
            station_before="Pawelczyk Dock",
        )
        self.assertEqual(self.app._haul_stats.current_run_profit, -175_000)
        self.assertIsNone(self.app._haul_stats.current_run_started_at)

        self.app._time_fn = lambda: 225.0
        self.app._handle_haul_event(
            {"event": "Undocked"}, station_before="Pawelczyk Dock"
        )
        self.assertTrue(self.app._haul_stats.clean_run_active)
        self.assertEqual(self.app._haul_stats.current_run_started_at, 225.0)
        self.assertEqual(self.app._haul_stats.current_run_profit, -175_000)

    def test_stop_haul_stats_announces_session_summary(self) -> None:
        self.app._tts = _FakeTTS()
        self.app._haul_stats.station_1_buying = "Aluminium"
        self.app._haul_stats.completed_runs = 2
        self.app._haul_stats.accumulated_profit = 1_250_000

        self.app._stop_haul_stats()

        self.assertIn(
            (
                AnnouncementId.SESSION_COMPLETE,
                {"cycle_count": 2, "total_profit_short": "1.2 million credits"},
            ),
            self.app._tts.calls,
        )

    def test_handle_event_announces_destination_only(self) -> None:
        self.app._tts = _FakeTTS()

        self.app._handle_event({"event": "FSDTarget", "Name": "Achenar"})

        self.assertIn(
            (AnnouncementId.FSD_TARGET_LOCKED, {"system_name": "Achenar"}),
            self.app._tts.calls,
        )

    def test_handle_event_does_not_announce_undocking_outside_haul(self) -> None:
        self.app._tts = _FakeTTS()
        self.app._ship.station = "Pawelczyk Dock"
        self.app._ship.status = "in_station"

        self.app._handle_event({"event": "Undocked", "StationName": "Pawelczyk Dock"})

        self.assertNotIn((AnnouncementId.UNDOCKING, {}), self.app._tts.calls)

    def test_handle_event_announces_undocking_during_active_haul(self) -> None:
        self.app._tts = _FakeTTS()
        self.app._ship.station = "Pawelczyk Dock"
        self.app._ship.status = "in_station"
        self.app._start_haul_stats(
            tracking=False,
            station_1_buying="Aluminium",
            station_2_buying="Bertrandite",
            station_1="Pawelczyk Dock",
            station_2="Hutton Orbital",
        )

        self.app._handle_event({"event": "Undocked", "StationName": "Pawelczyk Dock"})

        self.assertIn((AnnouncementId.UNDOCKING, {}), self.app._tts.calls)

    def test_handle_event_announces_sale_revenue_not_profit(self) -> None:
        self.app._tts = _FakeTTS()

        self.app._handle_event({"event": "MarketSell", "TotalSale": 250_000})

        self.assertIn(
            (AnnouncementId.SALE_PROFIT, {"revenue_short": "250 thousand credits"}),
            self.app._tts.calls,
        )

    def test_handle_event_market_sell_clears_manifest_when_cargo_reaches_zero(
        self,
    ) -> None:
        self.app._ship.cargo_count = 4
        self.app._ship.cargo_inventory = [
            {"Name": "gold", "Name_Localised": "Gold", "Count": 4, "Stolen": 0},
        ]
        (Path(self.tmpdir.name) / "Cargo.json").write_text(
            json.dumps({"Inventory": []}),
            encoding="utf-8",
        )

        self.app._handle_event(
            {
                "event": "MarketSell",
                "Type": "gold",
                "Type_Localised": "Gold",
                "Count": 4,
                "TotalSale": 250_000,
            }
        )

        self.assertEqual(self.app._ship.cargo_count, 0)
        self.assertEqual(self.app._ship.cargo_inventory, [])

    def test_handle_event_market_sell_reloads_cargo_manifest_from_json(self) -> None:
        self.app._ship.cargo_count = 8
        self.app._ship.cargo_inventory = [
            {"Name": "gold", "Name_Localised": "Gold", "Count": 8, "Stolen": 0},
        ]
        (Path(self.tmpdir.name) / "Cargo.json").write_text(
            json.dumps(
                {
                    "Inventory": [
                        {
                            "Name": "silver",
                            "Name_Localised": "Silver",
                            "Count": 2,
                            "Stolen": 0,
                        },
                    ]
                }
            ),
            encoding="utf-8",
        )

        self.app._handle_event(
            {
                "event": "MarketSell",
                "Type": "gold",
                "Type_Localised": "Gold",
                "Count": 6,
                "TotalSale": 250_000,
            }
        )

        self.assertEqual(self.app._ship.cargo_count, 2)
        self.assertEqual(
            self.app._ship.cargo_inventory,
            [{"Name": "silver", "Name_Localised": "Silver", "Count": 2, "Stolen": 0}],
        )

    def test_handle_event_market_buy_reloads_cargo_manifest_from_json(self) -> None:
        self.app._ship.cargo_count = 1
        self.app._ship.cargo_inventory = [
            {"Name": "gold", "Name_Localised": "Gold", "Count": 1, "Stolen": 0},
        ]
        (Path(self.tmpdir.name) / "Cargo.json").write_text(
            json.dumps(
                {
                    "Inventory": [
                        {
                            "Name": "gold",
                            "Name_Localised": "Gold",
                            "Count": 1,
                            "Stolen": 0,
                        },
                        {
                            "Name": "silver",
                            "Name_Localised": "Silver",
                            "Count": 3,
                            "Stolen": 0,
                        },
                    ]
                }
            ),
            encoding="utf-8",
        )

        self.app._handle_event(
            {
                "event": "MarketBuy",
                "Type": "silver",
                "Type_Localised": "Silver",
                "Count": 3,
                "TotalCost": 180_000,
            }
        )

        self.assertEqual(self.app._ship.cargo_count, 4)
        self.assertEqual(
            self.app._ship.cargo_inventory,
            [
                {"Name": "gold", "Name_Localised": "Gold", "Count": 1, "Stolen": 0},
                {"Name": "silver", "Name_Localised": "Silver", "Count": 3, "Stolen": 0},
            ],
        )

    def test_handle_event_appends_to_control_room_artifact_log(self) -> None:
        log_path = Path(self.tmpdir.name) / "control-room-artifact.log"
        self.app._journal_artifact_log_path = log_path
        self.app._handle_event({"event": "SupercruiseExit", "Body": "Wells Terminal"})
        if self.app._journal_artifact_log_handle is not None:
            self.app._journal_artifact_log_handle.close()
            self.app._journal_artifact_log_handle = None

        lines = log_path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(
            json.loads(lines[0]), {"event": "SupercruiseExit", "Body": "Wells Terminal"}
        )

    def test_debug_log_writes_control_room_debug_artifact(self) -> None:
        log_path = Path(self.tmpdir.name) / "control-room-debug.log"
        self.app._debug_artifact_log_path = log_path

        ControlRoomApp._debug_log(
            self.app,
            "trade_route_picker_refresh",
            route_count=50,
            first_label="[89.6m/h] 1. Fontana City -> Stronghold Carrier",
        )

        lines = log_path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        payload = json.loads(lines[0])
        self.assertEqual(payload["event"], "trade_route_picker_refresh")
        self.assertEqual(payload["route_count"], 50)
        self.assertEqual(
            payload["first_label"],
            "[89.6m/h] 1. Fontana City -> Stronghold Carrier",
        )

    def test_append_journal_event_defers_flush_until_batch_threshold(self) -> None:
        handle = _ArtifactLogHandleStub()
        self.app._journal_artifact_log_handle = handle

        self.app._append_journal_event({"event": "FSDTarget", "Name": "Achenar"})

        self.assertEqual(handle.flush_calls, 0)
        self.assertEqual(self.app._journal_artifact_log_pending_writes, 1)

        for index in range(_JOURNAL_ARTIFACT_LOG_FLUSH_EVERY - 1):
            self.app._append_journal_event(
                {"event": "Scan", "BodyName": f"Body {index}"}
            )

        self.assertEqual(handle.flush_calls, 1)
        self.assertEqual(self.app._journal_artifact_log_pending_writes, 0)

    def test_finalize_shutdown_flushes_pending_control_room_artifact_log_writes(
        self,
    ) -> None:
        app = _ShutdownHarnessApp(_make_context(Path(self.tmpdir.name)))
        app._tts = _FakeTTS()
        handle = _ArtifactLogHandleStub()
        app._journal_artifact_log_handle = handle
        app._journal_artifact_log_pending_writes = 2

        app._finalize_shutdown()

        self.assertEqual(handle.flush_calls, 1)
        self.assertEqual(handle.close_calls, 1)
        self.assertTrue(handle.closed)
        self.assertEqual(app.exit_calls, 1)
        self.assertEqual(app._journal_artifact_log_pending_writes, 0)

    def test_finalize_shutdown_closes_control_room_artifact_log(self) -> None:
        app = _ShutdownHarnessApp(_make_context(Path(self.tmpdir.name)))
        app._tts = _FakeTTS()
        app._journal_artifact_log_path = (
            Path(self.tmpdir.name) / "control-room-artifact.log"
        )

        app._append_journal_event({"event": "FSDTarget", "Name": "Achenar"})
        handle = app._journal_artifact_log_handle

        self.assertIsNotNone(handle)
        self.assertFalse(handle.closed)

        app._finalize_shutdown()

        self.assertIsNone(app._journal_artifact_log_handle)
        self.assertTrue(handle.closed)
        self.assertEqual(app.exit_calls, 1)


if __name__ == "__main__":
    unittest.main()

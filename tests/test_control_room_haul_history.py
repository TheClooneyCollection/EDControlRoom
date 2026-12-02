from __future__ import annotations

import tempfile
import unittest
from datetime import UTC
from pathlib import Path
from unittest.mock import patch

from edcr.actions import ActionDispatchResult
from edcr.control_room.routine_runner import CancelToken, RoutineHandle
from edcr.control_room.workers import (
    run_routine_thread,
)
from edcr.routines import RoutineResult
from edcr.tts import AnnouncementId
from tests.builders import (
    make_runtime_context as _make_context,
)
from tests.control_room_harness import (
    FakeTTS as _FakeTTS,
)
from tests.control_room_harness import (
    HarnessApp as _HarnessApp,
)
from tests.fakes import write_text_plain
from tests.fixtures.routine_thread import QueuedThread


def setUpModule() -> None:
    from tests.fixtures.timezone import use_utc_timezone

    use_utc_timezone("edcr.control_room.core")


class HaulRunHistoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.app = _HarnessApp(
            _make_context(Path(self.tmpdir.name)), write_state_file=write_text_plain
        )
        self.app._tts = _FakeTTS()
        self.app._ship.status = "in_station"
        self.app._ship.station = "Alpha"
        self.app._ship.system = "Sol"
        self.app._time_fn = lambda: 100.0
        self.path = self.app._config.control_room.haul_runs_file
        self.start()

    def start(self) -> None:
        self.app._start_haul_stats(
            tracking=False,
            station_1_buying="Gold",
            station_2_buying="Silver",
            station_1="Alpha",
            station_2="Beta",
            expected_profit_per_trip_text="100",
        )

    def event(self, name: str, station: str, second: int, **fields) -> None:
        self.app._time_fn = lambda: 100.0 + second
        self.app._handle_haul_event(
            {"event": name, "timestamp": f"2026-11-07T12:00:{second:02d}Z", **fields},
            station_before=station,
        )

    def rows(self):
        from edcr.haul_history import load_runs

        rows, skipped = load_runs(self.path)
        self.assertEqual(skipped, 0)
        return rows

    def complete(self, offset: int = 0) -> None:
        self.event("MarketBuy", "Alpha", offset + 0, Type="gold", Count=4, TotalCost=40)
        self.event("MarketBuy", "Alpha", offset + 1, Type="gold", Count=1, TotalCost=10)
        self.event("Undocked", "Alpha", offset + 2)
        self.event(
            "MarketSell", "Beta", offset + 10, Type="gold", Count=5, TotalSale=100
        )
        self.event(
            "MarketBuy", "Beta", offset + 11, Type="silver", Count=5, TotalCost=20
        )
        self.event("Undocked", "Beta", offset + 12)
        self.event("Docked", "Alpha", offset + 20, StationName="Alpha")
        self.event(
            "MarketSell", "Alpha", offset + 21, Type="silver", Count=5, TotalSale=70
        )
        row = self.rows()[-1]
        self.assertEqual((row["cost"], row["revenue"]), (70, 170))
        self.assertEqual(row["profit"], self.app._haul_stats.last_run_profit)

    def run_worker(self, fn, *, cancelled=False) -> None:
        worker = CancelToken()
        if cancelled:
            worker.cancel()
        self.app._active_routine_name = "haul"
        self.app._routine_active = True
        self.app._routine_worker = RoutineHandle(worker, QueuedThread(lambda: None))
        with patch("edcr.control_room.workers.current_token", return_value=worker):
            run_routine_thread(self.app, fn)

    def failure_result(self):
        return RoutineResult(
            action="MarketBuy",
            dispatch=ActionDispatchResult(
                action="MarketBuy", status="error", reason="services not confirmed"
            ),
            details={"phase": "open_market"},
        )

    def test_failed_buy_before_first_trade_records_status_and_warnings(self) -> None:
        (self.app._journal_dir / "Status.json").write_text(
            '{"Flags": 9, "GuiFocus": 5}'
        )
        self.app._announce_tts(AnnouncementId.HAUL_CARGO_STATE_STALE, cargo_count=5)
        self.run_worker(self.failure_result)
        (row,) = self.rows()
        self.assertEqual(
            (row["status"], row["profit"], row["events"]), ("aborted", 0, [])
        )
        self.assertEqual(row["failure"]["step"], "open_market")
        self.assertEqual(row["failure"]["action"], "MarketBuy")
        self.assertEqual(row["failure"]["reason"], "services not confirmed")
        self.assertEqual(row["failure"]["gui_focus"], 5)
        self.assertTrue(row["failure"]["status_flags"]["docked"])
        self.assertTrue(row["failure"]["status_flags"]["shields_up"])
        self.assertFalse(row["failure"]["status_flags"]["supercruise"])
        self.assertEqual(row["warnings"], ["haul_cargo_state_stale"])
        self.assertEqual(row["failure"]["warning_ids"], row["warnings"])
        self.assertFalse(self.app._haul_stats.active)
        self.assertFalse(self.app._haul_stats.suspended)
        self.assertIsNone(self.app._haul_stats.current_run)
        self.start()
        self.complete()
        self.assertNotIn("failure", self.rows()[-1])
        self.assertEqual(self.rows()[-1]["warnings"], [])

    def test_failure_without_status_or_phase_still_records_action_and_realized_trades(
        self,
    ) -> None:
        self.event("MarketBuy", "Alpha", 0, Type="gold", Count=4, TotalCost=40)
        (self.app._journal_dir / "Status.json").write_text("{")
        result = RoutineResult(
            action="MarketBuy",
            dispatch=ActionDispatchResult(
                action="MarketBuy", status="error", reason="failed"
            ),
        )
        self.run_worker(lambda: result)
        (row,) = self.rows()
        self.assertEqual(row["profit"], -40)
        self.assertEqual(self.app._haul_stats.accumulated_profit, -40)
        self.assertEqual(row["failure"]["step"], "MarketBuy")
        self.assertIsNone(row["failure"]["gui_focus"])
        self.assertIsNone(row["failure"]["status_flags"])

    def test_failure_before_any_trade_or_warning_creates_a_row_without_status_file(
        self,
    ) -> None:
        self.run_worker(self.failure_result)
        (row,) = self.rows()
        self.assertEqual(row["warnings"], [])
        self.assertEqual(row["failure"]["warning_ids"], [])
        self.assertIsNone(row["failure"]["status_flags"])
        self.assertEqual(row["legs"], [])

    def test_replaced_failed_worker_cannot_close_the_new_run(self) -> None:
        self.event("MarketBuy", "Alpha", 0, Type="gold", Count=4, TotalCost=40)
        newer = RoutineHandle(CancelToken(), QueuedThread(lambda: None))

        def replaced_result():
            self.app._routine_worker = newer
            return self.failure_result()

        self.run_worker(replaced_result)
        self.assertEqual(self.rows(), [])
        self.assertTrue(self.app._haul_stats.active)
        self.assertIs(self.app._routine_worker, newer)
        self.assertNotIn("failure", self.app._haul_stats.current_run)

    def test_successful_routine_exit_does_not_mark_the_open_run_failed(self) -> None:
        self.event("MarketBuy", "Alpha", 0, Type="gold", Count=4, TotalCost=40)
        self.run_worker(
            lambda: RoutineResult(
                action="Haul", dispatch=ActionDispatchResult(action="Haul", status="ok")
            )
        )
        self.assertEqual(self.rows(), [])
        self.assertTrue(self.app._haul_stats.suspended)
        self.assertNotIn("failure", self.app._haul_stats.current_run)

    def test_exception_ends_haul_as_failure_and_survives_restart(self) -> None:
        from edcr.control_room.persistence import load_saved_state

        self.event("MarketBuy", "Alpha", 0, Type="gold", Count=4, TotalCost=40)

        def broken_input():
            raise RuntimeError("input helper disconnected")

        self.run_worker(broken_input)
        (row,) = self.rows()
        self.assertEqual(row["status"], "aborted")
        self.assertEqual(row["failure"]["step"], "RuntimeError")
        self.assertEqual(row["failure"]["reason"], "input helper disconnected")
        self.assertEqual(row["failure"]["details"]["exception_type"], "RuntimeError")
        self.assertFalse(self.app._haul_stats.suspended)
        restarted = _HarnessApp(
            _make_context(Path(self.tmpdir.name)), write_state_file=write_text_plain
        )
        load_saved_state(restarted)
        self.assertEqual(self.rows(), [row])

    def test_exception_before_first_trade_still_creates_failure(self) -> None:
        def broken_input():
            raise OSError("input unavailable")

        self.run_worker(broken_input)
        (row,) = self.rows()
        self.assertEqual(row["failure"]["step"], "OSError")
        self.assertEqual(row["failure"]["reason"], "input unavailable")
        self.assertEqual(row["profit"], 0)

    def test_cancelled_or_replaced_worker_exception_cannot_fail_current_run(
        self,
    ) -> None:
        self.event("MarketBuy", "Alpha", 0, Type="gold", Count=4, TotalCost=40)
        newer = RoutineHandle(CancelToken(), QueuedThread(lambda: None))

        def replaced_error():
            self.app._routine_worker = newer
            raise RuntimeError("old worker")

        self.run_worker(replaced_error)
        self.assertTrue(self.app._haul_stats.active)
        self.assertIs(self.app._routine_worker, newer)
        self.assertNotIn("failure", self.app._haul_stats.current_run)

        def cancelled_error():
            raise RuntimeError("cancelled worker")

        self.run_worker(cancelled_error, cancelled=True)
        self.assertTrue(self.app._haul_stats.suspended)
        self.app._stop_haul_stats()
        (row,) = self.rows()
        self.assertNotIn("failure", row)

    def test_failure_retains_step_observations_separately_from_later_status(
        self,
    ) -> None:
        (self.app._journal_dir / "Status.json").write_text(
            '{"Flags": 0, "GuiFocus": 0}'
        )
        observations = {
            "phase": "confirm_launch_menu",
            "attempt_count": 3,
            "actual_gui_focus": 5,
            "expected_gui_focus": 0,
            "docked": True,
            "confirm_launch_timeout_s": 10.0,
        }
        result = RoutineResult(
            action="Undock",
            dispatch=ActionDispatchResult(
                action="Undock", status="error", reason="menu not confirmed"
            ),
            details=observations,
        )
        self.run_worker(lambda: result)
        (row,) = self.rows()
        failure = row["failure"]
        self.assertEqual(failure["details"], observations)
        self.assertEqual(failure["status_snapshot_source"], "post_failure_status_json")
        self.assertEqual(failure["gui_focus"], 0)
        self.assertFalse(failure["status_flags"]["docked"])
        self.assertEqual(failure["details_omitted_count"], 0)
        self.assertEqual(failure["details_truncated_fields"], [])

    def test_failure_details_are_bounded_and_json_safe(self) -> None:
        import json

        result = RoutineResult(
            action="MarketBuy",
            dispatch=ActionDispatchResult(
                action="MarketBuy", status="error", reason="failed"
            ),
            details={
                "phase": "open_market",
                "market_error": "x" * 10000,
                "attempt_count": object(),
                "timeout_s": float("nan"),
                "max_retries": 1 << 100,
                "actual_gui_focus": None,
                "unknown_payload": {"nested": object()},
            },
        )
        self.run_worker(lambda: result)
        (row,) = self.rows()
        failure = row["failure"]
        self.assertEqual(
            failure["details"],
            {
                "phase": "open_market",
                "market_error": "x" * 512,
                "actual_gui_focus": None,
            },
        )
        self.assertEqual(failure["details_omitted_count"], 4)
        self.assertEqual(failure["details_truncated_fields"], ["market_error"])
        json.dumps(row, allow_nan=False)

    def test_warning_before_first_buy_is_retained_on_completed_run(self) -> None:
        self.app._announce_tts(AnnouncementId.ROUTE_UNCONFIRMED)
        self.complete()
        (row,) = self.rows()
        self.assertEqual(row["warnings"], ["route_unconfirmed"])
        self.assertNotIn("failure", row)

    def test_cancelled_worker_does_not_label_operator_stop_a_failure(self) -> None:
        self.event("MarketBuy", "Alpha", 0, Type="gold", Count=4, TotalCost=40)
        self.run_worker(self.failure_result, cancelled=True)
        self.assertEqual(self.rows(), [])
        self.app._stop_haul_stats()
        (row,) = self.rows()
        self.assertNotIn("failure", row)

    def test_completed_run_retains_all_trades_and_top_ups(self) -> None:
        self.complete()
        (row,) = self.rows()
        self.assertEqual(row["status"], "completed")
        self.assertEqual((row["cost"], row["revenue"], row["profit"]), (70, 170, 100))
        self.assertEqual((row["expected_profit"], row["profit_delta"]), (100, 0))
        self.assertEqual(row["top_ups"], 1)
        self.assertEqual(row["duration_s"], 18)
        self.assertEqual(row["route"]["system_1"], "Sol")
        self.assertEqual(row["legs"][0]["market_buy_events"], 2)
        self.assertEqual(
            row["legs"][0]["buys"][0], {"commodity": "gold", "tons": 4, "cost": 40}
        )
        self.assertEqual(len(row["events"]), 8)
        self.assertTrue(row["app_version"])
        self.app._stop_haul_stats()
        self.assertEqual(len(self.rows()), 1)

    def test_appended_run_invalidates_today_cache(self) -> None:
        from datetime import datetime

        now = datetime(2026, 11, 7, 13, tzinfo=UTC)
        cache = self.app._haul_history_cache
        self.assertEqual(cache.current(self.path, now=now).count, 0)
        self.complete()
        self.assertEqual(cache.current(self.path, now=now).profit, 100)
        self.assertEqual(cache.current(self.path, now=now).count, 1)

    def test_stop_partial_run_keeps_money_phase_and_warning_ids(self) -> None:
        self.event("MarketBuy", "Alpha", 0, Type="gold", Count=4, TotalCost=40)
        self.app._set_haul_phase("at_station_1_buy", 1)
        for message in (
            AnnouncementId.HAUL_BUY_STILL_SHORT,
            AnnouncementId.HAUL_TOP_UP_UNAFFORDABLE,
            AnnouncementId.MARKET_BUY_NONE_AVAILABLE,
        ):
            self.app._announce_tts(message, commodity_name="Gold", station_name="Alpha")
        self.app._stop_haul_stats()
        (row,) = self.rows()
        self.assertEqual(row["status"], "aborted")
        self.assertEqual(row["profit"], -40)
        self.assertEqual(row["reason"], "stats stopped")
        self.assertEqual(row["phase"], "at_station_1_buy")
        self.assertEqual(
            row["warnings"],
            [
                "haul_buy_still_short",
                "haul_top_up_unaffordable",
                "market_buy_none_available",
            ],
        )

    def test_restart_flushes_saved_partial_run(self) -> None:
        from edcr.control_room.persistence import load_saved_state

        self.event("Undocked", "Alpha", 0)
        self.event("MarketSell", "Beta", 10, Type="gold", Count=2, TotalSale=50)
        restarted = _HarnessApp(
            _make_context(Path(self.tmpdir.name)), write_state_file=write_text_plain
        )
        load_saved_state(restarted)
        (row,) = self.rows()
        self.assertEqual(row["status"], "aborted")
        self.assertEqual(row["revenue"], 50)
        self.assertEqual(row["duration_s"], 10)
        self.assertIn("restart", row["reason"])
        load_saved_state(restarted)
        self.assertEqual(len(self.rows()), 1)

    def test_clear_keeps_history_and_flushes_even_trade_free_departure(self) -> None:
        from edcr.control_room.persistence import clear_session_stats

        self.complete()
        self.event("Undocked", "Alpha", 25)
        clear_session_stats(self.app)
        rows = self.rows()
        self.assertEqual([row["status"] for row in rows], ["completed", "aborted"])
        self.assertEqual(rows[1]["profit"], 0)
        self.assertIn("cleared", rows[1]["reason"])

    def test_new_haul_flushes_stale_run_and_initial_sale_is_not_lost(self) -> None:
        self.event("MarketSell", "Alpha", 0, Type="silver", Count=2, TotalSale=50)
        self.start()
        (row,) = self.rows()
        self.assertEqual(row["revenue"], 50)
        self.assertIn("not a clean run", row["reason"])

    def test_failed_append_survives_clear_and_restart(self) -> None:
        from edcr.control_room.persistence import clear_session_stats, load_saved_state
        from edcr.control_room_state import load_control_room_state

        self.event("MarketBuy", "Alpha", 0, Type="gold", Count=1, TotalCost=10)
        self.path.mkdir()  # Real filesystem failure, not a simulated successful write.
        self.app._stop_haul_stats()
        clear_session_stats(self.app)
        saved = load_control_room_state(self.app._state_path)
        self.assertEqual(saved.haul_pending_runs[0]["cost"], 10)
        self.assertTrue(
            any("failed to append haul history" in text for text in self.app.logged)
        )
        self.path.rmdir()
        restarted = _HarnessApp(
            _make_context(Path(self.tmpdir.name)), write_state_file=write_text_plain
        )
        load_saved_state(restarted)
        (row,) = self.rows()
        self.assertEqual(row["cost"], 10)
        self.assertEqual(
            load_control_room_state(self.app._state_path).haul_pending_runs, []
        )

    def test_reader_skips_torn_invalid_lines_and_deduplicates_retries(self) -> None:
        from edcr.haul_history import append_run, load_runs

        self.complete()
        (row,) = self.rows()
        with self.path.open("ab") as handle:
            handle.write(b'[]\n{"schema":')
        self.assertTrue(append_run(self.path, row, self.app._log))
        rows, skipped = load_runs(self.path)
        self.assertEqual(rows, [row])
        self.assertEqual(skipped, 2)
        row = dict(row, ended_at="2026-11-07T12:01:00+00:00")
        self.assertTrue(append_run(self.path, row, self.app._log))
        self.assertEqual(len(load_runs(self.path)[0]), 2)

    def test_paused_time_is_excluded_from_persisted_partial_duration(self) -> None:
        self.event("Undocked", "Alpha", 0)
        self.app._time_fn = lambda: 110.0
        self.app._pause_haul_stats()
        self.app._time_fn = lambda: 140.0
        self.app._resume_haul_stats()
        self.event("MarketBuy", "Beta", 50, Type="silver", Count=1, TotalCost=5)
        self.app._stop_haul_stats()
        (row,) = self.rows()
        self.assertEqual(row["duration_s"], 20)

    def suspend_mid_run(self) -> None:
        from edcr.control_room.workers import clear_routine

        self.event("MarketBuy", "Alpha", 0, Type="gold", Count=5, TotalCost=50)
        self.event("Undocked", "Alpha", 2)
        self.event("MarketSell", "Beta", 10, Type="gold", Count=5, TotalSale=100)
        self.event("MarketBuy", "Beta", 11, Type="silver", Count=5, TotalCost=20)
        self.event("Undocked", "Beta", 12)
        # The haul ends on an error, e.g. docking denied until the retries ran out.
        self.app._time_fn = lambda: 115.0
        self.app._active_routine_name = "haul"
        clear_routine(self.app, None)

    def test_restarting_the_same_haul_continues_the_run_it_ended_in(self) -> None:
        self.suspend_mid_run()
        self.assertEqual(self.rows(), [])
        self.assertTrue(self.app._haul_stats.suspended)
        self.app._ship.status = "in_space"
        self.app._ship.station = None
        self.app._time_fn = lambda: 130.0
        self.start()
        self.event("Docked", "Alpha", 38, StationName="Alpha")
        self.event("MarketSell", "Alpha", 39, Type="silver", Count=5, TotalSale=70)
        (row,) = self.rows()
        self.assertEqual(row["status"], "completed")
        self.assertFalse(row["partial_start"])
        self.assertEqual((row["cost"], row["revenue"], row["profit"]), (70, 170, 100))
        # 102-115 before the haul ended, then 130-138; the 15 s gap is not run time.
        self.assertEqual(row["duration_s"], 21)
        self.assertEqual(self.app._haul_stats.completed_runs, 1)

    def test_continuing_after_docking_at_station_one_by_hand_completes_on_the_sale(
        self,
    ) -> None:
        self.suspend_mid_run()
        # Docked at Alpha by hand while the haul was ended, so no `Docked` reached the stats.
        self.app._time_fn = lambda: 130.0
        self.start()
        self.event("MarketSell", "Alpha", 39, Type="silver", Count=5, TotalSale=70)
        (row,) = self.rows()
        self.assertEqual(row["status"], "completed")
        self.assertEqual(row["profit"], 100)
        # The run time stops where the haul ended; the hand-flown docking is not counted.
        self.assertEqual(row["duration_s"], 13)
        self.assertEqual(self.app._haul_stats.completed_runs, 1)

    def test_continuing_a_run_already_sold_at_station_one_completes_it_at_once(
        self,
    ) -> None:
        from edcr.control_room.workers import clear_routine

        self.suspend_mid_run()
        self.app._time_fn = lambda: 130.0
        self.start()
        self.app._haul_stats.docked_back_at_station_1 = (
            False  # as before the fix: the sale did not close the run
        )
        self.event("MarketSell", "Alpha", 39, Type="silver", Count=5, TotalSale=70)
        self.app._time_fn = lambda: 145.0
        self.app._active_routine_name = "haul"
        clear_routine(self.app, None)
        self.app._haul_stats.docked_back_at_station_1 = False
        self.assertEqual(self.rows(), [])

        self.start()

        (row,) = self.rows()
        self.assertEqual(row["status"], "completed")
        self.assertEqual(row["profit"], 100)
        self.assertEqual(self.app._haul_stats.completed_runs, 1)

    def test_a_different_haul_still_aborts_the_open_run(self) -> None:
        self.suspend_mid_run()
        self.app._time_fn = lambda: 130.0
        self.app._start_haul_stats(
            tracking=False,
            station_1_buying="Gold",
            station_2_buying="Silver",
            station_1="Alpha",
            station_2="Gamma",
            expected_profit_per_trip_text="100",
        )
        (row,) = self.rows()
        self.assertEqual(row["status"], "aborted")
        self.assertEqual(row["duration_s"], 13)
        self.assertEqual(row["profit"], 30)
        self.assertFalse(self.app._haul_stats.suspended)

    def test_unplanned_station_trade_is_preserved_with_unknown_expectation(
        self,
    ) -> None:
        self.app._haul_stats.expected_profit_per_trip = None
        self.event("MarketBuy", "Other station", 0, Type="gold", Count=1, TotalCost=10)
        self.app._stop_haul_stats()
        (row,) = self.rows()
        self.assertEqual(row["legs"][0]["station"], "Other station")
        self.assertEqual(row["cost"], 10)
        self.assertIsNone(row["expected_profit"])
        self.assertIsNone(row["profit_delta"])

    def test_resumed_remainder_is_aborted_before_clean_run(self) -> None:
        self.app._ship.station = "Beta"
        self.start()
        self.event("MarketSell", "Beta", 0, Type="gold", Count=2, TotalSale=50)
        self.event("MarketBuy", "Beta", 1, Type="silver", Count=2, TotalCost=20)
        self.event("Docked", "Alpha", 2, StationName="Alpha")
        self.event("MarketSell", "Alpha", 3, Type="silver", Count=2, TotalSale=40)
        self.complete(offset=10)
        aborted, completed = self.rows()
        self.assertEqual(aborted["status"], "aborted")
        self.assertIn("not a clean run", aborted["reason"])
        self.assertEqual(
            (aborted["cost"], aborted["revenue"], aborted["profit"]), (20, 90, 70)
        )
        self.assertEqual(completed["status"], "completed")
        self.assertEqual(completed["profit"], self.app._haul_stats.last_run_profit)

    def test_resumed_remainder_without_sale_is_aborted_before_station_one_buy(
        self,
    ) -> None:
        self.app._ship.station = "Beta"
        self.start()
        self.event("MarketSell", "Beta", 0, Type="gold", Count=2, TotalSale=50)
        self.event("Docked", "Alpha", 1, StationName="Alpha")
        self.complete(offset=10)
        aborted, completed = self.rows()
        self.assertEqual(aborted["status"], "aborted")
        self.assertEqual(aborted["revenue"], 50)
        self.assertEqual(completed["status"], "completed")
        self.assertEqual(completed["legs"][0]["market_buy_events"], 2)
        self.assertEqual(completed["profit"], self.app._haul_stats.last_run_profit)


if __name__ == "__main__":
    unittest.main()

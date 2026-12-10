"""Launch only after the docked menu is visibly confirmed by Status.json."""

import json
import unittest
from types import SimpleNamespace

from edcr.actions import ActionDispatchResult
from edcr.routines.callbacks import noop_announce, noop_progress
from edcr.routines.docking import undock
from tests.fakes import FakeShipControls, FakeWatcher


def status(focus=0, docked=True):
    return SimpleNamespace(gui_focus=focus, flags=SimpleNamespace(docked=docked))


class UndockFocusTests(unittest.TestCase):
    def run_launch(self, read, controls=None):
        controls = controls or FakeShipControls()
        sleeps = []
        result = undock(
            controls,
            FakeWatcher(
                [[{"event": "Undocked"}, {"event": "Music", "MusicTrack": "NoTrack"}]]
            ),
            read_status_fn=read,
            time_fn=lambda: 0.0,
            sleeper=sleeps.append,
            progress_fn=noop_progress,
            announce_fn=noop_announce,
        )
        return result, controls.calls, sleeps

    def test_services_exit_retries_lost_back_then_launches(self):
        states = iter([status(5), status(5), status(), status(), status()])
        result, calls, sleeps = self.run_launch(lambda: next(states))
        self.assertEqual(result.dispatch.status, "ok")
        self.assertEqual(
            [c["action"] for c in calls],
            ["UI_Back", "UI_Back", "HeadLookReset", "UI_Down", "UI_Select"],
        )
        self.assertTrue(all(c["repeat"] == 1 for c in calls))
        self.assertGreaterEqual(sum(sleeps), 0.6)

    def test_services_never_closes_so_no_launch_keys_are_sent(self):
        result, calls, _ = self.run_launch(lambda: status(5))
        self.assertEqual(result.dispatch.status, "error")
        self.assertIn("GuiFocus 5", result.dispatch.reason)
        self.assertEqual([c["action"] for c in calls], ["UI_Back"] * 10)

    def test_unavailable_unknown_or_undocked_status_stops_before_navigation(self):
        for value in (None, status(None), status(docked=False)):
            with self.subTest(value=value):
                result, calls, _ = self.run_launch(lambda: value)
                self.assertEqual(result.dispatch.status, "error")
                self.assertEqual(calls, [])

    def test_changed_screen_blocks_each_launch_key(self):
        for states, prohibited in (
            ([status(), status(5)], "UI_Down"),
            ([status(), status(), status(5)], "UI_Select"),
            ([status(), status(), status(docked=False)], "UI_Select"),
        ):
            with self.subTest(prohibited=prohibited, states=states):
                reads = iter(states)
                result, calls, _ = self.run_launch(lambda: next(reads))
                self.assertEqual(result.dispatch.status, "error")
                self.assertNotIn(prohibited, [c["action"] for c in calls])

    def test_transient_status_rewrite_recovers_without_blind_keys(self):
        for error in (OSError("busy"), json.JSONDecodeError("partial", "", 0)):
            reads = iter([error, None, status(), status(), status()])

            def read():
                value = next(reads)
                if isinstance(value, Exception):
                    raise value
                return value

            result, calls, sleeps = self.run_launch(read)
            self.assertEqual(result.dispatch.status, "ok")
            self.assertEqual([delay for delay in sleeps if delay > 0][:2], [0.1, 0.1])
            self.assertEqual(calls[-1]["action"], "UI_Select")

    def test_failed_back_stops_without_launch(self):
        controls = FakeShipControls()
        controls.ui_back = lambda: ActionDispatchResult(
            action="UI_Back", status="error", reason="input failed"
        )
        result, calls, _ = self.run_launch(lambda: status(5), controls)
        self.assertEqual(result.dispatch.reason, "input failed")
        self.assertEqual(calls, [])


class LaunchRetryScenario:
    """Clock and game state advance at the injected journal/input boundaries."""

    def __init__(self):
        self.now = 0.0
        self.controls = FakeShipControls()
        self.presses = []
        self.cursor = 1  # The original menu walk starts at Station Services.
        self.selected_rows = []
        self.select_times = []
        self.successful_attempt = None
        self.event_delay = 0.0
        # Every menu-navigation scenario needs readable docked status by default.
        self.read = lambda: status()
        dispatch = self.controls._dispatch

        def send(action, repeat, hold_s):
            self.presses.append((action, self.now))
            if action == "UI_Up":
                self.cursor = max(0, self.cursor - 1)
            elif action == "UI_Down":
                self.cursor += 1
            elif action == "UI_Select":
                self.selected_rows.append(self.cursor)
                self.select_times.append(self.now)
            return dispatch(action, repeat, hold_s)

        self.controls._dispatch = send

    def poll(self):
        self.now += 0.25
        if (
            len(self.select_times) == self.successful_attempt
            and self.now - self.select_times[-1] >= self.event_delay
        ):
            return [{"event": "Undocked"}, {"event": "Music", "MusicTrack": "NoTrack"}]
        return []

    def sleep(self, seconds):
        self.now += seconds

    def run(self, retries=3, timeout=30, gap=0.3):
        return undock(
            self.controls,
            self,
            read_status_fn=lambda: self.read(),
            launch_retry_attempts=retries,
            undock_timeout_s=timeout,
            step_delay_s=gap,
            time_fn=lambda: self.now,
            sleeper=self.sleep,
            progress_fn=noop_progress,
            announce_fn=noop_announce,
        )


class UndockRetryTests(unittest.TestCase):
    def test_original_wait_accepts_slow_undocked_without_reading_status_or_repressing(
        self,
    ):
        game = LaunchRetryScenario()
        game.successful_attempt = 1
        game.event_delay = 20

        def read():
            if game.select_times:
                self.fail("Original Undocked wait must not inspect Status.json")
            return status()

        game.read = read
        result = game.run()
        self.assertEqual(result.dispatch.status, "ok")
        self.assertEqual(result.action, "NoTrack")
        self.assertEqual(
            [a for a, _ in game.presses], ["HeadLookReset", "UI_Down", "UI_Select"]
        )
        self.assertGreaterEqual(game.now - game.select_times[0], 20)

    def test_timeout_retries_configured_count_then_returns_original_failure(self):
        for retries in (0, 1, 3):
            with self.subTest(retries=retries):
                game = LaunchRetryScenario()
                result = game.run(retries=retries)
                self.assertEqual(result.dispatch.status, "error")
                self.assertEqual(result.details["phase"], "wait_for_undocked")
                self.assertEqual(result.details["attempt_count"], retries + 1)
                self.assertEqual(
                    result.dispatch.reason,
                    "Undocked event was not observed within 30s — menu walk may have missed Launch",
                )
                self.assertEqual(
                    [a for a, _ in game.presses],
                    ["HeadLookReset", "UI_Down", "UI_Select"]
                    + (["UI_Up"] * 5 + ["UI_Down"] * 2 + ["UI_Select"]) * retries,
                )
                for start, end in zip(
                    game.select_times, game.select_times[1:] + [game.now]
                ):
                    self.assertGreaterEqual(end - start, 30)

    def test_retry_resets_cursor_with_pacing_and_preserves_same_batch_clear_event(self):
        game = LaunchRetryScenario()
        game.successful_attempt = 2
        game.event_delay = 20
        result = game.run(gap=0.4)
        self.assertEqual(result.action, "NoTrack")
        self.assertEqual(result.dispatch.status, "ok")
        self.assertEqual(game.selected_rows, [2, 2])
        self.assertGreaterEqual(game.select_times[1] - game.select_times[0], 30)
        for previous, current in zip(game.presses, game.presses[1:]):
            self.assertGreaterEqual(current[1] - previous[1] + 1e-9, 0.4)
        self.assertTrue(all(c["repeat"] == 1 for c in game.controls.calls))

    def test_retry_leaves_services_with_paced_back_before_resetting_cursor(self):
        game = LaunchRetryScenario()
        game.successful_attempt = 2
        game.read = lambda: (
            status(5)
            if game.select_times and sum(a == "UI_Back" for a, _ in game.presses) < 2
            else status()
        )
        result = game.run()
        self.assertEqual(result.dispatch.status, "ok")
        self.assertEqual(
            [a for a, _ in game.presses][3:],
            ["UI_Back"] * 2 + ["UI_Up"] * 5 + ["UI_Down"] * 2 + ["UI_Select"],
        )

    def test_retry_stops_if_menu_cannot_be_restored_or_ship_has_left(self):
        for value in (None, status(None), status(5), status(docked=False)):
            with self.subTest(value=value):
                game = LaunchRetryScenario()
                game.read = lambda: value if game.select_times else status()
                result = game.run()
                self.assertEqual(result.dispatch.status, "error")
                self.assertEqual(
                    result.details["phase"],
                    "wait_for_undocked"
                    if value is not None and not value.flags.docked
                    else "confirm_launch_menu",
                )
                self.assertEqual(result.details["attempt_count"], 1)
                self.assertEqual(len(game.select_times), 1)
                self.assertNotIn("UI_Up", [a for a, _ in game.presses])
                self.assertGreaterEqual(game.now - game.select_times[0], 30)
                if value is not None and value.gui_focus == 5:
                    self.assertIn("GuiFocus 5", result.dispatch.reason)
                    self.assertEqual(sum(a == "UI_Back" for a, _ in game.presses), 10)

    def test_every_retry_key_requires_fresh_docked_menu(self):
        for allowed_keys in range(8):
            for changed in (None, status(5), status(docked=False)):
                with self.subTest(allowed_keys=allowed_keys, changed=changed):
                    game = LaunchRetryScenario()
                    reset_checked = [False]

                    def read():
                        if game.select_times and not reset_checked[0]:
                            reset_checked[0] = True
                            return (
                                status()
                            )  # Reset succeeded; a later key must read again.
                        return (
                            changed
                            if len(game.presses) >= 3 + allowed_keys
                            else status()
                        )

                    game.read = read
                    result = game.run()
                    self.assertEqual(result.dispatch.status, "error")
                    self.assertEqual(len(game.select_times), 1)
                    self.assertEqual(len(game.presses), 3 + allowed_keys)
                    self.assertNotIn("UI_Select", [a for a, _ in game.presses][3:])

    def test_failed_reset_input_stops_without_retry_select(self):
        game = LaunchRetryScenario()
        game.controls.ui_up = lambda: ActionDispatchResult(
            action="UI_Up", status="error", reason="input failed"
        )
        result = game.run()
        self.assertEqual(result.dispatch.reason, "input failed")
        self.assertEqual(len(game.select_times), 1)

    def test_invalid_retry_count_is_rejected_before_any_input(self):
        for value in (-1, True, 1.5, "3"):
            with self.subTest(value=value):
                game = LaunchRetryScenario()
                with self.assertRaisesRegex(ValueError, "launch_retry_attempts"):
                    game.run(retries=value)
                self.assertEqual(game.presses, [])

    def test_late_undocked_after_status_clears_continues_without_retry_input(self):
        game = LaunchRetryScenario()

        def read():
            if game.select_times:
                game.successful_attempt = 1  # Journal arrives after the wait expired.
                return status(docked=False)
            return status()

        game.read = read
        result = game.run()
        self.assertEqual(result.dispatch.status, "ok")
        self.assertEqual(result.action, "NoTrack")
        self.assertEqual(result.details["attempt_count"], 1)
        self.assertEqual(
            [a for a, _ in game.presses], ["HeadLookReset", "UI_Down", "UI_Select"]
        )

    def test_late_event_before_any_retry_key_avoids_that_key_and_preserves_clear_event(
        self,
    ):
        for allowed_keys in range(8):
            for docked in (True, False):
                with self.subTest(allowed_keys=allowed_keys, docked=docked):
                    game = LaunchRetryScenario()

                    def read():
                        if len(game.presses) >= 3 + allowed_keys:
                            game.successful_attempt = 1
                            return status(docked=docked)
                        return status()

                    game.read = read
                    result = game.run()
                    self.assertEqual(result.action, "NoTrack")
                    self.assertEqual(result.dispatch.status, "ok")
                    self.assertEqual(result.details["attempt_count"], 1)
                    self.assertEqual(len(game.presses), 3 + allowed_keys)
                    self.assertEqual(len(game.select_times), 1)

    def test_ship_left_without_journal_event_returns_original_wait_failure(self):
        game = LaunchRetryScenario()
        game.read = lambda: status(docked=False) if game.select_times else status()
        result = game.run()
        self.assertEqual(result.details["phase"], "wait_for_undocked")
        self.assertEqual(result.details["attempt_count"], 1)
        self.assertEqual(
            result.dispatch.reason,
            "Undocked event was not observed within 30s — menu walk may have missed Launch",
        )
        self.assertEqual(len(game.select_times), 1)

    def test_retry_dispatch_failures_count_selects_including_failed_select_dispatch(
        self,
    ):
        for failed_action in ("UI_Back", "UI_Up", "UI_Down", "UI_Select"):
            with self.subTest(failed_action=failed_action):
                game = LaunchRetryScenario()
                send = game.controls._dispatch

                def dispatch(action, repeat, hold_s):
                    retrying = bool(game.select_times)
                    result = send(action, repeat, hold_s)
                    if retrying and action == failed_action:
                        return ActionDispatchResult(
                            action=action, status="error", reason="input failed"
                        )
                    return result

                game.controls._dispatch = dispatch
                if failed_action == "UI_Back":
                    game.read = lambda: status(5) if game.select_times else status()
                result = game.run()
                self.assertEqual(result.dispatch.reason, "input failed")
                self.assertEqual(
                    result.details["attempt_count"], len(game.select_times)
                )
                self.assertEqual(
                    result.details["attempt_count"],
                    2 if failed_action == "UI_Select" else 1,
                )

    def test_successful_retry_reports_total_launch_presses(self):
        game = LaunchRetryScenario()
        game.successful_attempt = 3
        result = game.run()
        self.assertEqual(result.dispatch.status, "ok")
        self.assertEqual(result.details["attempt_count"], 3)
        self.assertEqual(result.details["attempt_count"], len(game.select_times))

    def test_late_event_while_closing_services_stops_further_back_presses(self):
        game = LaunchRetryScenario()

        def read():
            if not game.select_times:
                return status()
            if not any(a == "UI_Back" for a, _ in game.presses):
                return status(5)
            game.successful_attempt = 1
            return status(docked=False)

        game.read = read
        result = game.run()
        self.assertEqual(result.dispatch.status, "ok")
        self.assertEqual(result.details["attempt_count"], 1)
        self.assertEqual(
            [a for a, _ in game.presses],
            ["HeadLookReset", "UI_Down", "UI_Select", "UI_Back"],
        )

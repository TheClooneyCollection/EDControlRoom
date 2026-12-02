"""Operator stop and shutdown flows through the headless host, without sleeps."""

import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event

from edcr.control_room.routine_runner import RoutineRunner, current_token
from edcr.control_room.server.host import HeadlessControlRoomHost
from edcr.control_room.workers import CancellationProxy, raise_if_worker_cancelled
from edcr.tts import NullSpeechBackend
from tests.builders import FakeVersionSource, make_runtime_context
from tests.fixtures.routine_thread import QueuedThread


class RoutineLifecycleTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.host = HeadlessControlRoomHost(
            make_runtime_context(Path(directory)),
            speech_backend=NullSpeechBackend(),
            version_source=FakeVersionSource(),
            record_station_facts=lambda updates: None,
            write_state_file=lambda path, text: None,
        )
        self.logs = []
        self.host._log = self.logs.append
        self.host._debug_log = lambda *args, **kwargs: None
        self.threads = []
        self.host._routine_runner = RoutineRunner(self.queue)
        self.addCleanup(self.host.close)

    def queue(self, fn, name):
        thread = QueuedThread(fn)
        self.threads.append(thread)
        return thread

    def start(self, fn, *, delay=False, name="haul"):
        self.host._start_delayed_routine(
            description="haul",
            start_message="Starting",
            fn=fn,
            skip_delay=not delay,
            active_routine_name=name,
        )
        return self.host._routine_worker

    def assert_cleared(self):
        self.assertFalse(
            self.host.dependencies.data_source.current().routine.routine_active
        )
        self.assertIsNone(self.host._routine_worker)

    def test_stop_now_interrupts_controls_watcher_progress_and_sleep(self):
        for boundary in (
            lambda: CancellationProxy([], raise_if_worker_cancelled).append(1),
            lambda: self.host._make_watcher().poll(),
            lambda: self.host._make_progress()("step"),
            lambda: self.host._make_sleeper()(10),
        ):
            with self.subTest(boundary=boundary):
                reached = []

                def routine(boundary=boundary, reached=reached):
                    self.host.cancel_active_routine(stop_mode="now")
                    boundary()
                    reached.append(True)

                self.start(routine)
                self.threads[-1].run()
                self.assertEqual(reached, [])
                self.assert_cleared()
                self.assertIn("[yellow]Routine cancelled.[/]", self.logs)

    def test_cancel_during_start_delay_never_executes(self):
        reached = []
        self.host._instant_mode = False
        self.host._config = replace(
            self.host._config,
            control_room=replace(
                self.host._config.control_room, command_delay_seconds=2
            ),
        )
        handle = self.start(lambda: reached.append(True), delay=True)
        ticks = []

        def stop_during_wait(timeout):
            ticks.append(timeout)
            self.host.cancel_active_routine(stop_mode="now")
            return True

        handle.token.event.wait = stop_during_wait
        self.threads[-1].run()
        self.assertEqual(reached, [])
        self.assertEqual(ticks, [0.1])
        self.assertTrue(
            any("Cancelled pending haul before execution." in s for s in self.logs)
        )
        self.assert_cleared()

    def test_return_after_cancel_still_reports_cancelled(self):
        self.start(lambda: self.host.cancel_active_routine(stop_mode="now"))
        self.threads[-1].run()
        self.assertIn("[yellow]Routine cancelled.[/]", self.logs)
        self.assert_cleared()

    def test_deferred_stop_pause_resume_and_stop_now_during_pause(self):
        handle = self.start(lambda: None)
        self.host.cancel_active_routine(stop_mode="after_run")
        self.assertTrue(self.host._haul_stop_requested)
        self.assertFalse(handle.token.is_cancelled)
        self.host.submit_input("pause")
        self.assertTrue(self.host._haul_pause_requested)
        self.host.submit_input("resume")
        self.assertFalse(self.host._haul_pause_requested)
        self.threads[-1].run()

        def paused():
            self.host.submit_input("pause")
            sleeper = self.host._make_sleeper()

            def stop_then_sleep(delay):
                self.assertTrue(self.host._haul_paused)
                self.host.cancel_active_routine(stop_mode="now")
                sleeper(delay)

            self.host._make_sleeper = lambda: stop_then_sleep
            self.host._wait_for_haul_resume(1)

        self.start(paused)
        self.threads[-1].run()
        self.assert_cleared()
        self.assertFalse(self.host._haul_paused)
        self.assertIn("[yellow]Routine cancelled.[/]", self.logs)

    def test_toggle_escalates_to_immediate_cancel(self):
        handle = self.start(lambda: None)
        self.host.cancel_active_routine()
        self.assertTrue(self.host._haul_stop_requested)
        self.assertFalse(handle.token.is_cancelled)
        self.host.cancel_active_routine()
        self.assertTrue(handle.token.is_cancelled)
        self.threads[-1].run()
        self.assert_cleared()

    def test_replaced_routine_cannot_clear_new_routine(self):
        old = self.start(lambda: None)
        new = self.start(lambda: None, name="dock")
        self.assertTrue(old.token.is_cancelled)
        self.threads[0].run()
        self.assertIs(self.host._routine_worker, new)
        self.assertTrue(self.host._routine_active)
        self.assertEqual(self.host._active_routine_name, "dock")
        self.threads[1].run()
        self.assert_cleared()

    def test_close_cancels_joins_and_rejects_a_racing_start(self):
        entered = Event()
        released = Event()
        held_keys = set()
        close_observations = []

        class Input:
            def current_target(self):
                from edcr.platform.input.base import InputTargetState

                return InputTargetState(platform="test", mode="foreground")

            def close(self):
                close_observations.append(set(held_keys))

        self.host._ctx = replace(self.host._ctx, input_controller=Input())
        from edcr.control_room.routine_runner import start_daemon_thread

        self.host._routine_runner = RoutineRunner(start_daemon_thread)

        def hold():
            held_keys.add("UI_Right")
            try:
                entered.set()
                current_token().event.wait(1)
                raise_if_worker_cancelled()
            finally:
                held_keys.remove("UI_Right")
                released.set()

        self.start(hold)
        self.assertTrue(entered.wait(1))
        self.host.close()
        self.assertTrue(released.is_set())
        self.assertEqual(close_observations, [set()])
        self.assertTrue(self.host._watcher_stop.is_set())
        self.assert_cleared()
        reached = []
        self.start(lambda: reached.append(True))
        self.assertEqual(reached, [])
        self.assert_cleared()

    def test_close_joins_with_one_second_timeout(self):
        handle = self.start(lambda: None)
        self.host.close()
        self.assertTrue(handle.token.is_cancelled)
        self.assertEqual(self.threads[0].timeouts, [1.0])
        self.assert_cleared()

    def test_host_close_stops_watcher_after_joining_routine(self):
        self.assert_watcher_shutdown(self.host.close)

    def test_app_shutdown_stops_watcher_after_joining_routine(self):
        from edcr.control_room.core import ControlRoomCore

        self.host.exit = lambda: None
        self.assert_watcher_shutdown(
            lambda: ControlRoomCore._finalize_shutdown(self.host)
        )

    def assert_watcher_shutdown(self, close):
        handle = self.start(lambda: None)
        observations = []
        watcher = QueuedThread(
            lambda: observations.append(
                (
                    handle.token.is_cancelled,
                    self.threads[0].finished,
                    self.host._watcher_stop.is_set(),
                )
            )
        )
        self.host._watcher_thread = watcher
        close()
        close()
        self.assertEqual(observations, [(True, True, True)])
        self.assertEqual(watcher.timeouts, [1.0])

    def test_thread_failure_is_logged_and_clears_state(self):
        def broken():
            raise ValueError("broken routine")

        self.start(broken)
        self.threads[-1].run()
        self.assertTrue(any("broken routine" in s for s in self.logs))
        self.assert_cleared()

    def test_every_stop_mode_ends_tracking_without_a_thread(self):
        for mode in ("now", "after_run", "toggle"):
            self.host._haul_stats.active = True
            self.host._haul_stats.tracking = True
            self.host.cancel_active_routine(stop_mode=mode)
            self.assertFalse(self.host._haul_stats.tracking)
            self.assertEqual(self.threads, [])

    def test_start_during_close_join_is_refused(self):
        self.start(lambda: None)
        thread = self.threads[0]
        reached = []

        def join(timeout=None):
            self.start(lambda: reached.append(True))
            thread.run()

        thread.join = join
        self.host.close()
        self.assertEqual(reached, [])
        self.assertEqual(len(self.threads), 1)
        self.assert_cleared()

    def test_shutdown_request_cancels_and_joins(self):
        handle = self.start(lambda: None)
        self.host._request_shutdown("quit")
        self.assertTrue(handle.token.is_cancelled)
        self.assertEqual(self.threads[0].timeouts, [1.0])
        self.assertTrue(self.host._watcher_stop.is_set())
        self.assert_cleared()

    def test_inline_completion_does_not_restore_finished_handle(self):
        def inline(fn, name):
            thread = QueuedThread(fn)
            thread.run()
            return thread

        self.host._routine_runner = RoutineRunner(inline)
        self.start(lambda: None)
        self.assert_cleared()

    def test_real_daemon_exception_reports_failure_and_clears(self):
        from edcr.control_room.routine_runner import start_daemon_thread

        completed = Event()

        def launch(fn, name):
            def run():
                try:
                    fn()
                finally:
                    completed.set()

            return start_daemon_thread(run, name)

        self.host._routine_runner = RoutineRunner(launch)

        def broken():
            raise ValueError("daemon failed")

        self.start(broken)
        self.assertTrue(completed.wait(1))
        self.assertTrue(any("daemon failed" in s for s in self.logs))
        self.assert_cleared()

    def test_stop_cancels_saved_handle_when_routine_finishes_during_stop(self):
        for mode, name in (("now", "haul"), ("toggle", "dock"), ("toggle", "haul")):
            with self.subTest(mode=mode, name=name):
                self.host._log = self.logs.append
                handle = self.start(lambda: None, name=name)
                if mode == "toggle" and name == "haul":
                    self.host.cancel_active_routine(stop_mode="after_run")
                thread = self.threads[-1]

                def finish_during_stop(message, thread=thread):
                    self.logs.append(message)
                    if "cancelling" in message:
                        thread.run()

                self.host._log = finish_during_stop
                self.host.cancel_active_routine(stop_mode=mode)
                self.assertTrue(handle.token.is_cancelled)
                self.assert_cleared()

import json
from threading import Event, Thread
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from edcr.control_room.routine_runner import CancelToken
from edcr.control_room.workers import make_controls
from edcr.routines.transit import open_navigation_panel_after_arrival
from tests.test_undock_focus import LaunchRetryScenario
from tests.test_undock_focus import status as launch_status


class PauseInputTests(TestCase):
    def test_arrival_without_sleep_does_not_press_until_resumed(self):
        token = CancelToken()
        token.pause()
        waiting = Event()
        sent = Event()
        original_wait = token.wait_until_resumed

        def wait():
            waiting.set()
            original_wait()

        token.wait_until_resumed = wait
        target = SimpleNamespace(
            focus_left_panel=lambda **kwargs: sent.set() or SimpleNamespace(status="ok")
        )
        app = SimpleNamespace(_controls=target, _verbose_controls=False)
        with patch("edcr.control_room.workers.current_token", return_value=token):
            controls = make_controls(app, lambda _: None)
            runtime = SimpleNamespace(
                travel=SimpleNamespace(open_nav_panel_after_hyperspace_arrival=True),
                timing=SimpleNamespace(nav_panel_open_delay_s=0),
                controls=controls,
                progress_fn=lambda _: None,
            )
            worker = Thread(target=lambda: open_navigation_panel_after_arrival(runtime))
            worker.start()
            try:
                self.assertTrue(waiting.wait(1))
                self.assertFalse(sent.is_set())
            finally:
                token.resume()
                worker.join(1)
            self.assertTrue(sent.is_set())
            self.assertFalse(worker.is_alive())

    def worker_game(self, token):
        game = LaunchRetryScenario()
        patched = patch("edcr.control_room.workers.current_token", return_value=token)
        patched.start()
        self.addCleanup(patched.stop)
        game.controls = make_controls(
            SimpleNamespace(_controls=game.controls, _verbose_controls=False),
            lambda _: None,
        )
        return game

    def test_late_undock_does_not_guard_next_flight_input(self):
        for late_read in (4, 5):
            with self.subTest(late_read=late_read):
                token = CancelToken()
                game = self.worker_game(token)
                reads = 0

                def read(game=game, late_read=late_read):
                    nonlocal reads
                    reads += 1
                    if reads == late_read:
                        game.successful_attempt = 1
                    return launch_status(docked=reads <= late_read)

                game.read = read
                self.assertEqual(game.run().action, "NoTrack")
                token.pause()
                token.resume()
                self.assertEqual(game.controls.set_speed_full().status, "ok")
                self.assertEqual(reads, late_read)
                self.assertEqual(len(game.select_times), 1)

    def test_resume_retries_status_rewrite_before_launch(self):
        for recover in (True, False):
            with self.subTest(recover=recover):
                token = CancelToken()
                game = self.worker_game(token)
                game.successful_attempt = 1
                reads = 0

                def read(token=token, recover=recover):
                    nonlocal reads
                    reads += 1
                    if reads == 3:
                        token.pause()
                        token.resume()
                    if reads == 4 or (reads > 4 and not recover):
                        raise json.JSONDecodeError("partial", "", 0)
                    return launch_status()

                game.read = read
                if recover:
                    self.assertEqual(game.run().action, "NoTrack")
                    self.assertEqual(len(game.select_times), 1)
                else:
                    with self.assertRaisesRegex(
                        RuntimeError, "Status.json unavailable"
                    ):
                        game.run()
                    self.assertEqual(game.select_times, [])

    def test_launch_focus_is_reconfirmed_when_pause_occurs_after_read(self):
        from edcr.routines.docking import _undock_until_undocked
        from tests.fakes import FakeShipControls, FakeWatcher

        token = CancelToken()
        target = FakeShipControls()
        reads = 0

        def status():
            nonlocal reads
            reads += 1
            snapshot = SimpleNamespace(gui_focus=0, flags=SimpleNamespace(docked=True))
            if reads == 3:
                token.pause()
                token.resume()
            if reads > 3:
                snapshot.gui_focus = 6
            return snapshot

        with (
            patch("edcr.control_room.workers.current_token", return_value=token),
        ):
            controls = make_controls(
                SimpleNamespace(_controls=target, _verbose_controls=False),
                lambda _: None,
            )
            with self.assertRaisesRegex(RuntimeError, "Launch menu changed"):
                _undock_until_undocked(
                    controls,
                    FakeWatcher([]),
                    read_status_fn=status,
                    sleeper=lambda _: None,
                    progress_fn=lambda _: None,
                    step_delay_s=0,
                )
        self.assertNotIn("UI_Select", [call["action"] for call in target.calls])

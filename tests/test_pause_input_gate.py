from threading import Event, Thread
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from edcr.control_room.routine_runner import CancelToken
from edcr.control_room.workers import make_controls
from edcr.routines.transit import open_navigation_panel_after_arrival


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

    def test_input_guard_runs_after_resume_before_key(self):
        token = CancelToken()
        target = SimpleNamespace(ui_select=lambda: self.fail("stale key sent"))
        token.input_guard = lambda: (_ for _ in ()).throw(RuntimeError("focus changed"))
        with patch("edcr.control_room.workers.current_token", return_value=token):
            controls = make_controls(
                SimpleNamespace(_controls=target, _verbose_controls=False),
                lambda _: None,
            )
            with self.assertRaisesRegex(RuntimeError, "focus changed"):
                controls.ui_select()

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
            patch("edcr.routines.docking.current_token", return_value=token),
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

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from control_room import (
    ControlRoomApp,
)
from edcr.control_room.app import (
    ActivityLog,
)
from tests.builders import (
    FakeVersionSource as _FakeVersionSource,
)
from tests.builders import (
    make_runtime_context as _make_context,
)
from tests.control_room_harness import (
    HarnessActivityLog as _HarnessActivityLog,
)
from tests.control_room_harness import (
    TimerStub as _TimerStub,
)
from tests.fakes import write_text_plain


def setUpModule() -> None:
    from tests.fixtures.timezone import use_utc_timezone

    use_utc_timezone("edcr.control_room.app")


class ActivityLogTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)

    def test_activity_log_accepts_explicit_max_lines(self) -> None:
        activity = ActivityLog(max_lines=17)

        self.assertEqual(activity.max_lines, 17)

    def test_control_room_defaults_activity_log_max_lines_from_config(self) -> None:
        app = ControlRoomApp(
            _make_context(Path(self.tmpdir.name), activity_log_max_lines=17),
            version_source=_FakeVersionSource(),
            record_station_facts=lambda updates: None,
            write_state_file=write_text_plain,
        )

        self.assertEqual(app._activity_log_max_lines, 17)

    def test_control_room_injected_max_lines_override_config(self) -> None:
        app = ControlRoomApp(
            _make_context(Path(self.tmpdir.name), activity_log_max_lines=17),
            activity_log_max_lines=5,
            version_source=_FakeVersionSource(),
            record_station_facts=lambda updates: None,
            write_state_file=write_text_plain,
        )

        self.assertEqual(app._activity_log_max_lines, 5)

    def test_manual_scroll_pauses_auto_follow_for_ten_seconds(self) -> None:
        timer = _TimerStub()
        changes: list[bool] = []
        activity = _HarnessActivityLog(
            max_scroll_y=10.0, on_pause_changed=changes.append
        )
        activity.set_timer = lambda delay, callback, *args, **kwargs: timer  # type: ignore[method-assign]
        activity.scroll_y = 4.0

        activity.sync_auto_follow_to_scroll_position()

        self.assertFalse(activity.auto_scroll)
        self.assertEqual(changes, [True])
        self.assertIs(activity._resume_timer, timer)

    def test_reaching_bottom_resumes_auto_follow_immediately(self) -> None:
        changes: list[bool] = []
        activity = _HarnessActivityLog(
            max_scroll_y=10.0, on_pause_changed=changes.append
        )
        activity.auto_scroll = False
        activity._resume_timer = _TimerStub()
        activity.scroll_y = 10.0

        activity.sync_auto_follow_to_scroll_position()

        self.assertTrue(activity.auto_scroll)
        self.assertEqual(changes, [False])
        self.assertIsNone(activity._resume_timer)

    def test_pause_resets_existing_resume_timer(self) -> None:
        first_timer = _TimerStub()
        second_timer = _TimerStub()
        activity = _HarnessActivityLog(max_scroll_y=10.0)
        timers = iter([first_timer, second_timer])
        activity.set_timer = lambda delay, callback, *args, **kwargs: next(timers)  # type: ignore[method-assign]
        activity.scroll_y = 4.0

        activity.sync_auto_follow_to_scroll_position()
        activity.sync_auto_follow_to_scroll_position()

        self.assertTrue(first_timer.stopped)
        self.assertIs(activity._resume_timer, second_timer)


if __name__ == "__main__":
    unittest.main()

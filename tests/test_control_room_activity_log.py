from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from edcr.control_room.core import (
    ControlRoomCore,
)
from tests.builders import (
    FakeVersionSource as _FakeVersionSource,
)
from tests.builders import (
    make_runtime_context as _make_context,
)
from tests.fakes import write_text_plain


class ActivityLogTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)

    def test_control_room_defaults_activity_log_max_lines_from_config(self) -> None:
        app = ControlRoomCore(
            _make_context(Path(self.tmpdir.name), activity_log_max_lines=17),
            version_source=_FakeVersionSource(),
            record_station_facts=lambda updates: None,
            write_state_file=write_text_plain,
        )

        for index in range(18):
            app._log(f"entry {index}")
        self.assertEqual(
            [entry.message_text for entry in app._protocol_activity_log],
            [f"entry {index}" for index in range(1, 18)],
        )

    def test_control_room_injected_max_lines_override_config(self) -> None:
        app = ControlRoomCore(
            _make_context(Path(self.tmpdir.name), activity_log_max_lines=17),
            activity_log_max_lines=5,
            version_source=_FakeVersionSource(),
            record_station_facts=lambda updates: None,
            write_state_file=write_text_plain,
        )

        for index in range(6):
            app._log(f"entry {index}")
        self.assertEqual(
            [entry.message_text for entry in app._protocol_activity_log],
            [f"entry {index}" for index in range(1, 6)],
        )


if __name__ == "__main__":
    unittest.main()

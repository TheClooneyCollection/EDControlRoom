from __future__ import annotations

import shutil
from collections.abc import Callable
from functools import cache
from pathlib import Path
from unittest.mock import patch

from edcr.control_room.core import (
    ControlRoomCore,
)
from edcr.platform.input.base import InputTargetState
from edcr.runtime import RuntimeContext
from edcr.tts import AnnouncementId
from tests.builders import (
    FakeVersionSource as _FakeVersionSource,
)
from tests.fakes import write_text_plain

# The speech backend lookup is stable throughout a test run.
_cached_which = cache(shutil.which)


class FakeWorker:
    def __init__(self) -> None:
        self.cancelled = False

    def cancel(self) -> None:
        self.cancelled = True


class InputControllerStub:
    def __init__(self) -> None:
        self._target = InputTargetState(platform="macos", mode="foreground")

    def close(self) -> None:
        pass

    def set_wine_helper_target(self) -> InputTargetState:
        self._target = InputTargetState(
            platform="macos",
            mode="wine_helper",
            hwnd=42,
            pid=42,
            process_name="EliteDangerous64.exe",
            helper_version="0.1.0",
        )
        return self._target

    def input_status(self) -> dict:
        return {
            "wine_helper": {
                "fg": "EliteDangerous64.exe",
                "held": [],
                "target_alive": True,
            }
        }

    def current_target(self) -> InputTargetState:
        return self._target

    def set_foreground_target(self) -> InputTargetState:
        self._target = InputTargetState(platform="macos", mode="foreground")
        return self._target

    def set_pid_target(self, pid: int) -> InputTargetState:
        self._target = InputTargetState(platform="macos", mode="pid", pid=pid)
        return self._target

    def set_hwnd_target(self, hwnd: int) -> InputTargetState:
        raise RuntimeError("macOS does not support hwnd-targeted input.")

    def auto_target(
        self, process_name: str = "EliteDangerous64.exe", *, prefer: str = "pid"
    ) -> InputTargetState:
        if prefer == "hwnd":
            raise RuntimeError("macOS does not support hwnd-targeted input.")
        self._target = InputTargetState(
            platform="macos", mode="pid", pid=4242, process_name=process_name
        )
        return self._target


class HarnessApp(ControlRoomCore):
    def __init__(
        self,
        ctx: RuntimeContext,
        *,
        activity_log_max_lines: int | None = None,
        write_state_file: Callable[[Path, str], None] | None = None,
    ) -> None:
        # Most command flows only need to record what would be persisted. Tests
        # that restore state explicitly opt into the real filesystem writer.
        self.written_state: dict[Path, str] = {}
        self.version_source = _FakeVersionSource()
        self.station_facts: list = []
        with patch("edcr.tts.which", _cached_which):
            super().__init__(
                ctx,
                activity_log_max_lines=activity_log_max_lines,
                version_source=self.version_source,
                record_station_facts=self.station_facts.extend,
                write_state_file=(
                    self.written_state.__setitem__
                    if write_state_file is None
                    else write_state_file
                ),
            )
        self._journal_artifact_log_path = (
            ctx.config.control_room.state_file.parent / "control-room-artifact.log"
        )
        self.logged: list[str] = []

    def _log(self, msg: str) -> None:
        self.logged.append(msg)


class ShutdownHarnessApp(ControlRoomCore):
    def __init__(self, ctx: RuntimeContext) -> None:
        self.version_source = _FakeVersionSource()
        super().__init__(
            ctx,
            version_source=self.version_source,
            record_station_facts=lambda updates: None,
            write_state_file=write_text_plain,
        )
        self._journal_artifact_log_path = (
            ctx.config.control_room.state_file.parent / "control-room-artifact.log"
        )


class FakeTTS:
    def __init__(self) -> None:
        self.calls: list[tuple[AnnouncementId, dict[str, object]]] = []
        self.said: list[str] = []
        self.commander_name: str | None = None
        self.muted = False

    def announce(self, message_id: AnnouncementId, **values: object) -> None:
        self.calls.append((message_id, values))

    def set_commander_name(self, name: str | None) -> None:
        self.commander_name = name

    def render_announcement(
        self, message_id: AnnouncementId, **values: object
    ) -> str | None:
        return None

    def say(self, text: str) -> bool:
        self.said.append(text)
        return True

    def close(self) -> None:
        return None


class ArtifactLogHandleStub:
    def __init__(self) -> None:
        self.parts: list[str] = []
        self.flush_calls = 0
        self.close_calls = 0
        self.closed = False

    def write(self, value: str) -> int:
        self.parts.append(value)
        return len(value)

    def flush(self) -> None:
        self.flush_calls += 1

    def close(self) -> None:
        self.close_calls += 1
        self.closed = True

    def getvalue(self) -> str:
        return "".join(self.parts)


class EventSinkStub:
    def __init__(self) -> None:
        self.data_refresh_count = 0

    def publish_activity_log(self, entry) -> None:
        return None

    def publish_announcement(self, event) -> None:
        return None

    def publish_data_refresh(self) -> None:
        self.data_refresh_count += 1

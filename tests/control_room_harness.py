from __future__ import annotations

import shutil
from collections.abc import Callable
from functools import cache
from pathlib import Path
from unittest.mock import patch

from control_room import (
    ControlRoomApp,
)
from edcr.control_room.app import (
    ActivityLog,
)
from edcr.control_room.backend import ControlRoomBackendEventHandler
from edcr.platform.input.base import InputTargetState
from edcr.runtime import RuntimeContext
from edcr.tts import AnnouncementId
from tests.builders import (
    CachedThemeVariables as _CachedThemeVariables,
)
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


class HarnessApp(_CachedThemeVariables, ControlRoomApp):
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
        self.exit_calls = 0
        self._command_input = InputStub()

    def _log(self, msg: str) -> None:
        self.logged.append(msg)

    def call_from_thread(self, callback, *args, **kwargs):  # type: ignore[override]
        return callback(*args, **kwargs)

    def exit(self, result=None, return_code: int = 0, message=None) -> None:
        self.exit_calls += 1

    def _finalize_shutdown(self) -> None:
        if self._shutdown_finalized:
            return
        self._shutdown_finalized = True
        self.exit()

    def _refresh_market(self) -> None:  # type: ignore[override]
        return None

    def _refresh_trade_routes(self) -> None:  # type: ignore[override]
        return None

    def _refresh_haul_stats(self) -> None:  # type: ignore[override]
        return None

    def _refresh_status(self) -> None:  # type: ignore[override]
        return None

    def _show_resume_picker(self) -> None:  # type: ignore[override]
        if not self._saved_state.history:
            self._log("[dim]No saved command history yet.[/]")
            return
        self._resume_open = True
        self._resume_entries = self._filtered_resume_entries()

    def query_one(self, selector: str, widget_type=None):  # type: ignore[override]
        if selector == "#cmd":
            return self._command_input
        return super().query_one(selector, widget_type)


class WorkerGroupStub:
    def __init__(self) -> None:
        self.calls: list[tuple[object, str]] = []

    def cancel_group(self, app, group: str) -> None:
        self.calls.append((app, group))


class ShutdownHarnessApp(ControlRoomApp):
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
        self.exit_calls = 0

    def exit(self, result=None, return_code: int = 0, message=None) -> None:
        self.exit_calls += 1

    def _finalize_shutdown(self) -> None:
        if self._shutdown_finalized:
            return
        self._shutdown_finalized = True
        if self._journal_artifact_log_handle is not None:
            self._flush_journal_artifact_log()
            self._journal_artifact_log_handle.close()
            self._journal_artifact_log_handle = None
            self._journal_artifact_log_pending_writes = 0
        self._tts.close()
        self.exit()


class InputStub:
    def __init__(self) -> None:
        self.id = "cmd"
        self.placeholder = ""
        self.value = ""
        self.cursor_position = 0


class KeyEventStub:
    def __init__(self, key: str, *, character: str | None = None) -> None:
        self.key = key
        self.character = character
        self.prevented = False

    def prevent_default(self) -> None:
        self.prevented = True


class ActivityLogStub:
    def __init__(self, *, scroll_y: float = 0.0, max_scroll_y: float = 0.0) -> None:
        self.border_title = ""
        self.scroll_y = scroll_y
        self.max_scroll_y = max_scroll_y
        self.auto_scroll = True
        self.writes: list[dict[str, object]] = []

    @property
    def auto_follow_paused(self) -> bool:
        return not self.auto_scroll

    def write(self, content, **kwargs) -> None:
        self.writes.append({"content": content, **kwargs})


class TimerStub:
    def __init__(self) -> None:
        self.stopped = False

    def stop(self) -> None:
        self.stopped = True


class HarnessActivityLog(ActivityLog):
    def __init__(self, *, max_scroll_y: float, **kwargs) -> None:
        super().__init__(**kwargs)
        self._test_max_scroll_y = max_scroll_y

    @property
    def max_scroll_y(self) -> float:
        return self._test_max_scroll_y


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


class RemoteBackendStub:
    def __init__(self) -> None:
        self.interrupt_calls = 0

    def subscribe_events(self, handler: ControlRoomBackendEventHandler):
        def unsubscribe() -> None:
            return None

        return unsubscribe

    def publish_activity_log(self, entry) -> None:
        return None

    def publish_announcement(self, event) -> None:
        return None

    def publish_data_refresh(self) -> None:
        return None

    def submit_input(self, raw: str) -> None:
        return None

    def interrupt_active_routine(self) -> None:
        self.interrupt_calls += 1

    def exit_detaches_remote_session(self) -> bool:
        return True

    def dispatch_command(self, raw: str, *, skip_delay: bool | None = None) -> None:
        return None

    def dispatch_destination(
        self,
        destination: str,
        galaxy_map_settle: float,
        *,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        return None

    def dispatch_haul_loop(
        self,
        *,
        params: dict[str, str] | None = None,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        return None

    def dispatch_travel(
        self,
        *,
        system: str,
        station: str,
        manual_landing: bool = False,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        return None

    def handle_haul_prompt(self, value: str) -> None:
        return None

    def handle_haul_confirm_prompt(self, value: str) -> None:
        return None

    def load_trade_route(self, route, *, raw_command: str | None = None) -> None:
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

from __future__ import annotations

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from edcr.control_room.backend import ControlRoomBackend, LocalControlRoomBackend
from edcr.control_room.core import ControlRoomCore
from edcr.control_room.models import ReplaySelection
from edcr.control_room.protocol import (
    ActivityLogEntry,
    build_activity_log_entry,
)
from edcr.control_room.protocol.events import (
    ActivityLogAppendedEvent,
    AnnouncementEvent,
)
from edcr.control_room.protocol.sink import ControlRoomEventSink
from edcr.control_room_state import CommandHistoryEntry
from edcr.inara.trade_routes import TradeRoute
from edcr.runtime import RuntimeContext
from edcr.tts import AnnouncementId
from tests.builders import (
    FakeVersionSource as _FakeVersionSource,
)
from tests.builders import (
    make_runtime_context,
)
from tests.fakes import write_text_plain


def _make_context(journal_dir: Path) -> RuntimeContext:
    ctx = make_runtime_context(journal_dir)
    return replace(
        ctx,
        config=replace(
            ctx.config,
            tts=replace(
                ctx.config.tts, phrases={"arrival": "Arrived in {system_name}"}
            ),
        ),
    )


class _ProtocolHarnessApp(ControlRoomCore):
    def __init__(
        self, ctx: RuntimeContext, *, backend: ControlRoomBackend | None = None
    ) -> None:
        super().__init__(
            ctx,
            backend=backend,
            version_source=_FakeVersionSource(),
            record_station_facts=lambda updates: None,
            write_state_file=write_text_plain,
        )
        self._current_version = "1.2.3"


class _BackendStub(ControlRoomBackend):
    def subscribe_events(self, handler):
        return lambda: None

    def publish_activity_log(self, entry: ActivityLogEntry) -> None:
        return None

    def publish_announcement(self, event: AnnouncementEvent) -> None:
        return None

    def publish_data_refresh(self) -> None:
        return None

    def submit_input(self, raw: str) -> None:
        return None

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

    def load_trade_route(
        self, route: TradeRoute, *, raw_command: str | None = None
    ) -> None:
        return None


class _IntentRecorderBackend(_BackendStub):
    def __init__(self) -> None:
        self.dispatched_commands: list[tuple[str, bool | None]] = []
        self.dispatched_hauls: list[tuple[dict[str, str] | None, bool, str | None]] = []
        self.submitted_inputs: list[str] = []
        self.loaded_trade_routes: list[tuple[TradeRoute, str | None]] = []

    def submit_input(self, raw: str) -> None:
        self.submitted_inputs.append(raw)

    def dispatch_command(self, raw: str, *, skip_delay: bool | None = None) -> None:
        self.dispatched_commands.append((raw, skip_delay))

    def dispatch_haul_loop(
        self,
        *,
        params: dict[str, str] | None = None,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        self.dispatched_hauls.append((params, skip_delay, raw_command))

    def load_trade_route(
        self, route: TradeRoute, *, raw_command: str | None = None
    ) -> None:
        self.loaded_trade_routes.append((route, raw_command))


class _ExecutionRecorder:
    def __init__(self) -> None:
        self.dispatched_commands: list[tuple[str, bool | None]] = []
        self.dispatched_destinations: list[tuple[str, float, bool, str | None]] = []
        self.dispatched_hauls: list[tuple[dict[str, str] | None, bool, str | None]] = []
        self.dispatched_travels: list[tuple[str, str, bool, bool, str | None]] = []

    def submit_command(self, raw: str, *, skip_delay: bool | None = None) -> None:
        self.dispatched_commands.append((raw, skip_delay))

    def dispatch_destination(
        self,
        destination: str,
        galaxy_map_settle: float,
        *,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        self.dispatched_destinations.append(
            (destination, galaxy_map_settle, skip_delay, raw_command)
        )

    def dispatch_haul_loop(
        self,
        *,
        params: dict[str, str] | None = None,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        self.dispatched_hauls.append((params, skip_delay, raw_command))

    def dispatch_travel(
        self,
        *,
        system: str,
        station: str,
        manual_landing: bool = False,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        self.dispatched_travels.append(
            (system, station, manual_landing, skip_delay, raw_command)
        )

    def load_trade_route(
        self, route: TradeRoute, *, raw_command: str | None = None
    ) -> None:
        return None

    def handle_haul_prompt(self, value: str) -> None:
        return None

    def handle_haul_confirm_prompt(self, value: str) -> None:
        return None

    def cancel_active_routine(self, *, stop_mode="toggle") -> None:
        return None


class _SinkRecorder(ControlRoomEventSink):
    def __init__(self) -> None:
        self.activity_messages: list[str] = []
        self.announcement_ids: list[str] = []
        self.data_refresh_count = 0

    def publish_activity_log(self, entry: ActivityLogEntry) -> None:
        self.activity_messages.append(entry.message_text)

    def publish_announcement(self, event: AnnouncementEvent) -> None:
        self.announcement_ids.append(event.announcement_id)

    def publish_data_refresh(self) -> None:
        self.data_refresh_count += 1


class ControlRoomProtocolSnapshotTests(unittest.TestCase):
    def test_build_activity_log_entry_preserves_markup_for_remote_rendering(
        self,
    ) -> None:
        entry = build_activity_log_entry("[green]Connected.[/]")

        self.assertEqual(entry.message_text, "[green]Connected.[/]")

    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.app = _ProtocolHarnessApp(_make_context(Path(self.tmpdir.name)))

    def test_log_records_protocol_activity_entry(self) -> None:
        self.app._log("[yellow]Docked at Jameson Memorial[/]")

        self.assertEqual(len(self.app._protocol_activity_log), 1)
        entry = self.app._protocol_activity_log[0]
        self.assertEqual(entry.message_text, "[yellow]Docked at Jameson Memorial[/]")

    def test_announce_tts_records_protocol_announcement_event_even_when_local_tts_disabled(
        self,
    ) -> None:
        self.app._announce_tts(AnnouncementId.ARRIVAL, system_name="Sol")

        self.assertEqual(len(self.app._protocol_announcements), 1)
        event = self.app._protocol_announcements[0]
        self.assertEqual(event.announcement_id, "arrival")
        self.assertEqual(event.message_text, "Arrived in Sol")
        self.assertEqual(event.message_values, {"system_name": "Sol"})

    def test_announcement_event_is_client_local_intent_only(self) -> None:
        event = AnnouncementEvent(
            announcement_id="arrival",
            message_text="Arrived in Sol",
            message_values={"system_name": "Sol"},
        )

        self.assertEqual(event.announcement_id, "arrival")
        self.assertEqual(event.message_text, "Arrived in Sol")
        self.assertEqual(event.message_values["system_name"], "Sol")

    def test_local_backend_is_attached_and_streams_activity_events(self) -> None:
        received: list[object] = []
        unsubscribe = self.app.backend.subscribe_events(received.append)

        self.app._log("[green]Observer ready[/]")
        unsubscribe()
        self.app._log("[green]Ignored after unsubscribe[/]")

        self.assertIsInstance(self.app.backend, LocalControlRoomBackend)
        self.assertEqual(len(received), 1)
        self.assertIsInstance(received[0], ActivityLogAppendedEvent)
        self.assertEqual(received[0].entry.message_text, "[green]Observer ready[/]")

    def test_local_backend_forwards_events_to_external_sink(self) -> None:
        recorder = _SinkRecorder()
        self.app._protocol_event_sink = recorder

        self.app._log("[green]Observer ready[/]")
        self.app._announce_tts(AnnouncementId.ARRIVAL, system_name="Sol")

        self.assertEqual(recorder.activity_messages, ["[green]Observer ready[/]"])
        self.assertEqual(recorder.announcement_ids, ["arrival"])

    def test_handle_event_publishes_data_refresh_to_external_sink(self) -> None:
        app = _ProtocolHarnessApp(_make_context(Path(self.tmpdir.name)))
        recorder = _SinkRecorder()
        app._protocol_event_sink = recorder

        app._handle_event({"event": "FSDTarget", "Name": "Achenar"})
        app._finalize_shutdown()

        self.assertEqual(recorder.data_refresh_count, 1)

    def test_dispatch_command_routes_through_execution_dependency(self) -> None:
        backend = _IntentRecorderBackend()
        execution = _ExecutionRecorder()
        app = _ProtocolHarnessApp(
            _make_context(Path(self.tmpdir.name)),
            backend=backend,
        )
        app._dependencies = replace(app._dependencies, execution=execution)

        app._dispatch_command("commands", skip_delay=True)

        self.assertEqual(execution.dispatched_commands, [("commands", True)])

    def test_resume_execute_selected_dispatches_through_execution(self) -> None:
        backend = _IntentRecorderBackend()
        execution = _ExecutionRecorder()
        app = _ProtocolHarnessApp(
            _make_context(Path(self.tmpdir.name)),
            backend=backend,
        )
        app._dependencies = replace(app._dependencies, execution=execution)
        app._resume_entries = [
            ReplaySelection(
                entry=CommandHistoryEntry(raw="jump", command="jump", timestamp="1"),
                label="jump",
                detail="jump",
            )
        ]

        app._resume_execute_selected()

        self.assertFalse(app._resume_open)
        self.assertEqual(execution.dispatched_commands, [("jump", None)])


if __name__ == "__main__":
    unittest.main()

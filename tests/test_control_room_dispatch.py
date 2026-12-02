from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from edcr.binding_lookup import build_binding_lookup
from edcr.config import (
    AppConfig,
    ControlRoomConfig,
    PiperVoiceConfig,
    TTSConfig,
)
from edcr.control_room import commands as control_room_commands
from edcr.control_room.models import (
    HaulStats,
)
from edcr.control_room.workers import (
    PendingRoutineCancelled,
    RoutineCancelled,
)
from edcr.control_room_state import CommandHistoryEntry
from edcr.platform.input.base import InputTargetState
from edcr.runtime import ResolvedPath, RuntimeContext
from edcr.tts import AnnouncementId, NullSpeechBackend, PiperSpeechBackend, TTSAnnouncer
from edcr.version import GitHubRelease
from tests.builders import (
    make_runtime_context as _make_context,
)
from tests.control_room_harness import (
    FakeTTS as _FakeTTS,
)
from tests.control_room_harness import (
    HarnessApp as _HarnessApp,
)
from tests.control_room_harness import (
    InputControllerStub as _InputControllerStub,
)
from tests.control_room_harness import (
    InputStub as _InputStub,
)
from tests.control_room_harness import (
    KeyEventStub as _KeyEventStub,
)
from tests.fakes import write_text_plain


def setUpModule() -> None:
    from tests.fixtures.timezone import use_utc_timezone

    use_utc_timezone("edcr.control_room.core")


class ControlRoomDispatchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.app = _HarnessApp(_make_context(Path(self.tmpdir.name)))
        self.addCleanup(self._close_artifact_log)

    def _close_artifact_log(self) -> None:
        if self.app._journal_artifact_log_handle is not None:
            self.app._journal_artifact_log_handle.close()
            self.app._journal_artifact_log_handle = None

    def _last_history(self) -> CommandHistoryEntry | None:
        history = self.app._saved_state.history
        return history[-1] if history else None

    def test_unknown_verb_logs_warning_and_records_history(self) -> None:
        self.app._dispatch_command("frobnicate now")

        output = "\n".join(self.app.logged)
        self.assertIn("Unknown command: frobnicate now", output)
        entry = self._last_history()
        self.assertIsNotNone(entry)
        self.assertEqual(entry.command, "frobnicate")
        self.assertEqual(entry.raw, "frobnicate now")
        self.assertEqual(entry.params, {"value": "now"})
        saved = json.loads(self.app.written_state[self.app._state_path])
        self.assertEqual(saved["history"][-1]["raw"], "frobnicate now")

    def test_invalid_buy_amount_records_history(self) -> None:
        self.app._controls = object()
        self.app._dispatch_command("buy aluminium 0")

        output = "\n".join(self.app.logged)
        self.assertIn("Invalid amount", output)
        entry = self._last_history()
        self.assertIsNotNone(entry)
        self.assertEqual(entry.command, "buy")
        self.assertEqual(entry.raw, "buy aluminium 0")
        self.assertEqual(entry.params, {"target": "aluminium", "amount": None})

    def test_buy_multi_word_item_records_full_target_and_defaults_to_max(self) -> None:
        self.app._controls = object()
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_sleeper = lambda: lambda _: None
        self.app._make_watcher = lambda: object()
        self.app._run_in_thread = lambda fn: fn()

        captured: dict[str, object] = {}

        def fake_market_buy(controls, watcher, **kwargs):
            captured["kwargs"] = kwargs
            return None

        with patch("edcr.control_room.routines_trade.market_buy", new=fake_market_buy):
            self.app._dispatch_command("buy food cartridges")

        entry = self._last_history()
        self.assertIsNotNone(entry)
        self.assertEqual(entry.command, "buy")
        self.assertEqual(entry.raw, "buy food cartridges")
        self.assertEqual(entry.params, {"target": "food cartridges", "amount": "MAX"})
        self.assertEqual(captured["kwargs"]["target"], "food cartridges")
        self.assertEqual(captured["kwargs"]["amount"], "MAX")

    def test_verb_routing_is_case_insensitive(self) -> None:
        self.app._dispatch_command("HELP set_dest")

        output = "\n".join(self.app.logged)
        self.assertIn("dest <system>", output)
        entry = self._last_history()
        self.assertIsNotNone(entry)
        self.assertEqual(entry.command, "help")

    def test_home_without_saved_system_reports_error(self) -> None:
        self.app._dispatch_command("home")

        output = "\n".join(self.app.logged)
        self.assertIn("Home system is not set", output)
        entry = self._last_history()
        self.assertIsNotNone(entry)
        self.assertEqual(entry.command, "home")
        self.assertEqual(entry.raw, "home")

    def test_home_routes_to_saved_system(self) -> None:
        self.app._config = replace(
            self.app._config,
            control_room=replace(
                self.app._config.control_room,
                home_system="Achenar",
            ),
        )
        captured: dict[str, object] = {}

        def fake_cmd_dest(app, destination, *, skip_delay=False, raw_command=None):
            captured["destination"] = destination
            captured["skip_delay"] = skip_delay
            captured["raw_command"] = raw_command

        with patch("edcr.control_room.routines_nav.cmd_dest", new=fake_cmd_dest):
            self.app._dispatch_command("home")

        self.assertEqual(captured["destination"], "Achenar")
        self.assertEqual(captured["raw_command"], "home")

    def test_dest_home_routes_to_saved_system(self) -> None:
        self.app._controls = object()
        self.app._config = replace(
            self.app._config,
            control_room=replace(
                self.app._config.control_room,
                home_system="Achenar",
            ),
        )

        self.app._dispatch_command("dest home")

        self.assertEqual(self.app._prompt_state.dest_prompt_destination, "Achenar")
        self.assertEqual(self.app._prompt_state.dest_prompt_raw_command, "dest home")

    def test_dest_home_requires_saved_home_system(self) -> None:
        self.app._controls = object()

        self.app._dispatch_command("dest home")

        output = "\n".join(self.app.logged)
        self.assertIn("Home system is not set", output)
        self.assertEqual(self.app._prompt_state.dest_prompt_destination, "")

    def test_home_set_updates_config_file_and_runtime_config(self) -> None:
        config_path = Path(self.tmpdir.name) / "config.toml"
        config_path.write_text(
            """
[paths]

[controls]

[runtime]
""".strip()
            + "\n",
            encoding="utf-8",
        )
        self.app._config_path = config_path

        self.app._dispatch_command("home set Shinrarta Dezhra")

        self.assertEqual(self.app._config.control_room.home_system, "Shinrarta Dezhra")
        saved = config_path.read_text(encoding="utf-8")
        self.assertIn('home_system = "Shinrarta Dezhra"', saved)
        entry = self._last_history()
        self.assertIsNotNone(entry)
        self.assertEqual(entry.command, "home")
        self.assertEqual(entry.params, {"mode": "set", "system": "Shinrarta Dezhra"})

    def _piper_app_voice(self) -> tuple[Path, Path, list[list[str]]]:
        voices = Path(self.tmpdir.name) / "voices"
        cori = voices / "cori" / "en_GB-cori-high.onnx"
        jenny = voices / "jenny" / "en_GB-jenny_dioco-medium.onnx"
        for model in (cori, jenny):
            model.parent.mkdir(parents=True)
            model.write_bytes(b"")
        started: list[list[str]] = []
        backend = PiperSpeechBackend(
            PiperVoiceConfig(executable=Path("piper"), model=cori),
            start_process=lambda args: started.append(args),
            play=lambda wav_path: None,
        )
        self.addCleanup(shutil.rmtree, backend._output_dir, True)
        self.app._tts = TTSAnnouncer(
            TTSConfig(enabled=False), platform_name="macos", backend=backend
        )
        return cori, jenny, started

    def test_voice_set_switches_model_and_tuning_then_save_writes_config(self) -> None:
        cori, jenny, _ = self._piper_app_voice()
        config_path = Path(self.tmpdir.name) / "config.toml"
        config_path.write_text(
            "[paths]\n\n[controls]\n\n[runtime]\n\n[tts.piper]\n# keep me\nmodel = 'old.onnx'\n",
            encoding="utf-8",
        )
        self.app._config_path = config_path

        self.app._dispatch_command(
            "voice set model=en_GB-jenny_dioco-medium length_scale=0.85 volume=1.4"
        )
        self.app._dispatch_command("voice set volume=default noise_scale=0.5")
        self.app._dispatch_command("voice save")

        voice = self.app._tts.piper_voice
        self.assertEqual(voice.model, jenny)
        self.assertEqual(
            (voice.length_scale, voice.noise_scale, voice.volume), (0.85, 0.5, None)
        )
        self.assertEqual(self.app._config.tts.piper, voice)
        saved = config_path.read_text(encoding="utf-8")
        self.assertIn("# keep me", saved)
        self.assertIn(f"model = {json.dumps(str(jenny))}", saved)
        self.assertIn("length_scale = 0.85", saved)
        self.assertIn("noise_scale = 0.5", saved)
        self.assertNotIn("volume", saved)
        self.assertIn("en_GB-cori-high", "\n".join(self.app.logged))

    def test_voice_set_rejects_unknown_voice_and_bad_numbers(self) -> None:
        cori, _, _ = self._piper_app_voice()

        for command in (
            "voice set model=nope",
            "voice set length_scale=0",
            "voice set volume=loud",
            "voice set pitch=2",
            "voice set 0.9",
        ):
            self.app._dispatch_command(command)

        self.assertEqual(
            self.app._tts.piper_voice,
            PiperVoiceConfig(executable=Path("piper"), model=cori),
        )
        output = "\n".join(self.app.logged)
        self.assertIn("Unknown voice: nope", output)
        self.assertIn("Bad value for length_scale: 0", output)
        self.assertIn("Bad value for volume: loud", output)
        self.assertIn("Unknown voice setting: pitch", output)
        self.assertIn("Usage: voice", output)

    def test_say_speaks_text_and_reports_when_tts_is_off(self) -> None:
        self.app._tts = _FakeTTS()
        self.app._dispatch_command("say Fly safe, Commander")
        self.app._dispatch_command("say")
        self.assertEqual(self.app._tts.said, ["Fly safe, Commander"])
        self.assertIn("Usage: say <text>", "\n".join(self.app.logged))
        # Pages and the hub voice get it like a callout; a node the hub muted only sends it up.
        self.app._tts.muted = True
        self.app._dispatch_command("say Hub only")
        self.assertEqual(self.app._tts.said, ["Fly safe, Commander"])
        self.assertEqual(
            [
                (a.announcement_id, a.message_text)
                for a in self.app._protocol_announcements
            ],
            [("say", "Fly safe, Commander"), ("say", "Hub only")],
        )
        self.app._tts.muted = False

        self._piper_app_voice()
        self.app._dispatch_command("say hello")
        self.app._dispatch_command("voice")
        output = "\n".join(self.app.logged)
        self.assertIn("TTS is off, nothing spoken.", output)
        self.assertIn("en_GB-jenny_dioco-medium", output)

    def test_voice_without_piper_explains_restart(self) -> None:
        self.app._tts = TTSAnnouncer(
            TTSConfig(enabled=False), platform_name="macos", backend=NullSpeechBackend()
        )
        self.app._dispatch_command("voice set volume=1")
        self.assertIn("No Piper voice is running.", "\n".join(self.app.logged))

    def test_home_set_without_argument_uses_current_system(self) -> None:
        config_path = Path(self.tmpdir.name) / "config.toml"
        config_path.write_text(
            """
[paths]

[controls]

[runtime]
""".strip()
            + "\n",
            encoding="utf-8",
        )
        self.app._config_path = config_path
        self.app._ship.system = "Sol"

        self.app._dispatch_command("home set")

        self.assertEqual(self.app._config.control_room.home_system, "Sol")
        saved = config_path.read_text(encoding="utf-8")
        self.assertIn('home_system = "Sol"', saved)
        entry = self._last_history()
        self.assertIsNotNone(entry)
        self.assertEqual(entry.command, "home")
        self.assertEqual(entry.params, {"mode": "set", "system": "Sol"})

    def test_home_set_without_argument_requires_known_current_system(self) -> None:
        self.app._ship.system = None

        self.app._dispatch_command("home set")

        output = "\n".join(self.app.logged)
        self.assertIn("Cannot infer a home system yet", output)
        entry = self._last_history()
        self.assertIsNotNone(entry)
        self.assertEqual(entry.command, "home")
        self.assertEqual(entry.raw, "home set")

    def test_home_set_creates_repo_config_when_running_from_example_fallback(
        self,
    ) -> None:
        original_cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            config_path = temp_root / "config.example.toml"
            config_path.write_text(
                """
[paths]

[controls]

[runtime]
""".strip()
                + "\n",
                encoding="utf-8",
            )
            self.app._config_path = config_path
            self.app._config_loaded_from_example_fallback = True

            try:
                os.chdir(temp_root)
                self.app._dispatch_command("home set Sol")
            finally:
                os.chdir(original_cwd)

            created = temp_root / "config.toml"
            self.assertTrue(created.exists())
            self.assertIn('home_system = "Sol"', created.read_text(encoding="utf-8"))

    def test_history_alias_opens_replay_picker(self) -> None:
        self.app._saved_state.history = [
            CommandHistoryEntry(raw="dock", command="dock", timestamp="1"),
        ]

        self.app._dispatch_command("history")

        self.assertTrue(self.app._resume_open)
        entry = self._last_history()
        self.assertEqual(entry.command, "replay")

    def test_ctrl_r_opens_replay_picker_when_command_input_has_focus(self) -> None:
        self.app._saved_state.history = [
            CommandHistoryEntry(raw="dock", command="dock", timestamp="1"),
        ]
        event = _KeyEventStub("ctrl+r")

        self.app.on_key(event)

        self.assertTrue(event.prevented)
        self.assertTrue(self.app._resume_open)

    def test_replay_command_does_not_execute_selected_entry_from_same_enter(
        self,
    ) -> None:
        self.app._saved_state.history = [
            CommandHistoryEntry(raw="jump", command="jump", timestamp="1"),
        ]
        self.app._time_fn = lambda: 100.0

        class _SubmittedEvent:
            def __init__(self, input_widget) -> None:
                self.value = "replay"
                self.input = input_widget

        self.app.on_input_submitted(_SubmittedEvent(self.app._command_input))
        executions: list[str] = []
        self.app._resume_execute_selected = lambda: executions.append("executed")  # type: ignore[method-assign]

        first_enter = _KeyEventStub("enter")
        self.app.on_key(first_enter)

        self.assertTrue(first_enter.prevented)
        self.assertTrue(self.app._resume_open)
        self.assertEqual(executions, [])

        self.app._time_fn = lambda: 101.0
        second_enter = _KeyEventStub("enter")
        self.app.on_key(second_enter)

        self.assertTrue(second_enter.prevented)
        self.assertEqual(executions, ["executed"])

    def test_exit_alias_requests_shutdown(self) -> None:
        self.app._dispatch_command("exit")

        self.assertTrue(self.app._shutdown_requested)
        entry = self._last_history()
        self.assertEqual(entry.command, "quit")
        self.assertEqual(entry.raw, "exit")

    def test_blank_command_is_ignored(self) -> None:
        original_history_count = len(self.app._saved_state.history)

        control_room_commands.dispatch(self.app, "")

        self.assertEqual(len(self.app._saved_state.history), original_history_count)

    def test_verbose_on_toggles_state_and_records_history(self) -> None:
        self.app._dispatch_command("verbose on")

        self.assertTrue(self.app._verbose_controls)
        entry = self._last_history()
        self.assertEqual(entry.command, "verbose")
        self.assertEqual(entry.params, {"value": "on"})

    def test_instant_toggle_flips_runtime_mode_and_records_history(self) -> None:
        self.app._dispatch_command("instant")

        self.assertTrue(self.app._instant_mode)
        self.assertTrue(self.app._saved_state.instant_mode)
        entry = self._last_history()
        self.assertEqual(entry.command, "instant")
        self.assertEqual(entry.params, {"value": ""})
        self.assertIn("Instant mode on", "\n".join(self.app.logged))

    def test_instant_off_restores_configured_delay(self) -> None:
        self.app._instant_mode = True

        self.app._dispatch_command("instant off")

        self.assertFalse(self.app._instant_mode)
        self.assertFalse(self.app._saved_state.instant_mode)
        self.assertIn("Instant mode off", "\n".join(self.app.logged))

    def test_startup_starts_configured_wine_helper_and_logs_failure_without_fallback(
        self,
    ) -> None:
        controller = _InputControllerStub()
        controller._target = InputTargetState(
            platform="macos", mode="wine_helper", process_name="EliteDangerous64.exe"
        )
        self.app = _HarnessApp(
            _make_context(Path(self.tmpdir.name), input_controller=controller)
        )
        self.app._log_startup_modes()
        self.assertEqual(controller.current_target().helper_version, "0.1.0")

        failing = _InputControllerStub()
        failing._target = InputTargetState(
            platform="macos", mode="wine_helper", process_name="EliteDangerous64.exe"
        )

        def refuse() -> InputTargetState:
            raise RuntimeError("wine helper not reachable on 127.0.0.1:47811")

        failing.set_wine_helper_target = refuse
        self.app = _HarnessApp(
            _make_context(Path(self.tmpdir.name), input_controller=failing)
        )
        self.app._log_startup_modes()
        self.assertEqual(failing.current_target().mode, "wine_helper")
        self.assertIn(
            "Wine helper startup failed: wine helper not reachable",
            "\n".join(self.app.logged),
        )

    def test_set_input_switches_helper_foreground_and_pid_and_reports_status(
        self,
    ) -> None:
        controller = _InputControllerStub()
        self.app = _HarnessApp(
            _make_context(Path(self.tmpdir.name), input_controller=controller)
        )
        self.app._dispatch_command("set_input wine_helper")
        self.assertEqual(controller.current_target().mode, "wine_helper")
        self.assertEqual(self._last_history().command, "set_input")
        self.assertEqual(
            self.app._describe_input_target(),
            "wine helper (EliteDangerous64.exe hwnd 0x2A, helper 0.1.0)",
        )
        self.app._dispatch_command("set_input foreground")
        self.assertEqual(controller.current_target().mode, "foreground")
        self.app._dispatch_command("set_input pid 99")
        self.assertEqual(controller.current_target().pid, 99)
        self.app._dispatch_command("set_input pid")
        self.assertEqual(controller.current_target().pid, 4242)
        self.app._dispatch_command("set_input unknown")
        self.assertIn("Usage: set_input", "\n".join(self.app.logged))
        self.assertEqual(controller.current_target().pid, 4242)

    def test_set_pid_auto_targets_default_process_name(self) -> None:
        self.app = _HarnessApp(
            _make_context(
                Path(self.tmpdir.name), input_controller=_InputControllerStub()
            )
        )

        self.app._dispatch_command("set_pid")

        self.assertIn(
            "Input target: pid 4242 (EliteDangerous64.exe)", "\n".join(self.app.logged)
        )
        entry = self._last_history()
        self.assertIsNotNone(entry)
        self.assertEqual(entry.command, "set_pid")

    def test_set_pid_foreground_clears_target(self) -> None:
        controller = _InputControllerStub()
        controller.set_pid_target(999)
        self.app = _HarnessApp(
            _make_context(Path(self.tmpdir.name), input_controller=controller)
        )

        self.app._dispatch_command("set_pid foreground")

        self.assertIn("Input target: foreground window", "\n".join(self.app.logged))

    def test_set_hwnd_reports_platform_unsupported_error(self) -> None:
        self.app = _HarnessApp(
            _make_context(
                Path(self.tmpdir.name), input_controller=_InputControllerStub()
            )
        )

        self.app._dispatch_command("set_hwnd")

        self.assertIn(
            "does not support hwnd-targeted input", "\n".join(self.app.logged)
        )

    def test_load_saved_state_restores_persisted_instant_mode(self) -> None:
        self.app._write_state_file = write_text_plain
        self.app._instant_mode = True
        self.app._save_saved_state()
        self.app._instant_mode = False

        self.app._load_saved_state()

        self.assertTrue(self.app._instant_mode)

    def test_load_saved_state_restores_persisted_session_summary(self) -> None:
        self.app._write_state_file = write_text_plain
        self.app._haul_stats.session_started_at = 100.0
        self.app._haul_stats.session_active = True
        self.app._haul_stats.accumulated_profit = 1_250_000
        self.app._haul_stats.completed_runs = 3
        self.app._haul_stats.total_run_elapsed_s = 900.0
        self.app._haul_stats.last_run_profit = 400_000
        self.app._haul_stats.last_run_elapsed_s = 240.0
        self.app._time_fn = lambda: 460.0
        self.app._save_saved_state()

        self.app._haul_stats = HaulStats()
        self.app._time_fn = lambda: 500.0

        self.app._load_saved_state()

        self.assertEqual(self.app._haul_stats.accumulated_profit, 1_250_000)
        self.assertEqual(self.app._haul_stats.completed_runs, 3)
        self.assertEqual(self.app._haul_stats.total_run_elapsed_s, 900.0)
        self.assertEqual(self.app._haul_stats.last_run_profit, 400_000)
        self.assertEqual(self.app._haul_stats.last_run_elapsed_s, 240.0)
        self.assertIsNone(self.app._haul_stats.session_started_at)
        self.assertEqual(self.app._haul_stats.session_elapsed_s, 360.0)

    def test_load_saved_state_clears_persisted_session_when_configured(self) -> None:
        self.app._write_state_file = write_text_plain
        self.app._haul_stats.session_started_at = 50.0
        self.app._haul_stats.accumulated_profit = 999_000
        self.app._time_fn = lambda: 200.0
        self.app._save_saved_state()
        self.app._haul_stats = HaulStats()
        self.app._config = replace(
            self.app._config,
            control_room=replace(
                self.app._config.control_room,
                clear_session_on_launch=True,
            ),
        )
        self.app._time_fn = lambda: 300.0

        self.app._load_saved_state()

        self.assertEqual(self.app._haul_stats.accumulated_profit, 0)
        self.assertEqual(self.app._haul_stats.completed_runs, 0)
        self.assertIsNone(self.app._haul_stats.last_run_profit)
        self.assertIsNone(self.app._haul_stats.session_started_at)
        self.assertIn(
            "Cleared persisted haul session on launch.", "\n".join(self.app.logged)
        )

    def test_log_startup_modes_reports_instant_mode_state(self) -> None:
        self.app._instant_mode = True

        self.app._log_startup_modes()

        self.assertIn(
            "Instant mode on — control with: instant", "\n".join(self.app.logged)
        )

    def test_new_session_clears_persisted_session_and_records_history(self) -> None:
        self.app._haul_stats.station_1_buying = "Aluminium"
        self.app._haul_stats.station_2_buying = "Bertrandite"
        self.app._haul_stats.station_1 = "Pawelczyk Dock"
        self.app._haul_stats.station_2 = "Hutton Orbital"
        self.app._haul_stats.active = True
        self.app._haul_stats.clean_run_active = True
        self.app._haul_stats.current_run_started_at = 100.0
        self.app._haul_stats.current_run_profit = 250_000
        self.app._haul_stats.session_started_at = 50.0
        self.app._haul_stats.accumulated_profit = 900_000
        self.app._haul_stats.cargo_moved_t = 640
        self.app._haul_stats.completed_runs = 2
        self.app._haul_stats.total_run_elapsed_s = 600.0
        self.app._haul_stats.last_run_profit = 450_000
        self.app._haul_stats.last_run_elapsed_s = 200.0
        self.app._time_fn = lambda: 300.0

        self.app._dispatch_command("new_session")

        self.assertEqual(self.app._haul_stats.session_started_at, 300.0)
        self.assertEqual(self.app._haul_stats.accumulated_profit, 0)
        self.assertEqual(self.app._haul_stats.cargo_moved_t, 0)
        self.assertEqual(self.app._haul_stats.current_run_profit, 0)
        self.assertEqual(self.app._haul_stats.completed_runs, 0)
        self.assertEqual(self.app._haul_stats.total_run_elapsed_s, 0.0)
        self.assertIsNone(self.app._haul_stats.last_run_profit)
        self.assertEqual(self.app._saved_state.session_profit, 0)
        self.assertIn(
            "Started a new persisted haul session.", "\n".join(self.app.logged)
        )
        entry = self._last_history()
        self.assertEqual(entry.command, "new_session")

    def test_clear_alias_clears_persisted_session_and_records_history(self) -> None:
        self.app._haul_stats.accumulated_profit = 123_000
        self.app._haul_stats.session_started_at = 50.0
        self.app._time_fn = lambda: 300.0

        self.app._dispatch_command("clear")

        self.assertEqual(self.app._haul_stats.accumulated_profit, 0)
        self.assertIsNone(self.app._haul_stats.session_started_at)
        entry = self._last_history()
        self.assertEqual(entry.command, "new_session")

    def test_stop_freezes_persisted_session_elapsed_time(self) -> None:
        self.app._haul_stats.session_started_at = 50.0
        self.app._haul_stats.session_active = True
        self.app._haul_stats.accumulated_profit = 123_000
        self.app._time_fn = lambda: 300.0

        self.app._dispatch_command("stop")

        self.assertIsNone(self.app._haul_stats.session_started_at)
        self.assertFalse(self.app._haul_stats.session_active)
        self.assertEqual(self.app._haul_stats.session_elapsed_s, 250.0)
        self.assertEqual(self.app._saved_state.session_elapsed_seconds, 250.0)
        self.assertFalse(self.app._saved_state.session_active)
        self.assertIn("Stopped the persisted haul session.", "\n".join(self.app.logged))
        entry = self._last_history()
        self.assertEqual(entry.command, "stop")

    def _start_timer_test_haul(self, now: float) -> None:
        self.app._time_fn = lambda: now
        self.app._start_haul_stats(
            tracking=False,
            station_1_buying="Gold",
            station_2_buying="Silver",
            station_1="Alpha",
            station_2="Beta",
        )

    def _assert_timer_views(self, session: float, elapsed: float | None) -> None:
        from edcr.control_room.dependencies import LocalControlRoomDataSource
        from edcr.control_room.rendering import fmt_duration, haul_stats_markup

        remote = LocalControlRoomDataSource(self.app).current().haul_session
        self.assertEqual(remote.session_elapsed_s, session)
        self.assertEqual(remote.current_run_elapsed_s, elapsed)
        for stats in (self.app._haul_stats, remote):
            markup = haul_stats_markup(
                stats, current_balance=None, today_totals=None, now_fn=self.app._time_fn
            )
            self.assertIn(
                f"[dim]{'Session':<12}[/]  {fmt_duration(session) if session else '—'}",
                markup,
            )
            self.assertIn(f"[dim]{'Elapsed':<12}[/]  {fmt_duration(elapsed)}", markup)

    def test_routine_cleanup_freezes_local_and_remote_timers_until_next_start(
        self,
    ) -> None:
        self._start_timer_test_haul(100.0)
        self.app._active_routine_name = "haul"
        self.app._time_fn = lambda: 160.0
        self.app._clear_routine()
        self._assert_timer_views(60.0, 60.0)
        self.app._time_fn = lambda: 400.0
        self._assert_timer_views(60.0, 60.0)
        self.assertEqual(self.app._saved_state.session_elapsed_seconds, 60.0)

        self._start_timer_test_haul(500.0)
        self.app._time_fn = lambda: 520.0
        self._assert_timer_views(20.0, 20.0)
        self.app._stop_haul_stats()
        self.app._time_fn = lambda: 900.0
        self.app._stop_haul_stats()
        self._assert_timer_views(20.0, 20.0)

    def test_stopping_paused_haul_excludes_pause_and_idle_time(self) -> None:
        self._start_timer_test_haul(100.0)
        self.app._time_fn = lambda: 160.0
        self.app._pause_haul_stats()
        self.app._time_fn = lambda: 300.0
        self.app._stop_haul_stats()
        self.app._time_fn = lambda: 400.0
        self._assert_timer_views(60.0, 60.0)
        self._start_timer_test_haul(500.0)
        self.app._time_fn = lambda: 530.0
        self._assert_timer_views(30.0, 30.0)

    def test_stop_preserves_docked_cycle_duration_and_final_completed_elapsed(
        self,
    ) -> None:
        from edcr.control_room.haul_tracking import finalize_completed_haul_run

        for completed in (False, True):
            with self.subTest(completed=completed):
                self.app._haul_stats = HaulStats()
                self._start_timer_test_haul(100.0)
                self.app._haul_stats.clean_run_active = True
                self.app._time_fn = lambda: 160.0
                self.app._handle_haul_event(
                    {"event": "Docked", "StationName": "Alpha"}, station_before="Beta"
                )
                if completed:
                    finalize_completed_haul_run(self.app)
                self.app._time_fn = lambda: 180.0
                self.app._stop_haul_stats()
                self.app._time_fn = lambda: 400.0
                self._assert_timer_views(80.0, 60.0)

    def test_relaunch_keeps_session_frozen_then_resumes_accumulated_duration(
        self,
    ) -> None:
        self.app._write_state_file = write_text_plain
        self._start_timer_test_haul(100.0)
        self.app._time_fn = lambda: 160.0
        self.app._save_saved_state()
        self.app._haul_stats = HaulStats()
        self.app._time_fn = lambda: 200.0
        self.app._load_saved_state()
        self.app._time_fn = lambda: 400.0
        from edcr.control_room.dependencies import LocalControlRoomDataSource

        remote = LocalControlRoomDataSource(self.app).current().haul_session
        self.assertEqual(remote.session_elapsed_s, 60.0)
        self.assertIsNone(self.app._haul_stats.session_started_at)
        # A reboot can give the next process a smaller monotonic clock origin.
        self._start_timer_test_haul(10.0)
        self.app._time_fn = lambda: 30.0
        self._assert_timer_views(80.0, 20.0)

    def test_haul_stage_times_follow_real_phase_pause_resume_and_session_reset(
        self,
    ) -> None:
        from edcr.control_room.dependencies import LocalControlRoomDataSource
        from edcr.control_room.protocol.data_messages import (
            data_read_model_from_message,
            hydrate_message,
        )

        self._start_timer_test_haul(100.0)
        self.app._set_haul_phase("buy", 1)

        def timings(now):
            self.app._time_fn = lambda: now
            data = LocalControlRoomDataSource(self.app).current()
            return data_read_model_from_message(
                hydrate_message(data)
            ).routine.haul_phase_timings

        self.assertEqual(timings(110)["buy"]["current_s"], 10)
        self.app._set_haul_phase("undock", 1)
        self.assertEqual(timings(120)["buy"]["avg_s"], 10)
        self.app._pause_haul_stats()
        self.assertEqual(timings(500)["undock"]["current_s"], 10)
        self.app._resume_haul_stats()
        self.assertEqual(timings(510)["undock"]["current_s"], 20)
        self.app._set_haul_phase("depart", 1)
        self.assertEqual(timings(520)["undock"]["min_s"], 20)
        self.app._dispatch_command("new_session")
        self.assertEqual(timings(525)["depart"]["current_s"], 5)
        self.assertIsNone(timings(525)["buy"]["min_s"])
        self.app._set_haul_phase("transit", 2)
        self.assertEqual(timings(530)["depart"]["samples"], 0)
        self.app._set_haul_phase("sell", 2)
        self.assertEqual(timings(535)["transit"]["avg_s"], 5)
        self.app._stop_haul_stats()
        self.app._set_haul_phase(None, None)
        self.assertEqual(timings(900)["sell"]["current_s"], 5)
        self._start_timer_test_haul(1000)
        self.assertEqual(timings(1001), {})

    def test_journal_depart_and_transit_times_agree_for_assisted_and_tracked_multihop_hauls(
        self,
    ) -> None:
        from edcr.control_room.dependencies import LocalControlRoomDataSource
        from edcr.control_room.haul_tracking import set_routine_haul_phase
        from edcr.control_room.protocol.data_messages import (
            data_read_model_from_message,
            hydrate_message,
        )

        for tracking in (False, True):
            with self.subTest(tracking=tracking):
                self.app._haul_stats = HaulStats()
                self.app._set_haul_phase(None, None)
                self._start_timer_test_haul(100)
                self.app._haul_stats.tracking = tracking
                self.app._runtime_state.routine_active = not tracking
                self.app._runtime_state.active_routine_name = (
                    "haul" if not tracking else None
                )

                def event(now, name, station=None):
                    self.app._time_fn = lambda: now
                    payload = {"event": name}
                    if station:
                        payload["StationName"] = station
                    self.app._handle_haul_event(payload, station_before=station)

                def view(now):
                    self.app._time_fn = lambda: now
                    return data_read_model_from_message(
                        hydrate_message(LocalControlRoomDataSource(self.app).current())
                    ).routine

                for source, target, station, destination, start in (
                    (1, 2, "Alpha", "Beta", 100),
                    (2, 1, "Beta", "Alpha", 300),
                ):
                    event(start, "MarketBuy", station)
                    if not tracking:
                        set_routine_haul_phase(self.app, "buy", source)
                        self.app._time_fn = lambda: start + 5
                        set_routine_haul_phase(self.app, "undock", source)
                    event(start + 10, "Undocked", station)
                    if not tracking:
                        # The combined undock helper returns before the jump journal arrives.
                        set_routine_haul_phase(self.app, "transit", target)
                    during_depart = view(start + 20)
                    self.assertEqual(during_depart.haul_phase, "depart")
                    self.assertEqual(during_depart.haul_phase_station_index, source)
                    self.assertEqual(
                        during_depart.haul_phase_timings["depart"]["current_s"], 10
                    )
                    event(start + 40, "StartJump")
                    event(start + 60, "FSDJump")
                    event(start + 70, "StartJump")
                    event(start + 90, "FSDJump")
                    event(start + 100, "SupercruiseExit")
                    event(start + 130, "Docked", destination)
                    if not tracking:
                        # A late routine notification must not restart Transit after Docked.
                        set_routine_haul_phase(self.app, "transit", target)
                        set_routine_haul_phase(self.app, "sell", target)
                    result = view(start + 150)
                    self.assertEqual(result.haul_phase, "sell")
                    self.assertEqual(result.haul_phase_station_index, target)
                    for phase, seconds in (("depart", 30), ("transit", 90)):
                        self.assertEqual(
                            result.haul_phase_timings[phase],
                            dict(
                                current_s=seconds,
                                min_s=seconds,
                                avg_s=seconds,
                                samples=1,
                            ),
                        )
                    self.assertEqual(
                        result.haul_phase_timings["undock"]["current_s"],
                        None if tracking else 5,
                    )

    def test_haul_phase_samples_reset_when_route_or_ship_changes(self) -> None:
        from edcr.control_room.dependencies import LocalControlRoomDataSource

        self._start_timer_test_haul(100)
        self.app._set_haul_phase("buy", 1)
        self.app._time_fn = lambda: 110
        self.app._set_haul_phase("undock", 1)
        self.assertEqual(
            LocalControlRoomDataSource(self.app)
            .current()
            .routine.haul_phase_timings["buy"]["min_s"],
            10,
        )
        self.app._ship.ship_id = 99
        self._start_timer_test_haul(120)
        self.assertEqual(
            LocalControlRoomDataSource(self.app).current().routine.haul_phase_timings,
            {},
        )
        self.app._set_haul_phase("buy", 1)
        self.app._time_fn = lambda: 130
        self.app._set_haul_phase("undock", 1)
        self.app._start_haul_stats(
            tracking=False,
            station_1_buying="Gold",
            station_2_buying="Silver",
            station_1="Different",
            station_2="Beta",
        )
        self.assertEqual(
            LocalControlRoomDataSource(self.app).current().routine.haul_phase_timings,
            {},
        )

    def test_haul_stage_averages_restore_but_partial_stage_does_not_become_a_sample(
        self,
    ) -> None:
        self.app._write_state_file = write_text_plain
        from edcr.control_room.dependencies import LocalControlRoomDataSource

        self._start_timer_test_haul(100.0)
        self.app._set_haul_phase("buy", 1)
        self.app._time_fn = lambda: 110.0
        self.app._set_haul_phase("undock", 1)
        self.app._time_fn = lambda: 120.0
        self.app._save_saved_state()
        self.app._haul_stats = HaulStats()
        self.app._time_fn = lambda: 0.0
        self.app._load_saved_state()
        self.assertEqual(
            LocalControlRoomDataSource(self.app)
            .current()
            .routine.haul_phase_timings["buy"]["avg_s"],
            10,
        )
        self._start_timer_test_haul(10.0)
        self.app._set_haul_phase("undock", 1)
        self.app._time_fn = lambda: 20.0
        self.app._set_haul_phase("depart", 1)
        view = LocalControlRoomDataSource(self.app).current().routine.haul_phase_timings
        self.assertEqual(view["undock"]["current_s"], 20)
        self.assertEqual(view["undock"]["samples"], 0)
        self.assertEqual(view["buy"]["avg_s"], 10)

    def test_new_session_while_idle_stays_frozen_until_haul_starts(self) -> None:
        self._start_timer_test_haul(100.0)
        self.app._time_fn = lambda: 160.0
        self.app._stop_haul_stats()
        self.app._dispatch_command("new_session")
        self.app._time_fn = lambda: 400.0
        self._assert_timer_views(0.0, None)
        self._start_timer_test_haul(500.0)
        self.app._time_fn = lambda: 520.0
        self._assert_timer_views(20.0, 20.0)

    def test_new_session_while_paused_waits_for_resume_to_tick(self) -> None:
        self._start_timer_test_haul(100.0)
        self.app._time_fn = lambda: 160.0
        self.app._pause_haul_stats()
        self.app._dispatch_command("new_session")
        self.app._time_fn = lambda: 400.0
        self._assert_timer_views(0.0, 0.0)
        self.app._resume_haul_stats()
        self.app._time_fn = lambda: 420.0
        self._assert_timer_views(20.0, 20.0)

    def test_zero_clock_start_is_preserved_when_replacing_active_haul(self) -> None:
        self._start_timer_test_haul(0.0)
        self._start_timer_test_haul(60.0)
        self._assert_timer_views(60.0, 0.0)

    def test_pause_and_resume_haul_stats_freezes_elapsed_timers(self) -> None:
        self.app._haul_stats.station_1_buying = "Aluminium"
        self.app._haul_stats.active = True
        self.app._haul_stats.session_active = True
        self.app._haul_stats.session_started_at = 50.0
        self.app._haul_stats.current_run_started_at = 100.0
        self.app._time_fn = lambda: 300.0

        self.app._pause_haul_stats()

        self.assertTrue(self.app._haul_stats.paused)
        self.assertIsNone(self.app._haul_stats.session_started_at)
        self.assertEqual(self.app._haul_stats.session_elapsed_s, 250.0)
        self.assertIsNone(self.app._haul_stats.current_run_started_at)
        self.assertEqual(self.app._haul_stats.current_run_elapsed_s, 200.0)

        self.app._time_fn = lambda: 500.0
        self.app._resume_haul_stats()

        self.assertFalse(self.app._haul_stats.paused)
        self.assertEqual(self.app._haul_stats.session_started_at, 250.0)
        self.assertEqual(self.app._haul_stats.current_run_started_at, 300.0)

    def test_stop_refuses_while_haul_session_is_active(self) -> None:
        self.app._haul_stats.active = True
        self.app._haul_stats.session_started_at = 50.0
        self.app._haul_stats.session_active = True

        self.app._dispatch_command("stop")

        self.assertEqual(
            self.app._haul_stats.session_started_at,
            50.0,
        )
        self.assertTrue(self.app._haul_stats.session_active)
        self.assertIn(
            "Stop the active haul before stopping the persisted session.",
            "\n".join(self.app.logged),
        )

    def test_log_startup_modes_reports_input_target_when_backend_exists(self) -> None:
        self.app = _HarnessApp(
            _make_context(
                Path(self.tmpdir.name), input_controller=_InputControllerStub()
            )
        )

        self.app._log_startup_modes()

        self.assertIn(
            "Input target foreground window — control with: set_input | set_pid | set_hwnd",
            "\n".join(self.app.logged),
        )

    def test_announce_startup_greeting_emits_tts_announcement(self) -> None:
        self.app._tts = _FakeTTS()

        self.app._announce_startup_greeting()

        self.assertIn((AnnouncementId.STARTUP_GREETING, {}), self.app._tts.calls)

    def test_mount_local_runtime_bootstraps_commander_before_startup_greeting(
        self,
    ) -> None:
        journal_dir = Path(self.tmpdir.name)
        (journal_dir / "Journal.240101000000.01.log").write_text(
            json.dumps({"event": "LoadGame", "Commander": "VRYAE"}) + "\n",
            encoding="utf-8",
        )
        ctx = _make_context(journal_dir)
        self.app = _HarnessApp(
            RuntimeContext(
                config=replace(
                    ctx.config,
                    tts=replace(
                        ctx.config.tts,
                        enabled=True,
                        title_mode="commander_name",
                        phrases={"startup_greeting": "Hello {title}"},
                    ),
                ),
                game_paths=ctx.game_paths,
                journal=ctx.journal,
                bindings=ctx.bindings,
                input_controller=ctx.input_controller,
                timing_sampler=ctx.timing_sampler,
                binding_lookup=ctx.binding_lookup,
                config_path=ctx.config_path,
                used_example_config_fallback=ctx.used_example_config_fallback,
            )
        )
        self.app._tts = TTSAnnouncer(
            self.app._config.tts,
            platform_name=self.app._config.runtime.platform,
            backend=NullSpeechBackend(),
        )
        self.app._build_controls = lambda: None
        self.app._log_bindings_status = lambda: None
        self.app._load_saved_state = lambda: None
        self.app._log_startup_modes = lambda: None
        self.app._start_update_check = lambda: None
        self.app._load_market_json = lambda: None
        self.app._refresh_status = lambda: None
        self.app._refresh_haul_stats = lambda: None
        self.app._refresh_market = lambda: None
        self.app._refresh_trade_routes = lambda: None
        self.app._start_watcher_loop = lambda: None
        self.app.set_interval = lambda *args, **kwargs: None
        self.app.set_focus = lambda *args, **kwargs: None
        self.app._update_resume_detail = lambda: None

        self.app._mount_local_runtime()

        self.assertEqual(
            self.app._protocol_announcements[0].message_text, "Hello VRYAE"
        )

    def test_log_current_version_reports_current_version(self) -> None:
        self.app._current_version = "1.7.1"

        self.app._log_current_version(is_latest=None)

        self.assertIn(
            "Currently running version *v1.7.1* of EDControlRoom",
            "\n".join(self.app.logged),
        )

    def test_log_current_version_reports_latest_version(self) -> None:
        self.app._current_version = "1.7.1"

        self.app._log_current_version(is_latest=True)

        self.assertIn(
            "Currently running latest version (*v1.7.1*) of EDControlRoom",
            "\n".join(self.app.logged),
        )

    def test_start_update_check_skips_when_disabled(self) -> None:
        self.app._config = AppConfig(
            paths=self.app._config.paths,
            controls=self.app._config.controls,
            runtime=self.app._config.runtime,
            timing=self.app._config.timing,
            control_room=ControlRoomConfig(
                state_file=self.app._config.control_room.state_file,
                haul_runs_file=self.app._config.control_room.haul_runs_file,
                recent_markets_file=self.app._config.control_room.recent_markets_file,
                history_limit=self.app._config.control_room.history_limit,
                activity_log_max_lines=self.app._config.control_room.activity_log_max_lines,
                command_delay_seconds=self.app._config.control_room.command_delay_seconds,
                status_refresh_seconds=self.app._config.control_room.status_refresh_seconds,
                check_for_updates=False,
            ),
            tts=self.app._config.tts,
        )

        with patch.object(self.app, "_check_for_updates") as mock_check:
            self.app._start_update_check()

        mock_check.assert_not_called()
        self.assertIn(
            "Currently running version *v9.9.9* of EDControlRoom",
            "\n".join(self.app.logged),
        )

    def test_log_update_available_reports_newer_release(self) -> None:
        self.app._current_version = "1.7.1"

        self.app._log_update_available(
            GitHubRelease(
                tag_name="v1.8.0",
                name="",
                html_url="https://github.com/TheClooneyCollection/EDControlRoom/releases/tag/v1.8.0",
                published_at="2026-06-10T00:00:00Z",
            )
        )

        output = "\n".join(self.app.logged)
        self.assertIn("A newer EDControlRoom release is available: v1.8.0", output)
        self.assertIn("Currently running version *v1.7.1* of EDControlRoom", output)
        self.assertIn("releases/tag/v1.8.0", output)

    def test_log_bindings_status_reports_effective_bindings_file(self) -> None:
        bindings_path = Path(self.tmpdir.name) / "Custom.binds"
        resolved = ResolvedPath(
            configured={
                "path": str(bindings_path),
                "status": "ok",
                "reason": "test bindings file",
            },
            auto_detected={
                "path": str(bindings_path),
                "status": "ok",
                "reason": "test bindings file",
            },
            effective={
                "path": str(bindings_path),
                "status": "ok",
                "source": "configured",
                "reason": "test bindings file",
            },
        )
        self.app._ctx = RuntimeContext(
            config=self.app._ctx.config,
            game_paths=None,
            journal=self.app._ctx.journal,
            bindings=resolved,
            input_controller=None,
            timing_sampler=self.app._ctx.timing_sampler,
            binding_lookup=build_binding_lookup(bindings={}, actions=[]),
            config_path=self.app._ctx.config_path,
            used_example_config_fallback=self.app._ctx.used_example_config_fallback,
        )

        self.app._log_bindings_status()

        output = "\n".join(self.app.logged)
        self.assertIn(f"Bindings file: {bindings_path}", output)
        self.assertIn("source: configured", output)

    def _use_bindings_file(self, boost_key: str) -> Path:
        bindings_path = Path(self.tmpdir.name) / "Custom.binds"
        boost = (
            f'<Primary Device="Keyboard" Key="{boost_key}" />'
            if boost_key
            else '<Primary Device="{NoDevice}" Key="" />'
        )
        bindings_path.write_text(
            f'<Root><UseBoostJuice>{boost}<Secondary Device="{{NoDevice}}" Key="" /></UseBoostJuice></Root>',
            encoding="utf-8",
        )
        report = {
            "path": str(bindings_path),
            "status": "ok",
            "source": "configured",
            "reason": "test bindings file",
        }
        self.app._ctx = replace(
            self.app._ctx,
            bindings=ResolvedPath(
                configured=report, auto_detected=report, effective=report
            ),
            input_controller=_InputControllerStub(),
        )
        return bindings_path

    def test_reload_keymap_picks_up_a_key_bound_after_startup(self) -> None:
        self._use_bindings_file("")
        self.app._dispatch_command("reload_keymap")
        self.assertIsNone(self.app._ctx.binding_lookup.get("UseBoostJuice"))

        self._use_bindings_file("Key_Tab")
        self.app._dispatch_command("reload_keymap")

        self.assertIsNotNone(self.app._ctx.binding_lookup.get("UseBoostJuice"))
        self.assertIsNotNone(self.app._controls)
        output = "\n".join(self.app.logged)
        self.assertIn("Keymap reloaded.", output)
        self.assertIn("Bindings file:", output)
        self.assertEqual(self.app._saved_state.history[-1].command, "reload_keymap")

    def test_reload_keymap_is_refused_while_a_routine_runs(self) -> None:
        self._use_bindings_file("Key_Tab")
        self.app._routine_active = True

        self.app._dispatch_command("reload_keymap")

        self.assertIsNone(self.app._ctx.binding_lookup)
        self.assertIn(
            "Stop the running routine before reload_keymap.", "\n".join(self.app.logged)
        )

    def test_reload_config_applies_the_edited_file_to_the_next_routine(self) -> None:
        config_path = Path(self.tmpdir.name) / "config.toml"
        config_path.write_text(
            '[controls.market]\nnav_delay_seconds = 0.25\n\n[tts]\ntitle_mode = "custom"\ntitle = "boss"\n',
            encoding="utf-8",
        )
        self.app._config_path = config_path

        self.app._dispatch_command("reload_config")

        self.assertEqual(self.app._config.controls.market_nav_delay_seconds, 0.25)
        self.assertIs(self.app._ctx.config, self.app._config)
        self.assertIn(
            "boss",
            self.app._tts.render_announcement(AnnouncementId.STARTUP_GREETING) or "",
        )
        self.assertIn("Config reloaded from", "\n".join(self.app.logged))
        self.assertEqual(self.app._saved_state.history[-1].command, "reload_config")

    def test_reload_config_keeps_the_running_config_when_refused_or_broken(
        self,
    ) -> None:
        config_path = Path(self.tmpdir.name) / "config.toml"
        config_path.write_text(
            "[controls.market]\nnav_delay_seconds = 0.25\n", encoding="utf-8"
        )
        self.app._config_path = config_path
        original = self.app._config

        self.app._routine_active = True
        self.app._dispatch_command("reload_config")
        self.app._routine_active = False
        config_path.write_text("[controls.market\n", encoding="utf-8")
        self.app._dispatch_command("reload_config")

        self.assertIs(self.app._config, original)
        output = "\n".join(self.app.logged)
        self.assertIn("Stop the running routine before reload_config.", output)
        self.assertIn("Config reload failed:", output)

    def test_reload_is_no_longer_a_command(self) -> None:
        self.app._dispatch_command("reload")

        self.assertIn("Unknown command: reload", "\n".join(self.app.logged))

    def test_reload_keymap_reports_a_missing_or_broken_bindings_file(self) -> None:
        bindings_path = self._use_bindings_file("Key_Tab")
        bindings_path.write_text("<Root><UseBoostJuice>", encoding="utf-8")
        self.app._dispatch_command("reload_keymap")
        bindings_path.unlink()
        self.app._dispatch_command("reload_keymap")

        self.assertIsNone(self.app._ctx.binding_lookup)
        output = "\n".join(self.app.logged)
        self.assertIn("Keymap reload failed:", output)
        self.assertIn("Bindings file unavailable; keymap not reloaded.", output)

    def test_log_bindings_status_warns_about_missing_mappings(self) -> None:
        bindings_path = Path(self.tmpdir.name) / "Custom.binds"
        resolved = ResolvedPath(
            configured={
                "path": str(bindings_path),
                "status": "ok",
                "reason": "test bindings file",
            },
            auto_detected={
                "path": str(bindings_path),
                "status": "ok",
                "reason": "test bindings file",
            },
            effective={
                "path": str(bindings_path),
                "status": "ok",
                "source": "configured",
                "reason": "test bindings file",
            },
        )
        lookup = build_binding_lookup(bindings={}, actions=["UI_Back", "SetSpeedZero"])
        self.app._ctx = RuntimeContext(
            config=self.app._ctx.config,
            game_paths=None,
            journal=self.app._ctx.journal,
            bindings=resolved,
            input_controller=None,
            timing_sampler=self.app._ctx.timing_sampler,
            binding_lookup=lookup,
            config_path=self.app._ctx.config_path,
            used_example_config_fallback=self.app._ctx.used_example_config_fallback,
        )

        self.app._log_bindings_status()

        output = "\n".join(self.app.logged)
        self.assertIn("Bindings warning", output)
        self.assertIn("UI_Back -> UI Back (General Controls > Interface Mode)", output)
        self.assertIn(
            "SetSpeedZero -> Set Speed to 0% (Ship Controls > Flight Throttle)",
            output,
        )

    def test_log_bindings_status_reports_joystick_only_binding_reason(self) -> None:
        bindings_path = Path(self.tmpdir.name) / "Custom.binds"
        resolved = ResolvedPath(
            configured={
                "path": str(bindings_path),
                "status": "ok",
                "reason": "test bindings file",
            },
            auto_detected={
                "path": str(bindings_path),
                "status": "ok",
                "reason": "test bindings file",
            },
            effective={
                "path": str(bindings_path),
                "status": "ok",
                "source": "configured",
                "reason": "test bindings file",
            },
        )
        lookup = build_binding_lookup(
            bindings={},
            missing_actions={
                "UseBoostJuice": "action has joystick/controller bindings, but none are keyboard bindings",
            },
            actions=["UseBoostJuice"],
        )
        self.app._ctx = RuntimeContext(
            config=self.app._ctx.config,
            game_paths=None,
            journal=self.app._ctx.journal,
            bindings=resolved,
            input_controller=None,
            timing_sampler=self.app._ctx.timing_sampler,
            binding_lookup=lookup,
            config_path=self.app._ctx.config_path,
            used_example_config_fallback=self.app._ctx.used_example_config_fallback,
        )

        self.app._log_bindings_status()

        output = "\n".join(self.app.logged)
        self.assertIn(
            "UseBoostJuice -> Engine Boost (Ship Controls > Flight Miscellaneous)",
            output,
        )
        self.assertIn("joystick/controller bindings", output)

    def test_log_bindings_status_ignores_unused_maneuver_mappings(self) -> None:
        bindings_path = Path(self.tmpdir.name) / "Custom.binds"
        resolved = ResolvedPath(
            configured={
                "path": str(bindings_path),
                "status": "ok",
                "reason": "test bindings file",
            },
            auto_detected={
                "path": str(bindings_path),
                "status": "ok",
                "reason": "test bindings file",
            },
            effective={
                "path": str(bindings_path),
                "status": "ok",
                "source": "configured",
                "reason": "test bindings file",
            },
        )
        lookup = build_binding_lookup(
            bindings={},
            actions=["RollLeftButton", "PitchUpButton", "YawLeftButton"],
        )
        self.app._ctx = RuntimeContext(
            config=self.app._ctx.config,
            game_paths=None,
            journal=self.app._ctx.journal,
            bindings=resolved,
            input_controller=None,
            timing_sampler=self.app._ctx.timing_sampler,
            binding_lookup=lookup,
            config_path=self.app._ctx.config_path,
            used_example_config_fallback=self.app._ctx.used_example_config_fallback,
        )

        self.app._log_bindings_status()

        output = "\n".join(self.app.logged)
        self.assertNotIn("Bindings warning", output)
        self.assertNotIn("RollLeftButton", output)
        self.assertNotIn("PitchUpButton", output)
        self.assertNotIn("YawLeftButton", output)

    def test_market_filter_sets_filter_and_records_raw_value(self) -> None:
        self.app._dispatch_command("market filter Aluminium")

        self.assertEqual(self.app._market_filter, "Aluminium")
        entry = self._last_history()
        self.assertEqual(entry.command, "market")
        self.assertEqual(entry.params, {"value": "filter Aluminium"})

    def test_market_lock_pins_display_to_current_market_and_keeps_matching_updates(
        self,
    ) -> None:
        market_path = Path(self.tmpdir.name) / "Market.json"
        market_path.write_text(
            json.dumps(
                {
                    "StationName": "Jameson Memorial",
                    "StarSystem": "Sol",
                    "MarketID": 128666762,
                    "timestamp": "2026-06-30T12:00:00Z",
                    "Items": [{"Name": "gold", "Stock": 42}],
                }
            ),
            encoding="utf-8",
        )
        self.app._load_market_json()
        self.app._sync_presented_market_from_current_data(force=True)

        self.assertEqual(self.app._market.station, "Jameson Memorial")
        self.assertEqual(self.app._presented_market.station, "Jameson Memorial")

        self.app._dispatch_command("market lock")

        market_path.write_text(
            json.dumps(
                {
                    "StationName": "Jameson Memorial",
                    "StarSystem": "Sol",
                    "MarketID": 128666762,
                    "timestamp": "2026-06-30T12:01:00Z",
                    "Items": [{"Name": "gold", "Stock": 84}],
                }
            ),
            encoding="utf-8",
        )
        self.app._market_mtime = None
        self.app._load_market_json()
        self.app._sync_presented_market_from_current_data()

        self.assertTrue(self.app._market.locked)
        self.assertEqual(self.app._market.station, "Jameson Memorial")
        self.assertEqual(self.app._market.items[0]["Stock"], 84)
        self.assertEqual(self.app._presented_market.station, "Jameson Memorial")
        self.assertEqual(self.app._presented_market.items[0]["Stock"], 84)

        market_path.write_text(
            json.dumps(
                {
                    "StationName": "Galileo",
                    "StarSystem": "Sol",
                    "MarketID": 3229359104,
                    "timestamp": "2026-06-30T12:02:00Z",
                    "Items": [{"Name": "silver", "Stock": 99}],
                }
            ),
            encoding="utf-8",
        )
        self.app._market_mtime = None
        self.app._load_market_json()
        self.app._sync_presented_market_from_current_data()

        self.assertTrue(self.app._market.locked)
        self.assertEqual(self.app._market.station, "Galileo")
        self.assertEqual(self.app._market.items[0]["Name"], "silver")
        self.assertEqual(self.app._presented_market.station, "Jameson Memorial")
        self.assertEqual(self.app._presented_market.items[0]["Name"], "gold")
        self.assertEqual(self.app._presented_market.items[0]["Stock"], 84)

        self.app._dispatch_command("market unlock")
        self.app._sync_presented_market_from_current_data()

        self.assertFalse(self.app._market.locked)
        self.assertEqual(self.app._presented_market.station, "Galileo")
        self.assertEqual(self.app._presented_market.items[0]["Name"], "silver")

    def test_typed_executable_command_waits_before_launch(self) -> None:
        delays: list[float] = []
        called: list[str] = []

        self.app._controls = object()
        self.app._config = self.app._config.__class__(
            paths=self.app._config.paths,
            controls=self.app._config.controls,
            runtime=self.app._config.runtime,
            timing=self.app._config.timing,
            control_room=ControlRoomConfig(
                state_file=self.app._config.control_room.state_file,
                haul_runs_file=self.app._config.control_room.haul_runs_file,
                recent_markets_file=self.app._config.control_room.recent_markets_file,
                history_limit=self.app._config.control_room.history_limit,
                activity_log_max_lines=self.app._config.control_room.activity_log_max_lines,
                command_delay_seconds=5.0,
            ),
        )
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_watcher = lambda: object()
        self.app._make_sleeper = lambda: lambda delay: delays.append(delay)
        self.app._run_in_thread = lambda fn: fn()

        def fake_jump(controls, watcher, **kwargs):
            called.append("jump")
            return None

        with patch("edcr.control_room.routines_movement.jump", new=fake_jump):
            self.app._dispatch_command("jump")

        self.assertEqual(delays, [5.0])
        self.assertEqual(called, ["jump"])
        self.assertIn("Executing jump in 5.0s...", "\n".join(self.app.logged))
        self.assertIn("Starting jump sequence...", "\n".join(self.app.logged))

    def test_bang_prefixed_command_skips_delay_and_preserves_raw_history(self) -> None:
        delays: list[float] = []
        called: list[str] = []

        self.app._controls = object()
        self.app._config = self.app._config.__class__(
            paths=self.app._config.paths,
            controls=self.app._config.controls,
            runtime=self.app._config.runtime,
            timing=self.app._config.timing,
            control_room=ControlRoomConfig(
                state_file=self.app._config.control_room.state_file,
                haul_runs_file=self.app._config.control_room.haul_runs_file,
                recent_markets_file=self.app._config.control_room.recent_markets_file,
                history_limit=self.app._config.control_room.history_limit,
                activity_log_max_lines=self.app._config.control_room.activity_log_max_lines,
                command_delay_seconds=5.0,
            ),
        )
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_watcher = lambda: object()
        self.app._make_sleeper = lambda: lambda delay: delays.append(delay)
        self.app._run_in_thread = lambda fn: fn()

        def fake_jump(controls, watcher, **kwargs):
            called.append("jump")
            return None

        with patch("edcr.control_room.routines_movement.jump", new=fake_jump):
            self.app._dispatch_command("!jump")

        self.assertEqual(delays, [])
        self.assertEqual(called, ["jump"])
        self.assertEqual(self._last_history().raw, "!jump")  # type: ignore[union-attr]
        self.assertNotIn("Executing jump in 5.0s...", "\n".join(self.app.logged))

    def test_instant_mode_skips_delay_without_bang_prefix(self) -> None:
        delays: list[float] = []
        called: list[str] = []

        self.app._controls = object()
        self.app._instant_mode = True
        self.app._config = self.app._config.__class__(
            paths=self.app._config.paths,
            controls=self.app._config.controls,
            runtime=self.app._config.runtime,
            timing=self.app._config.timing,
            control_room=ControlRoomConfig(
                state_file=self.app._config.control_room.state_file,
                haul_runs_file=self.app._config.control_room.haul_runs_file,
                recent_markets_file=self.app._config.control_room.recent_markets_file,
                history_limit=self.app._config.control_room.history_limit,
                activity_log_max_lines=self.app._config.control_room.activity_log_max_lines,
                command_delay_seconds=5.0,
            ),
        )
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_watcher = lambda: object()
        self.app._make_sleeper = lambda: lambda delay: delays.append(delay)
        self.app._run_in_thread = lambda fn: fn()

        def fake_jump(controls, watcher, **kwargs):
            called.append("jump")
            return None

        with patch("edcr.control_room.routines_movement.jump", new=fake_jump):
            self.app._dispatch_command("jump")

        self.assertEqual(delays, [])
        self.assertEqual(called, ["jump"])
        self.assertNotIn("Executing jump in 5.0s...", "\n".join(self.app.logged))

    def test_replay_execute_uses_same_command_delay(self) -> None:
        delays: list[float] = []
        called: list[str] = []

        self.app._controls = object()
        self.app._config = self.app._config.__class__(
            paths=self.app._config.paths,
            controls=self.app._config.controls,
            runtime=self.app._config.runtime,
            timing=self.app._config.timing,
            control_room=ControlRoomConfig(
                state_file=self.app._config.control_room.state_file,
                haul_runs_file=self.app._config.control_room.haul_runs_file,
                recent_markets_file=self.app._config.control_room.recent_markets_file,
                history_limit=self.app._config.control_room.history_limit,
                activity_log_max_lines=self.app._config.control_room.activity_log_max_lines,
                command_delay_seconds=5.0,
            ),
        )
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_watcher = lambda: object()
        self.app._make_sleeper = lambda: lambda delay: delays.append(delay)
        self.app._run_in_thread = lambda fn: fn()

        def fake_jump(controls, watcher, **kwargs):
            called.append("jump")
            return None

        with patch("edcr.control_room.routines_movement.jump", new=fake_jump):
            self.app._replay_history_entry(
                CommandHistoryEntry(raw="jump", command="jump", timestamp="1"),
                edit=False,
            )

        self.assertEqual(delays, [5.0])
        self.assertEqual(called, ["jump"])

    def test_replay_immediate_executes_without_prefixing_saved_history(self) -> None:
        delays: list[float] = []
        called: list[str] = []

        self.app._controls = object()
        self.app._config = self.app._config.__class__(
            paths=self.app._config.paths,
            controls=self.app._config.controls,
            runtime=self.app._config.runtime,
            timing=self.app._config.timing,
            control_room=ControlRoomConfig(
                state_file=self.app._config.control_room.state_file,
                haul_runs_file=self.app._config.control_room.haul_runs_file,
                recent_markets_file=self.app._config.control_room.recent_markets_file,
                history_limit=self.app._config.control_room.history_limit,
                activity_log_max_lines=self.app._config.control_room.activity_log_max_lines,
                command_delay_seconds=5.0,
            ),
        )
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_watcher = lambda: object()
        self.app._make_sleeper = lambda: lambda delay: delays.append(delay)
        self.app._run_in_thread = lambda fn: fn()

        def fake_jump(controls, watcher, **kwargs):
            called.append("jump")
            return None

        with patch("edcr.control_room.routines_movement.jump", new=fake_jump):
            self.app._replay_history_entry(
                CommandHistoryEntry(raw="jump", command="jump", timestamp="1"),
                edit=False,
                skip_delay=True,
            )

        self.assertEqual(delays, [])
        self.assertEqual(called, ["jump"])
        self.assertEqual(self._last_history().raw, "jump")  # type: ignore[union-attr]

    def test_replay_edit_stays_immediate(self) -> None:
        delays: list[float] = []
        input_stub = _InputStub()
        focused: list[object] = []

        self.app._config = self.app._config.__class__(
            paths=self.app._config.paths,
            controls=self.app._config.controls,
            runtime=self.app._config.runtime,
            timing=self.app._config.timing,
            control_room=ControlRoomConfig(
                state_file=self.app._config.control_room.state_file,
                haul_runs_file=self.app._config.control_room.haul_runs_file,
                recent_markets_file=self.app._config.control_room.recent_markets_file,
                history_limit=self.app._config.control_room.history_limit,
                activity_log_max_lines=self.app._config.control_room.activity_log_max_lines,
                command_delay_seconds=5.0,
            ),
        )
        self.app._make_sleeper = lambda: lambda delay: delays.append(delay)
        self.app.query_one = lambda *args, **kwargs: input_stub  # type: ignore[method-assign]
        self.app.set_focus = lambda widget: focused.append(widget)  # type: ignore[method-assign]

        self.app._replay_history_entry(
            CommandHistoryEntry(raw="jump", command="jump", timestamp="1"),
            edit=True,
        )

        self.assertEqual(delays, [])
        self.assertEqual(input_stub.value, "jump")
        self.assertEqual(input_stub.cursor_position, 4)
        self.assertEqual(focused, [input_stub])
        self.assertTrue(self.app._prompt_state.command_input_prefill_active)
        self.assertEqual(self.app._prompt_state.command_input_value, "jump")

    def test_prompt_draft_survives_local_data_refresh_after_input_change(self) -> None:
        self.app._prompt_state.command_input_prefill_active = True
        self.app._prompt_state.command_input_placeholder = (
            "edit Inara search params then press Enter..."
        )
        self.app._prompt_state.command_input_value = "near_system='Sol'"
        self.app._prompt_state.haul_prompt_step = "search_edit"
        self.app._prompt_state.haul_prompt_mode = "search"
        self.app._command_input.placeholder = (
            self.app._prompt_state.command_input_placeholder
        )
        self.app._command_input.value = "near_system='Achenar'"
        self.app._command_input.cursor_position = 5

        changed_event = type(
            "_ChangedEvent",
            (),
            {"input": self.app._command_input, "value": self.app._command_input.value},
        )()
        self.app.on_input_changed(changed_event)

        self.assertEqual(
            self.app._prompt_state.command_input_value, "near_system='Achenar'"
        )
        self.assertEqual(self.app._command_input.value, "near_system='Achenar'")
        self.assertEqual(self.app._command_input.cursor_position, 5)

    def test_non_executable_command_stays_immediate_even_with_delay_configured(
        self,
    ) -> None:
        delays: list[float] = []

        self.app._config = self.app._config.__class__(
            paths=self.app._config.paths,
            controls=self.app._config.controls,
            runtime=self.app._config.runtime,
            timing=self.app._config.timing,
            control_room=ControlRoomConfig(
                state_file=self.app._config.control_room.state_file,
                haul_runs_file=self.app._config.control_room.haul_runs_file,
                recent_markets_file=self.app._config.control_room.recent_markets_file,
                history_limit=self.app._config.control_room.history_limit,
                activity_log_max_lines=self.app._config.control_room.activity_log_max_lines,
                command_delay_seconds=5.0,
            ),
        )
        self.app._make_sleeper = lambda: lambda delay: delays.append(delay)

        self.app._dispatch_command("help dock")

        self.assertEqual(delays, [])
        self.assertIn("dock", "\n".join(self.app.logged))

    def test_cancellation_during_pending_delay_prevents_launch(self) -> None:
        called: list[str] = []

        self.app._controls = object()
        self.app._config = self.app._config.__class__(
            paths=self.app._config.paths,
            controls=self.app._config.controls,
            runtime=self.app._config.runtime,
            timing=self.app._config.timing,
            control_room=ControlRoomConfig(
                state_file=self.app._config.control_room.state_file,
                haul_runs_file=self.app._config.control_room.haul_runs_file,
                recent_markets_file=self.app._config.control_room.recent_markets_file,
                history_limit=self.app._config.control_room.history_limit,
                activity_log_max_lines=self.app._config.control_room.activity_log_max_lines,
                command_delay_seconds=5.0,
            ),
        )
        self.app._make_progress = lambda: lambda _: None
        self.app._make_controls = lambda progress: object()
        self.app._make_watcher = lambda: object()
        self.app._make_sleeper = lambda: (
            lambda delay: (_ for _ in ()).throw(RoutineCancelled())
        )

        def fake_run_in_thread(fn):
            try:
                return fn()
            except PendingRoutineCancelled as exc:
                self.app._log(f"[yellow]{exc}[/]")
                self.app._clear_routine()
                return None

        self.app._run_in_thread = fake_run_in_thread

        def fake_jump(controls, watcher, **kwargs):
            called.append("jump")
            return None

        with patch("edcr.control_room.routines_movement.jump", new=fake_jump):
            self.app._dispatch_command("jump")

        self.assertEqual(called, [])
        self.assertFalse(self.app._routine_active)
        self.assertIn(
            "Cancelled pending jump before execution.", "\n".join(self.app.logged)
        )


if __name__ == "__main__":
    unittest.main()

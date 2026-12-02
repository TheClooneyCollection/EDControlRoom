"""Control Room state, commands and routine lifecycle for the web server."""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from threading import Event, RLock, Thread
from typing import IO, TYPE_CHECKING, Any, Protocol

from rich.markup import escape
from rich.text import Text

from edcr import version as _version
from edcr.binding_conflicts import read_galaxy_map_binding_conflicts
from edcr.binding_lookup import load_binding_lookup
from edcr.binding_names import format_binding_action_hint
from edcr.config import AppConfig, load_config
from edcr.control_room import (
    bootstrap as _bootstrap,
)
from edcr.control_room import (
    events as _events,
)
from edcr.control_room import (
    facade as _facade,
)
from edcr.control_room import (
    haul_tracking as _haul_tracking,
)
from edcr.control_room import (
    history as _history,
)
from edcr.control_room import (
    persistence as _persistence,
)
from edcr.control_room import (
    prompts as _prompts,
)
from edcr.control_room import (
    rendering as _rendering,
)
from edcr.control_room import (
    replay as _replay,
)
from edcr.control_room import (
    workers as _workers,
)
from edcr.control_room.backend import ControlRoomBackend, LocalControlRoomBackend
from edcr.control_room.dependencies import (
    ControlRoomDependencies,
    build_local_control_room_dependencies,
)
from edcr.control_room.models import (
    HaulStats,
    HistoryState,
    MarketData,
    PromptState,
    ReplayBrowserState,
    ReplaySelection,
    RuntimeUIState,
    ShipState,
    TradeRoutePickerState,
    TradeRoutesData,
)
from edcr.control_room.protocol.adapters import (
    build_activity_log_entry,
    build_announcement_event,
)
from edcr.control_room.protocol.events import (
    ActivityLogEntry,
    AnnouncementEvent,
)
from edcr.control_room.protocol.sink import ControlRoomEventSink
from edcr.control_room.routine_runner import (
    RoutineHandle,
    RoutineRunner,
    start_daemon_thread,
)
from edcr.control_room.routine_stop import RoutineStopMode
from edcr.control_room.watcher import run_watcher_loop
from edcr.control_room_state import (
    CommandHistoryEntry,
    ControlRoomState,
)
from edcr.eddn.messages import EddnUpdate, journal_event_updates
from edcr.eddn.route_query import DEFAULT_LADEN_JUMP_RANGE_LY, laden_jump_range
from edcr.haul_phase_times import session_seconds
from edcr.haul_search_config import HaulSearchConfigError, load_haul_search_config
from edcr.haul_stats_cache import TodayHaulCache
from edcr.inara.trade_routes import TradeRoute
from edcr.runtime import (
    RuntimeContext,
)
from edcr.ship_controls import DEFAULT_SHIP_CONTROL_ACTIONS, ShipControls
from edcr.state import JournalWatcher
from edcr.tts import (
    AnnouncementId,
    TTSAnnouncer,
    format_credits_short,
)

# ── All actions needed across every supported routine ──────────────────────────

_ALL_ROUTINE_ACTIONS = list(DEFAULT_SHIP_CONTROL_ACTIONS)
_STARTUP_BINDING_WARNING_IGNORED_ACTIONS = frozenset(
    {
        "RollLeftButton",
        "RollRightButton",
        "PitchUpButton",
        "PitchDownButton",
        "YawLeftButton",
        "YawRightButton",
    }
)

_DEFAULT_COMMAND_PLACEHOLDER = "commands | help dock | replay | dock | undock | boost | escape | jump | buy <item> [N] | sell [item] | haul [commodity] | haul start | haul load | haul search [system] | haul search url <url> | haul route <n> | travel <system> [/ <station>] | pause | resume | multi_leg_haul <route> | dest <system> | home | set_input | set_pid | set_hwnd | market ... | instant | stats [window] | new_session | stop | say <text> | voice | reload_config | reload_keymap | q"
_JOURNAL_ARTIFACT_LOG_PATH = Path("artifacts/control-room.log")
_DEBUG_ARTIFACT_LOG_PATH = Path("artifacts/control-room-debug.log")
_JOURNAL_ARTIFACT_LOG_BUFFER_SIZE = 8192
_JOURNAL_ARTIFACT_LOG_FLUSH_EVERY = 20
_PROTOCOL_ANNOUNCEMENT_CACHE_LIMIT = 200

_RoutineCancelled = _workers.RoutineCancelled
_CancellationProxy = _workers.CancellationProxy


# ── Helpers ────────────────────────────────────────────────────────────────────


def _fmt_cr(n: int) -> str:
    return _rendering.fmt_cr(n)


def _fuel_bar(level: float, capacity: float) -> str:
    return _rendering.fuel_bar(level, capacity)


def _loc(item: dict[str, Any], key: str) -> str:
    return _rendering.loc(item, key)


def _hhmmss() -> str:
    return _rendering.hhmmss()


def _is_recent(ev: dict[str, Any], threshold_s: float = 120.0) -> bool:
    return _rendering.is_recent(ev, threshold_s=threshold_s)


def _fmt_duration(seconds: float | None) -> str:
    return _rendering.fmt_duration(seconds)


def _build_log_text(msg: str, *, timestamp: str) -> Text:
    return _rendering.build_log_text(msg, timestamp=timestamp)


def _read_cargo_inventory(journal_dir: Path) -> list[dict[str, Any]]:
    return _rendering.read_cargo_inventory(journal_dir)


def _cargo_summary_lines(
    inventory: list[dict[str, Any]], *, limit: int = 3
) -> list[str]:
    return _rendering.cargo_summary_lines(inventory, limit=limit)


if TYPE_CHECKING:
    from edcr.routines._base import RoutineResult


class VersionSource(Protocol):
    def get_current_version(self) -> str: ...

    def get_current_commit(self) -> str: ...

    def fetch_latest_github_release(self) -> _version.GitHubRelease | None: ...


class DefaultVersionSource:
    def get_current_version(self) -> str:
        return _version.get_current_version()

    def get_current_commit(self) -> str:
        return _version.get_startup_commit()

    def fetch_latest_github_release(self) -> _version.GitHubRelease | None:
        return _version.fetch_latest_github_release()


# ── App ────────────────────────────────────────────────────────────────────────


class ControlRoomCore:
    def __init__(
        self,
        ctx: RuntimeContext,
        market_filter: str | None = None,
        *,
        activity_log_max_lines: int | None = None,
        version_source: VersionSource | None = None,
        backend: ControlRoomBackend | None = None,
        dependencies: ControlRoomDependencies | None = None,
        record_station_facts: Callable[[list[EddnUpdate]], None],
        write_state_file: Callable[[Path, str], None],
    ) -> None:
        self._ctx = ctx
        # System and station facts from the journal: the market store on a hub or standalone.
        self._record_station_facts = record_station_facts
        self._config: AppConfig = ctx.config
        self._config_path: Path = ctx.config_path
        self._config_loaded_from_example_fallback = ctx.used_example_config_fallback
        self._default_command_placeholder = _DEFAULT_COMMAND_PLACEHOLDER
        self._journal_dir: Path | None = ctx.journal.effective_path
        self._market_path: Path | None = (
            self._journal_dir / "Market.json" if self._journal_dir is not None else None
        )
        self._ship = ShipState()
        self._market = MarketData()
        self._haul_stats = HaulStats()
        self._haul_history_cache = TodayHaulCache()
        self._trade_routes = TradeRoutesData()
        self._market_filter = market_filter
        self._market_mtime: float | None = None
        self._controls: ShipControls | None = None
        self._runtime_state = RuntimeUIState()
        self._prompt_state = PromptState()
        self._history_state = HistoryState()
        self._state_path: Path = self._config.control_room.state_file
        # Atomic in production; tests pass a plain write so each save skips the fsync and rename.
        self._write_state_file = write_state_file
        self._activity_log_max_lines = (
            self._config.control_room.activity_log_max_lines
            if activity_log_max_lines is None
            else activity_log_max_lines
        )
        self._journal_artifact_log_path = _JOURNAL_ARTIFACT_LOG_PATH
        self._journal_artifact_log_handle: IO[str] | None = None
        self._journal_artifact_log_pending_writes = 0
        self._debug_artifact_log_path = _DEBUG_ARTIFACT_LOG_PATH
        self._protocol_activity_log: list[ActivityLogEntry] = []
        self._protocol_announcements: list[AnnouncementEvent] = []
        self._protocol_external_event_sink: ControlRoomEventSink | None = None
        self._saved_state = ControlRoomState()
        self._replay_state = ReplayBrowserState()
        self._trade_route_picker_state = TradeRoutePickerState()
        self._watcher_stop = Event()
        self._watcher_thread: Thread | None = None
        self._routine_worker: RoutineHandle | None = None
        self._routine_runner = RoutineRunner(start_daemon_thread)
        self._routine_lock = RLock()
        self._routines_closed = False
        self._time_fn: Callable[[], float] = time.monotonic
        self._tts = TTSAnnouncer(
            self._config.tts, platform_name=self._config.runtime.platform
        )
        self._version_source = version_source or DefaultVersionSource()
        self._current_version = self._version_source.get_current_version()
        self._current_commit = self._version_source.get_current_commit()
        self._facade = _facade.ControlRoomFacade(
            self,
            default_placeholder=_DEFAULT_COMMAND_PLACEHOLDER,
        )
        self._dependencies = dependencies or build_local_control_room_dependencies(self)
        self._backend: ControlRoomBackend = backend or LocalControlRoomBackend(self)

    def __getattr__(self, name: str) -> Any:
        target = _facade.FACADE_METHOD_MAP.get(name)
        if target is None:
            raise AttributeError(name)
        return getattr(self._facade, target)

    @property
    def backend(self) -> ControlRoomBackend:
        return self._backend

    @property
    def dependencies(self) -> ControlRoomDependencies:
        return self._dependencies

    @property
    def _protocol_event_sink(self) -> ControlRoomEventSink | None:
        return self._protocol_external_event_sink

    @_protocol_event_sink.setter
    def _protocol_event_sink(self, sink: ControlRoomEventSink | None) -> None:
        self._protocol_external_event_sink = sink

    @property
    def _haul_params(self) -> dict[str, str]:
        return self._prompt_state.haul_params

    @_haul_params.setter
    def _haul_params(self, value: dict[str, str]) -> None:
        self._prompt_state.haul_params = value

    @property
    def _haul_prompt_defaults(self) -> dict[str, str]:
        return self._prompt_state.haul_prompt_defaults

    @_haul_prompt_defaults.setter
    def _haul_prompt_defaults(self, value: dict[str, str]) -> None:
        self._prompt_state.haul_prompt_defaults = value

    @property
    def _haul_prompt_step(self) -> str:
        return self._prompt_state.haul_prompt_step

    @_haul_prompt_step.setter
    def _haul_prompt_step(self, value: str) -> None:
        self._prompt_state.haul_prompt_step = value

    @property
    def _haul_confirm_buy_station(self) -> str:
        return self._prompt_state.haul_confirm_buy_station

    @_haul_confirm_buy_station.setter
    def _haul_confirm_buy_station(self, value: str) -> None:
        self._prompt_state.haul_confirm_buy_station = value

    @property
    def _haul_prompt_raw_command(self) -> str:
        return self._prompt_state.haul_prompt_raw_command

    @_haul_prompt_raw_command.setter
    def _haul_prompt_raw_command(self, value: str) -> None:
        self._prompt_state.haul_prompt_raw_command = value

    @property
    def _haul_prompt_skip_delay(self) -> bool:
        return self._prompt_state.haul_prompt_skip_delay

    @_haul_prompt_skip_delay.setter
    def _haul_prompt_skip_delay(self, value: bool) -> None:
        self._prompt_state.haul_prompt_skip_delay = value

    @property
    def _dest_prompt_destination(self) -> str:
        return self._prompt_state.dest_prompt_destination

    @_dest_prompt_destination.setter
    def _dest_prompt_destination(self, value: str) -> None:
        self._prompt_state.dest_prompt_destination = value

    @property
    def _dest_prompt_settle_default(self) -> float | None:
        return self._prompt_state.dest_prompt_settle_default

    @_dest_prompt_settle_default.setter
    def _dest_prompt_settle_default(self, value: float | None) -> None:
        self._prompt_state.dest_prompt_settle_default = value

    @property
    def _dest_prompt_raw_command(self) -> str:
        return self._prompt_state.dest_prompt_raw_command

    @_dest_prompt_raw_command.setter
    def _dest_prompt_raw_command(self, value: str) -> None:
        self._prompt_state.dest_prompt_raw_command = value

    @property
    def _dest_prompt_skip_delay(self) -> bool:
        return self._prompt_state.dest_prompt_skip_delay

    @_dest_prompt_skip_delay.setter
    def _dest_prompt_skip_delay(self, value: bool) -> None:
        self._prompt_state.dest_prompt_skip_delay = value

    @property
    def _history(self) -> list[str]:
        return self._history_state.entries

    @_history.setter
    def _history(self, value: list[str]) -> None:
        self._history_state.entries = value

    @property
    def _history_pos(self) -> int:
        return self._history_state.pos

    @_history_pos.setter
    def _history_pos(self, value: int) -> None:
        self._history_state.pos = value

    @property
    def _history_draft(self) -> str:
        return self._history_state.draft

    @_history_draft.setter
    def _history_draft(self, value: str) -> None:
        self._history_state.draft = value

    @property
    def _resume_entries(self) -> list[ReplaySelection]:
        return self._replay_state.entries

    @_resume_entries.setter
    def _resume_entries(self, value: list[ReplaySelection]) -> None:
        self._replay_state.entries = value

    @property
    def _resume_open(self) -> bool:
        return self._replay_state.open

    @_resume_open.setter
    def _resume_open(self, value: bool) -> None:
        self._replay_state.open = value

    @property
    def _resume_filter(self) -> str:
        return self._replay_state.filter_text

    @_resume_filter.setter
    def _resume_filter(self, value: str) -> None:
        self._replay_state.filter_text = value

    @property
    def _selected_resume_history_entry(self) -> CommandHistoryEntry | None:
        return self._replay_state.selected_history_entry

    @_selected_resume_history_entry.setter
    def _selected_resume_history_entry(self, value: CommandHistoryEntry | None) -> None:
        self._replay_state.selected_history_entry = value

    @property
    def _trade_route_picker_open(self) -> bool:
        return self._trade_route_picker_state.open

    @_trade_route_picker_open.setter
    def _trade_route_picker_open(self, value: bool) -> None:
        self._trade_route_picker_state.open = value

    @property
    def _selected_trade_route_index(self) -> int | None:
        return self._trade_route_picker_state.selected_route_index

    @_selected_trade_route_index.setter
    def _selected_trade_route_index(self, value: int | None) -> None:
        self._trade_route_picker_state.selected_route_index = value

    @property
    def _presented_trade_route_query_url(self) -> str:
        return self._trade_route_picker_state.presented_query_url

    @_presented_trade_route_query_url.setter
    def _presented_trade_route_query_url(self, value: str) -> None:
        self._trade_route_picker_state.presented_query_url = value

    @property
    def _presented_trade_route_searched_at(self) -> str:
        return self._trade_route_picker_state.presented_searched_at

    @_presented_trade_route_searched_at.setter
    def _presented_trade_route_searched_at(self, value: str) -> None:
        self._trade_route_picker_state.presented_searched_at = value

    @property
    def _routine_active(self) -> bool:
        return self._runtime_state.routine_active

    def _refuse_busy(self, msg: str) -> None:
        self._runtime_state.busy_refusals += 1
        self._log(msg)

    @_routine_active.setter
    def _routine_active(self, value: bool) -> None:
        self._runtime_state.routine_active = value

    @property
    def _active_routine_name(self) -> str | None:
        return self._runtime_state.active_routine_name

    @_active_routine_name.setter
    def _active_routine_name(self, value: str | None) -> None:
        self._runtime_state.active_routine_name = value

    @property
    def _haul_stop_requested(self) -> bool:
        return self._runtime_state.haul_stop_requested

    @_haul_stop_requested.setter
    def _haul_stop_requested(self, value: bool) -> None:
        self._runtime_state.haul_stop_requested = value

    @property
    def _haul_pause_requested(self) -> bool:
        return self._runtime_state.haul_pause_requested

    @_haul_pause_requested.setter
    def _haul_pause_requested(self, value: bool) -> None:
        self._runtime_state.haul_pause_requested = value

    @property
    def _haul_paused(self) -> bool:
        return self._runtime_state.haul_paused

    @_haul_paused.setter
    def _haul_paused(self, value: bool) -> None:
        self._runtime_state.haul_paused = value

    def _set_haul_phase(self, phase: str | None, station_index: int | None) -> None:
        self._haul_stats.phase_times.transition(
            phase, station_index, session_seconds(self._haul_stats, self._time_fn())
        )
        if self._haul_stats.current_run is not None:
            self._haul_stats.current_run["phase"] = phase
            self._save_saved_state()
        self._runtime_state.haul_phase = phase
        self._runtime_state.haul_phase_station_index = station_index
        self._publish_protocol_data_refresh()

    @property
    def _verbose_controls(self) -> bool:
        return self._runtime_state.verbose_controls

    @_verbose_controls.setter
    def _verbose_controls(self, value: bool) -> None:
        self._runtime_state.verbose_controls = value

    @property
    def _instant_mode(self) -> bool:
        return self._runtime_state.instant_mode

    @_instant_mode.setter
    def _instant_mode(self, value: bool) -> None:
        self._runtime_state.instant_mode = value

    @property
    def _shutdown_requested(self) -> bool:
        return self._runtime_state.shutdown_requested

    @_shutdown_requested.setter
    def _shutdown_requested(self, value: bool) -> None:
        self._runtime_state.shutdown_requested = value

    @property
    def _shutdown_finalized(self) -> bool:
        return self._runtime_state.shutdown_finalized

    @_shutdown_finalized.setter
    def _shutdown_finalized(self, value: bool) -> None:
        self._runtime_state.shutdown_finalized = value

    # ── Setup ──────────────────────────────────────────────────────────────────

    def _build_controls(self) -> None:
        if self._ctx.binding_lookup is None or self._ctx.input_controller is None:
            self._log(
                "[yellow]Bindings not loaded — routine commands (dock/undock/buy/sell) unavailable[/]"
            )
            return
        self._controls = ShipControls.from_binding_lookup(
            self._ctx.binding_lookup,
            self._ctx.input_controller,
            minimum_action_hold_s=self._config.controls.minimum_action_hold_seconds,
            continuous_action_hold_s=self._config.controls.continuous_action_hold_seconds,
            sleeper=self._make_sleeper(),
        )

    def _cmd_reload_keymap(self) -> None:
        # A running routine keeps the controls it started with, so swapping keys mid-run would mislead.
        if self._routine_active:
            self._refuse_busy(
                "[yellow]Stop the running routine before reload_keymap.[/]"
            )
            return
        bindings_path = self._ctx.bindings.effective_path
        if bindings_path is None or not bindings_path.exists():
            self._log("[yellow]Bindings file unavailable; keymap not reloaded.[/]")
            return
        try:
            binding_lookup = load_binding_lookup(
                bindings_path, actions=_ALL_ROUTINE_ACTIONS
            )
        except Exception as exc:
            self._log(f"[red]Keymap reload failed: {escape(str(exc))}[/]")
            return
        self._ctx = replace(self._ctx, binding_lookup=binding_lookup)
        self._build_controls()
        self._log(
            "[green]Keymap reloaded.[/] [dim]Elite reads its bindings only at launch; restart the game for in-game changes.[/]"
        )
        self._log_bindings_status()

    def _cmd_reload_config(self) -> None:
        # Routines read their settings when they start, so a mid-run swap would only apply to some steps.
        if self._routine_active:
            self._refuse_busy(
                "[yellow]Stop the running routine before reload_config.[/]"
            )
            return
        try:
            config = load_config(self._config_path)
        except Exception as exc:
            self._log(
                f"[red]Config reload failed: {escape(str(exc))}[/] [dim]Kept the running config.[/]"
            )
            return
        self._config = config
        self._ctx = replace(self._ctx, config=config)
        self._build_controls()
        self._tts.apply_wording(config.tts)
        self._log(f"[green]Config reloaded from {escape(str(self._config_path))}.[/]")
        self._log(
            "[dim]Routine timings, haul and market settings and TTS wording apply from the next routine. "
            "Paths, input backend, timing jitter, TTS voice and server settings still need a restart.[/]"
        )

    def _load_saved_state(self) -> None:
        _persistence.load_saved_state(self)

    def _log_bindings_status(self) -> None:
        bindings_path = self._ctx.bindings.effective.get("path")
        bindings_source = self._ctx.bindings.cli_source_status()
        reason = self._ctx.bindings.effective.get("reason", "unknown")

        if bindings_path:
            self._log(
                f"[dim]Bindings file: {escape(str(bindings_path))} "
                f"(source: {escape(bindings_source)})[/]"
            )
        else:
            self._log(
                f"[yellow]Bindings file unavailable "
                f"(source: {escape(bindings_source)}; reason: {escape(str(reason))})[/]"
            )

        if self._ctx.binding_lookup is None:
            return

        if bindings_path:
            for warning in read_galaxy_map_binding_conflicts(
                Path(bindings_path), self._ctx.binding_lookup
            ):
                self._log(f"[yellow]Bindings warning — {escape(warning)}[/]")

        issues = {
            action: result
            for action, result in self._ctx.binding_lookup.issues().items()
            if action not in _STARTUP_BINDING_WARNING_IGNORED_ACTIONS
        }
        if not issues:
            return

        self._log(
            f"[yellow]Bindings warning — {len(issues)} routine action(s) "
            "have no usable keyboard mapping.[/]"
        )
        for action, result in sorted(issues.items()):
            reason = result.reason or result.status
            hint = format_binding_action_hint(action)
            self._log(
                f"[yellow]- {escape(action)} -> {escape(hint)}: {escape(reason)}[/]"
            )

    def _save_saved_state(self) -> None:
        _persistence.save_saved_state(self)

    def _clear_session_stats(self) -> None:
        _persistence.clear_session_stats(self)
        self._publish_protocol_data_refresh()

    def _stop_session_stats(self) -> None:
        _persistence.stop_session_stats(self)
        self._publish_protocol_data_refresh()

    def _log_startup_modes(self) -> None:
        state = "on" if self._instant_mode else "off"
        self._log(f"[dim]Instant mode {state} — control with: instant[/]")
        if self._ctx.input_controller is not None:
            if self._ctx.input_controller.current_target().mode == "wine_helper":
                try:
                    self._set_wine_helper_input_target()
                except (RuntimeError, ValueError, OSError) as exc:
                    self._log(
                        f"[red]Wine helper startup failed: {escape(str(exc))} (input stays on wine_helper; fix and run set_input wine_helper)[/]"
                    )
            self._log(
                f"[dim]Input target {escape(self._describe_input_target())} "
                "— control with: set_input | set_pid | set_hwnd[/]"
            )

    def _describe_input_target(self) -> str:
        controller = self._ctx.input_controller
        if controller is None:
            return "unavailable"
        # Called for every snapshot, so it must not round-trip to the wine helper.
        return controller.current_target().summary()

    def _set_wine_helper_input_target(self) -> str:
        return self._require_input_controller().set_wine_helper_target().summary()

    def _set_foreground_input_target(self) -> str:
        controller = self._require_input_controller()
        target = controller.set_foreground_target()
        return target.summary()

    def _set_pid_input_target(self, pid: int) -> str:
        controller = self._require_input_controller()
        target = controller.set_pid_target(pid)
        return target.summary()

    def _set_hwnd_input_target(self, hwnd: int) -> str:
        controller = self._require_input_controller()
        target = controller.set_hwnd_target(hwnd)
        return target.summary()

    def _auto_target_input(self, process_name: str, *, prefer: str) -> str:
        controller = self._require_input_controller()
        target = controller.auto_target(process_name, prefer=prefer)
        return target.summary()

    def _require_input_controller(self):
        controller = self._ctx.input_controller
        if controller is None:
            raise RuntimeError("No local input backend is available for this runtime.")
        return controller

    def _announce_startup_greeting(self) -> None:
        self._announce_tts(AnnouncementId.STARTUP_GREETING)

    def _log_current_version(self, *, is_latest: bool | None) -> None:
        current = _version.display_version(self._current_version)
        if is_latest is True:
            self._log(
                f"[dim]Currently running latest version "
                f"(*{escape(current)}*) of {_version.PROJECT_DISPLAY_NAME}[/]"
            )
            return
        self._log(
            f"[dim]Currently running version *{escape(current)}* of {_version.PROJECT_DISPLAY_NAME}[/]"
        )

    def _log_update_available(self, release: _version.GitHubRelease) -> None:
        self._log(
            f"[yellow]A newer {_version.PROJECT_DISPLAY_NAME} release is available: "
            f"{escape(release.display_name)}[/]"
        )
        self._log_current_version(is_latest=False)
        self._log(f"[dim]{escape(release.html_url)}[/]")

    def _bootstrap_ship_state(self) -> None:
        _bootstrap.bootstrap_ship_state(self)
        self._tts.set_commander_name(self._ship.commander)

    def _sync_status_state(self) -> None:
        _bootstrap.sync_status_state(self)
        _bootstrap.sync_cargo_manifest(self, update_count=False)

    # ── Market and ship state ──────────────────────────────────────────────────

    def _laden_jump_range_ly(self) -> float:
        """The current ship's laden range from its Loadout; haul_search.toml, else the default, before one is known."""
        if self._ship.laden_jump_range_ly is not None:
            return self._ship.laden_jump_range_ly
        try:
            return laden_jump_range(
                {}, search_defaults=load_haul_search_config(), ship_laden_ly=None
            )
        except (OSError, HaulSearchConfigError, ValueError):
            return DEFAULT_LADEN_JUMP_RANGE_LY

    def _lock_market_display(self) -> None:
        self._market.locked = True
        self._log("[dim]Market panel pinned.[/]")

    def _unlock_market_display(self) -> None:
        self._market.locked = False
        self._log("[dim]Market panel following latest market.[/]")

    def _set_market_filter(self, value: str) -> None:
        self._market_filter = value.title()
        self._log(f"[dim]Market filter: {escape(self._market_filter)}[/]")

    def _clear_market_filter(self) -> None:
        self._market_filter = None
        self._log("[dim]Market filter cleared.[/]")

    def _selected_trade_route(self) -> TradeRoute | None:
        selected_index = self._selected_trade_route_index
        if selected_index is None:
            return None
        return next(
            (
                route
                for route in self._trade_routes.routes
                if route.index == selected_index
            ),
            None,
        )

    def _is_active_operator(self) -> bool:
        return (
            self._dependencies.data_source.current().session.client_role
            == "active_operator"
        )

    def _check_routine_ready(self) -> bool:
        return _workers.check_routine_ready(self)

    def _log(self, msg: str) -> None:
        entry = build_activity_log_entry(msg)
        self._protocol_activity_log.append(entry)
        if len(self._protocol_activity_log) > self._activity_log_max_lines:
            self._protocol_activity_log = self._protocol_activity_log[
                -self._activity_log_max_lines :
            ]
        self._backend.publish_activity_log(entry)

    def _start_haul_stats(
        self,
        *,
        station_1_buying: str,
        station_2_buying: str,
        station_1: str,
        station_2: str,
        expected_profit_per_trip_text: str = "",
        tracking: bool,
    ) -> None:
        _haul_tracking.start_haul_stats(
            self,
            station_1_buying=station_1_buying,
            station_2_buying=station_2_buying,
            station_1=station_1,
            station_2=station_2,
            expected_profit_per_trip_text=expected_profit_per_trip_text,
            tracking=tracking,
        )

    def _stop_haul_stats(self) -> None:
        _haul_tracking.stop_haul_stats(self)

    def _suspend_haul_stats(self) -> None:
        _haul_tracking.suspend_haul_stats(self)

    def _pause_haul_stats(self) -> None:
        _haul_tracking.pause_haul_stats(self)

    def _resume_haul_stats(self) -> None:
        _haul_tracking.resume_haul_stats(self)

    def _finalize_completed_haul_run(self) -> None:
        _haul_tracking.finalize_completed_haul_run(self)

    def _handle_haul_event(
        self, ev: dict[str, Any], *, station_before: str | None
    ) -> None:
        _haul_tracking.handle_haul_event(self, ev, station_before=station_before)

    def _announce_tts(self, message_id: AnnouncementId, /, **values: object) -> None:
        _haul_tracking.record_haul_warning(self, message_id)
        render_announcement = getattr(self._tts, "render_announcement", None)
        rendered = (
            render_announcement(message_id, **values)
            if callable(render_announcement)
            else None
        )
        if rendered is not None:
            self._publish_announcement(message_id.value, rendered, dict(values))
        self._tts.announce(message_id, **values)

    def _publish_announcement(
        self, announcement_id: str, text: str, values: dict[str, object]
    ) -> None:
        """Send a spoken line to pages and, on a peer, up to the hub."""
        announcement = build_announcement_event(
            announcement_id=announcement_id,
            message_text=text,
            message_values=values,
        )
        self._protocol_announcements.append(announcement)
        if len(self._protocol_announcements) > _PROTOCOL_ANNOUNCEMENT_CACHE_LIMIT:
            self._protocol_announcements = self._protocol_announcements[
                -_PROTOCOL_ANNOUNCEMENT_CACHE_LIMIT:
            ]
        self._backend.publish_announcement(announcement)

    def _announce_tts_for_event(
        self, ev: dict[str, Any], *, station_before: str | None
    ) -> None:
        event = str(ev.get("event", ""))
        if event == "FSDTarget":
            system_name = str(ev.get("Name", "")).strip()
            if system_name:
                self._announce_tts(
                    AnnouncementId.FSD_TARGET_LOCKED, system_name=system_name
                )
        elif event == "Docked":
            self._announce_tts(AnnouncementId.DOCKING_COMPLETE)
        elif event == "Undocked" and station_before and self._haul_stats.active:
            self._announce_tts(AnnouncementId.UNDOCKING)
        elif (
            event == "StartJump" and str(ev.get("JumpType", "")).lower() == "hyperspace"
        ):
            system_name = (
                str(ev.get("StarSystem", "")).strip()
                or str(self._ship.target or "").strip()
            )
            if system_name:
                self._announce_tts(
                    AnnouncementId.JUMP_INITIATED, system_name=system_name
                )
        elif event == "FSDJump":
            system_name = str(ev.get("StarSystem", "")).strip()
            if system_name:
                self._announce_tts(AnnouncementId.ARRIVAL, system_name=system_name)
        elif event == "SupercruiseExit":
            station_name = (
                str(ev.get("StationName", "")).strip()
                or str(ev.get("Body", "")).strip()
                or str(ev.get("BodyName", "")).strip()
            )
            if station_name:
                self._announce_tts(
                    AnnouncementId.APPROACHING_STATION, station_name=station_name
                )
        elif event == "MarketBuy":
            self._announce_tts(AnnouncementId.CARGO_LOADED)
        elif event == "MarketSell" and "TotalSale" in ev:
            self._announce_tts(
                AnnouncementId.SALE_PROFIT,
                revenue_short=format_credits_short(int(ev["TotalSale"])),
            )

    def _publish_protocol_data_refresh(self) -> None:
        sink = self._protocol_external_event_sink
        if sink is None:
            return
        sink.publish_data_refresh()

    def _default_haul_matches(self, entry: CommandHistoryEntry) -> bool:
        return _replay.default_haul_matches(self, entry)

    def _resume_label(self, entry: CommandHistoryEntry) -> str:
        return _history.resume_label(entry, self._saved_state.default_haul)

    def _filtered_resume_entries(self) -> list[ReplaySelection]:
        return _replay.filtered_resume_entries(self)

    def _selected_resume_entry(self) -> CommandHistoryEntry | None:
        return _replay.selected_resume_entry(self)

    def _show_resume_picker(self) -> None:
        _replay.show_resume_picker(self)

    def _refresh_resume_picker(self) -> None:
        _replay.refresh_resume_picker(self)

    def _close_resume_picker(self) -> None:
        _replay.close_resume_picker(self)

    def _resume_execute_selected(self) -> None:
        entry = self._selected_resume_entry()
        if entry is None:
            return
        self._close_resume_picker()
        _replay.replay_history_entry(self, entry, edit=False)

    def _resume_execute_selected_immediate(self) -> None:
        entry = self._selected_resume_entry()
        if entry is None:
            return
        self._close_resume_picker()
        _replay.replay_history_entry(self, entry, edit=False, skip_delay=True)

    def _resume_edit_selected(self) -> None:
        entry = self._selected_resume_entry()
        if entry is None:
            return
        self._close_resume_picker()
        _replay.replay_history_entry(self, entry, edit=True)

    def _resume_toggle_default_selected(self) -> None:
        entry = self._selected_resume_entry()
        if entry is None:
            return
        if entry.command != "haul" or _history.is_haul_search_entry(entry):
            self._log(
                "[dim]Only two-station haul loop entries can be saved as the default.[/]"
            )
            return
        if _replay.default_haul_matches(self, entry):
            self._saved_state.default_haul = {}
            self._log("[dim]Cleared saved default haul.[/]")
        else:
            self._saved_state.default_haul = {
                str(key): str(value) for key, value in entry.params.items()
            }
            cargo = self._saved_state.default_haul.get("station_1_buying", "haul")
            self._log(f"[dim]Saved default haul from history: {escape(cargo)}[/]")
        self._save_saved_state()
        self._refresh_resume_picker()

    def _replay_history_entry(
        self,
        entry: CommandHistoryEntry,
        *,
        edit: bool,
        skip_delay: bool = False,
    ) -> None:
        _replay.replay_history_entry(self, entry, edit=edit, skip_delay=skip_delay)

    # ── Market JSON ────────────────────────────────────────────────────────────

    # ── Journal event processing ───────────────────────────────────────────────

    def _handle_event(self, ev: dict[str, Any]) -> None:
        self._append_journal_event(ev)
        event = ev.get("event", "")
        station_before = self._ship.station
        _events.apply_ship_event(self._ship, ev)
        self._tts.set_commander_name(self._ship.commander)
        self._sync_status_state()
        if event in {"Cargo", "MarketBuy", "MarketSell"}:
            _bootstrap.sync_cargo_manifest(self)

        facts = journal_event_updates(ev)
        if facts:
            self._record_station_facts(facts)
        if event in {"Docked", "Market"}:
            self._load_market_json()

        msg = self._activity_line(ev)
        if msg:
            self._log(msg)

        self._handle_haul_event(ev, station_before=station_before)
        self._announce_tts_for_event(ev, station_before=station_before)
        self._publish_protocol_data_refresh()

    def _activity_line(self, ev: dict[str, Any]) -> str | None:
        return _rendering.activity_line(ev)

    # ── Background status watcher ──────────────────────────────────────────────

    def _start_watcher_loop(self) -> None:
        if self._watcher_thread is not None:
            return
        watcher = JournalWatcher(self._journal_dir)
        self._watcher_thread = Thread(
            target=run_watcher_loop,
            kwargs={
                "stop": self._watcher_stop,
                "poll": watcher.poll,
                "handle_event": self._handle_event,
                "sync_status": self._sync_status_state,
                "load_market": self._load_market_json,
                "refresh_haul": self._publish_protocol_data_refresh,
                "refresh_s": self._config.control_room.status_refresh_seconds,
                "clock": time.monotonic,
                "sleep": time.sleep,
            },
            name="journal-watcher",
            daemon=True,
        )
        self._watcher_thread.start()

    def _close_watcher(self) -> None:
        self._watcher_stop.set()
        if self._watcher_thread is not None:
            self._watcher_thread.join(timeout=1.0)

    # ── Routine dispatch ───────────────────────────────────────────────────────

    def _run_in_thread(self, fn: Callable[[], RoutineResult | None]) -> RoutineHandle:
        return self._routine_runner.start(
            lambda: _workers.run_routine_thread(self, fn),
            self._active_routine_name or "routine",
        )

    def _close_routines(self) -> None:
        with self._routine_lock:
            self._routines_closed = True
            handle = self._routine_worker
            self._routine_runner.cancel_all()
            if handle is not None:
                handle.cancel()
        if handle is not None:
            handle.join(timeout=1.0)

    def _clear_routine(self) -> None:
        _workers.clear_routine(self, None)

    # ── Quit ───────────────────────────────────────────────────────────────────

    def _cancel_prompt_flow(self, source: str) -> bool:
        return _prompts.cancel_prompt_flow(
            self,
            default_placeholder=self._default_command_placeholder,
            source=source,
        )

    def _handle_interrupt(self, source: str) -> None:
        if self._cancel_prompt_flow(source):
            return
        self._cancel_active_routine(source)

    def _handle_routine_stop_request(
        self, source: str, *, stop_mode: RoutineStopMode
    ) -> None:
        if self._cancel_prompt_flow(source):
            return
        self._cancel_active_routine(source, stop_mode=stop_mode)

    def _request_haul_pause(self, source: str) -> None:
        if self._active_routine_name != "haul" or not self._routine_active:
            self._log(
                f"[yellow]{escape(source)} received — no active haul to pause.[/]"
            )
            return
        if self._haul_paused:
            self._log(
                f"[yellow]{escape(source)} received — haul is already paused at station.[/]"
            )
            return
        if self._haul_pause_requested:
            self._log(
                f"[yellow]{escape(source)} received — haul pause is already pending.[/]"
            )
            return
        self._haul_pause_requested = True
        self._log(
            f"[yellow]{escape(source)} received — haul will pause at the next station.[/]"
        )
        self._announce_tts(AnnouncementId.HAUL_PAUSE_REQUESTED)
        self._publish_protocol_data_refresh()

    def _resume_haul(self, source: str) -> None:
        if self._active_routine_name != "haul" or not self._routine_active:
            self._log(
                f"[yellow]{escape(source)} received — no active haul to resume.[/]"
            )
            return
        if not self._haul_pause_requested and not self._haul_paused:
            self._log(f"[yellow]{escape(source)} received — haul is not paused.[/]")
            return
        was_paused = self._haul_paused
        self._haul_pause_requested = False
        if not was_paused:
            self._log(
                f"[yellow]{escape(source)} received — pending haul pause cancelled.[/]"
            )
        else:
            self._log(f"[yellow]{escape(source)} received — resuming haul.[/]")
        self._publish_protocol_data_refresh()

    def _enter_haul_pause(self, station_index: int) -> None:
        if not self._haul_pause_requested:
            return
        if not self._haul_paused:
            self._haul_paused = True
            self._pause_haul_stats()
            self._log(
                f"[yellow]Haul paused at station {station_index}; type `resume` to continue.[/]"
            )
            self._announce_tts(AnnouncementId.HAUL_PAUSED, station_index=station_index)
        self._publish_protocol_data_refresh()

    def _exit_haul_pause(self, station_index: int) -> None:
        if self._haul_paused:
            self._haul_paused = False
            self._resume_haul_stats()
            self._log(f"[green]Haul resumed from station {station_index}.[/]")
        self._haul_pause_requested = False
        self._publish_protocol_data_refresh()

    def _wait_for_haul_resume(self, station_index: int) -> None:
        self._enter_haul_pause(station_index)
        sleeper = self._make_sleeper()
        while self._haul_pause_requested:
            sleeper(0.5)
        self._exit_haul_pause(station_index)

    def _cancel_active_routine(
        self, source: str, *, stop_mode: RoutineStopMode = "toggle"
    ) -> None:
        if self._stop_haul_tracking(source):
            return
        if stop_mode == "after_run":
            self._request_deferred_haul_stop(source)
            return
        if stop_mode == "now":
            self._cancel_active_routine_now(source)
            return
        with self._routine_lock:
            handle = self._routine_worker
        if handle is None:
            self._routine_active = False
            self._active_routine_name = None
            self._clear_pending_haul_stop()
            self._log(
                f"[yellow]{escape(source)} received — no active routine to cancel.[/]"
            )
            return
        if self._active_routine_name == "haul" and not self._haul_stop_requested:
            self._haul_stop_requested = True
            self._log(
                f"[yellow]{escape(source)} received — haul will stop after this run at station 1 before a new cycle.[/]"
            )
            self._announce_tts(AnnouncementId.HAUL_STOP_AFTER_RUN)
            return
        if (
            self._active_routine_name == "multi_leg_haul"
            and not self._haul_stop_requested
        ):
            self._haul_stop_requested = True
            self._log(
                f"[yellow]{escape(source)} received — multi-leg haul will stop at the next station boundary before departure.[/]"
            )
            return
        if self._active_routine_name == "haul" and self._haul_stop_requested:
            self._haul_stop_requested = False
            self._log(
                f"[yellow]{escape(source)} received again — cancelling haul immediately.[/]"
            )
            self._announce_tts(AnnouncementId.HAUL_CANCELLED)
        elif (
            self._active_routine_name == "multi_leg_haul" and self._haul_stop_requested
        ):
            self._haul_stop_requested = False
            self._log(
                f"[yellow]{escape(source)} received again — cancelling multi-leg haul immediately.[/]"
            )
            self._announce_tts(AnnouncementId.HAUL_CANCELLED)
        else:
            self._log(
                f"[yellow]{escape(source)} received — cancelling active routine.[/]"
            )
            if self._active_routine_name in {"haul", "multi_leg_haul"}:
                self._announce_tts(AnnouncementId.HAUL_CANCELLED)
        handle.cancel()

    def _request_deferred_haul_stop(self, source: str) -> None:
        if self._routine_worker is None:
            self._routine_active = False
            self._active_routine_name = None
            self._clear_pending_haul_stop()
            self._log(
                f"[yellow]{escape(source)} received — no active routine to stop.[/]"
            )
            return
        if self._active_routine_name == "haul":
            if self._haul_stop_requested:
                self._log(
                    f"[yellow]{escape(source)} received — haul stop after this run is already pending.[/]"
                )
                return
            self._haul_stop_requested = True
            self._log(
                f"[yellow]{escape(source)} received — haul will stop after this run at station 1 before a new cycle.[/]"
            )
            self._announce_tts(AnnouncementId.HAUL_STOP_AFTER_RUN)
            return
        if self._active_routine_name == "multi_leg_haul":
            if self._haul_stop_requested:
                self._log(
                    f"[yellow]{escape(source)} received — multi-leg haul stop is already pending.[/]"
                )
                return
            self._haul_stop_requested = True
            self._log(
                f"[yellow]{escape(source)} received — multi-leg haul will stop at the next station boundary before departure.[/]"
            )
            return
        self._log(
            f"[yellow]{escape(source)} received — deferred stop is only available for haul routines; cancelling active routine now.[/]"
        )
        self._cancel_active_routine_now(source)

    def _cancel_active_routine_now(self, source: str) -> None:
        with self._routine_lock:
            handle = self._routine_worker
        if handle is None:
            self._routine_active = False
            self._active_routine_name = None
            self._clear_pending_haul_stop()
            self._log(
                f"[yellow]{escape(source)} received — no active routine to cancel.[/]"
            )
            return
        active_name = self._active_routine_name
        self._clear_pending_haul_stop()
        if active_name == "haul":
            self._log(
                f"[yellow]{escape(source)} received — cancelling haul immediately.[/]"
            )
            self._announce_tts(AnnouncementId.HAUL_CANCELLED)
        elif active_name == "multi_leg_haul":
            self._log(
                f"[yellow]{escape(source)} received — cancelling multi-leg haul immediately.[/]"
            )
            self._announce_tts(AnnouncementId.HAUL_CANCELLED)
        else:
            self._log(
                f"[yellow]{escape(source)} received — cancelling active routine immediately.[/]"
            )
        handle.cancel()

    def _stop_haul_tracking(self, source: str) -> bool:
        # Track only runs no routine, so every stop (now, after run, Ctrl-C) ends the tracking instead.
        if self._routine_active or not (
            self._haul_stats.tracking and self._haul_stats.active
        ):
            return False
        self._stop_haul_stats()
        self._log(f"[yellow]{escape(source)} received — stopped tracking the haul.[/]")
        return True

    def _clear_pending_haul_stop(self) -> None:
        self._haul_stop_requested = False
        self._haul_pause_requested = False
        self._haul_paused = False
        self._haul_stats.paused = False

    def _request_shutdown(self, source: str) -> None:
        if self._shutdown_requested:
            return
        self._shutdown_requested = True
        self._log(f"[yellow]{escape(source)} received — exiting control room.[/]")
        self._finalize_shutdown()

    def _append_journal_event(self, ev: dict[str, Any]) -> None:
        handle = self._ensure_journal_artifact_log_handle()
        if handle is None:
            return
        handle.write(json.dumps(ev))
        handle.write("\n")
        self._journal_artifact_log_pending_writes += 1
        if (
            self._journal_artifact_log_pending_writes
            >= _JOURNAL_ARTIFACT_LOG_FLUSH_EVERY
        ):
            self._flush_journal_artifact_log()

    def _debug_log(self, event: str, /, **fields: object) -> None:
        payload = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "event": event,
            **fields,
        }
        try:
            self._debug_artifact_log_path.parent.mkdir(parents=True, exist_ok=True)
            with self._debug_artifact_log_path.open(
                "a", encoding="utf-8", buffering=1
            ) as handle:
                handle.write(json.dumps(payload, ensure_ascii=True))
                handle.write("\n")
        except OSError:
            return

    def _ensure_journal_artifact_log_handle(self) -> IO[str] | None:
        if self._journal_artifact_log_handle is not None:
            return self._journal_artifact_log_handle
        try:
            self._journal_artifact_log_path.parent.mkdir(parents=True, exist_ok=True)
            self._journal_artifact_log_handle = self._journal_artifact_log_path.open(
                "a",
                encoding="utf-8",
                buffering=_JOURNAL_ARTIFACT_LOG_BUFFER_SIZE,
            )
        except OSError:
            return None
        return self._journal_artifact_log_handle

    def _flush_journal_artifact_log(self) -> None:
        handle = self._journal_artifact_log_handle
        if handle is None or self._journal_artifact_log_pending_writes == 0:
            return
        try:
            handle.flush()
        except OSError:
            return
        self._journal_artifact_log_pending_writes = 0

    def _finalize_shutdown(self) -> None:
        with self._routine_lock:
            if self._shutdown_finalized:
                return
            self._shutdown_finalized = True
            self._routines_closed = True
        self._close_routines()
        self._close_watcher()
        if self._journal_artifact_log_handle is not None:
            self._flush_journal_artifact_log()
            try:
                self._journal_artifact_log_handle.close()
            except OSError:
                pass
            self._journal_artifact_log_handle = None
            self._journal_artifact_log_pending_writes = 0
        self._tts.close()
        if self._ctx.input_controller is not None:
            try:
                self._ctx.input_controller.close()
            except (RuntimeError, OSError) as exc:
                self._log(f"[red]Input shutdown failed: {escape(str(exc))}[/]")

    # ── Command input ──────────────────────────────────────────────────────────

    def _dispatch_command(self, raw: str, *, skip_delay: bool | None = None) -> None:
        self._dependencies.execution.submit_command(raw, skip_delay=skip_delay)

    def _submit_prompt_input(self, raw: str) -> None:
        if self._haul_prompt_step:
            self._handle_haul_prompt(raw)
            return
        if self._haul_confirm_buy_station:
            self._handle_haul_confirm_prompt(raw)
            return
        if self._dest_prompt_destination:
            dispatch = _prompts.resolve_destination_prompt_submission(
                self._prompt_state,
                raw,
                parse_optional_nonnegative_float=lambda value, default, label: (
                    self._parse_optional_nonnegative_float(
                        value,
                        default=default,
                        label=label,
                    )
                ),
            )
            if dispatch is None:
                return
            _prompts.clear_command_input_prefill(self._prompt_state)
            self._dispatch_dest(
                dispatch.destination,
                dispatch.galaxy_map_settle,
                skip_delay=dispatch.skip_delay,
                raw_command=dispatch.raw_command,
            )

    def _dispatch_dest(
        self,
        destination: str,
        galaxy_map_settle: float,
        *,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        self._dependencies.execution.dispatch_destination(
            destination,
            galaxy_map_settle,
            skip_delay=skip_delay,
            raw_command=raw_command,
        )

    def _dispatch_haul_loop(
        self,
        *,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        self._dependencies.execution.dispatch_haul_loop(
            params=dict(self._haul_params),
            skip_delay=skip_delay,
            raw_command=raw_command,
        )

    def _dispatch_travel(
        self,
        *,
        system: str,
        station: str | None = None,
        manual_landing: bool = False,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        self._dependencies.execution.dispatch_travel(
            system=system,
            station=station,
            manual_landing=manual_landing,
            skip_delay=skip_delay,
            raw_command=raw_command,
        )

    def _handle_haul_prompt(self, value: str) -> None:
        self._dependencies.execution.handle_haul_prompt(value)

    def _handle_haul_confirm_prompt(self, value: str) -> None:
        self._dependencies.execution.handle_haul_confirm_prompt(value)

    def _parse_optional_nonnegative_float(
        self, raw: str, *, default: float, label: str
    ) -> float | None:
        return _prompts.parse_optional_nonnegative_float(
            self,
            raw,
            default=default,
            label=label,
        )

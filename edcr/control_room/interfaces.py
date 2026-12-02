from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

from edcr.config import AppConfig
from edcr.control_room.models import (
    HaulStats,
    MarketData,
    PromptState,
    ShipState,
    TradeRoutesData,
)
from edcr.control_room.routine_runner import RoutineHandle
from edcr.control_room_state import CommandHistoryEntry, ControlRoomState
from edcr.progress_controls import ProgressShipControls
from edcr.tts import AnnouncementId, TTSAnnouncer


class CommandHost(Protocol):
    _journal_dir: Path | None
    _ctx: Any
    _config: AppConfig
    _config_path: Path
    _config_loaded_from_example_fallback: bool
    _ship: ShipState
    _verbose_controls: bool
    _instant_mode: bool
    _market_filter: str | None
    _market: MarketData
    _trade_routes: TradeRoutesData
    _saved_state: ControlRoomState
    _tts: TTSAnnouncer
    _haul_stats: HaulStats

    def _log(self, msg: str) -> None: ...
    def _refuse_busy(self, msg: str) -> None: ...
    def _stop_haul_stats(self) -> None: ...
    def _publish_protocol_data_refresh(self) -> None: ...
    def _publish_announcement(
        self, announcement_id: str, text: str, values: dict[str, object]
    ) -> None: ...
    def _record_history_entry(self, entry: CommandHistoryEntry) -> None: ...
    def _save_saved_state(self) -> None: ...
    def _request_shutdown(self, source: str) -> None: ...
    def _cmd_dock(self, *, skip_delay: bool = False) -> None: ...
    def _cmd_undock(self, *, skip_delay: bool = False) -> None: ...
    def _cmd_jump(self, *, skip_delay: bool = False) -> None: ...
    def _cmd_escape(self, *, skip_delay: bool = False) -> None: ...
    def _cmd_boost(self, *, skip_delay: bool = False) -> None: ...
    def _cmd_buy(self, rest: str, *, skip_delay: bool = False) -> None: ...
    def _cmd_sell(self, rest: str, *, skip_delay: bool = False) -> None: ...
    def _cmd_haul(
        self,
        rest: str,
        *,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None: ...
    def _cmd_multi_leg_haul(
        self,
        rest: str,
        *,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None: ...
    def _cmd_travel(
        self,
        rest: str,
        *,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None: ...
    def _cmd_dest(
        self,
        destination: str,
        *,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None: ...
    def _cmd_reload_config(self) -> None: ...
    def _cmd_reload_keymap(self) -> None: ...
    def _show_resume_picker(self) -> None: ...
    def _load_market_json(self) -> None: ...
    def _lock_market_display(self) -> None: ...
    def _unlock_market_display(self) -> None: ...
    def _set_market_filter(self, value: str) -> None: ...
    def _clear_market_filter(self) -> None: ...
    def _clear_session_stats(self) -> None: ...
    def _stop_session_stats(self) -> None: ...
    def _request_haul_pause(self, source: str) -> None: ...
    def _resume_haul(self, source: str) -> None: ...
    def _describe_input_target(self) -> str: ...
    def _set_wine_helper_input_target(self) -> str: ...
    def _set_foreground_input_target(self) -> str: ...
    def _set_pid_input_target(self, pid: int) -> str: ...
    def _set_hwnd_input_target(self, hwnd: int) -> str: ...
    def _auto_target_input(self, process_name: str, *, prefer: str) -> str: ...


class RoutineHost(Protocol):
    _config: AppConfig
    _controls: Any
    _routine_active: bool
    _routine_worker: RoutineHandle | None
    _verbose_controls: bool
    _instant_mode: bool
    _journal_dir: Path
    _market_path: Path
    _ship: ShipState
    _trade_routes: TradeRoutesData
    _active_routine_name: str | None
    _haul_stop_requested: bool
    _time_fn: Callable[[], float]

    def _log(self, msg: str) -> None: ...
    def _refuse_busy(self, msg: str) -> None: ...
    def _announce_tts(
        self, message_id: AnnouncementId, /, **values: object
    ) -> None: ...
    def _check_routine_ready(self) -> bool: ...
    def _make_progress(self) -> Callable[[str], None]: ...
    def _make_controls(
        self, progress_fn: Callable[[str], None]
    ) -> ProgressShipControls: ...
    def _make_watcher(self) -> Any: ...
    def _make_sleeper(self) -> Callable[[float], None]: ...
    def _start_delayed_routine(
        self,
        *,
        description: str,
        start_message: str,
        fn: Callable[[], Any],
        skip_delay: bool = False,
        active_routine_name: str | None = None,
        on_start: Callable[[], None] | None = None,
    ) -> None: ...
    def _run_in_thread(self, fn: Callable[[], Any]) -> RoutineHandle: ...
    def _raise_if_worker_cancelled(self) -> None: ...
    def _clear_pending_haul_stop(self) -> None: ...
    def _set_haul_phase(self, phase: str | None, station_index: int | None) -> None: ...
    def _publish_protocol_data_refresh(self) -> None: ...


class NavigationHost(RoutineHost, Protocol):
    def _record_history_entry(self, entry: CommandHistoryEntry) -> None: ...
    def _start_dest_prompt(
        self,
        destination: str,
        *,
        settle_default: float | None = None,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None: ...


class TradeHost(RoutineHost, Protocol):
    def _record_history_entry(self, entry: CommandHistoryEntry) -> None: ...


class HaulHost(RoutineHost, Protocol):
    _haul_params: dict[str, str]
    _saved_state: ControlRoomState
    _trade_route_picker_open: bool
    _selected_trade_route_index: int | None
    _presented_trade_route_query_url: str
    _presented_trade_route_searched_at: str

    def _record_history_entry(self, entry: CommandHistoryEntry) -> None: ...
    def _save_saved_state(self) -> None: ...
    def _start_haul_search_prompt(
        self,
        *,
        system_name: str,
        seed: dict[str, str] | None = None,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None: ...
    def _start_haul_prompt(
        self,
        *,
        commodity: str,
        prompt_for_commodity: bool,
        seed: dict[str, str] | None = None,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None: ...
    def _start_haul_confirm_prompt(self, station: str) -> None: ...
    def _dispatch_haul_search(
        self,
        *,
        system_name: str,
        query_params: dict[str, str],
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None: ...
    def _start_haul_stats(
        self,
        *,
        station_1_buying: str,
        station_2_buying: str,
        station_1: str,
        station_2: str,
        expected_profit_per_trip_text: str = "",
        tracking: bool,
    ) -> None: ...
    def _stop_haul_stats(self) -> None: ...
    def _suspend_haul_stats(self) -> None: ...
    def _wait_for_haul_resume(self, station_index: int) -> None: ...


class TravelHost(RoutineHost, Protocol):
    def _record_history_entry(self, entry: CommandHistoryEntry) -> None: ...


class ReplayInputHost(Protocol):
    _prompt_state: PromptState

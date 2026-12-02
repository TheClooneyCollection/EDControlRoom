from __future__ import annotations

from pathlib import Path

from edcr.config import (
    AppConfig,
    ControlRoomConfig,
    ControlsConfig,
    MarketBuyHoldSegmentConfig,
    PathsConfig,
    RuntimeConfig,
    TTSConfig,
)
from edcr.runtime import ResolvedPath, RuntimeContext
from edcr.timing import TimingChannelConfig, TimingConfig, TimingSampler
from edcr.version import GitHubRelease


def make_timing_config() -> TimingConfig:
    channel = TimingChannelConfig(
        sigma=0.0, min_factor=1.0, max_factor=1.0, min_seconds=0.0
    )
    return TimingConfig(
        enabled=False,
        distribution="log_normal",
        delay=channel,
        hold=channel,
        typing=channel,
    )


def make_app_config(
    journal_dir: Path, *, activity_log_max_lines: int = 2000
) -> AppConfig:
    return AppConfig(
        paths=PathsConfig(journal_dir=journal_dir, bindings_file=None),
        controls=ControlsConfig(
            hardpoints_retract_timeout_seconds=5.0,
            start_hotkey="home",
            stop_hotkey="end",
            scanner_mode="off",
            minimum_action_hold_seconds=0.1,
            continuous_action_hold_seconds=0.2,
            step_delay_seconds=0.3,
            galaxy_map_settle_seconds=2.0,
            dock_supercruise_exit_settle_seconds=3.0,
            haul_dock_timeout_seconds=600.0,
            undock_launch_retry_attempts=3,
            undock_timeout_seconds=30.0,
            undock_no_track_timeout_seconds=600.0,
            mass_lock_boost_delay_seconds=5.0,
            market_nav_delay_seconds=0.1,
            market_trade_max_attempts=3,
            market_buy_top_up_max_attempts=3,
            market_buy_max_hold_seconds=10.0,
            market_buy_hold_segments=(
                MarketBuyHoldSegmentConfig(start=0, function="flat", hold_seconds=1.0),
                MarketBuyHoldSegmentConfig(
                    start=100, function="linear", seconds_per_ton=0.01
                ),
                MarketBuyHoldSegmentConfig(
                    start=301, function="log", base_seconds=-4.25, multiplier=1.1829
                ),
            ),
            market_sell_quantity_restore_taps=5,
            market_sell_quantity_restore_tap_delay_seconds=0.05,
            market_critical_level_multiplier=10.0,
            haul_post_sell_settle_seconds=2.0,
            haul_two_way_auto_hyperspace_engage=True,
            haul_two_way_open_nav_panel_after_hyperspace_arrival=True,
            haul_two_way_nav_panel_open_delay_seconds=3.0,
        ),
        runtime=RuntimeConfig(platform="macos", debug=False),
        timing=make_timing_config(),
        control_room=ControlRoomConfig(
            state_file=journal_dir / ".control_room_state.json",
            haul_runs_file=journal_dir / ".control_room_haul_runs.jsonl",
            recent_markets_file=journal_dir / ".control_room_recent_markets.json",
            history_limit=20,
            activity_log_max_lines=activity_log_max_lines,
            command_delay_seconds=0.0,
            status_refresh_seconds=2.0,
        ),
        tts=TTSConfig(enabled=False, title="captain", disabled_messages=(), phrases={}),
    )


def make_runtime_context(
    journal_dir: Path,
    *,
    activity_log_max_lines: int = 2000,
    config_path: Path | None = None,
    used_example_config_fallback: bool = False,
    input_controller=None,
) -> RuntimeContext:
    resolved = ResolvedPath(
        configured={
            "path": str(journal_dir),
            "status": "ok",
            "reason": "test journal dir",
        },
        auto_detected={
            "path": str(journal_dir),
            "status": "ok",
            "reason": "test journal dir",
        },
        effective={
            "path": str(journal_dir),
            "status": "ok",
            "source": "configured",
            "reason": "test journal dir",
        },
    )
    return RuntimeContext(
        config=make_app_config(
            journal_dir,
            activity_log_max_lines=activity_log_max_lines,
        ),
        game_paths=None,
        journal=resolved,
        bindings=resolved,
        input_controller=input_controller,
        timing_sampler=TimingSampler(make_timing_config()),
        binding_lookup=None,
        config_path=config_path or journal_dir / "config.toml",
        used_example_config_fallback=used_example_config_fallback,
    )


class FakeVersionSource:
    def __init__(
        self,
        *,
        current_version: str = "9.9.9",
        latest_release: GitHubRelease | None = None,
    ) -> None:
        self.current_version = current_version
        self.latest_release = latest_release

    def get_current_version(self) -> str:
        return self.current_version

    def get_current_commit(self) -> str:
        return "abc1234"

    def fetch_latest_github_release(self) -> GitHubRelease | None:
        return self.latest_release


class CachedThemeVariables:
    """Textual rebuilds the theme's colour system in every App(); test apps never render, so build it once per theme."""

    _css_variables_by_theme: dict[str, dict[str, str]] = {}

    def get_css_variables(self) -> dict[str, str]:
        cached = self._css_variables_by_theme.get(self.theme)
        if cached is None:
            cached = self._css_variables_by_theme[self.theme] = (
                super().get_css_variables()
            )
        self.theme_variables = dict(cached)
        return dict(cached)

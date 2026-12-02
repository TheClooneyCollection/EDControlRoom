from __future__ import annotations

from dataclasses import dataclass, field, replace
from functools import lru_cache
import json
import math
from pathlib import Path
import sys
import tomllib
import yaml

from edcr.eddn.routes import TimeModel
from edcr.route_recommend import RouteRecommendSettings
from edcr.trip_time_fit import FIT_CURRENT, parse_fit_ship
from edcr.timing import (
    TimingChannelConfig,
    TimingConfig,
    VALID_TIMING_DISTRIBUTIONS,
)


DEFAULT_CONFIG_PATH = Path("config.toml")
EXAMPLE_CONFIG_PATH = Path("config.example.toml")
DEFAULT_PATHS_CONFIG_PATH = (
    Path(__file__).resolve().parent.parent / "defaults" / "paths.toml"
)
DEFAULT_INPUT_CONFIG_PATH = (
    Path(__file__).resolve().parent.parent / "defaults" / "input.toml"
)
DEFAULT_RUNTIME_CONFIG_PATH = (
    Path(__file__).resolve().parent.parent / "defaults" / "runtime.toml"
)
DEFAULT_CONTROLS_CONFIG_PATH = (
    Path(__file__).resolve().parent.parent / "defaults" / "controls.toml"
)
DEFAULT_CONTROL_ROOM_CONFIG_PATH = (
    Path(__file__).resolve().parent.parent / "defaults" / "control_room.toml"
)
DEFAULT_TIMING_CONFIG_PATH = (
    Path(__file__).resolve().parent.parent / "defaults" / "timing.toml"
)
DEFAULT_TTS_CONFIG_PATH = (
    Path(__file__).resolve().parent.parent / "defaults" / "tts.toml"
)
DEFAULT_EDDN_CONFIG_PATH = (
    Path(__file__).resolve().parent.parent / "defaults" / "eddn.toml"
)
DEFAULT_HUB_CONFIG_PATH = (
    Path(__file__).resolve().parent.parent / "defaults" / "hub.toml"
)
DEFAULT_ERROR_MESSAGES_CONFIG_PATH = (
    Path(__file__).resolve().parent.parent / "defaults" / "error_messages.yaml"
)
DEFAULT_MESSAGES_CONFIG_PATH = (
    Path(__file__).resolve().parent.parent / "defaults" / "messages.yaml"
)

VALID_PLATFORMS = {"linux", "macos", "windows"}
VALID_TTS_TITLE_MODES = {"commander", "custom", "commander_name"}
VALID_MARKET_BUY_HOLD_SEGMENT_FUNCTIONS = {"flat", "linear", "log"}
VALID_HUB_ROLES = {"hub", "peer", "standalone"}


def default_runtime_platform() -> str:
    if sys.platform == "darwin":
        return "macos"
    if sys.platform.startswith("linux"):
        return "linux"
    if sys.platform.startswith("win"):
        return "windows"
    raise ConfigError(
        "Config value `runtime.platform` must be set explicitly on this host. "
        "Supported runtime values are: linux, macos, windows."
    )


@dataclass(frozen=True)
class PathsConfig:
    journal_dir: Path | None
    bindings_file: Path | None


@dataclass(frozen=True)
class MarketBuyHoldSegmentConfig:
    start: int
    function: str
    hold_seconds: float = 0.0
    seconds_per_ton: float = 0.01
    base_seconds: float = 0.0
    multiplier: float = 1.0


@dataclass(frozen=True)
class ControlsConfig:
    start_hotkey: str
    stop_hotkey: str
    scanner_mode: str
    minimum_action_hold_seconds: float
    continuous_action_hold_seconds: float
    step_delay_seconds: float
    galaxy_map_settle_seconds: float
    dock_supercruise_exit_settle_seconds: float
    haul_dock_timeout_seconds: float
    undock_launch_retry_attempts: int
    undock_timeout_seconds: float
    undock_no_track_timeout_seconds: float
    mass_lock_boost_delay_seconds: float
    hardpoints_retract_timeout_seconds: float
    market_nav_delay_seconds: float
    market_trade_max_attempts: int
    market_buy_top_up_max_attempts: int
    market_buy_max_hold_seconds: float
    market_buy_hold_segments: tuple[MarketBuyHoldSegmentConfig, ...]
    market_sell_quantity_restore_taps: int
    market_sell_quantity_restore_tap_delay_seconds: float
    market_critical_level_multiplier: float
    haul_post_sell_settle_seconds: float
    haul_two_way_auto_hyperspace_engage: bool
    haul_two_way_open_nav_panel_after_hyperspace_arrival: bool
    haul_two_way_nav_panel_open_delay_seconds: float


@dataclass(frozen=True)
class HaulRoutineDefaults:
    market_buy_top_up_max_attempts: int
    market_buy_hold_segments: tuple[MarketBuyHoldSegmentConfig, ...]
    market_sell_quantity_restore_taps: int
    market_sell_quantity_restore_tap_delay_seconds: float
    dock_timeout_seconds: float
    undock_timeout_seconds: float
    undock_no_track_timeout_seconds: float
    galaxy_map_settle_seconds: float
    dock_supercruise_exit_settle_seconds: float
    mass_lock_boost_delay_seconds: float
    haul_post_sell_settle_seconds: float
    haul_two_way_auto_hyperspace_engage: bool
    haul_two_way_open_nav_panel_after_hyperspace_arrival: bool
    haul_two_way_nav_panel_open_delay_seconds: float
    market_critical_level_multiplier: float


@dataclass(frozen=True)
class WineHelperConfig:
    wine_path: str = ""
    bottle: str = ""
    helper_path: str = r"C:\edcr\edcr_input_helper.exe"
    process_name: str = "EliteDangerous64.exe"
    port: int = 47811
    launch: str = "managed"
    startup_timeout_s: float = 10.0
    request_timeout_s: float = 6.0
    max_hold_s: float = 30.0
    token_file: Path = Path(".wine_input_helper.token")


@dataclass(frozen=True)
class InputConfig:
    target: str = "foreground"
    linux_backend: str = "uinput"
    wine_helper: WineHelperConfig = field(default_factory=WineHelperConfig)


def validate_wine_helper(config: WineHelperConfig, *, selected: bool) -> None:
    if config.launch not in {"managed", "manual"}:
        raise ConfigError(
            "Config value `input.wine_helper.launch` must be managed or manual."
        )
    if isinstance(config.port, bool) or not 1 <= config.port <= 65535:
        raise ConfigError(
            "Config value `input.wine_helper.port` must be between 1 and 65535."
        )
    for key in ("startup_timeout_s", "request_timeout_s", "max_hold_s"):
        value = getattr(config, key)
        if not math.isfinite(value) or value <= 0:
            raise ConfigError(
                f"Config value `input.wine_helper.{key}` must be finite and positive."
            )
    for key in ("helper_path", "process_name") + (
        ("wine_path", "bottle") if selected else ()
    ):
        if not getattr(config, key).strip():
            raise ConfigError(f"Config value `input.wine_helper.{key}` must be set.")


def _input_config(raw: dict[str, object]) -> InputConfig:
    source = _optional_table(raw, "input")
    helper = _optional_table(source, "wine_helper")
    linux = _optional_table(source, "linux")
    default = WineHelperConfig()
    config = InputConfig(
        target=_string(source, "target", "foreground"),
        linux_backend=_string(linux, "backend", InputConfig.linux_backend),
        wine_helper=WineHelperConfig(
            **{
                key: _string(helper, key, getattr(default, key))
                for key in (
                    "wine_path",
                    "bottle",
                    "helper_path",
                    "process_name",
                    "launch",
                )
            },
            **{
                key: _float(helper, key, getattr(default, key))
                for key in ("startup_timeout_s", "request_timeout_s", "max_hold_s")
            },
            port=_integer(helper, "port", default.port),
            token_file=Path(
                _string(helper, "token_file", str(default.token_file))
            ).expanduser(),
        ),
    )
    if config.target not in {"foreground", "pid", "wine_helper"}:
        raise ConfigError(
            "Config value `input.target` must be foreground, pid or wine_helper."
        )
    if config.linux_backend not in {"uinput", "xdotool"}:
        raise ConfigError(
            "Config value `input.linux.backend` must be uinput or xdotool."
        )
    validate_wine_helper(config.wine_helper, selected=config.target == "wine_helper")
    return config


@dataclass(frozen=True)
class RuntimeConfig:
    platform: str
    debug: bool


@dataclass(frozen=True)
class ControlRoomConfig:
    state_file: Path
    haul_runs_file: Path
    recent_markets_file: Path
    history_limit: int
    activity_log_max_lines: int
    command_delay_seconds: float
    status_refresh_seconds: float = 2.0
    check_for_updates: bool = True
    home_system: str = ""
    clear_session_on_launch: bool = False
    route_compare_navroute_wait_seconds: float = 6.0
    route_compare_compare_retry_attempts: int = 3
    # Stations the Markets page lists; a hub keeps its peers' markets in the same list.
    recent_markets_limit: int = 20
    # A LAN-bound server (lan / hub / peer) also listens on 127.0.0.1, for local tunnels like Tailscale serve.
    lan_also_localhost: bool = True
    # A LAN-bound server listens on and advertises every LAN interface, not only the default-route one.
    lan_all_interfaces: bool = True
    # The headless server's log files (server lines; HTTP access lines); None writes none.
    log_file: Path | None = None
    access_log_file: Path | None = None


@dataclass(frozen=True)
class PiperVoiceConfig:
    executable: Path
    model: Path
    # Synthesis tweaks passed to piper; None leaves the model's (or piper's) own default.
    length_scale: float | None = None
    noise_scale: float | None = None
    noise_w_scale: float | None = None
    sentence_silence: float | None = None
    volume: float | None = None


PIPER_TUNING_KEYS = (
    "length_scale",
    "noise_scale",
    "noise_w_scale",
    "sentence_silence",
    "volume",
)


@dataclass(frozen=True)
class TTSConfig:
    enabled: bool = True
    title_mode: str = "commander_name"
    title: str = "commander"
    disabled_messages: tuple[str, ...] = ()
    phrases: dict[str, str] = field(default_factory=dict)
    # Speak through a Piper voice instead of the platform default when set.
    piper: PiperVoiceConfig | None = None


@dataclass(frozen=True)
class EddnConfig:
    enabled: bool = True
    relay: str = "tcp://eddn.edcd.io:9500"
    database_file: Path = Path(".eddn_markets.sqlite3")
    snapshot_url: str = ""
    snapshot_refresh_hours: float = 3.0
    max_age_days: float = 7.0
    # Seconds between EDDN status lines in the server log; 0 turns them off.
    status_every_s: float = 30.0
    # Trip time estimate for /routes and Best deal; `[eddn.time_model]` overrides single fields.
    time_model: TimeModel = field(default_factory=TimeModel)
    # "config" uses `time_model` as set; "fitted" uses the values fitted from the journal store per ship.
    time_model_source: str = "config"
    # Days of journal events the fit reads.
    time_model_fit_days: float = 14.0
    # Which fit "fitted" uses: "current" (the flown ship's), "pooled" (every ship's) or a ShipID.
    time_model_fit_ship: str | int = "current"
    recommend: RouteRecommendSettings = field(default_factory=RouteRecommendSettings)
    # Every role: whether Better routes callouts stay quiet at night, switched from the haul page.
    recommend_night_file: Path = Path(".control_room_recommend_night.json")


@dataclass(frozen=True)
class HubConfig:
    # "hub" and "standalone" own the market and station database; a "peer" owns none.
    role: str = "standalone"
    # Peer only: the hub this peer keeps its link open to; empty finds the hub on the LAN over mDNS.
    url: str = ""
    # Hub: what peers must present on the link. Peer: sent to the hub.
    token: str = ""
    # This node's name on the hub; empty means the host name.
    name: str = ""
    # Peer only: markets, station facts and haul runs wait here until the hub acknowledges them.
    outbox_file: Path = Path(".control_room_hub_outbox.sqlite3")
    # Hub only: every peer's finished haul runs, tagged with their node; its own stay in `haul_runs_file`.
    runs_file: Path = Path(".control_room_hub_runs.jsonl")
    # Hub only: the node whose callouts the hub voices and its speaker switch, set from the hub pages.
    voice_file: Path = Path(".control_room_hub_voice.json")
    # Hub and standalone: every node's journal events (chat left out), for fitting the trip time.
    journal_events_file: Path = Path(".control_room_journal.sqlite3")
    # Every role: how far this node's journal files have been passed on to the store or the outbox.
    journal_sync_file: Path = Path(".control_room_journal_sync.json")
    timeout_s: float = 10.0
    search_timeout_s: float = 180.0
    # Seconds of quiet on the link before the peer pings the hub; twice that without an answer redials.
    heartbeat_s: float = 30.0

    @property
    def owns_data(self) -> bool:
        return self.role != "peer"

    @property
    def enabled(self) -> bool:
        """A peer: it keeps a link to the hub at `url`, or to the one it finds on the LAN."""
        return self.role == "peer"


@dataclass(frozen=True)
class ErrorMessagesConfig:
    templates: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class MessagesConfig:
    templates: dict[str, str] = field(default_factory=dict)


def default_error_messages_config() -> ErrorMessagesConfig:
    return ErrorMessagesConfig(
        templates=_message_template_dict(
            _load_default_error_messages_table(), "templates"
        )
    )


def default_messages_config() -> MessagesConfig:
    return MessagesConfig(
        templates=_string_dict(_load_default_messages_table(), "templates")
    )


@dataclass(frozen=True)
class AppConfig:
    paths: PathsConfig
    controls: ControlsConfig
    runtime: RuntimeConfig
    timing: "TimingConfig"
    control_room: ControlRoomConfig
    input: InputConfig = field(default_factory=InputConfig)
    tts: TTSConfig = field(default_factory=TTSConfig)
    eddn: EddnConfig = field(default_factory=EddnConfig)
    hub: HubConfig = field(default_factory=HubConfig)
    messages: MessagesConfig = field(default_factory=default_messages_config)
    error_messages: ErrorMessagesConfig = field(
        default_factory=default_error_messages_config
    )


class ConfigError(ValueError):
    """Raised when config parsing or validation fails."""


def _load_default_toml_section(
    path: Path, section: str, label: str
) -> dict[str, object]:
    with path.open("rb") as handle:
        raw = tomllib.load(handle)
    if not isinstance(raw, dict):
        raise ConfigError(f"Default {label} config root must be a TOML table.")
    value = raw.get(section, {})
    if not isinstance(value, dict):
        raise ConfigError(
            f"Default {label} config section `{section}` must be a table."
        )
    return value


@lru_cache(maxsize=1)
def _load_default_paths_table() -> dict[str, object]:
    return _load_default_toml_section(DEFAULT_PATHS_CONFIG_PATH, "paths", "paths")


@lru_cache(maxsize=1)
def _load_default_input_table() -> dict[str, object]:
    return _load_default_toml_section(DEFAULT_INPUT_CONFIG_PATH, "input", "input")


@lru_cache(maxsize=1)
def _load_default_runtime_table() -> dict[str, object]:
    return _load_default_toml_section(DEFAULT_RUNTIME_CONFIG_PATH, "runtime", "runtime")


@lru_cache(maxsize=1)
def _load_default_controls_table() -> dict[str, object]:
    return _load_default_toml_section(
        DEFAULT_CONTROLS_CONFIG_PATH, "controls", "controls"
    )


@lru_cache(maxsize=1)
def _load_default_control_room_table() -> dict[str, object]:
    return _load_default_toml_section(
        DEFAULT_CONTROL_ROOM_CONFIG_PATH, "control_room", "control-room"
    )


@lru_cache(maxsize=1)
def _load_default_tts_table() -> dict[str, object]:
    return _load_default_toml_section(DEFAULT_TTS_CONFIG_PATH, "tts", "TTS")


@lru_cache(maxsize=1)
def _load_default_eddn_table() -> dict[str, object]:
    return _load_default_toml_section(DEFAULT_EDDN_CONFIG_PATH, "eddn", "EDDN")


@lru_cache(maxsize=1)
def _load_default_hub_table() -> dict[str, object]:
    return _load_default_toml_section(DEFAULT_HUB_CONFIG_PATH, "hub", "hub")


# libyaml parses the bundled message tables several times faster than the pure-Python loader.
_YAML_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


@lru_cache(maxsize=1)
def _load_default_timing_table() -> dict[str, object]:
    return _load_default_toml_section(DEFAULT_TIMING_CONFIG_PATH, "timing", "timing")


@lru_cache(maxsize=1)
def _load_default_error_messages_table() -> dict[str, object]:
    raw = _load_yaml_table(DEFAULT_ERROR_MESSAGES_CONFIG_PATH)
    if not isinstance(raw, dict):
        raise ConfigError("Default error-messages config root must be a YAML mapping.")
    value = raw.get("error_messages", {})
    if not isinstance(value, dict):
        raise ConfigError(
            "Default error-messages config section `error_messages` must be a mapping."
        )
    return value


@lru_cache(maxsize=1)
def _load_default_messages_table() -> dict[str, object]:
    raw = _load_yaml_table(DEFAULT_MESSAGES_CONFIG_PATH)
    if not isinstance(raw, dict):
        raise ConfigError("Default messages config root must be a YAML mapping.")
    value = raw.get("messages", {})
    if not isinstance(value, dict):
        raise ConfigError(
            "Default messages config section `messages` must be a mapping."
        )
    return value


def _load_yaml_table(path: Path) -> dict[str, object]:
    with path.open("r", encoding="utf-8") as handle:
        raw = yaml.load(handle, Loader=_YAML_LOADER)
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ConfigError(f"Default YAML config root must be a mapping: {path}")
    return raw


def _optional_path(value: object) -> Path | None:
    if not value:
        return None
    return Path(str(value)).expanduser()


def _piper_voice(raw: dict[str, object]) -> PiperVoiceConfig | None:
    if not raw:
        return None
    executable = _optional_path(raw.get("executable"))
    model = _optional_path(raw.get("model"))
    if executable is None or model is None:
        raise ConfigError(
            "Config section `tts.piper` needs both `executable` and `model`."
        )
    tuning = {
        key: _piper_tuning_value(raw.get(key), key=key) for key in PIPER_TUNING_KEYS
    }
    return PiperVoiceConfig(executable=executable, model=model, **tuning)


def _piper_tuning_value(value: object, *, key: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"Config value `tts.piper.{key}` must be a number.")
    number = float(value)
    if number < 0 or (key == "length_scale" and number == 0):
        raise ConfigError(
            f"Config value `tts.piper.{key}` must be {'above' if key == 'length_scale' else 'at least'} 0."
        )
    return number


def _require_table(raw: dict[str, object], key: str) -> dict[str, object]:
    value = raw.get(key, {})
    if not isinstance(value, dict):
        raise ConfigError(f"Config section `{key}` must be a table.")
    return value


TIME_MODEL_SOURCES = ("config", "fitted")
_TIME_MODEL_SETTINGS = ("source", "fit_days", "fit_ship")


def _recommend_settings(
    raw: dict[str, object], defaults: dict[str, object]
) -> RouteRecommendSettings:
    fallback = RouteRecommendSettings()
    unknown = sorted(set(raw) - set(fallback.__dataclass_fields__))
    if unknown:
        raise ConfigError(f"Unknown `eddn.recommend` keys: {', '.join(unknown)}.")
    values = {}
    for name in fallback.__dataclass_fields__:
        reader = (
            _boolean
            if name in ("enabled", "deliver_to_peers")
            else _integer
            if name == "list_cap"
            else _float
        )
        values[name] = reader(
            raw, name, reader(defaults, name, getattr(fallback, name))
        )
    for name in (
        "check_every_s",
        "max_route_ly",
        "min_gain",
        "min_gain_cr_h",
        "list_cap",
        "tts_gap_s",
    ):
        value = values[name]
        positive = name in ("check_every_s", "max_route_ly", "list_cap")
        if not math.isfinite(value) or value < 0 or (positive and value == 0):
            requirement = "positive" if positive else "zero or positive"
            raise ConfigError(
                f"Config value `eddn.recommend.{name}` must be {requirement}."
            )
    return RouteRecommendSettings(**values)


def _time_model(raw: dict[str, object], defaults: dict[str, object]) -> TimeModel:
    fallback = TimeModel()
    names = tuple(fallback.__dataclass_fields__)
    unknown = sorted(set(raw) - set(names) - set(_TIME_MODEL_SETTINGS))
    if unknown:
        raise ConfigError(f"Unknown `eddn.time_model` keys: {', '.join(unknown)}.")
    values = {
        name: _float(raw, name, _float(defaults, name, getattr(fallback, name)))
        for name in names
    }
    for name, value in values.items():
        if not math.isfinite(value) or value < 0:
            raise ConfigError(
                f"Config value `eddn.time_model.{name}` must be zero or positive."
            )
    return TimeModel(**values)


def _time_model_settings(
    raw: dict[str, object], defaults: dict[str, object]
) -> tuple[str, float, str | int]:
    source = _string(raw, "source", _string(defaults, "source", "config"))
    if source not in TIME_MODEL_SOURCES:
        raise ConfigError(
            f"Config value `eddn.time_model.source` must be one of {', '.join(TIME_MODEL_SOURCES)}."
        )
    fit_days = _float(raw, "fit_days", _float(defaults, "fit_days", 14.0))
    if not math.isfinite(fit_days) or fit_days <= 0:
        raise ConfigError("Config value `eddn.time_model.fit_days` must be positive.")
    try:
        fit_ship = parse_fit_ship(
            raw.get("fit_ship", defaults.get("fit_ship", FIT_CURRENT))
        )
    except ValueError as exc:
        raise ConfigError(f"Config value `eddn.time_model.fit_ship`: {exc}.") from None
    return source, fit_days, fit_ship


def _optional_table(raw: dict[str, object], key: str) -> dict[str, object]:
    value = raw.get(key, {})
    if not isinstance(value, dict):
        raise ConfigError(f"Config section `{key}` must be a table.")
    return value


def _merge_tables(
    defaults: dict[str, object], overrides: dict[str, object]
) -> dict[str, object]:
    merged = dict(defaults)
    for key, value in overrides.items():
        current = merged.get(key)
        if isinstance(current, dict) and isinstance(value, dict):
            merged[key] = _merge_tables(current, value)
            continue
        merged[key] = value
    return merged


def _default_app_config_table() -> dict[str, object]:
    return {
        "paths": _load_default_paths_table(),
        "runtime": _load_default_runtime_table(),
        "input": _load_default_input_table(),
        "controls": _load_default_controls_table(),
        "control_room": _load_default_control_room_table(),
        "timing": _load_default_timing_table(),
        "tts": _load_default_tts_table(),
        "eddn": _load_default_eddn_table(),
        "hub": _load_default_hub_table(),
    }


def _with_default_app_config(raw: dict[str, object]) -> dict[str, object]:
    return _merge_tables(_default_app_config_table(), raw)


def default_haul_routine_defaults() -> HaulRoutineDefaults:
    controls = _load_default_controls_table()
    controls_flat = _flatten_table(controls)
    controls_market = _optional_table(controls, "market")
    return HaulRoutineDefaults(
        market_buy_top_up_max_attempts=_integer(
            controls_flat, "market.buy_top_up_max_attempts", 3
        ),
        market_buy_hold_segments=_market_buy_hold_segments(
            controls_market, "buy_hold_segments"
        ),
        market_sell_quantity_restore_taps=_integer(
            controls_flat, "market.sell_quantity_restore_taps", 0
        ),
        market_sell_quantity_restore_tap_delay_seconds=_float(
            controls_flat,
            "market.sell_quantity_restore_tap_delay_seconds",
            0.0,
        ),
        dock_timeout_seconds=_float(controls_flat, "haul.dock_timeout_seconds", 0.0),
        undock_timeout_seconds=_float(controls_flat, "undock.timeout_seconds", 0.0),
        undock_no_track_timeout_seconds=_float(
            controls_flat, "undock.no_track_timeout_seconds", 0.0
        ),
        galaxy_map_settle_seconds=_float(
            controls_flat, "galaxy_map.settle_seconds", 0.0
        ),
        dock_supercruise_exit_settle_seconds=_float(
            controls_flat, "dock.supercruise_exit_settle_seconds", 0.0
        ),
        mass_lock_boost_delay_seconds=_float(
            controls_flat, "mass_lock.boost_delay_seconds", 0.0
        ),
        haul_post_sell_settle_seconds=_float(
            controls_flat, "haul.post_sell_settle_seconds", 0.0
        ),
        haul_two_way_auto_hyperspace_engage=_boolean(
            controls_flat,
            "haul.two_way.auto_hyperspace_engage",
            False,
        ),
        haul_two_way_open_nav_panel_after_hyperspace_arrival=_boolean(
            controls_flat,
            "haul.two_way.open_nav_panel_after_hyperspace_arrival",
            False,
        ),
        haul_two_way_nav_panel_open_delay_seconds=_float(
            controls_flat,
            "haul.two_way.nav_panel_open_delay_seconds",
            0.0,
        ),
        market_critical_level_multiplier=_float(
            controls_flat, "market.critical_level_multiplier", 0.0
        ),
    )


def _lookup_value(
    raw: dict[str, object], key: str, aliases: tuple[str, ...] = ()
) -> object | None:
    if key in raw:
        return raw[key]
    for alias in aliases:
        if alias in raw:
            return raw[alias]
    return None


def _flatten_table(raw: dict[str, object], *, prefix: str = "") -> dict[str, object]:
    flattened: dict[str, object] = {}
    for key, value in raw.items():
        dotted_key = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            flattened.update(_flatten_table(value, prefix=dotted_key))
            continue
        flattened[dotted_key] = value
    return flattened


def _string(
    raw: dict[str, object], key: str, default: str, *, aliases: tuple[str, ...] = ()
) -> str:
    value = _lookup_value(raw, key, aliases)
    if value is None:
        value = default
    if not isinstance(value, str):
        raise ConfigError(f"Config value `{key}` must be a string.")
    return value


def _integer(
    raw: dict[str, object], key: str, default: int, *, aliases: tuple[str, ...] = ()
) -> int:
    value = _lookup_value(raw, key, aliases)
    if value is None:
        value = default
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(f"Config value `{key}` must be an integer.")
    return value


def _float(
    raw: dict[str, object], key: str, default: float, *, aliases: tuple[str, ...] = ()
) -> float:
    value = _lookup_value(raw, key, aliases)
    if value is None:
        value = default
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"Config value `{key}` must be a number.")
    return float(value)


def _boolean(
    raw: dict[str, object], key: str, default: bool, *, aliases: tuple[str, ...] = ()
) -> bool:
    value = _lookup_value(raw, key, aliases)
    if value is None:
        value = default
    if not isinstance(value, bool):
        raise ConfigError(f"Config value `{key}` must be true or false.")
    return value


def _string_list(raw: dict[str, object], key: str) -> tuple[str, ...]:
    value = raw.get(key, [])
    if not isinstance(value, list):
        raise ConfigError(f"Config value `{key}` must be a list of strings.")
    result: list[str] = []
    for index, item in enumerate(value):
        if not isinstance(item, str):
            raise ConfigError(f"Config value `{key}[{index}]` must be a string.")
        result.append(item)
    return tuple(result)


def _string_dict(raw: dict[str, object], key: str) -> dict[str, str]:
    value = raw.get(key, {})
    if not isinstance(value, dict):
        raise ConfigError(f"Config section `{key}` must be a table.")
    result: dict[str, str] = {}
    for sub_key, sub_value in value.items():
        if not isinstance(sub_key, str) or not isinstance(sub_value, str):
            raise ConfigError(
                f"Config section `{key}` must contain only string values."
            )
        result[sub_key] = sub_value
    return result


def _message_template_dict(raw: dict[str, object], key: str) -> dict[str, str]:
    value = raw.get(key, {})
    if not isinstance(value, dict):
        raise ConfigError(f"Config section `{key}` must be a table.")
    result: dict[str, str] = {}
    for sub_key, sub_value in value.items():
        if not isinstance(sub_key, str):
            raise ConfigError(f"Config section `{key}` must contain only string keys.")
        if isinstance(sub_value, str):
            result[sub_key] = sub_value
            continue
        if not isinstance(sub_value, dict):
            raise ConfigError(
                f"Config section `{key}.{sub_key}` must be a string or a table with string fields."
            )
        for field_name, field_value in sub_value.items():
            if field_name not in {"message", "suggestion"} or not isinstance(
                field_value, str
            ):
                raise ConfigError(
                    f"Config section `{key}.{sub_key}` must contain only string `message`/`suggestion` fields."
                )
            result[f"{sub_key}_{field_name}"] = field_value
    return result


def _validate_path_shape(path: Path | None, *, key: str, should_be_dir: bool) -> None:
    if path is None or not path.exists():
        return
    if should_be_dir and not path.is_dir():
        raise ConfigError(f"Config path `{key}` must point to a directory: {path}")
    if not should_be_dir and not path.is_file():
        raise ConfigError(f"Config path `{key}` must point to a file: {path}")


def _market_buy_hold_segments(
    raw: dict[str, object], key: str
) -> tuple[MarketBuyHoldSegmentConfig, ...]:
    value = raw.get(key)
    if value is None:
        return (
            MarketBuyHoldSegmentConfig(start=0, function="flat", hold_seconds=3.0),
            MarketBuyHoldSegmentConfig(start=100, function="flat", hold_seconds=5.0),
            MarketBuyHoldSegmentConfig(
                start=301, function="log", base_seconds=-12.5627, multiplier=3.0756
            ),
        )
    if not isinstance(value, list):
        raise ConfigError(f"Config section `{key}` must be an array of tables.")

    segments: list[MarketBuyHoldSegmentConfig] = []
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            raise ConfigError(f"Config section `{key}[{index}]` must be a table.")
        start = _integer(item, "start", 0)
        function = _string(item, "function", "")
        segments.append(
            MarketBuyHoldSegmentConfig(
                start=start,
                function=function,
                hold_seconds=_float(item, "hold_seconds", 0.0),
                seconds_per_ton=_float(item, "seconds_per_ton", 0.01),
                base_seconds=_float(item, "base_seconds", 0.0),
                multiplier=_float(item, "multiplier", 1.0),
            )
        )
    return tuple(segments)


def _timing_channel(
    raw: dict[str, object],
    defaults: dict[str, object],
) -> TimingChannelConfig:
    return TimingChannelConfig(
        sigma=_float(raw, "sigma", _float(defaults, "sigma", 0.0)),
        min_factor=_float(raw, "min_factor", _float(defaults, "min_factor", 1.0)),
        max_factor=_float(raw, "max_factor", _float(defaults, "max_factor", 1.0)),
        min_seconds=_float(raw, "min_seconds", _float(defaults, "min_seconds", 0.0)),
    )


def with_hub_role(config: AppConfig, role: str, default_token: str) -> AppConfig:
    """The config as `control_room.py hub` / `peer` run it: that role whatever `[hub] role` says, and
    `default_token` (the web access token) on the link when `[hub] token` is empty."""
    return validate_config(
        replace(
            config,
            hub=replace(config.hub, role=role, token=config.hub.token or default_token),
        )
    )


def validate_config(config: AppConfig) -> AppConfig:
    if (
        not math.isfinite(config.eddn.snapshot_refresh_hours)
        or config.eddn.snapshot_refresh_hours <= 0
    ):
        raise ConfigError(
            "Config value `eddn.snapshot_refresh_hours` must be positive and finite."
        )
    if not config.eddn.relay.strip():
        raise ConfigError("Config value `eddn.relay` cannot be empty.")
    if not math.isfinite(config.eddn.max_age_days) or config.eddn.max_age_days <= 0:
        raise ConfigError(
            "Config value `eddn.max_age_days` must be positive and finite."
        )
    if not math.isfinite(config.eddn.status_every_s) or config.eddn.status_every_s < 0:
        raise ConfigError(
            "Config value `eddn.status_every_s` must be zero or positive."
        )
    if config.hub.role not in VALID_HUB_ROLES:
        supported = ", ".join(sorted(VALID_HUB_ROLES))
        raise ConfigError(f"Config value `hub.role` must be one of: {supported}.")
    if config.hub.url and config.hub.role != "peer":
        raise ConfigError(
            'Config value `hub.url` is only used with `hub.role = "peer"`.'
        )
    if config.hub.url and not config.hub.url.startswith(("http://", "https://")):
        raise ConfigError("Config value `hub.url` must start with http:// or https://.")
    if config.hub.role != "standalone" and not config.hub.token:
        raise ConfigError(
            "Config value `hub.token` is required on a hub and on a peer."
        )
    for key, value in (
        ("timeout_s", config.hub.timeout_s),
        ("search_timeout_s", config.hub.search_timeout_s),
        ("heartbeat_s", config.hub.heartbeat_s),
    ):
        if not math.isfinite(value) or value <= 0:
            raise ConfigError(f"Config value `hub.{key}` must be positive and finite.")
    if not config.controls.start_hotkey.strip():
        raise ConfigError("Config value `controls.start_hotkey` cannot be empty.")
    if not config.controls.stop_hotkey.strip():
        raise ConfigError("Config value `controls.stop_hotkey` cannot be empty.")
    if config.controls.minimum_action_hold_seconds <= 0:
        raise ConfigError(
            "Config value `controls.minimum_action_hold_seconds` must be greater than 0."
        )
    if config.controls.continuous_action_hold_seconds <= 0:
        raise ConfigError(
            "Config value `controls.continuous_action_hold_seconds` must be greater than 0."
        )
    if (
        config.controls.continuous_action_hold_seconds
        < config.controls.minimum_action_hold_seconds
    ):
        raise ConfigError(
            "Config value `controls.continuous_action_hold_seconds` must be greater than or equal to "
            "`controls.minimum_action_hold_seconds`."
        )
    if config.controls.step_delay_seconds < 0:
        raise ConfigError(
            "Config value `controls.step_delay_seconds` must be non-negative."
        )
    if config.controls.galaxy_map_settle_seconds < 0:
        raise ConfigError(
            "Config value `controls.galaxy_map_settle_seconds` must be non-negative."
        )
    if config.controls.dock_supercruise_exit_settle_seconds < 0:
        raise ConfigError(
            "Config value `controls.dock_supercruise_exit_settle_seconds` must be non-negative."
        )
    if config.controls.haul_dock_timeout_seconds < 0:
        raise ConfigError(
            "Config value `controls.haul_dock_timeout_seconds` must be non-negative."
        )
    if config.controls.undock_launch_retry_attempts < 0:
        raise ConfigError(
            "Config value `controls.undock.launch_retry_attempts` must be non-negative."
        )
    if config.controls.undock_timeout_seconds < 0:
        raise ConfigError(
            "Config value `controls.undock_timeout_seconds` must be non-negative."
        )
    if config.controls.undock_no_track_timeout_seconds < 0:
        raise ConfigError(
            "Config value `controls.undock_no_track_timeout_seconds` must be non-negative."
        )
    if (
        not math.isfinite(config.controls.hardpoints_retract_timeout_seconds)
        or config.controls.hardpoints_retract_timeout_seconds <= 0
    ):
        raise ConfigError(
            "Config value `controls.hardpoints.retract_timeout_seconds` must be positive and finite."
        )
    if config.controls.mass_lock_boost_delay_seconds < 0:
        raise ConfigError(
            "Config value `controls.mass_lock_boost_delay_seconds` must be non-negative."
        )
    if config.controls.market_nav_delay_seconds < 0:
        raise ConfigError(
            "Config value `controls.market_nav_delay_seconds` must be non-negative."
        )
    if config.controls.market_trade_max_attempts < 1:
        raise ConfigError(
            "Config value `controls.market_trade_max_attempts` must be at least 1."
        )
    if config.controls.market_buy_top_up_max_attempts < 0:
        raise ConfigError(
            "Config value `controls.market_buy_top_up_max_attempts` must be non-negative."
        )
    if config.controls.market_buy_max_hold_seconds <= 0:
        raise ConfigError(
            "Config value `controls.market_buy_max_hold_seconds` must be greater than 0."
        )
    if (
        config.input.wine_helper.max_hold_s
        <= config.controls.market_buy_max_hold_seconds
    ):
        # The helper watchdog would otherwise cut long market buy holds short.
        raise ConfigError(
            "Config value `input.wine_helper.max_hold_s` must be greater than `controls.market.buy_max_hold_seconds`."
        )
    if not config.controls.market_buy_hold_segments:
        raise ConfigError(
            "Config section `controls.market.buy_hold_segments` must contain at least one segment."
        )
    if config.controls.market_buy_hold_segments[0].start != 0:
        raise ConfigError(
            "Config section `controls.market.buy_hold_segments` must start at 0 tons."
        )
    last_start = -1
    for index, segment in enumerate(config.controls.market_buy_hold_segments):
        if segment.start < 0:
            raise ConfigError(
                f"Config value `controls.market.buy_hold_segments[{index}].start` must be non-negative."
            )
        if segment.start <= last_start:
            raise ConfigError(
                "Config section `controls.market.buy_hold_segments` must be in strictly increasing `start` order."
            )
        last_start = segment.start
        if segment.function not in VALID_MARKET_BUY_HOLD_SEGMENT_FUNCTIONS:
            supported = ", ".join(sorted(VALID_MARKET_BUY_HOLD_SEGMENT_FUNCTIONS))
            raise ConfigError(
                f"Config value `controls.market.buy_hold_segments[{index}].function` must be one of: {supported}."
            )
        if segment.function == "flat" and segment.hold_seconds < 0:
            raise ConfigError(
                f"Config value `controls.market.buy_hold_segments[{index}].hold_seconds` must be non-negative."
            )
        if segment.function == "linear" and segment.seconds_per_ton <= 0:
            raise ConfigError(
                f"Config value `controls.market.buy_hold_segments[{index}].seconds_per_ton` must be greater than 0."
            )
        if segment.function == "log" and segment.multiplier <= 0:
            raise ConfigError(
                f"Config value `controls.market.buy_hold_segments[{index}].multiplier` must be greater than 0."
            )
    if config.controls.market_sell_quantity_restore_taps < 1:
        raise ConfigError(
            "Config value `controls.market_sell_quantity_restore_taps` must be at least 1."
        )
    if config.controls.market_sell_quantity_restore_tap_delay_seconds < 0:
        raise ConfigError(
            "Config value `controls.market_sell_quantity_restore_tap_delay_seconds` must be non-negative."
        )
    if config.controls.market_critical_level_multiplier <= 0:
        raise ConfigError(
            "Config value `controls.market_critical_level_multiplier` must be greater than 0."
        )
    if config.controls.haul_post_sell_settle_seconds < 0:
        raise ConfigError(
            "Config value `controls.haul_post_sell_settle_seconds` must be non-negative."
        )
    if config.controls.haul_two_way_nav_panel_open_delay_seconds < 0:
        raise ConfigError(
            "Config value `controls.haul_two_way_nav_panel_open_delay_seconds` must be non-negative."
        )
    if config.runtime.platform.lower() not in VALID_PLATFORMS:
        supported = ", ".join(sorted(VALID_PLATFORMS))
        raise ConfigError(
            f"Config value `runtime.platform` must be one of: {supported}."
        )
    if config.timing.distribution not in VALID_TIMING_DISTRIBUTIONS:
        supported = ", ".join(sorted(VALID_TIMING_DISTRIBUTIONS))
        raise ConfigError(
            f"Config value `timing.distribution` must be one of: {supported}."
        )
    for name, channel in (
        ("delay", config.timing.delay),
        ("hold", config.timing.hold),
        ("typing", config.timing.typing),
    ):
        if channel.sigma < 0:
            raise ConfigError(
                f"Config value `timing.{name}.sigma` must be non-negative."
            )
        if channel.min_factor <= 0:
            raise ConfigError(
                f"Config value `timing.{name}.min_factor` must be greater than 0."
            )
        if channel.max_factor < channel.min_factor:
            raise ConfigError(
                f"Config value `timing.{name}.max_factor` must be greater than or equal to `timing.{name}.min_factor`."
            )
        if channel.min_seconds < 0:
            raise ConfigError(
                f"Config value `timing.{name}.min_seconds` must be non-negative."
            )
    if config.control_room.history_limit <= 0:
        raise ConfigError(
            "Config value `control_room.history_limit` must be greater than 0."
        )
    if config.control_room.activity_log_max_lines <= 0:
        raise ConfigError(
            "Config value `control_room.activity_log_max_lines` must be greater than 0."
        )
    if config.control_room.command_delay_seconds < 0:
        raise ConfigError(
            "Config value `control_room.command_delay_seconds` must be non-negative."
        )
    if config.control_room.status_refresh_seconds < 0:
        raise ConfigError(
            "Config value `control_room.status_refresh_seconds` must be non-negative."
        )
    if config.control_room.route_compare_navroute_wait_seconds < 0:
        raise ConfigError(
            "Config value `control_room.route_compare_navroute_wait_seconds` must be non-negative."
        )
    if config.control_room.route_compare_compare_retry_attempts < 1:
        raise ConfigError(
            "Config value `control_room.route_compare_compare_retry_attempts` must be at least 1."
        )
    if config.control_room.recent_markets_limit < 1:
        raise ConfigError(
            "Config value `control_room.recent_markets_limit` must be at least 1."
        )
    if config.tts.title_mode not in VALID_TTS_TITLE_MODES:
        supported = ", ".join(sorted(VALID_TTS_TITLE_MODES))
        raise ConfigError(f"Config value `tts.title_mode` must be one of: {supported}.")
    if config.tts.title_mode == "custom" and not config.tts.title.strip():
        raise ConfigError(
            "Config value `tts.title` cannot be empty when `tts.title_mode` is `custom`."
        )
    if config.tts.piper is not None:
        for key, path in (
            ("executable", config.tts.piper.executable),
            ("model", config.tts.piper.model),
        ):
            if not path.is_file():
                raise ConfigError(
                    f"Config path `tts.piper.{key}` must point to an existing file: {path}"
                )

    _validate_path_shape(
        config.paths.journal_dir, key="paths.journal_dir", should_be_dir=True
    )
    _validate_path_shape(
        config.paths.bindings_file, key="paths.bindings_file", should_be_dir=False
    )

    return config


def save_home_system(path: Path | str, system_name: str) -> Path:
    config_path = Path(path)
    home_system = system_name.strip()
    if not home_system:
        raise ConfigError("Home system cannot be empty.")

    if not config_path.exists():
        config_path.write_text(_minimal_config_text(home_system), encoding="utf-8")
        return config_path

    existing = config_path.read_text(encoding="utf-8")
    updated = _upsert_toml_string(
        existing, section="control_room", key="home_system", value=home_system
    )
    config_path.write_text(updated, encoding="utf-8")
    return config_path


def save_piper_voice(path: Path | str, voice: PiperVoiceConfig) -> Path:
    """Write the voice model and tuning into `[tts.piper]`; unset tuning keys are left as they are."""
    config_path = Path(path)
    content = config_path.read_text(encoding="utf-8") if config_path.exists() else ""
    content = _upsert_toml_string(
        content, section="tts.piper", key="executable", value=str(voice.executable)
    )
    content = _upsert_toml_string(
        content, section="tts.piper", key="model", value=str(voice.model)
    )
    for key in PIPER_TUNING_KEYS:
        value = getattr(voice, key)
        if value is not None:
            content = _upsert_toml_line(
                content, section="tts.piper", key=key, rendered_value=repr(float(value))
            )
    config_path.write_text(content, encoding="utf-8")
    return config_path


def save_eddn_enabled(path: Path) -> None:
    """Persist runtime listener activation without replacing other settings."""
    content = path.read_text(encoding="utf-8") if path.exists() else ""
    content = _upsert_toml_line(
        content, section="eddn", key="enabled", rendered_value="true"
    )
    path.write_text(content, encoding="utf-8")


def save_time_model(
    path: Path | str, model: TimeModel, source: str, fit_ship: str | int
) -> Path:
    """Write the configured trip time values, which set is used and which fit into `[eddn.time_model]`."""
    if source not in TIME_MODEL_SOURCES:
        raise ConfigError(
            f"Time model source must be one of {', '.join(TIME_MODEL_SOURCES)}."
        )
    config_path = Path(path)
    content = config_path.read_text(encoding="utf-8") if config_path.exists() else ""
    content = _upsert_toml_string(
        content, section="eddn.time_model", key="source", value=source
    )
    fit_ship = parse_fit_ship(fit_ship)
    content = _upsert_toml_line(
        content,
        section="eddn.time_model",
        key="fit_ship",
        rendered_value=str(fit_ship)
        if isinstance(fit_ship, int)
        else _toml_basic_string(fit_ship),
    )
    for name in model.__dataclass_fields__:
        value = float(getattr(model, name))
        if not math.isfinite(value) or value < 0:
            raise ConfigError(
                f"Config value `eddn.time_model.{name}` must be zero or positive."
            )
        content = _upsert_toml_line(
            content, section="eddn.time_model", key=name, rendered_value=repr(value)
        )
    config_path.write_text(content, encoding="utf-8")
    return config_path


def _minimal_config_text(home_system: str) -> str:
    return "\n".join(
        (
            "[paths]",
            "",
            "[controls]",
            "",
            "[runtime]",
            "",
            "[control_room]",
            f"home_system = {_toml_basic_string(home_system)}",
            "",
        )
    )


def _upsert_toml_string(content: str, *, section: str, key: str, value: str) -> str:
    return _upsert_toml_line(
        content, section=section, key=key, rendered_value=_toml_basic_string(value)
    )


def _upsert_toml_line(
    content: str, *, section: str, key: str, rendered_value: str
) -> str:
    lines = content.splitlines(keepends=True)
    section_header = f"[{section}]"
    key_prefix = f"{key} = "
    section_start: int | None = None
    section_end = len(lines)

    for index, line in enumerate(lines):
        stripped = line.strip()
        if not (stripped.startswith("[") and stripped.endswith("]")):
            continue
        if stripped == section_header:
            section_start = index
            continue
        if section_start is not None:
            section_end = index
            break

    rendered = f"{key_prefix}{rendered_value}\n"

    if section_start is None:
        suffix = "" if not content or content.endswith("\n") else "\n"
        spacer = "\n" if content.strip() else ""
        return f"{content}{suffix}{spacer}[{section}]\n{rendered}"

    for index in range(section_start + 1, section_end):
        if lines[index].lstrip().startswith(f"{key} ="):
            lines[index] = rendered
            return "".join(lines)

    insert_at = section_end
    while insert_at > section_start + 1 and not lines[insert_at - 1].strip():
        insert_at -= 1
    lines.insert(insert_at, rendered)
    return "".join(lines)


def _toml_basic_string(value: str) -> str:
    return json.dumps(value)


def load_config(path: Path | str = DEFAULT_CONFIG_PATH) -> AppConfig:
    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    with config_path.open("rb") as handle:
        raw = tomllib.load(handle)

    if not isinstance(raw, dict):
        raise ConfigError("Config root must be a TOML table.")

    raw = _with_default_app_config(raw)

    paths = _require_table(raw, "paths")
    controls = _require_table(raw, "controls")
    controls_market = _optional_table(controls, "market")
    controls_flat = _flatten_table(controls)
    runtime = _require_table(raw, "runtime")
    control_room = _optional_table(raw, "control_room")
    tts = _optional_table(raw, "tts")
    messages = _optional_table(raw, "messages")
    error_messages = _optional_table(raw, "error_messages")
    timing = _optional_table(raw, "timing")
    timing_delay = _optional_table(timing, "delay")
    timing_hold = _optional_table(timing, "hold")
    timing_typing = _optional_table(timing, "typing")
    default_controls = _load_default_controls_table()
    default_controls_flat = _flatten_table(default_controls)
    default_runtime = _load_default_runtime_table()
    default_tts = _load_default_tts_table()
    default_control_room = _load_default_control_room_table()
    eddn = _optional_table(raw, "eddn")
    default_eddn = _load_default_eddn_table()
    time_model_settings = _time_model_settings(
        _optional_table(eddn, "time_model"), _optional_table(default_eddn, "time_model")
    )
    hub = _optional_table(raw, "hub")
    default_hub = _load_default_hub_table()
    default_timing = _load_default_timing_table()
    default_timing_delay = _optional_table(default_timing, "delay")
    default_timing_hold = _optional_table(default_timing, "hold")
    default_timing_typing = _optional_table(default_timing, "typing")
    default_messages = _load_default_messages_table()
    default_error_messages = _load_default_error_messages_table()

    config = AppConfig(
        input=_input_config(raw),
        paths=PathsConfig(
            journal_dir=_optional_path(paths.get("journal_dir")),
            bindings_file=_optional_path(paths.get("bindings_file")),
        ),
        controls=ControlsConfig(
            start_hotkey=_string(
                controls_flat,
                "start_hotkey",
                _string(default_controls_flat, "start_hotkey", ""),
            ),
            stop_hotkey=_string(
                controls_flat,
                "stop_hotkey",
                _string(default_controls_flat, "stop_hotkey", ""),
            ),
            scanner_mode=_string(
                controls_flat,
                "scanner_mode",
                _string(default_controls_flat, "scanner_mode", ""),
            ),
            minimum_action_hold_seconds=_float(
                controls_flat,
                "minimum_action_hold_seconds",
                _float(default_controls_flat, "minimum_action_hold_seconds", 0.0),
                aliases=("hold.minimum_action_seconds",),
            ),
            continuous_action_hold_seconds=_float(
                controls_flat,
                "continuous_action_hold_seconds",
                _float(default_controls_flat, "continuous_action_hold_seconds", 0.0),
                aliases=("hold.continuous_action_seconds",),
            ),
            step_delay_seconds=_float(
                controls_flat,
                "step_delay_seconds",
                _float(default_controls_flat, "step_delay_seconds", 0.0),
                aliases=("sequence.step_delay_seconds",),
            ),
            galaxy_map_settle_seconds=_float(
                controls_flat,
                "galaxy_map_settle_seconds",
                _float(default_controls_flat, "galaxy_map_settle_seconds", 0.0),
                aliases=("galaxy_map.settle_seconds",),
            ),
            dock_supercruise_exit_settle_seconds=_float(
                controls_flat,
                "dock_supercruise_exit_settle_seconds",
                _float(
                    default_controls_flat, "dock_supercruise_exit_settle_seconds", 0.0
                ),
                aliases=("dock.supercruise_exit_settle_seconds",),
            ),
            haul_dock_timeout_seconds=_float(
                controls_flat,
                "haul_dock_timeout_seconds",
                _float(default_controls_flat, "haul_dock_timeout_seconds", 0.0),
                aliases=("haul.dock_timeout_seconds",),
            ),
            undock_launch_retry_attempts=_integer(
                controls_flat,
                "undock_launch_retry_attempts",
                _integer(default_controls_flat, "undock.launch_retry_attempts", 3),
                aliases=("undock.launch_retry_attempts",),
            ),
            undock_timeout_seconds=_float(
                controls_flat,
                "undock_timeout_seconds",
                _float(default_controls_flat, "undock_timeout_seconds", 0.0),
                aliases=("undock.timeout_seconds",),
            ),
            undock_no_track_timeout_seconds=_float(
                controls_flat,
                "undock_no_track_timeout_seconds",
                _float(default_controls_flat, "undock_no_track_timeout_seconds", 0.0),
                aliases=("undock.no_track_timeout_seconds",),
            ),
            mass_lock_boost_delay_seconds=_float(
                controls_flat,
                "mass_lock_boost_delay_seconds",
                _float(default_controls_flat, "mass_lock_boost_delay_seconds", 0.0),
                aliases=("mass_lock.boost_delay_seconds",),
            ),
            hardpoints_retract_timeout_seconds=_float(
                controls_flat,
                "hardpoints_retract_timeout_seconds",
                _float(
                    default_controls_flat, "hardpoints.retract_timeout_seconds", 5.0
                ),
                aliases=("hardpoints.retract_timeout_seconds",),
            ),
            market_nav_delay_seconds=_float(
                controls_flat,
                "market_nav_delay_seconds",
                _float(default_controls_flat, "market_nav_delay_seconds", 0.0),
                aliases=("market.nav_delay_seconds",),
            ),
            market_trade_max_attempts=_integer(
                controls_flat,
                "market_trade_max_attempts",
                _integer(default_controls_flat, "market_trade_max_attempts", 0),
                aliases=("market.trade_max_attempts",),
            ),
            market_buy_top_up_max_attempts=_integer(
                controls_flat,
                "market_buy_top_up_max_attempts",
                _integer(default_controls_flat, "market.buy_top_up_max_attempts", 3),
                aliases=("market.buy_top_up_max_attempts",),
            ),
            market_buy_max_hold_seconds=_float(
                controls_flat,
                "market_buy_max_hold_seconds",
                _float(default_controls_flat, "market_buy_max_hold_seconds", 0.0),
                aliases=("market.buy_max_hold_seconds",),
            ),
            market_buy_hold_segments=_market_buy_hold_segments(
                controls_market, "buy_hold_segments"
            ),
            market_sell_quantity_restore_taps=_integer(
                controls_flat,
                "market_sell_quantity_restore_taps",
                _integer(default_controls_flat, "market_sell_quantity_restore_taps", 0),
                aliases=("market.sell_quantity_restore_taps",),
            ),
            market_sell_quantity_restore_tap_delay_seconds=_float(
                controls_flat,
                "market_sell_quantity_restore_tap_delay_seconds",
                _float(
                    default_controls_flat,
                    "market_sell_quantity_restore_tap_delay_seconds",
                    0.0,
                ),
                aliases=("market.sell_quantity_restore_tap_delay_seconds",),
            ),
            market_critical_level_multiplier=_float(
                controls_flat,
                "market_critical_level_multiplier",
                _float(default_controls_flat, "market_critical_level_multiplier", 0.0),
                aliases=("market.critical_level_multiplier",),
            ),
            haul_post_sell_settle_seconds=_float(
                controls_flat,
                "haul_post_sell_settle_seconds",
                _float(default_controls_flat, "haul_post_sell_settle_seconds", 0.0),
                aliases=("haul.post_sell_settle_seconds",),
            ),
            haul_two_way_auto_hyperspace_engage=_boolean(
                controls_flat,
                "haul_two_way_auto_hyperspace_engage",
                _boolean(
                    default_controls_flat, "haul_two_way_auto_hyperspace_engage", False
                ),
                aliases=("haul.two_way.auto_hyperspace_engage",),
            ),
            haul_two_way_open_nav_panel_after_hyperspace_arrival=_boolean(
                controls_flat,
                "haul_two_way_open_nav_panel_after_hyperspace_arrival",
                _boolean(
                    default_controls_flat,
                    "haul_two_way_open_nav_panel_after_hyperspace_arrival",
                    False,
                ),
                aliases=("haul.two_way.open_nav_panel_after_hyperspace_arrival",),
            ),
            haul_two_way_nav_panel_open_delay_seconds=_float(
                controls_flat,
                "haul_two_way_nav_panel_open_delay_seconds",
                _float(
                    default_controls_flat,
                    "haul_two_way_nav_panel_open_delay_seconds",
                    0.0,
                ),
                aliases=("haul.two_way.nav_panel_open_delay_seconds",),
            ),
        ),
        runtime=RuntimeConfig(
            platform=_string(runtime, "platform", default_runtime_platform()),
            debug=_boolean(runtime, "debug", _boolean(default_runtime, "debug", True)),
        ),
        timing=TimingConfig(
            enabled=_boolean(
                timing, "enabled", _boolean(default_timing, "enabled", True)
            ),
            distribution=_string(
                timing,
                "distribution",
                _string(default_timing, "distribution", "log_normal"),
            ),
            delay=_timing_channel(timing_delay, default_timing_delay),
            hold=_timing_channel(timing_hold, default_timing_hold),
            typing=_timing_channel(timing_typing, default_timing_typing),
        ),
        control_room=ControlRoomConfig(
            haul_runs_file=Path(
                _string(
                    control_room,
                    "haul_runs_file",
                    _string(default_control_room, "haul_runs_file", ""),
                )
            ).expanduser(),
            state_file=Path(
                _string(
                    control_room,
                    "state_file",
                    _string(default_control_room, "state_file", ""),
                )
            ).expanduser(),
            recent_markets_file=Path(
                _string(
                    control_room,
                    "recent_markets_file",
                    _string(default_control_room, "recent_markets_file", ""),
                )
            ).expanduser(),
            history_limit=_integer(
                control_room,
                "history_limit",
                _integer(default_control_room, "history_limit", 0),
            ),
            activity_log_max_lines=_integer(
                control_room,
                "activity_log_max_lines",
                _integer(default_control_room, "activity_log_max_lines", 0),
            ),
            command_delay_seconds=_float(
                control_room,
                "command_delay_seconds",
                _float(default_control_room, "command_delay_seconds", 0.0),
            ),
            status_refresh_seconds=_float(
                control_room,
                "status_refresh_seconds",
                _float(default_control_room, "status_refresh_seconds", 0.0),
            ),
            check_for_updates=_boolean(
                control_room,
                "check_for_updates",
                _boolean(default_control_room, "check_for_updates", True),
            ),
            home_system=_string(
                control_room,
                "home_system",
                _string(default_control_room, "home_system", ""),
            ),
            clear_session_on_launch=_boolean(
                control_room,
                "clear_session_on_launch",
                _boolean(default_control_room, "clear_session_on_launch", False),
            ),
            route_compare_navroute_wait_seconds=_float(
                control_room,
                "route_compare_navroute_wait_seconds",
                _float(
                    default_control_room, "route_compare_navroute_wait_seconds", 6.0
                ),
            ),
            route_compare_compare_retry_attempts=_integer(
                control_room,
                "route_compare_compare_retry_attempts",
                _integer(
                    default_control_room, "route_compare_compare_retry_attempts", 3
                ),
            ),
            recent_markets_limit=_integer(
                control_room,
                "recent_markets_limit",
                _integer(default_control_room, "recent_markets_limit", 20),
            ),
            lan_also_localhost=_boolean(
                control_room,
                "lan_also_localhost",
                _boolean(default_control_room, "lan_also_localhost", True),
            ),
            lan_all_interfaces=_boolean(
                control_room,
                "lan_all_interfaces",
                _boolean(default_control_room, "lan_all_interfaces", True),
            ),
            log_file=_optional_path(
                _string(
                    control_room,
                    "log_file",
                    _string(default_control_room, "log_file", ""),
                )
            ),
            access_log_file=_optional_path(
                _string(
                    control_room,
                    "access_log_file",
                    _string(default_control_room, "access_log_file", ""),
                )
            ),
        ),
        tts=TTSConfig(
            enabled=_boolean(tts, "enabled", _boolean(default_tts, "enabled", True)),
            title_mode=_string(
                tts, "title_mode", _string(default_tts, "title_mode", "commander_name")
            ),
            title=_string(tts, "title", _string(default_tts, "title", "commander")),
            disabled_messages=(
                _string_list(tts, "disabled_messages")
                if "disabled_messages" in tts
                else _string_list(default_tts, "disabled_messages")
            ),
            phrases={
                **_string_dict(default_tts, "phrases"),
                **_string_dict(tts, "phrases"),
            },
            piper=_piper_voice(_optional_table(tts, "piper")),
        ),
        eddn=EddnConfig(
            enabled=_boolean(eddn, "enabled", _boolean(default_eddn, "enabled", True)),
            relay=_string(eddn, "relay", _string(default_eddn, "relay", "")),
            database_file=Path(
                _string(
                    eddn, "database_file", _string(default_eddn, "database_file", "")
                )
            ).expanduser(),
            snapshot_url=_string(
                eddn, "snapshot_url", _string(default_eddn, "snapshot_url", "")
            ),
            snapshot_refresh_hours=_float(
                eddn,
                "snapshot_refresh_hours",
                _float(default_eddn, "snapshot_refresh_hours", 3.0),
            ),
            max_age_days=_float(
                eddn, "max_age_days", _float(default_eddn, "max_age_days", 7.0)
            ),
            status_every_s=_float(
                eddn, "status_every_s", _float(default_eddn, "status_every_s", 30.0)
            ),
            time_model=_time_model(
                _optional_table(eddn, "time_model"),
                _optional_table(default_eddn, "time_model"),
            ),
            time_model_source=time_model_settings[0],
            time_model_fit_days=time_model_settings[1],
            time_model_fit_ship=time_model_settings[2],
            recommend=_recommend_settings(
                _optional_table(eddn, "recommend"),
                _optional_table(default_eddn, "recommend"),
            ),
            recommend_night_file=Path(
                _string(
                    eddn,
                    "recommend_night_file",
                    _string(
                        default_eddn,
                        "recommend_night_file",
                        ".control_room_recommend_night.json",
                    ),
                )
            ).expanduser(),
        ),
        hub=HubConfig(
            role=_string(hub, "role", _string(default_hub, "role", "standalone"))
            .strip()
            .lower(),
            url=_string(hub, "url", _string(default_hub, "url", ""))
            .strip()
            .rstrip("/"),
            token=_string(hub, "token", _string(default_hub, "token", "")),
            name=_string(hub, "name", _string(default_hub, "name", "")).strip(),
            outbox_file=Path(
                _string(
                    hub,
                    "outbox_file",
                    _string(
                        default_hub, "outbox_file", ".control_room_hub_outbox.sqlite3"
                    ),
                )
            ),
            runs_file=Path(
                _string(
                    hub,
                    "runs_file",
                    _string(default_hub, "runs_file", ".control_room_hub_runs.jsonl"),
                )
            ),
            voice_file=Path(
                _string(
                    hub,
                    "voice_file",
                    _string(default_hub, "voice_file", ".control_room_hub_voice.json"),
                )
            ),
            journal_events_file=Path(
                _string(
                    hub,
                    "journal_events_file",
                    _string(
                        default_hub,
                        "journal_events_file",
                        ".control_room_journal.sqlite3",
                    ),
                )
            ),
            journal_sync_file=Path(
                _string(
                    hub,
                    "journal_sync_file",
                    _string(
                        default_hub,
                        "journal_sync_file",
                        ".control_room_journal_sync.json",
                    ),
                )
            ),
            timeout_s=_float(hub, "timeout_s", _float(default_hub, "timeout_s", 10.0)),
            search_timeout_s=_float(
                hub, "search_timeout_s", _float(default_hub, "search_timeout_s", 180.0)
            ),
            heartbeat_s=_float(
                hub, "heartbeat_s", _float(default_hub, "heartbeat_s", 30.0)
            ),
        ),
        messages=MessagesConfig(
            templates={
                **_string_dict(default_messages, "templates"),
                **_string_dict(messages, "templates"),
            },
        ),
        error_messages=ErrorMessagesConfig(
            templates={
                **_message_template_dict(default_error_messages, "templates"),
                **_message_template_dict(error_messages, "templates"),
            },
        ),
    )
    return validate_config(config)

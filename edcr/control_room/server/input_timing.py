"""The Config page's node-owned key timing settings, persisted without changing running input."""

from __future__ import annotations

from pathlib import Path
import tomllib

from edcr.config import _load_default_controls_table, _upsert_toml_line


FIELDS = (
    ("undock.launch_retry_attempts", "Launch retries after first press (0 disables)"),
    ("hold.minimum_action_seconds", "Key press duration"),
    ("hold.continuous_action_seconds", "Continuous action hold"),
    ("sequence.step_delay_seconds", "Wait between sequence steps"),
    ("market.nav_delay_seconds", "Wait between market keys"),
    (
        "market.sell_quantity_restore_tap_delay_seconds",
        "Wait between sell restore taps",
    ),
)
RETRY_FIELD = "undock.launch_retry_attempts"
MIN_SECONDS = 0.001
MAX_SECONDS = 10.0


def timing_values(content: str) -> dict[str, float | int]:
    controls = tomllib.loads(content).get("controls", {})
    defaults = _load_default_controls_table()
    return {
        name: controls.get(section, {}).get(key, defaults[section][key])
        for name, _ in FIELDS
        for section, key in [name.split(".")]
    }


def timing_payload(path: Path) -> dict:
    content = path.read_text(encoding="utf-8") if path.exists() else ""
    return {
        "configured": timing_values(content),
        "fields": [
            {"name": name, "label": label, "integer": name == RETRY_FIELD}
            for name, label in FIELDS
        ],
        "min_seconds": MIN_SECONDS,
        "max_seconds": MAX_SECONDS,
        "restart_required": True,
    }


def save_input_timing(path: Path, body: object) -> dict:
    if not isinstance(body, dict) or not body or body.keys() - dict(FIELDS).keys():
        raise ValueError("Supply one or more known input timing fields")
    values = {}
    for name, value in body.items():
        if name == RETRY_FIELD:
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(
                    f"{name} must be an integer greater than or equal to 0 (0 disables retries)"
                )
            values[name] = value
            continue
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not MIN_SECONDS <= value <= MAX_SECONDS
        ):
            raise ValueError(
                f"{name} must be between {MIN_SECONDS} and {MAX_SECONDS} seconds"
            )
        values[name] = float(value)
    content = path.read_text(encoding="utf-8") if path.exists() else ""
    timing_values(content)  # Never overwrite an invalid file.
    for name, value in values.items():
        section, key = name.rsplit(".", 1)
        content = _upsert_toml_line(
            content, section=f"controls.{section}", key=key, rendered_value=repr(value)
        )
    # Nonstandard inline/dotted TOML may not be editable by the shared line updater: reject before writing.
    saved = timing_values(content)
    if any(saved[name] != value for name, value in values.items()):
        raise ValueError(
            "Cannot update this TOML layout; use [controls.hold], [controls.sequence] [controls.market] and [controls.undock] tables"
        )
    path.write_text(content, encoding="utf-8")
    return timing_payload(path)

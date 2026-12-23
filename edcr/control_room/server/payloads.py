"""Read values from Control Room JSON payloads."""

from typing import Any


def coords(value: object) -> tuple[float, float, float] | None:
    """Coordinates from JSON, where tuples arrive as lists."""
    if isinstance(value, (list, tuple)) and len(value) == 3:
        return (float(value[0]), float(value[1]), float(value[2]))
    return None


def payload_string(payload: dict[str, Any], key: str) -> str:
    value = payload.get(key)
    if value is None:
        return ""
    return str(value).strip()

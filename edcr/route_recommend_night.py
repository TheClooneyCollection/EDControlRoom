"""Night mode for Better routes callouts: quiet from 22:00 to 09:00 local time while on (the default).

One switch per server, saved in a file and set from the haul page. It governs every Better routes
callout that server speaks: its own and, on a hub that owns them, its peers'. The list still updates;
only the voice stays quiet.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

START_HOUR = 22
END_HOUR = 9


class NightMode:
    """`local_hour` gives the current hour, 0-23, in the server's local time. Thread-safe."""

    def __init__(
        self,
        *,
        settings_file: Path,
        local_hour: Callable[[], int],
        write_text: Callable[[Path, str], None],
        log: Callable[[str], None],
    ) -> None:
        self._settings_file = settings_file
        self._local_hour = local_hour
        self._write_text = write_text
        self._log = log
        self._lock = threading.Lock()
        self._enabled = self._load()

    def _load(self) -> bool:
        try:
            saved = json.loads(self._settings_file.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return True
        except (OSError, ValueError) as exc:
            self._log(
                f"Night mode settings {self._settings_file} unreadable, night mode on: {exc}"
            )
            return True
        return not (isinstance(saved, dict) and saved.get("enabled") is False)

    def quiet(self) -> bool:
        with self._lock:
            if not self._enabled:
                return False
        hour = self._local_hour()
        return hour >= START_HOUR or hour < END_HOUR

    def settings(self) -> dict[str, Any]:
        with self._lock:
            enabled = self._enabled
        return {
            "enabled": enabled,
            "start_hour": START_HOUR,
            "end_hour": END_HOUR,
            "quiet": self.quiet(),
        }

    def update(self, change: object) -> dict[str, Any]:
        if not isinstance(change, dict) or not isinstance(change.get("enabled"), bool):
            raise ValueError('body must be {"enabled": true|false}')
        with self._lock:
            self._enabled = change["enabled"]
            self._write_text(
                self._settings_file, json.dumps({"enabled": self._enabled}) + "\n"
            )
        return self.settings()

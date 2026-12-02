"""Read-only GuiFocus/journal recorder for a human walking game menus."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Iterable, Mapping
from datetime import datetime, timezone
import json
from pathlib import Path
from queue import Empty, SimpleQueue
import sys
from threading import Thread
from time import sleep

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from edcr.runtime import load_config_with_fallback, resolve_journal_path
from edcr.state import get_latest_journal_log

LOG_PATH = Path("artifacts/gui-focus-probe.log")
BODY_EVENTS = {"CarrierJumpRequest", "CarrierJumpCancelled", "CarrierStats"}


def probe_lines(
    previous_focus: int | None,
    status: Mapping[str, object],
    events: Iterable[Mapping[str, object]],
    note: str | None,
    stamp: str,
) -> tuple[int | None, list[str]]:
    """Derive JSON lines without I/O; missing status preserves the last focus."""
    records: list[dict[str, object]] = []
    focus = status.get("GuiFocus")
    if type(focus) is int and focus != previous_focus:
        records.append({"kind": "GuiFocus", "value": focus, "previous": previous_focus})
        previous_focus = focus
    for event in events:
        name = event.get("event")
        if not isinstance(name, str):
            continue
        record: dict[str, object] = {"kind": "event", "event": name}
        if name in BODY_EVENTS:
            record["body"] = dict(event)
        records.append(record)
    if note is not None and note.strip():
        records.append({"kind": "note", "text": note.rstrip("\r\n")})
    return previous_focus, [
        json.dumps({"timestamp": stamp, **record}, ensure_ascii=False)
        for record in records
    ]


def run_probe(
    *,
    read_status: Callable[[], Mapping[str, object]],
    read_new_events: Callable[[], Iterable[Mapping[str, object]]],
    read_note: Callable[[], str | None],
    now: Callable[[], str],
    sleep: Callable[[float], None],
    emit: Callable[[str], None],
    interval: float,
) -> None:
    if interval <= 0:
        raise ValueError("interval must be positive")
    focus = None
    while True:
        focus, lines = probe_lines(
            focus, read_status(), read_new_events(), read_note(), now()
        )
        for line in lines:
            emit(line)
        sleep(interval)


def read_status_file(path: Path) -> Mapping[str, object]:
    try:
        value = json.loads(path.read_bytes())
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


class JournalTail:
    """Start at EOF; retain incomplete lines and read rotated journals from start."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.path = get_latest_journal_log(directory)
        self.offset = self.path.stat().st_size if self.path else 0

    def poll(self) -> list[dict[str, object]]:
        path = get_latest_journal_log(self.directory)
        if path is None:
            return []
        if path != self.path or path.stat().st_size < self.offset:
            self.path, self.offset = path, 0
        events = []
        with path.open("rb") as handle:
            handle.seek(self.offset)
            while line := handle.readline():
                if not line.endswith(b"\n"):
                    break
                self.offset = handle.tell()
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if isinstance(event, dict):
                    events.append(event)
        return events


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.toml")
    args = parser.parse_args()
    loaded = load_config_with_fallback(args.config)
    directory = resolve_journal_path(loaded.config).effective_path
    if directory is None or not directory.is_dir():
        print("Could not resolve journal directory", file=sys.stderr)
        return 2
    tail = JournalTail(directory)
    notes: SimpleQueue[str] = SimpleQueue()

    def collect_notes() -> None:
        for line in sys.stdin:
            notes.put(line)

    def read_note() -> str | None:
        try:
            return notes.get_nowait()
        except Empty:
            return None

    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    print(f"Read-only probe: {directory}; appending to {LOG_PATH}")
    print("Walk menus manually. Type a note and Enter to record it. Ctrl-C stops.")
    Thread(target=collect_notes, daemon=True).start()
    with LOG_PATH.open("a", encoding="utf-8") as log:

        def emit(line: str) -> None:
            log.write(line + "\n")
            log.flush()
            print(line, flush=True)

        try:
            run_probe(
                read_status=lambda: read_status_file(directory / "Status.json"),
                read_new_events=tail.poll,
                read_note=read_note,
                now=lambda: datetime.now(timezone.utc).isoformat(
                    timespec="milliseconds"
                ),
                sleep=sleep,
                emit=emit,
                interval=0.2,
            )
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

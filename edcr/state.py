from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import asdict, dataclass
from datetime import datetime
from json import loads
from pathlib import Path
from time import sleep

from edcr.journal_events import (
    is_manual_launch_control_resumed_event,
    is_no_fire_zone_exited_event,
)
from edcr.ship_range import loadout_laden_jump_range


@dataclass(frozen=True)
class ShipState:
    time_since_log_update_s: int
    commander: str | None
    status: str | None
    ship_type: str | None
    ship_id: int | None
    ship_name: str | None
    ship_ident: str | None
    location: str | None
    station: str | None
    star_class: str | None
    target: str | None
    cargo_capacity: int | None
    max_jump_range_ly: float | None
    laden_jump_range_ly: float | None
    fsd_type: str | None
    supercharge_multiplier: int | None
    fuel_capacity: float | None
    fuel_level: float | None
    fuel_percent: int
    is_scooping: bool

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


class JournalWatcher:
    def __init__(
        self,
        journal_dir: Path,
        *,
        initial_offset: int | None = None,
        poll_interval_s: float = 0.5,
        sleeper: Callable[[float], None] = sleep,
    ) -> None:
        if poll_interval_s < 0:
            raise ValueError("poll_interval_s must be non-negative")
        if initial_offset is not None and initial_offset < 0:
            raise ValueError("initial_offset must be non-negative")

        self._journal_dir = journal_dir
        self._initial_offset = initial_offset
        self._poll_interval_s = poll_interval_s
        self._sleeper = sleeper
        self._current_path: Path | None = None
        self._offset: int | None = None

    @property
    def current_path(self) -> Path | None:
        return self._current_path

    @property
    def offset(self) -> int | None:
        return self._offset

    def poll(self) -> list[dict[str, object]]:
        log_path = get_latest_journal_log(self._journal_dir)
        if log_path is None:
            self._sleep()
            return []

        self._sync_log_path(log_path)
        if self._offset is None:
            self._offset = 0

        file_size = log_path.stat().st_size
        if self._offset > file_size:
            self._offset = 0

        events: list[dict[str, object]] = []
        with log_path.open(encoding="utf-8") as handle:
            handle.seek(self._offset)
            for line in handle:
                stripped = line.strip()
                if stripped:
                    events.append(loads(stripped))
            self._offset = handle.tell()

        if not events:
            self._sleep()
        return events

    def watch(self) -> Iterator[dict[str, object]]:
        while True:
            for event in self.poll():
                yield event

    def _sync_log_path(self, log_path: Path) -> None:
        if log_path == self._current_path:
            return

        self._current_path = log_path
        if self._offset is None:
            self._offset = (
                log_path.stat().st_size
                if self._initial_offset is None
                else self._initial_offset
            )
            return

        self._offset = 0

    def _sleep(self) -> None:
        if self._poll_interval_s > 0:
            self._sleeper(self._poll_interval_s)


def get_latest_journal_log(journal_dir: Path) -> Path | None:
    logs = sorted(journal_dir.glob("Journal.*"), key=lambda item: item.stat().st_mtime)
    if not logs:
        return None
    return logs[-1]


def _read_ship_identity(ship: dict[str, object], log: dict[str, object]) -> None:
    ship_id = log.get("ShipID")
    if isinstance(ship_id, int) and not isinstance(ship_id, bool):
        ship["ship_id"] = ship_id
        ship["ship_name"] = log.get("ShipName") or None
        ship["ship_ident"] = log.get("ShipIdent") or None


def read_ship_state(log_path: Path) -> ShipState:
    last_modified = datetime.fromtimestamp(log_path.stat().st_mtime)
    ship = {
        "time_since_log_update_s": int(
            (datetime.now() - last_modified).total_seconds()
        ),
        "commander": None,
        "status": None,
        "ship_type": None,
        "ship_id": None,
        "ship_name": None,
        "ship_ident": None,
        "location": None,
        "station": None,
        "star_class": None,
        "target": None,
        "cargo_capacity": None,
        "max_jump_range_ly": None,
        "laden_jump_range_ly": None,
        "fsd_type": None,
        "supercharge_multiplier": None,
        "fuel_capacity": None,
        "fuel_level": None,
        "fuel_percent": 10,
        "is_scooping": False,
    }

    with log_path.open(encoding="utf-8") as handle:
        for line in handle:
            log = loads(line)
            event = log.get("event")
            status_before_event = ship["status"]
            cleared_station_cue = ship["status"] == "in_undocking" and (
                is_manual_launch_control_resumed_event(
                    log, station_name=ship["station"]
                )
                or is_no_fire_zone_exited_event(log)
            )

            if event == "StartJump":
                ship["status"] = f"starting_{log['JumpType']}".lower()
                if log["JumpType"] == "Hyperspace":
                    ship["star_class"] = log.get("StarClass")
            elif event in {"SupercruiseEntry", "FSDJump"}:
                ship["status"] = "in_supercruise"
            elif (
                event in {"SupercruiseExit", "DockingCancelled"}
                or (
                    event == "Music"
                    and log.get("MusicTrack") == "NoTrack"
                    and ship["status"] == "in_undocking"
                )
                or cleared_station_cue
                or (event in {"Location", "CarrierJump"} and log.get("Docked") is False)
            ):
                ship["status"] = "in_space"
            elif event == "Undocked":
                if ship["status"] in {
                    "in_station",
                    "starting_undocking",
                    "in_undocking",
                }:
                    ship["status"] = "in_undocking"
                else:
                    ship["status"] = "in_space"
            elif event == "DockingRequested":
                ship["status"] = "starting_docking"
            elif event == "Music" and log.get("MusicTrack") == "DockingComputer":
                if ship["status"] in {
                    "in_station",
                    "starting_undocking",
                    "in_undocking",
                }:
                    ship["status"] = "in_undocking"
                elif ship["status"] == "starting_docking":
                    ship["status"] = "in_docking"
            elif event == "Docked" or (
                event in {"Location", "CarrierJump"} and log.get("Docked") is True
            ):
                ship["status"] = "in_station"

            if event == "Commander":
                ship["commander"] = log.get("Name")

            if event == "LoadGame":
                ship["commander"] = log.get("Commander", ship["commander"])
                ship["ship_type"] = log.get("Ship")
                _read_ship_identity(ship, log)
            elif event == "Loadout":
                ship["ship_type"] = log.get("Ship")
                _read_ship_identity(ship, log)
                cargo_capacity = log.get("CargoCapacity")
                if isinstance(cargo_capacity, (int, float)) and not isinstance(
                    cargo_capacity, bool
                ):
                    ship["cargo_capacity"] = int(cargo_capacity)
                max_jump_range = log.get("MaxJumpRange")
                if isinstance(max_jump_range, (int, float)) and not isinstance(
                    max_jump_range, bool
                ):
                    ship["max_jump_range_ly"] = float(max_jump_range)
                ship["laden_jump_range_ly"] = loadout_laden_jump_range(log)
                fsd_item = next(
                    (
                        m.get("Item", "")
                        for m in log.get("Modules", [])
                        if m.get("Slot") == "FrameShiftDrive"
                    ),
                    None,
                )
                if fsd_item is not None:
                    item_lower = fsd_item.lower()
                    if "overchargebooster_mkii" in item_lower:
                        ship["fsd_type"] = "overcharge_mkii"
                        ship["supercharge_multiplier"] = 6
                    elif "hyperdrive_overcharge" in item_lower:
                        ship["fsd_type"] = "sco"
                        ship["supercharge_multiplier"] = 4
                    else:
                        ship["fsd_type"] = "standard"
                        ship["supercharge_multiplier"] = 4

            if "FuelLevel" in log and ship["ship_type"] != "TestBuggy":
                ship["fuel_level"] = log["FuelLevel"]
            if "FuelCapacity" in log and ship["ship_type"] != "TestBuggy":
                fuel_capacity = log["FuelCapacity"]
                if isinstance(fuel_capacity, dict):
                    ship["fuel_capacity"] = fuel_capacity.get("Main")
                else:
                    ship["fuel_capacity"] = fuel_capacity
            if event == "FuelScoop" and "Total" in log:
                ship["fuel_level"] = log["Total"]
            if ship["fuel_level"] and ship["fuel_capacity"]:
                ship["fuel_percent"] = round(
                    (ship["fuel_level"] / ship["fuel_capacity"]) * 100
                )
            else:
                ship["fuel_percent"] = 10

            ship["is_scooping"] = bool(
                event == "FuelScoop"
                and ship["time_since_log_update_s"] < 10
                and ship["fuel_percent"] < 100
            )

            if event in {"Location", "FSDJump"} and "StarSystem" in log:
                ship["location"] = log["StarSystem"]
            if event == "Docked" or (
                event in {"Location", "CarrierJump"} and log.get("Docked") is True
            ):
                ship["station"] = log.get("StationName", ship["station"])
            elif (
                event == "SupercruiseExit"
                or (
                    event == "Music"
                    and log.get("MusicTrack") == "NoTrack"
                    and status_before_event == "in_undocking"
                )
                or cleared_station_cue
                or (event in {"Location", "CarrierJump"} and log.get("Docked") is False)
            ):
                ship["station"] = None

            if event == "FSDTarget":
                if log.get("Name") == ship["location"]:
                    ship["target"] = None
                else:
                    ship["target"] = log.get("Name")
            elif event == "FSDJump" and ship["location"] == ship["target"]:
                ship["target"] = None

    return ShipState(**ship)

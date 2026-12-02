from __future__ import annotations

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from time import time

from edcr.state import JournalWatcher, get_latest_journal_log, read_ship_state


def _write_lines(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class StateTests(unittest.TestCase):
    def test_get_latest_journal_log_picks_newest_file(self) -> None:
        with TemporaryDirectory() as temp_dir:
            journal_dir = Path(temp_dir)
            older = journal_dir / "Journal.01.log"
            newer = journal_dir / "Journal.02.log"
            _write_lines(older, ['{"event":"LoadGame"}'])
            _write_lines(newer, ['{"event":"LoadGame"}'])
            os.utime(older, (time() - 20, time() - 20))
            os.utime(newer, (time() - 5, time() - 5))

            latest = get_latest_journal_log(journal_dir)

            self.assertEqual(latest, newer)

    def test_read_ship_state_extracts_status_target_and_fuel(self) -> None:
        with TemporaryDirectory() as temp_dir:
            log_path = Path(temp_dir) / "Journal.log"
            _write_lines(
                log_path,
                [
                    '{"event":"LoadGame","Commander":"VRYAE","Ship":"type6","FuelLevel":8.0,"FuelCapacity":{"Main":16.0}}',
                    '{"event":"Loadout","Ship":"type6","ShipID":12,"ShipName":"Mule","ShipIdent":"MU-12","CargoCapacity":460,"MaxJumpRange":31.42}',
                    '{"event":"Location","Docked":false,"StarSystem":"Sol","FuelLevel":8.0,"FuelCapacity":16.0}',
                    '{"event":"FSDTarget","Name":"Achenar"}',
                    '{"event":"StartJump","JumpType":"Hyperspace","StarClass":"K"}',
                    '{"event":"FuelScoop","Total":15.0}',
                ],
            )
            os.utime(log_path, None)

            state = read_ship_state(log_path)

            self.assertEqual(state.commander, "VRYAE")
            self.assertEqual(state.ship_type, "type6")
            self.assertEqual(state.cargo_capacity, 460)
            self.assertEqual(state.max_jump_range_ly, 31.42)
            self.assertEqual(
                (state.ship_id, state.ship_name, state.ship_ident),
                (12, "Mule", "MU-12"),
            )
            self.assertEqual(state.location, "Sol")
            self.assertIsNone(state.station)
            self.assertEqual(state.target, "Achenar")
            self.assertEqual(state.status, "starting_hyperspace")
            self.assertEqual(state.star_class, "K")
            self.assertEqual(state.fuel_capacity, 16.0)
            self.assertEqual(state.fuel_level, 15.0)
            self.assertEqual(state.fuel_percent, 94)
            self.assertTrue(state.is_scooping)
            self.assertGreaterEqual(state.time_since_log_update_s, 0)

    def test_read_ship_state_treats_location_docked_true_as_in_station(self) -> None:
        with TemporaryDirectory() as temp_dir:
            log_path = Path(temp_dir) / "Journal.log"
            _write_lines(
                log_path,
                [
                    '{"event":"LoadGame","Ship":"type6"}',
                    '{"event":"SupercruiseExit","StarSystem":"Sol"}',
                    '{"event":"Died"}',
                    '{"event":"Resurrect","Option":"rebuy"}',
                    '{"event":"Location","Docked":true,"StarSystem":"Sol","StationName":"Abraham Lincoln"}',
                ],
            )
            os.utime(log_path, None)

            state = read_ship_state(log_path)

            self.assertEqual(state.status, "in_station")
            self.assertEqual(state.location, "Sol")
            self.assertEqual(state.station, "Abraham Lincoln")

    def test_read_ship_state_keeps_auto_undock_in_undocking_until_no_track(
        self,
    ) -> None:
        with TemporaryDirectory() as temp_dir:
            log_path = Path(temp_dir) / "Journal.log"
            _write_lines(
                log_path,
                [
                    '{"event":"LoadGame","Ship":"type6"}',
                    '{"event":"Location","Docked":true,"StarSystem":"Sol","StationName":"Abraham Lincoln"}',
                    '{"event":"Undocked","StationName":"Abraham Lincoln"}',
                    '{"event":"Music","MusicTrack":"DockingComputer"}',
                ],
            )
            os.utime(log_path, None)

            state = read_ship_state(log_path)

            self.assertEqual(state.status, "in_undocking")

    def test_read_ship_state_treats_no_track_as_in_space_after_undock(self) -> None:
        with TemporaryDirectory() as temp_dir:
            log_path = Path(temp_dir) / "Journal.log"
            _write_lines(
                log_path,
                [
                    '{"event":"LoadGame","Ship":"type6"}',
                    '{"event":"Location","Docked":true,"StarSystem":"Sol","StationName":"Abraham Lincoln"}',
                    '{"event":"Undocked","StationName":"Abraham Lincoln"}',
                    '{"event":"Music","MusicTrack":"DockingComputer"}',
                    '{"event":"Music","MusicTrack":"NoTrack"}',
                ],
            )
            os.utime(log_path, None)

            state = read_ship_state(log_path)

            self.assertEqual(state.status, "in_space")
            self.assertIsNone(state.station)

    def test_read_ship_state_treats_no_fire_zone_exit_as_in_space_under_combat_music(
        self,
    ) -> None:
        with TemporaryDirectory() as temp_dir:
            log_path = Path(temp_dir) / "Journal.log"
            _write_lines(
                log_path,
                [
                    '{"event":"LoadGame","Ship":"type6"}',
                    '{"event":"Location","Docked":true,"StarSystem":"Sol","StationName":"Abraham Lincoln"}',
                    '{"event":"Undocked","StationName":"Abraham Lincoln"}',
                    '{"event":"Music","MusicTrack":"Combat_Dogfight"}',
                    '{"event":"ReceiveText","Message":"$STATION_NoFireZone_exited;","Channel":"npc"}',
                ],
            )
            os.utime(log_path, None)

            state = read_ship_state(log_path)

            self.assertEqual(state.status, "in_space")
            self.assertIsNone(state.station)

    def test_read_ship_state_treats_carrier_exploration_as_manual_launch_resume(
        self,
    ) -> None:
        with TemporaryDirectory() as temp_dir:
            log_path = Path(temp_dir) / "Journal.log"
            _write_lines(
                log_path,
                [
                    '{"event":"LoadGame","Ship":"type6"}',
                    '{"event":"Location","Docked":true,"StarSystem":"HIP 17597","StationName":"Stronghold Carrier"}',
                    '{"event":"Undocked","StationName":"Stronghold Carrier","StationType":"SurfaceStation"}',
                    '{"event":"Music","MusicTrack":"DockingComputer"}',
                    '{"event":"Music","MusicTrack":"Exploration"}',
                ],
            )
            os.utime(log_path, None)

            state = read_ship_state(log_path)

            self.assertEqual(state.status, "in_space")
            self.assertIsNone(state.station)

    def test_read_ship_state_keeps_last_known_system_on_docked_event(self) -> None:
        with TemporaryDirectory() as temp_dir:
            log_path = Path(temp_dir) / "Journal.log"
            _write_lines(
                log_path,
                [
                    '{"event":"LoadGame","Ship":"type6"}',
                    '{"event":"FSDJump","StarSystem":"HIP 58412"}',
                    '{"event":"Docked","StationName":"Pawelczyk Dock"}',
                ],
            )
            os.utime(log_path, None)

            state = read_ship_state(log_path)

            self.assertEqual(state.status, "in_station")
            self.assertEqual(state.location, "HIP 58412")
            self.assertEqual(state.station, "Pawelczyk Dock")

    def test_read_ship_state_prefers_commander_event_name(self) -> None:
        with TemporaryDirectory() as temp_dir:
            log_path = Path(temp_dir) / "Journal.log"
            _write_lines(
                log_path,
                [
                    '{"event":"LoadGame","Commander":"Initial","Ship":"type6"}',
                    '{"event":"Commander","Name":"Updated"}',
                ],
            )
            os.utime(log_path, None)

            state = read_ship_state(log_path)

            self.assertEqual(state.commander, "Updated")

    def test_journal_watcher_starts_at_end_by_default_and_reads_appended_events(
        self,
    ) -> None:
        with TemporaryDirectory() as temp_dir:
            journal_dir = Path(temp_dir)
            log_path = journal_dir / "Journal.01.log"
            _write_lines(log_path, ['{"event":"LoadGame"}'])
            sleep_calls: list[float] = []
            watcher = JournalWatcher(journal_dir, sleeper=sleep_calls.append)

            self.assertEqual(watcher.poll(), [])

            with log_path.open("a", encoding="utf-8") as handle:
                handle.write('{"event":"SupercruiseExit","StarSystem":"Sol"}\n')

            events = watcher.poll()

            self.assertEqual(
                events, [{"event": "SupercruiseExit", "StarSystem": "Sol"}]
            )
            self.assertEqual(watcher.current_path, log_path)
            self.assertEqual(sleep_calls, [0.5])

    def test_journal_watcher_rolls_over_to_newer_log_and_resets_offset(self) -> None:
        with TemporaryDirectory() as temp_dir:
            journal_dir = Path(temp_dir)
            first = journal_dir / "Journal.01.log"
            second = journal_dir / "Journal.02.log"
            _write_lines(first, ['{"event":"LoadGame"}'])
            os.utime(first, (time() - 20, time() - 20))
            watcher = JournalWatcher(
                journal_dir, initial_offset=0, sleeper=lambda _: None
            )

            first_events = watcher.poll()

            _write_lines(second, ['{"event":"SupercruiseExit"}'])
            os.utime(second, None)
            second_events = watcher.poll()

            self.assertEqual(first_events, [{"event": "LoadGame"}])
            self.assertEqual(second_events, [{"event": "SupercruiseExit"}])
            self.assertEqual(watcher.current_path, second)
            self.assertEqual(watcher.offset, second.stat().st_size)

    def test_journal_watcher_sleeps_when_idle(self) -> None:
        with TemporaryDirectory() as temp_dir:
            journal_dir = Path(temp_dir)
            log_path = journal_dir / "Journal.01.log"
            _write_lines(log_path, ['{"event":"LoadGame"}'])
            sleep_calls: list[float] = []
            watcher = JournalWatcher(journal_dir, sleeper=sleep_calls.append)

            watcher.poll()
            events = watcher.poll()

            self.assertEqual(events, [])
            self.assertEqual(sleep_calls, [0.5, 0.5])

    def _loadout_with_fsd(self, item: str) -> str:
        return (
            '{"event":"Loadout","Ship":"anaconda","CargoCapacity":468,"MaxJumpRange":50.0,'
            '"Modules":[{"Slot":"FrameShiftDrive","Item":"' + item + '"}]}'
        )

    def test_fsd_type_standard(self) -> None:
        with TemporaryDirectory() as temp_dir:
            log_path = Path(temp_dir) / "Journal.log"
            _write_lines(
                log_path, [self._loadout_with_fsd("int_hyperdrive_size5_class3")]
            )
            os.utime(log_path, None)

            state = read_ship_state(log_path)

            self.assertEqual(state.fsd_type, "standard")
            self.assertEqual(state.supercharge_multiplier, 4)

    def test_fsd_type_sco(self) -> None:
        with TemporaryDirectory() as temp_dir:
            log_path = Path(temp_dir) / "Journal.log"
            _write_lines(
                log_path,
                [self._loadout_with_fsd("int_hyperdrive_overcharge_size5_class5")],
            )
            os.utime(log_path, None)

            state = read_ship_state(log_path)

            self.assertEqual(state.fsd_type, "sco")
            self.assertEqual(state.supercharge_multiplier, 4)

    def test_fsd_type_overcharge_mkii(self) -> None:
        with TemporaryDirectory() as temp_dir:
            log_path = Path(temp_dir) / "Journal.log"
            _write_lines(
                log_path,
                [
                    self._loadout_with_fsd(
                        "int_hyperdrive_overcharge_size8_class5_overchargebooster_mkii"
                    )
                ],
            )
            os.utime(log_path, None)

            state = read_ship_state(log_path)

            self.assertEqual(state.fsd_type, "overcharge_mkii")
            self.assertEqual(state.supercharge_multiplier, 6)

    def test_fsd_type_none_when_no_loadout(self) -> None:
        with TemporaryDirectory() as temp_dir:
            log_path = Path(temp_dir) / "Journal.log"
            _write_lines(log_path, ['{"event":"LoadGame","Ship":"anaconda"}'])
            os.utime(log_path, None)

            state = read_ship_state(log_path)

            self.assertIsNone(state.fsd_type)
            self.assertIsNone(state.supercharge_multiplier)

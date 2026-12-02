from __future__ import annotations

import json
import tempfile
import unittest
from datetime import UTC
from pathlib import Path

from rich.text import Text

from edcr.control_room import rendering as control_room_rendering
from edcr.control_room.haul_tracking import parse_credit_amount
from edcr.control_room.models import (
    HaulStats,
    MarketData,
    ShipState,
)
from edcr.inara.trade_routes import TradeRoute
from edcr.tts import AnnouncementId
from tests.builders import (
    make_runtime_context as _make_context,
)
from tests.control_room_harness import (
    EventSinkStub as _EventSinkStub,
)
from tests.control_room_harness import (
    FakeTTS as _FakeTTS,
)
from tests.control_room_harness import (
    FakeWorker as _FakeWorker,
)
from tests.control_room_harness import (
    HarnessApp as _HarnessApp,
)
from tests.control_room_harness import (
    KeyEventStub as _KeyEventStub,
)
from tests.control_room_harness import (
    RemoteBackendStub as _RemoteBackendStub,
)


def setUpModule() -> None:
    from tests.fixtures.timezone import use_utc_timezone

    use_utc_timezone("edcr.control_room.app")


class ControlRoomCommandTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.app = _HarnessApp(_make_context(Path(self.tmpdir.name)))
        self.addCleanup(self._close_artifact_log)

    def _close_artifact_log(self) -> None:
        if self.app._journal_artifact_log_handle is not None:
            self.app._journal_artifact_log_handle.close()
            self.app._journal_artifact_log_handle = None

    def test_commands_lists_supported_commands(self) -> None:
        self.app._dispatch_command("commands")

        output = "\n".join(self.app.logged)
        self.assertIn("Command: commands", output)
        self.assertIn("Supported commands:", output)
        self.assertIn("dock", output)
        self.assertIn("help", output)
        self.assertIn("q | quit | exit", output)

    def test_help_for_alias_resolves_to_canonical_command(self) -> None:
        self.app._dispatch_command("help set_dest")

        output = "\n".join(self.app.logged)
        self.assertIn("dest", output)
        self.assertIn("dest <system>", output)
        self.assertIn("NavRoute.json", output)

    def test_help_unknown_topic_reports_error(self) -> None:
        self.app._dispatch_command("help mystery")

        output = "\n".join(self.app.logged)
        self.assertIn("Command: help mystery", output)
        self.assertIn("Unknown help topic: mystery", output)

    def test_help_haul_mentions_load_profile(self) -> None:
        self.app._dispatch_command("help haul")

        output = "\n".join(self.app.logged)
        self.assertIn("haul load", output)
        self.assertIn("haul.toml", output)

    def test_help_home_mentions_config_update_flow(self) -> None:
        self.app._dispatch_command("help home")

        output = "\n".join(self.app.logged)
        self.assertIn("home set <system>", output)
        self.assertIn("config.toml", output)

    def test_quit_command_exits_immediately_without_active_routine(self) -> None:
        self.app._dispatch_command("quit")

        self.assertTrue(self.app._shutdown_requested)
        self.assertEqual(self.app.exit_calls, 1)

    def test_request_interrupt_cancels_active_routine_without_exiting(self) -> None:
        worker = _FakeWorker()
        self.app._routine_active = True
        self.app._routine_worker = worker

        self.app.action_request_interrupt()

        self.assertFalse(self.app._shutdown_requested)
        self.assertTrue(worker.cancelled)
        self.assertEqual(self.app.exit_calls, 0)

    def test_request_interrupt_on_haul_schedules_stop_after_run(self) -> None:
        worker = _FakeWorker()
        self.app._routine_active = True
        self.app._routine_worker = worker
        self.app._active_routine_name = "haul"
        self.app._tts = _FakeTTS()

        self.app.action_request_interrupt()

        self.assertFalse(self.app._shutdown_requested)
        self.assertFalse(worker.cancelled)
        self.assertTrue(self.app._haul_stop_requested)
        self.assertIn(
            (AnnouncementId.HAUL_STOP_AFTER_RUN, {}),
            self.app._tts.calls,
        )
        self.assertIn("stop after this run", "\n".join(self.app.logged))

    def test_explicit_stop_after_run_on_haul_schedules_stop_after_run(self) -> None:
        worker = _FakeWorker()
        self.app._routine_active = True
        self.app._routine_worker = worker
        self.app._active_routine_name = "haul"
        self.app._tts = _FakeTTS()

        self.app._handle_routine_stop_request("Web stop", stop_mode="after_run")

        self.assertFalse(worker.cancelled)
        self.assertTrue(self.app._haul_stop_requested)
        self.assertIn(
            (AnnouncementId.HAUL_STOP_AFTER_RUN, {}),
            self.app._tts.calls,
        )

    def test_explicit_stop_now_on_haul_cancels_immediately_without_pending_stop(
        self,
    ) -> None:
        worker = _FakeWorker()
        self.app._routine_active = True
        self.app._routine_worker = worker
        self.app._active_routine_name = "haul"
        self.app._tts = _FakeTTS()

        self.app._handle_routine_stop_request("Web stop", stop_mode="now")

        self.assertTrue(worker.cancelled)
        self.assertFalse(self.app._haul_stop_requested)
        self.assertIn((AnnouncementId.HAUL_CANCELLED, {}), self.app._tts.calls)
        self.assertIn("cancelling haul immediately", "\n".join(self.app.logged))

    def test_pause_command_requests_next_station_pause(self) -> None:
        worker = _FakeWorker()
        self.app._routine_active = True
        self.app._routine_worker = worker
        self.app._active_routine_name = "haul"
        self.app._tts = _FakeTTS()

        self.app._dispatch_command("pause")

        self.assertFalse(worker.cancelled)
        self.assertTrue(self.app._haul_pause_requested)
        self.assertFalse(self.app._haul_paused)
        self.assertIn((AnnouncementId.HAUL_PAUSE_REQUESTED, {}), self.app._tts.calls)
        self.assertIn("haul will pause at the next station", "\n".join(self.app.logged))

    def test_enter_haul_pause_announces_station_pause(self) -> None:
        self.app._haul_pause_requested = True
        self.app._tts = _FakeTTS()

        self.app._enter_haul_pause(2)

        self.assertTrue(self.app._haul_paused)
        self.assertIn(
            (AnnouncementId.HAUL_PAUSED, {"station_index": 2}),
            self.app._tts.calls,
        )
        self.assertIn("Haul paused at station 2", "\n".join(self.app.logged))

    def test_resume_command_cancels_pending_pause_before_station(self) -> None:
        self.app._routine_active = True
        self.app._active_routine_name = "haul"
        self.app._haul_pause_requested = True

        self.app._dispatch_command("resume")

        self.assertFalse(self.app._haul_pause_requested)
        self.assertFalse(self.app._haul_paused)
        self.assertIn("pending haul pause cancelled", "\n".join(self.app.logged))

    def test_request_interrupt_on_haul_cancels_immediately_when_stop_already_pending(
        self,
    ) -> None:
        worker = _FakeWorker()
        self.app._routine_active = True
        self.app._routine_worker = worker
        self.app._active_routine_name = "haul"
        self.app._haul_stop_requested = True
        self.app._tts = _FakeTTS()

        self.app.action_request_interrupt()

        self.assertFalse(self.app._shutdown_requested)
        self.assertTrue(worker.cancelled)
        self.assertFalse(self.app._haul_stop_requested)
        self.assertIn((AnnouncementId.HAUL_CANCELLED, {}), self.app._tts.calls)
        self.assertIn("cancelling haul immediately", "\n".join(self.app.logged))

    def test_request_interrupt_without_worker_clears_stale_routine_state(self) -> None:
        self.app._routine_active = True
        self.app._active_routine_name = "dock"

        self.app.action_request_interrupt()

        self.assertFalse(self.app._routine_active)
        self.assertIsNone(self.app._active_routine_name)
        self.assertIn("no active routine to cancel", "\n".join(self.app.logged))

    def test_request_interrupt_cancels_active_haul_prompt(self) -> None:
        self.app._haul_params = {"station_1": "Jameson Memorial"}
        self.app._haul_prompt_defaults = {"station_1": "Jameson Memorial"}
        self.app._haul_prompt_step = "station_1_system"
        self.app._haul_prompt_raw_command = "haul gold"
        self.app._haul_prompt_skip_delay = True
        self.app._command_input.placeholder = "station 1 system..."
        self.app._command_input.value = "Sol"

        self.app.action_request_interrupt()

        self.assertEqual(self.app._haul_params, {})
        self.assertEqual(self.app._haul_prompt_defaults, {})
        self.assertEqual(self.app._haul_prompt_step, "")
        self.assertEqual(self.app._haul_prompt_raw_command, "")
        self.assertFalse(self.app._haul_prompt_skip_delay)
        self.assertEqual(
            self.app._command_input.placeholder, self.app._default_command_placeholder
        )
        self.assertEqual(self.app._command_input.value, "")
        self.assertIn("cancelling haul prompt", "\n".join(self.app.logged))

    def test_pending_sigint_cancels_active_routine_without_exiting(self) -> None:
        worker = _FakeWorker()
        self.app._routine_active = True
        self.app._routine_worker = worker

        self.app.request_sigint()
        self.app._drain_pending_sigint()

        self.assertFalse(self.app._sigint_pending)
        self.assertFalse(self.app._shutdown_requested)
        self.assertTrue(worker.cancelled)
        self.assertEqual(self.app.exit_calls, 0)

    def test_pending_sigint_does_not_exit_when_idle(self) -> None:
        self.app.request_sigint()

        self.app._drain_pending_sigint()

        self.assertFalse(self.app._sigint_pending)
        self.assertFalse(self.app._shutdown_requested)
        self.assertEqual(self.app.exit_calls, 0)
        self.assertIn("no active routine to cancel", "\n".join(self.app.logged))

    def test_clear_routine_publishes_protocol_data_refresh(self) -> None:
        sink = _EventSinkStub()
        self.app._protocol_external_event_sink = sink
        self.app._routine_active = True
        self.app._active_routine_name = "dock"

        self.app._clear_routine()

        self.assertFalse(self.app._routine_active)
        self.assertEqual(sink.data_refresh_count, 1)

    def test_request_exit_requires_second_press_before_shutdown(self) -> None:
        self.app.action_request_exit()

        self.assertFalse(self.app._shutdown_requested)
        self.assertEqual(self.app.exit_calls, 0)
        self.assertTrue(self.app._exit_requested_once)

        self.app.action_request_exit()

        self.assertTrue(self.app._shutdown_requested)
        self.assertEqual(self.app.exit_calls, 1)

    def test_interrupt_and_exit_bindings_take_priority_over_command_input(self) -> None:
        bindings = {binding.key: binding for binding in self.app.BINDINGS}

        self.assertTrue(bindings["ctrl+c"].priority)
        self.assertTrue(bindings["ctrl+d"].priority)

    def test_ctrl_d_raw_character_requests_exit(self) -> None:
        first_event = _KeyEventStub("eof", character="\x04")
        second_event = _KeyEventStub("eof", character="\x04")

        self.app.on_key(first_event)
        self.app.on_key(second_event)

        self.assertTrue(first_event.prevented)
        self.assertTrue(second_event.prevented)
        self.assertTrue(self.app._shutdown_requested)
        self.assertEqual(self.app.exit_calls, 1)

    def test_remote_exit_prompt_defaults_to_detach_without_cancelling(self) -> None:
        backend = _RemoteBackendStub()
        app = _HarnessApp(_make_context(Path(self.tmpdir.name)))
        app._backend = backend
        app._routine_active = True

        app.action_request_exit()

        self.assertTrue(app._exit_prompt_active)
        self.assertEqual(
            app._command_input.placeholder,
            "Enter = leave routine running | cancel = stop routine and exit | no = stay",
        )

        app.action_request_exit()

        self.assertEqual(backend.interrupt_calls, 0)
        self.assertTrue(app._shutdown_requested)
        self.assertEqual(app.exit_calls, 1)

    def test_remote_exit_prompt_can_cancel_remote_routine_before_exit(self) -> None:
        backend = _RemoteBackendStub()
        app = _HarnessApp(_make_context(Path(self.tmpdir.name)))
        app._backend = backend
        app._routine_active = True

        app.action_request_exit()
        app._handle_exit_prompt_input("cancel")

        self.assertEqual(backend.interrupt_calls, 1)
        self.assertTrue(app._shutdown_requested)
        self.assertEqual(app.exit_calls, 1)

    def test_remote_exit_prompt_can_be_aborted(self) -> None:
        backend = _RemoteBackendStub()
        app = _HarnessApp(_make_context(Path(self.tmpdir.name)))
        app._backend = backend
        app._routine_active = True

        app.action_request_exit()
        app._handle_exit_prompt_input("no")

        self.assertEqual(backend.interrupt_calls, 0)
        self.assertFalse(app._shutdown_requested)
        self.assertEqual(app.exit_calls, 0)
        self.assertIn("Exit cancelled", "\n".join(app.logged))

    def test_bootstrap_ship_state_reads_balance_and_cargo_from_status_json(
        self,
    ) -> None:
        journal_dir = Path(self.tmpdir.name)
        (journal_dir / "Journal.240101000000.01.log").write_text(
            json.dumps(
                {
                    "event": "LoadGame",
                    "Commander": "VRYAE",
                    "Ship": "type6",
                    "FuelLevel": 16.0,
                    "FuelCapacity": 32.0,
                }
            )
            + "\n"
            + json.dumps(
                {
                    "event": "Loadout",
                    "Ship": "type6",
                    "CargoCapacity": 460,
                }
            )
            + "\n"
            + json.dumps(
                {
                    "event": "Location",
                    "Docked": True,
                    "StarSystem": "HIP 58412",
                    "StationName": "Pawelczyk Dock",
                    "FuelLevel": 16.0,
                    "FuelCapacity": 32.0,
                }
            )
            + "\n",
            encoding="utf-8",
        )
        (journal_dir / "Status.json").write_text(
            json.dumps(
                {
                    "Flags": 1,
                    "Fuel": {"FuelMain": 16.0, "FuelReservoir": 0.5},
                    "Cargo": 24,
                    "Balance": 123456789,
                    "Destination": {
                        "System": "Achenar",
                        "Body": "Dawes Hub",
                        "Name": "Dawes Hub",
                    },
                }
            ),
            encoding="utf-8",
        )
        (journal_dir / "Cargo.json").write_text(
            json.dumps(
                {
                    "Inventory": [
                        {"Name": "gold", "Name_Localised": "Gold", "Count": 5},
                        {"Name": "silver", "Name_Localised": "Silver", "Count": 7},
                    ]
                }
            ),
            encoding="utf-8",
        )

        self.app._bootstrap_ship_state()

        self.assertEqual(self.app._ship.commander, "VRYAE")
        self.assertEqual(self.app._ship.system, "HIP 58412")
        self.assertEqual(self.app._ship.credits, 123456789)
        self.assertEqual(self.app._ship.cargo_count, 24)
        self.assertEqual(self.app._ship.cargo_capacity, 460)
        self.assertEqual(self.app._ship.destination_system, "Achenar")
        self.assertEqual(self.app._ship.destination_body, "Dawes Hub")
        self.assertEqual(self.app._ship.destination_name, "Dawes Hub")
        self.assertEqual(len(self.app._ship.cargo_inventory), 2)

    def test_bootstrap_ship_state_syncs_commander_name_into_tts(self) -> None:
        journal_dir = Path(self.tmpdir.name)
        (journal_dir / "Journal.240101000000.01.log").write_text(
            json.dumps({"event": "LoadGame", "Commander": "VRYAE"}) + "\n",
            encoding="utf-8",
        )
        self.app._tts = _FakeTTS()

        self.app._bootstrap_ship_state()

        self.assertEqual(self.app._tts.commander_name, "VRYAE")

    def test_bootstrap_ship_state_reads_commander_from_commander_event(self) -> None:
        journal_dir = Path(self.tmpdir.name)
        (journal_dir / "Journal.240101000000.01.log").write_text(
            json.dumps({"event": "Commander", "Name": "VRYAE"}) + "\n",
            encoding="utf-8",
        )

        self.app._bootstrap_ship_state()

        self.assertEqual(self.app._ship.commander, "VRYAE")

    def test_sync_status_state_refreshes_destination_without_journal_event(
        self,
    ) -> None:
        journal_dir = Path(self.tmpdir.name)
        (journal_dir / "Status.json").write_text(
            json.dumps(
                {
                    "Flags": 0,
                    "Destination": {
                        "System": "Shinrarta Dezhra",
                        "Body": "Jameson Memorial",
                        "Name": "Jameson Memorial",
                    },
                }
            ),
            encoding="utf-8",
        )

        self.app._sync_status_state()

        self.assertEqual(self.app._ship.destination_system, "Shinrarta Dezhra")
        self.assertEqual(self.app._ship.destination_body, "Jameson Memorial")
        self.assertEqual(self.app._ship.destination_name, "Jameson Memorial")

    def test_sync_status_state_refreshes_cargo_manifest_without_journal_event(
        self,
    ) -> None:
        journal_dir = Path(self.tmpdir.name)
        self.app._ship.cargo_count = 461
        self.app._ship.cargo_inventory = []
        (journal_dir / "Status.json").write_text(
            json.dumps({"Flags": 0, "Cargo": 461}),
            encoding="utf-8",
        )
        (journal_dir / "Cargo.json").write_text(
            json.dumps(
                {
                    "Inventory": [
                        {
                            "Name": "bertrandite",
                            "Name_Localised": "Bertrandite",
                            "Count": 461,
                        },
                    ]
                }
            ),
            encoding="utf-8",
        )

        self.app._sync_status_state()

        self.assertEqual(self.app._ship.cargo_count, 461)
        self.assertEqual(
            self.app._ship.cargo_inventory,
            [{"Name": "bertrandite", "Name_Localised": "Bertrandite", "Count": 461}],
        )

    def test_status_markup_shows_destination_summary(self) -> None:
        ship = ShipState(
            system="Sol",
            status="in_supercruise",
            destination_system="Achenar",
            destination_body="Dawes Hub",
            destination_name="Dawes Hub",
        )

        markup = control_room_rendering.status_markup(ship)

        self.assertIn("Destination", markup)
        self.assertIn("Achenar / Dawes Hub / Dawes Hub", markup)
        self.assertIn(
            "\n[dim]Destination[/]  [yellow]Achenar / Dawes Hub / Dawes Hub[/]", markup
        )

    def test_market_markup_shows_zero_demand_sell_rows_with_sell_price(self) -> None:
        market = MarketData(
            station="Pawelczyk Dock",
            system="HIP 58412",
            timestamp="2026-06-08T20:09:46Z",
            items=[
                {
                    "Category": "Foods",
                    "Name": "foodcartridges",
                    "Name_Localised": "Food Cartridges",
                    "Demand": 0,
                    "DemandBracket": 0,
                    "SellPrice": 1929,
                }
            ],
        )

        markup = control_room_rendering.market_markup(market, None, side="sell")

        self.assertIn("SELL TO MARKET", markup)
        self.assertIn("Food Cartridges", markup)
        self.assertIn("0", markup)
        self.assertIn("1,929", markup)

    def test_market_markup_keeps_sell_rows_plain_name_sorted(self) -> None:
        market = MarketData(
            station="Pawelczyk Dock",
            system="HIP 58412",
            timestamp="2026-06-08T20:09:46Z",
            items=[
                {
                    "Category": "Foods",
                    "Name": "foodcartridges",
                    "Name_Localised": "Food Cartridges",
                    "Demand": 0,
                    "DemandBracket": 0,
                    "SellPrice": 1929,
                },
                {
                    "Category": "Metals",
                    "Name": "gold",
                    "Name_Localised": "Gold",
                    "Demand": 12,
                    "DemandBracket": 1,
                    "SellPrice": 10000,
                },
            ],
        )

        markup = control_room_rendering.market_markup(market, None, side="sell")

        self.assertLess(markup.index("Food Cartridges"), markup.index("Gold"))

    def test_market_markup_renders_only_selected_side(self) -> None:
        market = MarketData(
            station="Pawelczyk Dock",
            system="HIP 58412",
            timestamp="2026-06-08T20:09:46Z",
            items=[
                {
                    "Category": "Foods",
                    "Name": "foodcartridges",
                    "Name_Localised": "Food Cartridges",
                    "Stock": 15,
                    "BuyPrice": 1500,
                    "Demand": 0,
                    "DemandBracket": 0,
                    "SellPrice": 1929,
                }
            ],
        )

        buy_markup = control_room_rendering.market_markup(market, None, side="buy")
        sell_markup = control_room_rendering.market_markup(market, None, side="sell")

        self.assertIn("BUY FROM MARKET", buy_markup)
        self.assertNotIn("SELL TO MARKET", buy_markup)
        self.assertIn("SELL TO MARKET", sell_markup)
        self.assertNotIn("BUY FROM MARKET", sell_markup)

    def test_market_markup_labels_locked_market_as_pinned(self) -> None:
        market = MarketData(
            station="Pawelczyk Dock",
            system="HIP 58412",
            timestamp="2026-06-08T20:09:46Z",
            items=[{"Name": "gold", "Stock": 15, "BuyPrice": 10_000}],
            locked=True,
        )

        markup = control_room_rendering.market_markup(market, None, side="buy")

        self.assertIn("\\[PINNED]", markup)
        self.assertNotIn("\\[LOCKED]", markup)

    def test_fmt_cr_uses_billions_and_remaining_millions(self) -> None:
        self.assertEqual(
            control_room_rendering.fmt_cr(1_234_567_890),
            "1b 234.57M CR",
        )

    def test_parse_credit_amount_handles_inara_profit_formats(self) -> None:
        self.assertEqual(parse_credit_amount("17,435,380 Cr"), 17_435_380)
        self.assertEqual(parse_credit_amount("43.1m"), 43_100_000)
        self.assertEqual(parse_credit_amount("1.2 billion credits"), 1_200_000_000)
        self.assertIsNone(parse_credit_amount(""))

    def test_haul_stats_markup_shows_session_and_live_profit(self) -> None:
        stats = HaulStats(
            station_1_buying="Aluminium",
            station_2_buying="Bertrandite",
            station_1="Pawelczyk Dock",
            station_2="Hutton Orbital",
            session_started_at=100.0,
            active=True,
            clean_run_active=True,
            current_run_started_at=160.0,
            current_run_profit=12_500_000,
            expected_profit_per_trip=17_435_380,
            completed_runs=2,
            accumulated_profit=987_654_321,
            last_run_profit=300_000,
            last_run_profit_delta=-17_135_380,
            last_run_elapsed_s=240.0,
            total_run_elapsed_s=600.0,
        )

        markup = control_room_rendering.haul_stats_markup(
            stats,
            today_totals=None,
            current_balance=1_234_567_890,
            now_fn=lambda: 400.0,
        )

        rendered = Text.from_markup(markup).plain

        self.assertIn("Session", rendered)
        self.assertIn("05:00", rendered)
        self.assertIn("Profit", rendered)
        self.assertIn("1b 000.15M CR", rendered)
        self.assertIn("Route trip", rendered)
        self.assertIn("17.44M CR", rendered)
        self.assertIn("Vs route", rendered)
        self.assertIn("-17.14M CR", rendered)
        self.assertIn("Balance", rendered)
        self.assertIn("1b 234.57M CR", rendered)

    def test_trade_route_detail_markup_surfaces_trip_and_hour_profit(self) -> None:
        markup = control_room_rendering.trade_route_detail_markup(
            TradeRoute(
                index=1,
                from_station="Fontana City",
                from_system="HIP 17597",
                to_station="Stronghold Carrier",
                to_system="HIP 17597",
                source_buy_commodity="Silver",
                target_buy_commodity="Robotics",
                from_station_distance="148 Ls",
                to_station_distance="215 Ls",
                distance_from_system="~167 Ly",
                route_distance="12.4 Ly",
                profit_per_unit="37,903 Cr",
                profit_per_trip="17,435,380 Cr",
                profit_per_hour="88,323,553 Cr",
                updated="4 minutes ago",
            ),
            system_name="HIP 17597",
            searched_at="2026-06-27T13:35:53Z",
            route_count=50,
        )

        rendered = Text.from_markup(markup)

        self.assertIn("Per trip", rendered.plain)
        self.assertIn("17,435,380 Cr", rendered.plain)
        self.assertIn("Per hour", rendered.plain)
        self.assertIn("88,323,553 Cr", rendered.plain)
        self.assertIn(
            "From Fontana City (148 Ls) (HIP 17597)    To Stronghold Carrier (215 Ls) (HIP 17597)",
            rendered.plain,
        )
        self.assertIn("Buy Silver    Return Robotics", rendered.plain)
        self.assertIn("Distance ~167 Ly    Route 12.4 Ly", rendered.plain)
        self.assertIn("Per unit 37,903 Cr", rendered.plain)
        self.assertIn(
            "Per trip 17,435,380 Cr    Per hour 88,323,553 Cr", rendered.plain
        )

    def test_trade_route_option_label_prefixes_compact_per_hour_profit(self) -> None:
        label = control_room_rendering.trade_route_option_label(
            TradeRoute(
                index=1,
                from_station="Fontana City",
                from_system="HIP 17597",
                to_station="Stronghold Carrier",
                to_system="HIP 17597",
                source_buy_commodity="Silver",
                target_buy_commodity="Robotics",
                from_station_distance="148 Ls",
                to_station_distance="215 Ls",
                distance_from_system="~167 Ly",
                profit_per_unit="37,903 Cr",
                profit_per_trip="17,435,380 Cr",
                profit_per_hour="88,323,553 Cr",
            )
        )

        self.assertEqual(
            label,
            "[88.3m/h] 1. Fontana City -> Stronghold Carrier [stn 148 Ls/215 Ls | dist ~167 Ly | buy Silver | return Robotics | ppu 37,903 Cr | trip 17,435,380 Cr]",
        )

    def test_load_market_json_seeds_ship_station_when_in_station(self) -> None:
        journal_dir = Path(self.tmpdir.name)
        (journal_dir / "Journal.240101000000.01.log").write_text(
            "\n".join(
                [
                    json.dumps(
                        {"event": "FSDJump", "StarSystem": "Col 285 Sector HD-F b13-1"}
                    ),
                    json.dumps({"event": "Docked", "StationName": "Pawelczyk Dock"}),
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        (journal_dir / "Market.json").write_text(
            json.dumps(
                {
                    "StationName": "Pawelczyk Dock",
                    "StarSystem": "HIP 58412",
                    "timestamp": "2026-06-07T21:10:39Z",
                    "Items": [],
                }
            ),
            encoding="utf-8",
        )

        self.app._bootstrap_ship_state()
        self.assertEqual(self.app._ship.status, "in_station")
        self.assertEqual(self.app._ship.station, "Pawelczyk Dock")
        self.assertEqual(self.app._ship.system, "Col 285 Sector HD-F b13-1")

        self.app._load_market_json()

        self.assertEqual(self.app._ship.station, "Pawelczyk Dock")
        self.assertEqual(self.app._ship.system, "Col 285 Sector HD-F b13-1")
        self.assertEqual(self.app._market.station, "Pawelczyk Dock")
        self.assertEqual(self.app._market.system, "Col 285 Sector HD-F b13-1")

    def test_opening_a_market_records_it_in_recent_markets(self) -> None:
        from edcr.recent_markets import load_recent_markets

        journal_dir = Path(self.tmpdir.name)
        (journal_dir / "Market.json").write_text(
            json.dumps(
                {
                    "MarketID": 3228,
                    "StationName": "Pawelczyk Dock",
                    "StationType": "Coriolis",
                    "StarSystem": "HIP 58412",
                    "timestamp": "2026-06-07T21:10:39Z",
                    "Items": [
                        {
                            "Name": "$gold_name;",
                            "Name_Localised": "Gold",
                            "BuyPrice": 9000,
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )

        self.app._handle_event(
            {"event": "Market", "MarketID": 3228, "timestamp": "2026-06-07T21:10:39Z"}
        )

        markets = load_recent_markets(self.app._config.control_room.recent_markets_file)
        self.assertEqual(
            [(m.market_id, m.station, m.station_type) for m in markets],
            [(3228, "Pawelczyk Dock", "Coriolis")],
        )
        self.assertEqual(markets[0].items[0]["Name_Localised"], "Gold")

    def test_jumps_and_docking_record_station_facts_live_and_from_the_latest_log(
        self,
    ) -> None:
        from edcr.eddn.messages import StationInfo, SystemPosition

        journal_dir = Path(self.tmpdir.name)
        (journal_dir / "Journal.240101000000.01.log").write_text(
            json.dumps(
                {
                    "event": "FSDJump",
                    "timestamp": "2026-11-10T10:00:00Z",
                    "StarSystem": "HIP 58412",
                    "SystemAddress": 7,
                    "StarPos": [1.5, 2.0, -3.0],
                }
            )
            + "\n",
            encoding="utf-8",
        )

        self.app._bootstrap_ship_state()
        self.app._handle_event(
            {
                "event": "Docked",
                "timestamp": "2026-11-10T10:05:00Z",
                "MarketID": 3228,
                "StationName": "Pawelczyk Dock",
                "StationType": "Coriolis",
                "StarSystem": "HIP 58412",
                "SystemAddress": 7,
                "DistFromStarLS": 1234.5,
            }
        )
        self.app._handle_event(
            {"event": "Undocked", "timestamp": "2026-11-10T10:09:00Z"}
        )

        system, station = self.app.station_facts
        self.assertIsInstance(system, SystemPosition)
        self.assertEqual((system.name, system.x), ("HIP 58412", 1.5))
        self.assertIsInstance(station, StationInfo)
        self.assertEqual(
            (station.market_id, station.dist_ls, station.type),
            (3228, 1234.5, "Coriolis"),
        )

    def test_load_market_json_does_not_seed_when_not_in_station(self) -> None:
        journal_dir = Path(self.tmpdir.name)
        (journal_dir / "Journal.240101000000.01.log").write_text(
            json.dumps({"event": "SupercruiseEntry"}) + "\n",
            encoding="utf-8",
        )
        (journal_dir / "Market.json").write_text(
            json.dumps(
                {
                    "StationName": "Pawelczyk Dock",
                    "StarSystem": "HIP 58412",
                    "timestamp": "2026-06-07T21:10:39Z",
                    "Items": [],
                }
            ),
            encoding="utf-8",
        )

        self.app._bootstrap_ship_state()
        self.app._load_market_json()

        self.assertFalse(self.app._ship.station)

    def test_handle_event_syncs_commander_name_into_tts(self) -> None:
        self.app._tts = _FakeTTS()

        self.app._handle_event({"event": "Commander", "Name": "VRYAE"})

        self.assertEqual(self.app._ship.commander, "VRYAE")
        self.assertEqual(self.app._tts.commander_name, "VRYAE")


class HaulStatsCommandTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.app = _HarnessApp(_make_context(Path(self.directory.name)))
        self.path = self.app._config.control_room.haul_runs_file

    def test_missing_and_empty_file_report_no_runs(self):
        self.app._dispatch_command("stats")
        self.assertIn("no haul runs recorded yet", "\n".join(self.app.logged))
        self.path.write_text("", encoding="utf-8")
        self.app.logged.clear()
        self.app._dispatch_command("stats all")
        self.assertIn("no haul runs recorded yet", "\n".join(self.app.logged))

    def test_stats_includes_journal_trades_when_no_runs_were_recorded(self):
        from datetime import datetime

        from edcr.control_room.commands import cmd_stats

        path = Path(self.directory.name) / "Journal.2026-11-01T100000.01.log"
        path.write_text(
            json.dumps(
                {
                    "event": "MarketSell",
                    "timestamp": "2026-11-01T10:00:00Z",
                    "Type": "gold",
                    "Count": 2,
                    "TotalSale": 50,
                    "AvgPricePaid": 10,
                }
            )
            + "\n"
        )
        cmd_stats(self.app, "all", now=datetime(2026, 11, 2, tzinfo=UTC))
        output = "\n".join(self.app.logged)
        self.assertIn("no haul runs recorded yet", output)
        self.assertIn("All trading (journal)", output)
        self.assertIn("sell margin 30 CR", output)
        self.app._journal_dir = None
        self.app.logged.clear()
        cmd_stats(self.app, "all", now=datetime(2026, 11, 2, tzinfo=UTC))
        self.assertIn(
            "[dim]All trading (journal): unavailable", "\n".join(self.app.logged)
        )

    def test_usage_and_help_are_available(self):
        self.app._dispatch_command("stats yesterday")
        self.assertTrue(any("[yellow]Usage: stats" in line for line in self.app.logged))
        self.app._dispatch_command("help stats")
        self.assertIn("completed runs only", "\n".join(self.app.logged))

    def test_populated_summary_keeps_aborted_and_expected_values_separate(self):
        from datetime import datetime

        from edcr.control_room.commands import cmd_stats

        rows = [
            dict(
                schema=1,
                kind="two_way",
                status=status,
                started_at="2026-11-01T10:00:00Z",
                ended_at=(
                    "2026-11-01T11:00:00Z"
                    if status == "completed"
                    else "2026-11-01T12:00:00Z"
                ),
                cost=100,
                revenue=revenue,
                duration_s=3600,
                expected_profit=50,
                route={"station_1": "[red]Alpha", "station_2": "Beta"},
                legs=[],
            )
            for status, revenue in (("completed", 150), ("aborted", 0))
        ]
        self.path.write_text(
            "\n".join(json.dumps(row) for row in rows) + "\ninvalid\n", encoding="utf-8"
        )
        cmd_stats(self.app, "all", now=datetime(2026, 11, 2, tzinfo=UTC))
        output = "\n".join(self.app.logged)
        for expected in (
            "Completed: 1 runs | profit 50 CR",
            "Operator aborts: 1 runs | realized profit -100 CR",
            "Routine failures: 0 runs",
            "All-in: profit -50 CR",
            "Expected vs actual (1 completed runs)",
            "Skipped 1",
        ):
            self.assertIn(expected, output)
        self.assertIn(r"\[red]Alpha", output)


if __name__ == "__main__":
    unittest.main()

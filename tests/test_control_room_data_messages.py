from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace

from edcr.config import PiperVoiceConfig
from edcr.control_room.dependencies import LocalControlRoomDataSource
from edcr.control_room.models import HaulStats, MarketData, RuntimeUIState, ShipState
from edcr.control_room.protocol.data_messages import (
    CONTROL_ROOM_HYDRATE,
    DATA_MESSAGE_SCHEMA,
    DATA_MESSAGE_VERSION,
    data_read_model_from_message,
    hydrate_message,
    is_control_room_data_message,
)
from edcr.control_room.protocol.events import ActivityLogEntry
from edcr.control_room_state import ControlRoomState
from edcr.inara.trade_routes import TradeRoute


class ControlRoomDataMessagesTests(unittest.TestCase):
    def test_hydrate_message_wraps_data_source_read_model(self) -> None:
        app = SimpleNamespace(
            _ship=ShipState(system="Sol", max_jump_range_ly=31.42),
            _market=MarketData(station="Galileo", market_id=3229359104),
            _haul_stats=HaulStats(
                station_1="Galileo",
                completed_runs=3,
                cargo_moved_t=156,
                session_started_at=50.0,
                active=True,
                current_run_started_at=75.0,
                clean_run_active=True,
                expected_profit_per_trip=43_100_000,
                expected_profit_per_trip_text="43.1m",
                last_run_profit_delta=1_200_000,
            ),
            _saved_state=ControlRoomState(),
            _config=SimpleNamespace(
                control_room=SimpleNamespace(history_limit=20, home_system="Achenar"),
                runtime=SimpleNamespace(platform="macos"),
            ),
            _protocol_activity_log=[
                ActivityLogEntry(
                    entry_id="activity-1",
                    timestamp="2026-07-04T08:00:00Z",
                    message_text="Starting haul loop.",
                    severity="info",
                )
            ],
            _runtime_state=RuntimeUIState(
                routine_active=True,
                active_routine_name="haul",
                haul_phase="transit",
                haul_phase_station_index=2,
            ),
            _trade_routes=SimpleNamespace(
                routes=[
                    TradeRoute(
                        index=3,
                        from_station="Galileo",
                        from_system="Sol",
                        to_station="Irkutsk",
                        to_system="Alioth",
                        source_buy_commodity="Agronomic Treatment",
                        from_supply="52,113",
                        to_demand="96,431",
                        from_manual_landing=True,
                    )
                ]
            ),
            _trade_route_picker_state=SimpleNamespace(selected_route_index=3),
            _current_version="1.2.3",
            _current_commit="abc1234",
            _tts=SimpleNamespace(
                speech_on=True,
                piper_voice=PiperVoiceConfig(
                    executable=Path("piper"),
                    model=Path("voices") / "cori" / "en_GB-cori-high.onnx",
                    length_scale=0.9,
                ),
                phrase_presets=lambda: {
                    "haul_paused": "Jameson, haul paused at station {station_index}."
                },
            ),
            _ctx=SimpleNamespace(
                journal=SimpleNamespace(cli_source_status=lambda: "configured"),
                bindings=SimpleNamespace(cli_source_status=lambda: "configured"),
                binding_lookup=None,
            ),
            _time_fn=lambda: 125.0,
        )

        message = hydrate_message(LocalControlRoomDataSource(app).current())

        self.assertEqual(message["schema"], DATA_MESSAGE_SCHEMA)
        self.assertEqual(message["version"], DATA_MESSAGE_VERSION)
        self.assertEqual(message["message_type"], CONTROL_ROOM_HYDRATE)
        self.assertTrue(is_control_room_data_message(message))
        self.assertEqual(message["payload"]["ship"]["system"], "Sol")
        self.assertEqual(message["payload"]["ship"]["max_jump_range_ly"], 31.42)
        self.assertEqual(message["payload"]["home_system"], "Achenar")
        self.assertEqual(message["payload"]["market"]["station"], "Galileo")
        self.assertEqual(message["payload"]["market"]["market_id"], 3229359104)
        self.assertEqual(message["payload"]["haul_session"]["completed_runs"], 3)
        self.assertEqual(message["payload"]["haul_session"]["cargo_moved_t"], 156)
        self.assertIsNone(message["payload"]["haul_session"]["session_started_at"])
        self.assertEqual(message["payload"]["haul_session"]["session_elapsed_s"], 75.0)
        self.assertIsNone(message["payload"]["haul_session"]["current_run_started_at"])
        self.assertEqual(
            message["payload"]["haul_session"]["current_run_elapsed_s"], 50.0
        )
        self.assertEqual(
            message["payload"]["haul_session"]["expected_profit_per_trip"], 43_100_000
        )
        self.assertEqual(
            message["payload"]["haul_session"]["expected_profit_per_trip_text"], "43.1m"
        )
        self.assertEqual(
            message["payload"]["haul_session"]["last_run_profit_delta"], 1_200_000
        )
        self.assertEqual(message["payload"]["routine"]["haul_phase"], "transit")
        self.assertEqual(message["payload"]["routine"]["haul_phase_station_index"], 2)
        self.assertEqual(
            message["payload"]["selected_trade_route"]["from_station"], "Galileo"
        )
        self.assertIsNone(message["payload"]["running_trade_route"])
        self.assertEqual(
            message["payload"]["activity_log"]["entries"][0]["message_text"],
            "Starting haul loop.",
        )
        self.assertEqual(message["payload"]["voice"]["voice"], "en_GB-cori-high")
        self.assertEqual(message["payload"]["voice"]["voices"], ("en_GB-cori-high",))
        self.assertEqual(message["payload"]["voice"]["settings"]["length_scale"], 0.9)
        self.assertEqual(message["payload"]["voice"]["settings"]["noise_scale"], 0.667)
        self.assertNotIn("prompt_state", message["payload"])
        self.assertNotIn("replay_browser", message["payload"])

        parsed = data_read_model_from_message(message)

        self.assertEqual(parsed.ship.system, "Sol")
        self.assertEqual(parsed.ship.max_jump_range_ly, 31.42)
        self.assertEqual(parsed.home_system, "Achenar")
        self.assertEqual(parsed.market.station, "Galileo")
        self.assertEqual(parsed.market.market_id, 3229359104)
        self.assertEqual(parsed.haul_session.completed_runs, 3)
        self.assertEqual(parsed.haul_session.cargo_moved_t, 156)
        self.assertIsNone(parsed.haul_session.session_started_at)
        self.assertEqual(parsed.haul_session.session_elapsed_s, 75.0)
        self.assertEqual(parsed.haul_session.expected_profit_per_trip, 43_100_000)
        self.assertEqual(parsed.haul_session.expected_profit_per_trip_text, "43.1m")
        self.assertEqual(parsed.haul_session.last_run_profit_delta, 1_200_000)
        self.assertEqual(parsed.routine.haul_phase, "transit")
        self.assertEqual(parsed.routine.haul_phase_station_index, 2)
        self.assertEqual(
            parsed.activity_log.entries[0].message_text, "Starting haul loop."
        )
        self.assertIsNotNone(parsed.selected_trade_route)
        self.assertEqual(parsed.selected_trade_route.to_system, "Alioth")
        self.assertEqual(parsed.selected_trade_route.from_supply, "52,113")
        self.assertEqual(parsed.selected_trade_route.to_demand, "96,431")
        self.assertTrue(parsed.selected_trade_route.from_manual_landing)
        self.assertFalse(parsed.selected_trade_route.to_manual_landing)
        self.assertTrue(parsed.voice.piper)
        self.assertEqual(parsed.voice.settings["volume"], 1.0)
        self.assertEqual(
            parsed.voice.phrase_presets["haul_paused"],
            "Jameson, haul paused at station {station_index}.",
        )

from __future__ import annotations

import unittest

from edcr.control_room import prompts as control_room_prompts
from edcr.control_room.models import (
    PromptState,
)


def setUpModule() -> None:
    from tests.fixtures.timezone import use_utc_timezone

    use_utc_timezone("edcr.control_room.core")


class ControlRoomPromptStateTests(unittest.TestCase):
    def test_advance_haul_prompt_progresses_from_station_1_buying_to_station_1(
        self,
    ) -> None:
        prompt_state = PromptState(
            haul_params={"station_1_buying": ""},
            haul_prompt_defaults={"station_1": "Jameson Memorial"},
            haul_prompt_step="station_1_buying",
        )

        transition = control_room_prompts.advance_haul_prompt(
            prompt_state,
            "Gold",
            current_station="Jameson Memorial",
            current_system="Sol",
            configured_galaxy_map_settle_default=2.0,
            configured_dock_timeout_default=1200.0,
            default_placeholder="cmd...",
            render_error=lambda key, **kwargs: key,
            parse_optional_nonnegative_float=lambda raw, default, label: default,
        )

        self.assertEqual(prompt_state.haul_prompt_step, "station_1")
        self.assertEqual(prompt_state.haul_params["station_1_buying"], "Gold")
        self.assertEqual(
            transition.log_lines,
            (
                "  Station 1 buying: [cyan]Gold[/]",
                "[dim]Station 1 name? (Enter = Jameson Memorial)[/]",
            ),
        )
        assert transition.ui_state is not None
        self.assertEqual(
            transition.ui_state.placeholder, "station 1 (Enter = Jameson Memorial)..."
        )
        self.assertEqual(transition.ui_state.value, "Jameson Memorial")

    def test_advance_haul_prompt_rejects_missing_station_2_name(self) -> None:
        prompt_state = PromptState(
            haul_params={},
            haul_prompt_defaults={},
            haul_prompt_step="station_2",
        )

        transition = control_room_prompts.advance_haul_prompt(
            prompt_state,
            "",
            current_station="Jameson Memorial",
            current_system="Sol",
            configured_galaxy_map_settle_default=2.0,
            configured_dock_timeout_default=1200.0,
            default_placeholder="cmd...",
            render_error=lambda key, **kwargs: key,
            parse_optional_nonnegative_float=lambda raw, default, label: default,
        )

        self.assertEqual(prompt_state.haul_prompt_step, "station_2")
        self.assertEqual(
            transition.log_lines,
            ("[red]station_2_name_required[/]",),
        )
        self.assertIsNone(transition.ui_state)

    def test_advance_haul_prompt_finishes_and_requests_dispatch(self) -> None:
        prompt_state = PromptState(
            haul_params={"dock_timeout": ""},
            haul_prompt_defaults={"dock_timeout": "1200.0"},
            haul_prompt_step="dock_timeout",
            haul_prompt_raw_command="haul gold",
            haul_prompt_skip_delay=True,
        )

        transition = control_room_prompts.advance_haul_prompt(
            prompt_state,
            "",
            current_station="Jameson Memorial",
            current_system="Sol",
            configured_galaxy_map_settle_default=2.0,
            configured_dock_timeout_default=1200.0,
            default_placeholder="cmd...",
            render_error=lambda key, **kwargs: key,
            parse_optional_nonnegative_float=lambda raw, default, label: default,
        )

        self.assertEqual(prompt_state.haul_prompt_step, "")
        self.assertEqual(prompt_state.haul_prompt_defaults, {})
        self.assertEqual(prompt_state.haul_params["dock_timeout"], "1200.0")
        self.assertTrue(transition.launch_haul_loop)
        self.assertTrue(transition.skip_delay)
        self.assertEqual(transition.raw_command, "haul gold")
        assert transition.ui_state is not None
        self.assertEqual(transition.ui_state.placeholder, "cmd...")

    def test_begin_haul_prompt_uses_explicit_prompt_state(self) -> None:
        prompt_state = PromptState()

        ui_state = control_room_prompts.begin_haul_prompt(
            prompt_state,
            commodity="Gold",
            prompt_for_commodity=True,
            haul_prompt_defaults={
                "station_1_buying": "Aluminium",
                "route_profit_per_trip": "17,435,380 Cr",
            },
            current_station="Jameson Memorial",
            raw_command="haul gold",
            skip_delay=False,
        )

        self.assertEqual(prompt_state.haul_prompt_step, "station_1_buying")
        self.assertEqual(prompt_state.haul_params["station_1_buying"], "Gold")
        self.assertEqual(
            prompt_state.haul_params["route_profit_per_trip"], "17,435,380 Cr"
        )
        self.assertEqual(prompt_state.haul_prompt_raw_command, "haul gold")
        self.assertEqual(
            ui_state.placeholder, "station 1 buying (Enter = Aluminium)..."
        )
        self.assertEqual(ui_state.value, "Aluminium")

    def test_resolve_haul_confirm_prompt_updates_prompt_state(self) -> None:
        prompt_state = PromptState(
            haul_params={},
            haul_confirm_buy_station="Jameson Memorial",
            haul_prompt_raw_command="haul gold",
            haul_prompt_skip_delay=True,
        )

        resolution = control_room_prompts.resolve_haul_confirm_prompt(prompt_state, "")

        self.assertIsNotNone(resolution)
        assert resolution is not None
        self.assertTrue(resolution.launch_haul_loop)
        self.assertEqual(resolution.station_1, "Jameson Memorial")
        self.assertEqual(prompt_state.haul_params["station_1"], "Jameson Memorial")
        self.assertEqual(prompt_state.haul_confirm_buy_station, "")

    def test_clear_haul_prompt_resets_prompt_state(self) -> None:
        prompt_state = PromptState(
            haul_params={"station_1_buying": "Gold"},
            haul_prompt_defaults={"station_1": "Jameson Memorial"},
            haul_prompt_step="station_1",
            haul_prompt_raw_command="haul gold",
            haul_prompt_skip_delay=True,
        )

        control_room_prompts.clear_haul_prompt(prompt_state)

        self.assertEqual(prompt_state.haul_params, {})
        self.assertEqual(prompt_state.haul_prompt_defaults, {})
        self.assertEqual(prompt_state.haul_prompt_step, "")
        self.assertEqual(prompt_state.haul_prompt_raw_command, "")
        self.assertFalse(prompt_state.haul_prompt_skip_delay)

    def test_begin_and_resolve_destination_prompt_use_explicit_prompt_state(
        self,
    ) -> None:
        prompt_state = PromptState()

        default_settle = control_room_prompts.begin_destination_prompt(
            prompt_state,
            configured_settle_default=2.0,
            destination="Achenar",
            skip_delay=True,
        )

        self.assertEqual(default_settle, 2.0)
        self.assertEqual(prompt_state.dest_prompt_destination, "Achenar")
        self.assertEqual(prompt_state.dest_prompt_raw_command, "!dest Achenar")
        self.assertTrue(prompt_state.dest_prompt_skip_delay)

        dispatch = control_room_prompts.resolve_destination_prompt_submission(
            prompt_state,
            "",
            parse_optional_nonnegative_float=lambda raw, default, label: default,
        )

        self.assertIsNotNone(dispatch)
        assert dispatch is not None
        self.assertEqual(dispatch.destination, "Achenar")
        self.assertEqual(dispatch.galaxy_map_settle, 2.0)
        self.assertTrue(dispatch.skip_delay)
        self.assertEqual(dispatch.raw_command, "!dest Achenar")
        self.assertEqual(prompt_state.dest_prompt_destination, "")
        self.assertIsNone(prompt_state.dest_prompt_settle_default)
        self.assertEqual(prompt_state.dest_prompt_raw_command, "")
        self.assertFalse(prompt_state.dest_prompt_skip_delay)

    def test_invalid_destination_prompt_submission_preserves_prompt_state(self) -> None:
        prompt_state = PromptState(
            dest_prompt_destination="Sol",
            dest_prompt_settle_default=2.0,
            dest_prompt_raw_command="dest Sol",
        )

        dispatch = control_room_prompts.resolve_destination_prompt_submission(
            prompt_state,
            "bad-number",
            parse_optional_nonnegative_float=lambda raw, default, label: None,
        )

        self.assertIsNone(dispatch)
        self.assertEqual(prompt_state.dest_prompt_destination, "Sol")
        self.assertEqual(prompt_state.dest_prompt_settle_default, 2.0)
        self.assertEqual(prompt_state.dest_prompt_raw_command, "dest Sol")


if __name__ == "__main__":
    unittest.main()

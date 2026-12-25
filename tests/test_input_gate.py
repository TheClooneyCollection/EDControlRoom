import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import CodeType, FunctionType
from unittest.mock import Mock

from edcr.binding_lookup import BindingLookup, BindingLookupResult, NormalizedBinding
from edcr.control_room import (
    routines_haul,
    routines_movement,
    routines_nav,
    routines_spansh,
    routines_station,
    routines_trade,
    routines_travel,
)
from edcr.control_room.input_gate import (
    INPUT_WARNING_VERSION,
    ROUTINE_ACTIONS,
    BindingsMissing,
    InputAckRequired,
    check_input,
)
from edcr.control_room.server.host import HeadlessControlRoomHost
from edcr.control_room_state import load_control_room_state
from edcr.ship_controls import DEFAULT_SHIP_CONTROL_ACTIONS, ShipControls
from edcr.tts import NullSpeechBackend
from tests.builders import FakeVersionSource, make_runtime_context
from tests.fakes import write_text_plain


def input_host(directory: Path) -> HeadlessControlRoomHost:
    return HeadlessControlRoomHost(
        make_runtime_context(directory),
        speech_backend=NullSpeechBackend(),
        version_source=FakeVersionSource(),
        record_station_facts=lambda updates: None,
        write_state_file=write_text_plain,
    )


def lookup_for(*routines: str) -> BindingLookup:
    return BindingLookup(
        {
            action: BindingLookupResult(action, "ok", NormalizedBinding("a"))
            for name in routines
            for action in ROUTINE_ACTIONS[name]
        }
    )


class InputGateTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.host = input_host(Path(temp.name))
        self.addCleanup(self.host.close)

    def test_raw_and_structured_commands_stop_before_backend_except_tracking(self):
        host = self.host
        host._backend = Mock()
        for raw in (
            "! Dock",
            "undock",
            "jump",
            "escape",
            "boost",
            "buy Gold",
            "sell all",
            "travel Sol",
            "home",
            "dest Sol",
            "set_dest Sol",
            "mult",
            "multi_leg_haul",
            "haul",
        ):
            with self.subTest(raw=raw), self.assertRaises(InputAckRequired):
                host.submit_input(raw)
        for call in (
            lambda: host.dispatch_destination("Sol", 1),
            lambda: host.dispatch_travel(system="Sol"),
            lambda: host.dispatch_haul_loop(params={}),
            lambda: host.dispatch_multi_leg_haul(source="{}"),
            lambda: host.dispatch_mission_route(stops=[]),
            lambda: host.dispatch_spansh_route(route=Mock()),
        ):
            with self.assertRaises(InputAckRequired):
                call()
        self.assertFalse(host._backend.mock_calls)
        for raw in ("haul track", "!HAUL Track Sol", "home set Sol"):
            host.submit_input(raw)
        host._backend.submit_input.assert_called_once_with("home set Sol")
        host.dispatch_haul_loop(params={"mode": "track"})
        host._backend.dispatch_haul_loop.assert_called_once()

    def test_home_requires_destination_bindings(self):
        self.host.ack_input(INPUT_WARNING_VERSION)
        with self.assertRaises(BindingsMissing) as error:
            self.host.submit_input("!home")
        self.assertEqual(error.exception.payload["routine"], "dest")

    def test_warning_matches_readme(self):
        # Bump INPUT_WARNING_VERSION on any wording change so users acknowledge it again.
        readme = (Path(__file__).resolve().parents[1] / "README.md").read_text(
            encoding="utf-8"
        )
        block = readme.split("> [!WARNING]\n", 1)[1].split("\n\n", 1)[0]
        warning = self.host.dependencies.data_source.current().input_warning
        bullets = list(warning["bullets"])
        bullets[1] += " [{text}]({url})".format(**warning["link"])
        self.assertEqual(
            block.splitlines(),
            [
                f"> **{warning['title']}**",
                ">",
                f"> {warning['lead']}",
                ">",
                *(f"> - {bullet}" for bullet in bullets),
                ">",
                f"> {warning['footnote']}",
            ],
        )

    def test_previous_warning_requires_new_ack_and_matches_error(self):
        self.host._saved_state.input_ack_version = 1
        with self.assertRaises(InputAckRequired) as error:
            self.host.submit_input("boost")
        warning = error.exception.payload["warning"]
        self.assertEqual(
            set(warning), {"version", "title", "lead", "bullets", "link", "footnote"}
        )
        self.assertGreater(warning["version"], 1)
        self.assertEqual(len(warning["bullets"]), 4)
        self.assertEqual(set(warning["link"]), {"text", "url"})
        self.assertEqual(
            self.host.dependencies.data_source.current().input_warning,
            {**warning, "acked": False},
        )
        self.assertEqual(
            self.host.ack_input(warning["version"])["input_warning"],
            {**warning, "acked": True},
        )

    def test_failed_write_keeps_input_blocked(self):
        host = self.host
        host._write_state_file = Mock(side_effect=OSError("disk full"))
        with self.assertRaises(OSError):
            host.ack_input(INPUT_WARNING_VERSION)
        with self.assertRaises(InputAckRequired):
            host.submit_input("boost")

    def test_ack_is_versioned_and_durable(self):
        host = self.host
        for version in (
            True,
            None,
            1,
            str(INPUT_WARNING_VERSION),
            INPUT_WARNING_VERSION + 1,
        ):
            with self.assertRaises(InputAckRequired):
                host.ack_input(version)
        self.assertFalse(host.dependencies.data_source.current().input_warning["acked"])
        self.assertTrue(host.ack_input(INPUT_WARNING_VERSION)["input_warning"]["acked"])
        saved = load_control_room_state(host._state_path)
        self.assertEqual(saved.input_ack_version, INPUT_WARNING_VERSION)
        with self.assertRaises(InputAckRequired):
            check_input("boost", saved.input_ack_version - 1, None)

    def test_only_binding_issues_for_this_routine(self):
        check_input("boost", INPUT_WARNING_VERSION, lookup_for("boost"))
        lookup = BindingLookup(
            {
                "SetSpeed100": BindingLookupResult(
                    "SetSpeed100", "unsupported", reason="unsupported key"
                )
            }
        )
        with self.assertRaises(BindingsMissing) as error:
            check_input("escape", INPUT_WARNING_VERSION, lookup)
        self.assertEqual(
            [item["action"] for item in error.exception.payload["missing"]],
            ["SetSpeed100", "UseBoostJuice"],
        )
        self.assertEqual(
            error.exception.payload["missing"][0]["reason"], "unsupported key"
        )

    def test_routine_control_calls_are_declared(self):
        # Follow routine helpers, including methods passed as callbacks, without
        # exercising a live game or depending on one particular journal path.
        actions = {
            name: action
            for name, method in vars(ShipControls).items()
            if isinstance(method, FunctionType)
            and "dispatch_action" in method.__code__.co_names
            for action in method.__code__.co_consts
            if isinstance(action, str) and action in DEFAULT_SHIP_CONTROL_ACTIONS
        }
        roots = {
            "dock": routines_station.cmd_dock,
            "undock": routines_station.cmd_undock,
            "boost": routines_movement.cmd_boost,
            "jump": routines_movement.cmd_jump,
            "escape": routines_movement.cmd_escape,
            "buy": routines_trade.cmd_buy,
            "sell": routines_trade.cmd_sell,
            "dest": routines_nav.dispatch_dest,
            "haul": routines_haul.dispatch_haul_loop,
            "multi_leg_haul": routines_haul.dispatch_multi_leg_haul,
            "travel": routines_travel.dispatch_travel,
            "mission_route": routines_travel.dispatch_mission_route,
            "spansh_route": routines_spansh.dispatch_spansh_route,
        }
        self.assertEqual(roots.keys(), ROUTINE_ACTIONS.keys())

        def actions_used(entry):
            visited = set()
            tapped = set()

            def walk(code, namespace):
                if code in visited:
                    return
                visited.add(code)
                for nested in code.co_consts:
                    if isinstance(nested, CodeType):
                        walk(nested, namespace)
                for name in code.co_names:
                    if name in actions:
                        tapped.add(actions[name])
                    value = namespace.get(name)
                    # Two-way haul dispatches its phases via a function table.
                    for fn in value.values() if isinstance(value, dict) else (value,):
                        if isinstance(fn, FunctionType) and fn.__module__.startswith(
                            ("edcr.routines.", "edcr.control_room.routines_")
                        ):
                            walk(fn.__code__, fn.__globals__)

            walk(entry.__code__, entry.__globals__)
            return tapped

        for routine, entry in roots.items():
            tapped = actions_used(entry)
            self.assertTrue(tapped, routine)
            self.assertLessEqual(tapped, ROUTINE_ACTIONS[routine], routine)
            self.assertLessEqual(
                ROUTINE_ACTIONS[routine], set(DEFAULT_SHIP_CONTROL_ACTIONS)
            )

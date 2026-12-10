import unittest
from collections import OrderedDict
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock, patch

from edcr import destination_distances as distances
from edcr import system_coordinates as coordinates
from edcr.background_refresh import BackgroundRefresh
from edcr.routines.docking import _undock_until_undocked
from tests.fakes import FakeShipControls, FakeWatcher


class MissionBackgroundTests(unittest.TestCase):
    def test_cached_reads_return_while_external_lookup_is_blocked(self):
        for module, cached, resolve, args, value in (
            (
                coordinates,
                coordinates.cached_system_coordinates,
                "missing_system_coordinates",
                ["Sol"],
                {"sol": (float("inf"), {"x": 0.0, "y": 0.0, "z": 0.0})},
            ),
            (
                distances,
                distances.cached_destination_distances,
                "missing_destination_distances",
                [("Sol", "Port", "stations")],
                {("sol", "stations"): (float("inf"), {"port": 12.0})},
            ),
        ):
            with self.subTest(module=module.__name__):
                entered, release = Event(), Event()
                background = BackgroundRefresh()

                def blocked(
                    _, entered=entered, release=release, module=module, value=value
                ):
                    entered.set()
                    release.wait(2)
                    module._SNAPSHOT = value

                with (
                    patch.object(module, "_SNAPSHOT", {}),
                    patch.object(module, "_BACKGROUND", background),
                    patch.object(module, resolve, side_effect=blocked) as lookup,
                ):
                    try:
                        self.assertEqual(cached(args), {})
                        self.assertTrue(entered.wait(1))
                        self.assertEqual(cached(args), {})
                        lookup.assert_called_once()
                    finally:
                        release.set()
                        self.assertTrue(background._busy.acquire(timeout=1))
                        background._busy.release()
                    self.assertTrue(cached(args))
                    lookup.assert_called_once()

    def test_lru_eviction_keeps_recently_read_entries(self):
        cache = OrderedDict(
            (str(i), (float("inf"), {"x": 0.0, "y": 0.0, "z": 0.0})) for i in range(512)
        )
        response = Mock()
        response.json.return_value = [
            {"name": "new", "coords": {"x": 1, "y": 2, "z": 3}}
        ]
        with (
            patch.object(coordinates, "_CACHE", cache),
            patch.object(coordinates, "_SNAPSHOT", {}),
            patch.object(coordinates.httpx, "get", return_value=response),
        ):
            coordinates.missing_system_coordinates(["0"])
            coordinates.missing_system_coordinates(["new"])
            self.assertEqual(len(cache), 512)
            self.assertIn("0", cache)
            self.assertNotIn("1", cache)
        cache = OrderedDict(
            ((str(i), "stations"), (float("inf"), {"port": 1.0})) for i in range(256)
        )
        with (
            patch.object(distances, "_CACHE", cache),
            patch.object(distances, "_SNAPSHOT", {}),
            patch.object(distances, "_fetch_distances", return_value={"port": 2.0}),
        ):
            distances.missing_destination_distances([("0", "Port", "stations")])
            distances.missing_destination_distances([("new", "Port", "stations")])
            self.assertEqual(len(cache), 256)
            self.assertIn(("0", "stations"), cache)
            self.assertNotIn(("1", "stations"), cache)

    def test_launch_rereads_focus_after_pause_boundary(self):
        controls = FakeShipControls()
        focus = 0
        reads = 0

        def status():
            nonlocal reads
            reads += 1
            return SimpleNamespace(gui_focus=focus, flags=SimpleNamespace(docked=True))

        def sleeper(delay):
            nonlocal focus
            # Simulate the pilot changing focus during the pause before Select.
            if delay == 0 and reads >= 2:
                focus = 6

        result, _ = _undock_until_undocked(
            controls,
            FakeWatcher([]),
            read_status_fn=status,
            sleeper=sleeper,
            progress_fn=lambda _: None,
            step_delay_s=0,
        )
        self.assertEqual(result.dispatch.status, "error")
        self.assertNotIn("UI_Select", [call["action"] for call in controls.calls])

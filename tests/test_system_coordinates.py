import unittest
from collections import OrderedDict
from unittest.mock import Mock, patch

import httpx

from edcr.system_coordinates import missing_system_coordinates


class SystemCoordinateTests(unittest.TestCase):
    def test_batches_and_caches_known_and_unknown_systems(self):
        response = Mock()
        response.json.return_value = [
            {"name": "Sol", "coords": {"x": 0, "y": 0, "z": 0}},
            {"name": "Broken", "coords": {"x": True, "y": 1, "z": 2}},
        ]
        with (
            patch("edcr.system_coordinates._CACHE", OrderedDict()),
            patch("edcr.system_coordinates.httpx.get", return_value=response) as get,
        ):
            self.assertEqual(
                missing_system_coordinates(["Sol", "Unknown", "Broken"]),
                {"sol": {"x": 0.0, "y": 0.0, "z": 0.0}},
            )
            self.assertEqual(missing_system_coordinates(["SOL"])["sol"]["x"], 0)
            self.assertEqual(missing_system_coordinates(["Unknown"]), {})
            get.assert_called_once()
            self.assertIn(("systemName[]", "sol"), get.call_args.kwargs["params"])

    def test_api_failure_is_missing_and_retries_after_backoff(self):
        with (
            patch("edcr.system_coordinates._CACHE", OrderedDict()),
            patch("edcr.system_coordinates.time.monotonic", side_effect=[0, 1, 301]),
            patch(
                "edcr.system_coordinates.httpx.get",
                side_effect=httpx.ConnectError("offline"),
            ) as get,
        ):
            for _ in range(3):
                self.assertEqual(missing_system_coordinates(["Sol"]), {})
            self.assertEqual(get.call_count, 2)

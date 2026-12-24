import unittest
from collections import OrderedDict
from unittest.mock import patch

import httpx

from edcr import neutron_stars as stars


class NeutronStarTests(unittest.TestCase):
    def test_primary_and_secondary_neutron_stars_but_not_white_dwarfs(self):
        for main in (True, False):
            with (
                self.subTest(main=main),
                patch.object(stars.ssl, "create_default_context"),
                patch.object(stars.httpx, "get") as get,
            ):
                get.return_value.json.return_value = {
                    "name": "Example",
                    "bodies": [
                        {"type": "Star", "subType": "G (White-Yellow) Star"},
                        {"type": "Star", "subType": "Neutron Star", "isMainStar": main},
                    ],
                }
                self.assertTrue(stars._fetch("example"))
                get.return_value.json.return_value["bodies"][1]["subType"] = (
                    "White Dwarf"
                )
                self.assertFalse(stars._fetch("example"))

    def test_missing_malformed_wrong_system_and_network_failure_stay_unknown(self):
        with (
            patch.object(stars.ssl, "create_default_context"),
            patch.object(stars.httpx, "get") as get,
        ):
            for payload in (
                None,
                [],
                {},
                {"name": "example", "bodies": []},
                {
                    "name": "other",
                    "bodies": [{"type": "Star", "subType": "Neutron Star"}],
                },
            ):
                get.return_value.json.return_value = payload
                self.assertIsNone(stars._fetch("example"))
            get.side_effect = httpx.ConnectError("offline")
            self.assertIsNone(stars._fetch("example"))

    def test_cached_reads_are_nonblocking_and_expired_values_are_not_shown(self):
        with (
            patch.object(
                stars,
                "_SNAPSHOT",
                {"yes": (200, True), "no": (200, False), "old": (99, True)},
            ),
            patch.object(stars.time, "monotonic", return_value=100),
            patch.object(stars, "_BACKGROUND") as background,
        ):
            self.assertEqual(
                stars.cached_neutron_systems([" Yes ", "NO", "old", "missing"]), ["yes"]
            )
            background.start.assert_called_once()

    def test_casefolded_hit_returns_each_browser_spelling(self):
        with patch.object(stars, "_SNAPSHOT", {"strasse": (float("inf"), True)}):
            self.assertEqual(
                stars.cached_neutron_systems(["Straße", "STRASSE", "straße"]),
                ["strasse", "straße"],
            )

    def test_cache_reuses_success_retries_unknown_and_bounds_entries(self):
        cache = OrderedDict((str(i), (200, False)) for i in range(512))
        with (
            patch.object(stars, "_CACHE", cache),
            patch.object(stars, "_SNAPSHOT", {}),
            patch.object(stars.time, "monotonic", return_value=100),
            patch.object(
                stars,
                "_fetch",
                side_effect=lambda name: True if name == "yes" else None,
            ) as fetch,
        ):
            stars._refresh(["0", "yes", "unknown"])
            self.assertEqual(len(cache), 512)
            self.assertIn("0", cache)
            self.assertNotIn("1", cache)
            self.assertEqual(cache["yes"], (86500, True))
            self.assertEqual(cache["unknown"], (400, None))
            fetch.reset_mock()
            stars._refresh(["yes", "unknown"])
            fetch.assert_not_called()
            with patch.object(stars.time, "monotonic", return_value=401):
                stars._refresh(["yes", "unknown"])
            fetch.assert_called_once_with("unknown")

import unittest
from collections import OrderedDict
from unittest.mock import Mock, patch

import httpx

from edcr.destination_distances import missing_destination_distances


class DestinationDistanceTests(unittest.TestCase):
    def setUp(self):
        cache = patch("edcr.destination_distances._CACHE", OrderedDict())
        cache.start()
        self.addCleanup(cache.stop)

    def test_system_lookup_is_reused_for_new_missions_and_case_insensitive(self):
        response = Mock()
        response.json.return_value = {
            "name": "Erne",
            "stations": [
                {"name": "Fisher Orbital", "distanceToArrival": 19.15},
                {"name": "Second Port", "distanceToArrival": 0},
            ],
        }
        with patch(
            "edcr.destination_distances.httpx.get", return_value=response
        ) as get:
            self.assertEqual(
                missing_destination_distances(
                    [
                        ("Erne", "Fisher Orbital", "stations"),
                        ("Erne", "Fisher Orbital", "stations"),
                    ]
                ),
                {"erne\u0000fisher orbital": 19.15},
            )
            self.assertEqual(
                missing_destination_distances([("ERNE", "SECOND PORT", "stations")]),
                {"erne\u0000second port": 0.0},
            )
            self.assertEqual(
                missing_destination_distances([("Erne", "Fisher", "stations")]), {}
            )
            get.assert_called_once()

    def test_body_endpoint_and_invalid_distances(self):
        response = Mock()
        response.json.return_value = {
            "name": "Sol",
            "bodies": [
                {"name": "Earth", "distanceToArrival": 500},
                *[
                    {"name": str(i), "distanceToArrival": value}
                    for i, value in enumerate(
                        [None, True, -1, float("nan"), float("inf"), "12"]
                    )
                ],
            ],
        }
        with patch(
            "edcr.destination_distances.httpx.get", return_value=response
        ) as get:
            destinations = [
                ("Sol", name, "bodies") for name in ["Earth", *map(str, range(6))]
            ]
            self.assertEqual(
                missing_destination_distances(destinations), {"sol\u0000earth": 500.0}
            )
            self.assertTrue(get.call_args.args[0].endswith("/bodies"))

    def test_failure_backoff_and_recovery(self):
        response = Mock()
        response.json.return_value = {
            "name": "Borr",
            "stations": [{"name": "Armstrong City", "distanceToArrival": 1271}],
        }
        with (
            patch(
                "edcr.destination_distances.time.monotonic", side_effect=[0, 10, 301]
            ),
            patch(
                "edcr.destination_distances.httpx.get",
                side_effect=[httpx.ConnectError("offline"), response],
            ) as get,
        ):
            destinations = [("Borr", "Armstrong City", "stations")]
            self.assertEqual(missing_destination_distances(destinations), {})
            self.assertEqual(missing_destination_distances(destinations), {})
            self.assertEqual(
                missing_destination_distances(destinations),
                {"borr\u0000armstrong city": 1271.0},
            )
            self.assertEqual(get.call_count, 2)

    def test_wrong_system_response_does_not_supply_a_distance(self):
        response = Mock()
        response.json.return_value = {
            "name": "Other",
            "stations": [{"name": "Armstrong City", "distanceToArrival": 1271}],
        }
        with patch("edcr.destination_distances.httpx.get", return_value=response):
            self.assertEqual(
                missing_destination_distances([("Borr", "Armstrong City", "stations")]),
                {},
            )

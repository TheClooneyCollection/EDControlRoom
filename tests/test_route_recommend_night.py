import json
import tempfile
import unittest
from pathlib import Path

from edcr.route_recommend_night import NightMode
from tests.shared_loop import TestClient
from tests.test_hub import TOKEN, server


def write_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


class NightModeTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.file = Path(self.dir.name) / "night.json"
        self.hour = [12]
        self.logs = []

    def night(self):
        return NightMode(
            settings_file=self.file,
            local_hour=lambda: self.hour[0],
            write_text=write_text,
            log=self.logs.append,
        )

    def test_on_by_default_and_quiet_from_22_to_9(self):
        night = self.night()
        quiet = []
        for hour in (21, 22, 23, 0, 8, 9):
            self.hour[0] = hour
            quiet.append(night.quiet())
        self.assertEqual(quiet, [False, True, True, True, True, False])
        self.assertEqual(
            night.settings(),
            {"enabled": True, "start_hour": 22, "end_hour": 9, "quiet": False},
        )

    def test_switched_off_speaks_all_night_and_stays_off_after_restart(self):
        self.hour[0] = 23
        self.assertEqual(self.night().update({"enabled": False})["quiet"], False)
        self.assertEqual(
            json.loads(self.file.read_text(encoding="utf-8")), {"enabled": False}
        )
        restarted = self.night()
        self.assertFalse(restarted.quiet())
        self.assertTrue(restarted.update({"enabled": True})["quiet"])

    def test_unreadable_file_keeps_night_mode_on_and_bad_change_is_rejected(self):
        self.file.write_text("{", encoding="utf-8")
        self.hour[0] = 23
        night = self.night()
        self.assertTrue(night.quiet())
        self.assertEqual(len(self.logs), 1)
        with self.assertRaises(ValueError):
            night.update({"enabled": "no"})

    def test_haul_page_reads_and_switches_night_mode_with_the_token(self):
        self.hour[0] = 23
        with TestClient(server(night_mode=self.night())) as client:
            self.assertEqual(client.get("/api/recommend-night").status_code, 401)
            page = {"access_token": TOKEN}
            self.assertTrue(
                client.get("/api/recommend-night", params=page).json()["quiet"]
            )
            self.assertEqual(
                client.post(
                    "/api/recommend-night", params=page, json={"enabled": 1}
                ).status_code,
                400,
            )
            off = client.post(
                "/api/recommend-night", params=page, json={"enabled": False}
            ).json()
            self.assertEqual((off["enabled"], off["quiet"]), (False, False))
        with TestClient(server()) as client:
            self.assertEqual(
                client.get(
                    "/api/recommend-night", params={"access_token": TOKEN}
                ).status_code,
                404,
            )


if __name__ == "__main__":
    unittest.main()

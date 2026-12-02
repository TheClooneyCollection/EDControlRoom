from pathlib import Path
import tempfile
import tomllib
import unittest

from edcr.eddn.service import EddnServiceHolder
from tests.shared_loop import TestClient
from tests.test_hub import TOKEN, rig, server


class Listener:
    def __init__(self):
        self.closed = False

    def status(self):
        return {"listener": {"connected": True}}

    def close(self):
        self.closed = True


class EnableEddnTests(unittest.TestCase):
    def test_enable_persists_and_returns_live_status_and_repeat_preserves_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.toml"
            config.write_text(
                '[eddn]\nenabled = false\nrelay = "keep"\n', encoding="utf-8"
            )
            listeners = []

            def create():
                listener = Listener()
                listeners.append(listener)
                return listener

            holder = EddnServiceHolder(create)
            app = server(
                config_file=config,
                start_eddn=holder.start,
                eddn_status=holder.status,
                hub_side=rig(self).hub_side(),
            )
            with TestClient(app) as client:
                params = {"access_token": TOKEN}
                self.assertFalse(
                    client.get("/api/eddn-status", params=params).json()["enabled"]
                )
                enabled = client.post("/api/eddn", params=params)
                self.assertEqual(enabled.status_code, 200)
                self.assertEqual(
                    enabled.json(),
                    {
                        "enabled": True,
                        "listener": {"connected": True},
                        "database_io": False,
                    },
                )
                self.assertEqual(
                    client.get("/api/eddn-status", params=params).json(), enabled.json()
                )
                self.assertEqual(
                    tomllib.loads(config.read_text())["eddn"],
                    {"enabled": True, "relay": "keep"},
                )
                config.write_text("# already running\n", encoding="utf-8")
                self.assertEqual(
                    client.post("/api/eddn", params=params).json(), enabled.json()
                )
                self.assertEqual(config.read_text(), "# already running\n")
            self.assertEqual(len(listeners), 1)
            holder.close()
            holder.close()
            self.assertTrue(listeners[0].closed)
            self.assertFalse(holder.running())

    def test_auth_peer_and_missing_config_refuse_without_starting(self):
        for options, expected in (({}, 503), ({"peer_link": rig(self).peer}, 409)):
            with (
                self.subTest(expected=expected),
                TestClient(server(**options)) as client,
            ):
                self.assertEqual(client.post("/api/eddn").status_code, 401)
                response = client.post("/api/eddn", params={"access_token": TOKEN})
                self.assertEqual(response.status_code, expected)
                if expected == 409:
                    self.assertIn("enable it on the hub", response.json()["detail"])

    def test_unwritable_config_does_not_start_listener(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            TestClient(server(config_file=Path(tmp))) as client,
        ):
            response = client.post("/api/eddn", params={"access_token": TOKEN})
            self.assertEqual(response.status_code, 500)

    def test_standalone_retries_start_failure_after_saving_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.toml"

            def fail():
                raise OSError("listener unavailable")

            with TestClient(server(config_file=config, start_eddn=fail)) as client:
                response = client.post("/api/eddn", params={"access_token": TOKEN})
                self.assertEqual(response.status_code, 500)
                self.assertIn("listener unavailable", response.json()["detail"])
                self.assertTrue(tomllib.loads(config.read_text())["eddn"]["enabled"])
            holder = EddnServiceHolder(Listener)
            with TestClient(
                server(
                    config_file=config,
                    start_eddn=holder.start,
                    eddn_status=holder.status,
                )
            ) as client:
                self.assertTrue(
                    client.post("/api/eddn", params={"access_token": TOKEN}).json()[
                        "enabled"
                    ]
                )
            holder.close()

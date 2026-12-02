import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from edcr.control_room.server.app import build_observer_server_app
from edcr.control_room.server.auth import SharedAccessTokenAuth
from edcr.control_room.server.broker import InMemoryObserverSessionBroker
from tests.fixtures.eddn import unexpected_eddn_start
from tests.shared_loop import TestClient
from tests.test_control_room_server import _base_data_read_model


class WebAssetTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.root = self.directory / "web"
        (self.root / "lib").mkdir(parents=True)
        patcher = patch("edcr.control_room.server.pages._HAUL_WEB_ASSET_DIR", self.root)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client = self.enterContext(
            TestClient(
                build_observer_server_app(
                    export_market_db=None,
                    import_market_db=None,
                    start_eddn=unexpected_eddn_start,
                    data_provider=_base_data_read_model,
                    command_handler=None,
                    broker=InMemoryObserverSessionBroker(),
                    auth=SharedAccessTokenAuth("secret-token"),
                )
            )
        )

    def test_load_nested_assets_by_extension_and_keep_no_store(self):
        for extension, mime in [
            ("js", "text/javascript"),
            ("mjs", "text/javascript"),
            ("css", "text/css"),
            ("png", "image/png"),
            ("svg", "image/svg+xml"),
        ]:
            with self.subTest(extension=extension):
                (self.root / "lib" / f"new.{extension}").write_bytes(b"asset")
                response = self.client.get(f"/assets/lib/new.{extension}")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.content, b"asset")
                self.assertIn(mime, response.headers["content-type"])
                self.assertEqual(response.headers["cache-control"], "no-store")

    def test_missing_disallowed_and_traversal_paths_are_not_served(self):
        (self.directory / "outside.js").write_text("private")
        (self.root / "package.json").write_text("private")
        (self.root / "okay.js").write_text("public")
        for name in [
            "missing.js",
            "package.json",
            "lib",
            "%2e%2e/outside.js",
            "lib/%2e%2e/okay.js",
            "%2foutside.js",
            "C:%2foutside.js",
            "%5c%5coutside.js",
            "lib%5c..%5cokay.js",
            "%00.js",
        ]:
            with self.subTest(name=name):
                self.assertEqual(self.client.get("/assets/" + name).status_code, 404)

    def test_symlink_cannot_expose_files_outside_web(self):
        outside = self.directory / "outside.js"
        outside.write_text("private")
        try:
            (self.root / "lib" / "linked.js").symlink_to(outside)
        except OSError:
            self.skipTest("Symlinks unavailable on this platform")
        self.assertEqual(self.client.get("/assets/lib/linked.js").status_code, 404)

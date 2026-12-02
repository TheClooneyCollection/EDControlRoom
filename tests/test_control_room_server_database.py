from __future__ import annotations

import asyncio
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import httpx

from edcr.control_room.server.app import build_observer_server_app
from edcr.control_room.server.auth import SharedAccessTokenAuth
from edcr.control_room.server.broker import InMemoryObserverSessionBroker
from edcr.eddn.store import SnapshotImport
from edcr.market_snapshot_refresh import SnapshotRefresh
from tests.fixtures.eddn import unexpected_eddn_start
from tests.shared_loop import TestClient


def server(**options):
    options.setdefault("export_market_db", None)
    options.setdefault("import_market_db", None)
    return build_observer_server_app(
        start_eddn=unexpected_eddn_start,
        data_provider=lambda: object(),
        command_handler=None,
        broker=InMemoryObserverSessionBroker(),
        auth=SharedAccessTokenAuth("test-token"),
        **options,
    )


AUTH = {"Authorization": "Bearer test-token"}


class DatabaseEndpointsTests(unittest.TestCase):
    def test_auth_store_availability_and_status(self):
        with TestClient(server()) as client:
            for method, url in (
                ("GET", "/api/eddn-export"),
                ("POST", "/api/eddn-import"),
            ):
                self.assertEqual(client.request(method, url).status_code, 401)
                self.assertEqual(
                    client.request(method, url, headers=AUTH).status_code, 503
                )
            self.assertFalse(
                client.get("/api/eddn-status", headers=AUTH).json()["database_io"]
            )

    def test_peer_refuses_both_operations_and_names_hub(self):
        with TestClient(
            server(peer_link=SimpleNamespace(hub_label="Market Hub", hello=None))
        ) as client:
            for method, url in (
                ("GET", "/api/eddn-export"),
                ("POST", "/api/eddn-import"),
            ):
                response = client.request(method, url, headers=AUTH)
                self.assertEqual(response.status_code, 409)
                self.assertIn("Market Hub", response.json()["detail"])

    def test_download_checkbox_filename_cleanup_and_retry(self):
        directories = []

        def export(services):
            directory = Path(tempfile.mkdtemp())
            directories.append(directory)
            path = directory / "markets-test.sqlite3.gz"
            path.write_bytes(b"with services" if services else b"without services")
            return path

        with TestClient(
            server(export_market_db=export, import_market_db=lambda _: None)
        ) as client:
            self.assertTrue(
                client.get("/api/eddn-status", headers=AUTH).json()["database_io"]
            )
            for value, body in (("0", b"without services"), ("1", b"with services")):
                response = client.get(
                    "/api/eddn-export?services=" + value, headers=AUTH
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.content, body)
                self.assertEqual(response.headers["content-type"], "application/gzip")
                self.assertIn(
                    'filename="markets-test.sqlite3.gz"',
                    response.headers["content-disposition"],
                )
                self.assertFalse(directories[-1].exists())
            self.assertEqual(
                client.get("/api/eddn-export?services=no", headers=AUTH).status_code,
                400,
            )

    def test_import_result_and_uploaded_file_cleanup(self):
        paths = []

        def ingest(path):
            paths.append(path)
            self.assertEqual(path.read_bytes(), b"gzip fixture")
            return SimpleNamespace(
                counts=SnapshotImport(1, 2, 3, 4, 5, 6),
                skipped_old=7,
                schema=1,
                backup=Path("market.pre-import.bak"),
                duration_s=0.25,
            )

        with TestClient(server(import_market_db=ingest)) as client:
            response = client.post(
                "/api/eddn-import", content=b"gzip fixture", headers=AUTH
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "imported": dict(
                    markets=1, prices=2, stations=3, systems=4, carriers=5, services=6
                ),
                "skipped_old": 7,
                "schema": 1,
                "backup": "market.pre-import.bak",
                "duration_s": 0.25,
            },
        )
        self.assertFalse(paths[0].parent.exists())

    def test_upload_size_limit_checks_header_and_stream(self):
        with TestClient(
            server(
                import_market_db=lambda _: self.fail("oversized upload imported"),
                database_upload_limit=3,
            )
        ) as client:
            for content in (b"four", iter([b"ab", b"cd"])):
                response = client.post(
                    "/api/eddn-import", content=content, headers=AUTH
                )
                self.assertEqual(response.status_code, 413)

    def test_invalid_snapshot_errors_cleanup_and_release_busy(self):
        class NewerSchema(ValueError):
            pass

        class BadSnapshot(ValueError):
            pass

        paths = []
        failure = [NewerSchema("update this hub first")]

        def ingest(path):
            paths.append(path)
            raise failure[0]

        with (
            patch("edcr.market_snapshot.NewerSchema", NewerSchema, create=True),
            patch("edcr.market_snapshot.BadSnapshot", BadSnapshot, create=True),
        ):
            with TestClient(server(import_market_db=ingest)) as client:
                for error, code in (
                    (NewerSchema("update this hub first"), 409),
                    (BadSnapshot("not gzip"), 400),
                    (OSError("disk full"), 500),
                ):
                    failure[0] = error
                    response = client.post(
                        "/api/eddn-import", content=b"bad", headers=AUTH
                    )
                    self.assertEqual(response.status_code, code)
                    self.assertIn(str(error), response.json()["detail"])
                    self.assertFalse(paths[-1].parent.exists())

    def test_second_operation_is_refused_while_upload_stream_is_open(self):
        async def exercise():
            started, finish = asyncio.Event(), asyncio.Event()

            async def upload():
                started.set()
                await finish.wait()
                yield b"x"

            result = SimpleNamespace(
                counts=SnapshotImport(0, 0, 0, 0, 0),
                skipped_old=0,
                schema=1,
                backup=Path("backup"),
                duration_s=0,
            )
            app = server(
                export_market_db=lambda _: self.fail("busy export started"),
                import_market_db=lambda _: result,
            )
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app),
                base_url="http://test",
                headers=AUTH,
            ) as client:
                pending = asyncio.create_task(
                    client.post("/api/eddn-import", content=upload())
                )
                await started.wait()
                try:
                    for method, url in (
                        ("GET", "/api/eddn-export"),
                        ("POST", "/api/eddn-import"),
                    ):
                        response = await client.request(method, url)
                        self.assertEqual(response.status_code, 409)
                        self.assertIn("already running", response.json()["detail"])
                finally:
                    finish.set()
                    self.assertEqual((await pending).status_code, 200)

        asyncio.run(exercise())

    def test_export_stays_busy_until_download_ends_and_cleans_up_on_disconnect(self):
        async def exercise():
            started, finish = asyncio.Event(), asyncio.Event()
            directory = Path(tempfile.mkdtemp())
            path = directory / "markets-test.sqlite3.gz"
            path.write_bytes(b"fixture")
            app = server(
                export_market_db=lambda _: path,
                import_market_db=lambda _: self.fail("busy import started"),
            )

            async def receive():
                return {"type": "http.request", "body": b"", "more_body": False}

            async def send(message):
                if message["type"] == "http.response.start":
                    started.set()
                    await finish.wait()
                    raise OSError("download disconnected")

            scope = {
                "type": "http",
                "method": "GET",
                "path": "/api/eddn-export",
                "query_string": b"",
                "headers": [(b"authorization", b"Bearer test-token")],
                "scheme": "http",
                "http_version": "1.1",
            }
            pending = asyncio.create_task(app(scope, receive, send))
            await started.wait()
            try:
                async with httpx.AsyncClient(
                    transport=httpx.ASGITransport(app=app),
                    base_url="http://test",
                    headers=AUTH,
                ) as client:
                    response = await client.post("/api/eddn-import", content=b"x")
                    self.assertEqual(response.status_code, 409)
            finally:
                with self.assertLogs("edcr.control_room.server.app", level="ERROR"):
                    finish.set()
                    with self.assertRaisesRegex(OSError, "download disconnected"):
                        await pending
            self.assertFalse(directory.exists())

        asyncio.run(exercise())

    def test_failed_export_releases_busy_for_retry(self):
        def export(_):
            raise OSError("export unavailable")

        with TestClient(server(export_market_db=export)) as client:
            for _ in range(2):
                response = client.get("/api/eddn-export", headers=AUTH)
                self.assertEqual(response.status_code, 500)
                self.assertIn("export unavailable", response.json()["detail"])

    def test_shutdown_with_and_without_snapshot_refresh_returns_same_json(self):
        stop = threading.Event()
        stop.set()
        refresh = SnapshotRefresh(
            SimpleNamespace(
                import_database=lambda *args, **kwargs: self.fail(
                    "closed store accessed"
                )
            ),
            stop,
            {},
            lambda: False,
        )
        paths = []

        def stopped_refresh(path):
            paths.append(path)
            return refresh.import_database(path, min_updated_at=0)

        def stopped_store(path):
            paths.append(path)
            raise RuntimeError("Market store is shutting down")

        for ingest in (stopped_refresh, stopped_store):
            with (
                self.subTest(importer=ingest.__name__),
                TestClient(server(import_market_db=ingest)) as client,
            ):
                response = client.post(
                    "/api/eddn-import", content=b"fixture", headers=AUTH
                )
                self.assertEqual(response.status_code, 500)
                self.assertEqual(
                    response.json(),
                    {
                        "detail": "Cannot import market database: Market store is shutting down"
                    },
                )
                self.assertFalse(paths[-1].parent.exists())

    def test_live_database_failure_returns_server_error_and_allows_retry(self):
        paths = []

        def ingest(path):
            paths.append(path)
            raise sqlite3.DatabaseError("live database unavailable")

        with TestClient(server(import_market_db=ingest)) as client:
            for _ in range(2):
                response = client.post(
                    "/api/eddn-import", content=b"fixture", headers=AUTH
                )
                self.assertEqual(response.status_code, 500)
                self.assertEqual(
                    response.json(),
                    {
                        "detail": "Cannot import market database: live database unavailable"
                    },
                )
                self.assertFalse(paths[-1].parent.exists())

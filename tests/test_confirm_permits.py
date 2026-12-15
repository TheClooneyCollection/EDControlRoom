import contextlib
import io
import sqlite3
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from edcr.journal_store import JournalStore
from tools.confirm_permits import main


class ConfirmPermitsCliTests(unittest.TestCase):
    def test_missing_database_fails_without_creating_file(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "missing.sqlite3"
            with patch.object(
                sys,
                "argv",
                [
                    "confirm_permits.py",
                    "--db",
                    str(path),
                    "--commander",
                    "test-fid",
                    "Sol",
                ],
            ):
                with self.assertRaises(sqlite3.OperationalError):
                    main()
            self.assertFalse(path.exists())

    def test_main_writes_confirmations_to_existing_store(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "existing.sqlite3"
            JournalStore.open(path).close()
            with (
                patch.object(
                    sys,
                    "argv",
                    [
                        "confirm_permits.py",
                        "--db",
                        str(path),
                        "--commander",
                        "test-fid",
                        "Sol",
                        "Beta Hydri",
                    ],
                ),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                main()
            with contextlib.closing(sqlite3.connect(path)) as db:
                self.assertEqual(
                    db.execute(
                        "SELECT commander_id, system FROM confirmed_permit ORDER BY system"
                    ).fetchall(),
                    [("test-fid", "Beta Hydri"), ("test-fid", "Sol")],
                )

    def test_direct_script_bootstraps_imports_outside_repo(self):
        script = Path(__file__).resolve().parents[1] / "tools" / "confirm_permits.py"
        with TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "-I", str(script), "--help"],
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=10,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--commander", result.stdout)

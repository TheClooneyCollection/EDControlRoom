"""Cheap packaging checks; Windows console/process behavior needs a live run."""

import ast
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]


class WindowsLauncherTests(unittest.TestCase):
    def test_windows_install_links_to_shipped_launcher(self):
        guide = (ROOT / "docs/user/install.md").read_text(encoding="utf-8")
        self.assertIn("(../../tools/windows/edcr.ps1)", guide)
        self.assertTrue((ROOT / "tools/windows/edcr.ps1").is_file())
        self.assertIn("not been run on Windows yet", guide)

    def test_launcher_accepts_control_room_modes_without_a_target(self):
        # Read argparse's declaration without importing the runtime/UI stack.
        source = (ROOT / "edcr/control_room/app.py").read_text(encoding="utf-8")
        declaration = re.search(
            r'parser\.add_argument\(\s*"mode",.*?choices=(\[[^\]]+\])',
            source,
            re.S,
        )
        self.assertIsNotNone(declaration)
        modes = ast.literal_eval(declaration.group(1))
        script = (ROOT / "tools/windows/edcr.ps1").read_text(encoding="utf-8")
        validation = re.search(r"\[ValidateSet\(([^)]+)\)\]", script)
        self.assertIsNotNone(validation)
        # connect needs a positional server target that this launcher does not accept.
        self.assertEqual(
            set(modes) - {"connect"}, set(re.findall(r"'([^']+)'", validation.group(1)))
        )

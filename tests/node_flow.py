"""Start independent browser flows during discovery and collect them in their tests."""

import atexit
import shutil
import subprocess
import unittest
from pathlib import Path

_PENDING: set[subprocess.Popen[str]] = set()


def _cleanup() -> None:
    # Filtered runs and KeyboardInterrupt can leave imported flows uncollected.
    for process in _PENDING:
        if process.poll() is None:
            process.kill()
    for process in _PENDING:
        process.communicate()
    _PENDING.clear()


atexit.register(_cleanup)


class NodeFlow:
    """Run a static Node script concurrently with discovery and other tests."""

    def __init__(self, script: str, *, module: bool = False) -> None:
        if module:
            script = (
                'import {createRequire} from "node:module";\n'
                'import {pathToFileURL} from "node:url";\n'
                'const require = createRequire(process.cwd() + "/");\n' + script
            )
        node = shutil.which("node")
        self._process = (
            None
            if node is None
            else subprocess.Popen(
                [node, *(["--input-type=module"] if module else []), "-e", script],
                cwd=Path(__file__).resolve().parents[1],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
        )
        if self._process is not None:
            _PENDING.add(self._process)

    def assert_passes(self, test: unittest.TestCase) -> None:
        """Skip without Node; otherwise report its exit status and both output streams."""
        process = self._process
        if process is None:
            test.skipTest("Node is required for web behavior checks")
        stdout, stderr = process.communicate()
        _PENDING.discard(process)
        test.assertEqual(process.returncode, 0, stdout + stderr)

"""Keep the server and its tooling usable without the removed TUI dependency."""

import ast
import unittest
from pathlib import Path


class TextualFreeSourceTests(unittest.TestCase):
    def test_project_sources_do_not_import_textual(self):
        root = Path(__file__).resolve().parents[1]
        paths = list(root.glob("*.py"))
        for directory in ("edcr", "tools", "tests"):
            paths.extend((root / directory).rglob("*.py"))

        violations = []
        for path in paths:
            source = path.read_text(encoding="utf-8")
            # Most sources cannot contain a Textual import; avoid parsing them.
            if "textual" not in source:
                continue
            for node in ast.walk(ast.parse(source, filename=str(path))):
                if isinstance(node, ast.Import):
                    modules = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0:
                    modules = [node.module or ""]
                else:
                    continue
                if any(module.split(".")[0] == "textual" for module in modules):
                    violations.append(f"{path.relative_to(root)}:{node.lineno}")

        self.assertEqual(violations, [], "Textual imports: " + ", ".join(violations))

from __future__ import annotations

import subprocess
import tomllib
from collections.abc import Callable
from functools import cache
from importlib import metadata
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PYPROJECT_PATH = PROJECT_ROOT / "pyproject.toml"
PACKAGE_NAME = "EDControlRoom"
REPOSITORY_NAME = "EDControlRoom"


def _load_version_from_pyproject() -> str:
    with PYPROJECT_PATH.open("rb") as handle:
        raw = tomllib.load(handle)
    project = raw.get("project", {})
    if not isinstance(project, dict):
        return "0.0.0"
    value = project.get("version", "0.0.0")
    return str(value).strip() or "0.0.0"


def get_current_version() -> str:
    try:
        return metadata.version(PACKAGE_NAME)
    except metadata.PackageNotFoundError:
        return _load_version_from_pyproject()


def run_git(args: list[str]) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    ).stdout.strip()


def get_current_commit(git: Callable[[list[str]], str]) -> str:
    """Short HEAD commit of the checkout, with +dirty when tracked files have uncommitted edits."""
    try:
        commit = git(["rev-parse", "--short", "HEAD"])
        dirty = git(["status", "--porcelain", "--untracked-files=no"])
    except (OSError, subprocess.SubprocessError):
        return ""
    return f"{commit}+dirty" if commit and dirty else commit


@cache
def get_startup_commit() -> str:
    """The checkout commit when this process first asked, so a running server keeps reporting what it loaded."""
    return get_current_commit(run_git)

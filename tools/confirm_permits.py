"""Record user-confirmed system permits in the hub/standalone journal store.

Run with `uv run python3 tools/confirm_permits.py --help`.
The commander ID is the FID in that commander's journal Commander event.
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from edcr.permits import confirm_permits  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--db",
        type=Path,
        required=True,
        help="Existing hub/standalone journal SQLite file",
    )
    parser.add_argument("--commander", required=True, help="Journal Commander FID")
    parser.add_argument(
        "systems", nargs="+", help="Confirmed system names; quote spaces"
    )
    args = parser.parse_args()
    # mode=rw refuses a typo rather than silently creating the wrong database.
    db = sqlite3.connect(args.db.resolve().as_uri() + "?mode=rw", uri=True)
    try:
        confirm_permits(db, args.commander, args.systems, datetime.now(UTC).isoformat())
    finally:
        db.close()
    print(f"Confirmed {len(args.systems)} permits for {args.commander} in {args.db}")


if __name__ == "__main__":
    main()

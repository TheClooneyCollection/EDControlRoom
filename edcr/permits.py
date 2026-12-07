"""Confirmed permits and rank unlocks, separate from the game's raw journal.

Navy thresholds: https://newp.io/superpowerrank (reviewed 2026-12-07).
Only achieved rank codes count, never reputation or 100% promotion progress.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable, Mapping

_SCHEMA = """
CREATE TABLE IF NOT EXISTS confirmed_permit (
    commander_id TEXT NOT NULL,
    system_key TEXT NOT NULL,
    system TEXT NOT NULL,
    confirmed_at TEXT NOT NULL,
    PRIMARY KEY (commander_id, system_key)
) WITHOUT ROWID;
"""

NAVY_PERMITS = (
    ("Federation", 4, "Sol"),
    ("Federation", 5, "Beta Hydri"),
    ("Federation", 5, "Vega"),
    ("Federation", 6, "PLX 695"),
    ("Federation", 7, "Ross 128"),
    ("Federation", 8, "Exbeur"),
    ("Federation", 10, "Hors"),
    ("Empire", 4, "Achenar"),
    ("Empire", 7, "Summerland"),
    ("Empire", 10, "Facece"),
)
ELITE_CAREERS = ("Combat", "Trade", "Explore", "Soldier", "Exobiologist")


def rank_permits(ranks: Mapping[str, int]) -> list[tuple[str, str, int]]:
    result = [
        (system, category, threshold)
        for category, threshold, system in NAVY_PERMITS
        if ranks.get(category, -1) >= threshold
    ]
    for category in ELITE_CAREERS:
        if ranks.get(category, -1) >= 8:
            result.append(("Shinrarta Dezhra", category, 8))
            break
    # CQC career Elite is not CQC Prestige, which has a different permit.
    return result


def confirm_permits(
    db: sqlite3.Connection,
    commander_id: str,
    systems: Iterable[str],
    confirmed_at: str,
) -> None:
    """Add explicitly confirmed systems without fabricating journal events."""
    names = [name.strip() for name in systems]
    if not commander_id.strip() or not confirmed_at or any(not name for name in names):
        raise ValueError("Commander, confirmation date and system names are required")
    db.execute(_SCHEMA)
    with db:
        db.executemany(
            "INSERT INTO confirmed_permit VALUES (?, ?, ?, ?) "
            "ON CONFLICT(commander_id, system_key) DO UPDATE SET "
            "system=excluded.system, confirmed_at=excluded.confirmed_at",
            [(commander_id, name.casefold(), name, confirmed_at) for name in names],
        )


def confirmed_permits(
    db: sqlite3.Connection, commander_id: str
) -> list[tuple[str, str]]:
    # Older stores remain readable without mutating them from an HTTP GET.
    if (
        db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='confirmed_permit'"
        ).fetchone()
        is None
    ):
        return []
    return db.execute(
        "SELECT system, confirmed_at FROM confirmed_permit WHERE commander_id=?",
        (commander_id,),
    ).fetchall()

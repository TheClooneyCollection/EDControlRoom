"""Recent hub prices for the exact stations on a Wayfinder itinerary."""

import sqlite3
import time
from collections.abc import Mapping, Sequence
from contextlib import closing
from pathlib import Path
from typing import Any


def station_markets(
    path: Path | None,
    missions: Sequence[Mapping[str, Any]],
    estimate: Mapping[str, Any],
) -> dict[str, Any]:
    if not path or not path.exists():
        return {}
    stations = {(estimate.get("origin"), estimate.get("origin_station"))}
    for mission in missions:
        if str(mission.get("status") or "").startswith("Active"):
            stations.add(
                (
                    mission.get("destination_system"),
                    mission.get("destination_station")
                    or mission.get("destination_settlement"),
                )
            )
            if mission.get("mission_type") == "Sourcing":
                stations.add(
                    (mission.get("issuer_system"), mission.get("issuer_station"))
                )
    result = {}
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        for system, station in stations:
            if not system or not station:
                continue
            row = db.execute(
                "SELECT m.market_id, m.is_carrier, s.max_pad, m.updated_at FROM market m LEFT JOIN station s USING(market_id) WHERE m.system_name=? COLLATE NOCASE AND m.station_name=? COLLATE NOCASE ORDER BY m.updated_at DESC LIMIT 1",
                (system, station),
            ).fetchone()
            if row and row[3] < time.time() - 168 * 3600:
                result[system.lower() + "\0" + station.lower()] = {
                    "prices": {},
                    "reason": "Market older than 168 hours",
                }
                continue
            if row:
                result[system.lower() + "\0" + station.lower()] = {
                    "carrier": bool(row[1]),
                    "pad": row[2],
                    "updated_at": row[3],
                    "prices": {
                        key: dict(buy=buy, sell=sell, stock=stock, demand=demand)
                        for key, buy, sell, stock, demand in db.execute(
                            "SELECT commodity,buy,sell,supply,demand FROM price WHERE market_id=?",
                            (row[0],),
                        )
                    },
                }
    return result

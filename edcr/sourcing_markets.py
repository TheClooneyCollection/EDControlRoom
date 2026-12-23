"""Recent hub prices for the exact stations on a Wayfinder itinerary."""

import sqlite3
import time
from contextlib import closing


def station_markets(path, missions, estimate):
    if not path or not path.exists():
        return {}
    stations = {(estimate.get("origin"), estimate.get("origin_station"))}
    for mission in missions:
        if mission["status"].startswith("Active"):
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
                "SELECT m.market_id, m.is_carrier, s.max_pad, m.updated_at FROM market m LEFT JOIN station s USING(market_id) WHERE m.system_name=? COLLATE NOCASE AND station_name=? COLLATE NOCASE AND m.updated_at>=? ORDER BY m.updated_at DESC LIMIT 1",
                (system, station, time.time() - 168 * 3600),
            ).fetchone()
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

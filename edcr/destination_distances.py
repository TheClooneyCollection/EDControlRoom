"""Cached EDSM distances from the arrival star to named mission destinations."""

from __future__ import annotations

import math
import ssl
import threading
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from typing import Literal

import httpx

from edcr.background_refresh import BackgroundRefresh

DestinationKind = Literal["stations", "bodies"]
_CACHE: OrderedDict[tuple[str, DestinationKind], tuple[float, dict[str, float]]] = (
    OrderedDict()
)
_LOCK = threading.Lock()
_SNAPSHOT: dict[tuple[str, DestinationKind], tuple[float, dict[str, float]]] = {}
_BACKGROUND = BackgroundRefresh()


def cached_destination_distances(
    destinations: list[tuple[str, str, DestinationKind]],
) -> dict[str, float]:
    snapshot = _SNAPSHOT
    now = time.monotonic()
    if any(
        (system.casefold(), kind) not in snapshot
        or snapshot[(system.casefold(), kind)][0] <= now
        for system, _, kind in destinations
    ):
        _BACKGROUND.start(lambda: missing_destination_distances(destinations))
    result = {}
    for system, destination, kind in destinations:
        entry = snapshot.get((system.casefold(), kind))
        if (
            entry is not None
            and entry[0] > now
            and (distance := entry[1].get(destination.casefold())) is not None
        ):
            result[f"{system.casefold()}\u0000{destination.casefold()}"] = distance
    return result


def _fetch_distances(key: tuple[str, DestinationKind]) -> dict[str, float]:
    system, kind = key
    try:
        response = httpx.get(
            f"https://www.edsm.net/api-system-v1/{kind}",
            params={"systemName": system},
            headers={"User-Agent": "EDControlRoom/Wayfinder"},
            timeout=5.0,
            verify=ssl.create_default_context(),
        )
        response.raise_for_status()
        payload = response.json()
    except (httpx.HTTPError, ValueError):
        return {}
    if (
        not isinstance(payload, dict)
        or str(payload.get("name", "")).casefold() != system
    ):
        return {}
    rows = payload.get(kind)
    if not isinstance(rows, list):
        return {}
    found: dict[str, float] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = row.get("name")
        distance = row.get("distanceToArrival")
        if (
            isinstance(name, str)
            and name.strip()
            and isinstance(distance, (int, float))
            and not isinstance(distance, bool)
            and math.isfinite(distance)
            and distance >= 0
        ):
            found[name.strip().casefold()] = float(distance)
    return found


def missing_destination_distances(
    destinations: list[tuple[str, str, DestinationKind]],
) -> dict[str, float]:
    """Resolve exact names, sharing one request per system and destination kind.

    Cache system lists for an hour and empty/failed results for five minutes.
    Limit concurrent requests to four and retain at most 256 system lists.
    Missing or invalid values remain absent, including stations with similar names.
    """
    global _SNAPSHOT
    if not destinations:
        return {}
    with _LOCK:
        now = time.monotonic()
        keys: list[tuple[str, DestinationKind]] = list(
            dict.fromkeys((system.casefold(), kind) for system, _, kind in destinations)
        )
        pending = [key for key in keys if key not in _CACHE or _CACHE[key][0] <= now]
        if pending:
            with ThreadPoolExecutor(max_workers=4) as executor:
                for key, distances in zip(
                    pending, executor.map(_fetch_distances, pending), strict=True
                ):
                    _CACHE[key] = (now + (3600 if distances else 300), distances)
                    _CACHE.move_to_end(key)
        result = {}
        for system, destination, kind in destinations:
            _CACHE.move_to_end((system.casefold(), kind))
            distances = _CACHE[(system.casefold(), kind)][1]
            distance = distances.get(destination.casefold())
            if distance is not None:
                result[f"{system.casefold()}\u0000{destination.casefold()}"] = distance
        while len(_CACHE) > 256:
            _CACHE.popitem(last=False)
        _SNAPSHOT = dict(_CACHE)
        return result

"""Bounded, cached EDSM lookups for missing mission destination coordinates."""

from __future__ import annotations

import math
import ssl
import threading
import time
from collections import OrderedDict

import httpx

from edcr.background_refresh import BackgroundRefresh

_CACHE: OrderedDict[str, tuple[float, dict[str, float] | None]] = OrderedDict()
_LOCK = threading.Lock()
_SNAPSHOT: dict[str, tuple[float, dict[str, float] | None]] = {}
_BACKGROUND = BackgroundRefresh()


def cached_system_coordinates(names: list[str]) -> dict[str, dict[str, float]]:
    """Read an immutable published snapshot; fill misses on a coalesced daemon."""
    snapshot = _SNAPSHOT
    now = time.monotonic()
    if any(
        name.casefold() not in snapshot or snapshot[name.casefold()][0] <= now
        for name in names
    ):
        _BACKGROUND.start(lambda: missing_system_coordinates(names))
    return {
        name.casefold(): entry[1]
        for name in names
        if (entry := snapshot.get(name.casefold())) is not None
        and entry[0] > now
        and entry[1] is not None
    }


def missing_system_coordinates(names: list[str]) -> dict[str, dict[str, float]]:
    """Fetch coordinates only; unknown systems and API failures stay explicitly missing.

    Successful positions last a day; failed/unknown lookups retry after five minutes.
    The lock also coalesces simultaneous page refreshes into one bounded request.
    """
    global _SNAPSHOT
    with _LOCK:
        now = time.monotonic()
        pending = list(
            dict.fromkeys(
                name.casefold()
                for name in names
                if name.casefold() not in _CACHE or _CACHE[name.casefold()][0] <= now
            )
        )
        if pending:
            found: dict[str, dict[str, float]] = {}
            try:
                response = httpx.get(
                    "https://www.edsm.net/api-v1/systems",
                    params=(("showCoordinates", "1"),)
                    + tuple(("systemName[]", name) for name in pending),
                    headers={"User-Agent": "EDControlRoom/Wayfinder"},
                    timeout=5.0,
                    verify=ssl.create_default_context(),
                )
                response.raise_for_status()
                payload = response.json()
                for system in payload if isinstance(payload, list) else []:
                    if not isinstance(system, dict):
                        continue
                    key = str(system.get("name", "")).casefold()
                    coords = system.get("coords")
                    if (
                        key in pending
                        and isinstance(coords, dict)
                        and all(
                            isinstance(coords.get(axis), (int, float))
                            and not isinstance(coords[axis], bool)
                            and math.isfinite(coords[axis])
                            for axis in ("x", "y", "z")
                        )
                    ):
                        found[key] = {
                            axis: float(coords[axis]) for axis in ("x", "y", "z")
                        }
            except (httpx.HTTPError, ValueError):
                pass
            for key in pending:
                position = found.get(key)
                _CACHE[key] = (now + (86400 if position else 300), position)
                _CACHE.move_to_end(key)
            while len(_CACHE) > 512:
                _CACHE.popitem(last=False)
        for name in names:
            if name.casefold() in _CACHE:
                _CACHE.move_to_end(name.casefold())
        _SNAPSHOT = dict(_CACHE)
        return {
            name.casefold(): position
            for name in names
            if (entry := _CACHE.get(name.casefold())) is not None
            and (position := entry[1]) is not None
        }

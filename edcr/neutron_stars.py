"""Nonblocking, bounded EDSM lookups for known neutron stars in mission systems."""

from __future__ import annotations

import ssl
import threading
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor

import httpx

from edcr.background_refresh import BackgroundRefresh

_CACHE: OrderedDict[str, tuple[float, bool | None]] = OrderedDict()
_SNAPSHOT: dict[str, tuple[float, bool | None]] = {}
_LOCK = threading.Lock()
_BACKGROUND = BackgroundRefresh()


def cached_neutron_systems(names: list[str]) -> list[str]:
    """Return confirmed system names; unknown/missing data never implies absence."""
    # Wayfinder uses toLowerCase(), so preserve each spelling for display keys
    # even when several spellings share one casefolded EDSM lookup.
    spellings = {name.strip() for name in names if name.strip()}
    names = sorted({name.casefold() for name in spellings})
    snapshot, now = _SNAPSHOT, time.monotonic()
    if any(name not in snapshot or snapshot[name][0] <= now for name in names):
        _BACKGROUND.start(lambda: _refresh(names))
    confirmed = {
        name
        for name in names
        if (entry := snapshot.get(name)) is not None
        and entry[0] > now
        and entry[1] is True
    }
    return sorted({name.lower() for name in spellings if name.casefold() in confirmed})


def _fetch(name: str) -> bool | None:
    try:
        response = httpx.get(
            "https://www.edsm.net/api-system-v1/bodies",
            params={"systemName": name},
            headers={"User-Agent": "EDControlRoom/Wayfinder"},
            timeout=5.0,
            verify=ssl.create_default_context(),
        )
        response.raise_for_status()
        payload = response.json()
    except (httpx.HTTPError, ValueError, OSError):
        return None
    if not isinstance(payload, dict) or str(payload.get("name", "")).casefold() != name:
        return None
    bodies = payload.get("bodies")
    if not isinstance(bodies, list) or not bodies:
        return None
    return any(
        isinstance(body, dict)
        and body.get("type") == "Star"
        and body.get("subType") == "Neutron Star"
        for body in bodies
    )


def _refresh(names: list[str]) -> None:
    global _SNAPSHOT
    with _LOCK:
        now = time.monotonic()
        pending = [
            name for name in names if name not in _CACHE or _CACHE[name][0] <= now
        ]
        if pending:
            with ThreadPoolExecutor(max_workers=4) as executor:
                for name, neutron in zip(
                    pending, executor.map(_fetch, pending), strict=True
                ):
                    _CACHE[name] = (
                        time.monotonic() + (300 if neutron is None else 86400),
                        neutron,
                    )
        for name in names:
            if name in _CACHE:
                _CACHE.move_to_end(name)
        while len(_CACHE) > 512:
            _CACHE.popitem(last=False)
        _SNAPSHOT = dict(_CACHE)

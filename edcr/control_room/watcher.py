"""Journal and status refresh loop shared by local and headless runtimes."""

from collections.abc import Callable
from threading import Event


def run_watcher_loop(
    *,
    stop: Event,
    poll: Callable[[], list[dict[str, object]]],
    handle_event: Callable[[dict[str, object]], None],
    sync_status: Callable[[], None],
    load_market: Callable[[], None],
    refresh_haul: Callable[[], None],
    refresh_s: float,
    clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> None:
    """Keep the server cadence, including poll's own idle wait and error backoff."""
    last_market_check = 0.0
    while not stop.is_set():
        try:
            for event in poll():
                handle_event(event)
            now = clock()
            if now - last_market_check > refresh_s:
                sync_status()
                load_market()
                refresh_haul()
                last_market_check = now
        except Exception:
            sleep(1.0)
        sleep(0.1)

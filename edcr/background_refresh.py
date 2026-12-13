"""Coalesce optional external-data enrichment without blocking request handlers."""

import logging
from collections.abc import Callable
from threading import Lock, Thread

logger = logging.getLogger(__name__)


class BackgroundRefresh:
    """Run one lookup at a time; busy requests are dropped, retried on a later refresh."""

    def __init__(self) -> None:
        self._busy = Lock()

    def start(self, refresh: Callable[[], object]) -> None:
        if not self._busy.acquire(blocking=False):
            return

        def run() -> None:
            try:
                refresh()
            except Exception:
                logger.exception("Background lookup failed")
            finally:
                self._busy.release()

        try:
            Thread(target=run, name="mission-enrichment", daemon=True).start()
        except Exception:
            self._busy.release()
            raise

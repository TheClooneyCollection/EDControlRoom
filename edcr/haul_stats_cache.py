"""Small local-day cache for persisted haul totals used by the Control Room core."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from edcr.haul_history import TodayHaulTotals, load_runs, parse_window, summarize


class TodayHaulCache:
    def __init__(self) -> None:
        self._date: str | None = None
        self._totals: TodayHaulTotals | None = None

    def invalidate(self) -> None:
        self._date = None

    def current(self, path: Path, *, now: datetime) -> TodayHaulTotals | None:
        day = now.date().isoformat()
        if day != self._date:
            self._date = day
            try:
                rows, skipped = load_runs(path)
                since, until, _ = parse_window("today", now)
                summary = summarize(rows, since, until, skipped_lines=skipped)
                total = summary.all_in
                self._totals = TodayHaulTotals(
                    total.count,
                    total.cost,
                    total.revenue,
                    total.profit,
                    total.duration_s,
                    summary.completed.count,
                    summary.routine_failures.count,
                    summary.operator_aborts.count,
                )
            except (OSError, ValueError):
                self._totals = None
        return self._totals

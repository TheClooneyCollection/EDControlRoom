"""Watcher refresh and recovery flows use a clock advanced by polling."""

import unittest
from threading import Event

from edcr.control_room.watcher import run_watcher_loop


class WatcherTests(unittest.TestCase):
    def run_loop(self, times, *, fail=None, stopped=False, events=True):
        stop = Event()
        if stopped:
            stop.set()
        observed = []
        waits = []
        ticks = iter(times)
        now = 0.0
        failures = []

        def record(kind):
            observed.append((now, kind))
            if kind == fail and not failures:
                failures.append(kind)
                raise OSError("transient read failure")

        def poll():
            nonlocal now
            now = next(ticks)
            if now == times[-1]:
                stop.set()
            record("poll")
            return [{"event": "Docked"}, {"event": "Market"}] if events else []

        run_watcher_loop(
            stop=stop,
            poll=poll,
            handle_event=lambda event: record(event["event"]),
            sync_status=lambda: record("status"),
            load_market=lambda: record("market"),
            refresh_haul=lambda: record("haul"),
            refresh_s=1.0,
            clock=lambda: now,
            sleep=waits.append,
        )
        return observed, waits

    def test_events_precede_status_market_and_haul_refresh(self):
        observed, waits = self.run_loop([10.0])
        self.assertEqual(
            observed,
            [
                (10.0, kind)
                for kind in ("poll", "Docked", "Market", "status", "market", "haul")
            ],
        )
        self.assertEqual(waits, [0.1])

    def test_refresh_requires_strictly_more_than_interval(self):
        observed, waits = self.run_loop([0.0, 1.0, 1.1, 2.1, 2.2])
        self.assertEqual([t for t, kind in observed if kind == "haul"], [1.1, 2.2])
        self.assertEqual(
            [t for t, kind in observed if kind == "Docked"], [0, 1, 1.1, 2.1, 2.2]
        )
        self.assertEqual(waits, [0.1] * 5)

    def test_idle_journal_still_refreshes_status_market_and_haul(self):
        observed, waits = self.run_loop([10.0], events=False)
        self.assertEqual(
            observed,
            [(10.0, kind) for kind in ("poll", "status", "market", "haul")],
        )
        self.assertEqual(waits, [0.1])

    def test_stopped_watcher_does_not_poll_or_wait(self):
        self.assertEqual(self.run_loop([], stopped=True), ([], []))

    def test_transient_failure_recovers_without_advancing_refresh_deadline(self):
        for failure in ("poll", "Docked", "status", "market", "haul"):
            with self.subTest(failure=failure):
                observed, waits = self.run_loop([10.0, 10.1], fail=failure)
                self.assertEqual(
                    [kind for t, kind in observed if t == 10.1],
                    ["poll", "Docked", "Market", "status", "market", "haul"],
                )
                self.assertEqual(waits, [1.0, 0.1, 0.1])

from __future__ import annotations

import unittest
from collections.abc import Callable
from contextvars import Context
from dataclasses import dataclass, field
from threading import Event, Thread, current_thread
from unittest.mock import patch

from edcr.control_room.routine_runner import (
    CancelToken,
    NoActiveRoutine,
    RoutineRunner,
    current_token,
    start_daemon_thread,
)


@dataclass
class InlineThread:
    joins: list[float | None] = field(default_factory=list)

    def join(self, timeout: float | None = None) -> None:
        self.joins.append(timeout)


def start_inline(fn: Callable[[], None], name: str) -> InlineThread:
    Context().run(fn)
    return InlineThread()


class RoutineRunnerTests(unittest.TestCase):
    def test_pause_blocks_work_until_resume_and_excludes_paused_time(self) -> None:
        token = CancelToken()
        with patch(
            "edcr.control_room.routine_runner.monotonic", side_effect=[10.0, 25.0, 30.0]
        ):
            token.pause()
            self.assertEqual(token.paused_seconds, 15.0)
            token.resume()
        self.assertEqual(token.paused_seconds, 20.0)
        token.wait_until_resumed()

    def test_cancellation_releases_a_paused_worker(self) -> None:
        token = CancelToken()
        token.pause()
        entered = Event()
        finished = Event()

        def wait() -> None:
            entered.set()
            token.wait_until_resumed()
            finished.set()

        thread = Thread(target=wait, daemon=True)
        thread.start()
        self.assertTrue(entered.wait(1))
        self.assertFalse(finished.is_set())
        token.cancel()
        self.assertTrue(finished.wait(1))
        thread.join(1)
        self.assertTrue(token.is_cancelled)

    def test_cancel_releases_event_wait_without_waiting_for_timeout(self) -> None:
        token = CancelToken()
        self.assertFalse(token.is_cancelled)
        self.assertFalse(token.event.wait(0))
        token.cancel()
        self.assertTrue(token.is_cancelled)
        self.assertTrue(token.event.wait(60))
        token.cancel()
        self.assertTrue(token.event.wait(0))

    def test_start_exposes_its_token_and_handle_cancels_it(self) -> None:
        observed: list[CancelToken] = []
        runner = RoutineRunner(start_inline)
        handle = runner.start(lambda: observed.append(current_token()), "travel")
        self.assertEqual(observed, [handle.token])
        self.assertFalse(handle.token.is_cancelled)
        handle.cancel()
        self.assertTrue(observed[0].is_cancelled)

    def test_new_start_cancels_previous_but_not_new_routine(self) -> None:
        runner = RoutineRunner(start_inline)
        first = runner.start(lambda: None, "first")

        def replacement() -> None:
            self.assertTrue(first.token.is_cancelled)
            self.assertFalse(current_token().is_cancelled)

        second = runner.start(replacement, "second")
        first.cancel()
        self.assertFalse(second.token.is_cancelled)

    def test_token_is_set_in_execution_context_not_starting_context(self) -> None:
        pending: list[Callable[[], None]] = []

        def defer(fn: Callable[[], None], name: str) -> InlineThread:
            pending.append(fn)
            return InlineThread()

        runner = RoutineRunner(defer)
        observed: list[CancelToken] = []
        first = runner.start(lambda: observed.append(current_token()), "first")
        second = runner.start(lambda: observed.append(current_token()), "second")
        with self.assertRaises(NoActiveRoutine):
            current_token()
        # Fresh contexts model independent routine threads without scheduling races.
        Context().run(pending[1])
        Context().run(pending[0])
        self.assertEqual(observed, [second.token, first.token])
        with self.assertRaises(NoActiveRoutine):
            current_token()

    def test_nested_inline_execution_restores_the_outer_routine_token(self) -> None:
        def same_context(fn: Callable[[], None], name: str) -> InlineThread:
            fn()
            return InlineThread()

        runner = RoutineRunner(same_context)

        def outer() -> None:
            token = current_token()
            inner = runner.start(lambda: None, "inner")
            self.assertIs(current_token(), token)
            self.assertIsNot(inner.token, token)

        runner.start(outer, "outer")
        with self.assertRaises(NoActiveRoutine):
            current_token()

    def test_start_thread_raising_restores_context_and_cancels_token(self) -> None:
        observed: list[CancelToken] = []

        def failing() -> None:
            observed.append(current_token())
            raise ValueError("routine failed")

        def same_context(fn: Callable[[], None], name: str) -> InlineThread:
            fn()
            return InlineThread()

        with self.assertRaisesRegex(ValueError, "routine failed"):
            RoutineRunner(same_context).start(failing, "failure")
        self.assertTrue(observed[0].is_cancelled)
        with self.assertRaises(NoActiveRoutine):
            current_token()

    def test_cancel_all_is_safe_before_start_and_cancels_all_started_tokens(
        self,
    ) -> None:
        runner = RoutineRunner(start_inline)
        runner.cancel_all()
        first = runner.start(lambda: None, "first")
        second = runner.start(lambda: None, "second")
        runner.cancel_all()
        runner.cancel_all()
        self.assertTrue(first.token.is_cancelled)
        self.assertTrue(second.token.is_cancelled)
        third = runner.start(lambda: None, "third")
        self.assertFalse(third.token.is_cancelled)

    def test_join_waits_on_its_own_thread_with_the_requested_timeout(self) -> None:
        threads: dict[str, InlineThread] = {}

        def start(fn: Callable[[], None], name: str) -> InlineThread:
            threads[name] = start_inline(fn, name)
            return threads[name]

        runner = RoutineRunner(start)
        first = runner.start(lambda: None, "first")
        second = runner.start(lambda: None, "second")
        first.join(1.0)
        second.join()
        first.join(0)
        self.assertEqual(threads["first"].joins, [1.0, 0])
        self.assertEqual(threads["second"].joins, [None])

    def test_daemon_routine_wakes_on_cancel_and_finishes_on_join(self) -> None:
        ready = Event()
        finished = Event()
        observed: list[Thread] = []

        def routine() -> None:
            token = current_token()
            observed.append(current_thread())
            ready.set()
            token.event.wait()
            finished.set()

        handle = RoutineRunner(start_daemon_thread).start(routine, "travel")
        try:
            self.assertTrue(ready.wait(1.0))
        finally:
            handle.cancel()
            handle.join(1.0)
        self.assertTrue(finished.is_set())
        self.assertTrue(observed[0].daemon)
        self.assertEqual(observed[0].name, "routine-travel")
        self.assertFalse(observed[0].is_alive())

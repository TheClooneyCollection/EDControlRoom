"""Cooperative routine cancellation without a UI framework."""

from __future__ import annotations

from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass
from threading import Event, Lock, Thread
from typing import Protocol


class NoActiveRoutine(RuntimeError):
    """Raised when cancellation is queried outside a running routine."""


class CancelToken:
    def __init__(self) -> None:
        self.event = Event()

    def cancel(self) -> None:
        self.event.set()

    @property
    def is_cancelled(self) -> bool:
        return self.event.is_set()


_current_token: ContextVar[CancelToken] = ContextVar("routine_cancel_token")


def current_token() -> CancelToken:
    try:
        return _current_token.get()
    except LookupError:
        raise NoActiveRoutine("No routine is active in this context") from None


class RoutineThread(Protocol):
    def join(self, timeout: float | None = None) -> None: ...


def start_daemon_thread(fn: Callable[[], None], name: str) -> Thread:
    thread = Thread(target=fn, name=f"routine-{name}", daemon=True)
    thread.start()
    return thread


@dataclass(frozen=True)
class RoutineHandle:
    token: CancelToken
    _thread: RoutineThread

    def cancel(self) -> None:
        self.token.cancel()

    def join(self, timeout: float | None = None) -> None:
        self._thread.join(timeout)


class RoutineRunner:
    def __init__(
        self, start_thread: Callable[[Callable[[], None], str], RoutineThread]
    ) -> None:
        self._start_thread = start_thread
        self._token: CancelToken | None = None
        self._lock = Lock()

    def start(self, fn: Callable[[], None], name: str) -> RoutineHandle:
        token = CancelToken()
        with self._lock:
            if self._token is not None:
                self._token.cancel()
            self._token = token

        def run() -> None:
            context_token = _current_token.set(token)
            try:
                fn()
            finally:
                _current_token.reset(context_token)

        try:
            thread = self._start_thread(run, name)
        except BaseException:
            token.cancel()
            raise
        return RoutineHandle(token, thread)

    def cancel_all(self) -> None:
        with self._lock:
            if self._token is not None:
                self._token.cancel()

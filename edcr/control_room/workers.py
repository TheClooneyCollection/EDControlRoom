from __future__ import annotations

import time
import traceback
from collections.abc import Callable
from threading import RLock
from typing import Any, Protocol

from rich.markup import escape

from edcr.actions import ActionDispatchResult
from edcr.control_room import error_text
from edcr.control_room.failure_messages import (
    describe_routine_exception,
    describe_routine_failure,
)
from edcr.control_room.haul_tracking import fail_haul_run
from edcr.control_room.models import HaulStats
from edcr.control_room.routine_runner import CancelToken, RoutineHandle, current_token
from edcr.progress_controls import ProgressShipControls
from edcr.routines import RoutineResult
from edcr.state import JournalWatcher
from edcr.status import ShipStatus, read_status
from edcr.timing import TimingSampler


class RoutineCancelled(Exception):
    """Raised when a control-room routine worker is cancelled."""


class PendingRoutineCancelled(RoutineCancelled):
    """Raised when a delayed command is cancelled before execution begins."""


class CancellationProxy:
    def __init__(self, target: Any, check_cancelled: Callable[[], None]) -> None:
        self._target = target
        self._check_cancelled = check_cancelled

    def __getattr__(self, name: str) -> Any:
        attr = getattr(self._target, name)
        if not callable(attr):
            return attr

        def wrapped(*args: Any, **kwargs: Any) -> Any:
            self._check_cancelled()
            return attr(*args, **kwargs)

        return wrapped


class WorkerHost(Protocol):
    _haul_stats: HaulStats
    _config: Any
    _controls: Any
    _journal_dir: Any
    _verbose_controls: bool
    _routine_lock: RLock
    _routines_closed: bool
    _routine_worker: RoutineHandle | None
    _routine_active: bool
    _active_routine_name: str | None
    _shutdown_requested: bool

    def _log(self, msg: str) -> None: ...
    def _refuse_busy(self, msg: str) -> None: ...
    def _handle_event(self, ev: dict[str, Any]) -> None: ...
    def _load_market_json(self) -> None: ...
    def _sync_status_state(self) -> None: ...
    def _stop_haul_stats(self) -> None: ...
    def _suspend_haul_stats(self) -> None: ...
    def _clear_pending_haul_stop(self) -> None: ...
    def _set_haul_phase(self, phase: str | None, station_index: int | None) -> None: ...
    def _publish_protocol_data_refresh(self) -> None: ...
    def _make_sleeper(self) -> Callable[[float], None]: ...
    def _run_in_thread(self, fn: Callable[[], Any]) -> RoutineHandle: ...
    def _finalize_shutdown(self) -> None: ...


def check_routine_ready(app: WorkerHost) -> bool:
    if app._routines_closed or app._shutdown_requested:
        return False
    if app._controls is None:
        app._log(
            f"[red]{escape(error_text.render(app._config, 'controls_unavailable'))}[/]"
        )
        return False
    if app._routine_active:
        app._refuse_busy(
            "[yellow]A routine is already running — wait for it to finish[/]"
        )
        return False
    return True


def raise_if_worker_cancelled() -> None:
    worker = current_token()
    if worker.is_cancelled:
        raise RoutineCancelled()


def make_progress(app: WorkerHost) -> Callable[[str], None]:
    def progress(msg: str) -> None:
        raise_if_worker_cancelled()
        app._log(f"[dim]  {escape(msg)}[/]")

    return progress


class ControlProxy(CancellationProxy):
    """Keep a launch confirmation local to the single call it protects."""

    def __init__(self, controls: ProgressShipControls) -> None:
        super().__init__(controls, self._gate_input)
        self._confirmation: tuple[int, Callable[[], None]] | None = None

    @property
    def pause_generation(self) -> int:
        return current_token().pause_generation

    def confirmed_press(
        self,
        press: Callable[[], ActionDispatchResult],
        generation: int,
        recheck: Callable[[], None],
    ) -> ActionDispatchResult:
        self._confirmation = (generation, recheck)
        try:
            return press()
        finally:
            self._confirmation = None

    def _gate_input(self) -> None:
        token = current_token()
        confirmation = self._confirmation
        while True:
            token.wait_until_resumed()
            raise_if_worker_cancelled()
            if confirmation is None or confirmation[0] == token.pause_generation:
                return
            generation = token.pause_generation
            confirmation[1]()
            confirmation = (generation, confirmation[1])


def make_controls(
    app: WorkerHost, progress_fn: Callable[[str], None]
) -> ProgressShipControls:
    controls = ProgressShipControls(
        app._controls, progress_fn, verbose=app._verbose_controls
    )

    return ControlProxy(controls)


def make_watcher(app: WorkerHost) -> Any:
    watcher = JournalWatcher(app._journal_dir)
    return CancellationProxy(watcher, raise_if_worker_cancelled)


def make_sleeper(timing_sampler: TimingSampler) -> Callable[[float], None]:
    def sleeper(delay_s: float) -> None:
        sampled_delay_s = timing_sampler.sample_delay(delay_s)
        deadline = (
            time.monotonic()
            - current_token().paused_seconds
            + max(0.0, sampled_delay_s)
        )
        while True:
            current_token().wait_until_resumed()
            raise_if_worker_cancelled()
            remaining = deadline - (time.monotonic() - current_token().paused_seconds)
            if remaining <= 0:
                return
            current_token().event.wait(min(0.1, remaining))

    return sleeper


def start_delayed_routine(
    app: WorkerHost,
    *,
    description: str,
    start_message: str,
    fn: Callable[[], Any],
    skip_delay: bool = False,
    active_routine_name: str | None = None,
    on_start: Callable[[], None] | None = None,
) -> None:
    delay_s = (
        0.0
        if (skip_delay or app._instant_mode)
        else app._config.control_room.command_delay_seconds
    )

    def run_with_optional_delay() -> Any:
        if delay_s > 0:
            try:
                app._make_sleeper()(delay_s)
            except RoutineCancelled as exc:
                raise PendingRoutineCancelled(
                    f"Cancelled pending {description} before execution."
                ) from exc
        if on_start is None:
            app._log(start_message)
        else:
            on_start()
        return fn()

    # Serialize publication of the handle with close and the routine's first step.
    with app._routine_lock:
        if app._routines_closed or app._shutdown_requested:
            return
        app._routine_active = True
        app._active_routine_name = active_routine_name
        if delay_s > 0:
            app._log(f"[dim]Executing {escape(description)} in {delay_s:.1f}s...[/]")
        app._routine_worker = None
        try:
            handle = app._run_in_thread(run_with_optional_delay)
        except Exception:
            clear_routine(app, None)
            raise
        # Inline test starters can finish (and clear state) before start returns.
        if app._routine_active:
            app._routine_worker = handle


def run_routine_thread(
    app: WorkerHost,
    fn: Callable[[], Any],
) -> None:
    with app._routine_lock:
        worker = current_token()
    try:
        result = fn()
        if worker.is_cancelled:
            app._log("[yellow]Routine cancelled.[/]")
        elif result is not None:
            status = result.dispatch.status
            if status == "ok":
                app._log(f"[green]Done: {escape(result.action)} ({escape(status)})[/]")
            else:
                capture_failed_haul(app, worker, result)
                message, suggestion = describe_routine_failure(result, app._config)
                app._log(
                    f"[red]Failed: {escape(result.action)} -- {escape(message)}[/]"
                )
                if suggestion:
                    app._log(f"[yellow]Try: {escape(suggestion)}[/]")
    except PendingRoutineCancelled as exc:
        app._log(f"[yellow]{escape(str(exc))}[/]")
    except RoutineCancelled:
        app._log("[yellow]Routine cancelled.[/]")
    except Exception as exc:
        capture_failed_haul(
            app,
            worker,
            RoutineResult(
                action=app._active_routine_name or "routine",
                dispatch=ActionDispatchResult(
                    action=app._active_routine_name or "routine",
                    status="error",
                    reason=str(exc),
                ),
                details={
                    "phase": type(exc).__name__,
                    "exception_type": type(exc).__name__,
                },
            ),
        )
        debug_log = getattr(app, "_debug_log", None)
        if callable(debug_log):
            debug_log(
                "routine_thread_exception",
                exception_type=type(exc).__name__,
                exception_message=str(exc),
                traceback=traceback.format_exc(),
                active_routine_name=getattr(app, "_active_routine_name", None),
            )
        message, suggestion = describe_routine_exception(exc, app._config)
        app._log(f"[red]{escape(message)}[/]")
        if suggestion:
            app._log(f"[yellow]Try: {escape(suggestion)}[/]")
    finally:
        clear_routine(app, worker)


def capture_failed_haul(
    app: WorkerHost, worker: CancelToken, result: RoutineResult
) -> None:
    if app._active_routine_name != "haul" or worker.is_cancelled:
        return
    # This is an after-failure snapshot. Step-time observations stay in result.details.
    try:
        status_snapshot = read_status(app._journal_dir, require_flags=True)
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError):
        status_snapshot = None
    record_failed_haul(app, worker, result, status_snapshot)


def record_failed_haul(
    app: WorkerHost,
    worker: CancelToken,
    result: RoutineResult,
    status_snapshot: ShipStatus | None,
) -> None:
    with app._routine_lock:
        if app._routine_worker is not None and app._routine_worker.token is not worker:
            return
        fail_haul_run(app, result, status_snapshot)


def clear_routine(app: WorkerHost, worker: CancelToken | None) -> None:
    """End the routine `worker` ran (None: whichever is active). A worker that was replaced by a newer
    one leaves the newer routine's state alone."""
    with app._routine_lock:
        if (
            worker is not None
            and app._routine_worker is not None
            and app._routine_worker.token is not worker
        ):
            return
        app._routine_active = False
        app._routine_worker = None
        if app._active_routine_name == "haul":
            # Operator stops keep the run open; detected failures have already closed it.
            if app._haul_stats.active:
                app._suspend_haul_stats()
            app._clear_pending_haul_stop()
        elif app._active_routine_name == "multi_leg_haul":
            app._stop_haul_stats()
            app._clear_pending_haul_stop()
        if app._active_routine_name == "haul":
            app._set_haul_phase(None, None)
        app._active_routine_name = None
        app._publish_protocol_data_refresh()
    if app._shutdown_requested:
        app._finalize_shutdown()

from __future__ import annotations

import json
from collections.abc import Callable
from time import monotonic, sleep

from edcr.actions import ActionDispatchResult
from edcr.control_room.routine_runner import NoActiveRoutine, current_token
from edcr.journal_events import (
    is_manual_launch_control_resumed_event,
    is_no_fire_zone_exited_event,
    is_player_taking_damage_event,
    is_player_under_attack_event,
)
from edcr.routines._base import (
    RoutineResult,
    SupportsDockingControls,
    SupportsPollEvents,
    SupportsStationMenuControls,
    SupportsUndockControls,
    _is_docked_event,
    _is_docking_response_event,
    _is_interdicted_event,
    _is_music_no_track_event,
    _is_supercruise_exit_event,
    _is_undocked_event,
    _wait_for_event_with_pending,
)
from edcr.routines.callbacks import AnnouncementCallback, ProgressCallback
from edcr.status import ShipStatus
from edcr.tts import AnnouncementId

# A normal auto-launch clears the mail slot (NoTrack) roughly 37s after Undocked;
# boosting earlier than this risks hitting the station interior.
UNDER_ATTACK_FLEE_AFTER_UNDOCK_S = 40.0

# Operator confirmed Up clamps at the top; recalled top -> Services -> Launch.
# The original one-Down walk assumes Services selected, so keep it unchanged.
LAUNCH_RETRY_UP_PRESSES = 5
LAUNCH_DOWNS_FROM_TOP = 2


def _is_pad_full_docking_denial(reason: object) -> bool:
    normalized = "".join(ch for ch in str(reason or "").strip().lower() if ch.isalnum())
    if not normalized:
        return False
    if normalized in {"nospace", "padsfull", "landingpadsfull", "dockingpadsfull"}:
        return True
    return "nospace" in normalized or ("pad" in normalized and "full" in normalized)


def station_refuel_menu_sequence(
    controls: SupportsStationMenuControls,
    *,
    settle_s: float = 0.5,
    sleeper: Callable[[float], None] = sleep,
    trigger_event: dict[str, object] | None = None,
    pre_wait_s: float = 0.0,
) -> RoutineResult:
    if settle_s < 0:
        raise ValueError("settle_s must be non-negative")

    up_dispatch = controls.ui_up()
    if up_dispatch.status != "ok":
        return RoutineResult(
            action="UI_Up",
            dispatch=up_dispatch,
            details={"phase": "ui_up"},
        )

    if settle_s > 0:
        sleeper(settle_s)

    select_dispatch = controls.ui_select()
    if select_dispatch.status != "ok":
        return RoutineResult(
            action="UI_Select",
            dispatch=select_dispatch,
            details={"phase": "ui_select"},
        )

    if settle_s > 0:
        sleeper(settle_s)

    right_dispatch = controls.ui_right()
    if right_dispatch.status != "ok":
        return RoutineResult(
            action="UI_Right",
            dispatch=right_dispatch,
            wait_s=pre_wait_s + (settle_s * 2),
            details={"phase": "ui_right_after_refuel"},
        )

    if settle_s > 0:
        sleeper(settle_s)

    repair_dispatch = controls.ui_select()
    if repair_dispatch.status != "ok":
        return RoutineResult(
            action="UI_Select",
            dispatch=repair_dispatch,
            wait_s=pre_wait_s + (settle_s * 3),
            details={"phase": "ui_select_repair"},
        )

    if settle_s > 0:
        sleeper(settle_s)

    down_dispatch = controls.ui_down()
    return RoutineResult(
        action="UI_Down",
        dispatch=down_dispatch,
        wait_s=pre_wait_s + (settle_s * 4),
        trigger_event=trigger_event,
        details={
            "phase": "ui_down",
            "sequence": [
                up_dispatch.to_dict(),
                select_dispatch.to_dict(),
                right_dispatch.to_dict(),
                repair_dispatch.to_dict(),
                down_dispatch.to_dict(),
            ],
        },
    )


def docking_request_sequence(
    controls: SupportsDockingControls,
    *,
    step_delay_s: float = 0.3,
    post_request_delay_s: float = 1.0,
    sleeper: Callable[[float], None] = sleep,
) -> ActionDispatchResult:
    if step_delay_s < 0:
        raise ValueError("step_delay_s must be non-negative")
    if post_request_delay_s < 0:
        raise ValueError("post_request_delay_s must be non-negative")

    steps = [
        lambda: controls.ui_back(repeat=10),
        controls.focus_left_panel,
        controls.cycle_next_panel,
        controls.cycle_next_panel,
        controls.ui_left,
        controls.ui_left,
        controls.ui_left,
        controls.ui_right,
        controls.ui_select,
        controls.ui_left,
        controls.cycle_previous_panel,
        controls.cycle_previous_panel,
        controls.ui_back,
    ]
    last_dispatch: ActionDispatchResult | None = None
    for step in steps:
        dispatch = step()
        if dispatch.status != "ok":
            return dispatch
        last_dispatch = dispatch
        if step_delay_s > 0:
            sleeper(step_delay_s)
    if post_request_delay_s > 0:
        sleeper(post_request_delay_s)
    assert last_dispatch is not None
    return last_dispatch


def station_refuel_menu(
    controls: SupportsStationMenuControls,
    watcher: SupportsPollEvents,
    *,
    dock_timeout_s: float = 120.0,
    settle_s: float = 2.0,
    time_fn: Callable[[], float] = monotonic,
    sleeper: Callable[[float], None] = sleep,
    progress_fn: ProgressCallback,
    pending_events: list[dict[str, object]] | None = None,
) -> RoutineResult:
    if dock_timeout_s < 0:
        raise ValueError("dock_timeout_s must be non-negative")
    if settle_s < 0:
        raise ValueError("settle_s must be non-negative")

    progress_fn("Waiting for Docked...")
    docked_event, _ = _wait_for_event_with_pending(
        watcher,
        predicate=_is_docked_event,
        deadline=time_fn() + dock_timeout_s,
        time_fn=time_fn,
        pending_events=pending_events,
    )
    if docked_event is None:
        return RoutineResult(
            action="Docked",
            dispatch=ActionDispatchResult(
                action="Docked",
                status="error",
                reason="docked event was not observed before timeout",
            ),
            details={"phase": "wait_for_docked", "dock_timeout_s": dock_timeout_s},
        )

    station = docked_event.get("StationName", "")
    progress_fn(f"Docked: {station}" if station else "Docked")
    if settle_s > 0:
        sleeper(settle_s)

    return station_refuel_menu_sequence(
        controls,
        settle_s=0.5,
        sleeper=sleeper,
        trigger_event=docked_event,
        pre_wait_s=settle_s,
    )


def dock(
    controls: SupportsDockingControls,
    watcher: SupportsPollEvents,
    *,
    wait_for_supercruise_exit: bool = True,
    auto_refuel: bool = False,
    max_retries: int = 3,
    request_timeout_s: float = 20.0,
    dock_timeout_s: float = 120.0,
    settle_s: float = 2.0,
    step_delay_s: float = 0.3,
    supercruise_exit_settle_s: float = 3.0,
    boost_settle_s: float = 3.0,
    deny_retry_delay_s: float = 5.0,
    pad_full_retry_delay_s: float = 30.0,
    pad_full_max_retries: int = 20,
    abort_on_interdiction: bool = False,
    time_fn: Callable[[], float] = monotonic,
    sleeper: Callable[[float], None] = sleep,
    progress_fn: ProgressCallback,
    pending_events: list[dict[str, object]] | None = None,
    announce_fn: AnnouncementCallback,
    announce_station_name: str = "",
) -> RoutineResult:
    if max_retries < 1:
        raise ValueError("max_retries must be at least 1")
    if request_timeout_s < 0:
        raise ValueError("request_timeout_s must be non-negative")
    if dock_timeout_s < 0:
        raise ValueError("dock_timeout_s must be non-negative")
    if settle_s < 0:
        raise ValueError("settle_s must be non-negative")
    if step_delay_s < 0:
        raise ValueError("step_delay_s must be non-negative")
    if supercruise_exit_settle_s < 0:
        raise ValueError("supercruise_exit_settle_s must be non-negative")
    if boost_settle_s < 0:
        raise ValueError("boost_settle_s must be non-negative")
    if deny_retry_delay_s < 0:
        raise ValueError("deny_retry_delay_s must be non-negative")
    if pad_full_retry_delay_s < 0:
        raise ValueError("pad_full_retry_delay_s must be non-negative")
    if pad_full_max_retries < 1:
        raise ValueError("pad_full_max_retries must be at least 1")

    supercruise_exit_event: dict[str, object] | None = None
    queued_events = list(pending_events or [])
    if wait_for_supercruise_exit:
        progress_fn("Waiting for SupercruiseExit...")
        supercruise_exit_event, queued_events = _wait_for_event_with_pending(
            watcher,
            predicate=(
                lambda event: (
                    _is_supercruise_exit_event(event) or _is_interdicted_event(event)
                    if abort_on_interdiction
                    else _is_supercruise_exit_event(event)
                )
            ),
            deadline=time_fn() + dock_timeout_s,
            time_fn=time_fn,
            pending_events=queued_events,
        )
        if supercruise_exit_event is None:
            return RoutineResult(
                action="SupercruiseExit",
                dispatch=ActionDispatchResult(
                    action="SupercruiseExit",
                    status="error",
                    reason="supercruise exit was not observed before timeout",
                ),
                details={
                    "phase": "wait_for_supercruise_exit",
                    "dock_timeout_s": dock_timeout_s,
                },
            )
        if _is_interdicted_event(supercruise_exit_event):
            interdictor = str(
                supercruise_exit_event.get("Interdictor", "") or "unknown"
            )
            progress_fn(f"Interdicted by {interdictor}; aborting docking automation.")
            return RoutineResult(
                action="Interdicted",
                dispatch=ActionDispatchResult(
                    action="Interdicted",
                    status="error",
                    reason=f"interdicted by {interdictor}; docking automation aborted",
                ),
                trigger_event=supercruise_exit_event,
                details={
                    "phase": "wait_for_supercruise_exit",
                    "interdiction_event": supercruise_exit_event,
                },
            )
        system = supercruise_exit_event.get("StarSystem", "")
        progress_fn(f"SupercruiseExit: {system}" if system else "SupercruiseExit")
        if supercruise_exit_settle_s > 0:
            progress_fn(
                f"Settling for {supercruise_exit_settle_s:.1f}s after SupercruiseExit..."
            )
            sleeper(supercruise_exit_settle_s)
        progress_fn("Boosting toward station...")
        controls.boost()
        if boost_settle_s > 0:
            sleeper(boost_settle_s)

    # Prime the watcher offset before the first request so that journal events
    # written during docking_request_sequence are not missed. Without this,
    # the first poll() sets the offset to end-of-file *after* the sequence
    # completes, skipping DockingRequested/DockingGranted silently.
    # When wait_for_supercruise_exit=True the supercruise _wait_for_event loop
    # already primed the offset; this call is then a fast no-op.
    if not queued_events:
        watcher.poll()

    request_event: dict[str, object] | None = None
    zero_dispatch: ActionDispatchResult | None = None
    standard_attempts = 0
    request_attempts = 0
    pad_full_attempts = 0
    pad_full_announced = False
    last_denial_reason = ""
    threat_announced = False

    # Warn only: the docking computer flying on into the no-fire zone is usually
    # the quickest way out, so an attack does not change the docking flow.
    def _warning_on_threat(
        predicate: Callable[[dict[str, object]], bool],
    ) -> Callable[[dict[str, object]], bool]:
        def _check(event: dict[str, object]) -> bool:
            nonlocal threat_announced
            if not threat_announced and (
                is_player_under_attack_event(event)
                or is_player_taking_damage_event(event)
            ):
                threat_announced = True
                progress_fn("Warning: under attack while docking")
                announce_fn(AnnouncementId.UNDER_ATTACK)
            return predicate(event)

        return _check

    if announce_station_name:
        announce_fn(AnnouncementId.DOCKING_REQUEST, station_name=announce_station_name)
    while standard_attempts < max_retries:
        request_attempts += 1
        progress_fn(f"Sending dock request (attempt {request_attempts})...")
        request_dispatch = docking_request_sequence(
            controls, step_delay_s=step_delay_s, sleeper=sleeper
        )
        if request_dispatch.status != "ok":
            return RoutineResult(
                action=request_dispatch.action,
                dispatch=request_dispatch,
                trigger_event=supercruise_exit_event,
                details={
                    "phase": "dispatch",
                    "attempt": request_attempts,
                    "max_retries": max_retries,
                },
            )

        progress_fn("Waiting for docking response...")
        response_event, queued_events = _wait_for_event_with_pending(
            watcher,
            predicate=_warning_on_threat(_is_docking_response_event),
            deadline=time_fn() + request_timeout_s,
            time_fn=time_fn,
            pending_events=queued_events,
        )
        if response_event is None:
            standard_attempts += 1
            progress_fn("No docking response, retrying...")
            continue

        if response_event.get("event") == "DockingDenied":
            reason = response_event.get("Reason", "")
            last_denial_reason = str(reason)
            if _is_pad_full_docking_denial(reason):
                pad_full_attempts += 1
                progress_fn(
                    f"DockingDenied: {reason} -- station pads full; holding position and "
                    f"retrying in {pad_full_retry_delay_s:.0f}s "
                    f"(pad-full attempt {pad_full_attempts}/{pad_full_max_retries})..."
                )
                controls.set_speed_zero(repeat=2)
                if not pad_full_announced:
                    station_name = str(
                        response_event.get("StationName", "") or announce_station_name
                    )
                    announce_fn(
                        AnnouncementId.DOCKING_PAD_FULL,
                        station_name=station_name or "station",
                    )
                    pad_full_announced = True
                if pad_full_attempts >= pad_full_max_retries:
                    break
                sleeper(pad_full_retry_delay_s)
                continue
            standard_attempts += 1
            progress_fn(
                f"DockingDenied: {reason} -- retrying in {deny_retry_delay_s:.0f}s..."
            )
            sleeper(deny_retry_delay_s)
            continue

        request_event = response_event
        evt = request_event.get("event", "")
        station = request_event.get("StationName", "")
        progress_fn(f"{evt}: {station}" if station else str(evt))
        announce_fn(AnnouncementId.AUTO_DOCKING_ENGAGED)
        zero_dispatch = controls.set_speed_zero(repeat=2)
        break

    if request_event is None:
        reason = (
            "docking request/grant was not observed before retry budget was exhausted"
        )
        details = {"phase": "wait_for_docking_request", "attempts": request_attempts}
        if pad_full_attempts:
            reason = "docking denied because station pads stayed full before retry budget was exhausted"
            details["last_denial_reason"] = last_denial_reason
            details["pad_full_attempts"] = pad_full_attempts
        return RoutineResult(
            action="DockingRequested",
            dispatch=ActionDispatchResult(
                action="DockingRequested",
                status="error",
                reason=reason,
            ),
            trigger_event=supercruise_exit_event,
            details=details,
        )

    progress_fn("Waiting for Docked...")
    docked_event, queued_events = _wait_for_event_with_pending(
        watcher,
        predicate=_warning_on_threat(_is_docked_event),
        deadline=time_fn() + dock_timeout_s,
        time_fn=time_fn,
        pending_events=queued_events,
    )
    if docked_event is None:
        return RoutineResult(
            action="Docked",
            dispatch=ActionDispatchResult(
                action="Docked",
                status="error",
                reason="docked event was not observed before timeout",
            ),
            trigger_event=request_event,
            details={"phase": "wait_for_docked", "dock_timeout_s": dock_timeout_s},
        )

    station = docked_event.get("StationName", "")
    progress_fn(f"Docked: {station}" if station else "Docked")

    details = {
        "supercruise_exit_event": supercruise_exit_event,
        "request_event": request_event,
        "docked_event": docked_event,
        "auto_refuel": auto_refuel,
    }
    if not auto_refuel:
        assert zero_dispatch is not None
        return RoutineResult(
            action="SetSpeedZero",
            dispatch=zero_dispatch,
            trigger_event=docked_event,
            details=details,
        )

    if settle_s > 0:
        sleeper(settle_s)

    refuel_result = station_refuel_menu_sequence(
        controls,
        settle_s=0.5,
        sleeper=sleeper,
        trigger_event=docked_event,
        pre_wait_s=settle_s,
    )
    if refuel_result.dispatch.status == "ok":
        announce_fn(AnnouncementId.SHIP_SERVICED)
    return RoutineResult(
        action=refuel_result.action,
        dispatch=refuel_result.dispatch,
        wait_s=refuel_result.wait_s,
        trigger_event=refuel_result.trigger_event,
        details={
            **details,
            "followup_action": "station_refuel_menu",
            "followup_details": refuel_result.details,
        },
    )


def undock(
    controls: SupportsUndockControls,
    watcher: SupportsPollEvents,
    *,
    read_status_fn: Callable[[], ShipStatus | None],
    undock_timeout_s: float = 30.0,
    launch_retry_attempts: int = 3,
    no_track_timeout_s: float = 600.0,
    step_delay_s: float = 0.3,
    time_fn: Callable[[], float] = monotonic,
    sleeper: Callable[[float], None] = sleep,
    progress_fn: ProgressCallback,
    announce_fn: AnnouncementCallback,
) -> RoutineResult:
    result, pending_events = _undock_until_undocked(
        controls,
        watcher,
        read_status_fn=read_status_fn,
        undock_timeout_s=undock_timeout_s,
        launch_retry_attempts=launch_retry_attempts,
        step_delay_s=step_delay_s,
        time_fn=time_fn,
        sleeper=sleeper,
        progress_fn=progress_fn,
    )
    if result.dispatch.status != "ok":
        return result

    clear_result = _wait_for_clear_of_station(
        watcher,
        undocked_event=result.trigger_event,
        undocked_at=undocked_at_from(result),
        threat_fn=lambda _event: announce_fn(AnnouncementId.UNDER_ATTACK),
        no_track_timeout_s=no_track_timeout_s,
        time_fn=time_fn,
        progress_fn=progress_fn,
        pending_events=pending_events,
    )
    if clear_result.dispatch.status != "ok":
        return clear_result
    if clear_result.action == "UnderAttack":
        return RoutineResult(
            action="UnderAttack",
            dispatch=ActionDispatchResult(
                action="UnderAttack",
                status="error",
                reason="Under attack after undock; take manual control",
            ),
            trigger_event=clear_result.trigger_event,
            details=clear_result.details,
        )

    return RoutineResult(
        action=clear_result.action,
        dispatch=clear_result.dispatch,
        trigger_event=clear_result.trigger_event,
        details={
            "phase": "complete",
            "undocked_event": result.trigger_event,
            "attempt_count": result.details["attempt_count"],
        },
    )


def undocked_at_from(result: RoutineResult) -> float:
    undocked_at = (result.details or {}).get("undocked_at")
    if not isinstance(undocked_at, (int, float)):
        raise ValueError("undock result is missing undocked_at")
    return float(undocked_at)


def _undock_until_undocked(
    controls: SupportsUndockControls,
    watcher: SupportsPollEvents,
    *,
    read_status_fn: Callable[[], ShipStatus | None],
    undock_timeout_s: float = 30.0,
    launch_retry_attempts: int = 3,
    step_delay_s: float = 0.3,
    time_fn: Callable[[], float] = monotonic,
    sleeper: Callable[[float], None] = sleep,
    progress_fn: ProgressCallback,
) -> tuple[RoutineResult, list[dict[str, object]]]:
    if (
        isinstance(launch_retry_attempts, bool)
        or not isinstance(launch_retry_attempts, int)
        or launch_retry_attempts < 0
    ):
        raise ValueError("launch_retry_attempts must be a non-negative integer")
    if undock_timeout_s < 0:
        raise ValueError("undock_timeout_s must be non-negative")
    if step_delay_s < 0:
        raise ValueError("step_delay_s must be non-negative")

    # Count actual Select dispatches, including a dispatch that reports failure.
    attempt_count = 0
    undocked_event = None
    pending_events: list[dict[str, object]] = []

    def wait_failure() -> tuple[RoutineResult, list[dict[str, object]]]:
        return RoutineResult(
            action="UI_Select",
            dispatch=ActionDispatchResult(
                action="UI_Select",
                status="error",
                reason=f"Undocked event was not observed within {undock_timeout_s:.0f}s — menu walk may have missed Launch",
            ),
            details={
                "phase": "wait_for_undocked",
                "undock_timeout_s": undock_timeout_s,
                "attempt_count": attempt_count,
            },
        ), []

    def poll_late_undock() -> bool:
        nonlocal undocked_event, pending_events
        # Check any queued batch before polling, preserving events after Undocked
        # for the normal station-clear path (including same-batch NoTrack).
        for poll in (False, True):
            if poll:
                pending_events = watcher.poll()
            for index, event in enumerate(pending_events):
                if _is_undocked_event(event):
                    undocked_event = event
                    pending_events = pending_events[index + 1 :]
                    return True
        return False

    def read_launch_status() -> ShipStatus | None:
        sleeper(0)
        try:
            token = current_token()
        except NoActiveRoutine:
            token = None
        generation = token.pause_generation if token is not None else 0
        # Status.json can be briefly empty while the game rewrites it.
        for attempt in range(11):
            try:
                status = read_status_fn()
            except (OSError, json.JSONDecodeError):
                status = None
            if status is not None:
                if token is not None:
                    confirmed_focus = status.gui_focus

                    def recheck_after_pause(
                        confirmed_focus: int | None = confirmed_focus,
                    ) -> None:
                        if token.pause_generation == generation:
                            return
                        fresh = read_status_fn()
                        if (
                            fresh is None
                            or not fresh.flags.docked
                            or fresh.gui_focus != confirmed_focus
                        ):
                            raise RuntimeError(
                                "Launch menu changed while paused; restart the routine after confirming the menu"
                            )

                    token.input_guard = recheck_after_pause
                return status
            if attempt < 10:
                sleeper(0.1)
        return None

    def failure(
        action: str, reason: str
    ) -> tuple[RoutineResult, list[dict[str, object]]]:
        return RoutineResult(
            action=action,
            dispatch=ActionDispatchResult(action=action, status="error", reason=reason),
            details={"phase": "confirm_launch_menu", "attempt_count": attempt_count},
        ), []

    def menu_failure(
        action: str,
        status: ShipStatus | None,
    ) -> tuple[RoutineResult, list[dict[str, object]]] | None:
        if status is None:
            return failure(
                action, "Cannot confirm launch menu: Status.json unavailable"
            )
        if not status.flags.docked:
            return failure(
                action, "Cannot navigate launch menu: ship is no longer docked"
            )
        if status.gui_focus != 0:
            return failure(
                action,
                f"Docked launch menu not confirmed (GuiFocus {status.gui_focus})",
            )
        return None

    def reset_menu(
        *, retry: bool = False
    ) -> tuple[RoutineResult, list[dict[str, object]]] | None:
        progress_fn("Exiting station services and confirming launch menu...")
        for attempt in range(11):
            status = read_launch_status()
            if retry:
                if poll_late_undock():
                    return None
                if status is not None and not status.flags.docked:
                    return wait_failure()
            if status is None or not status.flags.docked or status.gui_focus is None:
                return menu_failure("UI_Back", status)
            if status.gui_focus == 0:
                break
            if attempt == 10:
                return menu_failure("UI_Back", status)
            dispatch = controls.ui_back()
            if dispatch.status != "ok":
                return RoutineResult(
                    action="UI_Back",
                    dispatch=dispatch,
                    details={"phase": "reset", "attempt_count": attempt_count},
                ), []
            # Separate presses give the game time to process lost/slow UI transitions.
            sleeper(max(step_delay_s, 0.3))
        return None

    blocked = reset_menu()
    if blocked is not None:
        return blocked

    dispatch = controls.head_look_reset()
    if dispatch.status != "ok":
        return RoutineResult(
            action="HeadLookReset",
            dispatch=dispatch,
            details={"phase": "reset", "attempt_count": attempt_count},
        ), []
    if step_delay_s > 0:
        sleeper(step_delay_s)

    progress_fn("Navigating to Launch...")
    blocked = menu_failure("UI_Down", read_launch_status())
    if blocked is not None:
        return blocked
    dispatch = controls.ui_down()
    if dispatch.status != "ok":
        return RoutineResult(
            action="UI_Down",
            dispatch=dispatch,
            details={"phase": "navigate", "attempt_count": attempt_count},
        ), []
    if step_delay_s > 0:
        sleeper(step_delay_s)

    blocked = menu_failure("UI_Select", read_launch_status())
    if blocked is not None:
        return blocked
    attempt_count += 1
    launch_dispatch = controls.ui_select()
    if launch_dispatch.status != "ok":
        return RoutineResult(
            action="UI_Select",
            dispatch=launch_dispatch,
            details={"phase": "launch", "attempt_count": attempt_count},
        ), []

    for retry_index in range(launch_retry_attempts + 1):
        if retry_index:
            progress_fn(
                f"Undocked not observed; retrying Launch ({retry_index}/{launch_retry_attempts})..."
            )
            blocked = reset_menu(retry=True)
            if undocked_event is not None:
                break
            if blocked is not None:
                return blocked
            actions = (
                [("UI_Up", controls.ui_up)] * LAUNCH_RETRY_UP_PRESSES
                + [("UI_Down", controls.ui_down)] * LAUNCH_DOWNS_FROM_TOP
                + [("UI_Select", controls.ui_select)]
            )
            for action, press in actions:
                status = read_launch_status()
                if poll_late_undock():
                    break
                if status is not None and not status.flags.docked:
                    return wait_failure()
                blocked = menu_failure(action, status)
                if blocked is not None:
                    return blocked
                if action == "UI_Select":
                    attempt_count += 1
                dispatch = press()
                if dispatch.status != "ok":
                    return RoutineResult(
                        action=action,
                        dispatch=dispatch,
                        details={
                            "phase": "launch" if action == "UI_Select" else "navigate",
                            "attempt_count": attempt_count,
                        },
                    ), []
                if action == "UI_Select":
                    launch_dispatch = dispatch
                elif step_delay_s > 0:
                    sleeper(step_delay_s)

            if undocked_event is not None:
                break

        # Prime the watcher before waiting so events written during the menu walk
        # are not missed on the first poll.
        pending_events = watcher.poll()

        progress_fn(f"Waiting for Undocked (timeout {undock_timeout_s:.0f}s)...")
        undocked_event, pending_events = _wait_for_event_with_pending(
            watcher,
            predicate=_is_undocked_event,
            deadline=time_fn() + undock_timeout_s,
            time_fn=time_fn,
            pending_events=pending_events,
        )
        if undocked_event is not None:
            break
    if undocked_event is None:
        return wait_failure()

    undocked_at = time_fn()
    station = undocked_event.get("StationName", "")
    progress_fn(f"Undocked: {station}" if station else "Undocked")

    return RoutineResult(
        action="Undocked",
        dispatch=launch_dispatch,
        trigger_event=undocked_event,
        details={
            "phase": "wait_for_no_track",
            "undocked_at": undocked_at,
            "attempt_count": attempt_count,
        },
    ), pending_events


def _wait_for_clear_of_station(
    watcher: SupportsPollEvents,
    *,
    undocked_event: dict[str, object] | None,
    undocked_at: float,
    threat_fn: Callable[[dict[str, object]], None],
    no_track_timeout_s: float = 600.0,
    flee_after_s: float = UNDER_ATTACK_FLEE_AFTER_UNDOCK_S,
    time_fn: Callable[[], float] = monotonic,
    progress_fn: ProgressCallback,
    pending_events: list[dict[str, object]] | None = None,
) -> RoutineResult:
    if no_track_timeout_s < 0:
        raise ValueError("no_track_timeout_s must be non-negative")

    progress_fn(
        f"Waiting for NoTrack / clear of station (timeout {no_track_timeout_s:.0f}s)..."
    )

    station_name = (
        undocked_event.get("StationName") if undocked_event is not None else None
    )
    station_type = (
        undocked_event.get("StationType") if undocked_event is not None else None
    )

    def _is_clear_of_station_event(event: dict[str, object]) -> bool:
        return (
            _is_music_no_track_event(event)
            or is_no_fire_zone_exited_event(event)
            or is_manual_launch_control_resumed_event(
                event,
                station_name=station_name,
                station_type=station_type,
            )
        )

    def _under_attack_result(trigger: dict[str, object]) -> RoutineResult:
        progress_fn(
            "Under attack after undock - escaping instead of waiting for station clear"
        )
        return RoutineResult(
            action="UnderAttack",
            dispatch=ActionDispatchResult(action="UnderAttack", status="ok"),
            trigger_event=trigger,
            details={"phase": "under_attack", "undocked_event": undocked_event},
        )

    # Combat music can hide NoTrack, and the docking computer may never fly the
    # ship clear while it is being shot, so a threat ends the wait early. Boosting
    # is deferred until damage lands or the launch has had time to leave the slot.
    threat_event: dict[str, object] | None = None
    no_track_event: dict[str, object] | None = None
    queued_events = list(pending_events or [])
    deadline = time_fn() + no_track_timeout_s
    while no_track_event is None and time_fn() <= deadline:
        batch = queued_events if queued_events else watcher.poll()
        queued_events = []
        for event in batch:
            if is_player_under_attack_event(event) or is_player_taking_damage_event(
                event
            ):
                if threat_event is None:
                    threat_event = event
                    threat_fn(event)
                if is_player_taking_damage_event(event):
                    return _under_attack_result(event)
            elif _is_clear_of_station_event(event):
                no_track_event = event
                break
        if threat_event is not None and (
            no_track_event is not None or time_fn() - undocked_at >= flee_after_s
        ):
            return _under_attack_result(threat_event)
    if no_track_event is None:
        return RoutineResult(
            action="Undocked",
            dispatch=ActionDispatchResult(
                action="Undocked",
                status="error",
                reason=(
                    "NoTrack, no-fire-zone exit or open-pad Exploration event was not observed "
                    f"within {no_track_timeout_s:.0f}s after Undocked"
                ),
            ),
            trigger_event=undocked_event,
            details={
                "phase": "wait_for_no_track",
                "no_track_timeout_s": no_track_timeout_s,
            },
        )

    if is_manual_launch_control_resumed_event(
        no_track_event,
        station_name=station_name,
        station_type=station_type,
    ):
        progress_fn("Confirmed open-pad launch control resumed via Exploration")
        return RoutineResult(
            action="ManualLaunchControlResumed",
            dispatch=ActionDispatchResult(
                action="ManualLaunchControlResumed", status="ok"
            ),
            trigger_event=no_track_event,
            details={"phase": "complete", "undocked_event": undocked_event},
        )

    if is_no_fire_zone_exited_event(no_track_event):
        progress_fn("Confirmed clear of station via no-fire-zone exit")
        return RoutineResult(
            action="NoFireZoneExited",
            dispatch=ActionDispatchResult(action="NoFireZoneExited", status="ok"),
            trigger_event=no_track_event,
            details={"phase": "complete", "undocked_event": undocked_event},
        )

    progress_fn("Confirmed clear of station via NoTrack")
    return RoutineResult(
        action="NoTrack",
        dispatch=ActionDispatchResult(action="NoTrack", status="ok"),
        trigger_event=no_track_event,
        details={"phase": "complete", "undocked_event": undocked_event},
    )

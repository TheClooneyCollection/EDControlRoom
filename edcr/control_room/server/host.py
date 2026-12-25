from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, replace
from pathlib import Path

from rich.markup import escape

from edcr.control_room.core import ControlRoomCore, VersionSource
from edcr.control_room.history import now_iso
from edcr.control_room.input_gate import (
    INPUT_WARNING_VERSION,
    ROUTINE_ACTIONS,
    InputAckRequired,
    check_input,
)
from edcr.control_room.routine_stop import RoutineStopMode
from edcr.control_room_state import CommandHistoryEntry, save_control_room_state
from edcr.eddn.messages import EddnUpdate
from edcr.routing.types import Route
from edcr.runtime import RuntimeContext
from edcr.trade_route import TradeRoute
from edcr.tts import SpeechBackend, TTSAnnouncer

_CLIENT_LOCAL_REMOTE_VERBS = {
    "dest",
    "haul",
    "market",
    "set_dest",
}


class HeadlessControlRoomHost(ControlRoomCore):
    def __init__(
        self,
        ctx: RuntimeContext,
        *,
        speech_backend: SpeechBackend,
        version_source: VersionSource,
        record_station_facts: Callable[[list[EddnUpdate]], None],
        write_state_file: Callable[[Path, str], None],
        market_filter: str | None = None,
    ) -> None:
        super().__init__(
            ctx,
            market_filter=market_filter,
            version_source=version_source,
            record_station_facts=record_station_facts,
            write_state_file=write_state_file,
        )
        self._tts = TTSAnnouncer(
            self._config.tts,
            platform_name=self._config.runtime.platform,
            backend=speech_backend,
        )

    def start(self) -> None:
        self._build_controls()
        self._load_saved_state()
        self._log_startup_modes()
        self._bootstrap_ship_state()
        self._announce_startup_greeting()
        self._load_market_json()
        self._start_watcher_loop()

    def close(self) -> None:
        self._finalize_shutdown()

    def say(self, text: str) -> bool:
        """Speak a line on this host's speaker queue, after the callouts already queued; False when speech is off."""
        return self._tts.say(text)

    def mute_callouts(self, muted: bool) -> None:
        """Stop or resume speaking this node's own callouts; the hub voices them meanwhile."""
        self._tts.muted = muted

    def ack_input(self, version: object) -> dict[str, object]:
        if type(version) is not int or version != INPUT_WARNING_VERSION:
            raise InputAckRequired()
        # Publish consent only after the node has actually saved it.
        save_control_room_state(
            self._state_path,
            replace(self._saved_state, input_ack_version=version),
            self._write_state_file,
        )
        self._saved_state.input_ack_version = version
        self._publish_protocol_data_refresh()
        return asdict(self.dependencies.data_source.current())

    def _check_input(self, routine: str) -> None:
        check_input(
            routine, self._saved_state.input_ack_version, self._ctx.binding_lookup
        )

    def submit_input(self, raw_input: str, *, skip_delay: bool | None = None) -> bool:
        """Run one command; returns False when it was refused because a routine was already running."""
        resolved = raw_input
        if skip_delay is True and not raw_input.startswith("!"):
            resolved = f"!{raw_input}"
        parts = resolved.removeprefix("!").lower().split(None, 1)
        if parts:
            verb = {"mult": "multi_leg_haul", "set_dest": "dest"}.get(
                parts[0], parts[0]
            )
            rest = parts[1] if len(parts) > 1 else ""
            if verb == "home" and not rest:
                verb = "dest"
            tracking = verb == "haul" and rest.split(None, 1)[:1] == ["track"]
            if verb in ROUTINE_ACTIONS and not tracking:
                self._check_input(verb)
        if self._is_client_local_remote_command(resolved):
            self._record_web_only_command(resolved)
            self._publish_protocol_data_refresh()
            return True
        refusals_before = self._runtime_state.busy_refusals
        self._backend.submit_input(resolved)
        self._publish_protocol_data_refresh()
        return self._runtime_state.busy_refusals == refusals_before

    def dispatch_destination(
        self,
        destination: str,
        galaxy_map_settle: float,
        *,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        self._debug_log(
            "server_dispatch_destination_received",
            destination=destination,
            galaxy_map_settle=galaxy_map_settle,
            skip_delay=skip_delay,
            raw_command=raw_command,
        )
        self._check_input("dest")
        self._backend.dispatch_destination(
            destination,
            galaxy_map_settle,
            skip_delay=skip_delay,
            raw_command=raw_command,
        )
        self._publish_protocol_data_refresh()

    def dispatch_multi_leg_haul(
        self,
        *,
        source: str,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> bool:
        self._check_input("multi_leg_haul")
        accepted = self._backend.dispatch_multi_leg_haul(
            source=source,
            skip_delay=skip_delay,
            raw_command=raw_command,
        )
        self._publish_protocol_data_refresh()
        return accepted

    def dispatch_haul_loop(
        self,
        *,
        params: dict[str, str] | None = None,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        if not params or params.get("mode") != "track":
            self._check_input("haul")
        self._backend.dispatch_haul_loop(
            params=params,
            skip_delay=skip_delay,
            raw_command=raw_command,
        )
        self._publish_protocol_data_refresh()

    def dispatch_travel(
        self,
        *,
        system: str,
        station: str | None = None,
        manual_landing: bool = False,
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        self._check_input("travel")
        self._backend.dispatch_travel(
            system=system,
            station=station,
            manual_landing=manual_landing,
            skip_delay=skip_delay,
            raw_command=raw_command,
        )
        self._publish_protocol_data_refresh()

    def dispatch_mission_route(
        self,
        *,
        stops: list[dict[str, object]],
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        self._check_input("mission_route")
        self._backend.dispatch_mission_route(
            stops=stops, skip_delay=skip_delay, raw_command=raw_command
        )
        self._publish_protocol_data_refresh()

    def dispatch_spansh_route(
        self,
        *,
        route: Route,
        station: str = "",
        skip_delay: bool = False,
        raw_command: str | None = None,
    ) -> None:
        self._check_input("spansh_route")
        self._backend.dispatch_spansh_route(
            route=route,
            station=station,
            skip_delay=skip_delay,
            raw_command=raw_command,
        )
        self._publish_protocol_data_refresh()

    def persist_trade_route_state(
        self,
        *,
        selected_trade_route: TradeRoute | None = None,
        running_trade_route: TradeRoute | None = None,
    ) -> None:
        if selected_trade_route is not None:
            self._saved_state.selected_trade_route = selected_trade_route
        if running_trade_route is not None:
            self._saved_state.running_trade_route = running_trade_route
        self._save_saved_state()

    def handle_remote_input(
        self, raw_input: str, *, skip_delay: bool | None = None
    ) -> None:
        self.submit_input(raw_input, skip_delay=skip_delay)

    def cancel_active_routine(self, *, stop_mode: RoutineStopMode = "toggle") -> None:
        if stop_mode == "toggle":
            self._handle_interrupt("Remote Ctrl-C")
        else:
            self._handle_routine_stop_request("Remote Ctrl-C", stop_mode=stop_mode)
        sink = self._protocol_event_sink
        if sink is not None:
            sink.publish_data_refresh()

    def _is_client_local_remote_command(self, raw: str) -> bool:
        command_raw = raw[1:].lstrip() if raw.startswith("!") else raw
        parts = command_raw.split(None, 1)
        if not parts:
            return False
        return parts[0].lower() in _CLIENT_LOCAL_REMOTE_VERBS

    def _record_web_only_command(self, raw: str) -> None:
        command_raw = raw[1:].lstrip() if raw.startswith("!") else raw
        parts = command_raw.split(None, 1)
        verb = parts[0].lower() if parts else ""
        rest = parts[1].strip() if len(parts) > 1 else ""
        self._log(f"[dim]Command: {escape(raw)}[/]")
        self._record_history_entry(
            CommandHistoryEntry(
                raw=raw,
                command=verb,
                params={"value": rest} if rest else {},
                timestamp=now_iso(),
            )
        )
        self._log(f"[dim]Use the web page for {escape(verb)}.[/]")

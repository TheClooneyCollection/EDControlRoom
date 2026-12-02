# 0020: Sunset the TUI, Textual-Free Server

## Status

Built on `feat/sunset-tui` (M32, 2026-12-02): steps 1-9 complete. TUI and `connect` are deleted, no-arg startup serves `local`, and the server uses `ControlRoomCore`, `RoutineRunner` and one journal watcher without Textual. Decision A shifted the step 6/7 boundary: step 6 stripped widget access from prompts/replay/backend/interfaces before removing host stubs; step 7 deleted the remaining state and verbs. `PromptState` retains only `haul_params` (rename later). The update check is removed.

Live hub validation is **PENDING after step 9, before merging**: Stop now, Stop after run, pause/resume on `/haul` and a hub page viewing a peer. Keep `NodeLoop` until that check; retain command history for old state files. The suite remains over the 0.0007 s/test budget; EDDN store and market snapshot tests need a performance follow-up. Build-step detail and timings are recorded in the [iteration log](../iteration-logs/2026-12-02-18-47_control-room_sunset-tui-textual-free-server.md); the pre-build design and line references below remain historical context.

## How this runs (user decisions, 2026-12-02)

- All work happens on branch `feat/sunset-tui`, including this refresh. Nothing lands on `main` until step 9 is done.
- Steps are fully serial, one at a time, no parallel workers.
- One release only, after step 9 (Decision 8). The branch lands with rebase plus `git merge --ff-only`, keeping every step commit, then the release is cut.
- Before each step, rebase `feat/sunset-tui` onto `origin/main` and re-grep the members that step touches; the line numbers below are as of `89452bb` (v1.44.0).

## Why

The web Control Room is the operator surface. The Textual TUI (no-arg `control_room.py`) and `connect` still shape the server: `serve` / `lan` / `local` / `hub` / `peer` run `HeadlessControlRoomHost` (`edcr/control_room/server/host.py:90`), a subclass of the Textual `ControlRoomApp(App[None])` (`edcr/control_room/app.py:363`). The host fakes what the App touches: widget stubs (`host.py:35-89`), a `query_one` table (`host.py:127-151`), no-op `set_focus` / `_refresh_*` (`host.py:152-169`), an inline `call_from_thread` (`host.py:170`) and its own watcher thread (`host.py:337-359`). Routines run as Textual thread workers (`app.py:1885-1887`) and check `textual.worker.get_current_worker().is_cancelled` (`workers.py:9,80,113,195`). Textual is still imported by `app.py:60-65`, `workers.py:9`, `prompts.py:9`, `replay.py:7-8`, `interfaces.py:7` (`Input`, for `ReplayInputHost.query_one`, `interfaces.py:216-218`) and `tests/test_hub_relay.py:16-17`.

Costs today:

- `Worker._start` calls `asyncio.create_task`, so a routine starts only on a thread with a running event loop. That is why `NodeLoop` exists (`server/context.py:44`).
- Thread workers run on the default `ThreadPoolExecutor`, so interpreter exit waits for a running routine.
- Any new App method that writes a widget breaks the server until someone adds a stub.
- Tests build Textual `App()`s (hence `CachedThemeVariables`, `tests/builders.py:150`). The suite is over budget: 1,535 tests in 1.27-1.45 s (three runs, 2026-12-02) against 1.0745 s (1,535 × 0.0007).

## Decisions

From the user:

- Delete the TUI: the default no-arg Textual UI and `connect`, plus TUI-only code. No `textual` import anywhere; `textual` leaves `pyproject.toml` and `uv.lock`. Deleted, not kept.
- `control_room.py` with no arguments runs `local`.
- `ship_controls.py` stays as is: `tools/ship_controls.py` (CLI) over `edcr/ship_controls.py`; neither imports Textual.

Proposed (accepted with the plan):

- `ControlRoomApp` becomes a Textual-free `ControlRoomCore` (`edcr/control_room/core.py`); the server uses it directly. No App/core split, no view port: there is one consumer.
- Routines run on a plain `RoutineRunner` (daemon thread plus `CancelToken`). The 9 stop/pause/exclusive semantics land as tests before the switch.
- Thread hand-off stays as on the server today: direct calls, no lock (parity).
- `connect` goes first, the runner second, the default TUI and the App base third (reasons in Build steps).

## Design

### 1. What the server uses today, and what goes

Kept in the core (the server uses it for real):

| Area | Members (app.py unless noted) |
| --- | --- |
| State | ship, market, haul stats, trade routes, saved state, `RuntimeUIState` routine fields (`models.py:155`), TTS, backend, dependencies (`__init__` 451-531) |
| Routines | `FACADE_METHOD_MAP` (`facade.py:365`) for `_cmd_*`, `_dispatch_*`, `_start_delayed_routine`, `_make_*`; `_run_in_thread` 1886; `_clear_routine` 1889; `workers.py` |
| Stop, pause | 1923-2167: interrupt, stop request, pause/resume, enter/exit pause, `_wait_for_haul_resume` 2004, cancel toggle 2011, deferred stop 2074, cancel now 2119, Track only stop 2152 |
| Journal | `_handle_event` 1838, `_sync_status_state` 1251, `_load_market_json`, `_append_journal_event` 2217, watcher loop |
| TTS | `_announce_tts` 1660, `_publish_announcement` 1672, `_announce_tts_for_event` 1688, startup greeting 1218, `say` / `mute_callouts` (`host.py:190,194`) |
| Activity | `_log` 1601 minus the widget write; `_protocol_activity_log` 501 |
| Persistence | `_load/_save_saved_state` 1103/1150, `persist_trade_route_state` (`host.py:283`, used at `server/session_ws.py:450`) |
| Commands | `backend.submit_input` (`backend.py:180`) to `commands.dispatch`; `_refuse_busy` 730; `_check_routine_ready` 1498 |
| Setup | `_build_controls` 1040, reload keymap/config 1054/1079, startup logs, input-target setters 1189-1211 |
| Hub/peer | `_protocol_event_sink` (`serve.py:269`), `dependencies.data_source.current()` (`serve.py:247`), `_saved_state` (`serve.py:560-563`), `_tts.render_announcement` (`serve.py:581`), `ObserverSessionCommandHandler` (`server/commands.py:10`) |

What the web sends, re-checked in `web/` 2026-12-02 (unchanged): `command.submit_input` with `dock`, `undock`, `jump`, `escape`, `boost`, `buy`/`sell <commodity> <amount>`, `pause`, `resume`, `instant on|off`, `say`, `voice set|save`, `home set <system>` (`web/controls.js:374`), `reload_config`, `reload_keymap`; and explicit messages `dispatch_destination`, `dispatch_haul_loop` (incl. Track only), `dispatch_travel`, `dispatch_spansh_route`, `dispatch_multi_leg_haul`, `dispatch_route_all_in_one`, `select_trade_route`, `dismiss_route_recommendation`, `cancel_active_routine`. No web page reads `command_history`, `default_haul` or `history_entries` from hydrate, and none drives a prompt.

Deletable once the TUI is gone:

- Textual UI in `app.py`: `BINDINGS` 364, CSS 370, `compose` 821, `ActivityLog` 261-361, mount and unmount 862-928, panel refreshes 1257-1293, market tabs 1294-1319, picker rendering 1320-1420, replay visibility 1421-1438, activity display order 1439-1491, `_refresh_command_input` 1511, the resume picker 1741-1837, key/input/option handlers 2306-2582, `action_*` 1894-1913 and 2292, SIGINT drain 1914-1922, the update-check worker 1872-1883, `_finalize_shutdown`'s `self.exit()` 2290.
- `connect`: `_mount_remote_runtime` 907, `_handle_backend_event` / `_apply_backend_event` / `_apply_data_state` / `_play_local_announcement` 929-1039, remote exit prompt 2168-2207, `_local_activity_log` 502, `exit_detaches_remote_session` (`backend.py:36`; `app.py:864,962,1169,1441,1499,1580,1606,2023,2076,2121`), `edcr/control_room/client/backend.py` and `connect.py`.
- Prompts: the interactive flows in `prompts.py` (haul, haul search, dest, confirm; `#cmd` writes 123, 264), `PromptState` fields except `haul_params` (which `dispatch_haul_loop` reads, `routines_haul.py:539-586`, set by `dependencies.py:385` and `routines_haul.py:214,309`), the prompt branches of `backend.submit_input` 180-212, `handle_haul_prompt` / `handle_haul_confirm_prompt` on the execution protocol (`dependencies.py:166-168,433-437`).
- Replay and history browsing: `replay.py`, `HistoryState`, `ReplayBrowserState`, the `replay`/`history` verbs, `ReplayInputHost` (`interfaces.py:216`, the last `textual` import in `interfaces.py`).
- Route picker UI: `TradeRoutePickerState.open` (`models.py:96`), presented URL/time and `open/close_trade_route_picker` (`routines_haul.py:377-390`). `selected_route_index` stays until checked: the data source reads it (`dependencies.py:540`) and `selected_or_saved_trade_route` (`routines_haul.py:351`) falls back to the saved route.
- `app_view_actions.py`, `view_actions.py`, `view_models.py`: only the TUI uses them. In `rendering.py`, the panel renderers go (`status_panel_markup` 138 to `trade_route_detail_markup` 433); `activity_line` 518, `read_cargo_inventory` 94, `fmt_duration` 76, `haul_history_summary_lines` 556 and `journal_ledger_lines` 619 stay.
- The host's widget stubs and overrides (`host.py:35-171`).

Kept, to check during the step: command history recording (`_record_history_entry`, `saved_state.history`, `default_haul`) is written to the state file and published in hydrate but read by nothing on the web. Keep it in this plan so old state files load; drop it later (Decision 2).

Found while checking: `/controls` Set home sends `home set <system>`, and the host refuses every `home` command as client-local (`host.py:21-32`, `_CLIENT_LOCAL_REMOTE_VERBS`), logging "Unknown command". With prompts gone, the filter shrinks to verbs that still need a prompt, and `home set` runs.

### 2. Target shape

```
control_room.py [local]          ->  edcr/control_room/cli.py main()
serve | lan | local | hub | peer ->  server/serve.py
                                      HeadlessControlRoomHost(ControlRoomCore)
                                      core.py: state, journal, TTS, persistence, haul stats,
                                               routine dispatch, stop/pause, RoutineRunner
                                      server/app.py: register(ctx) areas over ServerContext
                                      web pages + /api + peer link
```

Plan 0008 is superseded by this plan: its premise ("one `ControlRoomApp` for local and connect UI") no longer holds. What still holds: no snapshot protocol, data-source hydrate messages, explicit execution intents. Those now describe the server and the web pages. 0008 is marked "Superseded by 0020" in its Status, with the carry-over documented. Its Target Shape stays as history. `docs/status/control-room.md` records this server/web architecture.

### 3. Routines without Textual workers

`edcr/control_room/routine_runner.py`:

- `CancelToken`: `cancel()`, `is_cancelled`, a `threading.Event` the sleeper waits on.
- `current_token()` reads a `ContextVar` set inside the routine thread; outside a routine it raises `NoActiveRoutine`, as `get_current_worker` raises `NoActiveWorker`.
- `RoutineRunner(start_thread)`; `start(fn, name) -> RoutineHandle` (`cancel()`, `token`, `join(timeout)`). A new start cancels the previous token (today's `exclusive=True`). `start_thread` is injected: production a daemon `threading.Thread(name=f"routine-{name}")`, tests inline. `cancel_all()` for shutdown.

Semantics to keep, each a test before the switch:

1. Stop now: `handle.cancel()`; `RoutineCancelled` at the next `CancellationProxy` call on controls or watcher (`workers.py:34,126-137`), progress or sleeper tick (`workers.py:118,140-151`); "Routine cancelled." logged; `clear_routine` runs.
2. Cancel during the start delay: the `PendingRoutineCancelled` message (`workers.py:30,171-177,219`).
3. A routine that returns after a cancel still logs "Routine cancelled." (`workers.py:198-199`).
4. Stop after run and pause stay flags (`_haul_stop_requested`, `_haul_pause_requested`) read by `haul_loop_two_way` (`edcr/routines/haul_two_way.py:852`) through `stop_requested_fn` / `pause_requested_fn` (`routines_haul.py:720-722,813`). Stop now during a pause works because `_wait_for_haul_resume` (2004) sleeps with the cancellable sleeper.
5. Stop toggle escalation (`_cancel_active_routine` 2011-2073): first stop after run, second cancel now. `self._routine_worker.cancel()` (2072, 2150) becomes `handle.cancel()`.
6. `clear_routine` identity guard (`workers.py:279-289`): a replaced routine leaves the newer one's state alone.
7. Failed-haul capture skips a cancelled or replaced routine (`capture_failed_haul` / `record_failed_haul`, `workers.py:257-277`).
8. Shutdown cancels the routine and the watcher. Today only the TUI does (`app.py:2288-2289`); the server's `close()` (`host.py:182`) gains cancel plus a 1 s join.
9. Track only runs no routine; every stop ends it (`_stop_haul_tracking` 2152).

Exclusive start already has a refusal in front of it: a web or API Start over a running or paused haul is refused by `check_routine_ready` (`workers.py:98`; `routines_haul.py:205,601,743`). The runner's cancel-previous stays as the backstop.

Call sites:

- Textual worker API: `workers.py:9,80,84,113-115,195,198,254,258`; `app.py:1868-1869` (`_start_watcher`), `1872-1883` (update check), `1885-1887` (`_run_in_thread`), `2288-2289`.
- Via `_start_delayed_routine` (unchanged, get the runner through the facade): `routines_trade.py:117,213,314`, `routines_movement.py:18,44,73`, `routines_station.py:31,63`, `routines_travel.py:106`, `routines_nav.py:94`, `routines_spansh.py:64`, `routines_haul.py:529,713,806`.
- Explicit cancel checks: `routines_trade.py:279`, `facade.py:116-117`, `interfaces.py:137`.
- `call_from_thread` (becomes a direct call or is dropped): `routines_haul.py:80,510,517,522,523,725`, `routines_trade.py:281,305,309,312`, `workers.py:87-92,121,179,181,199-254,265`, `app.py:2005,2009`; protocols `interfaces.py:142`, `workers.py:76`.
- Tests on the Textual API: `get_current_worker` patches in `tests/test_control_room_events.py:245,265,291` and `tests/test_control_room_haul_history.py:98`; `tests/test_hub_relay.py:16-17,96-115` (a Textual `App` with an `@work` routine, for `NodeLoop`); `FakeWorker` and `WorkerGroupStub` in `tests/control_room_harness.py:31,163`.

### 4. Journal watcher

One `run_watcher_loop(journal_dir, stop, handle_event, sync_status, load_market, refresh_haul, refresh_s)` on a plain thread replaces `workers.start_watcher_loop` (`workers.py:79`) and `host._watch_loop` (`host.py:343`). Keep the host's 0.1 s idle sleep (`host.py:359`); `JournalWatcher.poll` sleeps too (`edcr/state.py`).

### 5. No-arg start

Today `local` (`app.py:2729`) serves on `127.0.0.1` and prints the URL; nothing in the repo opens a browser. No arguments becomes `local` and, like it, prints the URL without opening a browser.

## Build steps

Each step is one commit (or a short run of commits) with its tests on `feat/sunset-tui`; `uv run python3 -m unittest discover -s tests` green; `Ran N tests in` recorded before and after in the iteration log; ruff and pyright clean. User docs change in the step that removes the feature, so docs never describe a missing mode.

Order: `connect` first, because it is independent and removes the remote branches the later steps would otherwise have to carry. The runner comes before the TUI deletion, so the safety-critical change is tested and live-checked on the hub while the rest is unchanged, and the big deletion is then a move with semantics already pinned. The App base cannot go before the runner anyway: routines need Textual workers until then.

1. **Remove `connect`.** Delete `client/backend.py`, `client/connect.py`, the `connect` choice and branch and `--client-name` / `--claim-operator` (`app.py:2691,2716-2720,2763-2775`), the remote branches listed in Design 1, and `exit_detaches_remote_session`. Move `client/target.py` to `edcr/control_room/protocol/target.py` for `tools/scratch/scratch_control_room_remote.py` (and `tests/test_scratch_control_room_remote.py`). Delete `tests/test_control_room_client.py` (42) and the 3 remote exit prompt tests in `tests/test_control_room_commands.py`. Docs: `docs/operators/control-room-remote.md`, the TUI client and `--no-tts` same-machine paragraphs in `docs/user/getting-started.md:70-94`, `docs/user/troubleshooting.md`, the connect notes in `docs/status/control-room.md` (the 0008 bullet and the "Known live-only connect bug").
2. **Runner.** `routine_runner.py` with tests (inline `start_thread`): cancel wakes a waiting sleeper at once, a new start cancels the previous token, the context var is per thread, `cancel_all`, `join`. No wiring.
3. **Routines on the runner.** First add the 9 semantics (Design 3) as tests through the headless host while routines still run on Textual workers, and see them pass; then switch. `workers.py` drops `textual`; `_run_in_thread` returns a `RoutineHandle`; `_routine_worker` holds it; the sleeper waits on the token event in 0.1 s slices; `close()` cancels and joins. Rewrite the 4 `get_current_worker` patches, `FakeWorker` / `WorkerGroupStub`, and the `test_hub_relay.py` Textual routine. Live hub check before step 4: Stop now, Stop after run, pause and resume mid-haul, from `/haul` and from a hub page on a peer.
4. **One watcher loop.** `run_watcher_loop` on a plain thread; delete `host._watch_loop`, `workers.start_watcher_loop` and `_start_watcher`. Tests with an injected clock and stop event. Repeat the live hub check (Stop now, pause and resume), since routines wait on the events this loop feeds.
5. **No TUI.** Move `main()` (`app.py:2684`) and the LAN detection helpers (`app.py:2583-2683`) to `edcr/control_room/cli.py`; no arguments means `local`; `control_room.py` calls `cli.main` and drops its `app` re-exports (moved to their modules or deleted with their tests; `tests/test_control_room_cli.py` retargets). `ControlRoomApp` is no longer launched, but still exists. Docs: README "Terminal Control Room (TUI)" block (`README.md:127-138`) and `docs/assets/tui-control-room.png`, the "terminal Control Room" in What You Get (`README.md:54`), the `haul search` TUI line (`README.md:76`), Quick Start, `docs/user/getting-started.md`, `install.md`, `commands-reference.md`, `haul-workflow.md`, `hub.md`, `background-input.md`, `docs/user/README.md`, `docs/README.md`, `docs/operators/control-room.md`. The README TOC changes only if a section heading changes (none planned; check).
6. **Core without the App base.** Before deleting the host stubs, grep `edcr/` for `query_one`, `set_focus` and `_refresh_*` callers and remove or fold each. Rename `ControlRoomApp` to `ControlRoomCore` in `core.py`, drop `App` and every Textual UI member (Design 1), and fold the host's stubs and overrides away. `HeadlessControlRoomHost(ControlRoomCore)` keeps `say`, `mute_callouts`, `submit_input` filtering, `dispatch_*` refreshes, `persist_trade_route_state`. Delete `app_view_actions.py`, `view_actions.py`, `view_models.py` (and `test_control_room_view_actions.py` 4, `test_control_room_view_models.py` 7), the panel renderers in `rendering.py`. Tests: `HarnessApp` and `ShutdownHarnessApp` (`tests/control_room_harness.py:91,171`) and `_ProtocolHarnessApp` (`tests/test_control_room_protocol.py:50`) build the core (base swap, no `App()`); `CachedThemeVariables` (`tests/builders.py:150`) goes; delete widget, key, focus, auto-follow (`test_control_room_activity_log.py`), exit-binding and SIGINT-drain tests; retarget `test_binding_conflicts.py:134` and `test_route_recommend_node.py:125`. Run the timing report after this step.
7. **No prompts, replay or picker UI.** Delete `replay.py`, the prompt flows in `prompts.py` (and `test_control_room_prompts.py` 8), the dead `PromptState` / `HistoryState` / `ReplayBrowserState` / picker fields (`models.py:96-154`), `ReplayInputHost`, the prompt branches of `backend.submit_input`, `handle_haul_prompt` / `handle_haul_confirm_prompt`. Shrink `_CLIENT_LOCAL_REMOTE_VERBS` to verbs that only opened a prompt (they log "use the web page" instead of "Unknown command"); `home set` runs. Tests: delete prompt and replay tests; add `home set` through `submit_input`.
8. **Drop the dependency.** `uv remove textual` (updates `pyproject.toml` and `uv.lock`; `rich` stays a direct dependency, 18 modules under `edcr/` and `tools/` import it). Guard test: no `.py` file under `edcr/`, `tools/`, `tests/` or the repo root imports `textual` (a source scan, no subprocess).
9. **Docs and plans.** 0008 marked superseded (Design 2); `docs/status/control-room.md` and `docs/status/README.md`; AGENTS.md (only `ship_controls.py`, `AGENTS.md:98,105`, which stays correct); iteration log; archive refresh. Then open the PR from `feat/sunset-tui`, land it with rebase plus ff-only, and cut the one release (Decision 8).

Test estimate (counts 2026-12-02): 42 (`test_control_room_client.py`) + 3 (remote exit) + 8 (prompts) + 11 (view actions and view models) + 3 (auto-follow) + about 40-60 TUI-only tests spread over bindings, commands, dispatch, events, protocol and server (keys, focus, replay, picker, exit prompt, SIGINT drain) go: about 105-125 of 1,535, leaving about 1,410-1,430. About 260 tests in the harness files (`bindings` 66, `commands` 49, `dispatch` 77, `events` 16, `haul_history` 28, `activity_log` 6, `protocol` 18) are rewritten by a base-class swap. Runtime: the Textual-building modules take about 0.35 s per module run (harness files 0.24, `prompts` 0.06, `client` 0.01, `protocol` included), plus `test_hub_relay` 0.11 and `test_control_room_server` 0.11 which touch Textual partly. I expect 0.15-0.25 s less, to about 1.05-1.2 s, against a budget of about 0.99 s for 1,420 tests; likely still over, so the timing report runs after step 6 and again after step 8, and the remaining hotspots go to a follow-up.

## Risks

- **Stop/cancel semantics.** Stop now mid-haul is a safety stop. The 9 semantics land as tests in step 3 before the switch; the live hub check gates step 4 and repeats after it.
- **Exclusive start.** Textual cancels the old worker when a new one starts. The runner does the same, behind the `check_routine_ready` refusal, so a missed refusal path cannot run two routines on one set of controls.
- **Daemon threads.** A daemon routine thread dies at exit mid-keypress. `close()` cancels and joins first so held keys release through the normal cancel path.
- **Thread safety.** The server already mutates state from watcher, routine, web loop and `NodeLoop` threads with no lock. This plan keeps that unchanged, no better and no worse.
- **Event loop assumption.** `NodeLoop` and handlers may rely on dispatch happening on a loop thread. Leave `NodeLoop` in place; simplify it only after a live check.
- **Deleting something the web uses.** Design 1 lists what the web sends; each deletion step re-greps `web/` and the `server/` modules for the member, and the server round-trip tests cover the web commands. `selected_route_index` and command history are kept until shown unused. Step 6 greps `query_one` / `set_focus` / `_refresh_*` before the host stubs go.
- **Branch drift.** `main` keeps moving while the steps run serially on `feat/sunset-tui`. Rebase onto `origin/main` before each step and re-grep its members; a long-lived branch is the price of one release.
- **Users on the TUI or `connect`.** Both go without a deprecation release. The release notes and README say the web page replaces them.
- **Test timing.** No step adds a subprocess or a real sleep: runner tests use inline threads and token events, the watcher an injected clock, the guard a source scan.

## Decisions (confirmed with the user, 2026-11-19)

1. No arguments does not open a browser; it prints the URL like `local`.
2. Command history (`saved_state.history`, `default_haul`, the hydrate `command_history`) stays in this plan so old state files load; drop it in a follow-up once nothing reads it.
3. `help` / `commands` stay as they are. No web page has a free-text command box (`/controls` buttons send fixed strings), so nothing sends them; `replay` / `history` go.
4. Keep both `ControlRoomCore` (logic) and `HeadlessControlRoomHost` (say, mute, the command filter). Merge later if the host stays thin.
5. `current_token()` outside a routine raises `NoActiveRoutine`, as Textual does.
6. `close()` cancels a running routine on exit and joins for 1 s.
7. `NodeLoop` is not simplified in this plan; note it in status.
8. One release after step 9, titled for the TUI sunset; `pyproject.toml` version per the release style.

## Decisions (confirmed with the user, 2026-12-02)

9. One release only, after step 9 (restates 8: no intermediate releases).
10. Steps run fully serial; no parallel workers.
11. All work, including this refresh, happens on `feat/sunset-tui`, never on `main`.

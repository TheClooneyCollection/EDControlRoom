# 0031: Codebase Health, Part 2 (M31)

## Status

Plan ready 2026-12-02. Nothing built yet. Source: `docs/research/0012-codebase-health-pathways.md` steps 4-5, plus the two M30 leftovers in `docs/status/control-room.md`.

## Scope

1. M30 leftovers: per-module logger names in `edcr/control_room/server/`, and pages link `tokens.css` + `components.css` directly instead of the `@import`-only `web/haul-ui.css`.
2. pyright basic mode in CI, leaf modules only.
3. `tests/builders.py` for shared config and fakes, then split `tests/test_control_room.py` by test class.

No behavior change. Full suite green and ruff clean after every commit. Keep the 0.0007 s/test budget. Out of scope: typing the JSON boundaries, widening pyright past the leaf set, the research step 6 items.

## Measurements (2026-12-02, `main` at 7337d7c)

- Nine server modules (`eddn_api`, `haul_search`, `hub_api`, `markets_api`, `missions_api`, `route_compare`, `session_ws`, `time_model`, plus `app` via `__name__`) all log as `edcr.control_room.server.app`. Three tests assert that name: `tests/test_hub.py:1536`, `tests/test_control_room_server_database.py:260`, `tests/test_control_room_server.py:2532`. Nothing in `edcr/`, `tools/` or docs filters on it; the root file handler logs every `edcr.*` name.
- `web/haul-ui.css` is three lines (two `@import`s). Eleven pages link it at line 9. `server/pages.py` serves assets by extension, so deleting the file needs no server change. Tests reference it at `tests/test_control_room_server.py:1147,2284`.
- pyright 1.1.414 basic, whole `edcr/`: 374 errors (top: `control_room/facade.py` 41, `control_room/app.py` 39, `routines/_base.py` 35). The 23 top-level `edcr/*.py` modules with no `edcr` imports: 4 errors, 3 in `binding_editor.py` (two `reportOptionalMemberAccess`, one `ElementTree` return type) and 1 in `fleet_carrier.py:270` (returns a tuple with `None` members as `Coords | None`).
- `tests/test_control_room.py` is now 6704 lines: shared helpers (lines 81-590) then ten classes. `_make_timing_config` is copied into `test_control_room.py`, `test_control_room_server.py`, `test_control_room_protocol.py`, `test_control_room_client.py`; `_make_config` into the first three. They match except `activity_log_max_lines` (a parameter in one) and protocol's `tts.phrases`. Three files import `_FakeVersionSource` / `_CachedThemeVariables` from `tests.test_control_room`.

## Defaults chosen (no user decision needed)

- Logger names: `logging.getLogger(__name__)` in each module. Log lines will show the real module, which is the point.
- `web/haul-ui.css` is deleted, not kept as a shim. Each node serves its own pages, so no old page can ask for it.
- pyright lives in a non-default dependency group `typecheck = ["pyright[nodejs]==1.1.414"]`, run as `uv run --group typecheck pyright`. The `dev` group installs on every `uv sync`, including the hub and peers, and the `nodejs` extra pulls a Node binary they do not need.
- The pyright scope is an explicit `include` list of the 23 leaf files, not a glob, so a new import cannot quietly drop a file out of scope.
- Harness stubs used only by the control room tests go to `tests/control_room_harness.py`. `tests/builders.py` holds only what several test files share.

## Plan

Parts A, B and C run in parallel on their own branches off the mission branch. Ownership is disjoint except `tests/test_control_room_server.py`: A edits two CSS asserts and one `assertLogs` line, C replaces the helper block at the top. Different hunks, so the later one rebases cleanly. Land A first, then B, then C.

### Part A: worker `logs-css`

Owns: `edcr/control_room/server/*.py` logger lines, `web/*.html`, `web/haul-ui.css`, the three `assertLogs` lines and the two CSS asserts listed above.

1. `refactor(control-room): name server loggers after their module`: replace `logging.getLogger("edcr.control_room.server.app")` with `logging.getLogger(__name__)` in the eight modules. Point each `assertLogs` at the module that emits the line (find it by the message). Leave `sink.py`'s `edcr.control_room.server.activity` alone: it is a named channel, not a module logger.
2. `refactor(web): link tokens and components CSS directly`: in the eleven pages replace the `haul-ui.css` link with `tokens.css` then `components.css`, at the same spot so per-page `<style>` blocks still come after. Delete `web/haul-ui.css`. Update the two tests; add one that `/assets/haul-ui.css` is now 404 only if a test already pins the asset list. Fix the stale `haul-ui.css` comments (`web/routes.html:82`, `tests/test_control_room_server.py:2079`).

Self-check: `grep -rn '"edcr.control_room.server.app"' edcr tests` is empty; `grep -rn haul-ui.css web edcr tests` is empty. Start the Control Room locally and screenshot `/haul` (no `#route=`), `/routes`, `/config` before and after: no visual change.

### Part B: worker `pyright`

Owns: `pyproject.toml`, `uv.lock`, `.github/workflows/tests.yml`, `AGENTS.md` (Lint section), and type-only fixes in the 23 leaf modules.

1. `chore: add pyright typecheck group and config`: `[dependency-groups] typecheck = ["pyright[nodejs]==1.1.414"]`. `[tool.pyright]` with `typeCheckingMode = "basic"`, `pythonVersion = "3.12"`, `include = [...]` (the 23 files, one per line, comment: grow this list, never shrink it), `venvPath = "."`, `venv = ".venv"`. `uv lock`, commit `uv.lock`. Confirm plain `uv sync` does not install pyright.
2. `fix: resolve pyright findings in leaf modules`: the four errors. Type-level fixes only (narrowing, `assert x is not None` where the value is provably set, a correct return annotation). If a fix would change runtime behavior, use `# pyright: ignore[<rule>]` with a one-line reason instead and list it in the report. `fleet_carrier.py:270` may be a real bug; report it, do not fix it here.
3. `ci: run pyright on leaf modules`: add a `uv run --group typecheck pyright` step to the existing `lint` job in `tests.yml`. Do not add a new workflow file: the Discord failure notify watches the `Tests` workflow by name. Validate with the AGENTS.md YAML one-liner. Run it on the branch with `gh workflow run tests.yml --ref <branch>`.
4. `docs: add pyright to lint instructions`: one line in AGENTS.md Lint: run `uv run --group typecheck pyright` before committing.

Self-check: `uv run --group typecheck pyright` prints 0 errors; the CI `lint` job is green.

### Part C: worker `test-split` (sequential inside)

Owns: `tests/builders.py` (new), `tests/control_room_harness.py` (new), `tests/test_control_room*.py` helper blocks, the new split test files.

1. `test: add shared config builders`: `tests/builders.py` with `make_timing_config()`, `make_app_config(journal_dir, *, activity_log_max_lines=2000)`, `make_runtime_context(...)` (today's `_make_context`, same keyword params), `FakeVersionSource`, `CachedThemeVariables`. Swap the copies in `test_control_room.py`, `test_control_room_server.py`, `test_control_room_protocol.py`, `test_control_room_client.py` to use them. Protocol keeps its arrival phrase with `dataclasses.replace` at its call site, not a new builder parameter. Same test count before and after.
2. `test: move control room harness stubs into a module`: the rest of lines 81-590 (`_FakeWorker`, `_InputControllerStub`, `_HarnessApp`, `_ShutdownHarnessApp`, the other stubs) to `tests/control_room_harness.py`, names without the leading underscore. Pure move.
3. `test: split control room tests by feature`: one file per class, moved whole, no test edited:
   - `test_control_room_cli.py` (`ControlRoomCliTests`)
   - `test_control_room_commands.py` (`ControlRoomCommandTests`, `HaulStatsCommandTests`)
   - `test_control_room_bindings.py` (`ControlRoomBindingsTests`)
   - `test_control_room_dispatch.py` (`ControlRoomDispatchTests`)
   - `test_control_room_activity_log.py` (`ActivityLogTests`)
   - `test_control_room_events.py` (`ControlRoomEventReducerTests`, `ControlRoomFailureMessageTests`)
   - `test_control_room_prompts.py` (`ControlRoomPromptStateTests`)
   - `test_control_room_haul_history.py` (`HaulRunHistoryTests`)
   Each new file keeps the `setUpModule` UTC timezone fixture and imports only what it uses. Delete `tests/test_control_room.py`. The bindings and dispatch files stay large (about 1900 lines each); splitting inside a class is not in this mission.

Rules: no assertion or test body changes. Before and after each commit, `uv run python3 -m unittest discover -s tests` must report the same `Ran N tests`. `grep -rn "tests.test_control_room\b" tests tools` must end empty. `uv run ruff check .` clean (unused imports in the new files will show here).

## Integration (interface)

- Mission branch from `main`. Each part rebases onto it; land A, B, C in that order, rebase and `merge --ff-only`, keep every commit, never squash.
- After all three: full suite green with the same test count as `main`, within 0.0007 s/test; `uv run ruff check .`, `uv run ruff format --check .`, `uv run --group typecheck pyright` clean; CI `Tests` green with the Discord notify path unchanged.
- Update `docs/status/control-room.md` (drop the two M30 nits) and `docs/status/ci-release.md` (pyright in CI); add iteration logs with `tools/iteration_logs.py`, run `validate` and `render-archive` before pushing.
- Push to `main` redeploys the VPS EDDN listener. Nothing here touches `edcr/eddn/`, so no `MIGRATIONS` step.

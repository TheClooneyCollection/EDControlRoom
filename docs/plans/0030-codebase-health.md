# 0030: Codebase Health, Part 1 (M30)

## Status

Decisions from the user 2026-12-02. Parts A-C and review follow-ups implemented on the M30 branch; integration and CI are pending. Source: `docs/research/0012-codebase-health-pathways.md`.

## Scope (user decision)

M30 does research steps 1-3:

1. ruff lint and format, in a dev dependency group and CI.
2. Split `edcr/control_room/server/app.py` into per-area modules.
3. No-build web cleanup: directory asset handler, `web/lib/` ES modules, ES module test support, CSS split.

Later missions: pyright basic on leaf modules (research step 4), `tests/builders.py` and the `test_control_room.py` split (step 5), then the step 6 items.

## Start condition

M29 (PR 27) lands first. It adds `/missions` routes to `server/app.py` and edits `web/nav.js`. M30 code work starts only after PR 27 is on `main`: branch from that `main`, or rebase onto it before Part A starts. Part A reformats every file, so nothing from M29 may still be in flight.

## Measurements (2026-12-02, `main` at a0de415, ruff 0.17.6)

- `E,F,I,B,UP` at line length 88: 7153 findings. 6484 are E501.
- `ruff format` at 88 changes 281 files.
- After format plus safe `--fix`: 1755 left. E501 1465 (long strings and comments the formatter does not split), E402 191 (48 in `server/app.py`, the rest mostly `tests/` and `tools/`), B023 61 (all in `tests/`), and fewer than 40 others.
- Possible real bugs, fix by hand: F821 `RoutineResult` (`edcr/control_room/app.py:1757`), `TradeRoute` (`edcr/control_room/rendering.py:378,404`), `Path` (`edcr/routines/haul_multi_leg.py:76`); F841 in `edcr/control_room/routines_haul.py:570` and `server/app.py:2686`. Check each: if it is only a quoted annotation, add the import under `TYPE_CHECKING`.

## Decisions (from the user)

- Format the whole repo at the start of M30, in one commit, then enforce `ruff format --check` in CI.
- Line length 88 (ruff default).
- Default scope 1-3 as above.

Consequence of 88: E501 goes in the global ignore list. The formatter owns line length for code, and the 1465 leftover long strings and comments are not worth hand-wrapping. Say so in a comment in `pyproject.toml`.

## Plan

Order: A, then B and C in parallel. Part A touches nearly every Python file, so it runs alone and lands on the mission branch first. B owns `edcr/control_room/server/` plus the tests that patch it. C owns `web/**`, `tests/node_flow.py` and the web tests. The one shared file is `server/app.py`: C changes only the asset handler, and B moves it into `server/pages.py`. So B does the `pages.py` move first, and C starts its server change only after that commit is on the mission branch (C's web/lib and test work can start at once).

Every commit keeps `uv run python3 -m unittest discover -s tests` green and passes `uvx ruff check` and `ruff format --check` (after Part A). Keep history linear: rebase, never merge.

### Part A: worker `ruff` (alone, first)

Owns: `pyproject.toml`, `uv.lock`, `.github/workflows/tests.yml`, and the repo-wide format/fix commits.

Commits, in order:

1. `chore: add ruff dev dependency and config`: `[dependency-groups] dev = ["ruff==<pinned>"]` (`uv sync` installs the dev group by default, so CI and agents get it). `[tool.ruff]` with `line-length = 88`, `target-version = "py312"`, and `extend-exclude` for anything generated or vendored. `[tool.ruff.lint] select = ["E", "F", "I", "B", "UP"]`, `ignore = ["E501"]`. Run `uv sync` and commit `uv.lock`.
2. `style: format repo with ruff` (pure `ruff format .`, no other change). Then add its hash to a new `.git-blame-ignore-revs`.
3. `style: apply ruff safe fixes` (pure `ruff check --fix`, safe fixes only; no unsafe fixes).
4. `fix: resolve ruff undefined-name and unused-variable findings`: the F821 and F841 items listed above, by hand.
5. `chore: baseline remaining ruff findings`: record what is left in `[tool.ruff.lint.per-file-ignores]`, one entry per file with only the codes that file has. Add a comment: baseline, shrink only, never add to it. Expect `tests/*` to need B023 and E402. `server/app.py`'s E402 entry goes away as Part B empties the file. No inline `# noqa` for the baseline.
6. `ci: run ruff lint and format checks`: a `lint` job in `tests.yml` (ubuntu, `uv sync`, `uv run ruff check .`, `uv run ruff format --check .`). Putting the job inside the `Tests` workflow keeps it under `discord-workflow-failure-notify.yml`, which watches that workflow by name; do not move it to a new workflow file. Validate the YAML with the AGENTS.md one-liner before pushing.
7. Add a short Lint section to AGENTS.md Testing: run `uv run ruff check .` and `uv run ruff format .` before committing.

Self-check: the full suite passes and its runtime does not change (format is behavior-free). `git diff --stat` for commit 2 shows only whitespace and quote changes (`git diff -w --stat` should be small). Run the new CI job on the branch with `gh workflow run tests.yml --ref <branch>`.

### Part B: worker `server-split` (after A; sequential inside)

Owns: `edcr/control_room/server/**`, `tests/test_control_room_server.py`, `tests/test_hub.py`, `tests/test_hub_relay.py`, `tests/test_eddn_routes.py`, `tests/test_route_compare_endpoint.py`, and other tests only where a `patch("edcr.control_room.server.app...")` target must follow moved code.

Steps, one commit each, suite green each time:

0. `refactor: add ServerContext for the observer server`: frozen dataclass in `server/context.py` holding the `build_observer_server_app` params plus derived helpers (`require_http_auth`, `ask_hub`, `node_loop`). The builder builds one and the closures read from it. No behavior change.
1. `server/pages.py`: web pages, assets, favicon, and their constants. Land this first and tell interface, since Part C waits on it.
2. `server/session_ws.py`: session WebSocket handling and `relayed_session`.
3. `server/haul_search.py`: already module-level code, a move.
4. `server/route_compare.py`.
5. `server/markets_api.py`: recent markets, market compare, trips, station facts, carriers.
6. `server/eddn_api.py`: status, export/import, routes, cheapest, services.
7. `server/hub_api.py`: hub status, nodes, voice, peer link, node action/read.
8. `server/time_model.py`.
9. `server/missions_api.py` for the M29 `/missions` routes (or fold them into the closest module if they are small; decide from the landed code).

Line ranges in research 0012 predate M29 and Part A's format; find each area by name, not by line.

Rules:

- Each module exposes `register(ctx: ServerContext) -> list[BaseRoute]`. `build_observer_server_app` ends as a short assembler that concatenates them in the current route order. Keep the order exactly, including `/api/input-timing` registered twice with different methods.
- Before each move, `grep -rn 'server.app' tests/` and move every `patch()` target with the code in the same commit.
- Re-export names tests import from `server.app` (`build_observer_server_app`, `_server_hydrate_data`, `_handle_session_message`, `_handle_session_message_async`, `RouteCompareError`) until the last step, then point the tests at the new modules and drop the re-exports.
- Shared mutable state (`node_loop`, `channel_id` in `relayed_session`) moves last within its module and lives in `ctx` or an explicit small state object, never module globals.
- Behavior stays the same. Do not fix bugs found during the move; list them in the report instead.
- Production callbacks stay required (AGENTS.md); no default no-op parameters on `register` or `ServerContext`.

Self-check: full suite green after each commit; `server/app.py` ends at a few hundred lines; `uvx ruff check` clean with the `server/app.py` baseline entry removed. Start the Control Room locally once and open every page plus `/api/nodes` to confirm nothing 404s.

### Part C: worker `web-lib` (after A; parallel with B)

Owns: `web/**`, `tests/node_flow.py`, the `tests/test_*_web.py` and `tests/test_*_page.py` files, and (after B's step 1) the asset handler in `server/pages.py` plus its tests.

Steps, one commit each:

1. `test: let Node flows import ES modules`: extend `tests/node_flow.py` (or the scripts it runs) so a flow can set DOM stubs on `globalThis` and then `await import(pathToFileURL(...))` a module. Keep `NodeFlow`'s start-at-import design from M27. Port one existing web test to show it.
2. `feat(control-room): serve web assets by extension` (after B step 1): replace the allowlist with a handler that serves any file under `web/` with an allowed extension (js, mjs, css, png, svg, html if needed) by mapped media type. The route needs a `:path` converter so `/assets/lib/dom.js` works. Reject `..`, absolute paths and symlinks that resolve outside `web/`; tests cover traversal, unknown extension, missing file, and `lib/` paths.
3. `web/lib/dom.js` exporting `escapeHtml`. Convert `services.js` to `<script type="module">` and delete its copy. Then convert the other pages that copy `escapeHtml`, one commit per page or a few small pages together.
4. `web/lib/format.js` (`formatCredits` and other shared formatters) and `web/lib/socket.js` (one `/session` WebSocket reconnect helper), replacing the copies in `controls.js`, `haul-ui.js`, `multi-haul.js`, `travel.js`, `fc-management.js` and the M29 missions page if it has one.
5. CSS: split `web/haul-ui.css` into `web/tokens.css` and `web/components.css`, then move per-page `<style>` blocks (8 pages) into `components.css` where they are shared. Page-only rules may stay on the page.

Rules:

- Modules are deferred and strict. Pages that rely on classic script order (`nav.js` sets `window.EDCRNode`) must keep working; convert `nav.js` last or keep it classic and read its global after load.
- No build step, no new runtime dependency, no Node requirement on the hub or peers. Node stays optional for tests, which skip without it.
- No visual change intended. For each converted page, compare a screenshot before and after (headless check per AGENTS.md: open `/haul` without a `#route=` fragment).

Self-check: full suite green, each Node flow still runs, `grep -n "function escapeHtml" web/*.js` returns nothing outside `web/lib/`.

## Integration (interface)

- Mission branch from `main` after PR 27 lands. A lands first. Then B and C each rebase onto it. C's step 2 rebases onto B's step 1.
- Keep the 0.0007 s/test budget. Part C's new ES module flows must start at import like the M27 flows.
- Update `docs/status/control-room.md` and `docs/status/ci-release.md` and add iteration logs with `tools/iteration_logs.py`; refresh the archive before pushing.
- Every push to `main` redeploys the VPS EDDN listener. Part A touches `edcr/eddn/` formatting only; no schema change, so no `MIGRATIONS` step.

# 0028: Test Suite Speed (M27)

## Status

Decisions from the user 2026-12-01. Not built yet.

## Why

The AGENTS.md budget is 0.0007 s per executed test: 1509 tests means 1.056 s. Main measured 1.805 s. In M6 (2026-11-19) the suite was 0.9 s for 1295 tests. Since then, six more web tests that each start their own `node` process have landed.

## Findings (2026-12-01)

- The machine was heavily loaded (load average 56-93 on 14 cores, with M25 and other agents running). Local runs gave 1.88, 2.11 and 2.38 s. **These numbers are not evidence** (user decision). Use them only to find hotspots.
- Seven Node web flows run one after another, each as its own `subprocess.run(["node", "-e", SCRIPT])`. Each costs ~43 ms to start Node plus 10-35 ms of script, about 0.43 s in total:
  `test_haul_eddn_web`, `test_control_room_cheapest_page`, `test_routes_allegiance_web`, `test_fc_management_web`, `test_eddn_status_web` (2), `test_input_timing_page` (1 of 7 tests).
  Every script is a static string. Each reads `web/*.js` and fakes the DOM and `fetch` in-process, with no server and no per-test input. That means they can start before their test runs.
- Python hotspots (per-file totals, loaded machine): `test_control_room` 0.21 s/264, `test_market_snapshot` 0.13 s/17, `test_hub_relay` 0.12 s/29, `test_haul_two_way` 0.12 s/58, `test_control_room_server` 0.11 s/70, `test_hub` 0.09 s/38, `test_control_room_cheapest` 0.05 s/12, `test_control_room_services` 0.05 s/13. M6 already did the cheap wins (shared-loop TestClient, UTC adapters, seed bytes, in-memory state writes), so expect modest gains here.
- CI is noisy too. ubuntu `test_timing` ran 2.6-6.4 s and ubuntu `unittest` 2.5-4.5 s on the last three `main` runs. `tests.yml` has `workflow_dispatch`, so a branch can be run on demand.

## Decisions (from the user)

- Do both Part A (Node flows) and Part B (Python hotspots).
- Node flows start in parallel when their module is imported (chosen over one Node process with worker threads, and over `setUpModule`).
- Don't use today's loaded-machine numbers as proof. Prove with CI, or measure locally later on an idle machine (below).

## Plan

Parts A and B touch disjoint files, so they can run in parallel. Neither part edits `edcr/` or `web/`, so there is no overlap with M25 (`server/app.py`, `web/*.js`). Part A's flows read `web/*.js` at run time, so if M25 changes page behavior, rebase onto main and rerun them.

### Part A: worker `node-flows`

Owns: new `tests/node_flow.py`; `tests/test_haul_eddn_web.py`, `tests/test_control_room_cheapest_page.py`, `tests/test_routes_allegiance_web.py`, `tests/test_fc_management_web.py`, `tests/test_eddn_status_web.py`, `tests/test_input_timing_page.py`.

Interface (fixed):

```python
class NodeFlow:
    """Starts `node -e script` (cwd = repo root, stdin DEVNULL, pipes captured) at construction if node exists."""

    def __init__(self, script: str) -> None: ...
    def assert_passes(self, test: unittest.TestCase) -> None:
        """Skip if node is missing; otherwise wait and assert returncode 0, showing stdout + stderr on failure."""
```

- Each module builds its flows at import, after the script constants: `DATABASE_RUN = NodeFlow(DATABASE_FLOW)`. Scripts now defined inside test methods (cheapest page, FC management, input timing) move to module constants, text unchanged.
- An `atexit` hook kills and reaps any flow that never got awaited (for example a filtered run), so no Node processes are left behind.
- Keep every script's assertions and each test's name and skip reason. `test_input_timing_page` now gets the same rc + output assertion instead of `check=True`.
- Self-check: break one assertion in one script and confirm the failure output still shows the Node error. Run each file alone and run the full suite. Confirm no `node` processes are left after an interrupted run.

### Part B: worker `py-hotspots`

Owns: `tests/test_market_snapshot.py`, `tests/test_hub_relay.py`, `tests/test_control_room_server.py`, `tests/test_hub.py`, `tests/test_haul_two_way.py`, `tests/test_control_room_cheapest.py`, `tests/test_control_room_services.py`, `tests/test_control_room.py`, plus `tests/fixtures/*` and `tests/shared_loop.py`.

- Test-only changes. Do not edit `edcr/` or `web/`. If a real saving needs production code, stop and report it to interface with the measured gain.
- Keep every assertion and behavior. Only setup may change: share immutable fixtures per class or module, keep state in memory where persistence isn't what's under test, build each app/client once, and remove repeated temp dirs and SQLite opens.
- Find hotspots per file with `tools/report_test_timing.py tests.<module>`. Before keeping a change, confirm it by wall clock: run the file 3 times with and without the change (`git stash`) and compare `Ran N tests in`. cProfile inflates pure-Python calls. Only measure when `uptime`'s 1-minute load is below 7 (half the cores), and record the load next to each number.
- Stop on a file once a change saves under 5 ms. Report per-file before/after with load.

## Proof (user decision: CI or a later idle run, not today's numbers)

1. Interface integrates A and B on the mission branch. It then dispatches `gh workflow run tests.yml --ref <branch>` 3 times and `--ref main` 3 times, interleaved so both see the same runner conditions. Compare the medians of `Ran N tests in` for ubuntu `test_timing` and ubuntu `unittest`. CI's absolute time is not the 1.056 s budget, which is a local check, but the relative drop is the proof.
2. Local budget check: a runner waits until the 1-minute load is below 7, then runs `uv run python3 -m unittest discover -s tests` 3 times on main and 3 times on the branch. Report all six with load. Done when the branch median is ≤ `tests_run * 0.0007`.
3. If the machine doesn't go idle while the mission is open, land with CI proof only and leave step 2 as a follow-up in `docs/status/ci-release.md`.

## Docs at the end

One iteration log (`tests`, `test-speed-m27`) with before/after evidence. Update the `ci-release.md` budget bullet ("Largest left: Node web flow") in place.

## Follow-up, not in M27

CI `unittest` takes 469-597 s on windows-latest and 37-42 s on macos-latest, against 2.5-4.5 s on ubuntu, for the same 1509 tests. That points to a platform-specific wait or timeout in some tests and is worth its own mission.

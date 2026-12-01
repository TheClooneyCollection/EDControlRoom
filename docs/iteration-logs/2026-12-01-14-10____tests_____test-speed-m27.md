# Iteration Log

- Area: `tests`
- Title: `test-speed-m27`
- Started: `2026-12-01 14:10`

## Summary

- M27 (plan `docs/plans/0028-test-speed.md`): cut test suite time. Local machine load was 60-270 during the work, so local timings are not proof.

## Changes

- Part A: `tests/node_flow.py` `NodeFlow` starts each `node -e` script at module import (seven flows in six files); `atexit` kills unawaited ones. Script text unchanged; `test_input_timing_page` now asserts rc plus output.
- Part B: only `tests/test_control_room_services.py` changed (one TestClient per app per test). CPU median 61.7 to 53.8 ms over 5 interleaved pairs, all faster (loaded machine). Same change on `test_control_room_cheapest` was inconsistent and reverted. The other six owned files were inspected and left alone: seed DBs, UTC adapters and the shared loop already remove the setup cost, and sharing mutable relay/broker state needs reset logic without measured gain.
- CI proof (ubuntu, 1515 tests, 3 branch + 3 main runs interleaved, `unittest` / `test_timing`): branch 3.129 / 2.934 s median (runs 3.13, 3.97, 1.90 / 2.83, 2.93, 3.18); main 3.768 / 3.275 s median (runs 3.05, 4.46, 3.77 / 3.59, 3.05, 3.28). Runner noise on one ref spans 1.9-4.5 s, so n=3 shows direction, not size. Two main runs were marked failed because macos `unittest` was cancelled (cause unknown).

## Follow-ups

- Run the full suite 3x on main and the branch while 1-minute load is below 7 and check the branch median against tests*0.0007.
- CI `unittest` takes 469-597 s on windows-latest and 37-42 s on macos-latest versus 2.5-4.5 s on ubuntu; find the platform-specific wait (own mission).

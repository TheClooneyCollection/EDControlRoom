# Iteration Log

- Area: `ci`
- Title: `loosen-test-timing-limit`
- Started: `2026-12-01 06:28`

## Summary

- Raise the CI wall-clock test limit from 5s to 10s. Typical runs take 3-4.5s; runner noise reached 7.1s (M20) and 8.2s (M22), both passing on rerun. 10s leaves margin while remaining roughly 2.5x typical runtime to catch real regressions.

## Changes

- Update the workflow guard and rationale, current CI status, and the historical 5s reference with its later adjustment; regenerate the iteration archive. README and tools contain no other 5s CI-limit references.
- Workflow YAML parses successfully. Full suite: 1469 tests in 1.245s, OK (1 skipped); rerun outside the sandbox because the localhost HTTP test requires socket binding.
- The 1.0283s local per-test budget was exceeded; required timing diagnostic passed in 1.259s. Existing web flow tests lead at 63ms, 55ms and 53ms; no runtime or test implementation changes.

## Follow-ups

- Verify the 10s guard on the next CI run; local validation does not reproduce hosted-runner noise.

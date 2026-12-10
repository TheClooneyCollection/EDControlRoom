# Iteration Log

- Area: `control-room`
- Title: `nonblocking-mission-enrichment-and-safe-pause`
- Started: `2026-12-10 20:55`

## Summary

- Addressed review items 10–18: nonblocking enrichment, safe pause boundaries, assassination exclusion, documentation restoration, targeted behavior tests and explicit runtime node identity.

## Changes

- Mission API/link handlers now read published cache snapshots immediately; one coalesced daemon refresh per resolver performs optional EDSM work. Slow lookups no longer block a peer request. Existing TTL/backoff and cache limits remain; cache reads update LRU order in the synchronous resolver.
- Pause waits occur in sleepers, including a zero-delay checkpoint before launch focus reads. Control/progress proxies retain cancellation checks but cannot freeze after focus confirmation. Regression changes focus at the pause boundary and proves no Select is sent.
- Assassination missions remain visible with an automation-exclusion reason until issuing-station turn-in is modelled. Documentation uses platform-neutral TLS wording and restores the Next heading within the 20-line status limit.
- Located existing untracked logs for c6007cf/f1c939b and explicitly associated each with its commit; regenerated archive includes both. Logs are ready for inclusion with the next scoped commit.
- Added cache LRU/background-coalescing, pause/resume continuation, cargo clamping/missing capacity, Count/Amount and manual-land behavior tests. Removed brittle JS/CSS source assertions, renamed the shadowed variable and consolidated mission command fixtures.
- Runtime server builder now requires a string local node identity; test-only server factory supplies its explicit default. Standalone tests assert node isolation.
- Full suite passed: 1,509 tests, 7 skipped, 6.332s. Ruff and configured Pyright pass. Existing per-test runtime budget remains exceeded; timing report run separately.

## Follow-ups

- Live validation pending after restart. No live game input, server restart, commit or push performed. Other standings/runtime edits remain preserved in this shared checkout.

Publishing verification: isolated PR #29 checkout passed 1486 tests (7 skipped) in 6.600s, Ruff and Pyright. An initial market-import timeout passed individually and on two full reruns. Timing remains over budget; database migrations/snapshots feature among the hotspots. Unrelated standings work was excluded.

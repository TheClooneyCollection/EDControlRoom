# Iteration Log

- Area: `control-room`
- Title: `replan-missions-at-landed-resume`
- Started: `2026-12-04 19:15`

## Summary

- Fixed running mission routes retaining their original order while the page independently reordered new missions.

## Changes

- Live evidence: the 18:54 seven-stop route resumed Oduduro as stop 2 after a 19:03 acceptance for Tascheter Sector FR-M a7-2. The displayed recalculation had no effect on the running tuple.
- Shared remaining-plan state now publishes current/pending stops and landed handoff through local/hub read models. Page renders that executing order and counts destinations awaiting replanning; unmatched running stops remain visible.
- Landed Resume waits for a fresh mission fetch, recalculates using current estimates and replaces pending stops before resuming. In-flight replacement is refused; in-flight Resume keeps its target. Text resume at a landed handoff directs the operator to Wayfinder. Empty replacement ends the route.
- Regression covers new stops ahead of old targets, refusal in flight, removing all remaining stops, fixed display order and leg estimates. Offline Chromium verified landed Resume submission, published order, refresh failure retaining pause and in-flight resume without replanning.
- Full suite: 1,472 tests, 7 skipped, 9.941s; Ruff/JS syntax/configured Pyright passed. Required timing report run; existing strict per-test budget remains exceeded.

## Follow-ups

- Restart Control Room and refresh Wayfinder; live-test accepting missions at a stop and resuming. No live game inputs or server restart during this fix. Docking denial response ordering is a separate known issue.

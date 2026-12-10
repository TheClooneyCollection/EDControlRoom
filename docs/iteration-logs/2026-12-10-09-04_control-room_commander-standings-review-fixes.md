# Iteration Log

- Area: `control-room`
- Title: `commander-standings-review-fixes`
- Started: `2026-12-10 09:04`

## Summary

- Fixed cross-node commander standings and preserved returning commanders' historical permit awards.

## Changes

- Events are attributed to the FID active on each originating node at event time and combined chronologically for the selected node's latest commander. Unknown identities remain node-local, with no retroactive assignment or name-based account merging.
- Generalised the three requested historic logs; regenerated archive removes the copied personal values and installation paths. Standings now has a short top status bullet; displaced M31 detail is archived and status stays at 20 lines.
- Added regression coverage for cross-node promotions/progress/awards, A/B/A identity switches, unidentified history isolation, CLI missing-database refusal, existing-store writes, and direct-file bootstrap from outside the repo.
- All 18 focused tests pass; Ruff and Pyright pass. Full suite: 1496 tests in 7.298s, two failures and seven skipped. Timing report also run (1498 tests as separate work changed concurrently); failures are test_mission_eligibility_web.MissionEligibilityTests.test_exclusion_reasons_preserve_system_and_settlement_support and test_mission_route_review.MissionRouteReviewTests.test_ws_validates_mission_route_and_preserves_manual_landing. These are in the separate mission/Wayfinder changes already in the checkout; left untouched. Runtime remains above budget.

## Follow-ups

- No commit or push requested. Personal runtime database contents are unchanged; generalisation affects repository documentation only, not prior Git history.

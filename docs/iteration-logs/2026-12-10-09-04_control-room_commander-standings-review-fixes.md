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
- Focused Standings tests, Ruff and Pyright pass. The final isolated PR branch ran 1497 tests successfully (7 skipped); the earlier failures came from unrelated mission/Wayfinder edits in the shared checkout and did not reproduce on the PR branch. Full-suite runtime remains above the repository's timing target.

## Follow-ups

- Keep user-specific runtime evidence out of repository documentation; confirmations remain local to the journal database.

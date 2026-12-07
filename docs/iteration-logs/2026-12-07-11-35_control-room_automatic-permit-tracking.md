# Iteration Log

- Area: `control-room`
- Title: `automatic-permit-tracking`
- Started: `2026-12-07 11:35`

## Summary

- Extended Standings permits to combine commander-confirmed systems, achieved-rank unlocks and journal awards. User explicitly authorized rank-based population and supplied the eight current permits in a screenshot.

## Changes

- Saved Sol, Beta Hydri, PLX 695, Exbeur, Ross 128, Vega, HIP 87621 and HIP 22460 for the local journal Commander FID in a new confirmed_permit table in the local journal database. Personal values are runtime data, not hardcoded shared defaults or fabricated journal entries.
- Added edcr/permits.py and tools/confirm_permits.py. Explicit --db/--commander inputs; mode=rw refuses missing database. Confirmations survive restart and follow the Commander FID across nodes using that store, without leaking to other commanders. Existing stores remain readable without a GET performing schema writes.
- Rank/Promotion unlock Federation systems at ranks 4/5/6/7/8/10; Empire at 4/7/10; career Elite unlocks Shinrarta Dezhra. Neither rank progress nor reputation grants a permit. CQC Elite is not treated as Prestige. MissionCompleted.PermitsAwarded continues to add awards. Case-insensitive merge; rows identify their source and retain current-system bolding/double-click Nav behavior.
- Rules checked against NEWP https://newp.io/superpowerrank (updated October 2026) and https://elite-dangerous.fandom.com/wiki/Permits/Independent. Older Fuel Rats material disagrees on Hors/Summerland thresholds; used the current rank guide (Hors 10, Summerland 7).
- Full suite: 1486 tests in 9.279s, OK (7 skipped), above the 1.0402s timing budget. Initial run caught the new tool's missing file-entrypoint import bootstrap, now fixed. Ruff/Pyright/JS checks and offline browser checks performed; updated preview contains all eight confirmed permits.

## Follow-ups

- No server restart, commit or push. Standings needs a server restart to load the new backend.
- Confirmations are local hub/standalone runtime data, not peer journal outbox entries. A separate hub needs the same confirmed list entered in its journal store. See docs/user/standings.md.
- No automatic discovery of non-journal special permits or permit expiry/revocation. Those require confirmation; no speculative eligibility from faction reputation or engineer access.

## Follow-up UI adjustment
- Permit rows now use five columns left-to-right: System, Permit type, Requirement, Status, Nav. Source and Recorded columns were removed; focused tests, lint, JS syntax, and offline browser checks pass.

# Iteration Log

- Area: `control-room`
- Title: `mission-destination-distances`
- Started: `2026-12-04 11:19`

## Summary

- Wayfinder automatically resolves missing host-star distances for all active and future mission destinations during its normal refresh.

## Changes

- Exact-name EDSM station/settlement and body lookups fill the existing display data, with local distances preferred, one-hour system-list caching, five-minute failure backoff and at most four concurrent requests.
- Use system-trusted TLS certificates for both destination distances and existing coordinate requests; this resolves certificate-chain failures when the operating system trusts certificates absent from the bundled trust store.
- Verified the updated mission API resolves all 11 unique destinations across the 12 current active missions. Armstrong City returned 1271 ls, Fisher Orbital 19.14842 ls and Behring Station 3405.399157 ls.
- Added regression coverage for newly accepted missions appearing on a later refresh, duplicate and case-insensitive lookups, valid zero distances, invalid data, exact matching and failed lookup recovery.
- Final full suite passed with 1,464 tests, 7 skipped in 7.126s; timing report remains above the strict per-test target. Ruff, configured Pyright and targeted type checks of both EDSM lookup modules passed.

## Follow-ups

- Restart Control Room to load the new lookup code. Unknown destinations remain visibly unknown when no exact EDSM match exists.

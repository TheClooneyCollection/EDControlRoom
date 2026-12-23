# Iteration Log

- Area: `control-room`
- Title: `wayfinder-neutron-star-label`
- Started: `2026-12-23 23:16`

## Summary

- Added Wayfinder `<System> (Neutron Star) - N missions` labels on `feat/wayfinder-neutron-star-label`.

## Changes

- EDSM bodies lookup checks primary and secondary stars, rejects wrong-system responses, caches results for one day and failures for five minutes, and bounds memory to 512 systems. Background lookups use at most four concurrent requests.
- Mission API returns confirmed neutron system names for active destinations, sourcing issuers and origin, including systems with locally known coordinates. Hub owns peer enrichment. Labels are display-only; no routing or jump-range changes.
- Regression coverage: primary/secondary stars, white dwarfs, unavailable data, cache expiry/bounds, API enrichment and rendered Wayfinder labels.
- Full suite: 1,518 tests in 13.337 s, OK (7 skipped), using plain Windows TEMP/TMP to avoid sandbox-path SQLite URI failures. Pyright: zero errors. Runtime exceeds the 1.0626 s repository budget; timing report also passed (13.597 s); slowest were existing snapshot/migration and permit CLI tests (0.261 s and 0.237 s).

## Follow-ups

- Restart the serving hub/standalone and refresh Wayfinder after background lookup completes. Live EDSM validation remains pending; this session cannot resolve external API DNS.
- EDSM coverage is incomplete: no label does not prove absence. Newly chosen sourcing pickup systems outside the API's mission/issuer/origin set are not enriched yet.
- Existing uncommitted work was preserved. Feature remains uncommitted; this session cannot write Git metadata.

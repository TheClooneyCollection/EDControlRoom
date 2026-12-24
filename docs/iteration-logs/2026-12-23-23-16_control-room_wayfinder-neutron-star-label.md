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
- The [publication log](2026-12-24-10-10_control-room_publish-wayfinder-neutron-label.md) supersedes this draft for verification results.

## Follow-ups

- Restart the serving hub/standalone and refresh Wayfinder after background lookup completes. Live EDSM validation remains pending; this session cannot resolve external API DNS.
- EDSM coverage is incomplete: no label does not prove absence. Newly chosen sourcing pickup systems outside the API's mission/issuer/origin set are not enriched yet.

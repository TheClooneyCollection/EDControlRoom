# Iteration Log

- Area: `eddn`
- Title: `default-listener-on`
- Started: `2026-11-29 22:10`

## Summary

- M13 enables the live EDDN listener by default for hub/standalone servers; peers continue using their hub. Explicit local `enabled = false` still wins.

## Changes

- Aligned shipped TOML, `EddnConfig`, loader fallback, README, example config and trade-routes guide. Updated default/opt-out assertions and added a deterministic silent-relay regression covering cached-market preservation and reconnect.
- Empty `snapshot_url` skips snapshot startup in server and TUI; the server listener fills the store independently. With an unreachable loopback relay, a real ZeroMQ service returned in 0.0001s, the store remained queryable, and shutdown completed. ZeroMQ queues its connection asynchronously; silence triggers reconnect after 60s. Its `connected` status means socket opened, not confirmed relay reachability.
- Existing socket creation/receive exceptions escape the daemon listener thread; they do not stop Control Room, but listener recovery from those exceptions is not implemented by this change.
- VPS collector code, database schema and CLI overrides are unchanged. Its explicit listener entrypoint ignores `enabled`, including the no-local-config path introduced in a4150f2; existing regression tests pass. A push to main still triggers the normal deployment pipeline.
- Full suite: 1426 tests in 1.158s, OK (1 skipped). Unmodified main baseline: 1425 in 1.198s, OK (1 skipped). Timing report: 1.169s; largest costs are existing haul, cheapest-market and carrier web tests (0.084/0.068/0.059s).

## Follow-ups

- The suite remains above the 0.0007s/test budget (0.9982s for 1426 tests), also exceeded on main. No unrelated test optimizations included; review this existing timing gap before landing.
- No live Control Room restart or VPS deployment performed during implementation; landing follows review.

# Iteration Log

- Area: `control-room`
- Title: `fleet-carrier-card`
- Started: `2026-11-29 02:53`

## Summary

- The user asked where the fleet carrier was parked, from journal events a peer had synced. The hub's journal events store answered it: the newest `CarrierLocation` after a `CarrierJumpRequest`. The EDDN store still had the system before the jump, because nobody had uploaded the carrier's market since.
- Added a Fleet carrier card on `/travel` so the answer is one click, with a Copy for friends line.

## Changes

- `edcr/fleet_carrier.py`: `carrier_positions` (pure, events in time order) and `read_carrier_positions` (journal store query). Owned = has `CarrierStats` or `CarrierBuy`; body name from the matching `CarrierJumpRequest`; pending jump until a `CarrierLocation` in that system or `CarrierJumpCancelled`. `CarrierJump` skipped: no `CarrierID` when not docked.
- `GET /api/fleet-carriers`: hub/standalone answer from `[hub] journal_events_file` whatever node is picked; a peer forwards the `fleet_carriers` link request.
- `web/fleet-carrier.js` plus the panel and styles in `web/travel.html`. Checked in headless Chromium against the real store at desktop and phone widths.
- `docs/operators/fleet-carrier-location.md`: the card, the event logic, a hand query, and how friends find a carrier (galaxy map callsign search, Inara, Spansh, EDSM, EDMC uploads).

## Follow-ups

- Not yet seen on the live hub; it needs a hub restart to serve the new endpoint and asset.
- Full suite ran 1.09 to 1.30 s for 1399 tests, over the 0.98 s budget. The new tests take about 0.02 s; the slowest are the existing browser fixture tests.

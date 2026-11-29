# Iteration Log

- Area: `control-room`
- Title: `eddn-off-banner-and-enable`
- Started: `2026-11-29 22:42`

## Summary

- M14: `/haul` and `/routes` now say when the EDDN listener is off, and a hub or standalone server can turn it on without a restart.

## Changes

- Banner above the search area, shared by both pages in `web/eddn-status.js`: strong wording with no listener and no data, weak "snapshot only, no live updates" with old data, none while the listener runs. `/haul` now calls `/api/eddn-status`.
- Enable EDDN button on hub/standalone: `POST /api/eddn` (operator auth like `/api/time-model`) writes `[eddn] enabled = true`, starts the listener through a mutable holder (`EddnServiceHolder`), and returns the fresh status. Already running is a no-op; peer gets 409, no config file 503; a failed start keeps the saved setting and returns 500, retry works.
- `market_status` and the snapshot `listener_on` read the holder, so a started listener shows up at once. No disable button.
- Peers show text only, naming the hub; the old "edit config.toml" line in `routes.js` is gone.

## Follow-ups

- Not tried against the live relay; `enabled` means the service started, `connected` comes from the listener.
- Full suite runs slightly over the 0.0007 s/test budget (existing Node web fixtures dominate; main was already over before this change).

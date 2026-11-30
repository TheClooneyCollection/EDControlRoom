# Iteration Log

- Area: `control-room`
- Title: `move-db-io-controls-top`
- Started: `2026-11-30 11:24`

## Summary

- M17: moved the market database Export/Import controls on `/routes` out of the collapsed EDDN listener panel into their own always-visible panel above the routes panel.

## Changes

- `web/routes.html`: `div#eddn-database` (same ids) now sits in a new "Market database" section before the routes panel.
- `web/haul-ui.css`: dropped `.eddn-database` from the collapsed-panel hide rule.
- `web/eddn-status.js` untouched; still hidden when `database_io` is false.
- `docs/status/control-room.md`: location updated.

## Follow-ups

- Not yet seen in a browser; restart the hub to pick up the markup.

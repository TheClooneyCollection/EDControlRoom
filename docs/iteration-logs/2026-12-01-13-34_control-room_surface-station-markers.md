# Iteration Log

- Area: `control-room`
- Title: `surface-station-markers`
- Started: `2026-12-01 13:34`

## Summary

- M25 (plan 0027): surface stations now show a planet marker in route and station pickers.

## Changes

- Server: `GET /api/station-types` (hub request `REQUEST_STATION_TYPES`), 200-pair cap, peer forwards to hub; schema join is `station.system_address = system.address`.
- Web: `web/station-marker.js`, wired into `/routes`, `/haul`, `/markets`; missing types asked once per pair.
- Suite stays over the 0.0007 s/test budget before and after; M27 owns that.

## Follow-ups

- Look-only browser check on the live hub.

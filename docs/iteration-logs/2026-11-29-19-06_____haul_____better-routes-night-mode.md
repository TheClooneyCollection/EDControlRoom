# Iteration Log

- Area: `haul`
- Title: `better-routes-night-mode`
- Started: `2026-11-29 19:06`

## Summary

- Better routes callouts now have a night mode, on by default: no callout from 22:00 to 09:00 in the server's local time. The list still updates; only the voice is quiet.

## Changes

- `edcr/route_recommend_night.py` `NightMode` keeps the switch in `eddn.recommend_night_file` (default `.control_room_recommend_night.json`); a missing or unreadable file means on.
- `RecommendationAnnouncer` takes a required `quiet` hook. A quiet skip does not update the repeat key, so the best route is spoken once night mode ends.
- The hub passes the same hook to `PeerRecommendations`, so one switch on the hub quiets the peers' callouts it owns. With `deliver_to_peers = true` each peer uses its own switch.
- `GET/POST /api/recommend-night` (`{"enabled": bool}`); the haul page shows a `Night mode on/off` toggle next to the Better routes title, with the hours and `muted now`.

## Follow-ups

- Restart the hub (and forge's peer) to pick it up; not yet checked in a live browser.

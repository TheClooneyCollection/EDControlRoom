# Iteration Log

- Area: `control-room`
- Title: `m29-land-transport-missions`
- Started: `2026-12-02 14:14`

## Summary

- Landed PR 27 (courier mission log) after fixes: squashed and rebased onto main.

## Changes

- `/missions` header matches `/fleet-carrier` (Host, Target, Role chips, `/session` socket, token, Save); Missions moved to the Ship nav group.
- Page uses only `EDCRNode.addTo`; no URL node saved to localStorage; completed-list floor of 5 on regrow.
- Peer endpoint always asks the hub for its own node; `?node=` only applies on a hub.
- Removed `docs/pr-screenshots/*.png` from the branch.

## Follow-ups

- Live-check `/missions` after restart and journal backfill.

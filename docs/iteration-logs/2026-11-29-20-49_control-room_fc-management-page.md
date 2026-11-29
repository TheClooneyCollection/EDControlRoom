# Iteration Log

- Area: `control-room`
- Title: `fc-management-page`
- Started: `2026-11-29 20:49`

## Summary

- M12 ([plan 0025](../plans/0025-fc-management.md)): a `/fleet-carrier` page answers where the carrier is, whether a target is in range and whether the depot has enough tritium. Plus a read-only probe to record the Carrier Management menus.

## Changes

- `edcr/fleet_carrier.py`: `CarrierFuel` on `CarrierPosition`, `estimate_tritium`, `JumpTarget`/`jump_target`, `read_system_coords` (market `system` table, then newest journal `StarPos`).
- Server and hub: `GET /fleet-carrier`, `GET /api/fleet-carrier-targets` (peer forwards `carrier_targets`; the hub always computes).
- Web: `fc-management.html`/`.js`, nav entry "Carrier" after Travel.
- `tools/probe_gui_focus.py` plus `docs/research/fc-carrier-management-menus.md`: records GuiFocus changes, journal events and typed notes; sends no keys.
- Full suite already ran about 1.19 s on main (1404 tests, over the 0.0007 s/test budget) before this mission; slowest are existing haul and cheapest page tests.

## Follow-ups

- User step: run the probe and walk the Carrier Management menus docked and remote, fill in the research doc. Input for the jump automation mission.
- Page not yet seen in a real browser against the live hub.

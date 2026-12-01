# 0027: Surface station markers (M25)

## Goal

Mark surface stations with 🪐 wherever haul routes and station pickers show a station name, so they stand out from orbital stations.

## Decisions (user, 2026-12-01)

- Surface stations only get 🪐. Orbital stations, carriers and unknown types get no mark.
- Surface means the station type is in `SURFACE_TYPES` (`edcr/eddn/routes.py`): `CraterOutpost`, `CraterPort`, `SurfaceStation`, `OnFootSettlement`.
- The type comes from the EDDN market store (`station.type`, fed by EDDN and our journal). It is not the `manual_landing` flag.
- Routes without a type (Inara, pasted, saved) ask the hub by system + station name, the same way `/api/carrier-names` works. If the name is not found, there is no mark.
- Show the mark in: the `/routes` station cells, the `/haul` route table and selected title, the `/haul` recommendation panel and the `/markets` station picker. Hub views use the same pages, so they get the mark too.

## Marker

- Put `🪐 ` before the station name, inside a `<span class="surface-mark" title="Surface station (<type>)">`.
- Don't change the name strings that commands, travel targets or Copy use. The mark is display only.

## API contract (shared by both slices)

`GET /api/station-types?system=A&station=X&system=B&station=Y`

- `system` and `station` are paired by position, with at most 200 pairs. Names match case-insensitively.
- Reply: `{"stations": [{"system": "A", "station": "X", "type": "CraterPort", "is_surface": true}]}`. Only pairs with a known type are listed, and the names are echoed as they were asked.
- A peer forwards the request to the hub (`ask_hub`). The hub or a standalone node answers from its own `market_database_file`, read-only. If the database is missing it replies with an empty list, and on a sqlite error it replies 503, as `answer_carrier_names` does.
- Query: `station JOIN system ON station.system_address = system.address`, matched on `system.name` and `station.name` with `COLLATE NOCASE`. When a name appears more than once, use the newest `station.updated_at`. No schema change, so no migration.

## Slices (disjoint file ownership, can run in parallel)

### A: server lookup

Files: `edcr/hub/protocol.py` (`REQUEST_STATION_TYPES`), `edcr/control_room/server/app.py` (`answer_station_types`, endpoint, route, hub handler map), and a new `tests/test_station_types_web.py`.

- Also add `"station-marker.js": "text/javascript; charset=utf-8"` to the asset allowlist in `app.py` (near `nav.js`), so slice B never edits `app.py`.
- Mirror `answer_carrier_names` / `carrier_names_endpoint`: auth, a 400 on a bad body, the 200-pair cap, the peer forwarding to the hub, and `is_surface` from `SURFACE_TYPES`.
- Tests: a known surface type, a known orbital type, an unknown name left out, case-insensitive matching, a missing database giving an empty list, and a peer forwarding to the hub.

### B: web markers

Files: a new `web/station-marker.js`, plus `web/routes.js`, `web/haul-ui.js`, `web/markets.js`, and the `<script>` tags in `web/routes.html`, `web/haul-v1.html` and `web/markets.html`. If any existing web test asserts on these files, update it too.

- `station-marker.js` exposes `window.EDCRStation.surfaceMark(type, isSurface)`. It returns the escaped span or `""`, and holds a JS copy of `SURFACE_TYPES` with a comment pointing to `edcr/eddn/routes.py`.
- `/routes` `stationCell`: use the row's `is_surface` / `type`.
- `/haul` EDDN rows (`routeFromEddn`) and recommendations: use `station_1` / `station_2` `is_surface` / `type`.
- `/haul` Inara, pasted and saved rows: after render, ask `/api/station-types` for visible rows that have no known type, cache the answers and redraw. Do it the same way as `requestCarrierNames`: ask about each pair once and keep the auth token param.
- `/markets` picker: use `market.station_type`.

## Verification

- Run `uv run python3 -m unittest discover -s tests` and stay within the runtime budget.
- Look-only browser check: open `/routes` with surface stations on, open `/haul` without a `#route=` fragment, then open `/markets`. A surface station shows 🪐 and an orbital one shows nothing.

## Out of scope

- Changing the `manual_landing` defaults, or deciding the surface flag from the flag itself.
- Orbital or carrier marks, and Odyssey settlement versus crater port distinctions.

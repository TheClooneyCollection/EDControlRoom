# Control Room Status Archive

Prepend displaced older status blocks from `docs/status/control-room.md` here.

Legacy pre-split global status history remains in `../../status-archive.md`.

## Archived 2026-12-15

- M31 codebase health part 2 is built (plan 0031): server modules log under their own `__name__`, pages link tokens.css and components.css directly (haul-ui.css is gone), `tests/builders.py` and `tests/control_room_harness.py` hold shared test setup, and test_control_room.py is split into eight feature files. Validate converted pages visually in a browser.

## Restored 2026-12-10 — displaced Missions and surface-marker handoff

Recovered from `3f600aa^:docs/status/control-room.md`; this records the historical state before Wayfinder replaced the bullet.

- Read-only `/missions` and `GET /api/transport-missions` covered `Mission_Courier*`. Hub showed the picked node (own node by default); a peer asked the hub for its own node; standalone read its own store. M29 added header chips and a `/session` socket like `/fleet-carrier`, then under Ship; live check after restart/backfill was pending. Snapshot/redirect reconciliation included snapshot-only active rows and Failed snapshot state.
- Overview retained rows during refresh/errors and preserved the expanded completed count (5 initially, up to 10 per More click); token precedence was query/local/default. Objective progress was not included.
- M25 surface markers (plan 0027, built 2026-12-01, live check pending) displayed `🪐` in `/routes` cells, `/haul` table/title/recommendations and the `/markets` picker without changing command/Copy names. `SURFACE_TYPES` in `edcr/eddn/routes.py` and its JS copy `web/station-marker.js` defined surface types. EDDN supplied `is_surface`; Inara/pasted/saved rows queried `/api/station-types` (hub market store, peer forwards); unknown type had no mark.


## Archived 2026-12-02

- M30 codebase health Part 1 is built (plan 0030): server areas expose register(ctx) with ServerContext; server/app.py assembles them using _ROUTE_ORDER. No-build pages share web/lib ES modules, extension-based assets, and tokens.css/components.css. Hub market tests isolate both moved config loaders; scheduled socket retries clear retryPending before reconnecting.
- `/routes` has an always-visible Market database panel above the routes panel (moved out of the collapsed EDDN listener panel in M17) with Export and Import buttons (plan 0026, M16, built 2026-11-30, not yet seen live): `GET /api/eddn-export?services=1|0` downloads one `markets-<time>.sqlite3.gz`; `POST /api/eddn-import` takes the raw gzip, merges newest-wins (7-day age floor, `skipped_old` reported), writes `<db>.pre-import.bak` first, 512 MB cap, one job at a time. Hub and standalone only (peer 409 names the hub; `database_io` in `/api/eddn-status` gates the buttons). Code: `edcr/market_snapshot.py` (`import_file`), `EddnStore.backup_to`. Buttons show client-side progress (M18, not yet browser-checked): Export "Preparing file... m:ss" then "Downloading X / Y MB" via the fetch body reader; Import "Uploading NN%" via XMLHttpRequest, then "Merging... m:ss"; the server is unchanged. Older-schema migrate path untested for want of a fixture.
- Web `/services` (plan 0023, M8, built 2026-11-27, not yet tried live): nearest station with a service. `GET /api/nearest-services?node=` mirrors `/api/cheapest-markets` using `edcr/station_services.py` and `edcr/spansh_stations.py`; hub stores `StationServices` in additive tables (schema v1); carriers are hidden with reasons and Spansh failures keep hub rows. `carriervendor` spelling follows Journal v32 and EDDN; no live message seen. Web `/cheapest` (plan 0022, built 2026-11-27, not yet tried live): cheapest markets for one commodity via `GET /api/cheapest-markets?node=` and hub market/Spansh stores; defaults use ship pad, cargo supply, 100 ly and 7 days; carriers hidden with reasons, suspect prices flagged, Spansh failure keeps hub rows.
- Web `/markets` lists the last `control_room.recent_markets_limit` (default 20) stations whose commodities market was opened (`control_room.recent_markets_file`, captured from `Market.json` by the server, seeded at startup). On a hub the list also holds every peer's pushed markets (`store_link_item` records them, `record_market` serialises writers) and is never relayed; `?node=` only picks the ship (registry `last_ship`, kept while the node is offline). It shows the full commodity table, sortable and hiding empty rows by default, and a Best deal panel at the top: deals rank by full-hold profit (hold capped by stock, so thin markets drop), each leg offers its top 3 to pick (buy, supply, sell, demand, profit/t, full hold), the picks show Inara's profit per ton / per trip / per hour (trip time from the `/routes` `TimeModel` via `edcr/trade_trip.py`, inputs from the market store, then Ardent (`edcr/ardent.py`, 3 s timeout, cached); "-" naming what is missing, never guessed; a peer shows "-" with a hub hint) plus measured per hour from completed haul runs on the pair for the current ship (live `ship_id`) over a window select in that block (48h, 7 days default, 30 days, all; `window=` on the API), with run count, loop time, the recorded laden range vs the ship's now and "ship unknown" for rows from before ship tracking, and the picked round trip goes to **Copy route** (the /haul paste box) or **Open in haul** (`/haul#route=<json>`, imported after the first hydrate so it becomes the server's selected route); backed by the pure `edcr/market_compare.py` and `GET /api/recent-markets` / `/api/market-compare`. Since 2026-11-14 Best deal prices are the newer of our own visit and the EDDN store per market (`pick_prices`, `read_stored_prices` in `edcr/market_db.py`; a peer asks the hub with `market_prices`, falling back to its visits with a hint when the hub is down), and the result says where each market's prices came from and how old they are (`prices` in the payload); the station list and commodity table still show the visit snapshot. Seen live: a Chauhan Dock visit from 2026-11-13 hid that EDDN saw its whole-market discount end on 2026-11-14. Every page renders one shared nav from `web/nav.js` into `<nav id="site-nav">` (Haul: Two-way, Multi-leg, Markets, Routes; Ship: Controls, Travel; add pages there only); phones show Two-way haul, Markets, Routes and Controls in the top row beside only the ED mark and put the rest behind a ☰ More menu (aria-expanded, Escape and outside click close). On desktop widths the sidebar sticks to the viewport (status foot and Hub chip always on screen), and the `/haul`, `/controls` and `/travel` activity log (and the `/routes` EDDN listener log, same ids, since 2026-11-12) is a bar docked under the main column (`web/activity-dock.js`): one line with the newest entry, click to expand the full list, state kept per browser in localStorage; phones keep both in the page flow. Not yet tried in a browser or a live session.

## Archived 2026-12-02

- Continue plan 0008 by moving more panels behind explicit ViewModel/action seams.

## Archived 2026-12-01

- The headless server (`serve`/`lan`/`hub`/`peer`) also writes its log to rotating files (5 MB, 3 kept): `[control_room] log_file` (default `.control_room_server.log`, EDCR loggers plus uvicorn errors) and `access_log_file` (default `.control_room_access.log`, one line per request). `edcr/control_room/server/log_files.py`; uvicorn handlers attach after the last `uvicorn.Config` (each reapplies its logging config). Guide: `docs/user/troubleshooting.md#read-the-server-log`. Not yet tried on the live hub.

## Archived 2026-11-29

- `serve`/`lan`/`local` speak TTS on the server host by default (platform voice or `[tts.piper]`); `--no-tts` silences it, and a `connect` TUI on the same machine needs it to avoid double callouts. The haul web page can also speak in the browser (`web/speech.js`) for iPhone/Safari: per-device opt-in, one tap per load, only while the screen is awake.

## Archived 2026-11-27 (M8)

- Web `/controls` is a button board for single routines (undock, dock, jump, escape, boost, buy/sell/sell-all) plus pause/resume, stop after run/now, instant toggle and reload config/keymap, with a live activity feed; each panel shows `Idle` or `Busy: <routine>`, idle-only buttons disable while a routine runs, Flight has a big red `STOP NOW`, and instant mode is a switch. A Nav panel plots, travels and sets home; a Voice panel speaks free text or prefilled TTS presets through the host voice (`say`) and live-tunes Piper model, length, noise, noise W, sentence pause and volume (`voice set`), with Save writing `[tts.piper]` (`voice save`). Linked from every page's nav. Built on the existing `command.submit_input` and `command.cancel_active_routine` paths; not yet tried in a real browser.

## Archived 2026-11-27 (M7)

- Status, haul, market, and trade-route picker rendering now pass through explicit ViewModels; market/trade-route interactions use display-neutral ViewActions behind Textual adapters, `/` plus `/haul` preserve the two-way haul web UI and now include Travel Assist via `command.dispatch_travel`, while `/multi-haul` serves a separate shared-asset Spansh-style planner with ship-derived defaults, injected server/auth config, and authenticated websocket/session recovery.

## Archived 2026-11-14 (server log files)

- `connect` currently intercepts prompt-owning commands like `haul`, `haul route`, `haul search`, `dest`, `home`, `help`, `history`, and `market` locally, then sends finalized `command.dispatch_haul_loop` / `command.dispatch_destination` payloads to the headless server; structured `command.dispatch_travel` is server-first and available to TUI/web clients.

## Archived 2026-11-11 (peer link, plan 0015 step 2)

- Hub mode (`docs/user/hub.md`, tried live between two LAN machines on 2026-11-11): HTTP forwarding of `/api/eddn-routes`, `/api/eddn-status` and the Inara haul search to the hub, `HubMarketPusher` (`POST /api/markets`), `hub-heartbeat` pinging `GET /api/hub-ping`, `edap.hub.HubStatus` behind `/api/hub-status` and the Hub chip, `edap.hub.httpx_transport`. Replaced by the plan 0015 peer link.

## Archived 2026-11-11 (hub roles, plan 0015 step 1)

- Remote observer clients can start without a local Elite journal path and reconnect with exponential backoff; websocket recovery relies on server hydrate messages, while client shutdown state stays local, priority `Ctrl-C`/`Ctrl-D` bindings avoid command-input collisions, and remote-active `Ctrl-D` opens the detach prompt then exits the client on the next press without cancelling the server routine.

## Archived 2026-11-11 (hub heartbeat)

- Hub mode (`docs/user/hub.md`, since 2026-11-11, not yet tried live): with `[hub] url`/`token` set (`defaults/hub.toml`, empty = local), the server forwards `/api/eddn-routes` (ship and `haul_search.toml` inputs resolved locally by `resolve_route_params`), `/api/eddn-status` and the Inara haul search (websocket and `POST /api/haul-search`) to the hub, tagging answers `hub: <host>` (pages show `via hub`), 502 / `hub_unreachable` when it is down. Its visited markets go only to the hub (`HubMarketPusher`, thread `hub-markets`, `POST /api/markets`, newest wins; all recent markets at start and after a failed push, retried on the next market, not on a timer). Any server takes `POST /api/haul-search` and, with `[eddn]` on, `POST /api/markets` (503 without). Transport is `edap.hub.httpx_transport`, injected for tests. Commodity display names for `/routes` Copy still come from the hub's own recent markets.

## Archived 2026-11-11 (hub mode)

- Market panel lock semantics are aligned across embedded and `connect`: `market lock` pins the displayed panel to the current market identity, same-market updates still render, and different-market data is held back until unlock.

## Archived 2026-11-11

- `ControlRoomApp` no longer stores/applies backend snapshots, the backend contract no longer exposes `current_snapshot()`, and `ControlRoomEventSink` uses explicit `publish_data_refresh()` to fan out data-source hydrate messages.

## Archived 2026-11-10

- Activity log redraws preserve first-observed display order across local prompt logs and remote server logs, so connect-mode hydrate refreshes do not reorder entries by cross-machine wall-clock timestamps.
- `set_pid` and `set_hwnd` are available operator commands; bare forms auto-target `EliteDangerous64.exe`, explicit pid/hwnd values are accepted, and `foreground` clears the override.

## Archived 2026-11-09

- Control Room supports `home` / `home set`, `dest home`, repo-local `haul load [path]`, replay/edit prefill for multi-step haul prompts, and failure messages with `Failed:` plus `Try:` guidance; direct `dock` waits for `SupercruiseExit` only from supercruise state and starts immediately from normal space, while `dest` retries unset `NavRoute.json` verification with Fibonacci-style galaxy-map settles after the configured first attempt and Spansh 400s become actionable target-system messages.

## Archived 2026-11-09

- Snapshot protocol support is removed: `serve` no longer advertises or serves `/snapshot`, websocket `state.snapshot`, or `command.request_snapshot`; snapshot dataclasses, `snapshot_from_app`, snapshot schema defs, and backend/server retained snapshot paths are gone.

## Archived 2026-11-08

- Replay browser actions are app-local, not backend-owned: backend replay open/close/filter/move/replay/default-haul methods were removed after the connect single-app collapse.

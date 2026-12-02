# Codebase health pathways

## Status / next step

- Status: steps 1-5 built 2026-12-02. M30 (plan 0030): ruff, server split, web lib and CSS. M31 (plan 0031): pyright on 23 leaf modules, `tests/builders.py`, `test_control_room.py` split.
- Next step: none scheduled. Step 6 items and widening pyright past the leaf set stay open for later.
- Bottom line: no React or build step. Split `edcr/control_room/server/app.py`, add lint and type checks, and tidy the web app with shared ES modules and CSS, all without a build.

## Questions asked

1. Should the web app move to a framework like React for reusable components, consistent styling and shared code, and would a build step complicate "we just serve the files"?
2. The Control Room "server" `app.py` is huge. How do we split it?
3. What engineering standards and tooling are missing?

## 1. Web app (`web/`, 33 files, ~11k lines)

Today:

- Each page is an HTML file plus its own classic script, sharing code through `window` globals and IIFEs (`web/nav.js:7` sets `window.EDCRNode`). Only 13 files use `import`/`export`.
- `escapeHtml` is copied into 10 files (`cheapest.js:15`, `controls.js:23`, `multi-haul.js:42`, `services.js:15`, `fleet-carrier.js:16`, `fc-management.js:16`, `haul-ui.js:293`, ...). `formatCredits` is in `haul-ui.js:1235` and `multi-haul.js:125`.
- Five pages each implement their own `/session` WebSocket reconnect (`controls.js:226`, `haul-ui.js:1015`, `multi-haul.js:363`, `travel.js:173`, `fc-management.js:124`).
- Rendering is string templates into `innerHTML`, which is why `escapeHtml` is everywhere.
- CSS tokens already exist in `web/haul-ui.css:1-23` (263 `var(--)` uses), but most pages also carry their own `<style>` block.
- The server serves `/assets/{name}` from an explicit allowlist (`edcr/control_room/server/app.py` around :526-560). Every new JS file needs an entry or it 404s.
- Frontend tests are Python unittest driving `node -e` scripts that run the shipped file in `node:vm` against hand-made DOM stubs (`tests/node_flow.py`). `vm` cannot load `import`. Node is optional and those tests skip without it.

Pathways, ranked:

| Pathway | Effort | Build/deploy impact | Verdict |
|---|---|---|---|
| (a) No-build discipline: `web/lib/` ES modules, plain custom elements, `tokens.css` + `components.css` | Small to medium, page by page | None; replace the asset allowlist with a directory handler | Recommended |
| (b) No-build Preact+htm, vendored single file | Medium | None; one vendored file | Later, per page, if a page needs declarative rendering. Tests would need jsdom or render-to-string |
| (c) Vite + React/Svelte/Preact with a `dist` | Large, rewrites `haul-ui` | Needs Node on hub and every peer, committed or CI-built dist; breaks "git pull and run" on peers | Not recommended at this size |

First slice:

1. Serve `web/**` by extension (js, mjs, css, png, svg) with path-traversal protection, no allowlist.
2. Add `web/lib/dom.js` exporting `escapeHtml`; convert `services.js` to `<script type="module">` and delete its copy.
3. Let a Node flow `await import(pathToFileURL(...))` an ES module and port one web test.
4. Then `format.js`, `socket.js` (removes five reconnect copies), then split `haul-ui.css` into `tokens.css` and `components.css` and move per-page `<style>` blocks in.

Watch: modules are deferred and strict, so pages relying on classic script order (for example `nav.js`) can change load order.

## 2. The two `app.py` files

- `edcr/control_room/server/app.py` (3523 lines) is the Starlette web server. It is the real problem.
- `edcr/control_room/app.py` (2618 lines) is the Textual TUI (`ControlRoomApp`), not a web server.

### Server

- `build_observer_server_app` (`server/app.py:282-2280`) is one ~2000-line function with ~100 nested closures over ~25 keyword params (data_provider, broker, auth, peer_link, hub_side, time_models, journal files, ...). Handlers cannot be imported or tested alone.
- Routes are already explicit Starlette `Route`/`WebSocketRoute` objects (:2206-2253, ~40 HTTP + 3 WS). No framework change needed; FastAPI would not help.
- Each feature pairs `answer_X(body) -> LinkReply` (hub/peer link) with `X_endpoint(request)` (HTTP). That pair is the natural seam.
- Tests drive the app through a TestClient (black-box), and import only `build_observer_server_app`, `_server_hydrate_data`, `_handle_session_message[_async]` and `RouteCompareError`.

Split plan, one small commit each, full suite green each time:

0. Add a frozen `ServerContext` dataclass holding the builder params and derived helpers (`require_http_auth`, `ask_hub`, `node_loop`). No behaviour change.
1. `server/pages.py`: web pages, assets, favicon (:379-566, constants :84-180).
2. `server/session_ws.py`: session WS handling (:3008-3523, :1869-1913, `relayed_session` :2073-2270).
3. `server/haul_search.py`: already module-level (:2611-3004).
4. `server/route_compare.py`: :569-620, :1784, :2380-2530.
5. `server/markets_api.py`: recent markets, market compare, trips, station facts, carriers (:724-1230).
6. `server/eddn_api.py`: status, export/import, routes, cheapest, services (:1211-1345, :1432-1730).
7. `server/hub_api.py`: hub status, nodes, voice, peer link, node action/read (:1344-1430, :1735-1780, :1957-2070).
8. `server/time_model.py`: :957-995, :2011-2040.

Each module exposes `register(ctx) -> list[Route]`; `build_observer_server_app` becomes a ~150-line assembler. Re-export moved private names until tests are updated.

Risks:

- Handlers with shared mutable state (`node_loop`, `channel_id` in `relayed_session` :2112) move last and carry state in `ctx` explicitly.
- Keep route order; `/api/input-timing` is registered twice with different methods (:2240-2241).
- Grep `tests/` for `patch("edcr.control_room.server.app` before each move; patches must follow the code.

### TUI (second pass)

This section and step 6's TUI slim-down are superseded by [plan 0020](../plans/0020-sunset-tui-textual-free-server.md): delete the TUI and remove Textual from the server.

1. Move LAN-IP detection (:2368-2462) to its own module and `main()` (:2464+) to `cli.py`.
2. Replace the ~280 lines of forwarding property/setter pairs (:491-770) with a descriptor helper or mixin.
3. Move interrupt/stop/pause/exit (:1756-2100) into a lifecycle controller.
4. Move panel view-model refresh methods (:1241-1500).

Target: ~1200-1500 lines, no behaviour change.

## 3. Engineering standards

Found:

- `pyproject.toml` has no ruff, black, mypy or pyright and no dev dependency group. No pre-commit, no JS lint.
- CI (`.github/workflows/tests.yml`) runs the iteration-archive guard, unittest on three OSes, `compileall` and the timing check. Nothing checks lint, format or types.
- Good already: return annotations complete in sampled modules, dataclasses widely used, no `global` statements in `edcr/`, injected callbacks.
- Layering is mostly clean. One upward type-only import: `edcr/haul_history.py:20` imports `edcr.control_room.models.HaulStats`.
- Weak spots: `dict[str, Any]` at JSON boundaries (`haul_history`, `multi_leg_haul`, `trip_time_fit`).
- `edcr/` has ~57 flat top-level modules. Natural groups: `haul_*` (+ `multi_leg_haul`, `trade_trip`, `trip_time_fit`, `cargo_manifest`), `market_*` (+ `recent_markets`, `cheapest_markets`), `binding_*` (+ `bindings`, `bindings_inventory`, `deck_keymap`), `route_recommend_*`, `spansh_*`, `journal_*`.
- `edcr/config.py` (1359 lines, 15 dataclasses, imported by 23 modules) mixes schema, defaults and file naming.
- Tests: 116 files, ~38k lines. Large files: `test_control_room.py` 5763, `test_haul_two_way.py` 2904, `test_routines.py` 2641, `test_control_room_server.py` 2357. `_make_config` is redefined in at least four files. 339 `patch()` uses.

## Recommended order

1. ruff (lint + format check) in a dev dependency group and CI. Narrow rule set `E,F,I,B,UP` with a baseline ignore list so the first change is mechanical.
2. Server split: `ServerContext`, then the modules above, one per commit.
3. Web: directory asset handler, `web/lib/` modules, ES module test support, CSS split.
4. pyright basic mode in CI, scoped to leaf modules first, then widen. Type the JSON boundaries.
5. `tests/builders.py` for shared config and fakes; split `test_control_room.py` by feature.
6. Later: TUI slim-down, `edcr/` subpackages (fix the `HaulStats` import first), `config.py` as a package, pre-commit, Biome or `tsc --checkJs` for JS, informational coverage.

Other large files, lower priority: `control_room/prompts.py` 1265, `routines/market.py` 1199, `routines/haul_two_way.py` 882, `routines/docking.py` 869.

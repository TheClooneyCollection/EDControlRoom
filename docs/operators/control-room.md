# Control Room (Operator Reference)

`control_room.py` is the main live operator surface. For the recommended day-to-day setup (web frontend on the LAN), see [../user/getting-started.md](../user/getting-started.md). For the haul workflow, see [../user/haul-workflow.md](../user/haul-workflow.md). For the full command list, see [../user/commands-reference.md](../user/commands-reference.md).

This page is the operator-reference view: run modes, panels, and the specifics of how Control Room behaves in a live session.

## Run Modes

```sh
uv run python3 control_room.py                         # same as local
uv run python3 control_room.py local                   # server bound to 127.0.0.1
uv run python3 control_room.py lan                     # server bound to detected LAN IPv4 (recommended)
uv run python3 control_room.py serve --host 0.0.0.0 --port 8765
```

Every mode prints its URL; open it manually in a browser. No arguments starts `local`.

`lan` autodetects a non-loopback IPv4, preferring RFC1918 addresses and skipping VPN-owned ranges like `198.18/15` (Cloudflare WARP) and `100.64/10` (CGNAT). Use `--host` for an explicit bind, `0.0.0.0` for all interfaces.

Access token defaults to `edcr` when `--token` is omitted; the built-in web page auto-fills the same default. Override on both ends if you want a different token.

If `config.toml` exists in the repo root, EDControlRoom loads it automatically.

For multi-client / operator-vs-observer semantics, see [control-room-remote.md](control-room-remote.md).

## Panels

Web pages show ship status, activity and routine progress, haul statistics, markets and travel. Use `/markets` for commodity tables and Best deal.

## Ship-Affecting Delay

Commands that press keys into Elite wait `5` seconds before the first press so you can focus the game window. `instant`, `instant on`, `instant off` toggle that delay for future commands. Useful when you are remoted in and do not need the pause.

## Haul Behavior

For the workflow story, see [../user/haul-workflow.md](../user/haul-workflow.md). Behavior specifics:

- Select or import a route on `/haul`, then click **Start route**.
- Resume is journal + sidecar based; no clean-state assumption.
- The selected route and saved haul state persist across restarts.
- Use **Stop after run** for a station-1 boundary stop or **Stop now** to cancel immediately.
- TUI prompts and replay shortcuts are no longer available. `Ctrl-C` in the server terminal shuts down the server.

## Multi-Leg Haul

`multi_leg_haul <route.json | spansh-url>` (alias `mult`) runs a standalone finite multi-leg route. Route input can come from the normalized JSON at `docs/schemas/multi_leg_haul.schema.json` (see `docs/examples/multi_leg_haul.example.json`) or from a Spansh trade-result URL / payload. Resume state is re-derived from journal, `Cargo.json`, `Market.json`, and the route definition. The public schema intentionally excludes plan / execution state.

## Persistence

- `.control_room_state.json`: cross-session command history and the saved default haul profile.
- `artifacts/control-room.log`: mirror of consumed journal events.

## Related

- [../user/commands-reference.md](../user/commands-reference.md)
- [bindings-files.md](bindings-files.md)
- [input-timing.md](input-timing.md)
- [market-timing.md](market-timing.md)
- [manual-journal-routine-testing.md](manual-journal-routine-testing.md)
- [control-room-remote.md](control-room-remote.md)

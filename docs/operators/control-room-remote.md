# Control Room Multi-Client Mode

Use the web Control Room when one machine owns the runtime and other devices watch or control it over the LAN. The remote Textual `connect` client has been removed.

For the recommended single-user LAN setup, see [../user/getting-started.md](../user/getting-started.md). For run modes, see [control-room.md](control-room.md).

## Commands

Start the runtime server:

```sh
uv run python3 control_room.py lan
uv run python3 control_room.py serve --host 0.0.0.0 --port 8765
```

Open the printed URL in a browser. Pass `--token <your-token>` to override the default `edcr`; clients must use the same token. The server speaks callouts unless started with `--no-tts`. Browser speech can be enabled separately on each device.

## Operator Semantics

- The first authenticated session becomes `active_operator` by default.
- Later sessions observe until they claim operator; only one session can issue commands at a time.
- Observers receive state, activity-log lines and announcements.
- When the active operator disconnects, the next authenticated session is promoted automatically.
- Closing a browser does not stop a running routine. Use the page's stop controls before closing it when you want the routine to end.

## Scratch Probe

For transport-only validation without opening a browser, use:

```sh
uv run python3 tools/scratch/scratch_control_room_remote.py server.example:8765 --token 1001
uv run python3 tools/scratch/scratch_control_room_remote.py server.example:8765 --token 1001 --claim-operator --watch-seconds 10
```

The scratch probe fetches `health`, `capabilities`, and `hydrate`, validates the advertised remote surface, then opens a websocket session using native auth: bearer header first, advertised query-parameter fallback second.

`GET /capabilities` now advertises both `message_schema_url` and `browser_probe_url`, so future launchers or web shells do not need to hardcode the hosted browser entrypoint.

For a browser-native smoke check against the same LAN server, open:

```text
http://<server-host>:8765/browser-probe
```

The served page uses `fetch()` plus browser `WebSocket` directly against `GET /health`, `GET /capabilities`, `GET /hydrate`, `GET /schema/control_room_message.json`, and `WS /session`, and it can claim operator, submit command input, cancel active routines, and exercise replay-browser commands. It follows the server's advertised websocket auth query-parameter metadata instead of hardcoding `access_token`, uses reconnect/backoff so stale browser state heals from fresh hydrate data after transient disconnects, disables mutating controls while the browser session is only an observer, reacts explicitly to active-operator changes, and shows recent activity state directly in the page.

If you want to open the same probe from disk instead of through the server, the source file still lives at:

```text
tools/scratch/control_room_remote_browser.html
```

## Current Caveats

- authentication is still a shared LAN token, not per-user auth
- the deepest remaining risk is live runtime behavior under real routine-heavy sessions, not protocol plumbing
- stale-market, wrong-station, and wrong-commodity recovery wording still needs more live validation

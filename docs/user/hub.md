# Hub Control Room

Hub and peer modes serve web pages. Open the printed URL manually; no browser opens automatically. A no-argument launch uses `local`; use the explicit `hub` and `peer` modes below for LAN access.

With more than one machine that plays Elite (a desktop, another PC, a handheld), make one Control Room the **hub**. The hub is the one control room you open: it keeps the market and station data and the haul history of every machine, and its pages show and drive whichever machine is playing. The other machines are **peers**: they send everything they learn up to the hub and run the commands it sends down.

One machine on its own needs none of this: the default role, **standalone**, is the single-machine Control Room.

## Roles

Start each machine with its role, no config needed:

```bash
uv run python3 control_room.py hub    # on the hub
uv run python3 control_room.py peer   # on every other machine
```

`hub` and `peer` are `lan` with that role, whatever `[hub] role` says. Without a `[hub] token` the peer link uses the page token (`--token`, default `edcr`), the same on every machine; set `[hub] token` on all of them for a separate link secret. `lan` with `[hub] role` set in `config.toml` works as before.

| | hub | standalone (default) | peer |
|---|---|---|---|
| Market and station database | yes | yes | none |
| EDDN listener | when `[eddn] enabled` | when `[eddn] enabled` | never |
| Inara haul search | runs it | runs it | asks the hub |
| Haul history | every machine's runs | its own | writes its own file, sends every run up |
| Station facts from its journal | into its database | into its database | sent up |
| Journal events (chat and friends left out) | every machine's | its own | sent up |
| Trip time settings and fit (`/config`) | edits them | edits them | uses the hub's, read only |
| Web pages | show and drive any machine | drive itself | fallback when the hub is down |
| Runs routines for its own game | yes | yes | yes |

The hub can play too: its own game is just another node in the node picker.

## Set up the hub

Optional settings, for `lan` or to name the machine:

```toml
[hub]
role = "hub"
token = "pick-a-long-secret"   # every peer must present this
name = "Desk"                  # shown on the pages; default: the host name

[eddn]
enabled = true                 # optional: live market prices for /routes
```

Start it on the LAN (see [getting-started.md](getting-started.md)):

```bash
uv run python3 control_room.py lan --token <page-token>
```

`--token` protects the hub's own pages and API, like on any server. `[hub] token` is a separate secret only for peer links.

`lan` binds every LAN interface address (it skips VPN and CGNAT ranges such as `100.64.0.0/10` and `198.18.0.0/15`) and advertises them all in one record, so a hub on Wi-Fi and Ethernet on two subnets is found from both. A peer dials the address on its own subnet first, then the others. Set `[control_room] lan_all_interfaces = false` to bind and advertise only the default-route address. Interfaces are read when the server starts: after joining or leaving a network, restart it. `serve --host 0.0.0.0` also works and advertises the detected LAN address. `local` and `serve` on `127.0.0.1` are not advertised, because no other machine could reach them. The log says which: `Listening on 192.168.1.20, 192.168.2.20, 127.0.0.1 (port 8765)` and `Hub advertised over mDNS as Desk at 192.168.1.20, 192.168.2.20 (port 8765)`. A LAN-bound server also listens on `127.0.0.1`, so a local tunnel such as `tailscale serve` can proxy to `http://127.0.0.1:8765`; set `[control_room] lan_also_localhost = false` to bind the LAN address only.

The hub needs Playwright and Chromium for Inara searches ([install.md](install.md)).

## Set up a peer

```toml
[hub]
role = "peer"
token = "pick-a-long-secret"   # the hub's [hub] token
name = "Deck"                  # default: the host name
# url = "http://192.168.1.20:8765"   # optional: skip discovery and use this hub
```

Start the peer as usual (`lan`, `serve` or `local`); its own `--token` still protects its own pages. The peer opens one link to the hub and keeps it open, redialling with backoff (1, 2, 5, 10, then every 30 s) whenever the hub goes away. The peer always dials out, so the hub needs no peer address and no port opened on the peer.

### Discovery and the remembered hub

Without `url`, the peer finds the hub on the LAN over mDNS (service `_edcr._tcp.local`, with a TXT record holding `role=hub`, the hub's id, name and version). The token still has to match. A macOS peer browses with the system `dns-sd` tool (mDNSResponder), so it needs no Local Network permission for Python; Linux and Windows peers browse with `zeroconf`. A browse takes about 3 s, plus up to 3 s for each advert that no longer answers.

- The first hub that accepts the peer is **remembered** in `.control_room_known_hub.json` next to the peer's `config.toml` (its id, name and last address). The log says `Hub Desk (...) is now this peer's hub`.
- From then on the peer dials only that hub, wherever it moves on the LAN. If another hub appears, the peer logs `WARNING: another hub ... is on the LAN; ignoring it` and stays with its own. A hub that answers with a different id is refused with `WARNING: not linking to ...`.
- With two hubs on the LAN and none remembered yet, the peer does not guess: it logs `several hubs on the LAN (...); set [hub] url to pick one`.
- **To switch to another hub**, stop the peer, delete `.control_room_known_hub.json` next to its `config.toml`, and start it again. Or set `url`, which skips discovery and the remembered hub.

Give the hub a fixed LAN address (a DHCP reservation on the router) when you use `url`. Discovery does not need one.

### Node id

Every hub and peer has a stable node id in `.control_room_node_id` next to its `config.toml`, made on the first start. Do not copy it to another machine: a peer with the hub's own id is refused (`delete the copied node id file on the peer`). Delete a copied file and restart to get a new id.

## Settings

All under `[hub]`; defaults in `defaults/hub.toml`.

| Key | Used on | Meaning |
|---|---|---|
| `role` | all | `standalone` (default), `hub` or `peer` |
| `token` | hub, peer | the secret on the peer link; required on both |
| `name` | hub, peer | the name shown on the hub; default the host name |
| `url` | peer | optional hub address; empty means discovery |
| `outbox_file` | peer | markets, station facts, haul runs and journal lines waiting for the hub (`.control_room_hub_outbox.sqlite3`) |
| `runs_file` | hub | every peer's haul runs, tagged with their node (`.control_room_hub_runs.jsonl`); the hub's own stay in `control_room.haul_runs_file` |
| `journal_events_file` | hub, standalone | every node's journal events, chat and friends left out (`.control_room_journal.sqlite3`) |
| `journal_sync_file` | all | how far this node's journal files have been passed on (`.control_room_journal_sync.json`) |
| `voice_file` | hub | the voiced node, the hub speaker switch and the mute (`.control_room_hub_voice.json`) |
| `timeout_s` | peer | seconds to wait for the hub on routes, status and station facts (10) |
| `search_timeout_s` | peer | seconds to wait for an Inara search on the hub (180) |
| `heartbeat_s` | peer | seconds of quiet before the peer pings the hub; twice that without an answer redials (30) |

## Using the hub's pages

Open only the hub's pages. Every page has a **node picker** in the sidebar (on phones, at the top of the ☰ More menu): each machine with its name, ship and running routine, the hub's own game first. The choice is kept per browser; picking another node reloads the page onto it. A node that drops shows as offline, the page says `Node Deck is offline` and picks it up again when it links.

- **Driving a node**: on the picked node, the haul page, Controls, Travel and the command box run on that machine with the same rules as its own pages (busy routines refuse idle-only commands, answers come back unchanged). `POST /api/command` and `/api/stop` take `?node=<node_id>` the same way ([command-api.md](command-api.md)). When the node drops mid-command the page gets `Node Deck is unreachable` instead of waiting.
- **Route recommendations**: the hub checks its market database for its own game and each connected peer every 300 seconds, using each ship's hold, laden jump range, selected route and time model. Peers publish their selected route; they never query a local market store. By default `[eddn.recommend] deliver_to_peers = false`: computed peer lists stay on the hub, with no recommendation frame sent to or spoken by a peer. `/haul` searches EDDN only and lists **Better routes** with Select and Dismiss. The hub owns each peer's list, Dismiss and repeat keys, overlays its results onto peer hydrates, and speaks node-named lines with a per-node 300 s gap. These use the selected node and the hub speakers/browser play switches; Mute <node> only silences the peer. Select still saves the route on the peer. Set `deliver_to_peers = true` on the hub and restart later to restore the original peer-owned state and voice path. Nothing auto-selects or starts. See [trade-routes.md](trade-routes.md).
- **Markets and routes**: the hub owns the market and station database, so `/routes` and Best deal read it directly, from the picked node's ship and system. `/markets` always lists the hub's recent markets: its own and every peer's, which peers push up (`control_room.recent_markets_limit`, default 20). The picked node only sets the ship that prices trips (hold and laden range), and an offline node keeps its last reported ship.
- **Trip time**: the hub keeps every node's journal events, so it fits the trip time on all of them; `/routes` and Best deal use that fit for the picked node's ship. The hub's **Config** page shows the fit for the picked node's ship (its last reported one when it is offline) and edits the settings, whichever node is picked. A peer's own Config page shows the hub's settings read only, and a peer whose hub is away uses its own configured values ([trade-routes.md](trade-routes.md)). `tools/journal_events.py` on the hub counts the stored events per node, so you can check that a peer's events arrive.
- **Central history**: the haul page's History panel, `/api/haul-stats` and Best deal's measured profit per hour read every machine's runs. The History panel gets node and ship filters once there are two to pick.

## TTS on the hub

Every machine speaks its own callouts and also sends their text up the link. The hub can play one machine's callouts too: the node picked in the node picker. Picking a node on any hub page makes it the voiced node for the whole hub, so two machines never talk over each other; with nothing picked it is the hub's own game. Under the node picker the hub pages show:

- **Play on hub speakers**: the hub speaks the picked node's callouts on its own speakers, queued behind its own callouts. Hidden when the hub's own game is picked: it already speaks there.
- **Play in this browser** (per browser): the page plays the picked node's callouts, as Piper audio when the hub has `[tts.piper]`, otherwise with the browser's own voice. While it plays, the page's own browser speech stays quiet.
- **Mute <node>**: the picked node stops speaking its own callouts, so they play only on the hub; it still sends them up. Its own pages stay quiet too, and its pages say so: the Hub chip reads "muted" and a note under it (and in the haul page's speech settings) reads "Muted by the hub: callouts play on the hub." It can be ticked only while one of the two play boxes is on. The node speaks again on its own when nothing plays its callouts on the hub (hub speakers off and no browser playing), when another node is picked (which also clears the box) or when its hub link drops, so callouts are never silently lost. When the link comes back, the hub mutes it again.

If another browser picked a different node since, the panel says so and offers to voice this page's node instead.

Messages in a node's `[tts] disabled_messages` are never sent up, so the hub and listening pages skip them too. To keep a node silent for good, start it with `--no-tts` (it still sends its callouts up).

## Offline behaviour

- Market snapshots, station facts, finished haul runs and every journal line (chat and friends left out; the first link sends the whole journal history) go into the peer's outbox first and leave it only when the hub has stored them. While the hub is away the outbox grows; on reconnect it drains in order. Restarting either machine loses nothing.
- Update the hub before its peers. A hub that does not know an item kind yet keeps it on the peer and takes it after its own update; hubs before 2026-11-13 dropped such items instead.
- The hub stores idempotently: the newest market snapshot and station fact win, haul runs are kept once per run and node, and journal lines once per node, file and line.
- Live state, activity and callouts are not queued: callouts spoken while the link is down are not voiced on the hub later.
- On the peer, routines and hauls keep running. Its own pages still work as a fallback; searches and panels with hub-owned data (routes, Best deal facts and history) report that the hub is unreachable. Better routes keeps its last list and check time with a Hub unreachable note, disables Select/Dismiss and receives no new callouts.

## Is it connected?

- **Sidebar Hub chip**: on a peer it shows the link (green up, red down), the last contact and how many outbox items are waiting; on the hub the number of linked peers.
- **Log**: the peer logs `Hub link up: Desk (...)` and `Hub link to ... lost`; the hub logs `Peer Deck connected` and `disconnected`. Both also write it to `.control_room_server.log` ([troubleshooting](troubleshooting.md#read-the-server-log)).
- **API** (page token): `GET /api/hub-status` (peer: `connected`, `url`, `hub_name`, `last_contact_at`, `last_error`, `outbox_pending`; hub: `peers_connected`), `GET /api/nodes` on the hub (every node with `connected`, `last_contact_at` and `state`).

## Troubleshooting

| Symptom | Check |
|---|---|
| Peer logs `no hub found on the LAN` | The hub runs with role `hub` on `lan` or `serve --host 0.0.0.0` (not `local`), both machines are on the same LAN (mDNS does not cross VPNs or routed subnets), and the hub log shows `Hub advertised over mDNS`. On a macOS peer, run `dns-sd -B _edcr._tcp local` (Ctrl-C to stop): if the hub is not listed there, the Mac does not see it on the LAN at all. On a macOS hub, the advert works without extra permission, but if other machines cannot reach its pages, allow Local Network access for the terminal app in System Settings → Privacy & Security. If the hub machine is on two networks (for example Wi-Fi and Ethernet on different subnets), `lan` listens on and advertises both: check the hub's `Listening on` line lists the address on the peer's subnet. If it does not, the hub joined that network after it started: restart it. Or set `[hub] url`. |
| Peer logs `remembered hub ... not found on the LAN` | The remembered hub is off or not advertising. To use another hub, delete `.control_room_known_hub.json` next to the peer's `config.toml`. |
| `WARNING: another hub ... is on the LAN` | Another Control Room runs as a hub. The peer ignores it; nothing to do unless you want to switch. |
| `several hubs on the LAN` | Set `[hub] url` on the peer, or stop the extra hub. |
| `Hub ... refused the link: ...` | A wrong `[hub] token` on the peer, or a copied `.control_room_node_id` (delete it on the peer). |
| Chip red, outbox growing | The hub is down or unreachable; items wait and are sent on reconnect. |
| Config error `hub.token is required` | Set `[hub] token` on the hub and on every peer. |

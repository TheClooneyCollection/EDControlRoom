# Trade Routes (EDDN)

The web **Two-way haul** (`/haul`) and **Routes** (`/routes`) pages find two-way trade routes from EDDN market prices. `/haul` uses EDDN only; the Inara search code remains available to other callers.

## Where the prices come from

A standalone or hub Control Room always keeps a local SQLite market database, `.eddn_markets.sqlite3` in the repo folder (about 3.5 KB per market); a peer keeps none and asks the hub. Your own visited markets and the systems and stations in your journal always go into it. With `[eddn]` on, the `lan` server also listens to [EDDN](https://github.com/EDCD/EDDN), the feed other commanders' tools upload market data to, and every market update goes into the same file. Markets not updated for 7 days are dropped.

The EDDN listener is on by default on hub and standalone servers; peers use their hub. Set `enabled = false` under `[eddn]` to opt out (see Settings below). Set `snapshot_url` to a hosted manifest URL to fill an empty database in the background without a listener. Without a snapshot source the database starts empty, so give it a while: after an hour or so the busy parts of the bubble are covered, and coverage keeps growing while the server runs.

## Checking it works

- The server log prints an EDDN status line every 30 seconds:
  `EDDN connected: 5210 msgs, 830 market updates, 0 errors | db 553 markets, 41000 prices, ...`
- "EDDN relay silent; reconnecting." now and then is normal; the listener reconnects by itself.
- A configured snapshot fills an empty database or one whose newest market is over an hour old at startup. With the listener off, it checks every 3 hours (configurable) and downloads only a changed file; with the listener on, there is no timer. Peers use their hub. Newer local markets always win. The last filename is held in memory, so a restart can safely re-import the same file.
- The snapshot log reports its size, data age, imported counts and duration. The Routes panel shows `snapshot` and data age without a listener, or adds snapshot age beside the listener status; it adds an activity line only when a new fetch finishes.
- On `/routes`, the **EDDN** chip in the top bar shows the market count, and the **EDDN listener** panel adds a line every 10 seconds with what arrived since the last check.

## Sharing a snapshot as files

To share market data without hosting anything, open **Routes** (`/routes`) on the hub or standalone server and use the **EDDN listener** panel. Peers use their hub's `/routes`; the buttons are hidden on a peer.

1. Leave **Include station services** checked to share service listings too, or uncheck it to leave them out. Click **Export** and send the downloaded `markets-<time>.sqlite3.gz` file.
2. On the receiving server, click **Import**, choose the `.gz` file and confirm the merge inline. A `.gz` from a CLI export folder also works; no manifest is needed for the browser import.

Import merges newest-wins: newer local markets are kept. Before merging, the server writes `<db>.pre-import.bak` beside the market database, replacing the previous backup. The listener can stay running. Markets older than `eddn.max_age_days` (7 days by default) are skipped; the result shows imported counts, how many were skipped, the backup path and duration. Browser uploads are capped at 512 MB compressed.

Snapshots contain the market store (systems, stations, markets, prices, carriers and optionally station services). Haul history, journal events and the recent-markets list are not included.

For command-line sharing, export a snapshot folder:

```sh
uv run python3 tools/market_snapshot.py write .eddn_markets.sqlite3 artifacts/snapshot-export
```

This writes `manifest.json` and a `markets-<time>.sqlite3.gz` (about 30 MB), including station services by default; add `--no-services` to omit them. Keep both files in one folder for a CLI import; the manifest names the data file.

The receiver imports it with a `file://` URL to the manifest (on Windows, `file:///C:/path/to/manifest.json`):

```sh
uv run python3 tools/market_snapshot.py fetch "file:///path/to/manifest.json" .eddn_markets.sqlite3
```

Newer local markets win, so the import never overwrites fresher data. A snapshot from an older schema imports; one from a newer schema is refused until the receiver updates. The files are a one-off copy: export again to share newer prices.

## Finding and selecting routes on Haul

Search on `/haul` covers the whole store. **Route length** caps the distance between the two stations (100 Ly by default); **Distance from** only labels how far stations are from you. Blank filters use the server's `haul_search.toml` and ship defaults. EDCR trip time and Cr/h use the viewed ship's laden jump range; with no range available the configured fallback applies. `/routes` keeps its existing configured range unless a caller explicitly requests the ship range.

Search never chooses a route for you. Click a row to select it, or use Copy / paste, then press **Travel**, **Start route** or **Track only**. Rows whose commodity name is unknown remain visible but cannot be selected. The result text reports markets left out by each filter.

### Better routes

The hub or standalone server checks every 300 seconds and searches when market data or ship/selected-route inputs changed. It compares the selected pair at current prices under the same time model. A candidate must gain both **15%** and **20 million Cr/h**. Without a selected route, or when its current price cannot be estimated, the top routes are shown; missing baseline inputs are explained.

**Better routes** lists up to 10 candidates from the top 200 search results, with earnings, gain, jumps, distance and price ages. The footer counts routes below the threshold, unknown commodity names and dismissed routes. **Select** saves your choice and fills Travel's target; **Dismiss** hides that candidate until you select another route. Neither action starts travel or hauling. During a running haul, use Stop after run before starting the new route.

A changed best route, or another 15% increase in its estimated earnings, can trigger a TTS callout at most once per 300 seconds, including during a haul. Normal voice, mute and browser speech settings apply; add `route_recommended` to `tts.disabled_messages` to silence only this callout. Peer recommendations are shown and heard only on the hub by default: open the hub's `/haul?node=<peer>`. The hub stores each peer's list, dismissals and repeat keys, and no recommendation is sent to or announced by the peer. Hub voice speaks the selected node with its name, using **Play on hub speakers** and/or **Play in this browser**; **Mute <node>** silences the peer, not these hub lines. The gap is per node. Set `deliver_to_peers = true` on the hub and restart when ready to restore delivery, state and callouts on peers; no code change is needed. **Select** always goes to the peer to save your explicitly chosen route. If the link drops, the last list and check time remain visible with **Hub unreachable**, actions are disabled, and no new recommendation is announced.

## Using the Routes page

- **Near** shows routes whose first station is within range of your current system (or the system you type). **Global** searches every market in the database.
- In Near, the range is also how far the first station may be from you: with **1 jump** or **2 jumps** a short route 50 Ly away is left out. Use **4 jumps**, **100 Ly** or **Global** to see it.
- Each station's title line shows how many Ly away it is from your current system (or the system you type), when that system has coordinates in the database; the **Jumps** column shows the Ly between the two stations.
- The **Out** and **Back** columns show each leg on three lines: the commodity; its buy price at the loading station, sell price at the other one, the margin per ton and the tons in a full hold, e.g. `3,420 → 40,684 (+37,264/t) × 720 t`; then supply at the loading station and demand at the other, e.g. `Sup 14,595 · Dem 2,310`. `/haul` route rows show the same three lines per leg in the Cargo column, without the tons.
- **1 / 2 / 4 jumps** size the range by your laden jump range; **100 / 250 Ly** use a flat distance.
- Filters: cargo, min supply, max station distance (Ls), max data age, surface stations, fleet carriers. Empty fields fall back to `haul_search.toml` and your current ship.
- Fleet carriers show their display name with the callsign, e.g. `GRAND ARTS THEATRE (JFF-15Z)`. The title line says `open` or `closed`; the line below says who a closed carrier docks (squadron, friends, both or nobody), or `access unknown` when no EDDN upload has reported it yet. With fleet carriers on, **Open to all only** (on by default) hides carriers known to dock only their squadron or friends; carriers of unknown access stay.
- Carriers that have moved on are hidden: one whose signal was seen in another system after its market was read, one a `CarrierJump` put elsewhere, or one missing from the carrier list your own journal wrote for its system later. The game writes that list once per visit, at login or your first drop from supercruise there, so jumping through a system in supercruise does not check it.
- Demand is not filtered: a station buys anything it lists a sell price for, even with a tiny demand (for example a station that also produces it).
- Routes are ranked by profit per hour. The trip time is an estimate fitted from real haul runs: jumps, supercruise distance and time docked.
- Profit per trip should match Inara's for the same hold. Profit per hour usually comes out lower than Inara's, because this trip time is more cautious (for example 930 s where Inara implies about 770 s). It was fitted on real runs, so trust it over Inara's.
- **Copy** puts the route on the clipboard as JSON; paste it into the **Copy / paste route** box on the haul page to run it. Routes with a commodity whose in-game name is not known yet show "name unknown" instead; visiting a market that sells it teaches the name.

Prices are only as fresh as the last commander who docked there; the **Data age** column shows how old each route's prices are.

The haul page and the Markets page show fleet carriers the same way, `NAME (CALLSIGN)`, once the market database has seen the carrier's name; until then they show the callsign.

## Best deal on the Markets page

The **Best deal** panel on `/markets` compares two stations whose market you opened and shows the numbers Inara's trade route view shows:

- **Profit per ton**: both legs added (Cr/t).
- **Profit per trip**: a full-hold round trip, the hold capped by the seller's stock.
- **Profit per hour**: profit per trip over the estimated round-trip time, from the same time model as the Routes page, with the trip time, jumps and distance under it. Empty **Laden jump range** uses your ship's laden range, worked out from its journal `Loadout` (full hold and full tank, shown as `<value> (ship)`); before a Loadout is seen it falls back to `haul_search.toml` as on the Routes page.
- **Measured per hour**: profit per hour of your completed haul runs between the two stations, either direction, flown in the ship you are in now, over the window picked next to it (48h, 7 days by default, 30 days or all; the page remembers your pick). It shows the run count, the average loop time and the laden jump range the newest of those runs was flown at, with your ship's range today beside it when that differs, so a ship that now jumps further shows. Each run records its ship (ship ID, type, name, ident, cargo capacity, max and laden jump range); runs from before ship tracking count within the window and are counted as "ship unknown". On a hub it counts every node's runs (the hub's own and every peer's); a peer asks the hub, and says so when the hub is away.

The estimate needs each system's coordinates and each station's distance from the star and type. They come from the market database (EDDN messages, your journal: a station you docked at, a system you jumped to, and your Market.json station types; newest wins), then from the [Ardent Insight](https://ardent-insight.com) API for what is still missing. Ardent answers are kept in the same database, which helps the Routes page too. On a peer the panel shows "-" and says the hub supplies station facts. If Ardent is slow or down (3 second limit, tried again after 10 minutes) or one is still unknown, the panel shows "-" and names what is missing; it never guesses.

## Settings

In `config.toml`:

```toml
[eddn]
enabled = true           # default; false opts out of the live listener
snapshot_url = ""        # hosted manifest URL; empty disables snapshot downloads
snapshot_refresh_hours = 3.0 # positive; periodic checks only without the listener
database_file = ".eddn_markets.sqlite3"
max_age_days = 7.0       # drop markets older than this
status_every_s = 30.0    # server log status line; 0 turns it off

[eddn.recommend]
enabled = true
deliver_to_peers = false # hub owns peer lists/voice; true restores peer delivery
check_every_s = 300
max_route_ly = 100
min_gain = 0.15
min_gain_cr_h = 20000000
list_cap = 10
tts_gap_s = 300

[eddn.time_model]        # trip time for profit per hour; set only what you change
source = "config"        # "fitted": fit them per ship from the journal events instead
fit_days = 14.0          # days of journal events the fit reads
fit_ship = "current"     # "current" ship, "pooled" (every ship) or a ShipID such as 9
docked_s = 90.0          # trading while docked, per station
travel_base_s = 110.0    # undock, leave the station, dock again
first_jump_s = 170.0     # charge, align and the first jump
per_extra_jump_s = 65.0  # each further jump
supercruise_coeff = 13.0 # supercruise seconds = coeff * Ls^(1/3)
unknown_dist_ls = 1000.0 # Ls assumed when a station's distance is unknown
surface_extra_s = 30.0   # planetary approach and landing
```

Restart the server after editing these by hand, or use the Config page below.

With `source = "fitted"` the hub (or a standalone server) fits the values to how you actually fly, from the journal events of every node over the last `fit_days`: per ship once it has 30 clean Undocked-to-Docked legs, else every ship pooled, else the configured values. A field with fewer than 10 legs that tell it apart (for example two-jump legs for `per_extra_jump_s`) keeps the configured value. A peer uses its hub's settings and fit for its own ship. `fit_ship` picks whose fit: the ship you fly (`current`, falling back to pooled when it has too few legs), every ship pooled, or one ship's fit for every ship. The **Config** page (`/config`) shows both sets side by side with the legs behind each fitted value. Ships are named as in game, for example `Panther Clipper Mk II MR-06P`. The list shows every ship with legs in the window; one with fewer than 30 is marked and uses the pooled fit. Edit the configured values, pick **Configured** or **Fitted**, pick the ship in the list beside **Fitted** (the table shows that ship's fit as you change it) and press **Save**. It writes `[eddn.time_model]` in `config.toml` and applies at once, no restart. On a peer the page shows the hub's settings read-only; change them on the hub. `/routes` and Best deal say which set the trip time came from.

On a second machine you can skip the listener and ask a home Control Room instead: see [hub.md](hub.md).

`tools/eddn_listen.py` runs the same listener on its own, without the server. Do not run it while the server is listening: both would write the same database.

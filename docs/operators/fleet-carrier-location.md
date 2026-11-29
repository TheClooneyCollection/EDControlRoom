# Finding our fleet carrier

Where the commander's fleet carrier is parked, how Control Room knows, and how friends can find it without us.

## In Control Room

- The **Fleet carrier** card at the top of `/travel` shows name, callsign, system (and body when known), docking access, when the position was last seen, and any jump still pending.
- **Copy for friends** copies one line, for example `MY FC (ABC-123) is at Col 285 Sector AR-M d7-70. Docking open to everyone.` **Copy callsign** copies just the callsign.
- It is backed by `GET /api/fleet-carriers` (`edcr/fleet_carrier.py`). The hub or a standalone server answers from its own journal events store, whichever node a page has picked. A peer asks the hub over the link (`fleet_carriers` request), and the answer carries `"hub": <label>`.
- The card refreshes every 60 s. An empty list means no node has written `CarrierStats` or `CarrierBuy` yet. Opening carrier management in game once writes `CarrierStats`.

## How the position is worked out

Every node's journal lines land in `[hub] journal_events_file` (default `.control_room_journal.sqlite3`, table `journal_event`, keyed by node, file and line). The carrier events used:

| Event | What it gives |
| --- | --- |
| `CarrierStats`, `CarrierBuy` | Marks a `CarrierID` as ours. Callsign, name; `CarrierStats` also has `DockingAccess`. |
| `CarrierDockingPermission` | Newer `DockingAccess`. |
| `CarrierLocation` | Where it is: `StarSystem`, `SystemAddress`, `BodyID`. Written at login and right after a jump. |
| `CarrierJumpRequest` | Target `SystemName`, `Body` name and `DepartureTime`. Supplies the body name for a later `CarrierLocation` with the same `SystemAddress` and `BodyID`. |
| `CarrierJumpCancelled` | Drops the pending jump. |

`CarrierJump` is not used: when the commander is on foot or flying it has no `CarrierID`, and a `CarrierLocation` follows it anyway. A jump requested but never seen arriving (the game was closed) stays as `pending_jump`. Once `departs_at` has passed the card says it is most likely there.

## Asking by hand

On the hub machine, from the repo root (read only, safe while the hub runs):

```sh
sqlite3 "file:.control_room_journal.sqlite3?mode=ro" \
  "select datetime(timestamp,'unixepoch'), event, body from journal_event
   where event in ('CarrierLocation','CarrierJumpRequest','CarrierJumpCancelled')
   order by timestamp desc limit 5;"
sqlite3 "file:.control_room_journal.sqlite3?mode=ro" \
  "select body from journal_event where event='CarrierStats' order by timestamp desc limit 1;"
```

Or in Python: `read_carrier_positions(sqlite3.connect("file:.control_room_journal.sqlite3?mode=ro", uri=True))`.

The newest `CarrierLocation` is the answer unless a newer `CarrierJumpRequest` without a later `CarrierJumpCancelled` exists. The store only knows what nodes have synced, so a jump made from a machine that is not a node is missing. Check the newest event time across the whole table (`select datetime(max(timestamp),'unixepoch') from journal_event`) before trusting it.

The EDDN store (`.eddn_markets.sqlite3`, table `station`, `market_id` = `CarrierID`) also lists the carrier, but it only moves when someone uploads the carrier's market from its new spot, so it is often a jump behind.

## How friends find it themselves

1. **In game (always current):** search the callsign in the galaxy map, or open the system's navigation panel once there. Docking access must allow them (`all`, or `friends` with them on the friends list).
2. **Inara:** search the callsign. Inara learns positions from EDDN uploads (EDMC and similar tools) and the owner's Inara API feed, so it can lag hours or days.
3. **Spansh** (spansh.co.uk station search): search the callsign. Also from EDDN, usually the quickest of the sites once anyone docks or uploads there.
4. **EDSM:** same source, usually slower.

To keep the sites current without docking, the owner can run EDMC with EDDN upload and the Inara API turned on. Each jump then updates them.

# 0025: FC Management Page

## Status

Decisions confirmed 2026-11-29; not built. Mission M12.

## Why

Moving the fleet carrier means remembering where it is, which system to send it to, whether it is in range and whether the depot has enough tritium. A Control Room page should answer all of that in one place, and record the Carrier Management menus so a later mission can automate the jump.

## Findings (2026-11-29)

- `edcr/fleet_carrier.py` already builds `CarrierPosition` (system, body, pending jump) from the hub's `journal_event` store. `GET /api/fleet-carriers` serves it, and a peer asks the hub (`REQUEST_FLEET_CARRIERS`). The travel page card is `web/fleet-carrier.js`.
- The store keeps every journal event, so `CarrierStats` (`FuelLevel`, `JumpRangeCurr`, `JumpRangeMax`, `SpaceUsage.TotalCapacity` / `FreeSpace`) is already there. The game writes it only when the owner opens carrier management, so it goes stale after each jump.
- Coordinates: the market database `system` table (`name`, `x`, `y`, `z`) and `StarPos` on `FSDJump` / `Location` / `CarrierJump` events in `journal_event`. Both are on the hub.
- Haul route: the viewed node's `selected_trade_route` (`from_system`, `to_system`) and its current system (`ship.system`) both arrive in the `control_room.hydrate` payload pages already get (`web/travel.js:181`, `web/active-route.js:144`).
- Carrier Management GuiFocus and menu order are unknown. Docked access is via Station Services, next to Launch.

## Decisions (confirmed with the user)

- The user sets jumps both docked on the FC (Station Services) and remotely from the cockpit right panel, Carrier tab.
- Targets: the current system and both ends of the haul route (`from_system`, `to_system`), each with a copy button.
- Warnings: over 500 Ly, and tritium short of an estimate from distance and carrier mass. When a value cannot be computed, show the reason in place of the number.
- The hub computes distances and tritium, whichever node the page views.
- Probe: a read-only recorder; the user walks the menus by hand. No key is sent in this mission and no menu automation is built.

## Rejected

- A script pressing UI keys to probe the menus: Station Services is next to Launch, and the recorder gets the same facts with no risk.
- A fixed tritium threshold: it would warn on short jumps and miss long ones.
- The hub reading the route selection on its own: it lives on the node and the page already has it from hydrate.
- Cooldown countdown: `CarrierLocation` is also written at login, so the end of a jump cannot be told apart. Out of scope.

## Design

### A. Model (`edcr/fleet_carrier.py`, `tests/test_fleet_carrier.py`)

```python
JUMP_RANGE_LY = 500.0
Coords = tuple[float, float, float]

@dataclass(frozen=True)
class CarrierFuel:
    fuel_level: int              # depot tritium, t
    jump_range_curr: float | None
    jump_range_max: float | None
    used_space: int | None       # TotalCapacity - FreeSpace
    read_at: float               # CarrierStats timestamp
    moved_since: bool            # a CarrierLocation in a different system came after it

# CarrierPosition gains a last field: fuel: CarrierFuel | None (None until the first CarrierStats).

def estimate_tritium(distance_ly: float, mass_t: int) -> int:
    """Community formula, rounded up: 5 + distance * (25000 + mass) / 200000. Mass = used space + fuel."""

@dataclass(frozen=True)
class JumpTarget:
    label: str                   # "current", "haul_from", "haul_to"
    system: str
    distance_ly: float | None
    tritium: int | None
    warnings: tuple[str, ...]    # "Over 500 Ly", "Needs ~N t tritium, depot has M t"
    reason: str | None           # why distance or tritium is missing

def jump_target(label: str, system: str, *, carrier: CarrierPosition,
                carrier_coords: Coords | None, target_coords: Coords | None) -> JumpTarget

def read_system_coords(journal_db: sqlite3.Connection, market_db: sqlite3.Connection | None,
                       names: Iterable[str]) -> dict[str, Coords]
    """Case-insensitive; market `system` table first, then the newest StarPos in journal events."""
```

Reasons, in order: `"Carrier position unknown"`, `"No coordinates for <system>"`, `"No CarrierStats yet: open carrier management once"` (distance still shown, tritium missing). Same system as the carrier: distance 0, no tritium, no warnings. `fuel.moved_since` is shown by the page, not a warning here.

### B. Server (`edcr/control_room/server/app.py`, `edcr/hub/protocol.py`, `tests/test_control_room_server*.py`)

- `GET /fleet-carrier` serves `web/fc-management.html` (same pattern as `/travel`). Add `fc-management.js` to the asset whitelist.
- `GET /api/fleet-carrier-targets?current=SYS&haul_from=SYS&haul_to=SYS` (any may be absent or empty) returns `{"carriers": [{"carrier_id": int, "targets": [asdict(JumpTarget), ...]}]}`, targets in the order current, haul_from, haul_to, skipping absent ones. Body sent to the hub: `{"targets": [{"label": ..., "system": ...}]}`.
- A peer asks the hub with new `REQUEST_CARRIER_TARGETS = "carrier_targets"`; the hub answers from its journal events and market database via `read_carrier_positions` and `read_system_coords`. A missing market database is fine (journal StarPos only). Errors follow `answer_fleet_carriers` (503 with `detail`).
- `/api/fleet-carriers` gains the `fuel` field automatically through `asdict`; the travel card ignores it.

### C. Page (`web/fc-management.html`, `web/fc-management.js`, `web/nav.js`)

- Nav entry "Carrier" after Travel, `href: "/fleet-carrier"`.
- Gets `ship.system` and `selected_trade_route` from the hydrate websocket the way `web/travel.js` does, polls `/api/fleet-carriers` and `/api/fleet-carrier-targets` every 60 s and right after hydrate changes the current system or route.
- Cards, one carrier each (normally one):
  - Position: name, callsign, system, body, "located N min ago", copy system.
  - Jump status: Idle; or "Jumping to X (body) in mm:ss" ticking each second; after `departs_at` passes, "Should have arrived at X; no journal has seen it yet".
  - Fuel and range: depot tritium, current/max range, used space, "read N min ago", plus "Carrier has jumped since; numbers are stale" when `moved_since`. No CarrierStats: the reason text.
  - Targets: one row each for Current system, Haul from, Haul to: system, copy button, distance, tritium estimate, warnings in a warning style, reason in place of missing numbers. No route selected: a row saying "No haul route selected on this node". Not hidden.
- No carriers: say so and that `CarrierStats` or `CarrierBuy` is needed.

### D. Probe (`tools/probe_gui_focus.py`, `tests/test_probe_gui_focus.py`, `docs/research/fc-carrier-management-menus.md`)

- Read-only: polls Status.json (path from the runtime config, like `tools/watch_journal.py`) and tails the journal. Prints and appends to `artifacts/gui-focus-probe.log` one stamped line per GuiFocus change and per journal event name (with `CarrierJumpRequest` / `CarrierJumpCancelled` / `CarrierStats` bodies). A line typed in the terminal is stamped in as a `note`, so the user can record "pressed UI_Down x2, now on Navigation". Sends no keys.
- Logic (change detection, line format) is a pure function with tests; the loop takes injected `read_status`, `read_new_events`, `read_note`, `now`, `sleep` callables.
- Live step, after D lands, run by the user: walk (1) docked: Station Services, Carrier Management, Navigation, set a destination in the carrier galaxy map, then cancel the jump; (2) remote: cockpit right panel, Carrier tab, the same path. The probe's results go into the research doc: GuiFocus per screen, menu order and key counts, which events confirm each step. That doc is the input to the automation mission.

## Parts

A, C and D are independent. B depends only on A's signatures above, so it can start at the same time against them. Tests: `uv run python3 -m unittest discover -s tests`, inside the per-test runtime budget.

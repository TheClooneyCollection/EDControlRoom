# Routes laden range default

- `/routes` now shares `/haul` and recommendations' `with_ship_laden_range` default; the range remains derived by `loadout_laden_jump_range`, with no new formula.
- Explicit range wins. When no usable laden range has been reported, search keeps the configured fallback. Successful responses identify the source as laden, configured, or entered; the page shows the resolved value and ship beside the input without turning the default into an override.
- Hub searches use the selected peer's published ship state, without requesting work from the peer. Standalone and peer-hosted pages use their own ship, with the hub still executing peer searches.
- HTTP and DOM flows cover ship defaults, manual overrides, blank fallback, hub-owned peer searches, and source labels.
- Full suite: 1466 tests passed, one skipped, 1.244 s. Timing budget (1.0262 s) remains exceeded; unchanged main also exceeds its budget (1465 tests, 1.342 s). Timing report identifies existing Node process-based web flows as the largest costs; no unrelated performance refactor included.
- Live browser/game validation remains pending; incomplete legacy Loadout data follows the existing shared helper's configured fallback.

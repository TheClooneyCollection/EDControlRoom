# Haul Workflow

`haul` is the strongest end-to-end routine and the clearest example of what EDControlRoom is for. It handles the boring station-side loop so you can stay focused on the parts that still benefit from a human pilot.

## Contents

- [What Haul Does](#what-haul-does)
- [Stage Times](#stage-times)
- [The Simple Path](#the-simple-path)
- [Reusable Setup](#reusable-setup)
- [Saved Default](#saved-default)
- [Home Routing](#home-routing)
- [Resume Semantics](#resume-semantics)
- [Multi-Leg Haul](#multi-leg-haul)
- [Interrupt Behavior](#interrupt-behavior)
- [Track Only](#track-only)
- [Haul History](#haul-history)
- [Related](#related)

## What Haul Does

`haul` can be started from anywhere in the loop — whether you're docked, in supercruise near a station, mid-transit between systems, or just launched. It reads the journal, `Cargo.json`, and `Market.json` to figure out which phase you're in and picks up from there. Start it from the web haul page.

The phases in a full station-side cycle are:

- request docking
- work through station services
- buy or sell cargo
- refuel and repair
- set the route for the next leg
- leave the station
- clear mass lock and prime the FSD

`haul` decides which phase is next from your live state and jumps in there — you do not have to start at "request docking."

There is no auto-align. When the ship is clear and the drive is primed, TTS calls the commander by title or name and says the ship is ready to jump. That is your cue to take over alignment and the next jump.

This makes it directly useful for high-volume A-to-B cargo work such as community goal loops, where the repetitive trading cycle is the part worth automating.

## Stage Times

The five **Active haul routine** cards on `/haul` show **Min / Curr / Avg** for Buy, Undock, Depart, Transit and Sell:

- **Curr** is time spent in that stage on this leg. The active stage updates with server status refreshes; completed stages keep their measured time and pending stages show `—`.
- **Min** and **Avg** use completed stages in the current session, separately for each direction. Hover over the timings to see the sample count. No sample means `—`.
- Pause and stopped time are excluded. Restarting the same suspended haul continues its frozen stage; a stage whose completion was not observed is not included in Min/Avg.
- `new_session` clears the samples. Changing route or ship starts fresh stage statistics. Saved session samples survive a server restart, but an interrupted stage after restart is not treated as a complete sample.

Assisted and Track only share flight boundaries observed from the live journal:

- **Undock** (assisted): the routine starts undocking → `Undocked` (leaving the pad).
- **Depart**: `Undocked` → the first `StartJump`, whether hyperspace or supercruise.
- **Transit**: that first `StartJump` → `Docked` at a route station. Later jumps stay in Transit.

Track only cannot observe the launch request, so Undock stays `—`; its Buy/Sell boundaries use market events. Timers use the pause-aware session clock when events are processed, not a historical journal backfill. Old samples from before these event boundaries are reset when starting the haul. Older peers without timings show `—`. On a hub viewing a peer, the peer supplies the timings; update both hub and peer.

## The Simple Path

Select a route on `/haul` and click **Start route**. You can also paste a route into **Import pasted** before starting it. See [getting-started.md](getting-started.md#web-haul-search).

## Reusable Setup

Keep a copied route and import it on the web haul page when needed. The former interactive `haul` prompt and `haul load` command are not available in the web command bar.

## Saved Default

Control Room keeps the selected route and saved haul state across restarts. Review the route on `/haul` and start it there; the TUI replay browser is no longer available.

## Home Routing

Use the web route destination action or `/travel` to plot a route. The former `home` and `dest` command prompts are no longer available in the web command bar.

## Resume Semantics

Haul is state-aware. If you cancel or crash mid-run and start it again, it re-derives the current stop and phase from the journal, `Cargo.json`, `Market.json`, and its sidecar state. You do not need to start from a clean station.

## Multi-Leg Haul

For a finite multi-hop route rather than a two-station loop:

```
multi_leg_haul <route.json>
multi_leg_haul <spansh-url>
mult ...                        # short alias
```

The route can come from the normalized JSON schema at `docs/schemas/multi_leg_haul.schema.json` (see `docs/examples/multi_leg_haul.example.json`) or directly from a Spansh trade-result URL / payload. Resume is state-based; rerun and EDControlRoom figures out where you are.

## Interrupt Behavior

- **Stop after run**: finish the current run, stop at station 1 after the return sale, before the next buy.
- **Stop now**: cancel immediately.
- `Ctrl-C` in the server terminal shuts down Control Room.

## Track Only

To keep the stats without the routine, pick a route and click **Track only** on the web haul page. You fly, dock and trade by hand; Control Room reads the journal and sends no keys. It counts the session profit, cargo moved and run times, shows the five stages as you go (a buy, an undock, a jump, docking and a sale), and writes each run to the history like a routine run, tagged `"mode": "tracked"` (routine runs are `"assisted"`). The two kinds share one history. **Stop stats** or `stop` ends tracking. It is refused while a routine runs, and it does not survive a Control Room restart: click **Track only** again.

### Checking Track Only Beside a Routine

Track only reads the journal and sends no keys, so a second Control Room can track the same route while your usual one runs it. Give the second one its own files (relative paths resolve from the launch directory) in a copy of your config, say `config.track.toml`:

```toml
[control_room]
state_file = ".track_state.json"
haul_runs_file = ".track_haul_runs.jsonl"
recent_markets_file = ".track_recent_markets.json"

[eddn]
enabled = false
database_file = ".track_eddn_markets.sqlite3"

[hub]
role = "standalone"  # otherwise it joins or announces a hub
```

```bash
uv run python3 control_room.py local --config config.track.toml --port 8766 --no-tts
```

Copy the route from the main `/haul` page (**Copy selected**), paste it into **Import pasted** on port 8766 and click **Track only**, then start the route on the main page. Use only Track only and Stop stats on 8766. After a few runs both pages should agree on runs, profit, cargo and run times; the tracked stages may lag the routine by a step, since they wait for the journal event. Without the game, `test_haul_track_replays_a_real_hand_flown_journal` replays a recorded journal through Track only.

## Haul History

Every finished run, completed or aborted, is written to `control_room.haul_runs_file` with its ship. The **History** panel on the web haul page sums it for a window (Today, 48h, Week, Month, All), and `stats [window]` does the same in the command bar.

With a hub (`[hub] role`), the hub's History panel shows every machine's runs: its own and every peer's. Pick a node and a ship in the two selects next to the window buttons (all nodes and all ships by default; they only show when there is more than one to pick). A peer still writes its own file and sends each finished run up to the hub, which keeps it in `[hub] runs_file`; runs made while the hub is away wait on the peer and go up when it returns. A peer's own History panel shows the hub's view and says the hub is unreachable while it is away. The `stats` command still reads only the machine's own file.

## Undock Retries

Undock keeps its normal menu walk and waits for the journal `Undocked` event for
`controls.undock.timeout_seconds` (default 30 seconds). Only if this wait times out
does it retry. `controls.undock.launch_retry_attempts` sets additional attempts
(default `3`, so at most four Launch presses; `0` disables retries). It must be a
non-negative integer and applies to standalone undock, haul and travel.

Before a retry, the routine uses the existing paced Back sequence to restore the
docked menu. It stops if docked and GuiFocus 0 cannot be confirmed. Each retry then
sends five separate Up presses to clamp to the top, two Down presses and Select,
checking docked and GuiFocus 0 before every key. Navigation presses are separated
by `controls.sequence.step_delay_seconds`. The two-Down count follows the operator's
recollection that Station Services is one row below the top and Launch is the next
row. The normal first walk remains one Down from Station Services.

Each retry repeats the same full Undocked wait. Exhaustion returns the existing
`wait_for_undocked` failure with the attempt count. At defaults the four waits can
total 120 seconds, plus menu navigation and status-read recovery; the subsequent
station-clear wait keeps its separate timeout and existing journal signals.

## Related

- [commands-reference.md](commands-reference.md) for every command.
- [../operators/control-room.md](../operators/control-room.md) for the operator-reference view.
- [../operators/market-timing.md](../operators/market-timing.md) if you need to tune the market buy-hold or sell-max timings.

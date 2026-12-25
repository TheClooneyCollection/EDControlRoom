# Getting Started

This is the recommended way to run EDControlRoom day to day: one process serves the runtime and speaks TTS callouts, and you drive it from your browser.

## Contents

- [Before You Start](#before-you-start)
- [Start Control Room in LAN Mode](#start-control-room-in-lan-mode)
- [Open the Web Frontend](#open-the-web-frontend)
- [TTS callouts](#tts-callouts)
- [The Five-Second Safety Delay](#the-five-second-safety-delay)
- [First Haul](#first-haul)
- [Stopping](#stopping)
- [Where To Go Next](#where-to-go-next)

## Before You Start

- Finished [install.md](install.md).
- Elite Dangerous is running.

## Start Control Room in LAN Mode

The web page replaces the TUI. For this machine only, run `uv run python3 control_room.py` (equivalent to `local`); it prints `http://127.0.0.1:8765`. No mode opens a browser automatically.

From the repo root:

```sh
uv run python3 control_room.py lan
```

`lan` starts a headless server. Uvicorn logs the bound URL as it starts, something like:

```
Uvicorn running on http://192.168.1.50:8765
```

That address is the web frontend.

**Token.** With no `--token`, both the server and the built-in web page default to `edcr`, so the browser connects without you typing anything. Pass `--token <your-token>` on both ends if you want a different one.

## Open the Web Frontend

On any device on the same LAN, open the URL from the startup log in a browser (or `http://localhost:8765` from the same machine). This is the main operator surface.

> **Recommended:** open the web frontend on a **secondary device** (second laptop, tablet, phone) rather than the machine running Elite. EDControlRoom drives Elite by sending key input to the game window, so **Elite must be the foreground application** while a routine runs. Alt-tabbing to a browser on the same machine steals focus and breaks the routine. A tablet or second monitor / device sidesteps that entirely.

![Web quick stats](../assets/quick-stats.png)

Top of the page is the two-way haul dashboard: home / current system, destination, cargo, session profit, and the five stages of the active haul routine (Buy, Undock, Depart, Transit, Sell). Header controls let you pause / resume / stop the routine and toggle the pre-command safety delay (**Instant off**).

### The first time you send keys to Elite

You can browse markets, search routes and use **Track only** without key bindings or a confirmation dialog.

The first time you start an assisted haul, start Travel or Wayfinder, set a destination, run a Spansh route or send keys from Controls, a dialog shows the [Terms of Use warning](../../README.md#assisted-haul-loop). Read it and acknowledge it only if you accept the risk. The machine that sends the keys remembers your choice across restarts. If you use a hub, each node needs its own acknowledgement. Control Room asks again when the warning changes.

After acknowledgement, Control Room checks the bindings each time you start an action that sends keys. If any required keys are missing, the action won’t start. Follow the [bindings guide](bindings-setup.md) to fix the listed actions and try again.

### Find a haul route

On **Two-way haul** (`/haul`), choose an origin and set your cargo capacity and distance limits. Click **Search routes** to find round trips in the local EDDN market database. A peer uses the hub's database. **Profit / hr** uses the same [trip time model](trade-routes.md) as Routes and Best deal for the selected ship.

Use **Surface stations** to include planetary ports in your results. The docking computer handles planetary ports. If you cannot glide close enough after the drop, enable **Manual landing** for that station in the paste box.

Select a result and choose **Set destination** or **Start route**. Use **Track only** to fly and trade by hand while EDCR records your progress.

### Spansh Route Fetch and Comparison

The `/travel` page (sidebar **Ship → Travel**, or **More** on phones) fetches a Spansh route between two systems in its Route Comparison panel and lays it out beside the in-game route. The Active route panel above it tracks jumps, LY and boosts remaining while the route runs.

![Spansh route fetch and comparison](../assets/spansh-routes.png)

From, jump range, and supercharge mode auto-fill from live ship state (current system + Loadout event). Set To, adjust efficiency and any other fields, and optionally a final station. **Fetch Spansh**, **Compare**, or **All in one** to run the full flow, then **Switch to Spansh** to start the Spansh route runner — it flies the route waypoint by waypoint and auto-sets the galaxy map for the next waypoint every time you arrive.

## TTS callouts

`lan` speaks the "commander, ship ready to jump" callouts on the machine it runs on. Pass `--no-tts` to keep the server silent.

The haul page can also speak in the browser, for example on an iPhone. Open **Speak announcements on this device** at the bottom of the Active haul routine panel and turn it on. It is per device; leave it off where the server already speaks callouts. iOS needs one tap on the page after each load, and speech stops when the screen locks.

The server uses the platform voice (`say`, `spd-say`/`espeak-ng`, or Windows speech) until you set up [Piper](https://github.com/OHF-Voice/piper1-gpl), a natural-sounding local voice. One command installs it on macOS, Linux (including Steam Deck) and Windows:

```sh
uv run python3 tools/setup_piper.py            # Cori, British English, high quality (default)
uv run python3 tools/setup_piper.py --voice jenny   # Jenny (Dioco), British English, medium quality
```

It installs `piper-tts` with `uv tool` (in its own environment, separate from EDControlRoom), downloads the voice into your user data folder and checks it, writes `[tts.piper]` into `config.toml`, and speaks a test line. Rerun it with the other `--voice` to switch voices. Then restart Control Room. Cori is trained on public-domain LibriVox recordings; the Jenny voice is from the [Jenny (Dioco)](https://github.com/dioco-group/jenny-tts-dataset) dataset.

Typical setup: the game machine runs `control_room.py lan` and speaks callouts, and an iPad or another window drives the browser UI. The browser also shows the activity log.

With more than one machine that plays, make one the hub and the others peers so one set of pages shows and drives all of them: [hub.md](hub.md).

## The Five-Second Safety Delay

Ship-affecting commands wait **5 seconds** before pressing any keys, so you have time to click back into Elite. Do that as soon as you fire a command from the browser.

If you are already remote and do not need the pause, toggle **Instant mode** on the web Controls page.

## First Haul

1. In Elite, dock at a station you want to buy from.
2. In the browser, select a route on `/haul` and click **Start route**.
3. Switch to Elite. The routine handles docking, station services, buy, undock, depart, transit, and sell.
4. When the ship is clear and the drive is primed for the next jump, TTS calls out that the ship is ready. Take over for alignment and jump.

For the full workflow, reusable routes, and multi-leg routes, see [haul-workflow.md](haul-workflow.md).

## Stopping

- Use **Stop after run** on the web haul page to finish at station 1 after the return sale, or **Stop now** to cancel immediately.
- Press `Ctrl-C` in the server terminal to shut down Control Room. Closing the browser leaves the server running.

## Where To Go Next

- [haul-workflow.md](haul-workflow.md): the full haul story.
- [commands-reference.md](commands-reference.md): every Control Room command.
- [troubleshooting.md](troubleshooting.md): when input, journal, or bindings misbehave.
- [../operators/control-room-remote.md](../operators/control-room-remote.md): multi-client / observer semantics if more than one person connects at once.

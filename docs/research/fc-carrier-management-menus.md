# Fleet carrier management menu probe

Status: recorder implemented; remote path walked once (journal events only); GuiFocus values and key counts TODO; docked path not yet walked. No GuiFocus value or menu order is assumed here.

The probe reads local files (`Status.json` and the journal directory), so it must run on the machine that runs the game. A run on the wrong machine records only notes. The first remote run was on the hub Mac while the game ran on a peer, so it has no GuiFocus or event records; the events below come from the hub's `journal_event` store.

## Run

From the repository root, with the game's journal directory resolved by your local runtime configuration:

```sh
uv run python3 tools/probe_gui_focus.py
# Optional explicit local config:
uv run python3 tools/probe_gui_focus.py --config /path/to/config.toml
```

The probe reads `Status.json` and new journal entries only. It sends no keys and does not construct an input controller. It prints and appends UTF-8 JSON lines to `artifacts/gui-focus-probe.log`. Existing journal history is skipped at startup; new journal files are read from the start. Each record has a UTC observation timestamp and a `kind`: `GuiFocus` (initial value and changes), `event` (every event name), or `note`. `CarrierStats`, `CarrierJumpRequest` and `CarrierJumpCancelled` include the full event body and its original game timestamp. Other events retain their names only.

Type a note in the terminal and press Enter, for example `docked: pressed UI_Down x2, now on Navigation`. Recording continues while no note is entered. Ctrl-C stops and closes the log. Missing or partially written status snapshots are retried; incomplete journal lines wait for completion. Polling is every 0.2 seconds, so pause at each screen; a screen visited between polls may be missed. Notes are stamped when consumed, not at the time of the preceding game action.

## Manual walk

1. Start docked on your fleet carrier. Record a note identifying the carrier, starting screen and selected menu item.
2. Manually open Station Services, then Carrier Management, then Navigation. At each step note the visible screen, menu order, selected item and exact key counts from that starting selection. Station Services is beside Launch: check the screen before selecting.
3. Open the carrier galaxy map and set a destination. Note the target and confirmation screen; capture whether `CarrierJumpRequest` appears.
4. Cancel the scheduled jump manually and capture whether `CarrierJumpCancelled` appears. Note any intermediate confirmation dialogs.
5. Repeat from the remote cockpit right panel, Carrier tab, through management, Navigation, destination selection and cancellation. Label this run `remote` in notes and record any access prerequisites.
6. Record unchanged GuiFocus values too by noting each screen explicitly; lack of a focus change does not prove which screen is open. Note where `CarrierStats` appears and any other event names accompanying transitions.

## Results to fill after the user's live run

| Entry path | Screen / transition | GuiFocus | Menu order / starting selection / key counts | Confirming events |
| --- | --- | --- | --- | --- |
| Docked | Station Services | TODO | TODO | TODO |
| Docked | Carrier Management | TODO | TODO | TODO |
| Docked | Navigation | TODO | TODO | TODO |
| Docked | Carrier galaxy map / destination confirmation | TODO | TODO | TODO |
| Docked | Cancel jump / confirmation | TODO | TODO | TODO |
| Remote | Right panel (opens on Home, then Squadrons by default) | TODO | TODO | none; no event at open |
| Remote | Carrier Management, Summary (default) | TODO | TODO | `Music FleetCarrier_Managment`, then `CarrierStats` about 3 s later |
| Remote | Navigation, then galaxy map | TODO | TODO | `Music Starport` then `Music GalaxyMap` about 1 s apart |
| Remote | Set destination (confirm) | TODO | TODO | `CarrierJumpRequest` (target, `DepartureTime`), `Music Starport`, `Music FleetCarrier_Managment`, `CarrierStats` 3 s later |
| Remote | Cancel jump | TODO | TODO | `Music Starport`, `Music GalaxyMap`, then `CarrierJumpCancelled`, `Music Starport`, `Music FleetCarrier_Managment`, `CarrierStats` 3 s later |

Remote run, 2026-11-29 (UTC, game journal times; the probe notes are stamped when typed): note 4 "opened on Summary" 21:16:28 follows `CarrierStats` 21:16:20; note 5 "nav" 21:16:36 sits before `GalaxyMap` 21:16:44; note 6 "set new jump target" 21:17:10 lags `CarrierJumpRequest` 21:17:04 by 6 s; note 7 "cancelled jump" 21:17:32 lags `CarrierJumpCancelled` 21:17:26 by 6 s. Notes lag the action by a few seconds, so use event times, not note times. Music tracks work as screen proxies: `FleetCarrier_Managment` = carrier management open, `GalaxyMap` = galaxy map open, `Starport` = back on the base screen. `CarrierStats` fires on opening the screen and again after each request or cancel. The first two notes (right panel, moving onto Carrier Management) have no events. Game/platform: Elite Dangerous on the Windows peer, docked at a station, carrier managed remotely; access prerequisites TODO. Game/platform and access prerequisites: TODO. Reliable screen guards, ambiguous focus values, dropped presses and remaining unknowns: TODO. This evidence is input to a later automation mission; this probe does not automate menu navigation.

# Fleet carrier management menu probe

Status: recorder implemented; live observations TODO. No GuiFocus value or menu order is assumed here.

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
| Remote | Right panel / Carrier tab | TODO | TODO | TODO |
| Remote | Carrier Management / Navigation | TODO | TODO | TODO |
| Remote | Carrier galaxy map / destination confirmation | TODO | TODO | TODO |
| Remote | Cancel jump / confirmation | TODO | TODO | TODO |

Log timestamps/excerpts: TODO. Game/platform and access prerequisites: TODO. Reliable screen guards, ambiguous focus values, dropped presses and remaining unknowns: TODO. This evidence is input to a later automation mission; this probe does not automate menu navigation.

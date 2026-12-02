# Control Room Command Reference

Commands and controls available in the web frontend. For the haul flow specifically, see [haul-workflow.md](haul-workflow.md).

## Contents

- [Movement and Routing](#movement-and-routing)
- [Cargo](#cargo)
- [Haul](#haul)
- [Market](#market)
- [Session](#session)
- [Panels](#panels)
- [Files EDControlRoom Writes](#files-edcontrolroom-writes)

## Movement and Routing

Use the `/controls` buttons or command bar for `dock`, `undock`, `jump`, `boost` and `escape`. Use **Set destination** on a selected route or the `/travel` page for routing.

## Cargo

- `buy <item> [N|max]`
- `sell`
- `sell <item> [N|max]`

`sell` with no explicit item falls back to `Cargo.json` if the in-memory cargo manifest is empty.

## Haul

Select or import a route on `/haul`, then use **Start route** or **Track only**. Use the multi-leg haul page for a finite route, or `multi_leg_haul <route.json | spansh-url>` (alias `mult`). The old interactive `haul` command is unavailable in the web command bar.

`stats [today|48h|week|month|all|since YYYY-MM-DD]` summarises saved haul runs. From a shell: `uv run python3 tools/haul_stats.py [window] [--json]`.

## Market

Use `/markets` for visited markets, commodity tables and Best deal. Terminal market filter and lock commands are no longer available.

## Session

- `pause` / `resume` — pause a two-way haul at the next station or resume it.
- `instant`, `instant on`, `instant off` — toggle the pre-command safety delay.
- `reload_config` / `reload_keymap` — reload configuration or bindings.
- `new_session` — reset session statistics.
- `stop` — end session statistics or Track only.

Use **Stop after run** or **Stop now** on the web page for routine stops. Press `Ctrl-C` in the server terminal to shut down. Closing a browser does not stop the server. TUI prompts, `replay` / `history` browsing commands, and keyboard shortcuts are no longer available. `home set <system>` remains available through the command API and the Controls page.

## Panels

Ship status, activity logs, haul statistics, markets and travel are available from the web navigation; see [getting-started.md](getting-started.md).

## Files EDControlRoom Writes

- `.control_room_state.json` — cross-session command history and one saved default haul profile.
- `artifacts/control-room.log` — mirror of consumed journal events.

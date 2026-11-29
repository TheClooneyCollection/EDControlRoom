# Docs Index

## Start Here (Users)

- [user/install.md](user/install.md): install Python, `uv`, platform prerequisites.
- [user/bindings-setup.md](user/bindings-setup.md): Elite bindings required before first run.
- [user/getting-started.md](user/getting-started.md): recommended TUI + web LAN setup.
- [user/haul-workflow.md](user/haul-workflow.md): end-to-end haul walkthrough plus `haul.toml`.
- [user/commands-reference.md](user/commands-reference.md): every Control Room command.
- [user/troubleshooting.md](user/troubleshooting.md): input, journal, and bindings checks.

## Operator Reference

- [operators/market-snapshot-vps.md](operators/market-snapshot-vps.md): publish EDDN-only snapshots to an S3-compatible bucket and run the VPS timer.
- [operators/control-room.md](operators/control-room.md): run modes, panels, and haul behavior specifics.
- [operators/control-room-remote.md](operators/control-room-remote.md): multi-client / observer semantics.
- [operators/bindings-files.md](operators/bindings-files.md): `.binds` backup, restore, and shipped preset apply.
- [operators/input-timing.md](operators/input-timing.md): human-style delay, hold, and typing randomization.
- [operators/market-timing.md](operators/market-timing.md): market buy-hold and sell-max tuning.
- [operators/fleet-carrier-location.md](operators/fleet-carrier-location.md): where our fleet carrier is (Travel card, journal store query) and how friends can find it.
- [operators/manual-journal-routine-testing.md](operators/manual-journal-routine-testing.md): low-level manual validation outside Control Room.

## Diagnostics

- [diagnostics/cli-reference.md](diagnostics/cli-reference.md)
- [diagnostics/bindings-reference.md](diagnostics/bindings-reference.md)

## Maintainer Handoff

- [status/README.md](status/README.md): maintained status entrypoint and area map.
- [status/](status/): split current-state handoff files by durable area.
- [iteration-logs/](iteration-logs/): maintained per-session notes.
- [iteration-archive.md](iteration-archive.md): generated archive, refreshed alongside iteration-log changes.
- [status-archive.md](status-archive.md): legacy archived validation and pre-migration handoff notes.

## Deep Reference

- [plans/](plans/): implementation plans.
- [research/](research/): deeper research and behavior-reference material.
- [design/](design/): design notes.
- [devlog/](devlog/): older session-style notes.
- [project-timeline.md](project-timeline.md): project stages, releases and representative commits from first commit to now.

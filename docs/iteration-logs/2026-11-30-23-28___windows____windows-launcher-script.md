# Iteration Log

- Area: `windows`
- Title: `windows-launcher-script`
- Started: `2026-11-30 23:28`

## Summary

- Added a Windows pull-and-restart launcher; it has not been run on Windows yet.

## Changes

- `tools/windows/edcr.ps1` resolves its own repo, accepts the Control Room modes, cleans up only processes identified by that checkout's absolute script paths, pulls fast-forward only, syncs on a pulled lockfile change, and offers R/Q controls in a separate launcher console.
- Relative launcher invocations reopen using the absolute script path so later launches can identify them. Control Room also receives an absolute path. Manually launched relative commands cannot be identified safely.
- Windows install instructions cover execution policy, shortcut setup, keys and the live-validation gap; runtime status retains its 20-line limit.
- Two cheap packaging tests check the documented launcher and parity with argparse modes.
- Full suite: 1468 tests in 1.271s, OK (1 skipped). Sandbox socket restrictions required an unrestricted rerun. Runtime exceeds the 1.0276s budget; timing report identifies existing web/HTTP tests as hotspots, outside this launcher slice.

## Follow-ups

- Live-validate on Windows: paths with spaces, older same-repo windows, another checkout left running, R/Q cleanup, pull/sync failures and lockfile updates. No PowerShell runtime was available locally.

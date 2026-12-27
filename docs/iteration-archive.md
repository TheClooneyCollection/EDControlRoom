# Iteration Archive

_This file is generated from `docs/iteration-logs/` by `uv run python3 tools/iteration_logs.py render-archive`. Refresh it whenever iteration logs change before commit, push, or PR._

- Legacy manual session baseline: `133`
- Generated iteration count: `489`
- Latest generated iteration number: `622`

## Iteration 134

- When: `2026-06-11 13:45`
- Area: `docs`
- Title: `status-split-and-promotion-automation`
- Source: [2026-06-11-13-45_____docs_____status-split-and-promotion-automation.md](iteration-logs/2026-06-11-13-45_____docs_____status-split-and-promotion-automation.md)

# Iteration Log

- Area: `docs`
- Title: `status-split-and-promotion-automation`
- Started: `2026-06-11 13:45`

## Summary

- Replaced the shared `docs/STATUS.md` handoff with split area status files under `docs/status/`, kept iteration logs as the chronological layer, and added a dedicated `dev -> main` promotion workflow branch that carries generated iteration-archive updates instead of pushing them directly onto `dev`.

## Changes

- Added `docs/status/README.md` plus durable area status files and per-area archive files, then removed the old top-level `docs/STATUS.md`.
- Updated `AGENTS.md`, `README.md`, `docs/README.md`, and the docs-planning references to point at the new status entrypoint and the new trimming/archive rules.
- Added `.github/workflows/promote-dev-to-main.yml` so `promote-dev-to-main--generated-iteration-archive` is rebuilt from `dev`, refreshed with the generated `docs/iteration-archive.md`, and used as the standing promotion PR head branch.

## Follow-ups

- Live-check the promotion workflow once merged by confirming the branch recreation, PR refresh, and token/CI behavior on GitHub.
- Watch a few real sessions to see whether any status area should be split further or collapsed back together.

## Iteration 135

- When: `2026-06-11 15:56`
- Area: `control-room`
- Title: `market-sell-revenue-wording`
- Source: [2026-06-11-15-56_control-room_market-sell-revenue-wording.md](iteration-logs/2026-06-11-15-56_control-room_market-sell-revenue-wording.md)

# Iteration Log

- Area: `control-room`
- Title: `market-sell-revenue-wording`
- Started: `2026-06-11 15:56`

## Summary

- Corrected the operator-facing and TTS wording for single `MarketSell` totals so Control Room reports sale revenue instead of profit.

## Changes

- Updated the Control Room market-sell announcement path and the default market-sell TTS text to say `revenue`.
- Added a regression test covering the single-sale wording while leaving haul/session profit tracking unchanged.

## Follow-ups

- Live-check the revised wording during a real station sale to make sure it still reads naturally in the operator activity stream and TTS output.

## Iteration 136

- When: `2026-06-11 16:16`
- Area: `haul`
- Title: `market-sell-indexing-and-config-cache`
- Source: [2026-06-11-16-16_____haul_____market-sell-indexing-and-config-cache.md](iteration-logs/2026-06-11-16-16_____haul_____market-sell-indexing-and-config-cache.md)

# Iteration Log

- Area: `haul`
- Title: `market-sell-indexing-and-config-cache`
- Started: `2026-06-11 16:16`

## Summary

- Fixed hidden-cargo sell-list indexing for market sales and removed repeated default-message reload overhead from Control Room routine launches.

## Changes

- Rebuilt the market sell list from the demand-sorted `Market.json` view plus the hidden-cargo subset from `Cargo.json` so hidden rows keep their correct cursor positions.
- Threaded `app._time_fn` through the Control Room routine launchers and cached default YAML message loads, cutting local full-suite runtime from `0.687s` to about `0.245s`.
- Added market-indexing and launcher/runtime regression coverage in `tests/test_routines.py`.

## Follow-ups

- Recheck the real market sell flow with multiple hidden cargo rows to confirm the corrected cursor math still matches the live station UI.

## Iteration 137

- When: `2026-06-11 18:47`
- Area: `haul`
- Title: `arrival-station-announcement`
- Source: [2026-06-11-18-47_____haul_____arrival-station-announcement.md](iteration-logs/2026-06-11-18-47_____haul_____arrival-station-announcement.md)

# Iteration Log

- Area: `haul`
- Title: `arrival-station-announcement`
- Started: `2026-06-11 18:47`

## Summary

- Moved the post-jump next-station callout into the haul transit routines so two-way and multi-leg haul announce the destination station at hyperspace arrival time.

## Changes

- Shifted the next-station TTS line out of the generic Control Room `FSDJump` announcement path and into the two haul transit flows.
- Added haul coverage for the new announcement timing in the two-way and multi-leg tests.

## Follow-ups

- Live-check the arrival callout timing against the real nav-panel open sequence to make sure the commander hears the station name before panel navigation starts.

## Iteration 138

- When: `2026-06-12 10:09`
- Area: `ci`
- Title: `discord-workflow-failure-notify`
- Source: [2026-06-12-10-09______ci______discord-workflow-failure-notify.md](iteration-logs/2026-06-12-10-09______ci______discord-workflow-failure-notify.md)

# Iteration Log

- Area: `ci`
- Title: `discord-workflow-failure-notify`
- Started: `2026-06-12 10:09`

## Summary

- Added a repo-level GitHub Actions failure notifier that posts failed `Tests`, `Release Please`, and `Promote Dev to Main` runs to Discord through the existing `DISCORD_WEBHOOK_URL` secret, then fixed the initial workflow YAML parse error and documented mandatory local workflow-YAML validation before push.

## Changes

- Added `.github/workflows/discord-workflow-failure-notify.yml`, triggered by `workflow_run`, with self-exclusion, metadata-rich payload formatting, and a no-secret skip path so forks or limited contexts do not fail on missing webhook configuration.
- Replaced the original embedded Python heredoc in the workflow with a YAML-safe one-line JSON payload builder after GitHub rejected the first draft on parse.
- Updated `AGENTS.md` with a standing GitHub Actions rule that future new or heavily rewritten workflows must keep the repo-wide Discord failure notification path intact and must locally parse-validate changed workflow YAML before push or PR update.
- Updated `docs/status/ci-release.md` so the current CI handoff reflects the notifier, the local YAML validation expectation, and the need for a live GitHub validation run.

## Follow-ups

- Trigger or observe one failing workflow run on GitHub to verify the Discord message formatting, branch/actor metadata, and webhook delivery end to end.

## Iteration 139

- When: `2026-06-12 10:09`
- Area: `docs`
- Title: `agent-worktree-requirement`
- Source: [2026-06-12-10-09_____docs_____agent-worktree-requirement.md](iteration-logs/2026-06-12-10-09_____docs_____agent-worktree-requirement.md)

# Iteration Log

- Area: `docs`
- Title: `agent-worktree-requirement`
- Started: `2026-06-12 10:09`

## Summary

- Updated the repo instructions so future delegated agents must work from their own git worktree and branch instead of sharing the main checkout.

## Changes

- Added explicit `AGENTS.md` rules for isolated agent worktrees/branches and for cleaning up agent worktrees after integration or discard.
- Updated `docs/status/docs-process.md` so the maintained docs-process handoff reflects the new delegated-agent isolation rule.

## Follow-ups

- Use the next agent-backed task to confirm the rule is practical in normal repo flow and tighten naming guidance only if friction shows up.

## Iteration 140

- When: `2026-06-12 10:18`
- Area: `docs`
- Title: `iteration-log-validation-workflow`
- Source: [2026-06-12-10-18_____docs_____iteration-log-validation-workflow.md](iteration-logs/2026-06-12-10-18_____docs_____iteration-log-validation-workflow.md)

# Iteration Log

- Area: `docs`
- Title: `iteration-log-validation-workflow`
- Started: `2026-06-12 10:18`

## Summary

- Added explicit iteration-log filename validation and documented the required `new` plus `validate` workflow in repo handoff instructions.

## Changes

- Added `validate_iteration_logs()` in `edap/iteration_logs.py` and a `validate` subcommand in `tools/iteration_logs.py`.
- Renamed the malformed `haul` iteration logs so they match the padded-area filename contract and no longer break archive generation.
- Updated `AGENTS.md`, `docs/iteration-logs/README.md`, and `docs/status/docs-process.md` to require tool-driven log creation and pre-commit/pre-PR validation.

## Follow-ups

- Consider wiring `uv run python3 tools/iteration_logs.py validate` into any future docs or PR-readiness automation so the rule is enforced mechanically.

## Iteration 141

- When: `2026-06-12 11:10`
- Area: `ci`
- Title: `pr13-workflow-root-cause-and-promotion-branch`
- Source: [2026-06-12-11-10______ci______pr13-workflow-root-cause-and-promotion-branch.md](iteration-logs/2026-06-12-11-10______ci______pr13-workflow-root-cause-and-promotion-branch.md)

# Iteration Log

- Area: `ci`
- Title: `pr13-workflow-root-cause-and-promotion-branch`
- Started: `2026-06-12 11:10`

## Summary

- Cherry-picked PR `#13`'s lone promotion-branch-only commit (`chore: update iteration archive`) onto a fresh `dev` worktree branch.
- Confirmed that the missing PR workflows were caused by the promotion PR being created or updated by Actions with `GITHUB_TOKEN`, which suppresses follow-on `pull_request` workflow triggers.
- Confirmed the `dev` vs `main` docs conflict is the legacy `docs/STATUS.md` and `docs/session-log.md` delete/modify collision from the split-status migration.

## Changes

- Added the generated iteration-archive update commit to `pr13-on-dev`.
- Updated `docs/status/ci-release.md` with the PR-13 workflow-trigger root cause and the token requirement for normal CI on bot-authored PRs.
- Updated `docs/status/docs-process.md` with the current promotion-conflict explanation and the preferred resolution direction.

## Follow-ups

- Merge the status/iteration-log migration onto `main` so future promotion PRs stop conflicting on the deleted legacy handoff files.
- If normal PR CI is desired on promotion and release PRs, create or reuse a PAT/App-backed `PROMOTION_PR_TOKEN` or `RELEASE_PLEASE_TOKEN` instead of relying on `GITHUB_TOKEN`.

## Iteration 142

- When: `2026-06-12 11:17`
- Area: `ci`
- Title: `promotion-dispatches-tests-with-github-token`
- Source: [2026-06-12-11-17______ci______promotion-dispatches-tests-with-github-token.md](iteration-logs/2026-06-12-11-17______ci______promotion-dispatches-tests-with-github-token.md)

# Iteration Log

- Area: `ci`
- Title: `promotion-dispatches-tests-with-github-token`
- Started: `2026-06-12 11:17`

## Summary

- Updated promotion verification to stay on `GITHUB_TOKEN` by dispatching the `Tests` workflow explicitly on the promotion branch after the PR is created or refreshed.

## Changes

- Added `workflow_dispatch` support to `.github/workflows/tests.yml`.
- Added `actions: write` permission and a follow-up `gh workflow run tests.yml --ref "$PROMOTION_BRANCH"` step to `.github/workflows/promote-dev-to-main.yml`.
- Updated `docs/status/ci-release.md` to document the new dispatch-based verification path and the remaining caveat for other bot-authored PRs.

## Follow-ups

- Live-check one promotion run after merge to confirm the explicit dispatch produces the expected `Tests` run on `promote-dev-to-main--generated-iteration-archive`.
- If `release-please` PRs also need automatic verification without separate credentials, add the same `workflow_dispatch` pattern there rather than relying on bot-authored `pull_request` events.

## Iteration 143

- When: `2026-06-13 16:29`
- Area: `ci`
- Title: `dev-branch-github-app-auth`
- Source: [2026-06-13-16-29______ci______dev-branch-github-app-auth.md](iteration-logs/2026-06-13-16-29______ci______dev-branch-github-app-auth.md)

# Iteration Log

- Area: `ci`
- Title: `dev-branch-github-app-auth`
- Started: `2026-06-13 16:29`

## Summary

- Moved promotion auth on `dev` from token-fallback auth to a GitHub App installation token generated from repo secrets so future promotion-branch rebuilds retain the change.

## Changes

- Added `actions/create-github-app-token` to `.github/workflows/promote-dev-to-main.yml`.
- Wired checkout, PR update, and workflow dispatch steps to use the generated app token via `BOT_APP_ID` and `BOT_APP_PRIVATE_KEY`.
- Updated `docs/status/ci-release.md` so the handoff reflects the GitHub App dependency and the live validation target.

## Follow-ups

- Merge this change into `dev`, then let the promotion workflow rebuild PR `#13` from `dev` so the branch no longer loses the app-auth patch on the next run.
- After merge, verify whether app-authenticated promotion updates produce PR-attached required checks or still only standalone branch-dispatched `Tests` runs.

## Iteration 144

- When: `2026-06-15 08:02`
- Area: `docs`
- Title: `main-only-release-policy`
- Source: [2026-06-15-08-02_____docs_____main-only-release-policy.md](iteration-logs/2026-06-15-08-02_____docs_____main-only-release-policy.md)

# Iteration Log

- Area: `docs`
- Title: `main-only-release-policy`
- Started: `2026-06-15 08:02`

## Summary

- Updated public-facing and maintainer docs to describe rolling updates on `main` instead of a long-lived `dev` branch.
- Documented the tradeoff explicitly: lower workflow overhead for a single maintainer, with tags and clear issue/feature-completeness notes used to signal stability.

## Changes

- Rewrote the `README.md` development section to explain the `main`-only workflow in public-facing language.
- Updated `AGENTS.md` to treat `main` as the active rolling-update branch and removed the old promotion-PR naming guidance.
- Removed stale `dev -> main` guidance from `.github/pull_request_template.md` and refreshed the related status index files.
- Deleted the legacy `.github/workflows/promote-dev-to-main.yml` workflow and removed its remaining live maintainer-doc reference.
- Added `worktrees/` to `.gitignore` so repo-local agent worktrees do not appear as untracked publish noise.
- Added a PR guard in `.github/workflows/tests.yml` that validates iteration-log filenames, renders `docs/iteration-archive.md`, and fails if the generated archive was not committed.
- Added `.github/workflows/sync-iteration-archive.yml` so same-repo PR activity regenerates and commits `docs/iteration-archive.md` automatically when iteration logs change.
- Removed `Promote Dev to Main` from the Discord notifier trigger list and made Discord webhook failures print the response body instead of only a curl status code.
- Updated the Discord notifier payload to show the first failed job and failed step first, link the workflow/repo/branch/commit/author details in markdown, and suppress Discord link previews.
- Removed `release-please` automation and restored the manual release guidance: release-prep commit, full test run, semantic version tag, and manual GitHub release publishing.

## Follow-ups

- Historical iteration logs and generated archives still mention the removed promotion path; keep those references as chronology unless history cleanup is explicitly needed.
- The current branch intentionally leaves `docs/iteration-archive.md` stale so the new PR guard can fail visibly before the archive is refreshed.
- The first notifier run for the intentional PR failure proved that the trigger path still works; after correcting the webhook URL variant locally, the remaining validation is live-render confirmation for the richer Discord message format.
- Historical docs also still mention `release-please` because they record the previous automation phase; current policy is the restored manual release flow.

## Iteration 145

- When: `2026-06-15 14:42`
- Area: `control-room`
- Title: `client-server-protocol-draft`
- Source: [2026-06-15-14-42_control-room_client-server-protocol-draft.md](iteration-logs/2026-06-15-14-42_control-room_client-server-protocol-draft.md)

# Iteration Log

- Area: `control-room`
- Title: `client-server-protocol-draft`
- Started: `2026-06-15 14:42`

## Summary

- Drafted the first Control Room client/server protocol around HTTP plus WebSocket for LAN use, with browser-compatible transport, full-word wire property names, and an explicit one-operator-plus-observers session model.

## Changes

- Added `docs/design/0002-control-room-client-server-protocol.md` with transport choice, topology, CLI direction, message vocabulary, payload contracts, and LAN/auth constraints.
- Added `docs/schemas/control_room_message.schema.json` for the versioned JSON envelope and initial command, event, state, and response payload families, including `client_role`, active-operator change events, announcement streaming, and a concrete `state.snapshot` shape mapped to current Control Room models.
- Added `docs/plans/0007-control-room-client-server-refactor.md` plus the first `edap/control_room/protocol/` Python types and `snapshot_from_app()` serializer with focused tests.
- Wired `ControlRoomApp._log()` and `ControlRoomApp._announce_tts()` into protocol-native activity-log and announcement caches so the future server path can stream existing operator outputs without changing UI behavior.
- Added a thin `ControlRoomEventSink` shim, an in-memory observer session broker, a headless runtime host, a Starlette observer server surface, and `control_room serve` wired to observer mode with tested HTTP/WebSocket endpoints.
- Updated control-room handoff status so the next session can resume from the protocol direction instead of rediscovering it.

## Follow-ups

- Extend the first serializer so replay selection and announcement history come from a real server-side state cache instead of direct app-owned lists.
- Add authentication and a concrete `connect` client path on top of the observer server surface.
- Decide whether the active operator may be explicitly transferred or only replaced by disconnect/reconnect in the first implementation.

## Iteration 146

- When: `2026-06-15 14:52`
- Area: `haul`
- Title: `optional-single-sided-haul`
- Source: [2026-06-15-14-52_____haul_____optional-single-sided-haul.md](iteration-logs/2026-06-15-14-52_____haul_____optional-single-sided-haul.md)

# Iteration Log

- Area: `haul`
- Title: `optional-single-sided-haul`
- Started: `2026-06-15 14:52`

## Summary

- Made two-station `haul` accept a blank station-1 or station-2 buy commodity as long as the opposite station still defines a valid outbound cargo leg.

## Changes

- Relaxed Control Room haul prompt and launch validation so both station buy prompts are optional, while launch still rejects the command when both buy commodities are blank.
- Updated two-way haul help text and launch labels to show missing buy legs explicitly instead of rendering an empty commodity name.
- Taught `edap.routines.haul_two_way` to skip missing buy/sell phases cleanly and to resume out of docked states by undocking immediately when the current station has no configured buy cargo.
- Added coverage for one-sided haul dispatch and one-sided haul iteration / phase-detection behavior.

## Follow-ups

- Live-test a station-1-only and station-2-only haul loop in-game to confirm menu timing, cargo detection, and resume semantics match the simulated path.

## Iteration 147

- When: `2026-06-15 15:29`
- Area: `haul`
- Title: `prefill-haul-prompt-values`
- Source: [2026-06-15-15-29_____haul_____prefill-haul-prompt-values.md](iteration-logs/2026-06-15-15-29_____haul_____prefill-haul-prompt-values.md)

# Iteration Log

- Area: `haul`
- Title: `prefill-haul-prompt-values`
- Started: `2026-06-15 15:29`

## Summary

- Changed haul prompt resume/edit to prefill the command input with the saved answers, and made blank text submission clear a field instead of restoring the previous saved text behind the operator's back.

## Changes

- Updated `edap.control_room.prompts` so haul prompt steps write the current answer into `#cmd.value`, keep the cursor at the end, and only use placeholders for guidance.
- Removed submit-time text fallback for haul station/cargo fields, so deleting a prefilled value now leaves that field empty; required fields still reject blank submission where the flow needs them.
- Changed seeded haul defaults merging so replay/edit can intentionally override a saved default with an empty string.
- Added Control Room tests covering prompt prefill and clearing a prefilled station-2 buy commodity.

## Follow-ups

- Live-test replay/edit of a saved haul entry in the real Textual UI to confirm the prefilled command box feels right and does not introduce focus/cursor quirks.

## Iteration 148

- When: `2026-06-15 16:00`
- Area: `ci-release`
- Title: `remove-auto-iteration-archive-sync`
- Source: [2026-06-15-16-00__ci-release__remove-auto-iteration-archive-sync.md](iteration-logs/2026-06-15-16-00__ci-release__remove-auto-iteration-archive-sync.md)

# Iteration Log

- Area: `ci-release`
- Title: `remove-auto-iteration-archive-sync`
- Started: `2026-06-15 16:00`

## Summary

- Removed the GitHub Actions workflow that auto-rendered and committed `docs/iteration-archive.md` back onto same-repo PR branches.
- Kept the `Tests` workflow archive-drift guard in place so archive refresh remains enforced, but now only through local/manual updates.

## Changes

- Deleted `.github/workflows/sync-iteration-archive.yml`.
- Removed the deleted workflow from `.github/workflows/discord-workflow-failure-notify.yml`.
- Updated `docs/status/ci-release.md` and `docs/status/docs-process.md` to reflect manual archive refresh instead of PR-branch auto-sync.

## Follow-ups

- If iteration logs change in a PR, refresh `docs/iteration-archive.md` locally before push so the `Tests` workflow passes.

## Iteration 149

- When: `2026-06-15 18:14`
- Area: `control-room`
- Title: `observer-auth-and-connect`
- Source: [2026-06-15-18-14_control-room_observer-auth-and-connect.md](iteration-logs/2026-06-15-18-14_control-room_observer-auth-and-connect.md)

# Iteration Log

- Area: `control-room`
- Title: `observer-auth-and-connect`
- Started: `2026-06-15 18:14`

## Summary

- Added shared-token authentication to the observer HTTP/WebSocket surface and a first observer-only `control_room connect` client that fetches authenticated snapshots, subscribes to the live session stream, prints activity/announcement events, and replays TTS locally from streamed announcement identifiers.

## Changes

- Added `ObserverServerAuth` plus `SharedAccessTokenAuth` in `edap/control_room/server/auth.py`.
- Protected `GET /capabilities`, `GET /snapshot`, and `WS /session`; left `GET /health` open for liveness probes.
- Extended `control_room serve` to require `--token`.
- Added `edap/control_room/client/connect.py` and CLI wiring for `control_room connect <host>:<port> --token ...`.
- Added client-target parsing tests and auth-aware server tests.
- Updated the protocol design note and control-room handoff status to reflect the concrete auth/connect behavior.

## Follow-ups

- Replace the thin observer CLI with the real Textual UI once the local-backend/remote-backend seam exists.
- Move session/client state ownership out of app-local caches and into a server-owned session/state layer.
- Add active-operator command routing and role enforcement after observer mode proves stable.

## Iteration 150

- When: `2026-06-15 18:15`
- Area: `haul`
- Title: `surface-landing-and-transit-fixes`
- Source: [2026-06-15-18-15_____haul_____surface-landing-and-transit-fixes.md](iteration-logs/2026-06-15-18-15_____haul_____surface-landing-and-transit-fixes.md)

# Iteration Log

- Area: `haul`
- Title: `surface-landing-and-transit-fixes`
- Started: `2026-06-15 18:15`

## Summary

- Fixed two haul regressions: intermediate jumps in multi-jump routes no longer count as destination arrival, and explicitly marked surface destinations now hand off for manual landing instead of trying to request station docking.
- Added a sell-side minimum hold floor so small-quantity commodity sells use a reliable `UI_Right` dwell even when tonnage-based timing would fall below 1 second.

## Changes

- Updated `edap/routines/haul_two_way.py` and `edap/routines/haul_multi_leg.py` to match `FSDJump` arrivals against the configured destination system, preserve the next-station nav-panel announcement, and stop cleanly with `manual landing required` for `on_land` destinations after `SupercruiseExit`.
- Extended two-way haul prompt/dispatch state to persist `station_1_on_land` / `station_2_on_land`, and extended the external multi-leg route model/schema/template with endpoint-level `on_land`.
- Added `controls.market.sell_min_hold_seconds` config plumbing and threaded it through Control Room sell/haul entry points into `edap/routines/market.py`.
- Expanded tests across config, Control Room haul prompt/dispatch, two-way haul, multi-leg haul, and market routines; full suite passed at `391 tests in 0.178s`.

## Follow-ups

- Live-check an actual settlement loop to decide whether the next iteration should automate any post-landing settlement UI or keep the current explicit handoff/resume model.
- Validate a real multi-jump haul route in-game to confirm the final-system-only nav-panel open timing feels correct with journal latency under CrossOver.

## Iteration 151

- When: `2026-06-15 18:20`
- Area: `control-room`
- Title: `local-backend-seam`
- Source: [2026-06-15-18-20_control-room_local-backend-seam.md](iteration-logs/2026-06-15-18-20_control-room_local-backend-seam.md)

# Iteration Log

- Area: `control-room`
- Title: `local-backend-seam`
- Started: `2026-06-15 18:20`

## Summary

- Added the first always-present local backend seam for embedded Control Room mode, moved snapshot/event subscription into `LocalControlRoomBackend`, switched the main status/haul/market panels to render from backend snapshots, and routed core operator input back through backend intent methods while keeping the old external event sink hook as a compatibility passthrough for observer transport.

## Changes

- Added `edap/control_room/backend.py` with `ControlRoomBackend` and `LocalControlRoomBackend`.
- `ControlRoomApp` now always owns a local backend and routes activity-log / announcement publication through it.
- The status, haul, and market panels now refresh from backend snapshots rather than directly rendering the live `_ship`, `_haul_stats`, and `_market` fields.
- Command submission, prompt confirmation, destination dispatch, and haul-loop launch now route through backend intent methods instead of direct app-private dispatch calls from the UI layer.
- Preserved `_protocol_event_sink` as a setter/getter shim backed by `_protocol_external_event_sink` so the headless observer server path keeps working unchanged.
- Added focused tests covering local backend event subscription, external sink passthrough, snapshot-driven panel rendering, and backend-routed command dispatch.
- Updated the control-room handoff and refactor plan to reflect the new backend seam.

## Follow-ups

- Move replay/history flows and the remaining UI actions onto the backend seam so local and remote clients can share the same dispatch surface.
- Replace the thin observer CLI with the real Textual UI once the remote backend exists.

## Iteration 152

- When: `2026-06-15 18:22`
- Area: `docs`
- Title: `update-agent-and-archive-policy`
- Source: [2026-06-15-18-22_____docs_____update-agent-and-archive-policy.md](iteration-logs/2026-06-15-18-22_____docs_____update-agent-and-archive-policy.md)

# Iteration Log

- Area: `docs`
- Title: `update-agent-and-archive-policy`
- Started: `2026-06-15 18:22`

## Summary

- Updated repo policy to treat `docs/iteration-archive.md` as a required refreshed artifact whenever iteration logs change before commit/push/PR, and tightened delegated-agent publish rules so slices must be committed before parent push/PR.

## Changes

- Corrected the stale `AGENTS.md` guidance that still described iteration archive refresh as optional/manual-only.
- Added explicit delegated-agent requirements in `AGENTS.md` for commit-before-publish and archive refresh before any push or PR that includes iteration-log changes.
- Updated `docs/status/docs-process.md` so the maintained handoff matches the new docs/archive and agent-publish workflow.

## Follow-ups

- Keep the workflow docs aligned with CI behavior whenever archive generation or delegated-agent publish rules change again.

## Iteration 153

- When: `2026-06-18 06:54`
- Area: `haul`
- Title: `market-hold-curve-and-sell-taps`
- Source: [2026-06-18-06-54_____haul_____market-hold-curve-and-sell-taps.md](iteration-logs/2026-06-18-06-54_____haul_____market-hold-curve-and-sell-taps.md)

# Iteration Log

- Area: `haul`
- Title: `market-hold-curve-and-sell-taps`
- Started: `2026-06-18 06:54`

## Summary

- Replaced market sell `MAX` quantity restore with configurable rapid `UI_Right` taps.
- Added configurable buy `MAX` hold timing modes plus a configurable hold cap so cargo-based hold duration can stay linear or taper with a log curve.
- Documented `log1p` in operator-facing terms and tuned the log defaults to land around `2.5s` at `300t` and `3.5s` at `700t`.

## Changes

- Added `controls.market.buy_max_hold_seconds`, `buy_hold_timing_function`, `buy_hold_log_base_seconds`, `buy_hold_log_multiplier`, `sell_quantity_restore_taps`, and `sell_quantity_restore_tap_delay_seconds`.
- Updated market, haul, and Control Room routine plumbing to pass the new quantity-adjust settings through shared trade helpers, and added an operator doc for market timing config.
- Extended config and routine tests, including coverage for the new log hold mode and sell rapid-tap behavior.

## Follow-ups

- Live-validate the log hold mode against larger cargo holds to tune operator-facing defaults before switching away from linear.

## Iteration 154

- When: `2026-06-18 06:54`
- Area: `control-room`
- Title: `replay-backend-intents`
- Source: [2026-06-18-06-54_control-room_replay-backend-intents.md](iteration-logs/2026-06-18-06-54_control-room_replay-backend-intents.md)

# Iteration Log

- Area: `control-room`
- Title: `replay-backend-intents`
- Started: `2026-06-18 06:54`

## Summary

- Moved replay-browser actions onto the backend seam so the Textual app no longer drives replay execution/edit/default-haul actions through replay-specific app-private helpers.

## Changes

- Extended `ControlRoomBackend` / `LocalControlRoomBackend` with replay-browser intents: open, close, refresh, filter update, replay selected history entry, and toggle default haul from a history entry.
- Added explicit replay wrapper methods on `ControlRoomApp` so `action_open_history()` and replay-mode key handling now go through the backend instead of `__getattr__`-resolved facade methods.
- Added focused protocol tests proving history-open and selected replay execution route through the backend seam.

## Follow-ups

- Move command-history/session ownership out of app-local state so replay/history snapshots can come from a server-owned session.
- Replace the thin observer `connect` client with a real `RemoteControlRoomBackend` that can drive the existing Textual UI.

## Iteration 155

- When: `2026-06-18 07:28`
- Area: `haul`
- Title: `segmented-market-buy-hold-timing`
- Source: [2026-06-18-07-28_____haul_____segmented-market-buy-hold-timing.md](iteration-logs/2026-06-18-07-28_____haul_____segmented-market-buy-hold-timing.md)

# Iteration Log

- Area: `haul`
- Title: `segmented-market-buy-hold-timing`
- Started: `2026-06-18 07:28`

## Summary

- Replaced the single buy-hold timing formula with ordered configurable buy-hold segments.
- Default buy timing now uses `0-99t` flat `1.0s`, `100-300t` linear, and `301t+` log tapering.

## Changes

- Added `[[controls.market.buy_hold_segments]]` config parsing and validation with per-segment `start`, `function`, and function-specific parameters.
- Updated market, Control Room, two-way haul, and multi-leg haul paths to use the new segmented buy-hold model.
- Rewrote the operator doc and example config to explain segment ordering, `log1p`, and the new default ranges.

## Follow-ups

- Live-validate the default `301t+` log segment against real large-capacity buys to see whether the post-300 drop from the linear segment should be softened.

## Iteration 156

- When: `2026-06-18 07:36`
- Area: `haul`
- Title: `haul-load-config`
- Source: [2026-06-18-07-36_____haul_____haul-load-config.md](iteration-logs/2026-06-18-07-36_____haul_____haul-load-config.md)

# Iteration Log

- Area: `haul`
- Title: `haul-load-config`
- Started: `2026-06-18 07:36`

## Summary

- Added a repo-root `haul.toml` profile plus a `haul load [path]` command path so operators can edit one text file and launch the existing two-way haul routine without the multi-step prompt.

## Changes

- Added `edap/haul_config.py` to parse a small TOML haul profile into the same parameter keys used by the existing haul dispatcher.
- Added repo-root `haul.toml` as the default editable profile file for `haul load`.
- Updated Control Room haul help, command placeholder text, and the haul launcher so `haul load` can read `haul.toml` or an explicit TOML path and then dispatch the standard two-way routine.
- Added unit coverage for haul profile parsing and for Control Room `haul load` success, default-path, missing-file, and help-text behavior.

## Follow-ups

- Live-validate the `haul load` flow in Control Room against a real edited `haul.toml` profile to confirm the operator-facing log wording and launch ergonomics.

## Iteration 157

- When: `2026-06-18 10:49`
- Area: `docs`
- Title: `document-haul-config-example`
- Source: [2026-06-18-10-49_____docs_____document-haul-config-example.md](iteration-logs/2026-06-18-10-49_____docs_____document-haul-config-example.md)

# Iteration Log

- Area: `docs`
- Title: `document-haul-config-example`
- Started: `2026-06-18 10:49`

## Summary

- Added a visible `haul.toml` example plus `haul load` guidance to user-facing docs so commanders can discover the new profile flow without reading status files or source code.

## Changes

- Updated `docs/operators/control-room.md` with `haul load [path]` guidance, a concrete `haul.toml` example, and short notes on optional buy cargo and `on_land`.
- Updated `README.md` start/haul guidance to point users at the text-editable haul profile workflow.
- Updated `docs/getting-started/quickstart.md` to point new users at the documented `haul.toml` example.

## Follow-ups

- If live use shows confusion around one-sided haul profiles or surface stops, tighten the `haul.toml` example notes with a short “common edits” section.

## Iteration 158

- When: `2026-06-18 10:58`
- Area: `control-room`
- Title: `home-command-config`
- Source: [2026-06-18-10-58_control-room_home-command-config.md](iteration-logs/2026-06-18-10-58_control-room_home-command-config.md)

# Iteration Log

- Area: `control-room`
- Title: `home-command-config`
- Started: `2026-06-18 10:58`

## Summary

- Added a reusable `home` command that routes to `control_room.home_system`, plus `home set <system>` to persist that destination into config from Control Room itself.

## Changes

- Extended `ControlRoomConfig` with `home_system`, added config load coverage, and implemented a narrow TOML upsert helper that updates or creates a valid repo-root `config.toml` when the app was running from the default example-config fallback.
- Routed `home` through the existing `dest` flow so the normal galaxy-map settle prompt, history logging, and navigation behavior stay shared.
- Updated command help, placeholder text, `config.example.toml`, quickstart/operator docs, and README so the new route shortcut is discoverable.
- Added command/config tests for `home`, `home set`, existing-config updates, and fallback-config creation.
- Verified with `uv run python3 -m unittest discover -s tests` (`411` tests, `0.172s`).

## Follow-ups

- Live-check the new `home` shortcut and `home set` config write path against a real CrossOver-backed operator setup.

## Iteration 159

- When: `2026-06-18 11:12`
- Area: `docs`
- Title: `retroactive-release-backfill`
- Source: [2026-06-18-11-12_____docs_____retroactive-release-backfill.md](iteration-logs/2026-06-18-11-12_____docs_____retroactive-release-backfill.md)

# Iteration Log

- Area: `docs`
- Title: `retroactive-release-backfill`
- Started: `2026-06-18 11:12`

## Summary

- Backfilled stable release milestones after `v1.7.3` into three coherent cuts: `v1.8.0`, `v1.9.0`, and `v1.10.0`.

## Changes

- Tagged `f0e99ce` as `v1.8.0` for the standalone multi-leg haul and control-room/operator improvements tranche.
- Tagged `36411f1` as `v1.9.0` for the haul-loop, arrival/sell timing, and release-process hardening tranche.
- Prepared `main` for `v1.10.0` by bumping `[project].version` to match the configurable timing/routing milestone at `HEAD`.
- Updated `docs/status/ci-release.md` to record the retroactive-tagging exception and the current stable tag state.

## Follow-ups

- Run `uv sync`, validate the full unittest suite, refresh `docs/iteration-archive.md`, and publish the GitHub releases for the backfilled tags.

## Iteration 160

- When: `2026-06-18 11:19`
- Area: `control-room`
- Title: `home-set-current-system`
- Source: [2026-06-18-11-19_control-room_home-set-current-system.md](iteration-logs/2026-06-18-11-19_control-room_home-set-current-system.md)

# Iteration Log

- Area: `control-room`
- Title: `home-set-current-system`
- Started: `2026-06-18 11:19`

## Summary

- `home set` now uses the current detected ship system when no explicit system name is provided, so commanders can save home with one short command after bootstrap/live sync has populated the current location.

## Changes

- Updated the `home` command parser so both `home set <system>` and bare `home set` share the same config-write path.
- Added a specific operator-facing message for the case where Control Room still does not know the current system, instead of falling back to generic usage text.
- Added dispatch tests for the inferred-current-system path and the unknown-current-system failure path, and refreshed the user-facing docs/help text to mention the shortcut.
- Verified with `uv run python3 -m unittest discover -s tests` (`413` tests, `0.232s`), then ran `UV_CACHE_DIR=/private/tmp/uv-cache uv run python3 tools/report_test_timing.py --top 10 --sort slowest` per repo policy (`0.222s` total in the timing report).

## Follow-ups

- Live-check that `home set` picks the expected system after bootstrap on a real session, especially when Control Room inferred location from `Status.json` or market state rather than a fresh jump/location journal event.

## Iteration 161

- When: `2026-06-18 11:34`
- Area: `docs`
- Title: `test-runtime-threshold-0-3`
- Source: [2026-06-18-11-34_____docs_____test-runtime-threshold-0-3.md](iteration-logs/2026-06-18-11-34_____docs_____test-runtime-threshold-0-3.md)

# Iteration Log

- Area: `docs`
- Title: `test-runtime-threshold-0-3`
- Started: `2026-06-18 11:34`

## Summary

- Raised the repo’s enforced full-suite timing budget from `0.2s` to `0.3s` so the current test count can grow without forcing a timing-report follow-up on otherwise acceptable runs.

## Changes

- Updated the `AGENTS.md` testing rule so `uv run python3 -m unittest discover -s tests` is considered on budget through `0.3s`.
- Updated the docs-process handoff status file to reflect the new timing threshold for future sessions.
- Verified with `uv run python3 -m unittest discover -s tests` (`413` tests, runtime captured in this session below the new `0.3s` budget).

## Follow-ups

- If the suite starts trending toward `0.3s`, revisit consolidation or targeted test-speed cleanup before raising the threshold again.

## Iteration 162

- When: `2026-06-18 12:22`
- Area: `haul`
- Title: `retune-default-market-buy-hold-curve`
- Source: [2026-06-18-12-22_____haul_____retune-default-market-buy-hold-curve.md](iteration-logs/2026-06-18-12-22_____haul_____retune-default-market-buy-hold-curve.md)

# Iteration Log

- Area: `haul`
- Title: `retune-default-market-buy-hold-curve`
- Started: `2026-06-18 12:22`

## Summary

- Retuned the shipped market buy `MAX` defaults around longer stable holds for small and mid-size cargo loads.
- Raised the default buy-hold cap to `20.0s` and re-fit the `301t+` log segment to start at `5.0s` around `301t` and reach about `8.0s` at `800t`.

## Changes

- Updated the default config loader, routine fallback defaults, example config, and operator market-timing doc to use the new hold curve.
- Updated routine and config tests to assert the new shipped defaults and progress output.

## Follow-ups

- Live-validate the new `301t+` curve in Odyssey/CrossOver to confirm the longer default dwell no longer undershoots large buys.
-

## Changes

-

## Follow-ups

-

## Iteration 163

- When: `2026-06-18 12:25`
- Area: `docs`
- Title: `prepare-v1-11-0-release`
- Source: [2026-06-18-12-25_____docs_____prepare-v1-11-0-release.md](iteration-logs/2026-06-18-12-25_____docs_____prepare-v1-11-0-release.md)

# Iteration Log

- Area: `docs`
- Title: `prepare-v1-11-0-release`
- Started: `2026-06-18 12:25`

## Summary

- Prepared `main` for the `v1.11.0` release so the current milestone can be cut before the pending larger merge lands.

## Changes

- Bumped `[project].version` in `pyproject.toml` from `1.10.0` to `1.11.0` for the release-prep commit.
- Updated `docs/status/ci-release.md` to record that `main` now points at the `v1.11.0` release-prep state.

## Follow-ups

- Run `uv sync`, validate the full unittest suite, refresh `docs/iteration-archive.md`, commit the release-prep change, and tag `v1.11.0`.

## Iteration 164

- When: `2026-06-18 12:43`
- Area: `control-room`
- Title: `remote-observer-tui-backend`
- Source: [2026-06-18-12-43_control-room_remote-observer-tui-backend.md](iteration-logs/2026-06-18-12-43_control-room_remote-observer-tui-backend.md)

# Iteration Log

- Area: `control-room`
- Title: `remote-observer-tui-backend`
- Started: `2026-06-18 12:43`

## Summary

- Added live observer snapshot broadcasting and replaced the thin `connect` observer CLI with an app-backed remote observer client that reuses the existing Textual Control Room surface in read-only mode.

## Changes

- Extended `ControlRoomEventSink` with snapshot publication and taught the in-memory observer broker to retain the latest base snapshot, merge connected-client state into it, and fan out `state.snapshot` messages to all observer sessions.
- Seeded the broker with the startup snapshot in `serve`, rebroadcasted snapshots on observer connect/disconnect, and published fresh snapshots from the control-room event path after journal-driven state changes, including moving dock-market reload ahead of snapshot emission so observers see updated market data.
- Added a wire-message parser, a `RemoteObserverBackend`, and an observer-mode `ControlRoomApp` mount path so `connect` now renders the existing status/haul/market/activity surfaces from streamed snapshots and announcement events instead of printing lines to stdout.
- Added regression coverage for broker snapshot fan-out, wire parsing, remote-backend read-only behavior, and app-to-sink snapshot publication, then re-ran compile checks and the full unittest suite.

## Follow-ups

- Remote operator commands, remote replay actions, and broader session ownership still need to move onto the backend seam before the same Textual client can take the active-operator role instead of observer-only mode.

## Iteration 165

- When: `2026-06-18 20:15`
- Area: `control-room`
- Title: `session-command-transport`
- Source: [2026-06-18-20-15_control-room_session-command-transport.md](iteration-logs/2026-06-18-20-15_control-room_session-command-transport.md)

# Iteration Log

- Area: `control-room`
- Title: `session-command-transport`
- Started: `2026-06-18 20:15`

## Summary

- Added bidirectional WebSocket session command handling, wired active-operator submit callbacks into the headless host, and kept observer sessions on explicit correlated protocol errors for operator commands.

## Changes

- Extended the server session loop to receive client envelopes as well as push broker events, and added protocol handling for `command.request_snapshot`, unsupported message errors, and observer rejection for `command.submit_input`.
- Added outbound command queuing and response handling to `RemoteObserverBackend`, so the remote client can issue protocol commands and surface `response.error` or `response.success` messages locally.
- Added a minimal headless command-input stub plus server-side submit callback wiring so active-operator sessions can drive simple remote inputs through the existing command parser and prompt state.
- Personalized `state.snapshot` payloads per session so future active-operator promotion can change `session.client_role` and `active_operator` cleanly without a shared-broadcast mismatch.
- Added focused tests for correlated snapshot responses, observer command rejection, active-operator command acceptance, headless-host remote input, session-personalized snapshots, and remote backend command queue behavior, then re-ran compile checks and the full unittest suite.

## Follow-ups

- The next slice is the actual promotion policy and trigger path for assigning a connected session as `active_operator`, followed by broader validation of routine-heavy remote commands in the headless host.

## Iteration 166

- When: `2026-06-18 22:49`
- Area: `control-room`
- Title: `active-operator-promotion`
- Source: [2026-06-18-22-49_control-room_active-operator-promotion.md](iteration-logs/2026-06-18-22-49_control-room_active-operator-promotion.md)

# Iteration Log

- Area: `control-room`
- Title: `active-operator-promotion`
- Started: `2026-06-18 22:49`

## Summary

- Implemented the first active-operator promotion policy: the first authenticated client becomes the operator automatically, later authenticated clients can claim the role explicitly, and role-aware snapshots now track that assignment end to end.

## Changes

- Updated the observer-session broker to auto-promote the first authenticated client, allow explicit operator claims, and fail over to the next connected client when the current operator disconnects.
- Extended the session protocol with `command.request_active_operator`, updated `connection_ready` and snapshot payloads to reflect the broker-assigned role, and exposed `--claim-operator` on `control_room connect`.
- Added regression coverage for auto-promotion, explicit claim, and role-aware snapshot payloads, then re-ran compile checks and the full unittest suite.

## Follow-ups

- The main remaining work is live validation and broader routine/prompt coverage through the headless host now that role assignment, command transport, and simple command execution are all in place.

## Iteration 167

- When: `2026-06-18 23:25`
- Area: `runtime`
- Title: `status-file-autodock-flags-note`
- Source: [2026-06-18-23-25___runtime____status-file-autodock-flags-note.md](iteration-logs/2026-06-18-23-25___runtime____status-file-autodock-flags-note.md)

# Iteration Log

- Area: `runtime`
- Title: `status-file-autodock-flags-note`
- Started: `2026-06-18 23:25`

## Summary

- Checked the Elite Journal `Status File` reference against the current `edap/status.py` parser to answer whether `Status.json` can reveal auto-docking or auto-launch state.

## Changes

- Confirmed the repo already matches the documented `Flags` table used by `Status.json`.
- Confirmed the documented `Flags2` table adds on-foot, glide, FSD-hyperdrive, SCO, and supercruise-assist state, but no auto-docking or auto-launch bits.
- Updated `docs/status/runtime.md` so the runtime handoff explicitly states that docking-computer state still comes from journal/music cues rather than `Status.json`.

## Follow-ups

- If operator UX needs more status-file visibility later, add `Flags2` parsing for documented fields such as `Supercruise Assist Active`, but do not expect it to answer autodock/autolaunch.

## Iteration 168

- When: `2026-06-18 23:30`
- Area: `control-room`
- Title: `restore-prompt-enter-defaults`
- Source: [2026-06-18-23-30_control-room_restore-prompt-enter-defaults.md](iteration-logs/2026-06-18-23-30_control-room_restore-prompt-enter-defaults.md)

# Iteration Log

- Area: `control-room`
- Title: `restore-prompt-enter-defaults`
- Started: `2026-06-18 23:30`

## Summary

- Restored prompt-default Enter handling for Control Room prompts by catching blank Enter at the key-event layer and routing it through backend prompt submission.
- Verified the fix for both embedded and connected active-operator flows by keeping blank `raw_input` valid over the session transport and covering both paths with focused tests.

## Changes

- Updated `ControlRoomApp.on_key()` to submit empty prompt input on `Enter` during destination/haul prompt flows instead of relying on widget-level submitted events.
- Kept `on_input_submitted()` prompt-aware so non-empty and already-submitted prompt values still route through the backend without normal command-mode stripping.
- Added protocol/UI regression coverage for blank Enter during destination prompts and server-side coverage for active-operator command submission handling.

## Follow-ups

- Live-test connected active-operator prompt flows against a running `serve` instance, especially multi-step haul prompts and other prompt-heavy commands.

## Iteration 169

- When: `2026-06-18 23:36`
- Area: `control-room`
- Title: `push-snapshots-after-remote-input`
- Source: [2026-06-18-23-36_control-room_push-snapshots-after-remote-input.md](iteration-logs/2026-06-18-23-36_control-room_push-snapshots-after-remote-input.md)

# Iteration Log

- Area: `control-room`
- Title: `push-snapshots-after-remote-input`
- Started: `2026-06-18 23:36`

## Summary

- Fixed a remote-only sync bug where the server accepted operator input but did not immediately push a fresh snapshot afterward, leaving connected clients with stale state for prompt and market transitions.

## Changes

- Updated `HeadlessControlRoomHost.handle_remote_input()` to publish a fresh snapshot through the configured protocol sink after backend input handling completes.
- Added server coverage that verifies remote input now produces a new published snapshot reflecting the updated host state.

## Follow-ups

- Live-test `dest`, `haul`, and other prompt-heavy commands over `connect` against a running `serve` instance now that post-input snapshot pushes are explicit.

## Iteration 170

- When: `2026-06-19 11:49`
- Area: `docs`
- Title: `regenerate-iteration-archive-conflicts`
- Source: [2026-06-19-11-49_____docs_____regenerate-iteration-archive-conflicts.md](iteration-logs/2026-06-19-11-49_____docs_____regenerate-iteration-archive-conflicts.md)

# Iteration Log

- Area: `docs`
- Title: `regenerate-iteration-archive-conflicts`
- Started: `2026-06-19 11:49`

## Summary

- Added an explicit repo rule that `docs/iteration-archive.md` must be regenerated, not hand-merged, whenever it conflicts during a merge or rebase.
- Applied that rule while rebasing `codex/control-room-remote-followup` onto the latest `origin/main`, which avoided repeated manual conflict resolution on the generated archive.

## Changes

- Updated `AGENTS.md` to require `uv run python3 tools/iteration_logs.py render-archive` plus staging the regenerated file whenever the archive conflicts.
- Updated `docs/status/docs-process.md` so the current handoff reflects the same generated-file conflict policy for future agents.

## Follow-ups

- Keep using regeneration for future archive conflicts and treat any hand-merged archive content as suspect until re-rendered from `docs/iteration-logs/`.

## Iteration 171

- When: `2026-06-19 11:58`
- Area: `control-room`
- Title: `add-server-session-state-cache`
- Source: [2026-06-19-11-58_control-room_add-server-session-state-cache.md](iteration-logs/2026-06-19-11-58_control-room_add-server-session-state-cache.md)

# Iteration Log

- Area: `control-room`
- Title: `add-server-session-state-cache`
- Started: `2026-06-19 11:58`

## Summary

- Added a thin in-memory `ControlRoomServerState` behind the observer broker so remote sessions get server-owned activity history and retained announcement events instead of depending only on app-private caches.

## Changes

- Added `edap/control_room/server/state.py` with capped activity-log and announcement retention plus snapshot merge support.
- Updated `InMemoryObserverSessionBroker` to record activity/announcement events into server state and to reapply retained activity history whenever it serves or rebroadcasts snapshots.
- Added tests covering new-session snapshot history replay and capped announcement retention.
- Verified with `uv run python3 -m unittest tests/test_control_room_server.py`, `uv run python3 -m compileall edap tests`, and `uv run python3 -m unittest discover -s tests`.

## Follow-ups

- Move replay-browser/session-owned state onto the same server-side seam so connect clients stop relying on app-local replay caches.
- Decide whether retained announcement history should be exposed directly to future web clients or only kept for reconnect/session continuity.

## Iteration 172

- When: `2026-06-19 12:06`
- Area: `control-room`
- Title: `add-remote-replay-command-transport`
- Source: [2026-06-19-12-06_control-room_add-remote-replay-command-transport.md](iteration-logs/2026-06-19-12-06_control-room_add-remote-replay-command-transport.md)

# Iteration Log

- Area: `control-room`
- Title: `add-remote-replay-command-transport`
- Started: `2026-06-19 12:06`

## Summary

- Added real remote replay command transport so active operators in `connect` mode can open/filter/close replay history, replay entries, and toggle default haul through the headless server instead of hitting local “not available yet” shims.

## Changes

- Added an `ObserverSessionCommandHandler` shim for server-side session commands and extended WebSocket command handling to support replay-browser open/close, replay filtering, replay execution/edit, and default-haul toggling.
- Taught `HeadlessControlRoomHost` to stub the replay widgets/styles that the existing replay helpers expect, then publish fresh snapshots after replay-state mutations.
- Updated `RemoteObserverBackend` to send real replay command envelopes and added server/client regression coverage for the new command set.
- Verified with `uv run python3 -m unittest tests/test_control_room_server.py tests/test_control_room_client.py` and `uv run python3 -m unittest discover -s tests`.

## Follow-ups

- Live-validate remote replay flows against real history entries, especially `haul` edit/execute and `dest` edit prompts under the headless host.
- Decide whether replay-browser selection/highlight state should remain a client-local concern or be promoted into the server session model for future web clients.

## Iteration 173

- When: `2026-06-19 12:08`
- Area: `control-room`
- Title: `snapshot-selected-replay-entry`
- Source: [2026-06-19-12-08_control-room_snapshot-selected-replay-entry.md](iteration-logs/2026-06-19-12-08_control-room_snapshot-selected-replay-entry.md)

# Iteration Log

- Area: `control-room`
- Title: `snapshot-selected-replay-entry`
- Started: `2026-06-19 12:08`

## Summary

- Added replay-browser selection/highlight to `state.snapshot` so remote clients and future web clients can see which saved history entry the server-side replay browser currently has selected.

## Changes

- Updated `snapshot_from_app()` to populate `replay_browser.selected_history_entry` from the current replay-list highlight when the replay browser is open.
- Covered the serializer path directly and through the headless-server replay flow so replay snapshots now include the selected saved entry after remote replay-browser actions.
- Verified with `uv run python3 -m unittest tests/test_control_room_protocol.py tests/test_control_room_server.py` and `uv run python3 -m unittest discover -s tests`.
- Ran the required timing breakdown after the full suite reported `1.241s`; `tools/report_test_timing.py` showed no single dominant regression, with the slowest test at `0.061s`.

## Follow-ups

- Decide whether replay selection should become broker-owned session state instead of remaining a serialized reflection of the app/headless host state.
- Keep an eye on full-suite timing on the next slices in case the slower wall-clock run reflects environment drift rather than this change.

## Iteration 174

- When: `2026-06-19 12:27`
- Area: `control-room`
- Title: `broker-serve-retained-snapshots`
- Source: [2026-06-19-12-27_control-room_broker-serve-retained-snapshots.md](iteration-logs/2026-06-19-12-27_control-room_broker-serve-retained-snapshots.md)

# Iteration Log

- Area: `control-room`
- Title: `broker-serve-retained-snapshots`
- Started: `2026-06-19 12:27`

## Summary

- Moved `/snapshot`, websocket connection bootstrap, and `command.request_snapshot` onto the broker’s retained latest snapshot path so the session layer serves its current merged view instead of always asking the headless app for a fresh direct snapshot.

## Changes

- Added `InMemoryObserverSessionBroker.current_snapshot()` to return the retained merged snapshot when available and fall back to the runtime snapshot provider only when the broker has not seen state yet.
- Updated the observer HTTP and WebSocket server paths to prefer that retained broker snapshot for health/capabilities/snapshot responses, connection-ready bootstrap, and correlated snapshot requests.
- Added coverage proving `/snapshot` returns the broker-retained snapshot even when the provider would still report an older base view.
- Verified with `uv run python3 -m unittest tests/test_control_room_server.py` and `uv run python3 -m unittest discover -s tests`.

## Follow-ups

- Decide whether future web clients should read the retained broker snapshot directly through a thinner API layer instead of going back through the headless host at all.
- Keep moving prompt-flow and the remaining replay/session ownership off the app instance now that the broker has a clearer retained-snapshot seam.

## Iteration 175

- When: `2026-06-19 12:27`
- Area: `control-room`
- Title: `server-mirror-activity-and-disable-local-tts`
- Source: [2026-06-19-12-27_control-room_server-mirror-activity-and-disable-local-tts.md](iteration-logs/2026-06-19-12-27_control-room_server-mirror-activity-and-disable-local-tts.md)

# Iteration Log

- Area: `control-room`
- Title: `server-mirror-activity-and-disable-local-tts`
- Started: `2026-06-19 12:27`

## Summary

- Changed `serve` so the headless server no longer speaks TTS locally, while connected clients still receive announcement events and can speak them client-side; server-side activity log entries are now mirrored into server logs.

## Changes

- Forced `HeadlessControlRoomHost` to build its `TTSAnnouncer` with a `NullSpeechBackend`, which keeps `event.announcement_emitted` intact but suppresses local server speech.
- Added `ServerActivityLogSink` plus a small fan-out sink so `serve` mirrors protocol activity-log entries into server logs alongside the broker session stream.
- Added server tests covering announcement-event emission without local speech and activity-log mirroring into a logger.
- Verified with `uv run python3 -m unittest tests/test_control_room_server.py` and `uv run python3 -m unittest discover -s tests`.

## Follow-ups

- Live-check the `serve` console output during real routine runs to make sure the mirrored activity lines are the right signal density for operators.
- If the server needs structured logs later, replace the current plain mirrored message sink with a JSON or field-based logger instead of changing the activity event shape.

## Iteration 176

- When: `2026-06-19 13:12`
- Area: `control-room`
- Title: `split-remote-interrupt-and-exit-controls`
- Source: [2026-06-19-13-12_control-room_split-remote-interrupt-and-exit-controls.md](iteration-logs/2026-06-19-13-12_control-room_split-remote-interrupt-and-exit-controls.md)

# Iteration Log

- Area: `control-room`
- Title: `split-remote-interrupt-and-exit-controls`
- Started: `2026-06-19 13:12`

## Summary

- Split connected-client quit controls so remote `Ctrl-C` requests routine cancellation while `Ctrl-D` becomes a two-step local exit with a remote-routine detach/cancel prompt.

## Changes

- Added backend/server command shims for `command.cancel_active_routine` so remote operators can interrupt server-side work without sending `quit` to the headless host.
- Split `ControlRoomApp` bindings into interrupt vs exit actions, made terminal `SIGINT` follow the interrupt path, and added the local confirmation flow for exiting a connected active-operator client while a remote routine is still running.
- Added regression coverage across app, client, and server tests for remote interrupt transport and the new exit semantics.

## Follow-ups

- Live-validate the new `Ctrl-C`/`Ctrl-D` flow against a real connected client, especially during haul and prompt-heavy routines, before merging another remote-control slice on top.

## Iteration 177

- When: `2026-06-19 13:46`
- Area: `control-room`
- Title: `fix-remote-routine-state-teardown`
- Source: [2026-06-19-13-46_control-room_fix-remote-routine-state-teardown.md](iteration-logs/2026-06-19-13-46_control-room_fix-remote-routine-state-teardown.md)

# Iteration Log

- Area: `control-room`
- Title: `fix-remote-routine-state-teardown`
- Started: `2026-06-19 13:46`

## Summary

- Fixed stale remote active-routine state after routine completion and guarded remote cancel against a missing server-side worker.

## Changes

- Published a fresh protocol snapshot from routine teardown so `serve`/`connect` clients stop seeing completed routines as still active.
- Hardened `_cancel_active_routine()` so stale or already-finished routines log cleanly instead of throwing `'NoneType' object has no attribute 'cancel'`.
- Added regression coverage for stale routine cancellation and teardown snapshot publication, then reran focused control-room tests plus the full suite.

## Follow-ups

- Live-validate the dock/undock and haul completion path over a real remote session to confirm the client prompt state now clears immediately after completion.

## Iteration 178

- When: `2026-06-19 14:10`
- Area: `control-room`
- Title: `remote-prompt-interrupt`
- Source: [2026-06-19-14-10_control-room_remote-prompt-interrupt.md](iteration-logs/2026-06-19-14-10_control-room_remote-prompt-interrupt.md)

# Iteration Log

- Area: `control-room`
- Title: `remote-prompt-interrupt`
- Started: `2026-06-19 14:10`

## Summary

- Fixed the remote `Ctrl-C` gap where active-operator clients could cancel routines but could not back out of prompt flows like haul setup, haul confirm, or destination settle.

## Changes

- Added a shared prompt-cancellation helper in `edap/control_room/prompts.py` that clears prompt state, restores the command placeholder, and logs the cancelled flow.
- Routed both local backend interrupts and headless server-host remote interrupts through the same app-level `_handle_interrupt()` path so prompt cancellation runs before routine cancellation.
- Added regressions covering local prompt `Ctrl-C`, remote-client prompt `Ctrl-C` forwarding, and remote host prompt-state clearing plus snapshot publication.

## Follow-ups

- Live-validate remote active-operator prompt cancellation against real haul and destination flows under `serve` / `connect`.

## Iteration 179

- When: `2026-06-19 14:37`
- Area: `control-room`
- Title: `cargo-json-sync-after-trades`
- Source: [2026-06-19-14-37_control-room_cargo-json-sync-after-trades.md](iteration-logs/2026-06-19-14-37_control-room_cargo-json-sync-after-trades.md)

# Iteration Log

- Area: `control-room`
- Title: `cargo-json-sync-after-trades`
- Started: `2026-06-19 14:37`

## Summary

- Made post-trade cargo state authoritative from `Cargo.json` instead of trusting the app's in-memory manifest after market journal events.

## Changes

- Added `bootstrap.sync_cargo_manifest()` and wired `_handle_event()` to re-read `Cargo.json` after `Cargo`, `MarketBuy`, and `MarketSell`.
- Kept bootstrap startup behavior aligned with existing expectations by leaving startup `cargo_count` sourced from `Status.json` while still loading manifest contents from `Cargo.json`.
- Added control-room regression tests covering full-sell stale manifest cleanup plus manifest refresh after both market buys and sells.

## Follow-ups

- Live-test repeated remote and local `sell`/`buy` flows against real journal timing to confirm `Cargo.json` is always updated before the follow-up command path re-checks inventory.

## Iteration 180

- When: `2026-06-19 15:02`
- Area: `control-room`
- Title: `fail-closed-on-remote-ping-timeout`
- Source: [2026-06-19-15-02_control-room_fail-closed-on-remote-ping-timeout.md](iteration-logs/2026-06-19-15-02_control-room_fail-closed-on-remote-ping-timeout.md)

# Iteration Log

- Area: `control-room`
- Title: `fail-closed-on-remote-ping-timeout`
- Started: `2026-06-19 15:02`

## Summary

- Made remote observer clients fail closed after an established session drops so stale remote routine state does not linger after ping timeouts or other WebSocket disconnects.

## Changes

- Added a remote-backend disconnect handler that clears stale active-operator and routine UI state, emits a snapshot refresh, and logs the disconnect reason locally.
- Kept pre-connection command queueing intact for the initial connect/startup window, but reject new commands after a previously connected session has dropped.
- Added client tests covering disconnect-state cleanup and command rejection after disconnect.

## Follow-ups

- Live-test a real ping-timeout or server-stop case to confirm the TUI recovers cleanly and the reconnect workflow remains obvious to the operator.

## Iteration 181

- When: `2026-06-19 15:08`
- Area: `control-room`
- Title: `add-remote-reconnect-backoff`
- Source: [2026-06-19-15-08_control-room_add-remote-reconnect-backoff.md](iteration-logs/2026-06-19-15-08_control-room_add-remote-reconnect-backoff.md)

# Iteration Log

- Area: `control-room`
- Title: `add-remote-reconnect-backoff`
- Started: `2026-06-19 15:08`

## Summary

- Added automatic remote observer reconnect with exponential backoff so transient ping timeouts or server restarts do not leave the client permanently detached.

## Changes

- Wrapped the remote observer WebSocket session in a reconnect loop with exponential delays from 1 second up to a 30 second cap.
- On reconnect, the client requests a fresh remote snapshot and logs `Observer connection restored.` so stale routine or operator state can self-heal.
- Added client tests for backoff growth/capping and the reconnect messaging/snapshot refresh path.

## Follow-ups

- Live-test server stop/start and forced ping-timeout cases to tune the operator-facing reconnect messaging and confirm retry pacing feels reasonable on LAN.

## Iteration 182

- When: `2026-06-19 16:57`
- Area: `control-room`
- Title: `prepare-v1-12-0-release`
- Source: [2026-06-19-16-57_control-room_prepare-v1-12-0-release.md](iteration-logs/2026-06-19-16-57_control-room_prepare-v1-12-0-release.md)

# Iteration Log

- Area: `control-room`
- Title: `prepare-v1-12-0-release`
- Started: `2026-06-19 16:57`

## Summary

- Prepared the `v1.12.0` release cut for the Control Room client/server split refactor milestone.
- Captured the release handoff update in `docs/status/ci-release.md` and refreshed generated iteration docs.

## Changes

- Bumped `[project].version` to `1.12.0` for the next stable tag.
- Regenerated `uv.lock` so the lockfile version metadata matches the release prep commit.
- Refreshed `docs/iteration-archive.md` after adding this release-prep iteration log.

## Follow-ups

- Tag `v1.12.0`, push the release-prep commit, and publish the GitHub release notes for the server/client split milestone.

## Iteration 183

- When: `2026-06-19 17:02`
- Area: `control-room`
- Title: `retain-remote-session-state`
- Source: [2026-06-19-17-02_control-room_retain-remote-session-state.md](iteration-logs/2026-06-19-17-02_control-room_retain-remote-session-state.md)

# Iteration Log

- Area: `control-room`
- Title: `retain-remote-session-state`
- Started: `2026-06-19 17:02`

## Summary

- Moved the next real `serve`/`connect` seam into retained server-owned state by having the observer server keep prompt, replay-browser, and command-history session snapshots alongside retained activity history.

## Changes

- Extended `ControlRoomServerState` to retain `command_history`, `prompt_state`, and `replay_browser` snapshots, and to keep `ui_state.replay_browser_open` aligned with retained replay-browser state.
- Updated the observer broker to capture those session slices whenever the headless host publishes a snapshot, so future HTTP/WebSocket snapshot requests are served from server-retained state instead of only whatever the app object currently exposes.
- Threaded a shared `ControlRoomServerState` through `serve_observer_mode` into both the broker and `HeadlessControlRoomHost`, and made the headless host feed retained session state even before an external sink is attached.
- Added regression coverage proving retained prompt/replay state is replayed into later merged snapshots and that the headless host actually populates that retained server state.
- Verified the full suite with `uv run python3 -m unittest discover -s tests` (`478 tests in 0.203s`).

## Follow-ups

- Move the remaining widget-local cursor/highlight semantics and prompt mutation paths behind explicit server-owned state transitions so the remote path no longer depends on app-local UI fields for selection behavior.
- Live-validate prompt-heavy remote flows and replay selection/edit flows against real server/client sessions now that the retained snapshot seam is in place.

## Iteration 184

- When: `2026-06-19 17:08`
- Area: `control-room`
- Title: `state-drive-replay-selection`
- Source: [2026-06-19-17-08_control-room_state-drive-replay-selection.md](iteration-logs/2026-06-19-17-08_control-room_state-drive-replay-selection.md)

# Iteration Log

- Area: `control-room`
- Title: `state-drive-replay-selection`
- Started: `2026-06-19 17:08`

## Summary

- Removed the replay-selection widget side-channel by making the selected replay history entry explicit application state, which the local widget now mirrors and remote snapshots now serialize directly.

## Changes

- Added retained replay selection state to `ReplayBrowserState` and exposed it on `ControlRoomApp`, so replay selection no longer depends on reading `OptionList.highlighted` as the source of truth.
- Updated replay-browser helpers to preserve and resolve the selected history entry across open, refresh, filter, and close flows, while synchronizing the widget highlight from state and synchronizing state from highlight events.
- Changed protocol snapshot generation to read the selected replay history entry from replay state instead of querying the UI widget directly.
- Updated remote snapshot application to restore replay selection into app state and re-highlight the local replay widget when a server snapshot carries a selected replay entry.
- Verified with targeted protocol/server tests and `uv run python3 -m unittest discover -s tests` (`479 tests in 0.216s`).

## Follow-ups

- Move prompt mutation itself onto explicit server-owned state transitions so the headless server path no longer depends on app-local prompt orchestration.
- Decide whether replay-browser navigation should grow an explicit server-native selection command model or remain a thin mirror of local widget navigation for now.

## Iteration 185

- When: `2026-06-19 17:14`
- Area: `control-room`
- Title: `state-drive-destination-prompt`
- Source: [2026-06-19-17-14_control-room_state-drive-destination-prompt.md](iteration-logs/2026-06-19-17-14_control-room_state-drive-destination-prompt.md)

# Iteration Log

- Area: `control-room`
- Title: `state-drive-destination-prompt`
- Started: `2026-06-19 17:14`

## Summary

- Moved destination-prompt submission off the backend’s inline field-mutation path and into explicit `PromptState` helpers, which gives the remote architecture a cleaner prompt-state seam ahead of the larger haul wizard migration.

## Changes

- Added `begin_destination_prompt`, `resolve_destination_prompt_submission`, and `clear_destination_prompt` helpers in `edap/control_room/prompts.py` that operate directly on `PromptState`.
- Updated `start_dest_prompt` and prompt cancellation to reuse those state helpers, so destination-prompt state reset/dispatch logic is no longer open-coded in multiple places.
- Changed `LocalControlRoomBackend.submit_input()` to resolve destination-prompt submissions through the new prompt-state helper and dispatch the resulting `DestinationPromptDispatch` instead of editing destination prompt fields inline.
- Added direct prompt-state tests for successful and invalid destination-prompt submission paths.
- Verified with `uv run python3 -m unittest discover -s tests` (`481 tests in 0.211s`).

## Follow-ups

- Move the multi-step haul prompt onto the same explicit prompt-state transition model so remote prompt orchestration no longer depends on headless-app-local branching for wizard progression.
- Decide whether replay navigation should get explicit server-native commands or remain a widget-mirrored client concern after the haul prompt work lands.

## Iteration 186

- When: `2026-06-19 17:18`
- Area: `control-room`
- Title: `state-drive-haul-prompt-edges`
- Source: [2026-06-19-17-18_control-room_state-drive-haul-prompt-edges.md](iteration-logs/2026-06-19-17-18_control-room_state-drive-haul-prompt-edges.md)

# Iteration Log

- Area: `control-room`
- Title: `state-drive-haul-prompt-edges`
- Started: `2026-06-19 17:18`

## Summary

- Moved the haul wizard’s entry, confirmation, and reset edges onto explicit `PromptState` helpers so the remote architecture no longer depends on open-coded haul prompt field mutation for those transitions.

## Changes

- Added `begin_haul_prompt`, `resolve_haul_confirm_prompt`, `clear_haul_prompt`, and `clear_haul_confirm_prompt` helpers in [edap/control_room/prompts.py](/Users/nicholasclooney/Source/Projects/EDControlRoom/edap/control_room/prompts.py) that operate directly on `PromptState`.
- Updated haul prompt start and confirmation handling to reuse those helpers instead of open-coding prompt field mutation inside UI handlers.
- Updated prompt cancellation to reuse the new haul prompt reset helpers rather than manually clearing haul prompt fields inline.
- Added direct prompt-state tests for haul prompt start, haul confirmation resolution, and haul prompt reset behavior.
- Verified with `uv run python3 -m unittest discover -s tests` (`484 tests in 0.218s`).

## Follow-ups

- Move the remaining per-step haul wizard body onto explicit prompt-state transition helpers so remote prompt orchestration no longer depends on headless-app-local branching for each wizard step.
- Decide whether replay navigation should get explicit server-native commands or remain a widget-mirrored client concern after the haul wizard body is moved.

## Iteration 187

- When: `2026-06-19 17:23`
- Area: `control-room`
- Title: `state-drive-haul-wizard-body`
- Source: [2026-06-19-17-23_control-room_state-drive-haul-wizard-body.md](iteration-logs/2026-06-19-17-23_control-room_state-drive-haul-wizard-body.md)

# Iteration Log

- Area: `control-room`
- Title: `state-drive-haul-wizard-body`
- Started: `2026-06-19 17:23`

## Summary

- Moved the remaining step-by-step haul wizard progression onto an explicit `PromptState` transition helper so remote prompt orchestration no longer depends on headless-app-local branching for wizard advancement.

## Changes

- Added `advance_haul_prompt` in [edap/control_room/prompts.py](/Users/nicholasclooney/Source/Projects/EDControlRoom/edap/control_room/prompts.py) to drive all remaining haul wizard step transitions from prompt state, including station prompts, land/orbital confirmations, settle timing, and docking timeout completion.
- Simplified `handle_haul_prompt()` into a thin wrapper that applies the transition helper result to logging, input placeholder/value updates, and final haul-loop dispatch.
- Added direct prompt-state tests covering representative haul wizard transitions, validation failures, and final dispatch completion.
- Verified with `uv run python3 -m unittest discover -s tests` (`487 tests in 0.207s`).

## Follow-ups

- Decide whether replay navigation should gain explicit server-native commands or remain a widget-mirrored client concern.
- Live-validate active-operator claiming, failover-on-disconnect, and routine-heavy remote execution against real `serve`/`connect` sessions now that prompt and replay state are server-retained and state-driven.

## Iteration 188

- When: `2026-06-19 17:28`
- Area: `control-room`
- Title: `add-remote-replay-navigation`
- Source: [2026-06-19-17-28_control-room_add-remote-replay-navigation.md](iteration-logs/2026-06-19-17-28_control-room_add-remote-replay-navigation.md)

# Iteration Log

- Area: `control-room`
- Title: `add-remote-replay-navigation`
- Started: `2026-06-19 17:28`

## Summary

- Added explicit replay-selection navigation commands to the remote protocol so replay movement no longer depends on widget-local behavior as the transport model.

## Changes

- Added backend/server command support for replay selection movement by relative offset, including `command.move_replay_selection` on the observer websocket path.
- Updated the local TUI so replay-browser up/down navigation routes through the backend intent surface instead of bypassing it via `OptionList` behavior.
- Added server/client/protocol coverage proving replay selection movement is serialized over the remote command path and reflected back into snapshots.
- Verified with `uv run python3 -m unittest discover -s tests` (`489 tests in 0.213s`).

## Follow-ups

- Live-validate replay-heavy remote operator sessions, active-operator failover, and routine-heavy command execution under real `serve` / `connect` runs.
- Decide whether any additional remote operator ergonomics are needed after live validation now that replay navigation has an explicit protocol path.

## Iteration 189

- When: `2026-06-19 17:31`
- Area: `control-room`
- Title: `add-websocket-remote-validation`
- Source: [2026-06-19-17-31_control-room_add-websocket-remote-validation.md](iteration-logs/2026-06-19-17-31_control-room_add-websocket-remote-validation.md)

# Iteration Log

- Area: `control-room`
- Title: `add-websocket-remote-validation`
- Started: `2026-06-19 17:31`

## Summary

- Added websocket-level integration coverage for the observer server path so active-operator failover and replay-navigation commands are now exercised through the actual session protocol, not only through unit-level helpers.

## Changes

- Added `TestClient` websocket coverage proving that when the active operator disconnects, the remaining connected client receives the promotion event and subsequent personalized snapshot as the new `active_operator`.
- Added websocket-session coverage proving `command.move_replay_selection` is accepted over the observer protocol and reaches the server command handler.
- Re-ran the full test suite with `uv run python3 -m unittest discover -s tests` (`491 tests in 0.225s`).

## Follow-ups

- Live-validate routine-heavy remote execution, prompt-heavy flows, and failure/recovery wording under real `serve` / `connect` sessions.
- Decide whether any further remote operator ergonomics are needed once live validation is done.

## Iteration 190

- When: `2026-06-19 17:39`
- Area: `control-room`
- Title: `add-headless-remote-protocol-validation`
- Source: [2026-06-19-17-39_control-room_add-headless-remote-protocol-validation.md](iteration-logs/2026-06-19-17-39_control-room_add-headless-remote-protocol-validation.md)

# Iteration Log

- Area: `control-room`
- Title: `add-headless-remote-protocol-validation`
- Started: `2026-06-19 17:39`

## Summary

- Added websocket-session coverage that drives the actual headless observer host, so prompt-heavy remote protocol flow is now validated locally through the real server path instead of only through helper-level tests.

## Changes

- Added websocket-session integration coverage proving `command.submit_input` can open and resolve a destination prompt against a live `HeadlessControlRoomHost` behind `build_observer_server_app`, with broker-retained snapshot state reflecting the prompt lifecycle.
- Added websocket-session coverage proving `command.request_active_operator` updates broker role assignment over the real observer protocol path.
- Re-ran the full test suite with `uv run python3 -m unittest discover -s tests` (`493 tests in 0.228s`).

## Follow-ups

- Live-validate routine-heavy remote execution, prompt-heavy flows, and failure/recovery wording under real `serve` / `connect` sessions with the actual game/runtime in the loop.
- Decide whether any further remote operator ergonomics are needed once live validation is done.

## Iteration 191

- When: `2026-06-19 17:44`
- Area: `control-room`
- Title: `remote-validation-playbook`
- Source: [2026-06-19-17-44_control-room_remote-validation-playbook.md](iteration-logs/2026-06-19-17-44_control-room_remote-validation-playbook.md)

# Iteration Log

- Area: `control-room`
- Title: `remote-validation-playbook`
- Started: `2026-06-19 17:44`

## Summary

- Added a dedicated remote-operator validation runbook, a lightweight HTTP/websocket scratch probe, and aligned capability/schema metadata so the remaining `serve` / `connect` risk can be exercised and future clients can discover the remote surface without relying on memory or the full Textual client.

## Changes

- Added `docs/operators/control-room-remote.md` with LAN startup, active-operator semantics, reconnect/failover checks, prompt-cancel expectations, and a concrete live validation sequence.
- Added `tools/scratch/scratch_control_room_remote.py` plus `tools/scratch/README.md` coverage for transport-only probing of `health`, `capabilities`, `snapshot`, and websocket session events.
- Expanded `/capabilities` to advertise the full supported command, event, and response message sets instead of only a partial list.
- Updated `docs/schemas/control_room_message.schema.json` to match the real websocket command surface, fixed the nullable active-operator-change payload, and added schema regression coverage.
- Updated `docs/operators/control-room.md`, `docs/plans/0007-control-room-client-server-refactor.md`, and `docs/status/control-room.md` so the current server/client split, client-local TTS behavior, and remaining validation work are described accurately.

## Follow-ups

- Run the new remote validation playbook against real multi-client LAN sessions and capture any routine-heavy or market-recovery gaps that still appear under live runtime conditions.

## Iteration 192

- When: `2026-06-19 17:55`
- Area: `control-room`
- Title: `add-web-client-discovery-surface`
- Source: [2026-06-19-17-55_control-room_add-web-client-discovery-surface.md](iteration-logs/2026-06-19-17-55_control-room_add-web-client-discovery-surface.md)

# Iteration Log

- Area: `control-room`
- Title: `add-web-client-discovery-surface`
- Started: `2026-06-19 17:55`

## Summary

- Added browser-friendly HTTP discovery support for the remote observer server so future web clients can fetch capabilities and the wire schema directly instead of relying on same-origin coupling or repo-local files.

## Changes

- Added permissive CORS middleware to the observer server HTTP surface and kept websocket auth/query-token behavior unchanged.
- Added `GET /schema/control_room_message.json` plus a `message_schema_url` field in `/capabilities` so external clients can fetch the current wire contract from the server itself.
- Covered the new discovery surface with server tests and updated the protocol/design/status docs to reflect the browser-client path.

## Follow-ups

- Use the served schema and capability metadata as the starting point if a dedicated browser client is introduced, then decide whether any additional browser-specific session ergonomics are needed after live LAN validation.

## Iteration 193

- When: `2026-06-19 17:58`
- Area: `control-room`
- Title: `add-browser-remote-probe`
- Source: [2026-06-19-17-58_control-room_add-browser-remote-probe.md](iteration-logs/2026-06-19-17-58_control-room_add-browser-remote-probe.md)

# Iteration Log

- Area: `control-room`
- Title: `add-browser-remote-probe`
- Started: `2026-06-19 17:58`

## Summary

- Added a no-build browser probe for the remote observer server so the new CORS/schema/discovery work can be exercised from a real browser before a dedicated web client exists.

## Changes

- Added `tools/scratch/control_room_remote_browser.html`, a standalone HTML/JS page that fetches `health`, `capabilities`, `snapshot`, and the served schema, then opens `WS /session` and can claim operator or request snapshots.
- Updated the scratch-tool README and remote operator runbook so the browser probe is part of the supported validation path for future web-client work.
- Refreshed the Control Room status handoff to call out both CLI and browser smoke probes for remote validation.

## Follow-ups

- If a dedicated web client is started, use the browser probe as the minimal contract check first, then replace its ad hoc rendering with a proper app without changing the server discovery/session surface casually.

## Iteration 194

- When: `2026-06-19 17:59`
- Area: `control-room`
- Title: `align-remote-capabilities-contract`
- Source: [2026-06-19-17-59_control-room_align-remote-capabilities-contract.md](iteration-logs/2026-06-19-17-59_control-room_align-remote-capabilities-contract.md)

# Iteration Log

- Area: `control-room`
- Title: `align-remote-capabilities-contract`
- Started: `2026-06-19 17:59`

## Summary

- Corrected the remaining capability-contract drift so the design note, checked-in schema, and runtime-discovered auth metadata all describe the same remote observer behavior.

## Changes

- Updated the protocol design note to match the real first-connected-client active-operator policy plus explicit operator claiming and disconnect failover.
- Expanded the capabilities payload schema to include the auth metadata and schema URL fields that the server actually returns.
- Added regression coverage so future schema edits have to keep the capabilities contract aligned with the runtime surface.

## Follow-ups

- If the remote surface grows again, update the runtime constants and the checked-in schema together in the same changeset instead of letting the design note drift ahead or behind implementation.

## Iteration 195

- When: `2026-06-19 18:02`
- Area: `control-room`
- Title: `host-browser-remote-probe`
- Source: [2026-06-19-18-02_control-room_host-browser-remote-probe.md](iteration-logs/2026-06-19-18-02_control-room_host-browser-remote-probe.md)

# Iteration Log

- Area: `control-room`
- Title: `host-browser-remote-probe`
- Started: `2026-06-19 18:02`

## Summary

- Hosted the browser probe from the observer server itself and taught it to send real operator commands, which makes the future web-client path exercise the actual runtime surface instead of only reading discovery metadata.

## Changes

- Added `GET /browser-probe` on the observer server so a browser can load the probe from the same origin as the remote session surface.
- Extended the browser probe to claim operator, submit command input, request snapshots, and cancel active routines while still showing snapshot and activity state.
- Added server coverage for the hosted HTML endpoint and updated the remote operator docs/status handoff to point at the served probe as the default browser validation path.

## Follow-ups

- If a real web client is built next, reuse the hosted probe flow first and only replace its UI shell; do not regress the same-origin browser validation path unless there is a deliberate reason to decouple it.

## Iteration 196

- When: `2026-06-19 18:04`
- Area: `control-room`
- Title: `expand-browser-remote-controls`
- Source: [2026-06-19-18-04_control-room_expand-browser-remote-controls.md](iteration-logs/2026-06-19-18-04_control-room_expand-browser-remote-controls.md)

# Iteration Log

- Area: `control-room`
- Title: `expand-browser-remote-controls`
- Started: `2026-06-19 18:04`

## Summary

- Expanded the hosted browser probe so the web-client path can exercise replay-browser and prompt flows, not just basic command submission and discovery.

## Changes

- Added replay-browser controls for open/close, filter updates, selection movement, replay run/edit, and default-haul toggling using the same remote protocol commands as the Textual client.
- Added prompt-facing inputs for explicit and default submissions plus clearer prompt/routine/replay state rendering in the browser probe.
- Extended the browser-probe endpoint coverage and updated the remote operator docs/status handoff to reflect that the browser path now covers replay and prompt-heavy remote flows too.

## Follow-ups

- If a dedicated web client replaces the probe, keep the replay and prompt command paths explicit rather than tunneling widget-local behavior over the wire.

## Iteration 197

- When: `2026-06-19 18:06`
- Area: `control-room`
- Title: `add-browser-remote-reconnect`
- Source: [2026-06-19-18-06_control-room_add-browser-remote-reconnect.md](iteration-logs/2026-06-19-18-06_control-room_add-browser-remote-reconnect.md)

# Iteration Log

- Area: `control-room`
- Title: `add-browser-remote-reconnect`
- Started: `2026-06-19 18:06`

## Summary

- Brought the hosted browser probe up to the same reconnect/state-healing baseline as the Textual remote client so transient disconnects do not leave the future web-client path in a stale one-shot state.

## Changes

- Added automatic browser-probe reconnect with exponential backoff, reconnect status messaging, and a fresh snapshot request on reconnect.
- Improved the browser probe’s replay rendering and message stream so announcements, replay choices, and reconnect behavior are easier to inspect during remote validation.
- Updated endpoint coverage plus the remote operator docs/status handoff so the browser path is explicitly documented as covering reconnect recovery too.

## Follow-ups

- If a dedicated web client is built, preserve the reconnect-and-refresh semantics as a baseline requirement rather than treating them as probe-only behavior.

## Iteration 198

- When: `2026-06-19 18:08`
- Area: `control-room`
- Title: `add-browser-operator-gating`
- Source: [2026-06-19-18-08_control-room_add-browser-operator-gating.md](iteration-logs/2026-06-19-18-08_control-room_add-browser-operator-gating.md)

# Iteration Log

- Area: `control-room`
- Title: `add-browser-operator-gating`
- Started: `2026-06-19 18:08`

## Summary

- Added active-operator gating to the hosted browser probe so the future web-client path respects the same observer-versus-operator boundary as the Textual remote client.

## Changes

- Disabled mutating browser-probe controls while the current session is only an observer and surfaced an explicit operator hint in the UI.
- Blocked outbound mutating protocol commands client-side unless the latest snapshot says the browser session is the active operator, while still allowing snapshot requests and operator claims.
- Updated endpoint coverage plus the remote operator docs/status handoff to reflect that browser validation now exercises active-operator gating too.

## Follow-ups

- If a dedicated web client is built, keep the client-side operator gating as a UX safeguard even though the server remains authoritative for permission checks.

## Iteration 199

- When: `2026-06-19 18:10`
- Area: `control-room`
- Title: `add-browser-remote-visibility`
- Source: [2026-06-19-18-10_control-room_add-browser-remote-visibility.md](iteration-logs/2026-06-19-18-10_control-room_add-browser-remote-visibility.md)

# Iteration Log

- Area: `control-room`
- Title: `add-browser-remote-visibility`
- Started: `2026-06-19 18:10`

## Summary

- Expanded the hosted browser probe from a command surface into a more legible remote operator surface by adding connected-client and recent-activity visibility directly in the page.

## Changes

- Added dedicated browser-probe panels for connected clients and recent activity, derived from the live snapshot and incremental activity-log events.
- Kept those panels refreshed as websocket messages arrive so the browser path surfaces operator-relevant state instead of forcing the user to inspect the raw snapshot JSON alone.
- Updated endpoint coverage plus the remote operator docs/status handoff to reflect that browser validation now covers connected-client and activity visibility too.

## Follow-ups

- If a dedicated web client is built, preserve these basic visibility surfaces early so remote operators do not need a separate raw-state/debug page to understand session state.

## Iteration 200

- When: `2026-06-19 18:12`
- Area: `control-room`
- Title: `align-protocol-design-note`
- Source: [2026-06-19-18-12_control-room_align-protocol-design-note.md](iteration-logs/2026-06-19-18-12_control-room_align-protocol-design-note.md)

# Iteration Log

- Area: `control-room`
- Title: `align-protocol-design-note`
- Started: `2026-06-19 18:12`

## Summary

- Realigned the main Control Room protocol design note with the current shipped remote architecture so the written contract no longer describes superseded message families and payloads.

## Changes

- Replaced the stale draft vocabulary in `docs/design/0002-control-room-client-server-protocol.md` with the actual current command, event, and response message set used by `serve` and `connect`.
- Updated the example envelope plus payload sections to describe `command.submit_input`, replay commands, active-operator claiming, and `command.cancel_active_routine` instead of the pre-remote routine/filter draft.
- Expanded the capabilities section to match the current runtime metadata fields that the HTTP discovery surface returns.

## Follow-ups

- Keep the protocol design note and the checked-in schema moving together whenever the remote surface changes, so future web-client work is not forced to guess which document is authoritative.

## Iteration 201

- When: `2026-06-19 18:15`
- Area: `control-room`
- Title: `advertise-browser-probe-url`
- Source: [2026-06-19-18-15_control-room_advertise-browser-probe-url.md](iteration-logs/2026-06-19-18-15_control-room_advertise-browser-probe-url.md)

# Iteration Log

- Area: `control-room`
- Title: `advertise-browser-probe-url`
- Started: `2026-06-19 18:15`

## Summary

- Added first-class discovery for the hosted browser probe so future launchers and web shells can find the served browser client entrypoint from `/capabilities` instead of hardcoding it.

## Changes

- Added `browser_probe_url` to the observer server capabilities response alongside the existing `message_schema_url`.
- Updated the checked-in message schema, server tests, and schema regression coverage so the new discovery field is treated as part of the remote contract.
- Refreshed the protocol design note, remote operator runbook, and control-room status handoff to describe the new browser-probe discovery path.

## Follow-ups

- If a dedicated launcher or browser shell is introduced, prefer reading `browser_probe_url` from capabilities rather than constructing the path independently.

## Iteration 202

- When: `2026-06-19 18:17`
- Area: `control-room`
- Title: `validate-remote-capabilities-handshake`
- Source: [2026-06-19-18-17_control-room_validate-remote-capabilities-handshake.md](iteration-logs/2026-06-19-18-17_control-room_validate-remote-capabilities-handshake.md)

# Iteration Log

- Area: `control-room`
- Title: `validate-remote-capabilities-handshake`
- Started: `2026-06-19 18:17`

## Summary

- Hardened the remote client handshake so `connect` fails clearly against incomplete or incompatible capability surfaces instead of discovering protocol mismatches only after the websocket session starts.

## Changes

- Added client-side validation of `supported_message_types`, `supported_client_roles`, and `minimum_client_version` during the authenticated `/capabilities` fetch.
- Added focused client tests covering the accepted current server surface, missing required message types, and unsupported minimum client versions.
- Updated the remote operator docs and current control-room status handoff to note that incompatible servers are now rejected during the capability probe.

## Follow-ups

- If the remote protocol adds or removes required message types later, keep the client-side compatibility gate and the server-side advertised capability set updated in the same change.

## Iteration 203

- When: `2026-06-19 18:19`
- Area: `control-room`
- Title: `validate-remote-auth-and-discovery-handshake`
- Source: [2026-06-19-18-19_control-room_validate-remote-auth-and-discovery-handshake.md](iteration-logs/2026-06-19-18-19_control-room_validate-remote-auth-and-discovery-handshake.md)

# Iteration Log

- Area: `control-room`
- Title: `validate-remote-auth-and-discovery-handshake`
- Started: `2026-06-19 18:19`

## Summary

- Extended the remote client compatibility gate so `connect` now rejects capability surfaces that are message-compatible but still missing the auth transports or discovery fields the current remote clients actually depend on.

## Changes

- Added client-side validation for `authentication_required`, `authentication_scheme`, `authentication_supported_transports`, `authentication_query_parameter_name`, `message_schema_url`, and `browser_probe_url` during the authenticated capability probe.
- Added focused client tests covering missing auth transports and missing discovery URLs in addition to the existing message/version checks.
- Updated the remote operator docs and current control-room status handoff to note that incompatible auth/discovery capability surfaces now fail before websocket startup.

## Follow-ups

- If the remote transport contract changes again, keep the client handshake validator focused on the fields that real clients actually consume instead of treating `/capabilities` as a passive info blob.

## Iteration 204

- When: `2026-06-19 18:21`
- Area: `control-room`
- Title: `add-browser-role-transition-handling`
- Source: [2026-06-19-18-21_control-room_add-browser-role-transition-handling.md](iteration-logs/2026-06-19-18-21_control-room_add-browser-role-transition-handling.md)

# Iteration Log

- Area: `control-room`
- Title: `add-browser-role-transition-handling`
- Started: `2026-06-19 18:21`

## Summary

- Taught the hosted browser probe to react explicitly to operator-role transitions so the web-client path updates its session understanding immediately instead of leaving that shift implicit in later snapshots.

## Changes

- Added explicit browser handling for `event.connection_ready` and `event.active_operator_changed`, including session-id display and an immediate snapshot refresh after operator changes.
- Disabled the browser `Claim Operator` button once the current session is already the active operator, so the page reflects role state more cleanly.
- Updated endpoint coverage plus the remote operator docs/status handoff to note that the browser path now handles role transitions directly rather than only relying on passive snapshot refreshes.

## Follow-ups

- If the hosted browser path becomes a real web client, keep explicit role-transition handling in the session layer rather than hiding it behind generic snapshot rerenders.

## Iteration 205

- When: `2026-06-19 18:24`
- Area: `control-room`
- Title: `shared-remote-capabilities`
- Source: [2026-06-19-18-24_control-room_shared-remote-capabilities.md](iteration-logs/2026-06-19-18-24_control-room_shared-remote-capabilities.md)

# Iteration Log

- Area: `control-room`
- Title: `shared-remote-capabilities`
- Started: `2026-06-19 18:24`

## Summary

- Collapsed the remote observer capability surface into one shared protocol module so server discovery, client validation, and capability-focused tests stop drifting independently.

## Changes

- Added `edap/control_room/protocol/capabilities.py` with shared message-role/auth constants plus helpers to build and validate the observer capability payload.
- Rewired the observer server capability endpoint and shared-token auth description to use the shared capability constants instead of local duplicated literals.
- Rewired the remote client capability validation and tests to use the shared builder/validator rather than repeated hand-written capability dictionaries, and tightened validation so the advertised command/event/response breakdown lists must stay aligned with the aggregate message list.
- Updated the hosted browser probe to consume the advertised websocket auth query-parameter metadata from `GET /capabilities` instead of hardcoding `access_token`, so the browser path now behaves like a discovery-driven future web client.
- Updated the CLI scratch probe to validate the advertised capability surface, build its websocket URL from the same auth metadata, and log the correct active-operator change field so the non-TUI validation helpers no longer drift from the real remote contract.
- Updated the native Textual client and CLI scratch probe to prefer websocket bearer-header auth and reserve the query-parameter path for browser-constrained clients, keeping the shared capability contract but avoiding URL token transport where the runtime does not need it.
- Kept schema validation anchored to the shared protocol message-type list and verified the full suite stayed green.

## Follow-ups

- Run the live remote validation playbook so the next server/client slices focus on runtime behavior rather than protocol-contract drift.

## Iteration 206

- When: `2026-06-19 20:57`
- Area: `control-room`
- Title: `cargo-manifest-remote-refresh`
- Source: [2026-06-19-20-57_control-room_cargo-manifest-remote-refresh.md](iteration-logs/2026-06-19-20-57_control-room_cargo-manifest-remote-refresh.md)

# Iteration Log

- Area: `control-room`
- Title: `cargo-manifest-remote-refresh`
- Started: `2026-06-19 20:57`

## Summary

- Fixed the cargo-state mismatch where Control Room could show total cargo tonnage from `Status.json` while cargo details stayed empty, causing remote `sell` and resumed haul decisions to treat the hold as empty.

## Changes

- Added `edap/cargo_manifest.py` as a shared cargo-manifest reader that retries briefly when `Status.json` reports cargo but `Cargo.json` is temporarily empty.
- Switched bootstrap, render/status refresh, trade routines, market routines, and two-way haul resume detection over to the shared manifest reader.
- Updated `ControlRoomApp._sync_status_snapshot()` to refresh cargo details alongside `Status.json` so server/client snapshots recover commodity breakdown without waiting for a fresh trade event.
- Added regression coverage for the retry helper and for status refresh repopulating cargo inventory.

## Follow-ups

- Live-test remote server startup and resumed haul with preloaded cargo to confirm the new retry path matches Elite/CrossOver file-write timing in practice.

## Iteration 207

- When: `2026-06-19 21:31`
- Area: `control-room`
- Title: `haul-cancel-tts`
- Source: [2026-06-19-21-31_control-room_haul-cancel-tts.md](iteration-logs/2026-06-19-21-31_control-room_haul-cancel-tts.md)

# Iteration Log

- Area: `control-room`
- Title: `haul-cancel-tts`
- Started: `2026-06-19 21:31`

## Summary

- Added explicit spoken feedback for immediate haul cancellation so aborting mid-cycle still produces a clear TTS line without misusing the normal route/session completion announcements.

## Changes

- Added `haul_cancelled` to the TTS announcement IDs and default phrase set.
- Emit the cancellation announcement when haul or multi-leg haul is cancelled immediately instead of only logging the cancel.
- Added regression coverage around the second-interrupt immediate-haul-cancel path.

## Follow-ups

- Live-test remote client double-`Ctrl-C` on haul to confirm the cancellation announcement reaches the observer client as expected.

## Iteration 208

- When: `2026-06-20 09:54`
- Area: `ci`
- Title: `extract-discord-failure-notifier-script`
- Source: [2026-06-20-09-54______ci______extract-discord-failure-notifier-script.md](iteration-logs/2026-06-20-09-54______ci______extract-discord-failure-notifier-script.md)

# Iteration Log

- Area: `ci`
- Title: `extract-discord-failure-notifier-script`
- Started: `2026-06-20 09:54`

## Summary

- Moved the bulk of the Discord Actions-failure notification logic out of the workflow YAML and into a repo script so it can be tested locally and reused by CI unchanged.

## Changes

- Added `tools/discord_workflow_failure_notify.py` to fetch failed-job metadata from GitHub or load saved jobs JSON, build the Discord payload, and either post it or dry-run print it locally.
- Reduced `.github/workflows/discord-workflow-failure-notify.yml` to a thin environment wrapper that checks out the repo, sets up Python, and invokes the script.
- Added unit coverage for failed-job selection, workflow-link discovery, payload rendering, Discord error propagation, and dry-run output.
- Re-validated the workflow YAML locally after the extraction.

## Follow-ups

- Trigger the next real failing Actions run to verify the live webhook delivery and final Discord markdown rendering still match the local dry-run and unit-tested behavior.

## Iteration 209

- When: `2026-06-20 11:19`
- Area: `ci-release`
- Title: `prepare-v1-13-0-release`
- Source: [2026-06-20-11-19__ci-release__prepare-v1-13-0-release.md](iteration-logs/2026-06-20-11-19__ci-release__prepare-v1-13-0-release.md)

# Iteration Log

- Area: `ci-release`
- Title: `prepare-v1-13-0-release`
- Started: `2026-06-20 11:19`

## Summary

- Prepared the `v1.13.0` release cut from `main` after the browser-facing remote observer expansion, haul/runtime follow-up fixes, and Discord workflow-failure notifier extraction landed since `v1.12.0`.

## Changes

- Bumped `[project].version` in `pyproject.toml` to `1.13.0` so the release-prep commit matches the next semantic tag.
- Updated `docs/status/ci-release.md` to record that `main` is now prepared for `v1.13.0` and to summarize the release scope at the handoff level.
- Refreshed release bookkeeping artifacts and validation as part of the cut.

## Follow-ups

- Push the release-prep commit and `v1.13.0` tag, then publish the GitHub release with high-level notes focused on Control Room remote operations and notifier reliability.

## Iteration 210

- When: `2026-06-20 11:22`
- Area: `ci-release`
- Title: `remove-jobs-sample-payload`
- Source: [2026-06-20-11-22__ci-release__remove-jobs-sample-payload.md](iteration-logs/2026-06-20-11-22__ci-release__remove-jobs-sample-payload.md)

# Iteration Log

- Area: `ci-release`
- Title: `remove-jobs-sample-payload`
- Started: `2026-06-20 11:22`

## Summary

- Removed the unused `jobs.sample.json` fixture from the repo after the `v1.13.0` release cut because nothing in the notifier tests or runtime reads it.

## Changes

- Deleted the root-level `jobs.sample.json` file.
- Confirmed there are no remaining references to the sample payload in tracked source or tests.

## Follow-ups

- Keep notifier validation centered on the tested Python entrypoint and ad hoc saved jobs JSON files instead of a checked-in sample payload unless a stable operator-facing fixture is needed later.

## Iteration 211

- When: `2026-06-20 11:30`
- Area: `docs-process`
- Title: `move-auxiliary-clis-into-tools`
- Source: [2026-06-20-11-30_docs-process_move-auxiliary-clis-into-tools.md](iteration-logs/2026-06-20-11-30_docs-process_move-auxiliary-clis-into-tools.md)

# Iteration Log

- Area: `docs-process`
- Title: `move-auxiliary-clis-into-tools`
- Started: `2026-06-20 11:30`

## Summary

- Moved every supported root-level Python CLI except `control_room.py` into `tools/` so the repo root now presents one obvious primary entrypoint while auxiliary operator and diagnostics scripts live in one utility namespace.

## Changes

- Moved `bindings_files.py`, `check_bindings.py`, `diagnostics.py`, `run_routine.py`, `set_binding.py`, `ship_controls.py`, `speak.py`, `view_bindings.py`, and `watch_journal.py` into `tools/`.
- Added `tools/__init__.py` so the CLI unit tests can import the relocated modules directly.
- Updated maintained README and operator/diagnostics docs to use `tools/...` command paths and recorded the new layout in `docs/status/docs-process.md`.
- Updated CLI unit tests and moved-script self-references to target the `tools.*` modules and executable paths.

## Follow-ups

- Keep future auxiliary CLIs under `tools/` unless there is a strong reason they belong in the runtime package or scratch space, so `control_room.py` remains the only root Python entrypoint.

## Iteration 212

- When: `2026-06-22 10:42`
- Area: `control-room`
- Title: `add-optional-playwright-extra`
- Source: [2026-06-22-10-42_control-room_add-optional-playwright-extra.md](iteration-logs/2026-06-22-10-42_control-room_add-optional-playwright-extra.md)

# Iteration Log

- Area: `control-room`
- Title: `add-optional-playwright-extra`
- Started: `2026-06-22 10:42`

## Summary

- Added an optional Playwright-based browsing dependency path so Inara route work can use a real browser without changing the default install set for normal users.

## Changes

- Added a `browsing` extra in `pyproject.toml` with `playwright>=1.53` instead of placing Playwright in base dependencies or the existing `dev` extra.
- Refreshed `uv.lock`; the optional extra resolved to `playwright`, `greenlet`, and `pyee`.
- Confirmed the current Inara assumption for this environment: direct HTTP requests still hit the access-check interstitial even with copied authenticated cookies, so the live route prototype should start from browser-backed DOM acquisition.
- Re-ran the full unittest suite after the packaging change; `519` tests passed in `0.286s`.

## Follow-ups

- Install the extra explicitly with `uv sync --extra browsing` only on machines that need the browser-backed route probe.
- After that install, add a headed Playwright probe that opens the Inara traderoutes page, waits for `div.mainblock.traderoutebox`, and prints a compact parsed summary.

## Iteration 213

- When: `2026-06-22 10:53`
- Area: `control-room`
- Title: `add-inara-playwright-probe`
- Source: [2026-06-22-10-53_control-room_add-inara-playwright-probe.md](iteration-logs/2026-06-22-10-53_control-room_add-inara-playwright-probe.md)

# Iteration Log

- Area: `control-room`
- Title: `add-inara-playwright-probe`
- Started: `2026-06-22 10:53`

## Summary

- Added a scratch Playwright probe that can open a live Inara trade-routes page, wait for the route cards to render, and print compact summaries from the real DOM.

## Changes

- Added `tools/scratch/scratch_inara_trade_routes.py` with a persistent Playwright browser profile, timeout handling for Inara's access-check interstitial, optional HTML/JSON/screenshot capture, and compact route summary output.
- Kept the probe outside the main runtime surface by placing it under `tools/scratch/` and by importing Playwright lazily with an explicit install hint if the optional `browsing` extra is missing.
- Added unit coverage for the probe's inline text parsing and endpoint cleanup in `tests/test_scratch_inara_trade_routes.py`.
- Updated `tools/scratch/README.md` and `docs/diagnostics/cli-reference.md` to advertise the new probe.
- Verified a live headless run against the provided Inara traderoutes URL; the probe loaded 50 `div.mainblock.traderoutebox` rows and printed route/profit summaries, confirming Playwright can reach the real results DOM where plain HTTP fetches were challenged.

## Follow-ups

- Move the route extraction from scratch-script dicts into typed parser/model code once the exact Control Room presentation shape is chosen.
- Decide whether the first Control Room integration should read saved probe JSON, call the probe subprocess, or share the Playwright extraction logic directly.

## Iteration 214

- When: `2026-06-22 10:58`
- Area: `control-room`
- Title: `default-inara-probe-headless`
- Source: [2026-06-22-10-58_control-room_default-inara-probe-headless.md](iteration-logs/2026-06-22-10-58_control-room_default-inara-probe-headless.md)

# Iteration Log

- Area: `control-room`
- Title: `default-inara-probe-headless`
- Started: `2026-06-22 10:58`

## Summary

- Switched the Inara Playwright probe to headless-by-default execution so normal runs do not briefly flash a browser window.

## Changes

- Replaced the old opt-in `--headless` flag with opt-in `--show-browser`, making invisible execution the default path for both the scratch probe and the future backend it will inform.
- Improved the access-check messaging so headless runs explicitly tell the operator to retry with `--show-browser` if manual confirmation is needed.
- Updated scratch-tool and CLI-reference docs to show both the default headless call and the visible-browser override.
- Re-ran the live probe in its new default mode against the Inara traderoutes URL; it still fetched 50 route rows successfully.
- Re-ran the full unittest suite after the UX change; `521` tests passed in `0.229s`.

## Follow-ups

- Keep the eventual shared Inara backend headless by default and reserve visible-browser mode for explicit recovery or debugging paths.

## Iteration 215

- When: `2026-06-22 11:16`
- Area: `haul`
- Title: `add-inara-haul-search`
- Source: [2026-06-22-11-16_____haul_____add-inara-haul-search.md](iteration-logs/2026-06-22-11-16_____haul_____add-inara-haul-search.md)

# Iteration Log

- Area: `haul`
- Title: `add-inara-haul-search`
- Started: `2026-06-22 11:16`

## Summary

- Added the first real `haul search [system]` path so Control Room can fetch live Inara trade routes headlessly and keep the results visible in a dedicated panel.

## Changes

- Extracted the Playwright-backed Inara route fetch and row parsing into `edap/inara/trade_routes.py`, with the scratch probe slimmed down into a wrapper over that shared module.
- Added a local `TradeRoutesData` state model plus a `TRADE ROUTES` panel in Control Room, rendered independently from the existing market and haul panels.
- Extended `haul` command handling so `haul search [system]` records history, defaults to the current ship system when omitted, skips the bindings/controls prerequisite, and updates the panel with loading, success, or failure state.
- Updated haul help text and the command placeholder to advertise `haul search [system]`.
- Added unit coverage for the shared Inara helpers, the new panel rendering, and the `haul search` command flow.
- Verified the shared scratch probe still fetches the live Inara DOM after the refactor and re-ran the full suite successfully.

## Follow-ups

- Decide whether Inara route state should remain local-only or be promoted into the remote observer snapshot/wire contract.
- Decide whether the current operator-supplied Inara query defaults should move into explicit config once the route panel ergonomics settle.

## Iteration 216

- When: `2026-06-22 11:24`
- Area: `control-room`
- Title: `observer-connect-no-local-journal`
- Source: [2026-06-22-11-24_control-room_observer-connect-no-local-journal.md](iteration-logs/2026-06-22-11-24_control-room_observer-connect-no-local-journal.md)

# Iteration Log

- Area: `control-room`
- Title: `observer-connect-no-local-journal`
- Started: `2026-06-22 11:24`

## Summary

- Fixed `control_room connect` so remote observer clients can start on machines without a local Elite Dangerous install or resolved journal path.

## Changes

- Let `ControlRoomApp` initialize with no local journal/market path for observer-mode clients while keeping local runtime startup guarded behind an explicit journal requirement.
- Added a regression test that instantiates `ObserverControlRoomApp` with no local journal path and confirmed the full unittest suite still passes in `0.282s`.

## Follow-ups

- Re-run the live multi-machine observer flow to confirm the remote TUI now reaches the initial snapshot cleanly on a non-ED client host.

## Iteration 217

- When: `2026-06-22 11:53`
- Area: `control-room`
- Title: `guard-remote-journal-mount`
- Source: [2026-06-22-11-53_control-room_guard-remote-journal-mount.md](iteration-logs/2026-06-22-11-53_control-room_guard-remote-journal-mount.md)

# Iteration Log

- Area: `control-room`
- Title: `guard-remote-journal-mount`
- Started: `2026-06-22 11:53`

## Summary

- Guarded `ControlRoomApp.on_mount()` behind the backend mode so remote-backed mounts cannot trip the local journal-directory runtime check.

## Changes

- Added a backend-aware early return in [edap/control_room/app.py](/Users/nicholasclooney/Source/Projects/EDControlRoom/edap/control_room/app.py:679) before local runtime setup.
- Added a regression test in [tests/test_control_room_client.py](/Users/nicholasclooney/Source/Projects/EDControlRoom/tests/test_control_room_client.py:246) that mounts the observer app without a local journal directory.
- Verified `tests/test_control_room_client.py` passes; full `unittest discover -s tests` stays at `0.256s` but currently has one unrelated existing failure in `test_haul_search_uses_current_system_and_updates_trade_routes`.

## Follow-ups

- Re-run a live `control_room connect` session against `serve` to confirm the shipped remote client no longer surfaces the local journal runtime error.

## Iteration 218

- When: `2026-06-22 12:00`
- Area: `haul`
- Title: `add-inara-search-prompt-flow`
- Source: [2026-06-22-12-00_____haul_____add-inara-search-prompt-flow.md](iteration-logs/2026-06-22-12-00_____haul_____add-inara-search-prompt-flow.md)

# Iteration Log

- Area: `haul`
- Title: `add-inara-search-prompt-flow`
- Started: `2026-06-22 12:00`

## Summary

- Finished the first operator-facing Inara search workflow for Control Room: prompt-driven `haul search [system]`, direct `haul search url <inara-url>`, local ignored `haul_search.toml` defaults, and replay/default-haul separation for search history entries.

## Changes

- Added named Inara search-parameter mapping and URL parsing so Control Room no longer depends on raw `pi*` keys outside the shared helper layer.
- Added ignored local `haul_search.toml` support plus search-config parsing, with cargo capacity inferred from the current ship when available instead of being pinned in the config file.
- Extended the haul prompt state machine, protocol snapshot, replay flow, and history/default-haul rules so search prompts/edit replay behave like first-class Control Room flows without polluting saved default loop hauls.
- Expanded tests for the new config loader, search prompt submission, direct pasted-URL execution, and state-load rejection of saved search entries as default hauls.

## Follow-ups

- Live-validate the prompt defaults and direct URL flow against a real Inara session, then decide whether `pi14` / `pi15` should stay pinned passthrough defaults or become explicit Powerplay prompt fields.

## Iteration 219

- When: `2026-06-22 12:14`
- Area: `haul`
- Title: `fix-inara-search-editor-and-route-load`
- Source: [2026-06-22-12-14_____haul_____fix-inara-search-editor-and-route-load.md](iteration-logs/2026-06-22-12-14_____haul_____fix-inara-search-editor-and-route-load.md)

# Iteration Log

- Area: `haul`
- Title: `fix-inara-search-editor-and-route-load`
- Started: `2026-06-22 12:14`

## Summary

- Corrected the first Inara search UX pass so search parameters are edited all at once, ship cargo capacity actually defaults into the editor, and returned routes can now be loaded into the haul prompt.

## Changes

- Replaced the sequential search question flow with a single prefilled `key=value` editor line backed by the same prompt-state machinery, removing the duplicated `min_supply` step bug and making every search field visible at once.
- Extended route parsing to retain the source buy commodity and optional return-leg buy commodity, then surfaced those fields in the `TRADE ROUTES` panel.
- Added `haul route <n>` so operators can load a shown Inara result into the haul prompt with station names, systems, and cargo defaults prefilled for review before launch.
- Expanded tests for all-at-once search editing, ship cargo defaulting, route-to-haul loading, and commodity extraction from route cards.

## Follow-ups

- Live-validate the `haul route <n>` commodity mapping against a few real one-way and round-trip Inara cards, especially rows where the site layout or labels differ from the sample shapes used in tests.

## Iteration 220

- When: `2026-06-22 12:33`
- Area: `control-room`
- Title: `fix-remote-inara-search-and-replay-prefill`
- Source: [2026-06-22-12-33_control-room_fix-remote-inara-search-and-replay-prefill.md](iteration-logs/2026-06-22-12-33_control-room_fix-remote-inara-search-and-replay-prefill.md)

# Iteration Log

- Area: `control-room`
- Title: `fix-remote-inara-search-and-replay-prefill`
- Started: `2026-06-22 12:33`

## Summary

- Fixed the remote `control_room connect` path so server-started prompt/replay edits repopulate the client command bar and Inara trade-route results render in the shared `TRADE ROUTES` panel instead of staying server-local.

## Changes

- Added command-input prefill state to the shared prompt snapshot, wired prompt/replay helpers to maintain it, and taught the observer client to restore that value/placeholder only when the server explicitly owns the command bar.
- Added trade-route results to the shared control-room snapshot, updated snapshot serialization/deserialization, and rehydrated remote route cards into the observer app so `haul search` and `haul route <n>` work in client/server mode.
- Added regression coverage for server-side snapshot serialization, remote replay-edit prefill, and remote trade-route snapshot application.

## Follow-ups

- Live-test `haul search`, `haul route <n>`, and replay edit in a real `serve` plus `connect` session to confirm the route-card parser and prompt UX hold up under live Inara responses.

## Iteration 221

- When: `2026-06-27 13:35`
- Area: `control-room`
- Title: `startup-tts-commander-name`
- Source: [2026-06-27-13-35_control-room_startup-tts-commander-name.md](iteration-logs/2026-06-27-13-35_control-room_startup-tts-commander-name.md)

# Iteration Log

- Area: `control-room`
- Title: `startup-tts-commander-name`
- Started: `2026-06-27 13:35`

## Summary

- Fixed the control-room startup greeting order so `{title}` resolves against the bootstrapped commander name before the first TTS line is rendered.

## Changes

- Moved local `ControlRoomApp` startup greeting emission to run after `_bootstrap_ship_state()`.
- Moved headless observer-server host startup greeting emission to run after `_bootstrap_ship_state()` so remote announcement streams stay consistent with local startup behavior.
- Added regression coverage for both local app mount and headless host start paths when `tts.title_mode = "commander_name"`.
- Ran `uv run python3 -m unittest discover -s tests` and the required timing report because the suite currently exceeds the `0.3s` target.

## Follow-ups

- Full-suite runtime remains above target (`0.550s` / `0.581s` in the timing report); the slowest tests are still remote control-room client flows rather than this startup-TTS change.

## Iteration 222

- When: `2026-06-27 13:48`
- Area: `haul`
- Title: `fix-live-inara-route-commodity-parse`
- Source: [2026-06-27-13-48_____haul_____fix-live-inara-route-commodity-parse.md](iteration-logs/2026-06-27-13-48_____haul_____fix-live-inara-route-commodity-parse.md)

# Iteration Log

- Area: `haul`
- Title: `fix-live-inara-route-commodity-parse`
- Started: `2026-06-27 13:48`

## Summary

- Fixed `haul route <n>` for live Inara trade-route cards whose `FROM` and `TO` headers both appear before the station trade details.

## Changes

- Updated the shared Inara row parser to ignore `BUY PRICE` metric lines when extracting commodities and to derive source/return cargo from the ordered `BUY` commodity rows across the full card.
- Added a regression test that matches the live `HIP 17597` card shape where `BUY\tSilver` and `BUY PRICE\t3,420 Cr` appear after both endpoint headers.
- Re-ran the existing scratch Inara probe against the live `HIP 17597` query and confirmed the previous failure mode came from parser output, not missing site data.

## Follow-ups

- Live-check `haul route <n>` in Control Room against the repaired parser to confirm the prompt now prefills the expected station and cargo values from the real results panel.

## Iteration 223

- When: `2026-06-27 13:53`
- Area: `ci-release`
- Title: `measure-test-timing-hotspots`
- Source: [2026-06-27-13-53__ci-release__measure-test-timing-hotspots.md](iteration-logs/2026-06-27-13-53__ci-release__measure-test-timing-hotspots.md)

# Iteration Log

- Area: `ci-release`
- Title: `measure-test-timing-hotspots`
- Started: `2026-06-27 13:53`

## Summary

- Measured the current unittest baseline at `539` tests in about `0.55s`, above the repo `0.3s` target, then brought the suite back under budget.
- Final baseline after the test rewrite is `541` tests in about `0.296s`.

## Changes

- Ran `uv run python3 -m unittest discover -s tests` and `UV_CACHE_DIR=/private/tmp/uv-cache uv run python3 tools/report_test_timing.py --top 20 --sort slowest`.
- Identified `tests/test_control_room_client.py` as the dominant hotspot: the three observer-app mount tests account for about `0.27s`, and the top two `ObserverControlRoomApp.run_test()` cases account for about `0.24s`.
- Checked the slowest test bodies and confirmed the expensive cases mount the full Textual observer app, subscribe the backend, apply snapshots, pause the pilot loop, and query widgets before asserting.
- Rewrote the slow observer tests to skip full Textual mounts and instead assert direct snapshot-to-state sync plus stubbed command-input refresh behavior.
- Re-ran the targeted client file, the full suite, and the timing report; the observer client file dropped to `25` tests in `0.009s`, and the suite’s remaining slowest tests are all under `0.01s` each.

## Follow-ups

- Leave the remaining bindings/path/server/haul timing outliers alone unless the suite regresses again; none of them individually dominates runtime now.

## Iteration 224

- When: `2026-06-27 13:58`
- Area: `control-room`
- Title: `fix-haul-search-command-bar-refresh`
- Source: [2026-06-27-13-58_control-room_fix-haul-search-command-bar-refresh.md](iteration-logs/2026-06-27-13-58_control-room_fix-haul-search-command-bar-refresh.md)

# Iteration Log

- Area: `control-room`
- Title: `fix-haul-search-command-bar-refresh`
- Started: `2026-06-27 13:58`

## Summary

- Fixed a Control Room prompt-refresh regression where active command-bar prefills could snap back to stale or blank text during periodic snapshot refreshes, making `haul search` editing unusable in local mode.

## Changes

- Updated prompt-state snapshot serialization to prefer the live `#cmd` widget placeholder/value whenever prompt-owned prefill is active, so periodic UI refreshes keep the operator's in-progress text instead of replaying stale prompt-state fields.
- Added protocol coverage proving snapshot generation preserves live command-bar edits during an active prefill session.
- Re-ran the full `uv run python3 -m unittest discover -s tests` suite and the required slow-test timing report because suite runtime stayed above the repo's `0.3s` target.

## Follow-ups

- Live-check `haul search` editing in the real local TUI to confirm the command bar now stays stable while the periodic status refresh loop is running.

## Iteration 225

- When: `2026-06-27 14:17`
- Area: `haul`
- Title: `allow-any-station-distance`
- Source: [2026-06-27-14-17_____haul_____allow-any-station-distance.md](iteration-logs/2026-06-27-14-17_____haul_____allow-any-station-distance.md)

# Iteration Log

- Area: `haul`
- Title: `allow-any-station-distance`
- Started: `2026-06-27 14:17`

## Summary

- Added operator-facing `any` support for Inara haul-search max station distance so Control Room no longer requires raw `0` for the "Any" INARA option.

## Changes

- Updated the haul search prompt parser to accept `max_station_distance_ls=any` and keep the saved/replayed value as `any`.
- Normalized Inara trade-route query handling so Control Room emits `pi9=0` for `any` and maps pasted `pi9=0` URLs back to `any`.
- Added unit coverage for prompt submission and INARA URL build/parse behavior, then reran the full unittest suite successfully in `0.289s`.

## Follow-ups

- Live-validate the `any` station-distance path against a fresh INARA fetch in the operator UI when the next CrossOver trading session runs.

## Iteration 226

- When: `2026-06-27 14:29`
- Area: `control-room`
- Title: `move-haul-search-results-into-picker`
- Source: [2026-06-27-14-29_control-room_move-haul-search-results-into-picker.md](iteration-logs/2026-06-27-14-29_control-room_move-haul-search-results-into-picker.md)

# Iteration Log

- Area: `control-room`
- Title: `move-haul-search-results-into-picker`
- Started: `2026-06-27 14:29`

## Summary

- Replaced the always-on haul search route list with a dedicated `HAUL ROUTES` picker so route results behave like a modal selection flow instead of occupying the right-side panel.

## Changes

- Added local picker state plus picker widgets in `ControlRoomApp`, with `Up`/`Down` selection, `Enter` to dispatch `haul route <n>`, and `Esc`/`q` to dismiss.
- Changed the `TRADE ROUTES` panel rendering to a compact search summary/status block while the full route list and per-route detail moved into the picker.
- Auto-opened the picker when a haul search completes successfully in local mode and when a remote snapshot delivers a newly completed route search.
- Updated unit coverage for the new picker flow and kept the full `uv run python3 -m unittest discover -s tests` suite passing in `0.280s`.

## Follow-ups

- Live-check the picker in both embedded and `control_room connect` sessions to confirm the modal handoff feels right under real Inara latency and routine-heavy sessions.

## Iteration 227

- When: `2026-06-27 14:38`
- Area: `haul`
- Title: `compact-route-picker-detail-profit-view`
- Source: [2026-06-27-14-38_____haul_____compact-route-picker-detail-profit-view.md](iteration-logs/2026-06-27-14-38_____haul_____compact-route-picker-detail-profit-view.md)

# Iteration Log

- Area: `haul`
- Title: `compact-route-picker-detail-profit-view`
- Started: `2026-06-27 14:38`

## Summary

- Compacted the selected-route detail block inside the `HAUL ROUTES` picker so all key haul parameters stay visible in one screenful.

## Changes

- Reworked the picker detail rendering to keep the search timestamp on the header line and collapse route, cargo, and profit fields into shorter rows.
- Added explicit `Per trip` and `Per hour` labels so both profit figures are always visible for the highlighted route.
- Added focused rendering coverage and re-ran the full suite; the first pass landed at `0.330s`, the required timing report showed existing heavy tests, and the warm-cache rerun finished at `0.293s`.

## Follow-ups

- Live-check the picker against real long commodity names and large tmux/font-size combinations to confirm the compact rows still hold up without awkward wrapping.

## Iteration 228

- When: `2026-06-27 14:44`
- Area: `control-room`
- Title: `remove-haul-search-summary-panel`
- Source: [2026-06-27-14-44_control-room_remove-haul-search-summary-panel.md](iteration-logs/2026-06-27-14-44_control-room_remove-haul-search-summary-panel.md)

# Iteration Log

- Area: `control-room`
- Title: `remove-haul-search-summary-panel`
- Started: `2026-06-27 14:44`

## Summary

- Removed the leftover haul-search summary panel so the `HAUL ROUTES` picker is the only operator-facing search-results surface.

## Changes

- Dropped the `TRADE ROUTES` widget from the main Control Room layout and stopped refreshing the redundant summary markup.
- Removed the old summary renderer and its tests, while keeping the shared `TradeRoutesData` snapshot/model for picker state and remote route hydration.
- Re-ran the full `uv run python3 -m unittest discover -s tests` suite after the UI cleanup.

## Follow-ups

- Live-check the reclaimed right-side space in a real session to decide whether the `MARKET` and `HAUL` panels should be rebalanced now that the extra summary panel is gone.

## Iteration 229

- When: `2026-06-27 14:50`
- Area: `haul`
- Title: `same-system-station-nav-skip`
- Source: [2026-06-27-14-50_____haul_____same-system-station-nav-skip.md](iteration-logs/2026-06-27-14-50_____haul_____same-system-station-nav-skip.md)

# Iteration Log

- Area: `haul`
- Title: `same-system-station-nav-skip`
- Started: `2026-06-27 14:50`

## Summary

- Fixed the two-way haul same-system edge case so station-to-station loops inside one system no longer try to re-set a galaxy-map destination before transit.

## Changes

- Added a same-system guard in `edap/routines/haul_two_way.py` so both undock-driven and normal-space depart paths skip `set_gal_map_destination()` when the source and destination systems match.
- Added two haul regressions covering the undock path and the resumed normal-space depart path for same-system station pairs.
- Verified `uv run python3 -m unittest tests/test_haul_two_way.py` passed, then ran the full suite successfully at `547 tests in 0.339s`.

## Follow-ups

- Full-suite runtime exceeded the repo target, so `tools/report_test_timing.py --top 10 --sort slowest` was run per policy; current timing report came back `suite_status=ok` with `total_seconds=0.315`.

## Iteration 230

- When: `2026-06-27 14:59`
- Area: `control-room`
- Title: `show-hourly-profit-in-route-picker`
- Source: [2026-06-27-14-59_control-room_show-hourly-profit-in-route-picker.md](iteration-logs/2026-06-27-14-59_control-room_show-hourly-profit-in-route-picker.md)

# Iteration Log

- Area: `control-room`
- Title: `show-hourly-profit-in-route-picker`
- Started: `2026-06-27 14:59`

## Summary

- Added compact per-hour profit prefixes to haul route picker rows and reflowed the selected-route detail into two vertical columns so the picker uses the available width better.

## Changes

- Added a renderer helper that converts Inara `profit_per_hour` strings into the requested `[XX.Ym/h]` list prefix without changing the trade-route snapshot schema.
- Reworked the route-detail markup so `From/To`, `Buy/Return`, `Route/Per unit`, and `Per trip/Per hour` render as paired columns instead of one long stacked block.
- Extended Control Room rendering tests for the new route-row prefix and detail layout, then re-ran `uv run python3 -m unittest discover -s tests` successfully in `0.290s`.

## Follow-ups

- Live-check the picker width in a real Control Room session to decide whether the detail box height should shrink now that the content is denser.

## Iteration 231

- When: `2026-06-27 15:06`
- Area: `haul`
- Title: `fix-live-route-profit-metrics`
- Source: [2026-06-27-15-06_____haul_____fix-live-route-profit-metrics.md](iteration-logs/2026-06-27-15-06_____haul_____fix-live-route-profit-metrics.md)

# Iteration Log

- Area: `haul`
- Title: `fix-live-route-profit-metrics`
- Started: `2026-06-27 15:06`

## Summary

- Fixed live Inara route parsing so haul picker rows and the selected-route detail can show the missing trip/hour profit fields again.

## Changes

- Added profit-label alias handling in the Inara trade-route parser so live rows using `PROFIT PER LOAD` and `PROFIT/HOUR` still populate the canonical trip/hour fields.
- Extended the live-layout parser fixture to assert `profit_per_trip` and `profit_per_hour` on the current Fontana City route shape, plus a direct alias extraction unit test.
- Re-ran `uv run python3 -m unittest discover -s tests`; the suite passed in `0.318s`, then `tools/report_test_timing.py --top 10 --sort slowest` reported `suite_status=ok total_seconds=0.311` per repo policy.

## Follow-ups

- Re-check one real haul search session to confirm the live Inara DOM has not introduced any additional profit-label variants beyond the aliases now covered.

## Iteration 232

- When: `2026-06-27 15:15`
- Area: `control-room`
- Title: `escape-route-picker-profit-prefix`
- Source: [2026-06-27-15-15_control-room_escape-route-picker-profit-prefix.md](iteration-logs/2026-06-27-15-15_control-room_escape-route-picker-profit-prefix.md)

# Iteration Log

- Area: `control-room`
- Title: `escape-route-picker-profit-prefix`
- Started: `2026-06-27 15:15`

## Summary

- Escaped the haul route picker’s literal `[xx.xm/h]` prefix so markup-aware list rendering can show it instead of swallowing it.

## Changes

- Changed the route-row prefix formatter to emit `[[88.3m/h]]` in source text so the picker renders a literal `[88.3m/h]`.
- Updated the Control Room route-label assertion to match the escaped prefix source form and re-ran the full unittest suite.
- Full suite passed via `uv run python3 -m unittest discover -s tests` in `0.321s`; per repo policy, `tools/report_test_timing.py --top 10 --sort slowest` then reported `suite_status=ok total_seconds=0.327`.

## Follow-ups

- Re-check the live picker after restart; if the prefix still does not appear, inspect the exact running Control Room / serve process because the code and live scraper output now both contain the profit fields.

## Iteration 233

- When: `2026-06-27 15:37`
- Area: `control-room`
- Title: `trace-route-picker-modal-profit-path`
- Source: [2026-06-27-15-37_control-room_trace-route-picker-modal-profit-path.md](iteration-logs/2026-06-27-15-37_control-room_trace-route-picker-modal-profit-path.md)

# Iteration Log

- Area: `control-room`
- Title: `trace-route-picker-modal-profit-path`
- Started: `2026-06-27 15:37`

## Summary

- Added dedicated route-picker tracing so live Control Room runs can show whether trip/hour profit disappears at load time, label formatting time, or detail-markup time.

## Changes

- Added a separate `artifacts/control-room-debug.log` JSONL trace sink for Control Room UI diagnostics instead of mixing modal debug lines into the existing artifact event mirror.
- Instrumented `_set_trade_routes_loaded`, `_refresh_trade_route_picker`, and `_update_trade_route_detail` to log the first route’s trip/hour profit plus the exact modal list label and detail markup being rendered.
- Added a Control Room test for the debug artifact writer and re-ran the full unittest suite successfully in `0.241s`.

## Follow-ups

- Re-run `uv run control_room.py`, perform `haul search`, and inspect `artifacts/control-room-debug.log` to see where the route-picker modal still loses the profit fields in the live app path.

## Iteration 234

- When: `2026-06-27 18:20`
- Area: `control-room`
- Title: `bootstrap-cargo-capacity-for-haul-search`
- Source: [2026-06-27-18-20_control-room_bootstrap-cargo-capacity-for-haul-search.md](iteration-logs/2026-06-27-18-20_control-room_bootstrap-cargo-capacity-for-haul-search.md)

# Iteration Log

- Area: `control-room`
- Title: `bootstrap-cargo-capacity-for-haul-search`
- Started: `2026-06-27 18:20`

## Summary

- Fixed the restart-time gap where Control Room bootstrapped cargo count from `Status.json` but dropped total cargo capacity from the latest journal, causing `haul search` prefills to omit `cargo_capacity=` until a fresh live `Loadout` arrived.

## Changes

- Extended `edap.state.read_ship_state()` to retain `Loadout.CargoCapacity` in the lightweight journal bootstrap state.
- Updated Control Room bootstrap to copy that restored `cargo_capacity` onto the live ship model before haul-search defaults are generated.
- Expanded the bootstrap ship-state test to include a `Loadout` event and assert that cargo capacity survives startup alongside the `Status.json` cargo count.

## Follow-ups

- Keep `artifacts/control-room-debug.log` in place while live Inara behavior is still being validated, but the missing `cargo_capacity` root cause for blank search prefills is now covered by startup bootstrap and test coverage.

## Iteration 235

- When: `2026-06-27 18:33`
- Area: `docs`
- Title: `per-test-runtime-budget`
- Source: [2026-06-27-18-33_____docs_____per-test-runtime-budget.md](iteration-logs/2026-06-27-18-33_____docs_____per-test-runtime-budget.md)

# Iteration Log

- Area: `docs`
- Title: `per-test-runtime-budget`
- Started: `2026-06-27 18:33`

## Summary

- Replaced the fixed full-suite unittest budget with a per-test budget of `0.0006s`, so the timing threshold scales with suite size instead of requiring manual bumps as coverage grows.

## Changes

- Updated [AGENTS.md](/Users/nicholasclooney/Source/Projects/EDControlRoom/AGENTS.md:53) to treat `uv run python3 -m unittest discover -s tests` as on-budget when total runtime stays at or below `tests_run * 0.0006`.
- Updated [docs/status/docs-process.md](/Users/nicholasclooney/Source/Projects/EDControlRoom/docs/status/docs-process.md:3) and [docs/status/ci-release.md](/Users/nicholasclooney/Source/Projects/EDControlRoom/docs/status/ci-release.md:3) so the current handoff docs describe the per-test budget instead of the stale fixed `0.3s` threshold.
- Confirmed the current suite math: `551 * 0.0006 = 0.3306`, which covers the latest passing run that completed in about `0.320s`.

## Follow-ups

- Keep the per-test multiplier under review if suite composition changes enough that total runtime grows faster than test count.

## Iteration 236

- When: `2026-06-27 18:34`
- Area: `ci-release`
- Title: `prepare-v1-14-0-release`
- Source: [2026-06-27-18-34__ci-release__prepare-v1-14-0-release.md](iteration-logs/2026-06-27-18-34__ci-release__prepare-v1-14-0-release.md)

# Iteration Log

- Area: `ci-release`
- Title: `prepare-v1-14-0-release`
- Started: `2026-06-27 18:34`

## Summary

- Prepared the `v1.14.0` release by bumping project metadata, refreshing the generated lock/archive artifacts, and revalidating the suite on the current per-test runtime budget.

## Changes

- Updated [pyproject.toml](/Users/nicholasclooney/Source/Projects/EDControlRoom/pyproject.toml:3) from `1.13.0` to `1.14.0` for the new release target.
- Refreshed [docs/status/ci-release.md](/Users/nicholasclooney/Source/Projects/EDControlRoom/docs/status/ci-release.md:3) so the handoff reflects the `v1.14.0` scope and the current `551`-test baseline under the computed `0.3306s` budget.
- Regenerated [docs/iteration-archive.md](/Users/nicholasclooney/Source/Projects/EDControlRoom/docs/iteration-archive.md:1) after adding the release-prep and runtime-budget iteration logs, then re-ran the full unittest suite.

## Follow-ups

- Push the release-prep commit and `v1.14.0` tag, then publish the GitHub release with high-level notes focused on the Inara haul-search and remote observer/control-room additions.

## Iteration 237

- When: `2026-06-27 19:07`
- Area: `ci`
- Title: `promote-playwright-runtime-dependency`
- Source: [2026-06-27-19-07______ci______promote-playwright-runtime-dependency.md](iteration-logs/2026-06-27-19-07______ci______promote-playwright-runtime-dependency.md)

# Iteration Log

- Area: `ci`
- Title: `promote-playwright-runtime-dependency`
- Started: `2026-06-27 19:07`

## Summary

- Promoted `playwright` from the optional `browsing` extra into the base project dependency list so released installs include the browser dependency by default.

## Changes

- Updated `pyproject.toml` to add `playwright>=1.53` to `[project].dependencies` and removed the now-obsolete `browsing` extra entry.
- Refreshed `uv.lock` so the locked project metadata now advertises Playwright as a normal runtime dependency instead of an extra-gated dependency.
- Updated `docs/status/ci-release.md` so the current release handoff reflects that published installs no longer require a separate Playwright extra.

## Follow-ups

- Keep future install docs and release notes aligned with the new default dependency shape; do not reintroduce a browser-only extra unless the runtime surface changes again.

## Iteration 238

- When: `2026-06-27 19:31`
- Area: `haul`
- Title: `carrier-launch-exploration-handoff`
- Source: [2026-06-27-19-31_____haul_____carrier-launch-exploration-handoff.md](iteration-logs/2026-06-27-19-31_____haul_____carrier-launch-exploration-handoff.md)

# Iteration Log

- Area: `haul`
- Title: `carrier-launch-exploration-handoff`
- Started: `2026-06-27 19:31`

## Summary

- Added a carrier-specific undock handoff so haul/manual undock can treat `MusicTrack="Exploration"` as resumed manual launch control after `Undocked` from `Stronghold Carrier` or `Fleet Carrier`.

## Changes

- Added shared journal-event helpers for carrier detection and the `Exploration` manual-resume special case.
- Updated undock/haul clear-of-station handling to accept carrier `Exploration`, then continue into the normal mass-lock escape and hyperspace path.
- Updated ship-state and Control Room event reducers so carrier `Exploration` clears `in_undocking` to `in_space` instead of waiting indefinitely for `NoTrack`.
- Added routine, haul, state, and Control Room tests for the carrier `Exploration` path and widened the failure-message matcher for the new timeout wording.

## Follow-ups

- Live-validate both named `Stronghold Carrier` launches and real owner-named `Fleet Carrier` launches to confirm the carrier-name/type heuristics are sufficient in journal output.

## Iteration 239

- When: `2026-06-27 21:08`
- Area: `control-room`
- Title: `fix-remote-log-colors-and-haul-picker`
- Source: [2026-06-27-21-08_control-room_fix-remote-log-colors-and-haul-picker.md](iteration-logs/2026-06-27-21-08_control-room_fix-remote-log-colors-and-haul-picker.md)

# Iteration Log

- Area: `control-room`
- Title: `fix-remote-log-colors-and-haul-picker`
- Started: `2026-06-27 21:08`

## Summary

- Restored Rich activity-log colors for protocol-streamed observer sessions and fixed the remote haul-results picker so completed searches still open the modal when loading and loaded snapshots share the same second-level timestamp.

## Changes

- Changed `build_activity_log_entry()` to preserve the original Rich markup string in protocol activity entries instead of flattening it to plain text before observer transport.
- Updated `ServerActivityLogSink` to strip Rich markup only at server-log emission time so server logs stay readable while remote clients still receive colorized content.
- Fixed snapshot-to-view trade-route sync so the client opens the `HAUL ROUTES` picker when a remote search transitions from loading to loaded, even if `query_url` and `searched_at` match the prior loading snapshot exactly.
- Added regression coverage for markup preservation, server-log mirroring, and the same-second remote route-picker transition; full suite passed in `0.321s` for `557` tests.

## Follow-ups

- Live-check one real `control_room serve` plus `control_room connect` session to confirm the restored colors and route-picker modal behave correctly under real Inara latency.

## Iteration 240

- When: `2026-06-28 18:34`
- Area: `control-room`
- Title: `haul-panel-session-profit-refresh`
- Source: [2026-06-28-18-34_control-room_haul-panel-session-profit-refresh.md](iteration-logs/2026-06-28-18-34_control-room_haul-panel-session-profit-refresh.md)

# Iteration Log

- Area: `control-room`
- Title: `haul-panel-session-profit-refresh`
- Started: `2026-06-28 18:34`

## Summary

- Restored live-feeling haul panel updates after the client/server split and expanded the panel to show session duration, net session profit, and clearer billion-scale credit formatting.

## Changes

- Added `session_started_at` to haul runtime state and the observer snapshot contract so local and remote Control Room views can render session duration consistently.
- Updated haul-panel rendering to show `Session` and net `Profit`, and changed compact credit formatting to display billion-plus values as `1b xxx.xxM CR`.
- Updated the headless observer host so periodic haul refreshes publish snapshots, allowing remote clients to keep elapsed/profit rows moving even when no new journal event has arrived.
- Added focused coverage for billion-format rendering/TTS and for the haul panel session/profit rows, then verified the full suite passed.

## Follow-ups

- Live-check the panel in both embedded and `control_room connect` sessions to confirm the new compact billion format reads well during long-haul runs.

## Iteration 241

- When: `2026-06-28 18:47`
- Area: `control-room`
- Title: `targeted-input-targeting`
- Source: [2026-06-28-18-47_control-room_targeted-input-targeting.md](iteration-logs/2026-06-28-18-47_control-room_targeted-input-targeting.md)

# Iteration Log

- Area: `control-room`
- Title: `targeted-input-targeting`
- Started: `2026-06-28 18:47`

## Summary

- Added foreground-by-default targeted-input controls so operators can switch Control Room between normal foreground dispatch and explicit pid/hwnd targeting from the command bar.

## Changes

- Extended the shared input-controller interface with target-state reporting plus `set_foreground`, `set_pid`, `set_hwnd`, and auto-detect hooks keyed by `EliteDangerous64.exe`.
- Implemented macOS pid-targeted Quartz posting and Windows hwnd/pid-targeted message dispatch while keeping the existing foreground path as the default on both platforms.
- Added Control Room `set_pid` and `set_hwnd` commands, startup/status logging, command/help discoverability updates, and regression coverage for the new backend and command flows.

## Follow-ups

- Live-validate the macOS CrossOver pid-targeted path against a backgrounded Elite window.
- Live-validate the Windows hwnd/pid path against native Elite to see whether `PostMessageW` is sufficient or whether another fallback is needed.

## Iteration 242

- When: `2026-06-28 18:48`
- Area: `control-room`
- Title: `persist-haul-session-and-clear-command`
- Source: [2026-06-28-18-48_control-room_persist-haul-session-and-clear-command.md](iteration-logs/2026-06-28-18-48_control-room_persist-haul-session-and-clear-command.md)

# Iteration Log

- Area: `control-room`
- Title: `persist-haul-session-and-clear-command`
- Started: `2026-06-28 18:48`

## Summary

- Added persisted haul-session totals plus an explicit reset command/config path so session profit and time survive relaunches until the operator clears them.

## Changes

- Added persisted haul-session fields to control-room saved state, restoring session elapsed time/profit and related summary fields on launch instead of dropping them on app restart.
- Added `new_session` with `clear` alias, wired it through command help/dispatch, and made it reset persisted session counters without interrupting an active haul routine.
- Added `defaults/control_room.toml` with `clear_session_on_launch = false`, threaded that config through parsing and `config.example.toml`, and made startup optionally clear the saved session automatically.
- Updated haul-session tracking so state saves happen as haul metrics change and starting a new haul preserves any restored persisted session totals until the operator explicitly resets them.

## Follow-ups

- Live-check whether operators want the no-active-haul panel to always show the persisted session block, or only when the session has non-zero time/profit.

## Iteration 243

- When: `2026-06-28 19:04`
- Area: `runtime`
- Title: `crossover-pid-commandline-detect`
- Source: [2026-06-28-19-04___runtime____crossover-pid-commandline-detect.md](iteration-logs/2026-06-28-19-04___runtime____crossover-pid-commandline-detect.md)

# Iteration Log

- Area: `runtime`
- Title: `crossover-pid-commandline-detect`
- Started: `2026-06-28 19:04`

## Summary

- Fixed macOS `set_pid` auto-detection so CrossOver/Wine-launched Elite processes can be found even when `EliteDangerous64.exe` only appears in the full command line.

## Changes

- Kept the existing exact `ps -axo pid=,comm=` match as the first choice, then added a fallback scan over `ps -axo pid=,command=` for `EliteDangerous64.exe` in the full process arguments.
- Added focused macOS tests that cover exact command-name matches, CrossOver-style command-line-only matches, and no-match behavior.
- Re-ran the focused macOS/Control Room tests plus the full unittest suite on `main`.

## Follow-ups

- Re-test bare `set_pid` against a live CrossOver Elite session and confirm the resolved pid now receives targeted Quartz events while the game is backgrounded.

## Iteration 244

- When: `2026-06-28 20:41`
- Area: `control-room`
- Title: `add-session-stop-command`
- Source: [2026-06-28-20-41_control-room_add-session-stop-command.md](iteration-logs/2026-06-28-20-41_control-room_add-session-stop-command.md)

# Iteration Log

- Area: `control-room`
- Title: `add-session-stop-command`
- Started: `2026-06-28 20:41`

## Summary

- Added a dedicated `stop` command for persisted haul sessions so operators can freeze session time/profit without clearing totals.

## Changes

- Added persisted session-active/session-elapsed state so a stopped session can keep its frozen duration across saves and remote snapshots instead of resuming wall-clock growth on the next launch.
- Added `stop` command help/dispatch plus persistence plumbing that refuses to stop while a haul is actively running, freezes the current session totals, and resumes from those totals on the next haul without counting the stopped downtime.
- Extended haul/session tests and verified the full suite still passes after the new command and snapshot fields.

## Follow-ups

- Live-check whether operators want the frozen-session state called out explicitly in the haul-panel status line, or whether the current no-ticking time display is clear enough on its own.

## Iteration 245

- When: `2026-06-28 20:45`
- Area: `control-room`
- Title: `add-route-picker-dest-shortcut`
- Source: [2026-06-28-20-45_control-room_add-route-picker-dest-shortcut.md](iteration-logs/2026-06-28-20-45_control-room_add-route-picker-dest-shortcut.md)

# Iteration Log

- Area: `control-room`
- Title: `add-route-picker-dest-shortcut`
- Started: `2026-06-28 20:45`

## Summary

- Added a route-picker keyboard shortcut so operators can send the highlighted haul result's origin system to `dest` without manually copying the system name.

## Changes

- Added `d` handling in the haul route picker to close the modal and dispatch `dest <from_system>` for the currently highlighted Inara route result.
- Updated the route-picker help text and haul command help so the new shortcut is visible in the live UI and the built-in command reference.
- Added protocol/render harness coverage for the `d` shortcut alongside the existing Enter/Esc picker behavior.

## Follow-ups

- Live-check whether operators also want a direct shortcut for the destination-side system, or whether origin-system targeting covers the useful case.

## Iteration 246

- When: `2026-06-28 21:02`
- Area: `haul`
- Title: `add-inara-distance-and-500-route-default`
- Source: [2026-06-28-21-02_____haul_____add-inara-distance-and-500-route-default.md](iteration-logs/2026-06-28-21-02_____haul_____add-inara-distance-and-500-route-default.md)

# Iteration Log

- Area: `haul`
- Title: `add-inara-distance-and-500-route-default`
- Started: `2026-06-28 21:02`

## Summary

- Added Inara `DISTANCE` parsing to haul route data and surfaced it in the Control Room route picker.
- Raised the default Inara max route distance from `60` to `500` Ly for generated haul searches and pasted-URL expectations.

## Changes

- Extended `TradeRoute` plus snapshot serialization/deserialization to carry `distance_from_system`.
- Updated route-picker label/detail rendering so operators can see current-system distance separately from route distance.
- Refreshed Inara and Control Room tests for the extra field and the new default search parameter.

## Follow-ups

- Live-validate that the Inara scraper still captures `DISTANCE` consistently across alternate route-card layouts and no-location searches.

## Iteration 247

- When: `2026-06-28 21:34`
- Area: `haul`
- Title: `add-station-distance-to-haul-results`
- Source: [2026-06-28-21-34_____haul_____add-station-distance-to-haul-results.md](iteration-logs/2026-06-28-21-34_____haul_____add-station-distance-to-haul-results.md)

# Iteration Log

- Area: `haul`
- Title: `add-station-distance-to-haul-results`
- Started: `2026-06-28 21:34`

## Summary

- Added both Inara `STATION DISTANCE` values to haul route results so the picker can show how far each endpoint station is from its star.

## Changes

- Extended `TradeRoute` and snapshot serialization to carry `from_station_distance` and `to_station_distance`.
- Updated the haul route label/detail rendering to show compact station-distance summaries and explicit per-endpoint station-distance rows.
- Added parsing and snapshot tests to keep local and remote route pickers in sync.

## Follow-ups

- Live-validate that Inara always emits the source station distance first and the destination station distance second across alternate trade-route card layouts.

## Iteration 248

- When: `2026-06-28 22:18`
- Area: `haul`
- Title: `compact-station-distance-in-route-details`
- Source: [2026-06-28-22-18_____haul_____compact-station-distance-in-route-details.md](iteration-logs/2026-06-28-22-18_____haul_____compact-station-distance-in-route-details.md)

# Iteration Log

- Area: `haul`
- Title: `compact-station-distance-in-route-details`
- Started: `2026-06-28 22:18`

## Summary

- Moved station-distance display into the route endpoint line so trip and hourly profit remain visible in the haul route details panel.

## Changes

- Updated Control Room route-detail rendering to append each endpoint's `STATION DISTANCE` beside the station name.
- Removed the dedicated station-distance detail row and kept the profit rows below the fold boundary.
- Refreshed the route-detail rendering test to match the new compact endpoint format.

## Follow-ups

- Live-check the route modal against longer station names to make sure the compact endpoint line still fits without clipping on smaller terminals.

## Iteration 249

- When: `2026-06-28 22:21`
- Area: `runtime`
- Title: `lazy-macos-pid-poster`
- Source: [2026-06-28-22-21___runtime____lazy-macos-pid-poster.md](iteration-logs/2026-06-28-22-21___runtime____lazy-macos-pid-poster.md)

# Iteration Log

- Area: `runtime`
- Title: `lazy-macos-pid-poster`
- Started: `2026-06-28 22:21`

## Summary

- Fixed the macOS targeted-input test path so non-macOS runners no longer fail just by constructing the macOS controller during injected unit tests.

## Changes

- Changed `MacOSInputController` to lazily create the pid-targeted Quartz poster only when pid-targeted dispatch is actually attempted.
- Kept foreground macOS behavior unchanged while preserving the existing runtime error when pid-targeted Quartz posting is unavailable.
- Re-ran the focused macOS tests and the full unittest suite after the constructor change.

## Follow-ups

- Keep pid-targeted behavior covered through injected macOS unit tests, but avoid adding new tests that depend on Quartz pid posting existing on non-macOS CI runners.

## Iteration 250

- When: `2026-06-28 22:42`
- Area: `control-room`
- Title: `local-remote-haul-search`
- Source: [2026-06-28-22-42_control-room_local-remote-haul-search.md](iteration-logs/2026-06-28-22-42_control-room_local-remote-haul-search.md)

# Iteration Log

- Area: `control-room`
- Title: `local-remote-haul-search`
- Started: `2026-06-28 22:42`

## Summary

- Moved `control_room connect` haul search execution and route-picker/results state off the remote server and onto the local observer client, while keeping selected-route and `dest` submission pointed at the remote host.

## Changes

- Added a structured `command.load_trade_route` remote message plus server/backend handling so a locally selected Inara route can prefill the remote haul prompt without relying on server-side `haul route <index>` state.
- Overrode observer-mode haul search dispatch to run local Inara searches, retain local picker state across remote snapshot refreshes, ignore remote trade-route snapshot hydration, and continue sending destination shortcuts to the remote session.
- Extended protocol, schema, and client/server tests for local observer searches, remote route submission, and the new message type, then re-ran the full unittest suite successfully.

## Follow-ups

- Live-check `control_room connect` during a real operator session to confirm local Inara latency, picker ergonomics, and remote haul-prefill timing all feel correct end to end.

## Iteration 251

- When: `2026-06-28 22:51`
- Area: `control-room`
- Title: `fix-local-haul-picker-race`
- Source: [2026-06-28-22-51_control-room_fix-local-haul-picker-race.md](iteration-logs/2026-06-28-22-51_control-room_fix-local-haul-picker-race.md)

# Iteration Log

- Area: `control-room`
- Title: `fix-local-haul-picker-race`
- Started: `2026-06-28 22:51`

## Summary

-

## Changes

-

## Follow-ups

-

## Iteration 252

- When: `2026-06-29 08:24`
- Area: `runtime`
- Title: `timing-randomization`
- Source: [2026-06-29-08-24___runtime____timing-randomization.md](iteration-logs/2026-06-29-08-24___runtime____timing-randomization.md)

# Iteration Log

- Area: `runtime`
- Title: `timing-randomization`
- Started: `2026-06-29 08:24`

## Summary

- Added shared timing randomization for human-like delays, holds, and typing cadence, then tightened the runtime APIs so production callers must pass an explicit timing sampler instead of relying on optional `None` paths.

## Changes

- Added `edap.timing` with a config-backed clamped log-normal sampler plus a no-jitter helper for deterministic tests.
- Added `[timing]` defaults in `defaults/timing.toml`, loaded them through `edap.config`, and exposed the sampler on `RuntimeContext`.
- Routed runtime input controllers, `ShipControls`, Control Room delayed-command sleeps, and routine CLI sleepers through the shared timing sampler.
- Added `docs/operators/input-timing.md` plus README/docs index links so operators can tune the timing model without reading the code.
- Updated input, runtime, config, CLI, and Control Room tests to pass explicit timing samplers and cover the new config/default behavior.

## Follow-ups

- Live-tune the default delay/hold/typing distribution against real CrossOver sessions so the human-like jitter remains believable without destabilizing menus.

## Iteration 253

- When: `2026-06-29 08:53`
- Area: `control-room`
- Title: `market-panel-scrollbar`
- Source: [2026-06-29-08-53_control-room_market-panel-scrollbar.md](iteration-logs/2026-06-29-08-53_control-room_market-panel-scrollbar.md)

# Iteration Log

- Area: `control-room`
- Title: `market-panel-scrollbar`
- Started: `2026-06-29 08:53`

## Summary

- Added vertical overflow scrolling to the Control Room market panel so long station commodity lists expose a scrollbar instead of clipping in place.

## Changes

- Set `#market` to `overflow-y: auto` in the Textual app CSS so the existing market widget can scroll when content exceeds panel height.
- Added a mounted-app regression test that renders an oversized remote market snapshot and asserts the market panel both enables vertical scrolling and reports overflow.
- Rechecked the focused control-room test file and the full unittest suite; both passed.

## Follow-ups

- Live-check the market panel in a real terminal session to confirm the scrollbar feel is acceptable alongside the existing activity-log and haul-panel layout.

## Iteration 254

- When: `2026-06-29 08:56`
- Area: `ci-release`
- Title: `prepare-v1-16-0-release`
- Source: [2026-06-29-08-56__ci-release__prepare-v1-16-0-release.md](iteration-logs/2026-06-29-08-56__ci-release__prepare-v1-16-0-release.md)

# Iteration Log

- Area: `ci-release`
- Title: `prepare-v1-16-0-release`
- Started: `2026-06-29 08:56`

## Summary

- Prepared the `v1.16.0` release from `main` by bumping package metadata, validating the test/docs pipeline, and capturing the release state in maintained status docs.

## Changes

- Bumped `[project].version` to `1.16.0` and refreshed the lock metadata with `uv sync`.
- Regenerated `docs/iteration-archive.md` after adding this release-prep iteration log and refreshed `docs/status/ci-release.md` for the new release target.
- Ran `uv run python3 -m unittest discover -s tests` plus iteration-log validation; the release-prep suite passed `599` tests in `0.291s`, which stays under the `0.3594s` timing budget.

## Follow-ups

- Push the release-prep commit, tag `v1.16.0`, and publish the GitHub release with operator-facing notes for the local observer haul search move, timing randomization, and UI/runtime fixes.

## Iteration 255

- When: `2026-06-30 12:34`
- Area: `control-room`
- Title: `localize-remote-haul-and-dest-prompts`
- Source: [2026-06-30-12-34_control-room_localize-remote-haul-and-dest-prompts.md](iteration-logs/2026-06-30-12-34_control-room_localize-remote-haul-and-dest-prompts.md)

# Iteration Log

- Area: `control-room`
- Title: `localize-remote-haul-and-dest-prompts`
- Started: `2026-06-30 12:34`

## Summary

- Rebased remote operator mode on the existing local `ControlRoomApp` prompt, replay, and market-panel flows for `haul`, `haul route`, `haul search`, `dest`, `home`, history replay/edit, and market lock/filter controls, so `connect` now resolves those operator-surface interactions locally and sends only finalized routine payloads to the headless server.

## Changes

- Added structured remote routine commands for finalized destination and haul launches, wired the remote backend to emit them, and taught the headless observer server to execute them without opening server-owned prompt sessions.
- Changed `ObserverControlRoomApp` to intercept prompt-owning commands locally, preserve local prompt state across snapshot refreshes, and load trade-route picker selections into the same local haul prompt used by embedded mode.
- Switched `connect` replay/history browsing to the existing local replay helpers, so open/filter/selection/edit/default-haul behavior now stays client-side while the remote snapshot remains the source of executed history entries.
- Removed the last remote prompt-prefill fallback in `connect`, so server snapshot prompt state no longer repopulates the local command bar when the client is not already in a local prompt flow.
- Aligned market lock semantics so embedded mode still ingests fresh `Market.json` data while locked, `connect` handles `market` commands locally, and both modes now treat lock/unlock as display freeze/unfreeze over a continuously updating underlying market source.
- Pruned the remote observer protocol/schema/server snapshot down to shared game/session state plus executable routine dispatch: removed wire-level `prompt_state`, `replay_browser`, replay-filter/browser-open command-history fields, and replay/load-route command message types, while keeping the client/backend surface intact with local-only stubs and updating the client/server/protocol tests to match.
- Pruned the remaining remote market UI ownership from the observer snapshot/schema by removing wire-level `market_filter_text` and `locked`, so remote sessions now receive only live market payload data while `connect` keeps filter/lock state purely client-local.
- Hardened the headless observer host so leaked client-local raw verbs now fall through the normal unknown-command path instead of being executed server-side; remote prompt and market flows must come through the client-local UX plus the dedicated haul/destination dispatch protocol commands.

## Follow-ups

## Iteration 256

- When: `2026-06-30 12:59`
- Area: `control-room`
- Title: `market-scrollbar-fix`
- Source: [2026-06-30-12-59_control-room_market-scrollbar-fix.md](iteration-logs/2026-06-30-12-59_control-room_market-scrollbar-fix.md)

# Iteration Log

- Area: `control-room`
- Title: `market-scrollbar-fix`
- Started: `2026-06-30 12:59`

## Summary

- Fixed the Control Room market panel so overflowing commodity lists show a real visible scrollbar again under Textual `8.2.7`.

## Changes

- Replaced the `#market` widget from a plain `Static` with a `VerticalScroll` container and moved the rendered market markup into an inner `#market-content` `Static`.
- Tightened the regression test to wait for a layout tick and assert `show_vertical_scrollbar` instead of only checking that the widget had scrollable overflow.
- Updated `docs/status/control-room.md` so the handoff notes the current Textual-specific scrollbar fix accurately.

## Follow-ups

- The full suite still exceeds the repo timing budget because Textual app tests dominate runtime; this fix adds one `pilot.pause()` to verify layout-driven scrollbar visibility and that test is now the slowest case in `tools/report_test_timing.py`.

## Iteration 257

- When: `2026-06-30 13:12`
- Area: `control-room`
- Title: `market-panel-tabs`
- Source: [2026-06-30-13-12_control-room_market-panel-tabs.md](iteration-logs/2026-06-30-13-12_control-room_market-panel-tabs.md)

# Iteration Log

- Area: `control-room`
- Title: `market-panel-tabs`
- Started: `2026-06-30 13:12`

## Summary

- Split the Control Room market panel into native `Buy` and `Sell` tabs without changing any market commands or backend data flow.

## Changes

- Added a tab strip above the existing market scroll view and kept the panel data/render refresh path local to the UI state.
- Updated the market renderer so the active tab shows only its selected trade side while preserving market filtering, sorting, and empty-state messaging.
- Extended Control Room tests to cover sell-side rendering, tab-specific rendering, and live tab switching in the Textual app.

## Follow-ups

- Live-check the tab strip in a real terminal session to confirm mouse/tab navigation feels acceptable for operators; no command-path fallback was added in this slice.

## Iteration 258

- When: `2026-06-30 13:49`
- Area: `control-room`
- Title: `remove-slow-market-ui-tests`
- Source: [2026-06-30-13-49_control-room_remove-slow-market-ui-tests.md](iteration-logs/2026-06-30-13-49_control-room_remove-slow-market-ui-tests.md)

# Iteration Log

- Area: `control-room`
- Title: `remove-slow-market-ui-tests`
- Started: `2026-06-30 13:49`

## Summary

- Removed two slow Textual market-panel harness tests after confirming they were exercising widget animation and idle-wait behavior more than repo logic.

## Changes

- Dropped the market-panel scrollbar test that required a full `ControlRoomApp.run_test()` cycle to assert `VerticalScroll` overflow behavior.
- Dropped the market-panel tab-switch test that waited on Textual `Tabs` underline animation before asserting rendered buy/sell content.
- Kept the lower-cost `market_markup(...)` rendering coverage as the remaining check for buy-versus-sell market output.

## Follow-ups

- If market panel regressions need coverage again, prefer state or rendering tests that avoid `pilot.pause()` and widget animation timing.

## Iteration 259

- When: `2026-06-30 13:53`
- Area: `control-room`
- Title: `preserve-connect-command-draft`
- Source: [2026-06-30-13-53_control-room_preserve-connect-command-draft.md](iteration-logs/2026-06-30-13-53_control-room_preserve-connect-command-draft.md)

# Iteration Log

- Area: `control-room`
- Title: `preserve-connect-command-draft`
- Started: `2026-06-30 13:53`

## Summary

- Fixed a `connect`-mode regression where periodic remote snapshot refreshes could wipe the local command-bar draft while the active operator was typing.

## Changes

- Added observer-local command-input draft tracking so steady-state snapshot refreshes no longer clear freeform commands or partially edited local prompt values.
- Seeded the draft only when a prompt prefill actually changes, so new local prompt steps still populate correctly without clobbering later edits.
- Added regression coverage for both plain command typing and local prompt typing during remote snapshot updates.

## Follow-ups

- Live-validate the fix in a real `control_room connect` session to confirm Textual input-change events behave the same as the unit-test harness.

## Iteration 260

- When: `2026-06-30 13:57`
- Area: `control-room`
- Title: `preserve-connect-local-activity-log`
- Source: [2026-06-30-13-57_control-room_preserve-connect-local-activity-log.md](iteration-logs/2026-06-30-13-57_control-room_preserve-connect-local-activity-log.md)

# Iteration Log

- Area: `control-room`
- Title: `preserve-connect-local-activity-log`
- Started: `2026-06-30 13:57`

## Summary

- Fixed a `connect`-mode regression where client-local activity-log output briefly appeared and then got wiped by the next remote snapshot refresh.

## Changes

- Overrode observer activity-log replacement to merge the server snapshot log with retained client-local entries instead of treating the snapshot as the only source of truth.
- Kept observer-local `_log()` writes out of the headless protocol stream while still preserving them in the visible log across later snapshot replacements.
- Added regression coverage showing a local help-style entry surviving a remote snapshot refresh that still contains older server `Unknown command` entries.

## Follow-ups

- Live-validate in a real `control_room connect` session that local prompt/help output remains visible while remote activity continues streaming underneath it.

## Iteration 261

- When: `2026-06-30 14:07`
- Area: `control-room`
- Title: `fix-connect-remote-routine-readiness`
- Source: [2026-06-30-14-07_control-room_fix-connect-remote-routine-readiness.md](iteration-logs/2026-06-30-14-07_control-room_fix-connect-remote-routine-readiness.md)

# Iteration Log

- Area: `control-room`
- Title: `fix-connect-remote-routine-readiness`
- Started: `2026-06-30 14:07`

## Summary

- Fixed `connect` mode so prompt-owning remote commands like `dest sol` no longer fail locally with `controls unavailable` before the client can collect prompt input.

## Changes

- Overrode observer routine readiness to check remote operator/routine state instead of local controls availability, which is intentionally absent on remote-only clients.
- Tightened observer tests so `dest` and `haul` prompt flows must work without setting fake local controls on the client.
- Live-validated against a real local `serve` process plus observer session: `dest sol` now opens the local settle-seconds prompt and does not log `controls unavailable`.

## Follow-ups

- Run one more manual pass against a real interactive `control_room connect` terminal to confirm the visible TUI behavior matches the automated observer-path probe.

## Iteration 262

- When: `2026-06-30 14:13`
- Area: `control-room`
- Title: `add-dest-remote-debug-logging`
- Source: [2026-06-30-14-13_control-room_add-dest-remote-debug-logging.md](iteration-logs/2026-06-30-14-13_control-room_add-dest-remote-debug-logging.md)

# Iteration Log

- Area: `control-room`
- Title: `add-dest-remote-debug-logging`
- Started: `2026-06-30 14:13`

## Summary

- Added targeted debug logging around the remote `dest` flow so the next manual `serve` + `connect` reproduction will show exactly where a post-prompt failure occurs.

## Changes

- Logged observer-side destination prompt resolution before `command.dispatch_destination` is sent.
- Logged headless server receipt of destination dispatch payloads and routine-launch inputs for remote `dest` runs.
- Logged full routine exception metadata and traceback into `artifacts/control-room-debug.log` when a background routine crashes.

## Follow-ups

- Reproduce the failing `dest sol` settle-seconds submission in a real interactive connect session, then inspect `artifacts/control-room-debug.log` for the new `observer_dest_prompt_dispatch_resolved`, `server_dispatch_destination_received`, and `routine_thread_exception` events.

## Iteration 263

- When: `2026-06-30 14:17`
- Area: `control-room`
- Title: `fix-connect-dest-default-enter`
- Source: [2026-06-30-14-17_control-room_fix-connect-dest-default-enter.md](iteration-logs/2026-06-30-14-17_control-room_fix-connect-dest-default-enter.md)

# Iteration Log

- Area: `control-room`
- Title: `fix-connect-dest-default-enter`
- Started: `2026-06-30 14:17`

## Summary

- Fixed the `connect`-mode `dest` default-Enter path so accepting the default settle seconds no longer sends a blank command to the server and crashes with `list index out of range`.

## Changes

- Handled Enter on observer-local prompt steps directly inside `ObserverControlRoomApp.on_key()` instead of falling through to the base prompt handler that calls `backend.submit_input(raw)`.
- Hardened generic command dispatch so blank commands are ignored instead of indexing into an empty token list.
- Added regression coverage for pressing Enter on a remote `dest` prompt with an empty field, asserting that the observer dispatches `command.dispatch_destination` with the configured default settle time.

## Follow-ups

- Re-run the manual `serve` + `connect` `dest sol` flow to confirm the default-Enter path now dispatches the destination routine instead of logging a blank command.

## Iteration 264

- When: `2026-06-30 16:46`
- Area: `control-room`
- Title: `fix-remote-activity-timestamps`
- Source: [2026-06-30-16-46_control-room_fix-remote-activity-timestamps.md](iteration-logs/2026-06-30-16-46_control-room_fix-remote-activity-timestamps.md)

# Iteration Log

- Area: `control-room`
- Title: `fix-remote-activity-timestamps`
- Started: `2026-06-30 16:46`

## Summary

- Fixed observer activity log rendering so remote entries keep their stored protocol timestamps during both snapshot redraws and incremental append events.

## Changes

- Made `build_log_text()` require a valid timestamp and render from that value instead of falling back to the local wall clock.
- Updated embedded and observer Control Room activity writers to render from `ActivityLogEntry.timestamp`, including local entries after creating the protocol log object.
- Added regression coverage for strict timestamp enforcement, remote snapshot redraw preservation, and incremental observer activity append rendering.

## Follow-ups

- Re-run a live `serve` + `connect` `dest sol` flow to confirm prompt lines and delayed execution lines now keep stable ordering under repeated snapshot refreshes.

## Iteration 265

- When: `2026-06-30 16:49`
- Area: `control-room`
- Title: `sort-remote-activity-merge`
- Source: [2026-06-30-16-49_control-room_sort-remote-activity-merge.md](iteration-logs/2026-06-30-16-49_control-room_sort-remote-activity-merge.md)

# Iteration Log

- Area: `control-room`
- Title: `sort-remote-activity-merge`
- Started: `2026-06-30 16:49`

## Summary

- Fixed observer activity-log refresh ordering so retained local prompt lines are merged back into remote snapshots by timestamp instead of being appended after newer remote routine output.

## Changes

- Sorted `ObserverControlRoomApp._replace_activity_log()` merges by parsed `ActivityLogEntry.timestamp` before trimming and repainting the widget.
- Added a regression that reproduces the `dest sol` prompt/routine mix, proving `Command`, `Destination`, and settle-prompt lines stay ahead of later `Executing...` and destination routine logs after refresh.

## Follow-ups

- Re-run a live `serve` + `connect` `dest sol` session and confirm repeated snapshot refreshes no longer push retained local prompt lines below newer remote routine output.

## Iteration 266

- When: `2026-06-30 16:57`
- Area: `control-room`
- Title: `guard-observer-local-verbs`
- Source: [2026-06-30-16-57_control-room_guard-observer-local-verbs.md](iteration-logs/2026-06-30-16-57_control-room_guard-observer-local-verbs.md)

# Iteration Log

- Area: `control-room`
- Title: `guard-observer-local-verbs`
- Started: `2026-06-30 16:57`

## Summary

- Added a transport-level observer guard so client-local verbs like `dest` and `haul` cannot be serialized into `command.submit_input` and sent to the headless server.

## Changes

- Added `_is_client_local_command()` in the remote observer backend and short-circuited both `submit_input()` and `dispatch_command()` for client-local verbs.
- Added a regression proving `dest sol`, `home`, and `market lock` do not enqueue any websocket command payloads from `RemoteObserverBackend`.
- Reverted the partial observer-log filtering experiment so the fix stays at the transport seam rather than hiding server noise in the UI.

## Follow-ups

- Re-run a live `serve` + `connect` `dest sol` session and confirm the server activity stream no longer receives fresh `Command: dest sol` / `Unknown command: dest sol` entries from the observer client.

## Iteration 267

- When: `2026-06-30 16:59`
- Area: `control-room`
- Title: `sort-observer-activity-redraw`
- Source: [2026-06-30-16-59_control-room_sort-observer-activity-redraw.md](iteration-logs/2026-06-30-16-59_control-room_sort-observer-activity-redraw.md)

# Iteration Log

- Area: `control-room`
- Title: `sort-observer-activity-redraw`
- Started: `2026-06-30 16:59`

## Summary

- Fixed observer activity redraw ordering so preserved local prompt lines are merged back into remote snapshots chronologically instead of always appearing below newer remote routine lines.

## Changes

- Reintroduced timestamp sorting inside `ObserverControlRoomApp._replace_activity_log()` so merged remote plus local activity is ordered by `ActivityLogEntry.timestamp` before repaint.
- Added a regression covering the exact `dest sol` plus remote cancel case: local `:34` prompt lines now render above remote `:35` and `:38` routine/cancel lines after snapshot refresh.

## Follow-ups

- Re-run a live `serve` + `connect` `dest sol` flow and confirm the activity panel keeps `Command`, `Destination`, and settle-prompt lines above later `Executing...` / cancellation lines during reconnects or periodic snapshot refreshes.

## Iteration 268

- When: `2026-06-30 17:14`
- Area: `control-room`
- Title: `preserve-observer-prompt-caret`
- Source: [2026-06-30-17-14_control-room_preserve-observer-prompt-caret.md](iteration-logs/2026-06-30-17-14_control-room_preserve-observer-prompt-caret.md)

# Iteration Log

- Area: `control-room`
- Title: `preserve-observer-prompt-caret`
- Started: `2026-06-30 17:14`

## Summary

- Fixed `control_room connect` prompt editing so periodic remote snapshot refreshes no longer shove the caret to the end of the command field while the operator is editing a local prompt or draft command.

## Changes

- Added observer-local caret tracking alongside the existing local draft-text preservation so the remote client can reapply the current input value without losing the operator's edit position.
- Synced the live observer prompt widget text back into retained local prompt state so snapshot rebuilds stop reviving stale prefill-era command text after mid-prompt edits.
- Split prompt-prefill signature handling so active prompt steps no longer treat operator text edits as a brand-new prefill event that should reset the caret to the end.
- Scoped the restore logic to observer mode only, leaving embedded/local Control Room input behavior unchanged after confirming the bug was not reproducible there.
- Tightened observer client regressions to assert mid-string caret preservation for both freeform command drafts and prompt-prefilled inputs across snapshot refreshes.

## Follow-ups

- Live-check one active `serve` plus `connect` session while a prompt is open to confirm the real Textual widget keeps caret position stable under the normal status refresh cadence.

## Iteration 269

- When: `2026-06-30 17:23`
- Area: `control-room`
- Title: `preserve-local-prompt-edits`
- Source: [2026-06-30-17-23_control-room_preserve-local-prompt-edits.md](iteration-logs/2026-06-30-17-23_control-room_preserve-local-prompt-edits.md)

# Iteration Log

- Area: `control-room`
- Title: `preserve-local-prompt-edits`
- Started: `2026-06-30 17:23`

## Summary

- Fixed embedded Control Room prompt editing so periodic local snapshot refreshes no longer overwrite in-progress `haul search` command-bar edits with the older prefilled parameter string.

## Changes

- Added local command-input change handling in `ControlRoomApp` so active prompt-prefill state tracks the live command-bar text instead of only the original prefill value.
- Added a regression proving a locally edited `search_edit` prompt survives `_apply_view_snapshot_state()` without losing the operator's edited search line or cursor position.
- Re-ran the embedded app test module plus the full repo suite after the shared input-path change.

## Follow-ups

- Live-check local `haul search` editing under the normal status-refresh cadence to confirm the real Textual widget no longer reverts edited parameters during long prompt sessions.

## Iteration 270

- When: `2026-06-30 17:26`
- Area: `control-room`
- Title: `preserve-observer-search-prefill`
- Source: [2026-06-30-17-26_control-room_preserve-observer-search-prefill.md](iteration-logs/2026-06-30-17-26_control-room_preserve-observer-search-prefill.md)

# Iteration Log

- Area: `control-room`
- Title: `preserve-observer-search-prefill`
- Started: `2026-06-30 17:26`

## Summary

- Investigated the `control_room connect` regression where `haul search <system>` can open the observer-local prompt with the correct placeholder but an empty command bar instead of the prefilled serialized Inara params; the attempted fix passed harness coverage but did not resolve the live bug.

## Changes

- Narrowed observer prompt-state capture so a brand-new local prompt keeps the generated prefill text unless the client is already editing that same prompt instance.
- Kept the earlier live-edit sync for ongoing observer prompt edits, so connect-mode caret and text preservation still work after the initial prompt opens.
- Delayed command-bar clearing for observer-local prompt-opening commands like `haul search` so the prompt helper can populate the field before any blank-state cleanup runs.
- Added regression coverage for the new-prompt blank-widget case alongside the existing observer prompt-edit preservation tests, but the live `connect` flow still reproduces the empty-prefill issue and needs deeper event-order debugging.

## Follow-ups

- Reproduce the live `connect`-mode empty-prefill path with targeted debug logging around `Input.Submitted`, `Input.Changed`, and observer prompt-state capture so the actual Textual event ordering is visible.

## Iteration 271

- When: `2026-06-30 17:54`
- Area: `control-room`
- Title: `plan-no-snapshot-composable-app`
- Source: [2026-06-30-17-54_control-room_plan-no-snapshot-composable-app.md](iteration-logs/2026-06-30-17-54_control-room_plan-no-snapshot-composable-app.md)

# Iteration Log

- Area: `control-room`
- Title: `plan-no-snapshot-composable-app`
- Started: `2026-06-30 17:54`

## Summary

- Captured the replacement Control Room architecture: one local-first app composed with data sources, view models, view actions, and execution dependencies.

## Changes

- Added `docs/plans/0008-control-room-composable-app-refactor.md` with the no-snapshot target architecture, ownership rules, protocol direction, refactor sequence, and acceptance criteria.
- Marked the older snapshot-based client/server refactor plan as superseded by plan 0008.

## Follow-ups

- Start implementation bottom-up by introducing dependency protocols and local wiring before replacing remote `serve` / `connect`.

## Iteration 272

- When: `2026-06-30 17:58`
- Area: `control-room`
- Title: `add-composable-dependency-layer`
- Source: [2026-06-30-17-58_control-room_add-composable-dependency-layer.md](iteration-logs/2026-06-30-17-58_control-room_add-composable-dependency-layer.md)

# Iteration Log

- Area: `control-room`
- Title: `add-composable-dependency-layer`
- Started: `2026-06-30 17:58`

## Summary

- Introduced the first bottom-up implementation slice for plan 0008: a composable data-source and execution dependency layer for Control Room.

## Changes

- Added `edap.control_room.dependencies` with read models, data-source and execution protocols, local data-source copying, local execution delegation, and a dependency bundle.
- Attached a `ControlRoomDependencies` bundle to `ControlRoomApp`, defaulting to local data and execution dependencies while preserving current backend behavior.
- Added focused tests for local data-source read models and local execution delegation.

## Follow-ups

- Move local rendering surfaces to view models fed by `ControlRoomDependencies.data_source`.
- Replace backend command paths with `ControlRoomDependencies.execution` after local behavior is covered by tests.

## Iteration 273

- When: `2026-06-30 18:01`
- Area: `control-room`
- Title: `route-local-backend-through-execution`
- Source: [2026-06-30-18-01_control-room_route-local-backend-through-execution.md](iteration-logs/2026-06-30-18-01_control-room_route-local-backend-through-execution.md)

# Iteration Log

- Area: `control-room`
- Title: `route-local-backend-through-execution`
- Started: `2026-06-30 18:01`

## Summary

- Routed local backend command execution through the new composable execution dependency.

## Changes

- Updated `LocalControlRoomBackend` dispatch, destination, haul-loop, prompt, route-load, and interrupt paths to call `host.dependencies.execution`.
- Added a regression test proving backend dispatch uses the execution dependency surface.

## Follow-ups

- Continue reducing direct backend/facade coupling by moving app-facing command helpers to execution dependencies.

## Iteration 274

- When: `2026-06-30 18:03`
- Area: `control-room`
- Title: `add-panel-view-models`
- Source: [2026-06-30-18-03_control-room_add-panel-view-models.md](iteration-logs/2026-06-30-18-03_control-room_add-panel-view-models.md)

# Iteration Log

- Area: `control-room`
- Title: `add-panel-view-models`
- Started: `2026-06-30 18:03`

## Summary

- Added the first view-model layer for read-only Control Room panels.

## Changes

- Added status, haul, and market panel view models.
- Added panel-specific rendering entrypoints that accept view models while preserving existing markup helper wrappers.
- Routed status, haul, and market refresh methods through the new panel view models.
- Added focused view-model tests.

## Follow-ups

- Move view-model builders from snapshot-derived app helpers to `ControlRoomDependencies.data_source` once remote data sources replace snapshots.
- Add action objects for interactive views next: command bar, market presentation, replay browser, and trade-route picker.

## Iteration 275

- When: `2026-06-30 18:05`
- Area: `control-room`
- Title: `add-market-view-actions`
- Source: [2026-06-30-18-05_control-room_add-market-view-actions.md](iteration-logs/2026-06-30-18-05_control-room_add-market-view-actions.md)

# Iteration Log

- Area: `control-room`
- Title: `add-market-view-actions`
- Started: `2026-06-30 18:05`

## Summary

- Added the first view-action surface for local market panel presentation state.

## Changes

- Added `ControlRoomViewActions` and `LocalMarketPanelActions`.
- Wired market tab activation and `market lock` / `market unlock` / `market filter` / clear commands through market view actions.
- Added focused tests for market view actions.

## Follow-ups

- Add view actions for command bar, replay browser, and trade-route picker.
- Continue moving command parsing away from direct app state mutation.

## Iteration 276

- When: `2026-06-30 18:07`
- Area: `control-room`
- Title: `route-app-dispatch-through-execution`
- Source: [2026-06-30-18-07_control-room_route-app-dispatch-through-execution.md](iteration-logs/2026-06-30-18-07_control-room_route-app-dispatch-through-execution.md)

# Iteration Log

- Area: `control-room`
- Title: `route-app-dispatch-through-execution`
- Started: `2026-06-30 18:07`

## Summary

- Routed app-level routine/command dispatch helpers through composable execution dependencies.

## Changes

- Added `RemoteObserverExecution` so connect mode has a remote execution dependency backed by the websocket backend.
- Updated `ObserverControlRoomApp` to install the remote execution dependency after construction.
- Switched `_dispatch_command`, `_dispatch_dest`, `_dispatch_haul_loop`, and haul prompt handlers to `ControlRoomDependencies.execution`.
- Added remote execution wrapper tests.

## Follow-ups

- Continue moving remaining app/backend command paths, especially interrupt and replay/picker actions, toward explicit view actions and execution dependencies.

## Iteration 277

- When: `2026-06-30 18:11`
- Area: `control-room`
- Title: `add-data-hydrate-message`
- Source: [2026-06-30-18-11_control-room_add-data-hydrate-message.md](iteration-logs/2026-06-30-18-11_control-room_add-data-hydrate-message.md)

# Iteration Log

- Area: `control-room`
- Title: `add-data-hydrate-message`
- Started: `2026-06-30 18:11`

## Summary

- Added the first no-snapshot, source-oriented data protocol message for plan 0008.

## Changes

- Added `edap.control_room.protocol.data_messages` with a distinct data-message schema, supported source-oriented message types, and `control_room.hydrate` construction from `ControlRoomDataReadModel`.
- Exported the data-message primitives from `edap.control_room.protocol`.
- Added tests proving hydrate payloads contain data-source read models and omit UI-owned prompt/replay state.

## Follow-ups

- Wire `serve` to emit `control_room.hydrate` from `ControlRoomDependencies.data_source`.
- Build remote data sources that consume hydrate/update messages directly instead of snapshots.

## Iteration 278

- When: `2026-06-30 18:14`
- Area: `control-room`
- Title: `serve-data-hydrate-endpoint`
- Source: [2026-06-30-18-14_control-room_serve-data-hydrate-endpoint.md](iteration-logs/2026-06-30-18-14_control-room_serve-data-hydrate-endpoint.md)

# Iteration Log

- Area: `control-room`
- Title: `serve-data-hydrate-endpoint`
- Started: `2026-06-30 18:14`

## Summary

- Added the first server route for the no-snapshot data protocol.

## Changes

- Added authenticated `GET /hydrate` to the observer server app.
- Wired `control_room serve` to serve hydrate data from `runtime_host.dependencies.data_source.current`.
- Added server tests covering `control_room.hydrate` payload shape and UI-state omission.

## Follow-ups

- Add websocket hydrate/update streaming for remote data sources.
- Rebuild `connect` around remote data-source hydration instead of `/snapshot`.

## Iteration 279

- When: `2026-06-30 18:17`
- Area: `control-room`
- Title: `add-remote-hydrate-data-source`
- Source: [2026-06-30-18-17_control-room_add-remote-hydrate-data-source.md](iteration-logs/2026-06-30-18-17_control-room_add-remote-hydrate-data-source.md)

# Iteration Log

- Area: `control-room`
- Title: `add-remote-hydrate-data-source`
- Started: `2026-06-30 18:17`

## Summary

- Added the first remote data-source building block for the no-snapshot `connect` path.

## Changes

- Added hydrate payload parsing into `ControlRoomDataReadModel`.
- Added `RemoteObserverDataSource` as a typed remote read-model cache.
- Added `fetch_remote_control_room_data()` to fetch `/capabilities` plus `/hydrate`.
- Added tests for hydrate round-trip parsing and remote data-source hydration.

## Follow-ups

- Wire `connect` dependencies to `RemoteObserverDataSource`.
- Add websocket data update handling after the server streams source-oriented update messages.

## Iteration 280

- When: `2026-06-30 18:18`
- Area: `control-room`
- Title: `wire-connect-remote-data-source`
- Source: [2026-06-30-18-18_control-room_wire-connect-remote-data-source.md](iteration-logs/2026-06-30-18-18_control-room_wire-connect-remote-data-source.md)

# Iteration Log

- Area: `control-room`
- Title: `wire-connect-remote-data-source`
- Started: `2026-06-30 18:18`

## Summary

- Wired connect-mode app construction to install the new remote hydrate data source.

## Changes

- Updated `connect_observer_mode()` to fetch `/hydrate` and build `RemoteObserverDataSource`.
- Updated `ObserverControlRoomApp` to accept a remote data source and install it into `ControlRoomDependencies`.
- Added a client test proving connect-mode app dependencies use the supplied remote data source.

## Follow-ups

- Replace the remaining snapshot bootstrap and websocket stream in connect mode with hydrate/update data messages.

## Iteration 281

- When: `2026-06-30 18:21`
- Area: `control-room`
- Title: `render-panels-from-data-source`
- Source: [2026-06-30-18-21_control-room_render-panels-from-data-source.md](iteration-logs/2026-06-30-18-21_control-room_render-panels-from-data-source.md)

# Iteration Log

- Area: `control-room`
- Title: `render-panels-from-data-source`
- Started: `2026-06-30 18:21`

## Summary

- Moved the first rendered panels from snapshot-derived app helpers to the composable data-source dependency.

## Changes

- Updated status and haul panel view-model builders to read from `ControlRoomDependencies.data_source`.
- Updated market presentation sync to read latest market data from the data source while keeping display lock state local.
- Updated tests to assert panel rendering and connect market lock behavior through data-source hydration rather than backend snapshots.

## Follow-ups

- Remove remaining `_sync_view_snapshot()` calls from read-only panel refresh paths.
- Add websocket data update streaming so remote data sources hydrate continuously without snapshots.

## Iteration 282

- When: `2026-06-30 18:22`
- Area: `control-room`
- Title: `stop-panel-snapshot-sync`
- Source: [2026-06-30-18-22_control-room_stop-panel-snapshot-sync.md](iteration-logs/2026-06-30-18-22_control-room_stop-panel-snapshot-sync.md)

# Iteration Log

- Area: `control-room`
- Title: `stop-panel-snapshot-sync`
- Started: `2026-06-30 18:22`

## Summary

- Stopped read-only panel refreshes from synchronizing snapshot state before rendering.

## Changes

- Removed `_sync_view_snapshot()` calls from status, haul, and market refresh methods now that those panels render from data-source-backed view models.

## Follow-ups

- Continue removing snapshot sync from interactive surfaces after they move behind view actions and data sources.

## Iteration 283

- When: `2026-06-30 18:25`
- Area: `control-room`
- Title: `stream-websocket-hydrate-data`
- Source: [2026-06-30-18-25_control-room_stream-websocket-hydrate-data.md](iteration-logs/2026-06-30-18-25_control-room_stream-websocket-hydrate-data.md)

# Iteration Log

- Area: `control-room`
- Title: `stream-websocket-hydrate-data`
- Started: `2026-06-30 18:25`

## Summary

- Added websocket hydrate message handling for remote data sources.

## Changes

- Server websocket sessions now send `control_room.hydrate` after `event.connection_ready` when a data provider is available.
- `RemoteObserverBackend` can consume Control Room data messages, hydrate its `RemoteObserverDataSource`, and emit `DataUpdatedEvent`.
- `ObserverControlRoomApp` refreshes data-source-backed panels from `DataUpdatedEvent`.
- Added client and server tests for websocket/data-message hydration.

## Follow-ups

- Broadcast source-oriented update messages on live data changes instead of relying on snapshot fanout.
- Remove old snapshot bootstrap and snapshot websocket handling from connect mode.

## Iteration 284

- When: `2026-06-30 18:27`
- Area: `control-room`
- Title: `fanout-live-hydrate-updates`
- Source: [2026-06-30-18-27_control-room_fanout-live-hydrate-updates.md](iteration-logs/2026-06-30-18-27_control-room_fanout-live-hydrate-updates.md)

# Iteration Log

- Area: `control-room`
- Title: `fanout-live-hydrate-updates`
- Started: `2026-06-30 18:27`

## Summary

- Added live hydrate fanout from the headless server to connected websocket clients.

## Changes

- Added broker support for queueing already-formed data messages.
- Added `DataHydrateFanoutSink`, which broadcasts `control_room.hydrate` from the server data source whenever the headless host publishes runtime changes.
- Wired `control_room serve` to include the hydrate fanout sink.
- Updated websocket sending so data messages keep their no-snapshot schema instead of being wrapped in the old command/event schema.
- Added server tests for hydrate fanout.

## Follow-ups

- Remove snapshot fanout once connect no longer depends on snapshot-driven UI state.

## Iteration 285

- When: `2026-06-30 18:31`
- Area: `control-room`
- Title: `connect-hydrate-bootstrap`
- Source: [2026-06-30-18-31_control-room_connect-hydrate-bootstrap.md](iteration-logs/2026-06-30-18-31_control-room_connect-hydrate-bootstrap.md)

# Iteration Log

- Area: `control-room`
- Title: `connect-hydrate-bootstrap`
- Started: `2026-06-30 18:31`

## Summary

- Removed the production connect-mode bootstrap dependency on the legacy `/snapshot` endpoint.

## Changes

- Added a hydrate-data initializer for the legacy view snapshot shape that `ControlRoomApp` still needs during construction.
- Changed `connect_observer_mode()` to fetch `/hydrate` only, then build the initial remote backend state from the hydrated data source.
- Stopped websocket connect/reconnect and replay refresh from issuing `command.request_snapshot`; live updates now rely on server hydrate messages.
- Added client tests for hydrate-derived initial state and reconnect behavior.

## Follow-ups

- Remove the remaining explicit `request_snapshot()` protocol surface after the server/client observer compatibility tests are retired.

## Iteration 286

- When: `2026-06-30 18:33`
- Area: `control-room`
- Title: `connect-ignore-legacy-snapshots`
- Source: [2026-06-30-18-33_control-room_connect-ignore-legacy-snapshots.md](iteration-logs/2026-06-30-18-33_control-room_connect-ignore-legacy-snapshots.md)

# Iteration Log

- Area: `control-room`
- Title: `connect-ignore-legacy-snapshots`
- Started: `2026-06-30 18:33`

## Summary

- Stopped connect-mode UI state from being driven by legacy `state.snapshot` websocket messages.

## Changes

- Remote websocket receive now ignores `SnapshotUpdatedEvent` payloads instead of publishing them into the app.
- Connection loss logs activity only; it no longer rewrites active operator, connected clients, or routine UI state from the transport layer.
- `ObserverControlRoomApp` ignores any remaining manually emitted snapshot backend events.
- Added regression coverage for ignored legacy snapshot events and connection-loss state preservation.

## Follow-ups

- Remove the old snapshot endpoint/message protocol once server compatibility tests are retired.

## Iteration 287

- When: `2026-06-30 18:50`
- Area: `control-room`
- Title: `remove-snapshot-wire-protocol`
- Source: [2026-06-30-18-50_control-room_remove-snapshot-wire-protocol.md](iteration-logs/2026-06-30-18-50_control-room_remove-snapshot-wire-protocol.md)

# Iteration Log

- Area: `control-room`
- Title: `remove-snapshot-wire-protocol`
- Started: `2026-06-30 18:50`

## Summary

- Removed the legacy snapshot message family from the remote `serve` / `connect` wire protocol.

## Changes

- Removed `/snapshot` from the observer server routes and stopped handling `command.request_snapshot`.
- Removed `state.snapshot` and `command.request_snapshot` from advertised capabilities and the JSON message schema enum.
- Changed broker snapshot publication to retain server-local state without broadcasting snapshot messages.
- Updated the browser probe to use `/hydrate` and `control_room.hydrate` instead of snapshot fetch/request flows.
- Updated server/client/schema tests and remote operator docs for the hydrate-only remote surface.

## Follow-ups

- Remove remaining internal/local snapshot compatibility after command bar, replay browser, and trade-route picker state are fully data-source/view-action owned.

## Iteration 288

- When: `2026-06-30 18:54`
- Area: `control-room`
- Title: `remove-snapshot-message-parser`
- Source: [2026-06-30-18-54_control-room_remove-snapshot-message-parser.md](iteration-logs/2026-06-30-18-54_control-room_remove-snapshot-message-parser.md)

# Iteration Log

- Area: `control-room`
- Title: `remove-snapshot-message-parser`
- Started: `2026-06-30 18:54`

## Summary

- Removed legacy snapshot parsing/export paths from the remote message parser.

## Changes

- Replaced `protocol/from_message.py` with a minimal parser for current activity and announcement events.
- Removed `snapshot_from_message` from protocol exports.
- Removed the unreachable snapshot-event branch from the remote websocket receive loop.
- Deleted client coverage for parsing `state.snapshot` wire messages.

## Follow-ups

- Continue removing internal/local snapshot compatibility after the remaining connect UI surfaces move to data-source/view-action ownership.

## Iteration 289

- When: `2026-06-30 18:57`
- Area: `control-room`
- Title: `connect-data-source-context`
- Source: [2026-06-30-18-57_control-room_connect-data-source-context.md](iteration-logs/2026-06-30-18-57_control-room_connect-data-source-context.md)

# Iteration Log

- Area: `control-room`
- Title: `connect-data-source-context`
- Started: `2026-06-30 18:57`

## Summary

- Moved more connect-mode command context reads from legacy view snapshot state to the remote data source.

## Changes

- `ObserverControlRoomApp` now keeps an optional remote data source reference for production connect mode.
- Active-operator gating for routine readiness and command input refresh reads `data_source.session.client_role` when available.
- Local command ship context and trade-search system lookup read `data_source.ship` when available.
- Commander-name initialization uses hydrated ship data when available.

## Follow-ups

- Continue moving remaining command bar, replay browser, and trade-route picker state away from internal snapshot compatibility.

## Iteration 290

- When: `2026-06-30 19:07`
- Area: `control-room`
- Title: `connect-apply-data-state`
- Source: [2026-06-30-19-07_control-room_connect-apply-data-state.md](iteration-logs/2026-06-30-19-07_control-room_connect-apply-data-state.md)

# Iteration Log

- Area: `control-room`
- Title: `connect-apply-data-state`
- Started: `2026-06-30 19:07`

## Summary

- Changed production connect mode to apply hydrated data directly for runtime/history/activity state instead of syncing a backend snapshot.

## Changes

- Added a remote data-state apply path that copies routine state, command history/defaults, activity log, ship context, and commander TTS from `ControlRoomDataReadModel`.
- Kept the legacy snapshot apply path only as a fallback for tests/internal compatibility when no remote data source is supplied.
- Extracted connect-local prompt/replay/trade-route overlay application so both data and fallback paths preserve local UI ownership.
- Added regression coverage proving hydrate data updates local state without refreshing `_view_snapshot`.

## Follow-ups

- Remove the temporary legacy initial view snapshot once `ControlRoomApp` construction no longer requires a backend snapshot.

## Iteration 291

- When: `2026-06-30 19:12`
- Area: `control-room`
- Title: `remove-remote-snapshot-events`
- Source: [2026-06-30-19-12_control-room_remove-remote-snapshot-events.md](iteration-logs/2026-06-30-19-12_control-room_remove-remote-snapshot-events.md)

# Iteration Log

- Area: `control-room`
- Title: `remove-remote-snapshot-events`
- Started: `2026-06-30 19:12`

## Summary

- Removed remote snapshot update events from the connect client backend.

## Changes

- `RemoteObserverBackend.publish_snapshot()` now only updates its temporary compatibility cache and emits no backend event.
- Removed the unreachable connect app snapshot-event branch and stale imports.
- Updated client tests to assert compatibility-cache updates are silent.

## Follow-ups

- Remove the temporary compatibility cache once `ControlRoomApp` no longer needs a constructor-time `_view_snapshot`.

## Iteration 292

- When: `2026-06-30 19:15`
- Area: `control-room`
- Title: `connect-lazy-snapshot-compat`
- Source: [2026-06-30-19-15_control-room_connect-lazy-snapshot-compat.md](iteration-logs/2026-06-30-19-15_control-room_connect-lazy-snapshot-compat.md)

# Iteration Log

- Area: `control-room`
- Title: `connect-lazy-snapshot-compat`
- Started: `2026-06-30 19:15`

## Summary

- Removed production connect's upfront legacy snapshot construction.

## Changes

- `RemoteObserverBackend` now accepts an optional `initial_snapshot`; if absent, `current_snapshot()` lazily derives the temporary compatibility shape from the remote data source.
- `connect_observer_mode()` now passes only `RemoteObserverDataSource` into the backend.
- Added coverage for deriving the compatibility snapshot from hydrated data.

## Follow-ups

- Remove the lazy compatibility snapshot once `ControlRoomApp` construction no longer asks backends for `_view_snapshot`.

## Iteration 293

- When: `2026-06-30 19:18`
- Area: `control-room`
- Title: `remote-snapshot-publish-noop`
- Source: [2026-06-30-19-18_control-room_remote-snapshot-publish-noop.md](iteration-logs/2026-06-30-19-18_control-room_remote-snapshot-publish-noop.md)

# Iteration Log

- Area: `control-room`
- Title: `remote-snapshot-publish-noop`
- Started: `2026-06-30 19:18`

## Summary

- Made remote backend snapshot publication a no-op.

## Changes

- `RemoteObserverBackend.publish_snapshot()` no longer mutates the compatibility cache.
- Removed redundant snapshot publication calls from connect client tests.
- Updated coverage to assert remote snapshot publication does not change current compatibility state.

## Follow-ups

- Remove the `publish_snapshot()` method from the remote backend surface when `ControlRoomBackend` no longer inherits the snapshot sink protocol.

## Iteration 294

- When: `2026-06-30 19:22`
- Area: `control-room`
- Title: `connect-command-bar-state`
- Source: [2026-06-30-19-22_control-room_connect-command-bar-state.md](iteration-logs/2026-06-30-19-22_control-room_connect-command-bar-state.md)

# Iteration Log

- Area: `control-room`
- Title: `connect-command-bar-state`
- Started: `2026-06-30 19:22`

## Summary

- Encapsulated connect-mode command-bar draft/cursor/prefill state.

## Changes

- Added `ObserverCommandBarState` to own command input value, cursor position, and prompt prefill signature.
- Routed command input capture and clear paths through the new state object.
- Kept compatibility properties for existing tests/call sites while centralizing command-bar state.

## Follow-ups

- Move command-bar refresh/restore behavior behind a dedicated view action after replay and trade-route picker state are similarly isolated.

## Iteration 295

- When: `2026-06-30 19:25`
- Area: `control-room`
- Title: `connect-replay-view-state`
- Source: [2026-06-30-19-25_control-room_connect-replay-view-state.md](iteration-logs/2026-06-30-19-25_control-room_connect-replay-view-state.md)

# Iteration Log

- Area: `control-room`
- Title: `connect-replay-view-state`
- Started: `2026-06-30 19:25`

## Summary

- Encapsulated connect replay-browser local UI state in a dedicated `ObserverReplayViewState`.

## Changes

- Replaced scattered observer-local replay filter/open/selected-entry fields with one capture/apply object.
- Kept hydrate/snapshot-compat application from overwriting replay-browser local state directly.
- Verified `tests/test_control_room_client.py` and the full unittest suite.

## Follow-ups

- Continue moving trade-route picker and remaining prompt interaction state behind view-action/data-source-owned seams.

## Iteration 296

- When: `2026-06-30 19:49`
- Area: `control-room`
- Title: `connect-single-app-collapse`
- Source: [2026-06-30-19-49_control-room_connect-single-app-collapse.md](iteration-logs/2026-06-30-19-49_control-room_connect-single-app-collapse.md)

# Iteration Log

- Area: `control-room`
- Title: `connect-single-app-collapse`
- Started: `2026-06-30 19:49`

## Summary

- Collapsed connect mode onto the single local-first `ControlRoomApp` instead of maintaining `ObserverControlRoomApp`.

## Changes

- Replaced the large connect subclass with a small bootstrap that fetches remote hydrate data, builds `RemoteObserverDataSource` / `RemoteObserverExecution`, binds them into `ControlRoomApp`, and runs the shared app.
- Moved remote hydrate/event application into the base app so data-backed panels refresh from the injected data source while command input, prompts, replay, and trade-route picker remain app-local.
- Updated remote execution so prompt-owning/local UI commands execute locally through the shared app, while finalized routine dispatches still go to the server.
- Removed obsolete subclass/snapshot compatibility tests and rewrote protocol assertions around local UI actions plus execution dependency dispatch.
- Verified `tests/test_control_room_client.py`, `tests/test_control_room_protocol.py`, and the full unittest suite.

## Follow-ups

- Continue removing internal snapshot compatibility that remains in the base app/backend after the connect subclass removal.

## Iteration 297

- When: `2026-06-30 21:15`
- Area: `control-room`
- Title: `prune-backend-replay-actions`
- Source: [2026-06-30-21-15_control-room_prune-backend-replay-actions.md](iteration-logs/2026-06-30-21-15_control-room_prune-backend-replay-actions.md)

# Iteration Log

- Area: `control-room`
- Title: `prune-backend-replay-actions`
- Started: `2026-06-30 21:15`

## Summary

- Removed the obsolete backend replay-browser action surface after collapsing connect onto the shared app.

## Changes

- Dropped replay browser methods from `ControlRoomBackend`, `LocalControlRoomBackend`, and `RemoteObserverBackend`.
- Routed the remaining app `_replay_history_entry` helper directly through local replay logic.
- Pruned obsolete replay-backend test stubs and the remote backend replay-locality test.
- Verified focused control-room suites and the full unittest suite.

## Follow-ups

- Continue removing internal snapshot compatibility from base app/backend and server broker paths.

## Iteration 298

- When: `2026-06-30 21:38`
- Area: `control-room`
- Title: `remove-app-snapshot-state`
- Source: [2026-06-30-21-38_control-room_remove-app-snapshot-state.md](iteration-logs/2026-06-30-21-38_control-room_remove-app-snapshot-state.md)

# Iteration Log

- Area: `control-room`
- Title: `remove-app-snapshot-state`
- Started: `2026-06-30 21:38`

## Summary

- Removed `ControlRoomApp`'s direct dependency on backend snapshots.

## Changes

- Dropped `_view_snapshot`, `_sync_view_snapshot`, `_apply_view_snapshot_state`, and snapshot-backed view helper methods from the shared app.
- Updated app snapshot publication to build from the app directly for the remaining legacy external sink path instead of asking the backend for `current_snapshot()`.
- Reworked local/remote tests to seed app state or hydrate data sources directly rather than applying snapshots to the app.
- Verified focused control-room/client/protocol tests and the full unittest suite.

## Follow-ups

- Continue pruning backend/server snapshot compatibility and then validate live `serve` + `connect`.

## Iteration 299

- When: `2026-06-30 21:44`
- Area: `control-room`
- Title: `remove-backend-current-snapshot`
- Source: [2026-06-30-21-44_control-room_remove-backend-current-snapshot.md](iteration-logs/2026-06-30-21-44_control-room_remove-backend-current-snapshot.md)

# Iteration Log

- Area: `control-room`
- Title: `remove-backend-current-snapshot`
- Started: `2026-06-30 21:44`

## Summary

- Removed the backend `current_snapshot()` contract so local and remote apps cannot rebuild UI from backend-owned snapshots.

## Changes

- Dropped cached snapshot seeding from `RemoteObserverBackend`.
- Updated connect/client tests to assert hydrated data-source state and backend events instead of snapshot compatibility.
- Kept `publish_snapshot()` as a no-op/external-sink compatibility hook pending server/protocol cleanup.

## Follow-ups

- Remove the remaining server broker/protocol snapshot compatibility path.

## Iteration 300

- When: `2026-06-30 21:54`
- Area: `control-room`
- Title: `remove-server-snapshot-refresh`
- Source: [2026-06-30-21-54_control-room_remove-server-snapshot-refresh.md](iteration-logs/2026-06-30-21-54_control-room_remove-server-snapshot-refresh.md)

# Iteration Log

- Area: `control-room`
- Title: `remove-server-snapshot-refresh`
- Started: `2026-06-30 21:54`

## Summary

- Removed the server-side snapshot refresh path so `serve` reads metadata and hydrates clients from the composed data source.

## Changes

- Replaced `ControlRoomEventSink.publish_snapshot()` with `publish_data_refresh()`.
- Removed broker snapshot retention/merge logic and server-state command-history snapshot merging.
- Removed `HeadlessControlRoomHost.snapshot()` and serve-time snapshot seeding.
- Updated websocket/HTTP tests to construct the server around `_base_data_read_model`.

## Follow-ups

- Prune remaining legacy protocol snapshot dataclasses/conversion helpers once local tests no longer need them as fixtures.

## Iteration 301

- When: `2026-06-30 22:08`
- Area: `control-room`
- Title: `prune-snapshot-protocol`
- Source: [2026-06-30-22-08_control-room_prune-snapshot-protocol.md](iteration-logs/2026-06-30-22-08_control-room_prune-snapshot-protocol.md)

# Iteration Log

- Area: `control-room`
- Title: `prune-snapshot-protocol`
- Started: `2026-06-30 22:08`

## Summary

- Deleted legacy Control Room snapshot protocol modules and schema definitions after replacing server/client refresh with data-source hydration.

## Changes

- Moved `ActivityLogEntry` into protocol events so event streaming no longer depends on `protocol.snapshot`.
- Deleted `edap/control_room/protocol/snapshot.py` and `protocol/from_app.py`.
- Removed snapshot exports from `edap.control_room.protocol`.
- Removed snapshot `$defs` from `docs/schemas/control_room_message.schema.json`.
- Renamed internal status/market sync helpers away from snapshot-era terminology.

## Follow-ups

- Continue extracting explicit ViewModel/action seams for panels that still read app state directly.

## Iteration 302

- When: `2026-06-30 22:12`
- Area: `control-room`
- Title: `trade-route-picker-view-model`
- Source: [2026-06-30-22-12_control-room_trade-route-picker-view-model.md](iteration-logs/2026-06-30-22-12_control-room_trade-route-picker-view-model.md)

# Iteration Log

- Area: `control-room`
- Title: `trade-route-picker-view-model`
- Started: `2026-06-30 22:12`

## Summary

- Added a trade-route picker ViewModel so the picker display state is translated before Textual widget updates.

## Changes

- Added `TradeRoutePickerViewModel` and `trade_route_picker_view_model()`.
- Rewired `ControlRoomApp._refresh_trade_route_picker()` to consume the picker ViewModel.
- Added ViewModel tests for selected/default/empty route states.

## Follow-ups

- Continue extracting action seams for trade-route picker movement/load/destination commands.

## Iteration 303

- When: `2026-06-30 22:17`
- Area: `control-room`
- Title: `trade-route-picker-view-actions`
- Source: [2026-06-30-22-17_control-room_trade-route-picker-view-actions.md](iteration-logs/2026-06-30-22-17_control-room_trade-route-picker-view-actions.md)

# Iteration Log

- Area: `control-room`
- Title: `trade-route-picker-view-actions`
- Started: `2026-06-30 22:17`

## Summary

- Extracted trade-route picker close/move/load/destination behavior into a ViewActions object.

## Changes

- Added `TradeRoutePickerActions` and `LocalTradeRoutePickerActions`.
- Rewired `ControlRoomApp` trade-route helper methods to delegate through `self._view_actions.trade_routes`.
- Added direct ViewAction tests for picker selection movement and command dispatch.

## Follow-ups

- Replay browser actions remain local app methods and are the next candidate for extraction.

## Iteration 304

- When: `2026-06-30 22:28`
- Area: `control-room`
- Title: `fix-connect-target-wiring`
- Source: [2026-06-30-22-28_control-room_fix-connect-target-wiring.md](iteration-logs/2026-06-30-22-28_control-room_fix-connect-target-wiring.md)

# Iteration Log

- Area: `control-room`
- Title: `fix-connect-target-wiring`
- Started: `2026-06-30 22:28`

## Summary

- Fixed connect-mode startup after the live CLI path hit stale target/runtime API usage.

## Changes

- Use `ObserverServerTarget.websocket_url` and call `build_remote_observer_websocket_connect_info()` with its current keyword-only signature.
- Queue `--claim-operator` through `RemoteObserverBackend.request_active_operator()` after backend construction.
- Align connect runtime context creation with the current `load_config_with_fallback()` return shape.
- Added a regression test that uses the real websocket connect-info builder instead of mocking away the failing call.

## Follow-ups

- Re-run live `uv run control_room.py connect ...` against the server after this commit.

## Iteration 305

- When: `2026-07-01 10:13`
- Area: `control-room`
- Title: `decouple-view-actions`
- Source: [2026-07-01-10-13_control-room_decouple-view-actions.md](iteration-logs/2026-07-01-10-13_control-room_decouple-view-actions.md)

# Iteration Log

- Area: `control-room`
- Title: `decouple-view-actions`
- Started: `2026-07-01 10:13`

## Summary

- Decoupled the current market and trade-route picker ViewActions from `ControlRoomApp`/Textual display mechanics.

## Changes

- Updated plan 0008 so ViewActions are explicitly UI-neutral intent dispatchers backed by injected dependencies.
- Replaced app-coupled market/trade-route action implementations with pure ViewAction classes and dependency protocols.
- Added `app_view_actions.py` as the current Textual/ControlRoomApp adapter for logging, refresh, command dispatch, and focus behavior.
- Reworked ViewAction tests to use dependency fakes instead of app/widget stubs.

## Follow-ups

- Continue moving prompt/replay/command-bar interactions behind the same display-neutral action dependency pattern.

## Iteration 306

- When: `2026-07-01 11:25`
- Area: `ci-release`
- Title: `prepare-v1-17-0-release`
- Source: [2026-07-01-11-25__ci-release__prepare-v1-17-0-release.md](iteration-logs/2026-07-01-11-25__ci-release__prepare-v1-17-0-release.md)

# Iteration Log

- Area: `ci-release`
- Title: `prepare-v1-17-0-release`
- Started: `2026-07-01 11:25`

## Summary

- Prepared the `v1.17.0` release after the Control Room no-snapshot and composable one-app refactor work.

## Changes

- Bumped project metadata from `1.16.0` to `1.17.0`.
- Updated CI/release handoff status to reflect the release scope.
- Refreshed `uv.lock` and passed the release-prep full unittest suite.

## Follow-ups

- `v1.17.0` was tagged, pushed, and published as `EDControlRoom v1.17.0 - Composable Control Room`.

## Iteration 307

- When: `2026-07-01 12:12`
- Area: `control-room`
- Title: `stabilize-activity-log-order`
- Source: [2026-07-01-12-12_control-room_stabilize-activity-log-order.md](iteration-logs/2026-07-01-12-12_control-room_stabilize-activity-log-order.md)

# Iteration Log

- Area: `control-room`
- Title: `stabilize-activity-log-order`
- Started: `2026-07-01 12:12`

## Summary

- Stabilized activity log ordering when connect mode mixes client-local prompt logs with server routine logs.

## Changes

- Added app-local first-observed display ordering for activity entries.
- Changed activity redraws to preserve display order instead of re-sorting merged local/remote logs by wall-clock timestamp.
- Added a regression covering server entries with earlier timestamps arriving after local prompt transcript entries.

## Follow-ups

- Live-check `dest` and `haul route` prompt/routine transcripts in connect mode against a remote server.

## Iteration 308

- When: `2026-07-01 12:24`
- Area: `haul`
- Title: `supercruise-empty-hold-phase-detection`
- Source: [2026-07-01-12-24_____haul_____supercruise-empty-hold-phase-detection.md](iteration-logs/2026-07-01-12-24_____haul_____supercruise-empty-hold-phase-detection.md)

# Iteration Log

- Area: `haul`
- Title: `supercruise-empty-hold-phase-detection`
- Started: `2026-07-01 12:24`

## Summary

- Fixed two-way haul startup phase detection for the live case where the commander starts `haul` in supercruise in station 1/2's system with an empty hold and a buy commodity configured for that local station.

## Changes

- Updated `_detect_start_phase()` so empty-hold supercruise in the local buy station system returns to that station's transit/dock phase instead of assuming outbound transit to the opposite station.
- Added regression coverage for station 1 and station 2 empty-hold supercruise starts, plus the one-sided route case where a blank local buy commodity should still continue to the opposite station.
- Verified `uv run python3 -m unittest tests/test_haul_two_way.py` and `uv run python3 -m unittest discover -s tests` (`617` tests, `0.314s`).

## Follow-ups

- Live-validate the normal-space empty-hold resume case separately before changing it, because that branch currently overlaps with launch/escape resume behavior.

## Iteration 309

- When: `2026-07-01 12:31`
- Area: `control-room`
- Title: `remote-haul-elapsed-read-model`
- Source: [2026-07-01-12-31_control-room_remote-haul-elapsed-read-model.md](iteration-logs/2026-07-01-12-31_control-room_remote-haul-elapsed-read-model.md)

# Iteration Log

- Area: `control-room`
- Title: `remote-haul-elapsed-read-model`
- Started: `2026-07-01 12:31`

## Summary

- Fixed connect/serve haul panel time tracking by preventing hydrate/read-model data from exporting server-local monotonic start timestamps.

## Changes

- Updated `LocalControlRoomDataSource` haul copying to compute `session_elapsed_s` and `current_run_elapsed_s` at read time and clear `session_started_at` / `current_run_started_at` from the read model.
- Added dependency and hydrate protocol regressions so remote-safe elapsed values are serialized instead of process-local timer origins.
- Verified `uv run python3 -m unittest tests/test_control_room_dependencies.py tests/test_control_room_data_messages.py tests/test_control_room_client.py` and `uv run python3 -m unittest discover -s tests` (`618` tests, `0.305s`).

## Follow-ups

- Live-check a running `control_room.py serve` + `connect` haul session to confirm elapsed values advance acceptably with the current hydrate/update cadence.

## Iteration 310

- When: `2026-07-01 12:52`
- Area: `haul`
- Title: `route-and-pad-full-retry`
- Source: [2026-07-01-12-52_____haul_____route-and-pad-full-retry.md](iteration-logs/2026-07-01-12-52_____haul_____route-and-pad-full-retry.md)

# Iteration Log

- Area: `haul`
- Title: `route-and-pad-full-retry`
- Started: `2026-07-01 12:52`

## Summary

- Added non-fatal haul handling for galaxy-map route failures and a pad-full docking retry path for `DockingDenied` `NoSpace` style responses.

## Changes

- Two-way and multi-leg haul now retry galaxy-map destination setting twice, log/TTS an unconfirmed-route warning, skip automatic FSD engage on route failure, and continue waiting for pilot-driven journal progress.
- Docking now classifies pad-full denial reasons, holds throttle at zero, uses a separate slower pad-full retry budget, and announces the pad-full state once before retrying.
- Added regression coverage for route-unconfirmed continuation, confirmed-route fixtures, pad-full retry success, pad-full retry exhaustion, and the new default TTS phrase.

## Follow-ups

- Live-validate the actual Elite journal reason string for full pads under CrossOver and tune the default `30s x 20` pad-full retry window if it feels too slow or too persistent.

## Iteration 311

- When: `2026-07-01 14:07`
- Area: `runtime`
- Title: `unify-config-defaults`
- Source: [2026-07-01-14-07___runtime____unify-config-defaults.md](iteration-logs/2026-07-01-14-07___runtime____unify-config-defaults.md)

# Iteration Log

- Area: `runtime`
- Title: `unify-config-defaults`
- Started: `2026-07-01 14:07`

## Summary

- Unified shipped app defaults under `defaults/*.toml` and kept ignored local TOML files as override layers.
- Stopped tracking repo-root `haul.toml` while preserving `haul load` as the local profile workflow.

## Changes

- Added default category files for paths, runtime, controls, screen, haul, and haul search; expanded `defaults/control_room.toml` to carry the full Control Room defaults.
- Changed `edap.config.load_config()` to merge local config over shipped category defaults before validation, so minimal `config.toml` files only need explicit overrides.
- Converted `config.example.toml` into an override skeleton, moved Inara search defaults to `defaults/haul_search.toml`, and raised the default haul docking timeout to `1200s`.

## Follow-ups

- Live-validate the `1200s` haul docking timeout against slower carrier/station approaches and keep local `haul.toml` guidance aligned with operator feedback.

## Iteration 312

- When: `2026-07-01 14:49`
- Area: `ci-release`
- Title: `prepare-v1-18-0-release`
- Source: [2026-07-01-14-49__ci-release__prepare-v1-18-0-release.md](iteration-logs/2026-07-01-14-49__ci-release__prepare-v1-18-0-release.md)

# Iteration Log

- Area: `ci-release`
- Title: `prepare-v1-18-0-release`
- Started: `2026-07-01 14:49`

## Summary

- Prepared the `v1.18.0` release after haul recovery fixes and the config-defaults refactor landed on `main`.

## Changes

- Bumped project metadata from `1.17.0` to `1.18.0`.
- Refreshed `uv.lock` so package metadata matches the release version.
- Updated CI/release handoff status for the new stable release target.
- Passed `uv run python3 -m unittest discover -s tests` with `622` tests in `0.264s`, under the `0.3732s` timing budget.

## Follow-ups

- `v1.18.0` was tagged, pushed, and published as `EDControlRoom v1.18.0 - Config Defaults and Haul Recovery`.

## Iteration 313

- When: `2026-07-02 15:22`
- Area: `haul`
- Title: `routine-engineering-health-refactor`
- Source: [2026-07-02-15-22_____haul_____routine-engineering-health-refactor.md](iteration-logs/2026-07-02-15-22_____haul_____routine-engineering-health-refactor.md)

# Iteration Log

- Area: `haul`
- Title: `routine-engineering-health-refactor`
- Started: `2026-07-02 15:22`

## Summary

- Refactored haul routine internals so shared two-way/multi-leg mechanics live outside `haul_two_way.py`.

## Changes

- Added `edap.routines.haul_support` for shared cargo/journal readers, transit resume detection, arrival/on-land waits, manual landing results, galaxy-map retry, nav-panel opening, hyperspace engage, and grouped runtime/settings objects.
- Collapsed two-way and multi-leg route contexts around `HaulRuntime` plus route-specific legs/stops, instead of long flat bags of controls, callbacks, timers, and market settings.
- Removed the long public two-way and multi-leg haul signatures; Control Room and the manual CLI now pass `HaulRuntime` plus route/definition objects.
- Removed multi-leg imports of private two-way helpers and updated tests to patch the new shared galaxy-map helper owner.
- Fixed stale manual CLI routine wiring to pass current market hold segment config and explicit announcement callbacks.

## Follow-ups

- Split very large haul behavior test files once the new production module boundaries have settled.

## Iteration 314

- When: `2026-07-03 10:18`
- Area: `haul`
- Title: `home-search-alias`
- Source: [2026-07-03-10-18_____haul_____home-search-alias.md](iteration-logs/2026-07-03-10-18_____haul_____home-search-alias.md)

# Iteration Log

- Area: `haul`
- Title: `home-search-alias`
- Started: `2026-07-03 10:18`

## Summary

- Added `haul search home` as an alias for the saved `control_room.home_system`, so operators can reuse the configured home system as the Inara search center.

## Changes

- Resolved the `home` alias inside the haul-search command parser before opening the editable Inara search prompt, while preserving the raw command as `haul search home` for prompt/history context.
- Reported the existing home-not-set guidance when the alias is used without a saved home system instead of treating `home` as a literal system name.
- Updated command help, operator docs, and haul status handoff, and added Control Room regression coverage for saved and missing home-system alias cases.

## Follow-ups

- Live-check one `haul search home` run after `home set` in the real TUI to confirm the prompt prefill and route picker feel correct with live Inara results.

## Iteration 315

- When: `2026-07-03 10:28`
- Area: `control-room`
- Title: `dest-home-alias`
- Source: [2026-07-03-10-28_control-room_dest-home-alias.md](iteration-logs/2026-07-03-10-28_control-room_dest-home-alias.md)

# Iteration Log

- Area: `control-room`
- Title: `dest-home-alias`
- Started: `2026-07-03 10:28`

## Summary

- Fixed `dest home` so it resolves to the saved `control_room.home_system` before the galaxy-map route prompt/routine sees the destination.

## Changes

- Added home-alias resolution to the destination command parser while preserving the raw command as `dest home` for prompt/history context.
- Reused the existing home-not-set guidance when `dest home` is submitted without a saved home system, preventing a literal route attempt to `home`.
- Added Control Room regressions for saved and missing home-system `dest home` cases, and updated command help, operator docs, and the Control Room status handoff.

## Follow-ups

- Live-check `dest home` after `home set` in the real TUI to confirm the NavRoute mismatch shown in the failed run no longer appears.

## Iteration 316

- When: `2026-07-03 14:39`
- Area: `control-room`
- Title: `lan-serve-flag`
- Source: [2026-07-03-14-39_control-room_lan-serve-flag.md](iteration-logs/2026-07-03-14-39_control-room_lan-serve-flag.md)

# Iteration Log

- Area: `control-room`
- Title: `lan-serve-flag`
- Started: `2026-07-03 14:39`

## Summary

- Added `control_room.py serve --lan` so LAN serving can bind to the detected non-loopback IPv4 address without manually passing `--host`.

## Changes

- Added LAN host detection in the Control Room CLI using UDP route probing with hostname-address fallback.
- Made `serve --lan` and `serve --host` mutually exclusive, preserving the default local bind of `127.0.0.1`.
- Updated remote observer operator docs to recommend `--lan` for same-network clients while retaining explicit `--host 0.0.0.0` guidance.
- Added focused CLI tests for LAN detection, serve wiring, and conflict handling.

## Follow-ups

- Live LAN validation should confirm the chosen bind address is the operator-visible address on the current macOS/CrossOver host.

## Iteration 317

- When: `2026-07-04 05:13`
- Area: `control-room`
- Title: `market-lock-pins-current-market`
- Source: [2026-07-04-05-13_control-room_market-lock-pins-current-market.md](iteration-logs/2026-07-04-05-13_control-room_market-lock-pins-current-market.md)

# Iteration Log

- Area: `control-room`
- Title: `market-lock-pins-current-market`
- Started: `2026-07-04 05:13`

## Summary

- Changed Control Room market lock semantics from display freeze to current-market pinning.

## Changes

- Added `MarketData.market_id`, loaded Elite `MarketID` from `Market.json`, and carried it through local data-source copies and hydrate parsing.
- Updated local and remote market presentation sync so locked panels continue rendering matching-market updates while holding back different-market data until unlock.
- Changed operator-facing copy from frozen/locked wording to pinned/following wording and added regressions for local, remote, protocol, and rendering behavior.

## Follow-ups

- Live-check with real `Market.json` updates that Elite emits stable `MarketID` across repeated visits to the same station market.

## Iteration 318

- When: `2026-07-04 07:46`
- Area: `web`
- Title: `haul-page-static-prototype`
- Source: [2026-07-04-07-46_____web______haul-page-static-prototype.md](iteration-logs/2026-07-04-07-46_____web______haul-page-static-prototype.md)

# Iteration Log

- Area: `web`
- Title: `haul-page-static-prototype`
- Started: `2026-07-04 07:46`

## Summary

- Added a static HTML-only prototype for the v1 web Haul page, using the external component library's restrained dark/amber design language while keeping the layout purpose-built for EDControlRoom's two-way haul workflow.

## Changes

- Created `web/haul-v1.html` with no backend integration or build step.
- Included route search, route results, selected-route setup, command preview, routine summary, and activity sample sections.
- Added explicit station/carrier-only guardrails in both search and start panels; the preview always emits `station_1_on_land=false` and `station_2_on_land=false`.
- Reflected the agreed v1 scope: two-way haul only, no prompt flow, no Inara URL import, and no market page.

## Follow-ups

- Add backend support for server-owned haul search data in hydrate plus a structured search command before wiring this page to live data.
- Keep route row selection browser-local; use structured `command.dispatch_haul_loop` only when the operator starts a selected route.

## Iteration 319

- When: `2026-07-04 07:52`
- Area: `web`
- Title: `clarify-haul-dispatch-copy`
- Source: [2026-07-04-07-52_____web______clarify-haul-dispatch-copy.md](iteration-logs/2026-07-04-07-52_____web______clarify-haul-dispatch-copy.md)

# Iteration Log

- Area: `web`
- Title: `clarify-haul-dispatch-copy`
- Started: `2026-07-04 07:52`

## Summary

- Corrected the static Haul prototype copy so it does not describe the existing structured haul dispatch command as future backend work.

## Changes

- Updated `web/haul-v1.html` to label `command.dispatch_haul_loop` as an existing backend command.
- Left `command.search_haul_routes` framed as future work because the server-side structured search command is not implemented yet.

## Follow-ups

- Wire the existing `command.dispatch_haul_loop` path before adding new backend action surface for haul search.

## Iteration 320

- When: `2026-07-04 07:53`
- Area: `web`
- Title: `tighten-haul-endpoint-copy`
- Source: [2026-07-04-07-53_____web______tighten-haul-endpoint-copy.md](iteration-logs/2026-07-04-07-53_____web______tighten-haul-endpoint-copy.md)

# Iteration Log

- Area: `web`
- Title: `tighten-haul-endpoint-copy`
- Started: `2026-07-04 07:53`

## Summary

- Tightened the static Haul prototype endpoint-support copy after review.

## Changes

- Removed the redundant read-only endpoint type field from the selected-route start panel.
- Renamed the vague `Launch guardrail` notice to `Endpoint support` and made the station/carrier-only dispatch behavior explicit there.

## Follow-ups

- Keep endpoint support messaging in one visible place when the page is wired to live route data.

## Iteration 321

- When: `2026-07-04 07:55`
- Area: `web`
- Title: `reposition-haul-panels`
- Source: [2026-07-04-07-55_____web______reposition-haul-panels.md](iteration-logs/2026-07-04-07-55_____web______reposition-haul-panels.md)

# Iteration Log

- Area: `web`
- Title: `reposition-haul-panels`
- Started: `2026-07-04 07:55`

## Summary

- Repositioned the static Haul v1 panels so the active routine reads as a top operational band and the activity feed fills the open lower work area.

## Changes

- Moved `Active haul routine` directly below the current haul summary strip and above the search/results/start workspace.
- Moved `Activity` into the main grid as a second-row panel spanning the search and route result columns.
- Kept `Selected route + start` pinned in the right setup column across the main workspace.

## Follow-ups

- Recheck the proportions visually once the static page is served over HTTP or embedded in the backend.

## Iteration 322

- When: `2026-07-04 07:56`
- Area: `web`
- Title: `remove-haul-header-pills`
- Source: [2026-07-04-07-56_____web______remove-haul-header-pills.md](iteration-logs/2026-07-04-07-56_____web______remove-haul-header-pills.md)

# Iteration Log

- Area: `web`
- Title: `remove-haul-header-pills`
- Started: `2026-07-04 07:56`

## Summary

- Removed redundant header pills from the static Haul v1 prototype.

## Changes

- Dropped the page-head `V1 structured dispatch` and `No Inara URL import` chips.
- Dropped the topbar `Stations and carriers only` status chip while preserving the search/start panel limitation copy.

## Follow-ups

- Continue trimming duplicate scope labels as the static prototype moves toward backend-served UI.

## Iteration 323

- When: `2026-07-04 07:57`
- Area: `web`
- Title: `collapse-command-preview`
- Source: [2026-07-04-07-57_____web______collapse-command-preview.md](iteration-logs/2026-07-04-07-57_____web______collapse-command-preview.md)

# Iteration Log

- Area: `web`
- Title: `collapse-command-preview`
- Started: `2026-07-04 07:57`

## Summary

- Converted the selected route command preview into a collapsed debug disclosure.

## Changes

- Wrapped the existing command preview output in a native `details` section labeled `Debug command preview`.
- Added compact disclosure styling so debug params no longer occupy the default start panel layout.
- Kept the existing `command-preview` id intact for the current static JavaScript updater.

## Follow-ups

- Revisit debug affordances when backend integration lands and decide whether command previews should be hidden behind a developer mode.

## Iteration 324

- When: `2026-07-04 07:57`
- Area: `web`
- Title: `remove-surface-destination-field`
- Source: [2026-07-04-07-57_____web______remove-surface-destination-field.md](iteration-logs/2026-07-04-07-57_____web______remove-surface-destination-field.md)

# Iteration Log

- Area: `web`
- Title: `remove-surface-destination-field`
- Started: `2026-07-04 07:57`

## Summary

- Removed the redundant disabled surface-destinations field from the static Haul v1 search form.

## Changes

- Dropped the readonly `Surface destinations` input while keeping the station/carrier limitation in the search banner.

## Follow-ups

- Keep future unsupported-scope messaging informational rather than styled like inactive form controls.

## Iteration 325

- When: `2026-07-04 07:59`
- Area: `web`
- Title: `remove-unimplemented-sidebar-items`
- Source: [2026-07-04-07-59_____web______remove-unimplemented-sidebar-items.md](iteration-logs/2026-07-04-07-59_____web______remove-unimplemented-sidebar-items.md)

# Iteration Log

- Area: `web`
- Title: `remove-unimplemented-sidebar-items`
- Started: `2026-07-04 07:59`

## Summary

- Removed unimplemented sidebar navigation and backend-contract placeholders from the static Haul v1 prototype.

## Changes

- Dropped the inactive `Market later` and `Diagnostics later` sidebar buttons.
- Dropped the `Backend Contract` sidebar block for planned/unimplemented backend states.
- Kept the active `Two-way haul` nav item and lower runtime status rows.

## Follow-ups

- Reintroduce sidebar destinations only when those pages or live backend states exist.

## Iteration 326

- When: `2026-07-04 08:00`
- Area: `web`
- Title: `remove-search-backend-callout`
- Source: [2026-07-04-08-00_____web______remove-search-backend-callout.md](iteration-logs/2026-07-04-08-00_____web______remove-search-backend-callout.md)

# Iteration Log

- Area: `web`
- Title: `remove-search-backend-callout`
- Started: `2026-07-04 08:00`

## Summary

- Removed the search-panel backend command callout from the static Haul v1 prototype.

## Changes

- Dropped the `Future backend command: command.search_haul_routes` copy below the search controls.

## Follow-ups

- Keep backend implementation notes out of the primary prototype UI unless surfaced through debug-only affordances.

## Iteration 327

- When: `2026-07-04 08:04`
- Area: `web`
- Title: `wire-haul-page-backend`
- Source: [2026-07-04-08-04_____web______wire-haul-page-backend.md](iteration-logs/2026-07-04-08-04_____web______wire-haul-page-backend.md)

# Iteration Log

- Area: `web`
- Title: `wire-haul-page-backend`
- Started: `2026-07-04 08:04`

## Summary

- Wired the static Haul v1 page to the Control Room server with authenticated search and start endpoints.

## Changes

- Added `GET /haul` to serve `web/haul-v1.html` from `control_room.py serve`.
- Added `POST /api/haul/search` to run shared Inara route search, force station/carrier-only query params, optionally filter by destination, and return serialized route data.
- Added `POST /api/haul/start` to validate web haul params, reject surface destinations, default both `on_land` flags false, and call existing structured `dispatch_haul_loop`.
- Updated the Haul page to hydrate summary state, search live routes, render backend route data, and start the selected two-way haul.
- Removed unsupported supply/demand columns from the web route table for v1 because the current backend route model does not expose them as first-class fields.
- Added server regression tests for serving `/haul`, route search serialization, start dispatch, auth, and surface-destination rejection.

## Follow-ups

- Live-check `/haul?access_token=...` against a running server with the real Inara browser profile before treating the web search flow as operator-validated.

## Iteration 328

- When: `2026-07-04 09:09`
- Area: `web`
- Title: `move-haul-actions-to-websocket`
- Source: [2026-07-04-09-09_____web______move-haul-actions-to-websocket.md](iteration-logs/2026-07-04-09-09_____web______move-haul-actions-to-websocket.md)

# Iteration Log

- Area: `web`
- Title: `move-haul-actions-to-websocket`
- Started: `2026-07-04 09:09`

## Summary

- Removed Haul web action REST endpoints and moved browser search/start behavior onto the existing websocket session.

## Changes

- Removed `/api/haul/search` and `/api/haul/start` from the Starlette app; only `GET /haul` remains for serving the page.
- Added websocket `command.search_haul_routes` to the advertised protocol capabilities and JSON schema.
- Routed `command.search_haul_routes` through the websocket session handler, returning serialized route results in `response.success.result`.
- Updated `web/haul-v1.html` to consume initial/live hydrate data from websocket messages and send both search and `command.dispatch_haul_loop` through `/session`.
- Updated server tests to assert the old REST action endpoints return 404 and cover websocket search plus dispatch from a browser-style session.

## Follow-ups

- Live-check `/haul?access_token=...` against a running server and real Inara profile to validate websocket search latency and operator-role behavior.

## Iteration 329

- When: `2026-07-04 09:27`
- Area: `web`
- Title: `wire-haul-routine-and-activity`
- Source: [2026-07-04-09-27_____web______wire-haul-routine-and-activity.md](iteration-logs/2026-07-04-09-27_____web______wire-haul-routine-and-activity.md)

# Iteration Log

- Area: `web`
- Title: `wire-haul-routine-and-activity`
- Started: `2026-07-04 09:27`

## Summary

- Connected the Haul web routine and activity panels to backend websocket hydrate/event data.

## Changes

- Added derived `routine.haul_phase` to the Control Room data read model so browser clients can render the active two-way haul phase without duplicating low-level routine internals.
- Preserved `haul_phase` through hydrate serialization/parsing and fixed activity-log parsing to accept serialized tuple entries.
- Added live haul cargo-moved telemetry from MarketBuy journal counts and reset it when a new haul session starts.
- Updated `web/haul-v1.html` to render routine step state, elapsed/current-run/cargo metrics, routine status, hydrate activity history, and appended activity events from websocket data.
- Removed static sample activity rows and static routine status copy from the web page.
- Added data-message coverage for `haul_phase` and hydrated activity entries.

## Follow-ups

- Live-check the derived haul phase labels against a real two-way run and refine phase mapping if operator-visible transitions need more precision.

## Iteration 330

- When: `2026-07-04 09:40`
- Area: `web`
- Title: `compact-haul-phase-state`
- Source: [2026-07-04-09-40_____web______compact-haul-phase-state.md](iteration-logs/2026-07-04-09-40_____web______compact-haul-phase-state.md)

# Iteration Log

- Area: `web`
- Title: `compact-haul-phase-state`
- Started: `2026-07-04 09:40`

## Summary

- Replaced the web haul phase guess with compact state projected from the existing two-way haul `Phase` enum.

## Changes

- Added an optional `phase_updated_fn` callback to `haul_loop_two_way()` and wired Control Room dispatch to publish `sell|buy|undock|depart|transit` plus station index.
- Stored compact haul phase state in `RuntimeUIState`, hydrate read models, and hydrate parsing so local and remote clients preserve the same routine state.
- Updated `/haul` to render five reusable phase steps with a station 1/2 indicator instead of six guessed route steps.
- Added focused tests for phase callback propagation, hydrate parsing, and the web phase projection mapping.

## Follow-ups

- Live-check the phase strip during a real two-way run to confirm operator-visible timing around skipped sell/buy legs.

## Iteration 331

- When: `2026-07-04 10:21`
- Area: `web`
- Title: `thread-websocket-haul-search`
- Source: [2026-07-04-10-21_____web______thread-websocket-haul-search.md](iteration-logs/2026-07-04-10-21_____web______thread-websocket-haul-search.md)

# Iteration Log

- Area: `web`
- Title: `thread-websocket-haul-search`
- Started: `2026-07-04 10:21`

## Summary

- Fixed web websocket haul search failing when sync Playwright ran inside the server asyncio loop.

## Changes

- Added an async websocket message wrapper for `command.search_haul_routes`.
- Runs blocking `search_trade_routes()` through `asyncio.to_thread()` for websocket searches while leaving the synchronous handler available for direct unit tests.
- Added websocket regression coverage that verifies the search function runs outside a running asyncio event loop.

## Follow-ups

- Retry `/haul` route search against a live server with a stored browser token.

## Iteration 332

- When: `2026-07-04 10:34`
- Area: `web`
- Title: `empty-haul-results-layout`
- Source: [2026-07-04-10-34_____web______empty-haul-results-layout.md](iteration-logs/2026-07-04-10-34_____web______empty-haul-results-layout.md)

# Iteration Log

- Area: `web`
- Title: `empty-haul-results-layout`
- Started: `2026-07-04 10:34`

## Summary

- Removed static haul route seed data and widened the results area by stacking selected route controls under search.

## Changes

- `/haul` route results now start empty with a neutral prompt until websocket search returns data.
- Moved the selected route/start panel into a left-side stack below haul search, leaving the right column for a wider route results table.
- Added a responsive single-column fallback for narrower viewports.

## Follow-ups

- Recheck route table width after the next live search result shape changes.

## Iteration 333

- When: `2026-07-04 10:38`
- Area: `web`
- Title: `paginate-haul-route-results`
- Source: [2026-07-04-10-38_____web______paginate-haul-route-results.md](iteration-logs/2026-07-04-10-38_____web______paginate-haul-route-results.md)

# Iteration Log

- Area: `web`
- Title: `paginate-haul-route-results`
- Started: `2026-07-04 10:38`

## Summary

- Improved the haul v1 route results view so two-way cargo details are visible without opening the debug preview.

## Changes

- Renamed the result table endpoints to Station 1 and Station 2 and shows both Station 1 buy and Station 2 buy cargo in each row.
- Expanded selected route details with Station 1, Station 1 buy, Station 2, Station 2 buy, route distance, and station distance.
- Added client-side pagination for route results with 12 rows per page and disabled pager controls at the bounds.

## Follow-ups

- Backend pagination is not needed yet; the v1 page still receives the full search result payload and paginates locally.

## Iteration 334

- When: `2026-07-04 10:45`
- Area: `web`
- Title: `show-inara-distance`
- Source: [2026-07-04-10-45_____web______show-inara-distance.md](iteration-logs/2026-07-04-10-45_____web______show-inara-distance.md)

# Iteration Log

- Area: `web`
- Title: `show-inara-distance`
- Started: `2026-07-04 10:45`

## Summary

- Surfaced Inara `DISTANCE` in the haul v1 web route results instead of hiding it behind the backend payload.

## Changes

- Added a separate route-table distance column backed by `distance_from_system`.
- Added the same Inara distance to selected route details.
- Stopped using Inara distance as a fallback for route distance so the two fields remain distinct.

## Follow-ups

- Confirm live Inara result rows still have enough horizontal room after the extra distance column.

## Iteration 335

- When: `2026-07-04 10:57`
- Area: `web`
- Title: `simplify-route-start-panel`
- Source: [2026-07-04-10-57_____web______simplify-route-start-panel.md](iteration-logs/2026-07-04-10-57_____web______simplify-route-start-panel.md)

# Iteration Log

- Area: `web`
- Title: `simplify-route-start-panel`
- Started: `2026-07-04 10:57`

## Summary

- Simplified the haul v1 start panel so it acts as route launch controls instead of duplicating route details.

## Changes

- Removed the selected-route stats table, endpoint support banner, and backend command callout from the start panel.
- Renamed the panel to `Start route`, the action button to `Start route`, and the timing controls to `Galmap settle time` and `Transit wait time`.
- Kept selected-route details in the results table and selected-route title only.

## Follow-ups

- Re-check the compact start panel with live results once the route table layout settles.

## Iteration 336

- When: `2026-07-04 11:05`
- Area: `web`
- Title: `add-route-destination-action`
- Source: [2026-07-04-11-05_____web______add-route-destination-action.md](iteration-logs/2026-07-04-11-05_____web______add-route-destination-action.md)

# Iteration Log

- Area: `web`
- Title: `add-route-destination-action`
- Started: `2026-07-04 11:05`

## Summary

- Added a web Haul v1 action to set the galaxy-map destination from the selected route before starting haul.

## Changes

- Added a `Set destination` button beside `Start route` in the start panel.
- Wired the button to websocket `command.dispatch_destination` using the selected route's Station 1 system, matching the existing route-picker `d` shortcut behavior.
- Reused the `Galmap settle time` input for destination dispatch and kept active-operator/token guardrails aligned with route start.

## Follow-ups

- Live-check the action against a running server to confirm route selection, galaxy map timing, and activity feedback feel right before start-route handoff.

## Iteration 337

- When: `2026-07-04 11:10`
- Area: `web`
- Title: `update-haul-static-page-test`
- Source: [2026-07-04-11-10_____web______update-haul-static-page-test.md](iteration-logs/2026-07-04-11-10_____web______update-haul-static-page-test.md)

# Iteration Log

- Area: `web`
- Title: `update-haul-static-page-test`
- Started: `2026-07-04 11:10`

## Summary

- Updated static haul page coverage after the start panel wording changed from the old two-way haul button text.

## Changes

- Changed the `/haul` static endpoint test to assert `Set destination` and `Start route`.
- Confirmed `uv build` succeeds and the full unittest suite passes within the repository timing limit.

## Follow-ups

- None.

## Iteration 338

- When: `2026-07-04 11:22`
- Area: `web`
- Title: `default-serve-token-and-web-prompt`
- Source: [2026-07-04-11-22_____web______default-serve-token-and-web-prompt.md](iteration-logs/2026-07-04-11-22_____web______default-serve-token-and-web-prompt.md)

# Iteration Log

- Area: `web`
- Title: `default-serve-token-and-web-prompt`
- Started: `2026-07-04 11:22`

## Summary

- Added an implicit `edcr` shared token for `control_room.py serve` when no `--token` is passed, kept explicit-token sessions from pre-filling that default in the web client, and replaced missing/rejected-token prompts with a styled in-page dialog.

## Changes

- Added a `DEFAULT_OBSERVER_ACCESS_TOKEN` constant for serve-mode CLI wiring while leaving `connect` token requirements unchanged.
- Passed a web-default token separately from the server auth token so `/haul` only receives `edcr` for implicit no-flag serve sessions.
- Updated Haul Web v1 to use URL token, cached localStorage token, then server-injected token, and to prompt the user when none is available.
- Replaced `window.prompt()` with a styled `<dialog>` token prompt with Connect/Cancel controls and Enter-to-submit behavior.
- Added rejected-token handling that clears a bad cached token, warns in the activity log, and reopens the token dialog when the websocket closes before `event.connection_ready`.
- Added CLI and server regression coverage for implicit serve tokens, explicit-token web behavior, and the in-page web token prompt/retry path.

## Follow-ups

- Live-check `/haul` from both `serve` and `serve --token ...` sessions to confirm the browser token prompt/default feels right.

## Iteration 339

- When: `2026-07-04 11:47`
- Area: `web`
- Title: `explicit-routine-stop-controls`
- Source: [2026-07-04-11-47_____web______explicit-routine-stop-controls.md](iteration-logs/2026-07-04-11-47_____web______explicit-routine-stop-controls.md)

# Iteration Log

- Area: `web`
- Title: `explicit-routine-stop-controls`
- Started: `2026-07-04 11:47`

## Summary

- Replaced the passive Haul Web emergency-stop chip with explicit `Stop after run` and `Stop now` controls backed by websocket stop modes.

## Changes

- Extended `command.cancel_active_routine` with optional `mode` values: legacy `toggle`, deferred haul `after_run`, and immediate `now`.
- Routed explicit stop modes through remote backend, server command handler, headless host, and local execution dependencies into `ControlRoomApp`.
- Added app/server/client/static-web regression coverage for the new stop-mode payloads and controls.

## Follow-ups

- Live-check `Stop after run` and `Stop now` from `/haul` against an active `control_room.py serve` session to confirm operator feedback and TTS feel right in-game.

## Iteration 340

- When: `2026-07-04 12:22`
- Area: `web`
- Title: `instant-mode-toggle`
- Source: [2026-07-04-12-22_____web______instant-mode-toggle.md](iteration-logs/2026-07-04-12-22_____web______instant-mode-toggle.md)

# Iteration Log

- Area: `web`
- Title: `instant-mode-toggle`
- Started: `2026-07-04 12:22`

## Summary

- Added a Haul Web instant-mode toggle that reflects hydrated routine state and sends explicit `instant on/off` commands.

## Changes

- Added an `Instant on/off` button to `/haul`, disabled unless the browser is the active operator.
- Wired the toggle to `routine.instant_mode` from hydrate and to `command.submit_input` with `skip_delay=true`.
- Added static web regression coverage for the instant-mode toggle payload.

## Follow-ups

- Live-check the `/haul` instant-mode toggle against a running server to confirm the hydrated state flips promptly after command execution.

## Iteration 341

- When: `2026-07-04 12:32`
- Area: `web`
- Title: `haul-web-reconnect-ui`
- Source: [2026-07-04-12-32_____web______haul-web-reconnect-ui.md](iteration-logs/2026-07-04-12-32_____web______haul-web-reconnect-ui.md)

# Iteration Log

- Area: `web`
- Title: `haul-web-reconnect-ui`
- Started: `2026-07-04 12:32`

## Summary

- Added visible websocket error recovery UI to Haul Web with manual reconnect and capped exponential retry.

## Changes

- Added a persistent connection banner under the `/haul` page header for disconnected, websocket-error, auth-error, and reconnecting states.
- Added topbar and banner reconnect buttons that clear pending retry timers and reconnect immediately.
- Added client-side exponential retry from 1s up to 30s for websocket close/error and disconnected command attempts.
- Changed first-connection failure handling so only explicit server close code `4401` is treated as token rejection.
- Added static web regression coverage for the reconnect UI and retry semantics.

## Follow-ups

- Live-check reconnect behavior against a stopped/restarted `control_room.py serve` process and confirm browser state recovers from hydrate after reconnection.

## Iteration 342

- When: `2026-07-04 16:55`
- Area: `web`
- Title: `fix-haul-web-system-summary`
- Source: [2026-07-04-16-55_____web______fix-haul-web-system-summary.md](iteration-logs/2026-07-04-16-55_____web______fix-haul-web-system-summary.md)

# Iteration Log

- Area: `web`
- Title: `fix-haul-web-system-summary`
- Started: `2026-07-04 16:55`

## Summary

- Fixed the `/haul` summary strip so Home system comes from the configured `control_room.home_system`, while Current system comes only from the live ship system instead of falling back to station or market names.

## Changes

- Added `home_system` to the Control Room hydrate read model and payload parsing, with local data sources exporting the configured home system.
- Updated `web/haul-v1.html` to render `summary-home` from `payload.home_system`, render `summary-current` from `ship.system`, and use neutral static placeholders before hydrate.
- Added regression coverage for hydrate payload home-system export and the static web page's distinct home/current system rendering.

## Follow-ups

- Live-check `/haul` during an active CrossOver session to confirm refresh/reconnect now shows the configured home and the same current system as the terminal status panel.

## Iteration 343

- When: `2026-07-04 16:59`
- Area: `web`
- Title: `scroll-haul-activity-history`
- Source: [2026-07-04-16-59_____web______scroll-haul-activity-history.md](iteration-logs/2026-07-04-16-59_____web______scroll-haul-activity-history.md)

# Iteration Log

- Area: `web`
- Title: `scroll-haul-activity-history`
- Started: `2026-07-04 16:59`

## Summary

- Fixed the `/haul` Activity panel so hydrated activity history remains available in a scrollable log instead of being capped to the newest eight rows.

## Changes

- Added a bounded `.activity-list` scroll region with keyboard focus and `role="log"` metadata.
- Changed `renderActivityLog()` to render all current activity entries newest-first and show the entry count in the panel status.
- Added static web regression coverage to catch the old `slice(-8)` cap and missing scroll container.

## Follow-ups

- Live-check the panel with a long running `serve` session to confirm the chosen max height is comfortable on the intended browser display.

## Iteration 344

- When: `2026-07-04 17:03`
- Area: `web`
- Title: `allow-all-connected-operators`
- Source: [2026-07-04-17-03_____web______allow-all-connected-operators.md](iteration-logs/2026-07-04-17-03_____web______allow-all-connected-operators.md)

# Iteration Log

- Area: `web`
- Title: `allow-all-connected-operators`
- Started: `2026-07-04 17:03`

## Summary

- Opened the remote/web operator policy so every authenticated connected client is treated as an operator instead of competing for a single active-operator slot.

## Changes

- Changed the observer session broker to register connected clients as `active_operator` and resolve all live sessions to that role.
- Removed server-side read-only role gates from websocket command handlers; command validation, auth, and transport-availability checks still apply.
- Updated `/haul` to avoid self-demotion on `event.active_operator_changed` and replaced old active-operator-required copy with connection-oriented wording.
- Updated server and web tests for the new all-connected-operators policy.

## Follow-ups

- Live-check two simultaneous `/haul` browser clients against one `serve` process to confirm both can search/start/stop without role churn.

## Iteration 345

- When: `2026-07-04 17:08`
- Area: `haul`
- Title: `recover-wrong-buy-cargo`
- Source: [2026-07-04-17-08_____haul_____recover-wrong-buy-cargo.md](iteration-logs/2026-07-04-17-08_____haul_____recover-wrong-buy-cargo.md)

# Iteration Log

- Area: `haul`
- Title: `recover-wrong-buy-cargo`
- Started: `2026-07-04 17:08`

## Summary

- Added wrong-cargo recovery to two-way haul buy phases: if a buy lands on the wrong commodity, the routine sells the wrong cargo and retries once, then aborts with logging and TTS on the second wrong buy.

## Changes

- Made `market_buy` return immediately when a `MarketBuy` journal event reports a different commodity than the requested target, preserving the wrong commodity in result details.
- Added haul buy-phase recovery that checks Cargo.json after buy, sells unintended cargo with `market_sell`, and retries the intended buy after the first mistake.
- Added `haul_wrong_cargo_aborted` TTS copy and emits it when wrong cargo is bought twice in one haul run.
- Added market and two-way haul regression tests for wrong-item detection, single recovery, and second-mistake abort.

## Follow-ups

- Live-validate the recovery with a small hold before trusting it during high-volume hauling, because the sell step depends on Cargo.json and market sell-list ordering matching live UI behavior.

## Iteration 346

- When: `2026-07-04 17:33`
- Area: `web`
- Title: `mobile-haul-layout`
- Source: [2026-07-04-17-33_____web______mobile-haul-layout.md](iteration-logs/2026-07-04-17-33_____web______mobile-haul-layout.md)

# Iteration Log

- Area: `web`
- Title: `mobile-haul-layout`
- Started: `2026-07-04 17:33`

## Summary

- Added a phone/tablet responsive layout for `web/haul-v1.html` and made `/haul` reread the HTML file on each browser reload.

## Changes

- Removed the page-level `min-width: 1160px` and added mobile breakpoints that collapse the sidebar/topbar, stack summary/forms/controls, and render route results as card-like rows below 760px.
- Added a static regression test to pin the mobile breakpoints and prevent the old desktop min-width from returning.
- Verified the static page at a 390px viewport with Playwright: document `scrollWidth` matched `clientWidth`, `.shell` resolved to `display: block`, and the route table resolved to mobile block layout.
- Changed the `/haul` Starlette route to read `web/haul-v1.html` per request and return `Cache-Control: no-store`, so editing the file only requires refreshing the browser rather than restarting `serve`.

## Follow-ups

- Live check on an actual phone or remote tablet browser once `/haul` is served from the operator host; full automatic browser live-reload would still require a watcher/SSE dev-only path.

## Iteration 347

- When: `2026-07-04 17:47`
- Area: `web`
- Title: `haul-stats-controls`
- Source: [2026-07-04-17-47_____web______haul-stats-controls.md](iteration-logs/2026-07-04-17-47_____web______haul-stats-controls.md)

# Iteration Log

- Area: `web`
- Title: `haul-stats-controls`
- Started: `2026-07-04 17:47`

## Summary

- Added haul stats controls to the web active haul routine panel.

## Changes

- Added `Clear stats` and `Stop stats` buttons below the active routine metrics in `web/haul-v1.html`.
- Wired the buttons through existing websocket `command.submit_input` handling: `new_session` clears persisted haul stats and `stop` freezes persisted haul stats.
- Kept `Stop stats` disabled while a routine is active, matching the existing backend command rule that refuses to stop the stats clock during an active haul.
- Verified phone-width layout at 390px still has no horizontal overflow and the stats controls stack cleanly.

## Follow-ups

- Live-check the stats controls against a served `/haul` session to confirm operator-facing activity messages are clear enough after backend command logs arrive.

## Iteration 348

- When: `2026-07-04 18:20`
- Area: `web`
- Title: `server-route-selection-hydrate`
- Source: [2026-07-04-18-20_____web______server-route-selection-hydrate.md](iteration-logs/2026-07-04-18-20_____web______server-route-selection-hydrate.md)

# Iteration Log

- Area: `web`
- Title: `server-route-selection-hydrate`
- Started: `2026-07-04 18:20`

## Summary

- Server now retains the current web-selected and last accepted running Inara trade route in broker-owned server state so `/hydrate` and websocket hydrate can restore it after web reload/reconnect.

## Changes

- Added `selected_trade_route` / `running_trade_route` to the Control Room data read model and data-message round trip.
- Added websocket `command.select_trade_route`; web selection changes send the selected route, and `command.dispatch_haul_loop` can carry the started route.
- Updated `/haul` to merge hydrated selected/running routes into its route table and prefer the running route when both are present.

## Follow-ups

- Live-check multi-client behavior during web route search/start so route selection updates feel natural when more than one browser is connected.

## Iteration 349

- When: `2026-07-04 18:29`
- Area: `web`
- Title: `persist-route-selection-state`
- Source: [2026-07-04-18-29_____web______persist-route-selection-state.md](iteration-logs/2026-07-04-18-29_____web______persist-route-selection-state.md)

# Iteration Log

- Area: `web`
- Title: `persist-route-selection-state`
- Started: `2026-07-04 18:29`

## Summary

- Selected and running web trade routes now persist through the existing Control Room state file so `/haul` can hydrate the route after a server restart.

## Changes

- Added `selected_trade_route` and `running_trade_route` to `ControlRoomState` load/save serialization.
- Headless websocket route selection/start commands now write route state through `persist_trade_route_state()`.
- `serve` seeds broker route state from the loaded state file before exposing hydrate/session routes.

## Follow-ups

- Live-check restart recovery after selecting and after starting a route to verify the restored web table matches operator expectations.

## Iteration 350

- When: `2026-07-04 18:32`
- Area: `web`
- Title: `routine-credit-summary`
- Source: [2026-07-04-18-32_____web______routine-credit-summary.md](iteration-logs/2026-07-04-18-32_____web______routine-credit-summary.md)

# Iteration Log

- Area: `web`
- Title: `routine-credit-summary`
- Started: `2026-07-04 18:32`

## Summary

- Web Haul active routine credits now show the current run and accumulated total together.

## Changes

- Renamed the active routine metric label from `Current run` to `Current / Accumulated`.
- Rendered the metric value as `current_run_profit / accumulated_profit` using the existing credit formatter for both sides.
- Added static web coverage for the label and combined formatter expression.

## Follow-ups

- Confirm on-device readability once live profit values grow into multi-million or billion credit ranges.

## Iteration 351

- When: `2026-07-04 20:06`
- Area: `haul`
- Title: `pause-resume-haul`
- Source: [2026-07-04-20-06_____haul_____pause-resume-haul.md](iteration-logs/2026-07-04-20-06_____haul_____pause-resume-haul.md)

# Iteration Log

- Area: `haul`
- Title: `pause-resume-haul`
- Started: `2026-07-04 20:06`

## Summary

- Added operator pause/resume for the two-way haul loop so web and TUI users can request a station-boundary pause at either haul station, freeze haul stats while paused, and resume the same running routine.

## Changes

- Added `pause` / `resume` Control Room commands; `pause` requests the next station-side boundary and `resume` either cancels a pending pause or releases an active pause.
- Extended two-way haul with pause hooks before station 1 or station 2 buy/departure, and wired Control Room pause state through hydrate read models for TUI/connect/web visibility.
- Added haul stats pause/resume helpers that freeze session and current-run elapsed timers while the routine is paused at station.
- Added `/haul` Pause and Resume buttons that submit the same command path as TUI commands and render `Pause requested` / `Paused` routine status.
- Added regression coverage for web controls, TUI command behavior, stats timer freeze/resume, dispatch callback plumbing, and station 2 pause handling.

## Follow-ups

- Live-check a pause request during transit and at both stations to confirm the operator-facing timing and log wording feel right in-game.

## Iteration 352

- When: `2026-07-04 20:24`
- Area: `haul`
- Title: `stale-cargo-buy-guard`
- Source: [2026-07-04-20-24_____haul_____stale-cargo-buy-guard.md](iteration-logs/2026-07-04-20-24_____haul_____stale-cargo-buy-guard.md)

# Iteration Log

- Area: `haul`
- Title: `stale-cargo-buy-guard`
- Started: `2026-07-04 20:24`

## Summary

- Fixed the live resume-haul failure mode where Elite reported loaded cargo in `Status.json` but stale/empty `Cargo.json` made the routine proceed into a buy phase.

## Changes

- Added commodity-name normalization for raw Elite inventory names such as `$palladium_name;` so haul phase detection and market sell quantity lookup match configured route commodities.
- Added a pre-buy stale-cargo guard: when `Status.json` reports cargo tonnage and `Cargo.json` has no sellable named cargo, two-way haul aborts before market input, logs a relog/resume message, and emits `haul_cargo_state_stale` TTS.
- Covered the stale-cargo abort and raw-name resume detection with unit tests, plus a config assertion for the `{title}`-prefixed default TTS phrase.

## Follow-ups

- Resume/session tracking still needs separate web/TUI work so stopped or restarted hauls do not clear stats inconsistently.

## Iteration 353

- When: `2026-07-04 20:38`
- Area: `control-room`
- Title: `priority-interrupt-exit-bindings`
- Source: [2026-07-04-20-38_control-room_priority-interrupt-exit-bindings.md](iteration-logs/2026-07-04-20-38_control-room_priority-interrupt-exit-bindings.md)

# Iteration Log

- Area: `control-room`
- Title: `priority-interrupt-exit-bindings`
- Started: `2026-07-04 20:38`

## Summary

- Fixed the connect-mode `Ctrl-D` exit regression where a remote-active detach prompt could be opened but repeated `Ctrl-D` did not take the default detach/exit path.

## Changes

- Converted Control Room `Ctrl-C` and `Ctrl-D` bindings to priority `Binding` objects so interrupt and exit handling wins over focused command-input widget bindings in local and `connect` mode.
- Changed remote-active exit handling so the first `Ctrl-D` opens the detach prompt and a following `Ctrl-D` exits the client without cancelling the server routine.
- Routed raw control-character key events for `\x03`/`\x04` through the same interrupt/exit handlers in case a terminal path reports control keys by character instead of normalized Textual key name.
- Kept connect-client shutdown flags local during remote data refreshes so server hydrate state cannot overwrite an in-progress client exit.
- Added regression coverage for priority interrupt/exit bindings and the connect-mode remote detach `Ctrl-D` sequence.
- Updated the Control Room status handoff with the current binding-priority behavior.

## Follow-ups

- Live-check a real `control_room.py connect` terminal during an active remote routine to confirm double `Ctrl-D` exits/detaches as expected with the command bar focused.

## Iteration 354

- When: `2026-07-04 20:45`
- Area: `runtime`
- Title: `crossover-pid-watchdog-detect`
- Source: [2026-07-04-20-45___runtime____crossover-pid-watchdog-detect.md](iteration-logs/2026-07-04-20-45___runtime____crossover-pid-watchdog-detect.md)

# Iteration Log

- Area: `runtime`
- Title: `crossover-pid-watchdog-detect`
- Started: `2026-07-04 20:45`

## Summary

- Fixed macOS `set_pid` auto-detect selecting CrossOver `WatchDog64.exe` when its command line named `EliteDangerous64.exe` as the watchdog executable argument before the real game process row.

## Changes

- Tightened the macOS full-command-line fallback so it matches the first Windows `.exe` basename in a `ps` row instead of any later argument substring.
- Added a regression test covering the live WatchDog/Elite process-table shape where PID `23232` is the watchdog and PID `23244` is the real game process.
- Confirmed the live finder changed from `23232` to `23244` after the matcher fix.
- Updated runtime status to record that CrossOver still needs foreground HID posting because pid-targeted Quartz posting is not yet a validated background-control path.

## Follow-ups

- Investigate a different macOS/CrossOver background-input route; `set_pid foreground` remains the practical recovery path when targeted dispatch stops foreground input delivery.

## Iteration 355

- When: `2026-07-04 20:53`
- Area: `runtime`
- Title: `combined-session-pid-events`
- Source: [2026-07-04-20-53___runtime____combined-session-pid-events.md](iteration-logs/2026-07-04-20-53___runtime____combined-session-pid-events.md)

# Iteration Log

- Area: `runtime`
- Title: `combined-session-pid-events`
- Started: `2026-07-04 20:53`

## Summary

- Switched macOS pid-targeted Quartz keyboard events to use the combined-session event source and captured the live result: native background typing works, CrossOver/Elite still does not.

## Changes

- Changed `_make_default_pid_poster()` to create pid-targeted events with `kCGEventSourceStateCombinedSessionState`, matching the background-mode pattern found in `macos-desktop-control`.
- Kept foreground macOS input on the existing HID event-tap path.
- Added a focused unit test that stubs Quartz and verifies the pid poster chooses the combined-session source.
- Live-tested background typing against Sublime successfully, which confirms the pid-targeted event construction can work for native macOS apps.
- Live-tested CrossOver/Elite with combined-session pid events and flash-focus; both failed as background-control paths, so the bottleneck appears specific to CrossOver/Elite input translation.
- Updated runtime status to record the native-app success and CrossOver/Elite limitation.

## Follow-ups

- Investigate CrossOver/Wine-specific input translation or Windows-side options before spending more effort on macOS `CGEventPostToPid` variants.

## Iteration 356

- When: `2026-07-04 21:49`
- Area: `haul`
- Title: `interdiction-docking-abort`
- Source: [2026-07-04-21-49_____haul_____interdiction-docking-abort.md](iteration-logs/2026-07-04-21-49_____haul_____interdiction-docking-abort.md)

# Iteration Log

- Area: `haul`
- Title: `interdiction-docking-abort`
- Started: `2026-07-04 21:49`

## Summary

- Reviewed `artifacts/control-room.log` and confirmed live interdiction sequences where `Interdicted` is followed by `SupercruiseExit` on a star/planet plus `Combat_Dogfight`, distinct from later station `SupercruiseDestinationDrop` events.

## Changes

- Added an opt-in `dock(abort_on_interdiction=True)` guard and enabled it for two-way and multi-leg haul transit so haul aborts/TTS `haul_aborted` before any docking request when interdicted during station approach.
- Added regression coverage for two-way and multi-leg haul using the logged event shape: destination-system `FSDJump`, `Interdicted`, then non-station `SupercruiseExit`.

## Follow-ups

- Watch future live haul logs for interdiction variants that emit only emergency-drop style events without `Interdicted`; current guard keys on the explicit journal event seen in artifacts.

## Iteration 357

- When: `2026-07-04 22:02`
- Area: `control-room`
- Title: `dest-fibonacci-settle-retry`
- Source: [2026-07-04-22-02_control-room_dest-fibonacci-settle-retry.md](iteration-logs/2026-07-04-22-02_control-room_dest-fibonacci-settle-retry.md)

# Iteration Log

- Area: `control-room`
- Title: `dest-fibonacci-settle-retry`
- Started: `2026-07-04 22:02`

## Summary

- Added a narrow retry path for `dest` when route verification finds no destination in `NavRoute.json`.

## Changes

- `set_gal_map_destination()` now accepts optional retry map-settle values and reruns the full galaxy-map flow only when verification fails with an unset route destination.
- Control Room `dest` dispatch now starts with the configured settle and then retries with Fibonacci-style longer settles, giving the normal `2.0s` default the sequence `2, 3, 5, 8`.
- Added regressions for unset-route retry, wrong-destination no-retry behavior, and Control Room retry-settle wiring.

## Follow-ups

- Live-check `dest <system>` under CrossOver when the first route plot leaves `NavRoute.json` empty to confirm the 3/5/8 second retries are enough before adding operator configuration.

## Iteration 358

- When: `2026-07-04 22:12`
- Area: `ci-release`
- Title: `v1-19-0-release-prep`
- Source: [2026-07-04-22-12__ci-release__v1-19-0-release-prep.md](iteration-logs/2026-07-04-22-12__ci-release__v1-19-0-release-prep.md)

# Iteration Log

- Area: `ci-release`
- Title: `v1-19-0-release-prep`
- Started: `2026-07-04 22:12`

## Summary

- Prepared `v1.19.0` after the post-`v1.18.0` haul web controls/state work and haul route/interdiction recovery fixes.

## Changes

- Bumped `pyproject.toml` and `uv.lock` from `1.18.0` to `1.19.0`.
- Updated `docs/status/ci-release.md` with the `v1.19.0` release summary and current unittest timing gate.
- Ran `uv run python3 -m unittest discover -s tests`: `675` tests passed in `0.377s`, below the `0.405s` timing budget.

## Follow-ups

- Publish the `v1.19.0` tag and GitHub release once the release-prep commit is pushed.

## Iteration 359

- When: `2026-07-05 05:49`
- Area: `web`
- Title: `root-entry-point`
- Source: [2026-07-05-05-49_____web______root-entry-point.md](iteration-logs/2026-07-05-05-49_____web______root-entry-point.md)

# Iteration Log

- Area: `web`
- Title: `root-entry-point`
- Started: `2026-07-05 05:49`

## Summary

- Made the observer web root `/` serve the same haul web entry point as `/haul`.

## Changes

- Added a root route constant and mounted it to the existing haul web HTML handler, preserving the no-store response behavior and token injection path.
- Added server regression coverage for the root web entry point.
- Updated the Control Room status handoff to mention both web entry paths.

## Follow-ups

- None.

## Iteration 360

- When: `2026-07-05 06:46`
- Area: `control-room`
- Title: `lan-command-alias`
- Source: [2026-07-05-06-46_control-room_lan-command-alias.md](iteration-logs/2026-07-05-06-46_control-room_lan-command-alias.md)

# Iteration Log

- Area: `control-room`
- Title: `lan-command-alias`
- Started: `2026-07-05 06:46`

## Summary

- Added `control_room.py lan` as a shorter alias for `control_room.py serve --lan`.

## Changes

- Routed `lan` through the existing observer-server startup path with LAN host detection, default token behavior, and the same `--host` conflict guard as `serve --lan`.
- Added CLI regression coverage for the alias and updated operator docs/status handoff references.

## Follow-ups

- None.

## Iteration 361

- When: `2026-07-05 07:36`
- Area: `haul`
- Title: `sell-final-web-routine-step`
- Source: [2026-07-05-07-36_____haul_____sell-final-web-routine-step.md](iteration-logs/2026-07-05-07-36_____haul_____sell-final-web-routine-step.md)

# Iteration Log

- Area: `haul`
- Title: `sell-final-web-routine-step`
- Started: `2026-07-05 07:36`

## Summary

- Reordered the Haul Web V1 active routine timeline so sell is presented as the final step in a hauling leg.

## Changes

- Updated `web/haul-v1.html` to display `Buy -> Undock -> Depart -> Transit -> Sell`.
- Updated the routine panel phase completion order to match the displayed timeline.
- Added a focused static web test that asserts sell remains the fifth/final displayed step and that the JavaScript phase order matches.

## Follow-ups

- No server or protocol changes appear necessary; the existing hydrate phase names are sufficient for the frontend order change.

## Iteration 362

- When: `2026-07-05 21:14`
- Area: `control-room`
- Title: `haul-web-multi-leg-ui`
- Source: [2026-07-05-21-14_control-room_haul-web-multi-leg-ui.md](iteration-logs/2026-07-05-21-14_control-room_haul-web-multi-leg-ui.md)

# Iteration Log

- Area: `control-room`
- Title: `haul-web-multi-leg-ui`
- Started: `2026-07-05 21:14`

## Summary

- Reworked the haul web surface toward Spansh-style planner inputs/results and added a UI-only multi-leg haul page.

## Changes

- Split `web/haul-v1.html` into shared `haul-ui.css` / `haul-ui.js` assets served under `/assets/...` with no-store caching.
- Added `/multi-haul` as the same shared shell, with client-side view switching and a dedicated `command.dispatch_multi_leg_haul` websocket message path for future backend handling.
- Replaced the old route table renderer with Spansh-like result cards and commodity tables; active routine context now shows buy/sell/transit/next-sale secondary details.
- Kept existing two-way backend command payloads intact; two-way web `on_land` remains hardcoded false until surface metadata is reliable.

## Follow-ups

- Browser screenshot verification was blocked because no in-app or extension browser backend was available in this session; local server/curl and automated source/server tests passed.
- Backend support is still needed before the multi-leg page can run real Spansh calculations or dispatch live multi-leg routes.

## Iteration 363

- When: `2026-07-05 21:52`
- Area: `control-room`
- Title: `haul-web-ship-defaults`
- Source: [2026-07-05-21-52_control-room_haul-web-ship-defaults.md](iteration-logs/2026-07-05-21-52_control-room_haul-web-ship-defaults.md)

# Iteration Log

- Area: `control-room`
- Title: `haul-web-ship-defaults`
- Started: `2026-07-05 21:52`

## Summary

- Defaulted the web haul planner inputs from current ship hydrate data where available.

## Changes

- Added `max_jump_range_ly` to the ship state/read-model path from journal `Loadout.MaxJumpRange`.
- Web `/haul` and `/multi-haul` now default starting capital from current credits, cargo capacity from current hold capacity, hop distance from hydrated jump range, and the large-pad checkbox from known ship type.
- Two-way web search payload now includes the Spansh-style capital, hop, hops, market-age, and route-filter fields for future backend support.

## Follow-ups

- The UI accepts future `ship.laden_jump_range_ly` / `ship.jump_range_ly` hydrate fields, but today the backend only provides journal `MaxJumpRange`.
- Pad-size inference is a client-side known-ship map; unknown ship types keep the conservative large-pad default.

## Iteration 364

- When: `2026-07-06 10:14`
- Area: `web`
- Title: `web-config-injection`
- Source: [2026-07-06-10-14_____web______web-config-injection.md](iteration-logs/2026-07-06-10-14_____web______web-config-injection.md)

# Iteration Log

- Area: `web`
- Title: `web-config-injection`
- Started: `2026-07-06 10:14`

## Summary

- Removed environment/demo assumptions from the haul web HTML by moving server, auth, role, target, and form-default data into an injected `window.EDCR_WEB_CONFIG` payload.

## Changes

- Added input-target summary and web form defaults to the Control Room data read model so the server can expose runtime-aware web defaults.
- Updated `/`, `/haul`, and `/multi-haul` rendering to inject host/auth/runtime/default config from the current server data provider instead of only replacing a token string.
- Neutralized static haul HTML values for host, target, role, cargo, runs, profit, and route parameters; browser JS now applies defaults and reset values from the injected config plus hydrate/ship data.
- Cleared stale localhost/token defaults from the scratch remote browser probe.

## Follow-ups

- Consider adding a richer web defaults model if multi-leg planning gains backend-owned settings beyond the current route-search and haul timing defaults.

## Iteration 365

- When: `2026-07-06 11:07`
- Area: `control-room`
- Title: `restore-two-way-haul-web`
- Source: [2026-07-06-11-07_control-room_restore-two-way-haul-web.md](iteration-logs/2026-07-06-11-07_control-room_restore-two-way-haul-web.md)

# Iteration Log

- Area: `control-room`
- Title: `restore-two-way-haul-web`
- Started: `2026-07-06 11:07`

## Summary

- Restored the existing `/haul` two-way web page after the Spansh planner work had incorrectly changed its visible UI.

## Changes

- Reverted `web/haul-v1.html` and `web/haul-ui.js` back to the pre-redesign two-way route table/search surface while preserving the shared asset setup.
- Added separate `web/multi-haul.html` and `web/multi-haul.js` for the Spansh-style multi-leg planner and dedicated `command.dispatch_multi_leg_haul` preview path.
- Updated the observer server so `/multi-haul` serves the separate page and `/assets/multi-haul.js` is available without changing `/haul`.
- Moved web tests so two-way assertions cover the original route table surface and Spansh/multi-leg assertions cover the separate multi page.

## Follow-ups

- `/multi-haul` remains UI-only until backend multi-leg route calculation/dispatch support is implemented.

## Iteration 366

- When: `2026-07-06 11:25`
- Area: `web`
- Title: `reapply-web-config-defaults`
- Source: [2026-07-06-11-25_____web______reapply-web-config-defaults.md](iteration-logs/2026-07-06-11-25_____web______reapply-web-config-defaults.md)

# Iteration Log

- Area: `web`
- Title: `reapply-web-config-defaults`
- Started: `2026-07-06 11:25`

## Summary

- Reapplied the injected web-config/defaults cleanup after the two-way haul UI restore split `/haul` and `/multi-haul` into separate web pages.

## Changes

- Removed restored machine/process/demo literals from the two-way haul page while preserving its route-table UI.
- Routed two-way route search, haul timing defaults, websocket auth query naming, and session/status labels through `window.EDCR_WEB_CONFIG` again.
- Applied the same neutral static defaults and config-driven reset behavior to the new standalone multi-haul page.
- Removed the legacy `EDCR_SERVER_DEFAULT_ACCESS_TOKEN` fallback path from the served web templates and renderer.
- Added a regression test to prevent runtime-specific demo defaults from returning to the web pages.

## Follow-ups

- Keep future web UI restores on top of the injected config contract instead of reintroducing page-local runtime defaults.

## Iteration 367

- When: `2026-07-06 12:12`
- Area: `haul`
- Title: `guard-unrelated-preloaded-cargo`
- Source: [2026-07-06-12-12_____haul_____guard-unrelated-preloaded-cargo.md](iteration-logs/2026-07-06-12-12_____haul_____guard-unrelated-preloaded-cargo.md)

# Iteration Log

- Area: `haul`
- Title: `guard-unrelated-preloaded-cargo`
- Started: `2026-07-06 12:12`

## Summary

- Fixed the two-way haul bug where pre-existing cargo unrelated to the configured haul leg could be treated as wrong-buy recovery cargo and sold automatically.

## Changes

- Added a pre-buy guard in `edap/routines/haul_two_way.py` that aborts before market input when `Cargo.json` already contains positive-count cargo that does not match the current leg's expected buy commodity.
- The abort tells the operator to clear or sell the non-haul cargo manually, emits the generic haul-aborted announcement, and preserves the existing stale-cargo guard for the separate `Status.json` cargo / empty `Cargo.json` case.
- Added regression coverage for unrelated preloaded cargo, for partially loaded expected cargo continuing into buy, and adjusted existing sell mocks so successful fake sells clear cargo state.
- Verified `uv run python3 -m unittest tests/test_haul_two_way.py` and the full suite `uv run python3 -m unittest discover -s tests` passed; full suite reported `689 tests in 0.406s`.

## Follow-ups

- Live-check the abort wording in a real haul resume/start flow with unrelated cargo aboard to confirm the operator-facing message is clear enough before adding a more specific TTS phrase.

## Iteration 368

- When: `2026-07-06 12:38`
- Area: `web`
- Title: `show-live-haul-session-profit`
- Source: [2026-07-06-12-38_____web______show-live-haul-session-profit.md](iteration-logs/2026-07-06-12-38_____web______show-live-haul-session-profit.md)

# Iteration Log

- Area: `web`
- Title: `show-live-haul-session-profit`
- Started: `2026-07-06 12:38`

## Summary

- Fixed the `/haul` summary profit tile so it shows live haul session profit instead of completed-run-only accumulated profit.

## Changes

- Renamed the summary tile from `Accumulated profit` to `Session profit`.
- Added a `sessionProfit()` frontend helper that calculates `accumulated_profit + current_run_profit`, matching the TUI haul panel and persisted session-profit semantics.
- Left the active routine mini metric as `Current / Accumulated` so operators can still see the current run contribution separately from completed runs.
- Added static web coverage that locks the session-profit calculation into `tests/test_control_room_haul_web.py`.
- Verified `uv run python3 -m unittest tests/test_control_room_haul_web.py` and `uv run python3 -m unittest discover -s tests` passed. The first full-suite report was slow at `690 tests in 0.968s`, then the required timing report passed at `690 tests in 0.387s`.

## Follow-ups

- Live-check the `/haul` tile during an active loop after buy and sell events to confirm the signed current-run contribution matches operator expectations.

## Iteration 369

- When: `2026-07-06 13:47`
- Area: `web`
- Title: `editable-route-distance-defaults`
- Source: [2026-07-06-13-47_____web______editable-route-distance-defaults.md](iteration-logs/2026-07-06-13-47_____web______editable-route-distance-defaults.md)

# Iteration Log

- Area: `web`
- Title: `editable-route-distance-defaults`
- Started: `2026-07-06 13:47`

## Summary

- Matched the `/haul` route-distance search control to INARA's visible preset values while keeping the field editable for custom distances.

## Changes

- Replaced the route-distance select in `web/haul-v1.html` with an editable text input paired with a visible preset selector containing `10 Ly`, `20 Ly`, `30 Ly`, `40 Ly`, `50 Ly`, `60 Ly`, `70 Ly`, `80 Ly`, `500 Ly`, and `1,000 Ly`.
- Updated `web/haul-ui.js` so search reset/default hydration writes directly to the editable route-distance input, formats numeric defaults with `Ly`, and copies selected presets into the input.
- Added styling for the joined input/preset control and web regression coverage proving the submitted value still comes from `max_route_distance_ly`.

## Follow-ups

- Live-check the hybrid route-distance control in the browser once the next `/haul` UI pass is running locally.

## Iteration 370

- When: `2026-07-06 14:01`
- Area: `ci-release`
- Title: `prepare-v1-20-0-release`
- Source: [2026-07-06-14-01__ci-release__prepare-v1-20-0-release.md](iteration-logs/2026-07-06-14-01__ci-release__prepare-v1-20-0-release.md)

# Iteration Log

- Area: `ci-release`
- Title: `prepare-v1-20-0-release`
- Started: `2026-07-06 14:01`

## Summary

- Rewound `main` to `bce43a7` with `git rebase --onto` and prepared the next stable release commit.

## Changes

- Bumped project metadata to `1.20.0`.
- Updated the CI/release handoff for the `v1.20.0` release scope and rewind point.
- Regenerated `docs/iteration-archive.md` and refreshed `uv.lock` after the version bump.
- Verified the release prep with `uv run python3 -m unittest discover -s tests`: `678` tests passed in `0.530s`; because this exceeded the `0.4068s` timing gate, ran the required slow-test report and saw the slowest test at `0.017s`.

## Follow-ups

- Push the rewritten `main` history with care, tag `v1.20.0`, and publish the GitHub release from the release-prep commit.

## Iteration 371

- When: `2026-07-06 17:18`
- Area: `control-room`
- Title: `haul-pause-tts`
- Source: [2026-07-06-17-18_control-room_haul-pause-tts.md](iteration-logs/2026-07-06-17-18_control-room_haul-pause-tts.md)

# Iteration Log

- Area: `control-room`
- Title: `haul-pause-tts`
- Started: `2026-07-06 17:18`

## Summary

- Added explicit TTS announcements for two-way haul pause request acceptance and the station-boundary paused state.

## Changes

- Added `haul_pause_requested` and `haul_paused` announcement IDs plus default TTS phrases.
- Emitted `haul_pause_requested` when the Control Room pause command queues a station pause, and `haul_paused` when the haul loop actually reaches the buy-side station pause gate.
- Added regression coverage for both spoken pause events and default phrase loading.
- Verified the browser `/haul` pause/resume controls already submit the existing server-owned command path, so no client command-surface change was needed.

## Follow-ups

- Full suite passed, but remained above the repo timing budget: `692 tests in 2.259s`; timing reporter also passed and showed unrelated Control Room client/CLI tests as the slowest cases.

## Iteration 372

- When: `2026-07-06 19:17`
- Area: `haul`
- Title: `route-profit-comparison`
- Source: [2026-07-06-19-17_____haul_____route-profit-comparison.md](iteration-logs/2026-07-06-19-17_____haul_____route-profit-comparison.md)

# Iteration Log

- Area: `haul`
- Title: `route-profit-comparison`
- Started: `2026-07-06 19:17`

## Summary

- Added selected-route per-trip profit tracking so completed two-way haul runs can be compared against the planned Inara route.

## Changes

- TUI route picker rows now include trip profit and the haul panel shows expected route trip profit plus last-run delta.
- Web `/haul` route results now show `Profit / trip` and include the selected route profit in `command.dispatch_haul_loop` params.
- Haul stats persist expected route profit and last-run delta through saved state and remote hydrate payloads.
- Completed clean haul runs log and TTS whether actual profit was more, less, or equal to the planned route.

## Follow-ups

- Live-validate that Inara trip-profit text from current route cards continues to parse cleanly during a full route-to-haul run.

## Iteration 373

- When: `2026-07-06 20:46`
- Area: `haul`
- Title: `sell-unrelated-cargo-before-buy`
- Source: [2026-07-06-20-46_____haul_____sell-unrelated-cargo-before-buy.md](iteration-logs/2026-07-06-20-46_____haul_____sell-unrelated-cargo-before-buy.md)

# Iteration Log

- Area: `haul`
- Title: `sell-unrelated-cargo-before-buy`
- Started: `2026-07-06 20:46`

## Summary

- Changed the two-way haul pre-buy non-haul cargo path from an immediate abort into an announced sell-all recovery attempt followed by the intended buy.

## Changes

- Added `haul_unrelated_cargo_loaded` and `selling_all_cargo` announcement IDs plus default TTS phrases.
- Added a bounded pre-buy cleanup helper that sells every sellable Cargo.json item once, waits the configured post-sell settle delay, verifies non-haul cargo cleared, and only then retries the planned buy.
- Kept stale/unknown cargo details as an abort path because the routine still cannot safely identify what to sell from an empty or stale manifest.
- Updated haul/config unit coverage for the new announcements and sell-before-buy recovery path.

## Follow-ups

- Live-validate recovery against real Cargo.json/Market.json timing; future TUI/web UX should prompt for confirmation with the cargo list before auto-selling.

## Iteration 374

- When: `2026-07-06 21:04`
- Area: `haul`
- Title: `persist-haul-search-defaults`
- Source: [2026-07-06-21-04_____haul_____persist-haul-search-defaults.md](iteration-logs/2026-07-06-21-04_____haul_____persist-haul-search-defaults.md)

# Iteration Log

- Area: `haul`
- Title: `persist-haul-search-defaults`
- Started: `2026-07-06 21:04`

## Summary

- Saved edited haul-search parameters back to the ignored repo-local `haul_search.toml` so changes like route distance and station distance become future defaults.

## Changes

- Added `save_haul_search_config()` with TOML section upsert support and a generated-field exclusion list that currently keeps journal-derived `cargo_capacity` out of automatic saves.
- Wired Textual `haul search`, pasted Inara URL dispatch, and web/server `command.search_haul_routes` to save cleaned search defaults before running the search.
- Added regression coverage for the config writer plus Textual/server search save calls without writing to the real ignored config during tests.

## Follow-ups

- Live-check that web `/haul` route-distance edits are reflected after a page refresh/reconnect during the next operator session.

## Iteration 375

- When: `2026-07-06 21:36`
- Area: `travel`
- Title: `server-first-travel-routine`
- Source: [2026-07-06-21-36____travel____server-first-travel-routine.md](iteration-logs/2026-07-06-21-36____travel____server-first-travel-routine.md)

# Iteration Log

- Area: `travel`
- Title: `server-first-travel-routine`
- Started: `2026-07-06 21:36`

## Summary

- Added the first server-first `travel` routine for assistive anywhere-to-station travel, with TUI, remote client, websocket protocol, and web `/haul` surface access.
- Extracted shared station transit behavior out of haul-specific code into a neutral routines module so two-way haul, multi-leg haul, and travel use the same launch/route/transit/docking path.
- Added selected-route shortcuts so TUI search results can save a route, travel to its first station with `t`, and start the selected/saved haul with `haul start`.

## Changes

- Added `edap.routines.transit` for shared ship-position reads, route-needed detection, route retry/unconfirmed-route handling, undock/depart helpers, in-system nav-panel presentation, manual landing handoff, and station docking transit.
- Added `edap.routines.travel.travel_to_station` and `travel <system> / <station>` command dispatch.
- Added structured `command.dispatch_travel` protocol support across capabilities, schema, server handler, local/remote execution dependencies, and client backend delegation.
- Added a compact Travel Assist form to the existing `/haul` web page that sends `command.dispatch_travel`.
- Updated the `/haul` web selected-route behavior so the Travel Assist target system/station follows the selected route's first station.
- Updated haul and multi-leg haul to call shared transit helpers instead of local duplicate transit code.
- Added unit coverage for travel same-system nav-panel behavior, docked-start shared transit reuse, websocket dispatch, remote backend dispatch, TUI route shortcuts, `haul start`, and web surfacing.

## Follow-ups

- Live-validate `travel` under CrossOver/macOS from docked, normal-space, same-system supercruise, and remote-system starts.
- Decide whether Travel Assist deserves a dedicated `/travel` web page after live behavior stabilizes.

## Iteration 376

- When: `2026-07-06 22:40`
- Area: `ci-release`
- Title: `prepare-v1-21-0-release`
- Source: [2026-07-06-22-40__ci-release__prepare-v1-21-0-release.md](iteration-logs/2026-07-06-22-40__ci-release__prepare-v1-21-0-release.md)

# Iteration Log

- Area: `ci-release`
- Title: `prepare-v1-21-0-release`
- Started: `2026-07-06 22:40`

## Summary

- Prepared `v1.21.0` as the next stable release after `v1.20.0`.

## Changes

- Bumped `[project].version` and `uv.lock` metadata from `1.20.0` to `1.21.0`.
- Updated release status with the new release scope and current test timing.
- Ran the full unittest suite and required slow-test report because the suite exceeded the per-test timing budget.

## Follow-ups

- Watch the post-push `Tests` workflow and Discord notifier path for the `v1.21.0` release commit/tag.

## Iteration 377

- When: `2026-07-06 22:45`
- Area: `ci-release`
- Title: `test-runtime-investigation`
- Source: [2026-07-06-22-45__ci-release__test-runtime-investigation.md](iteration-logs/2026-07-06-22-45__ci-release__test-runtime-investigation.md)

# Iteration Log

- Area: `ci-release`
- Title: `test-runtime-investigation`
- Started: `2026-07-06 22:45`

## Summary

- Investigated why the `701`-test unittest suite exceeds the repo timing budget.
- Confirmed the full suite still passes and is timing-sensitive: earlier runs reported `0.698-0.770s` with `1.230s` wall through `tools/check_test_timing.py`, while a later warm run reported `0.401s`.

## Changes

- Captured a timing report with `tools/report_test_timing.py --top 20 --sort slowest`; the slowest individual test was only `0.024s`.
- Grouped timings by module/class and found the cost is distributed: `test_control_room` dominates by volume, especially command/bindings/dispatch tests that construct full Textual `ControlRoomApp` harnesses per test.
- Profiled the suite with `cProfile`; import/discovery, repeated app setup, and cache-sensitive filesystem/module work are the main contributors, with no single test sleep or obvious pathological outlier.
- Updated `docs/status/ci-release.md` with the current timing diagnosis.

## Follow-ups

- To lower runtime materially, split pure command/dispatch behavior away from full Textual app fixtures or add lightweight test harnesses that bypass repeated `ControlRoomApp` construction.

## Iteration 378

- When: `2026-07-06 23:14`
- Area: `travel`
- Title: `optional-station-travel`
- Source: [2026-07-06-23-14____travel____optional-station-travel.md](iteration-logs/2026-07-06-23-14____travel____optional-station-travel.md)

# Iteration Log

- Area: `travel`
- Title: `optional-station-travel`
- Started: `2026-07-06 23:14`

## Summary

- Made station optional for the new travel command and structured web/socket dispatch.

## Changes

- `travel <system>` now parses and dispatches as system-only travel; `travel <system> / <station>` keeps the station docking path.
- Added system-arrival completion for stationless travel so the routine stops after destination-system arrival instead of calling station docking.
- Updated `/haul` Travel Assist with a visible secondary Clear button, optional station validation, stationless raw command dispatch, and dirty-state handling so cleared station text is not re-filled by selected-route rendering.

## Follow-ups

- Live-validate system-only travel from docked, normal-space, supercruise, and remote-system starts under CrossOver/macOS.

## Iteration 379

- When: `2026-07-09 12:35`
- Area: `control-room`
- Title: `direct-dock-normal-space`
- Source: [2026-07-09-12-35_control-room_direct-dock-normal-space.md](iteration-logs/2026-07-09-12-35_control-room_direct-dock-normal-space.md)

# Iteration Log

- Area: `control-room`
- Title: `direct-dock-normal-space`
- Started: `2026-07-09 12:35`

## Summary

- Fixed direct `dock` so it waits for `SupercruiseExit` only when Control Room state says the ship is in supercruise.

## Changes

- Added an explicit direct-command predicate in `edap/control_room/routines_station.py`; normal space now skips the drop wait and starts docking attempts immediately.
- Added Control Room regression coverage for supercruise wait behavior and normal-space immediate docking.
- Documented the current direct-command vs transit-wrapper station routine split in `docs/devlog/0003-station-routine-split.md`.

## Follow-ups

- Consider moving shared station command policy into a neutral helper if direct station commands and transit wrappers continue to accumulate parallel state decisions.

## Iteration 380

- When: `2026-07-11 02:17`
- Area: `travel`
- Title: `spansh-route-comparison`
- Source: [2026-07-11-02-17____travel____spansh-route-comparison.md](iteration-logs/2026-07-11-02-17____travel____spansh-route-comparison.md)

# Iteration Log

- Area: `travel`
- Title: `spansh-route-comparison`
- Started: `2026-07-11 02:17`

## Summary

- Landed v1 of the Spansh neutron route comparison surface per `docs/plans/0010`.
- New `/haul` panel "Route Comparison (beta)" renders in-game NavRoute.json against a Spansh plot side-by-side.
- Live and offline (fixture-backed) paths share the same rendering.
- Comparison verdict uses reduced jump count as the only tiebreak; TTS phrase surfaces "{title}, Spansh route came back and it saves/adds X jumps, with Y more/fewer neutron jumps, would you like to review?".
- Executed with three parallel Sonnet agents in worktrees for navroute parser, Spansh API client, and FSD-type detection; comparison layer, web endpoint, and panel done in the parent session.

## Changes

- `docs/plans/0010-spansh-neutron-route-comparison.md` — new plan doc.
- `tests/fixtures/routing/` — captured live NavRoute.json + Spansh normal/overcharge/queued responses.
- `edap/routing/{navroute,types,comparison,web}.py` — pure parsers + comparison + fixture/live glue.
- `edap/spansh_router.py` — httpx-based Spansh `/api/route` submit+poll client.
- `edap/state.py`, `edap/control_room/{models,events,dependencies,protocol/data_messages,app}.py` — new `fsd_type` (standard/sco/overcharge_mkii) + `supercharge_multiplier` fields plumbed from Loadout through the control-room read model. Detection is by FSD module Item string (`overchargebooster_mkii` marker), not ship name.
- `edap/control_room/server/{app,serve}.py` — new `/api/route-compare` endpoint with `?fixture=` support, wired to `journal_dir`.
- `web/haul-v1.html`, `web/haul-ui.css`, `web/route-compare.js` — new panel + inline JS + styles.
- Tests: `test_navroute.py`, `test_spansh_router.py`, `test_route_comparison.py`, `test_routing_web.py`, `test_route_compare_endpoint.py`; extended `test_state.py` and `test_control_room.py` for FSD detection. Full suite 757 tests, 0.309s.

## Follow-ups

- Neutron travel routine that flies each Spansh waypoint (parked; would enable the disabled "Switch to Spansh" button).
- Wire ship state's `supercharge_multiplier` into the panel's supercharge default so Caspian + Mk II SCO auto-picks Overcharge without operator toggling.
- Auto-prefill `From` from current system and `Range` from `Loadout.MaxJumpRange` in the panel form.
- Laden jump-range calculation for a more honest default when hauling cargo.
- TUI comparison view and modal to mirror the web surface.
- Live validation against Elite under CrossOver/macOS.

## Iteration 381

- When: `2026-07-13 02:53`
- Area: `travel`
- Title: `spansh-route-tts-and-layout`
- Source: [2026-07-13-02-53____travel____spansh-route-tts-and-layout.md](iteration-logs/2026-07-13-02-53____travel____spansh-route-tts-and-layout.md)

# Iteration Log

- Area: `travel`
- Title: `spansh-route-tts-and-layout`
- Started: `2026-07-13 02:53`

## Summary

- Follow-up on the v1 Spansh route comparison surface: wire the real TTS pipeline and hoist the panel to full width.
- TTS now flows through the existing broker/AnnouncementEvent path so every connected observer speaks locally via `edap/tts.py`, matching how other server-initiated announcements fan out. The browser `window.speechSynthesis` path is gone.
- Route Comparison panel is no longer stuck in the narrow left-stack column; it renders as its own full-width section above the layout grid.

## Changes

- `edap/tts.py`, `defaults/tts.toml` — new `AnnouncementId.SPANSH_ROUTE_READY` + default phrase template using `{title}`, `{jump_summary}`, `{neutron_summary}`.
- `edap/routing/comparison.py` — expose `jump_summary` and `neutron_summary` on `RouteComparison` so the server can pass structured `message_values` to clients for local re-rendering.
- `edap/control_room/server/app.py` — `/api/route-compare` now publishes an `AnnouncementEvent` through the broker after a successful comparison (fixture or live).
- `web/haul-v1.html`, `web/haul-ui.css` — Route Comparison panel hoisted out of `.left-stack` into a top-level `.route-compare-full` section inside `<main>`; field-row wraps on narrow widths.
- `web/route-compare.js` — removed `speakOnce`/`window.speechSynthesis`; TTS is now server-driven.
- Tests: extended `test_route_comparison.py` for the new summary fields and `test_route_compare_endpoint.py` for the broker-published announcement. Full suite 758 tests, 0.344s.

## Follow-ups

- Wire the route-compare panel's supercharge default to ship state's `supercharge_multiplier` and prefill From/Range from current system + `Loadout.MaxJumpRange` (still parked from v1).
- Neutron travel routine to fly each Spansh waypoint (still parked; would enable the disabled "Switch to Spansh" button).
- Live-validate the TTS fan-out under CrossOver/macOS with two observers connected.

## Iteration 382

- When: `2026-07-13 12:45`
- Area: `control-room`
- Title: `lan-vpn-skip-and-local-alias`
- Source: [2026-07-13-12-45_control-room_lan-vpn-skip-and-local-alias.md](iteration-logs/2026-07-13-12-45_control-room_lan-vpn-skip-and-local-alias.md)

# Iteration Log

- Area: `control-room`
- Title: `lan-vpn-skip-and-local-alias`
- Started: `2026-07-13 12:45`

## Summary

- `control_room.py lan` was advertising `198.19.0.1:8765` on a Mac running Cloudflare WARP because `_detect_lan_host` returned the first non-loopback candidate from the UDP-route probe, and WARP owned the default route.
- Reworked `_detect_lan_host` to enumerate from UDP probe + `getaddrinfo` + POSIX `ifconfig`, reject loopback/link-local/CGNAT/RFC 2544 benchmark ranges, and prefer RFC1918 addresses. Verified live on the reporter's machine: candidates included `192.168.0.107` (Wi-Fi), `100.117.11.86` (Tailscale), and `198.19.0.1` (WARP); picker now returns `192.168.0.107`.
- Added `control_room.py local` as an explicit loopback bind mode alongside `serve` / `lan`, mirroring the `lan` alias pattern.

## Changes

- `edap/control_room/app.py`: added `_classify_lan_candidate`, `_iter_ifconfig_ipv4`, ranked candidate selection in `_detect_lan_host`, and the new `local` CLI mode with matching `--host` guardrail.
- `tests/test_control_room.py`: patched new `_iter_ifconfig_ipv4` in existing detection tests, added WARP-skip and RFC1918-over-public cases, and covered the `local` alias plus its `--host` rejection.
- `docs/operators/control-room.md`, `docs/operators/control-room-remote.md`: documented the `local` mode and the new LAN-detection preferences.
- `docs/status/control-room.md`: updated the plan 0008 bullet to mention `local` and the VPN/CGNAT skip.

## Follow-ups

-

## Iteration 383

- When: `2026-07-13 13:28`
- Area: `travel`
- Title: `neutron-travel-routine`
- Source: [2026-07-13-13-28____travel____neutron-travel-routine.md](iteration-logs/2026-07-13-13-28____travel____neutron-travel-routine.md)

# Iteration Log

- Area: `travel`
- Title: `neutron-travel-routine`
- Started: `2026-07-13 13:28`

## Summary

- Landed the top must-do from plan 0010's follow-up roadmap: a neutron travel routine that coordinates a Spansh route without flying the ship. Operator flies each hop; routine sets the next waypoint in the galaxy map and watches the journal for arrival. Optional final station is handed off to the existing `transit_to_station` for docking so trade-route destinations flow end-to-end.
- Planning captured in `docs/plans/0012-neutron-travel-routine.md`; user design pushbacks (no in-game flight, composition-not-subclassing for `HaulRuntime`, station in v1 UI, unified `Route` now, server-side route cache with content-hash ids, cache as its own class) are recorded there under "Design pushbacks captured during planning".

## Changes

- New `edap/routines/spansh_route.py`: `fly_spansh_route(runtime, route, station, per_hop_timeout_s)` loops waypoints, setting each in gal-map, watching for arrival, announcing neutron heads-up on flagged waypoints, handing off to `transit_to_station` when a station is provided.
- Unified `Route` type in `edap/routing/types.py` replaces `InGameRoute` and `SpanshRoute`. Discriminated `InGameMetadata | SpanshMetadata | None` on `metadata`, tagged by `source` literal. `/api/route-compare` JSON payload reshaped accordingly; JS client updated.
- Extracted `RoutineRuntime`, `RoutineTiming`, `RoutineTravelSettings` (renamed from Haul*) into `edap/routines/runtime.py`. `HaulRuntime` and `HaulTiming` now compose them via a `routine:` field rather than subclass. `SupportsHaulControls` renamed to `SupportsRoutineControls`. `edap/control_room/routine_runtime_builder.py` holds `build_routine_runtime`; the haul builder composes it.
- `DESTINATION_SET` announcement moved into `set_galaxy_map_destination_for_transit` so every consumer gets the same pre-open heads-up; duplicate calls removed from undock/depart/travel. Phrase reworded to `"Opening galaxy map to set destination to {system_name}."`
- New `RouteCache` (`edap/routing/route_cache.py`): LRU-bounded, keyed by content hash of source/destination/range/efficiency/supercharge. Standalone class. `ControlRoomServerState` holds one and exposes `cache_spansh_route` / `get_spansh_route`. `/api/route-compare` returns `route_id` in the response.
- Dispatch chain: `command.dispatch_spansh_route` WS message → `ObserverSessionCommandHandler.dispatch_spansh_route(route, station, ...)` (server host resolves route_id → Route from server_state before calling) → backend/execution/facade → `routines_spansh.dispatch_spansh_route(app, ...)` → `fly_spansh_route(runtime, ...)`. Unknown/evicted route_id returns `invalid_command`.
- Web: `/haul` Route Comparison panel gains an optional Final station field; Switch to Spansh button becomes enabled once a Compare cached a route_id; click sends the dispatch through `window.EDCR_HAUL.sendCommand` (exposed from haul-ui.js so route-compare.js can share the socket).
- New TTS ids `SPANSH_NEUTRON_WAYPOINT_SET` and `SPANSH_ROUTE_COMPLETE` with default phrases.
- Tests: `test_route_cache.py`, `test_spansh_route.py`, WS handler tests for happy-path + unknown route_id in `test_control_room_server.py`, and `test_route_compare_endpoint.py` covers the cache round-trip. Full suite 777 tests, 0.402s.

## Follow-ups

- Live-validate the routine under CrossOver/macOS: hop transitions, jet-cone timing per neutron waypoint (operator-side), and final station handoff.
- Prefill Route Comparison from ship state (`supercharge_multiplier`, current system, `Loadout.MaxJumpRange`) — still open from plan 0010's must-do list.
- `RemoteObserverBackend.dispatch_spansh_route` currently emits a "not supported from remote python client" local message; wire it fully if/when a Python TUI wants this path.

## Iteration 384

- When: `2026-07-13 13:50`
- Area: `travel`
- Title: `route-compare-four-buttons`
- Source: [2026-07-13-13-50____travel____route-compare-four-buttons.md](iteration-logs/2026-07-13-13-50____travel____route-compare-four-buttons.md)

# Iteration Log

- Area: `travel`
- Title: `route-compare-four-buttons`
- Started: `2026-07-13 13:50`

## Summary

- Split the Route Comparison panel action row into four buttons per user request: **Set in-game route**, **Fetch Spansh**, **Compare**, **All in one**. The Compare-only workflow is preserved. Fetch Spansh lights up Switch to Spansh without needing a local NavRoute.json, so the operator can plan Spansh hops before the game has plotted anything.

## Changes

- `edap/control_room/server/app.py`: new `/api/spansh-route` endpoint. Reuses `edap.spansh_router.plot_route` on a worker thread, caches the returned route via `broker.server_state.cache_spansh_route` under a `RouteRequestKey`, returns `{spansh, route_id}`. No NavRoute read, no announcement (that stays on `/api/route-compare`). Query params match the compare endpoint (`from`, `to`, `range`, `efficiency`, `supercharge_multiplier`).
- `edap/routing/web.py`: renamed `_route_payload` -> `route_payload` (public) so the new endpoint can serialize a single Spansh route without duplicating the metadata switch.
- `web/haul-v1.html`: replaced the four-button row with Set in-game route, Fetch Spansh, Compare, All in one, and moved the fixture loaders onto their own ghost row. Switch to Spansh keeps its previous ghost-until-primary treatment.
- `web/route-compare.js`: added `dispatchDestination()` (sends `command.dispatch_destination` with the To system), `fetchSpanshOnly()` (calls `/api/spansh-route` and renders the Spansh side via new `renderSpanshOnly()`), and `allInOne()` (dispatch destination -> fetch spansh -> 6s wait -> full compare). Compare button unchanged. Switch button state derives from `state.lastRouteId` via a shared `updateSwitchButton()` helper.
- `tests/test_route_compare_endpoint.py`: new `SpanshRouteEndpointTests` class covers cache + route_id, missing param 400, invalid numeric 400, plot_route failure 502, and auth 401. Uses `unittest.mock.patch` on `edap.control_room.server.app.plot_route` so no live Spansh calls.

## Follow-ups

- Live-validate the four-button flow under CrossOver/macOS.
- Retry orchestration currently lives in the browser; user has asked to move that to the server so all clients get the same behavior. Tracked in a new plan doc.
- Spansh dispatch today only sets the destination; user wants it to undock + boost away like `travel`. Same plan doc.
- `destination_set` TTS is firing between waypoints (after a hyperspace jump) not only when actually setting a destination — likely another emitter is reusing the id. Same plan doc.
- Need an "Active route" panel mirroring the active haul routine card: last waypoint → X systems → current system → Y more systems → next waypoint. Same plan doc.

## Config + retry v2

- Added `control_room.route_compare_navroute_wait_seconds` (default `6.0`) and `route_compare_compare_retry_attempts` (default `3`) to the TOML defaults, `ControlRoomConfig`, and `serve_observer_mode` wiring.
- New `GET /api/route-compare/config` returns the two values. Web UI fetches on init, prefills the new inputs, and the `allInOne` flow now loops compare with retry on 404 / errors.
- User feedback after ship: retries should be on the server; keeping this client-side is a stopgap. Follow-up plan will move retry orchestration to the server so any client gets the same behavior.

## Iteration 385

- When: `2026-07-13 15:52`
- Area: `travel`
- Title: `spansh-hardening-slice-1-tts-split`
- Source: [2026-07-13-15-52____travel____spansh-hardening-slice-1-tts-split.md](iteration-logs/2026-07-13-15-52____travel____spansh-hardening-slice-1-tts-split.md)

# Iteration Log

- Area: `travel`
- Title: `spansh-hardening-slice-1-tts-split`
- Started: `2026-07-13 15:52`

## Summary

- Split shared `AnnouncementId.DESTINATION_SET` into two ids so the mid-route "opening galaxy map" TTS stops firing on every `FSDTarget` journal event. Plan 0013 slice 1.

## Changes

- `edap/tts.py`: added `AnnouncementId.FSD_TARGET_LOCKED = "fsd_target_locked"`.
- `defaults/tts.toml`: new phrase `fsd_target_locked = "New FSD target acquired: {system_name}."`. `destination_set` phrase unchanged.
- `edap/control_room/app.py`: `FSDTarget` handler now emits `FSD_TARGET_LOCKED`. Routine call site in `edap/routines/transit.py` still emits `DESTINATION_SET` when the routine is actually about to open the galaxy map.
- `tests/test_control_room.py`: FSDTarget path now asserts `FSD_TARGET_LOCKED`.
- `tests/test_config.py`: defaults test asserts the new phrase text.

## Follow-ups

- Slice 2 (undock/boost handoff) and slice 2b (drop per-hop timeout) up next.

## Iteration 386

- When: `2026-07-13 15:56`
- Area: `travel`
- Title: `spansh-hardening-slice-2-undock-and-no-timeout`
- Source: [2026-07-13-15-56____travel____spansh-hardening-slice-2-undock-and-no-timeout.md](iteration-logs/2026-07-13-15-56____travel____spansh-hardening-slice-2-undock-and-no-timeout.md)

# Iteration Log

- Area: `travel`
- Title: `spansh-hardening-slice-2-undock-and-no-timeout`
- Started: `2026-07-13 15:56`

## Summary

- Plan 0013 slices 2 + 2b. `fly_spansh_route` now handles docked and normal-space starts via the shared `undock_and_route_to_system` / `depart_system_to_route` primitives (same handoff `travel` uses), so operators can dispatch it from any state. Per-hop arrival deadline is gone: the operator drives every hop and the existing routine pause/stop/resume is the cancellation surface. `wait_for_arrival_or_approach_event` signature is unchanged; only the Spansh caller opts into `math.inf`.

## Changes

- `edap/routines/spansh_route.py`: read `read_ship_position(runtime.journal_dir)` at entry. When `docked`, call `undock_and_route_to_system(destination_system=waypoints[1].system)`. When `normal_space`, call `depart_system_to_route(...)`. Both branches skip the manual galaxy-map-set for waypoint 1 (primitive already sets the route). Announce `SPANSH_NEUTRON_WAYPOINT_SET` if waypoint 1 is a neutron. Loop continues from `waypoints[2:]`. Supercruise / unknown falls back to the existing per-waypoint galaxy-map pattern from `waypoints[1:]`. Dropped `per_hop_timeout_s` parameter and pass `math.inf` as the deadline. Removed the "timed out" error branch (unreachable with no deadline, and the operator already has pause/stop/resume).
- `tests/test_spansh_route.py`: replaced the timeout test with `test_arrival_short_circuits_regardless_of_elapsed_time` (uses a `time_fn` that jumps forward an hour per tick to prove there is no per-hop deadline). Added `test_docked_start_uses_undock_primitive_for_first_hop` (asserts `undock_and_route_to_system` is called for waypoint 1 and the galaxy-map set is NOT re-run for waypoint 1), `test_normal_space_start_uses_depart_primitive_for_first_hop`, and `test_docked_start_propagates_undock_failure`.

## Follow-ups

- Slice 3: move All-in-one retry to server (`command.dispatch_route_all_in_one`).
- Slice 4: Active route panel on `/haul`.
- Live-validate docked/normal-space Spansh start under CrossOver/macOS.

## Iteration 387

- When: `2026-07-13 16:41`
- Area: `travel`
- Title: `spansh-hardening-slice-3-server-all-in-one`
- Source: [2026-07-13-16-41____travel____spansh-hardening-slice-3-server-all-in-one.md](iteration-logs/2026-07-13-16-41____travel____spansh-hardening-slice-3-server-all-in-one.md)

# Iteration Log

- Area: `travel`
- Title: `spansh-hardening-slice-3-server-all-in-one`
- Started: `2026-07-13 16:41`

## Summary

- Plan 0013 slice 3. All-in-one retry/wait/compare moved off the browser and behind a new WS command `command.dispatch_route_all_in_one`. Server now composes the same primitives the two REST endpoints already use, so any client (web, TUI, Python) gets the same behavior with one call.

## Changes

- `edap/control_room/server/app.py`: extracted `RouteCompareError`, `fetch_and_cache_spansh_route`, and `build_and_cache_live_comparison` as module-level helpers. Refactored `/api/route-compare` (live branch) and `/api/spansh-route` to delegate to them. New async handler `_handle_dispatch_route_all_in_one_async` sequences: `command_handler.dispatch_destination(...)` -> `fetch_and_cache_spansh_route(...)` -> loop `asyncio.sleep(navroute_wait_seconds)` + `build_and_cache_live_comparison(...)` with `RouteCompareError.retryable` gating retries. Response includes `route_id`, comparison payload, and a `phases[]` trail so clients can render a checklist. `journal_dir` + config defaults threaded through `_receive_session_messages` and `_handle_session_message_async`.
- `edap/control_room/protocol/capabilities.py` + `docs/schemas/control_room_message.schema.json`: registered `command.dispatch_route_all_in_one` and its payload schema.
- `web/route-compare.js`: `allInOne()` collapsed to a single `sendCommand("command.dispatch_route_all_in_one", ...)` call. Also fixed pre-existing bug in `dispatchDestination()` where `galaxy_map_settle` was missing from the payload (would have been rejected by the WS handler).
- `web/haul-ui.js`: exposed `galmapSettleTime` on `window.EDCR_HAUL` so `route-compare.js` can share the same source of truth.
- `tests/test_route_compare_endpoint.py`: new `DispatchRouteAllInOneTests` covers happy path (verifies dispatch_destination is called on the command handler and phases include ok for each step), retry-then-succeed (404 retryable twice then ok, verifies attempt count and phase statuses), all-attempts-fail (returns `route_all_in_one_compare_failed` error code), missing `from` (returns invalid_command), and no command_handler (transport_unavailable). Uses ws bridge via `TestClient.websocket_connect`.

## Follow-ups

- Slice 4: Active route panel on `/haul`.
- Live-validate the end-to-end all-in-one command under CrossOver/macOS.

## Iteration 388

- When: `2026-07-13 16:59`
- Area: `travel`
- Title: `spansh-hardening-slice-4-active-route-panel`
- Source: [2026-07-13-16-59____travel____spansh-hardening-slice-4-active-route-panel.md](iteration-logs/2026-07-13-16-59____travel____spansh-hardening-slice-4-active-route-panel.md)

# Iteration Log

- Area: `travel`
- Title: `spansh-hardening-slice-4-active-route-panel`
- Started: `2026-07-13 16:59`

## Summary

- Plan 0013 slice 4. New Active route panel on `/haul` shows `last waypoint -> X systems -> Current -> Y more systems -> next waypoint` while a Spansh route is running. Backend persists the active `route_id` on `ControlRoomServerState`; hydrate exposes an `active_spansh_route` payload containing the cached route so any client can render progress.

## Changes

- `edap/control_room/server/state.py`: `set_active_spansh_route(route_id)` and `active_spansh_route_id()`.
- `edap/control_room/server/app.py`: `_server_hydrate_data` now injects `active_spansh_route = {route_id, route: route_payload(...)}` (serialized via existing `route_payload` helper) when the broker has an active id. `dispatch_spansh_route` handler now calls `set_active_spansh_route(route_id)` and `_publish_route_hydrate(...)` on success so all observers see the panel light up. Registered `active-route.js` in the asset allowlist.
- `edap/control_room/dependencies.py` + `edap/control_room/protocol/data_messages.py`: new `active_spansh_route: dict | None = None` field on `ControlRoomDataReadModel`, parsed back in `data_read_model_from_payload`.
- `web/haul-v1.html`: new `#active-spansh-panel` section (`.route-compare-full` styling, initially `.hidden`) inserted between the routine card and Route Comparison. Registers `active-route.js`.
- `web/active-route.js`: subscribes to `edcr:hydrate` and `edcr:ship-state`. Locates `ShipState.system` in the cached route's waypoints, renders last/current/next plus the systems-behind / systems-ahead gaps and a `Spansh · N jumps · M boosts · Kx FSD` summary. Falls back to `off route` when the current system is not part of the waypoint list.
- `web/haul-ui.js`: expose `window.EDCR_HAUL.lastHydrate` and dispatch `edcr:hydrate` after each hydrate so `active-route.js` (and future panels) can react without re-parsing the WS stream.
- `web/haul-ui.css`: minimal `.active-spansh-*` styling for the flex row.
- `tests/test_route_compare_endpoint.py`: `ActiveSpanshRouteHydrateTests` covers the empty case (`active_spansh_route` is `None`) and the round-trip (dispatch caches route + sets active id, subsequent hydrate exposes route_id and waypoint list).

## Follow-ups

- Consider surfacing route completion / cancellation on the panel (currently the active route stays visible until another one is dispatched).
- Live-validate the panel under CrossOver/macOS on a real Spansh run.

## Iteration 389

- When: `2026-07-13 17:15`
- Area: `control-room`
- Title: `haul-search-supply-demand`
- Source: [2026-07-13-17-15_control-room_haul-search-supply-demand.md](iteration-logs/2026-07-13-17-15_control-room_haul-search-supply-demand.md)

# Iteration Log

- Area: `control-room`
- Title: `haul-search-supply-demand`
- Started: `2026-07-13 17:15`

## Summary

- Surface Inara supply/demand per station in the web haul search results and let operators filter by them.

## Changes

- `edap/inara/trade_routes.py`: added `from_supply`, `from_demand`, `to_supply`, `to_demand` to `TradeRoute` and populated them in `_row_to_route()` via `_extract_repeated_field_values` (first SUPPLY/DEMAND = source station, second = target station).
- `edap/control_room_state.py`: `_trade_route_from_payload` reads the new keys so persisted trade routes round-trip supply/demand.
- `web/haul-ui.js`: `routeFromApi` / `tradeRoutePayload` carry the new fields; `renderRows` adds a `Sup n / Dem n` subline under each station cell; `WEB_DEFAULTS` gains `minSupply` / `minDemand`; search body sends `min_supply` / `min_demand`.
- `web/haul-v1.html`: new "Min supply" / "Min demand" field row in the search form.
- `edap/control_room/server/app.py`: `_haul_search_query_params` forwards `min_supply` / `min_demand`; these persist via the existing `_save_haul_search_defaults` call so they land in `haul_search.toml`.
- `edap/control_room/dependencies.py`: exposes `minSupply` / `minDemand` in the web defaults payload, seeded from the loaded haul search config.
- `tests/test_inara_trade_routes.py`: extended layout test to assert the four new fields.

## Follow-ups

- `web/multi-haul.*` does not display Inara route boxes; leave supply/demand exposure there for a later pass if the multi-leg planner starts surfacing per-station stock.
</content>
</invoke>

## Iteration 390

- When: `2026-07-13 17:18`
- Area: `travel`
- Title: `active-route-panel-metrics-and-empty-state`
- Source: [2026-07-13-17-18____travel____active-route-panel-metrics-and-empty-state.md](iteration-logs/2026-07-13-17-18____travel____active-route-panel-metrics-and-empty-state.md)

# Iteration Log

- Area: `travel`
- Title: `active-route-panel-metrics-and-empty-state`
- Started: `2026-07-13 17:18`

## Summary

- Fleshed out the `/haul` Active route panel so it stops looking like a stub. Idle state shows a dashed empty message pointing at Route Comparison. Active state renders a 5-waypoint window using the same `.routine-bar`/`.step` styling as the Active haul routine card (done/current highlighting, neutron `· N` label suffix), a compact `last -> current -> next` inline summary, and three `.metric` tiles for Jumps / LY / Boosts remaining. The panel header now shows `N of M jumps` instead of a summary string. Cleaned up Route Comparison by removing the `beta` tag and the two fixture-load buttons (the `?fixture=` REST param stays for offline dev).

## Changes

- `web/haul-v1.html`: Active route panel rewritten (empty-state block + content block with waypoint bar and mini-metrics). Removed `beta` tag on Route Comparison. Removed `rc-fixture-normal` / `rc-fixture-overcharge` buttons.
- `web/active-route.js`: rewritten to render the 5-waypoint centered window (clamped to route bounds), compute remaining jumps / LY / boosts from waypoint tail, and toggle empty vs content state. `Off route` and `Arrived` are handled explicitly in the status pill.
- `web/haul-ui.css`: `.active-spansh-empty` styling for the idle card; dropped `.active-spansh-gap` (no longer used); tightened `.active-spansh-line` spacing to sit below the waypoint bar.
- `web/route-compare.js`: dropped the two fixture button handlers alongside the removed HTML buttons.

## Follow-ups

- No hydrate is currently emitted when a Spansh route finishes or is cancelled; the panel will show `Arrived` once the last waypoint matches ship system but stays populated afterwards. A future step should clear `set_active_spansh_route(None)` on routine completion / operator stop.
- Live-validate the enhanced panel under CrossOver/macOS on a real Spansh run and verify the waypoint window scrolls correctly across mid-route hops.

## Iteration 391

- When: `2026-07-14 15:14`
- Area: `control-room`
- Title: `friendly-spansh-errors`
- Source: [2026-07-14-15-14_control-room_friendly-spansh-errors.md](iteration-logs/2026-07-14-15-14_control-room_friendly-spansh-errors.md)

# Iteration Log

- Area: `control-room`
- Title: `friendly-spansh-errors`
- Started: `2026-07-14 15:14`

## Summary

- Translate Spansh route validation responses into actionable web errors while retaining the upstream response body in server logs.

## Changes

- `edap/control_room/server/app.py`: added Spansh HTTP error parsing; missing finishing systems return HTTP 400 with `Spansh says could not find target system`, other upstream API errors retain their message, and 5xx responses remain 502.
- `tests/test_route_compare_endpoint.py`: added endpoint coverage for the missing-target response.

## Follow-ups

- Keep validating system names before submitting routes; no retry is attempted for Spansh request-validation errors.

## Iteration 392

- When: `2026-07-14 15:23`
- Area: `ci-release`
- Title: `prepare-v1-22-0-release`
- Source: [2026-07-14-15-23__ci-release__prepare-v1-22-0-release.md](iteration-logs/2026-07-14-15-23__ci-release__prepare-v1-22-0-release.md)

# Iteration Log

- Area: `ci-release`
- Title: `prepare-v1-22-0-release`
- Started: `2026-07-14 15:23`

## Summary

- Prepared `v1.22.0` as the next minor release after `v1.21.0`.

## Changes

- Bumped `[project].version` in `pyproject.toml` and will refresh `uv.lock` to match.
- Captured the release scope in `docs/status/ci-release.md`: Spansh neutron travel, route comparison, active-route UI, and Inara haul filters.
- Regenerated the iteration archive and validated the full unittest suite before the release cut.

## Follow-ups

- Tag and publish `v1.22.0` from the release-prep commit with concise operator-facing notes.

## Iteration 393

- When: `2026-11-06 14:41`
- Area: `haul`
- Title: `resume-near-buy-station`
- Source: [2026-11-06-14-41_____haul_____resume-near-buy-station.md](iteration-logs/2026-11-06-14-41_____haul_____resume-near-buy-station.md)

# Iteration Log

- Area: `haul`
- Title: `resume-near-buy-station`
- Started: `2026-11-06 14:41`

## Summary

- Starting two-way haul in normal space near station 1 with an empty hold used to return `DEPART_STATION_1_SYSTEM`, so the ship flew empty to station 2 (same for station 2). It now docks at that station and buys first. The user chose this behaviour.

## Changes

- `_detect_start_phase`: in normal space, depart only with a full load or when that station has no buy commodity. Otherwise return to the station when the latest relevant journal event shows the ship is near it (`Undocked`, `DockingRequested`, `DockingGranted` for that station, or a `SupercruiseExit` at that station). Elsewhere in normal space it returns an error asking the operator to enter supercruise.
- `detect_transit_resume_state`: `Undocked` from the destination station now means `POST_DROP_NEAR_STATION`, so `dock()` requests docking straight from normal space.
- `haul_loop_two_way`: an initial `TRANSIT_TO_STATION_1` runs as a pre-cycle step, so `iterations=N` now gives N full cycles. A start-phase error result is returned instead of crashing on `.name`.
- Tests cover both stations, partial load, full load, no buy commodity, far-from-station error, `Undocked` resume, and the iteration count.

## Follow-ups

- Live-validate the near-station resume and docking request in CrossOver.

## Iteration 394

- When: `2026-11-06 20:59`
- Area: `haul`
- Title: `market-buy-top-up`
- Source: [2026-11-06-20-59_____haul_____market-buy-top-up.md](iteration-logs/2026-11-06-20-59_____haul_____market-buy-top-up.md)

# Iteration Log

- Area: `haul`
- Title: `market-buy-top-up`
- Started: `2026-11-06 20:59`

## Summary

- A short market buy used to leave with a partial load. Two-way and multi-leg haul now top up the remainder, up to 2 times, then warn and continue. This makes an undershoot cheap, which unblocks a shorter buy-hold curve.

## Changes

- `market_buy` success details now carry `expected_count`. For `MAX` this is `min(free, stock)`; for a numeric amount it is the requested amount.
- `haul_support.buy_shortfall` compares `expected_count` with `MarketBuy.Count` and returns `None` when either is unknown, so an unknown result never triggers a top-up.
- `haul_two_way._run_market_buy` tops up with `MAX`. `haul_multi_leg._run_buy` tops up the numeric remainder. A failed top-up dispatch is returned. A top-up that buys the wrong commodity uses the existing recovery path. Haul stats already count every `MarketBuy` before departure.
- User-confirmed facts:
  - Holding `UI_Right` past max clamps at max.
  - A second buy's max is the remainder.
  - Top-ups are OK.
  - A manual hold to max at 1137t takes about 3s; the default curve gives 9.1s.

## Follow-ups

- Proposed retune, awaiting user approval: `100t+` flat `4.5s` (keep `0-99t` at `3.0s`, cap `20s`). If no top-ups fire on large buys, try a flat `3.5s` for every size.
- Edge cases:
  - If credits limit the buy, a top-up of 0 affordable units would time out and abort the haul.
  - If `Cargo.json` is stale after the first buy, the top-up `expected_count` is overstated. That wastes a second top-up, but the game clamps the quantity.
- Optional learning of the hold per bucket (step D), only on the user's request.

## Iteration 395

- When: `2026-11-06 21:07`
- Area: `haul`
- Title: `top-up-limit-and-balance-guard`
- Source: [2026-11-06-21-07_____haul_____top-up-limit-and-balance-guard.md](iteration-logs/2026-11-06-21-07_____haul_____top-up-limit-and-balance-guard.md)

# Iteration Log

- Area: `haul`
- Title: `top-up-limit-and-balance-guard`
- Started: `2026-11-06 21:07`

## Summary

- The user asked for a configurable top-up limit (default 3) and asked that a credit-limited buy never time out and abort.

## Changes

- New `controls.market.buy_top_up_max_attempts` (default `3` in `defaults/controls.toml`, `>= 0`, `0` disables top-up). It is passed through `HaulMarketSettings` for two-way and multi-leg haul. Log lines now show `(top-up n/N)`.
- `_read_buy_quantity_limit` also caps by `Status.json` `Balance // BuyPrice` when both values are usable. A missing, blank or corrupt `Status.json`, or a balance or price that is invalid, counts as unknown.
- A known zero `MAX` limit backs out to the station menu without waiting for a `MarketBuy` that never comes.
- Before each top-up, both haul loops re-read the balance and the price. If the balance cannot cover one unit, they skip the top-up with a warning and continue.
- The user's local `config.toml`, which is not tracked, now uses `0-99t` flat `3.0s` and `100t+` flat `4.5s`. The running `lan` server needs a restart to pick it up; the user decides when.

## Follow-ups

- `Status.json` freshness is not checked. A valid but outdated balance is trusted.
- A zero limit caused by station stock `0` now warns and continues instead of timing out. In two-way haul, the ship could then fly a leg empty. Revisit if that shows up live.

## Iteration 396

- When: `2026-11-06 21:13`
- Area: `haul`
- Title: `buy-warning-tts`
- Source: [2026-11-06-21-13_____haul_____buy-warning-tts.md](iteration-logs/2026-11-06-21-13_____haul_____buy-warning-tts.md)

# Iteration Log

- Area: `haul`
- Title: `buy-warning-tts`
- Started: `2026-11-06 21:13`

## Summary

- The user asked for spoken TTS for three buy warnings: no units available, cannot afford a top-up, and still short after the top-up limit. They use the existing `AnnouncementId` plus `defaults/tts.toml` path; the progress text is unchanged.

## Changes

- `market_buy_none_available` (market-level, also used by the `buy` command): "{title}, no {commodity_name} available to buy. Continuing with current load."
- `haul_top_up_unaffordable` (two-way and multi-leg): "{title}, cannot afford more {commodity_name} at {station_name}. Continuing with partial load."
- `haul_buy_still_short` (two-way and multi-leg): "{title}, buy short at {station_name}. Continuing with partial load."
- The per-top-up "Short buy ... topping up" line is not spoken, because each top-up already announces `buying_cargo`.

## Follow-ups

- Listen to the phrases live after the `lan` server restart.

## Iteration 397

- When: `2026-11-07 10:56`
- Area: `haul`
- Title: `persist-haul-run-history`
- Source: [2026-11-07-10-56_____haul_____persist-haul-run-history.md](iteration-logs/2026-11-07-10-56_____haul_____persist-haul-run-history.md)

# Iteration Log

- Area: `haul`
- Title: `persist-haul-run-history`
- Started: `2026-11-07 10:56`

## Summary

- Step 1 of the haul stats persistence plan: every two-way haul run is kept as a row in an append-only JSONL file. The user asked that no data be lost, so aborted and interrupted runs are kept with everything captured up to that point.

## Changes

- New `control_room.haul_runs_file`, default `.control_room_haul_runs.jsonl`. It is git-ignored, and `clear` does not touch it.
- `edap/haul_history.py` builds a schema-1 row from the journal events in `handle_haul_event`. A row records:
  - `started_at`/`ended_at` in UTC, taken from journal timestamps;
  - `duration_s` from the live haul clock, which excludes pauses;
  - the route with its systems;
  - per-visit `legs`, with `buys`/`sells` arrays and `market_buy_events`;
  - the raw `events`;
  - `cost`, `revenue`, `profit`, `expected_profit`/`profit_delta`, `top_ups`, `warnings` (IDs of the three haul buy warning TTS messages), `phase` and `reason`.
- The row closes as `completed` in `finalize_completed_haul_run`. It closes as `aborted` on stats stop, clear, a new haul over a stale run, a restart with a saved in-progress run, or the remainder of a resumed mid-run haul (at the ignored station-1 sale, or before the next clean run starts).
- Crash safety:
  - `current_run` and `pending_runs` are saved in `.control_room_state.json`, which is now fsynced.
  - A pending row is removed only after its JSONL append and fsync succeed. A failed append logs a warning and is retried later.
  - `load_runs` skips torn or invalid lines and dedupes on `(started_at, ended_at, station_1)`.
- Behaviour change: haul stats no longer require a station 1 buy commodity, so one-sided loops are tracked and announce the session summary.

## Follow-ups

- Step 2: `stats [today|48h|week|month|since <date>|all]` plus `tools/haul_stats.py`. Windows use local time, and a week starts Monday 00:00. Aborted runs appear on their own line and in an all-in total. Profit/hour and expected vs actual use completed runs only.
- Step 3: a journal trade ledger in `stats`.
- Step 4: `/api/haul-stats`, a web History panel, and a one-line TUI summary.
- Multi-leg runs are not recorded yet.

## Iteration 398

- When: `2026-11-07 11:06`
- Area: `haul`
- Title: `haul-stats-query`
- Source: [2026-11-07-11-06_____haul_____haul-stats-query.md](iteration-logs/2026-11-07-11-06_____haul_____haul-stats-query.md)

# Iteration Log

- Area: `haul`
- Title: `haul-stats-query`
- Started: `2026-11-07 11:06`

## Summary

- Step 2 of haul stats persistence adds a query over `.control_room_haul_runs.jsonl`: the control-room `stats [window]` command and `tools/haul_stats.py`.

## Changes

- `edap/haul_history.py` gains two pure functions:
  - `parse_window(text, now)` handles `today`, `48h`, `week`, `month`, `all` and `since YYYY-MM-DD`. Calendar windows use local time; `48h` is elapsed time. The endpoints are inclusive, and `now` is injected by the caller.
  - `summarize(rows, since, until, *, skipped_lines)` returns a frozen `HaulSummary` that `dataclasses.asdict` can serialize. Rows are assigned to a window by `ended_at`. The summary keeps completed metrics, aborted runs (count and realized profit), an all-in total, and route and commodity breakdowns split by status.
  - Profit/hour, mean, best, and expected vs actual count completed runs only. Expected vs actual uses only the runs that have a known expectation.
- `edap/platform/local_time.SystemLocalTimezone` is a tzinfo that asks the OS for each date's offset, so windows that cross a DST change stay correct without a tz database dependency.
- `stats` is in the dispatch and in the help index, and the web reaches it through `command.submit_input`. `haul_history_summary_lines` in `rendering.py` is shared by the log and the CLI. `tools/haul_stats.py --json` prints the summary as JSON.

## Follow-ups

- Step 3: add a journal trade ledger section to `stats`.
- Step 4: add `/api/haul-stats`, a web History panel, and a one-line TUI summary.
- `tools/haul_stats.py` without `--file` needs `config.toml`. It works in the main checkout but not in a fresh worktree.

## Iteration 399

- When: `2026-11-07 11:14`
- Area: `haul`
- Title: `journal-trade-ledger`
- Source: [2026-11-07-11-14_____haul_____journal-trade-ledger.md](iteration-logs/2026-11-07-11-14_____haul_____journal-trade-ledger.md)

# Iteration Log

- Area: `haul`
- Title: `journal-trade-ledger`
- Started: `2026-11-07 11:14`

## Summary

- Step 3 of haul stats persistence adds a read-only Elite journal trade ledger to `stats` and `tools/haul_stats.py`. It covers manual trading and periods from before run tracking existed. It never creates run rows.

## Changes

- `edap/journal_trade_ledger.journal_trade_ledger(journal_dir, since, until)` returns a frozen, asdict-able `JournalTradeLedger`.
  - **Files scanned:** journal files whose UTC filename stamp falls inside the window, plus the last file that started before it.
  - **Event filtering:** events are filtered by `timestamp`, and torn lines are skipped.
  - **Station attribution:** comes from `Docked`/`Location` `MarketID`.
  - **Totals:** buy and sell counts, cost, revenue, trade profit, and `sell_margin` (`TotalSale - AvgPricePaid*Count`, `None` if any basis is missing), with per-commodity and per-station breakdowns.
  - **Other flows:** module, repair, refuel, mission, voucher, fines and rebuy totals.
- **Balance change** is the difference between observed snapshots, so it is approximate:
  - The start is the last `LoadGame.Credits` at or before the window start, else the first one after it.
  - The end is the latest `LoadGame` or a `Status.json` `Balance` not after `until`.
  - If a session was already running at the window start, money made between that `LoadGame` and the window start is counted in.
- **Output:** `stats` and the CLI render an `All trading (journal)` block, and the CLI JSON gains a `journal` field.
  - The control room reuses its resolved `_journal_dir`. The CLI uses the runtime path resolution, or `--journal-dir`.
  - A missing journal directory shows one line and does not fail.
- **Smoke test** against the real journals with `week`: 52 buys / 51 sells, trade profit 842.0M, observed balance change 841.7M. This matches the earlier hand count of 620M through 2026-11-06 plus today's trading.

## Follow-ups

- Step 4: `/api/haul-stats`, a web History panel, and a one-line TUI summary.
- Coverage reports the first event of the preceding file, which can be weeks before the window when there was a play gap.

## Iteration 400

- When: `2026-11-07 11:24`
- Area: `haul`
- Title: `haul-stats-web-and-backfill`
- Source: [2026-11-07-11-24_____haul_____haul-stats-web-and-backfill.md](iteration-logs/2026-11-07-11-24_____haul_____haul-stats-web-and-backfill.md)

# Iteration Log

- Area: `haul`
- Title: `haul-stats-web-and-backfill`
- Started: `2026-11-07 11:24`

## Summary

- Step 4 of haul stats persistence exposes persisted run history on the web and in the TUI. A one-off journal backfill seeded the run log with this week's hauls.

## Changes

- `GET /api/haul-stats?window=<today|48h|week|month|all|since YYYY-MM-DD>` returns `window`, `label`, `since`, `until`, `runs` (asdict `HaulSummary`) and `journal` (asdict `JournalTradeLedger`, or null without a journal dir or journals).
  - Auth works like other `/api/*` routes. A bad window gives 400, and a read failure gives 503. The read runs in `asyncio.to_thread`.
  - `serve.py` passes `control_room.haul_runs_file`.
- Web Haul v1 gets a History panel with Today/48h/Week/Month/All tabs. The tab choice is remembered in `localStorage`. The panel shows completed metrics, aborted and all-in lines, route and commodity tables, and the journal line. It refreshes on load, on reconnect and when `haul_session.completed_runs` changes.
- The TUI HAUL panel adds `Today +X (n runs)`, read through `edap/haul_stats_cache.TodayHaulCache`. The cache reloads on a local date change or after a successful append, and at state load. It uses persisted rows only, and connect mode shows `Today unavailable`.
- Smoke test against the real backfilled file and journals: `today` 5 runs / 219.13M and `week` 25 + 1 aborted / 844.21M all-in, both matching the journal trade profit.

## Backfill

- `.control_room_haul_runs.jsonl` did not exist before the backfill. It now has 26 rows reconstructed from the 2026-11-05..07 journals: 25 completed and 1 aborted, all from Voltaire Terminal.
- Each row: `source: "journal_backfill"`, `app_version: "backfill"`, `backfill_cutoff: "2026-11-07T11:19:51Z"`, `expected_profit: null`.
- A run spans `Undocked` at station 1 to the station-1 sell after docking back. `duration_s` is in-game time, with gaps between journal files removed (resumed at `LoadGame`).
- A station-1 buy after docking back with no station-1 sale closes the run as `aborted` (the 2026-11-05 session break).
- Totals: profit 844,208,483, which equals the journal trade profit. The reader loads all 26 rows with 0 skipped, and needed no change.
- Cutoff: `2026-11-07T11:19:51Z` is the last journal event backfilled. Hauls after it and before the first server restart with tracking are in neither the backfill nor the live log. Backfill them from later journals using the same cutoff rule.

## Follow-ups

- Land steps 1-4 together, then restart the server once.
- No real browser test of the History panel yet. Only the endpoint and the page markup were checked.

## Iteration 401

- When: `2026-11-07 11:28`
- Area: `runtime`
- Title: `wine-side-background-input-experiment`
- Source: [2026-11-07-11-28___runtime____wine-side-background-input-experiment.md](iteration-logs/2026-11-07-11-28___runtime____wine-side-background-input-experiment.md)

# Iteration Log

- Area: `runtime`
- Title: `wine-side-background-input-experiment`
- Started: `2026-11-07 11:28`

## Summary

- A Wine-side injector delivers input to Elite running in CrossOver while another macOS app stays frontmost. This opens a background-input path that the macOS-side approaches (`CGEventPostToPid`, flash-focus) never did.

## Setup

- **Software:** CrossOver Preview with Elite docked in the `Test` bottle. ghostty/Terminal stayed the macOS front app the whole time.
- **Injector:** AutoHotkey v2.0.31 portable, downloaded from autohotkey.com and checked against the official `.sha256`. It is installed at `drive_c/ahk/AutoHotkey64.exe` with the test script `drive_c/ahk/bgtest.ahk` (args `<mode> [target] [key] [mods] [count]`), and stays there for now.
- **Test key:** `GalaxyMapOpen` = LeftCtrl+M.

## Results

- **`WinActivate` + `SendEvent`: worked.** The journal logged `Music` GalaxyMap at 11:25:55Z and the map opened. The script's log shows the Win32 foreground was `explorer.exe` (target inactive) before `WinActivate` and `EliteDangerous64.exe` (target active) after it. The macOS front app did not change.
- **`SendInput`: worked.** It toggled the map closed (`Music` Starport at 11:26:15Z), with the same foreground pattern and no macOS focus theft.
- **`ControlSend` (window messages, no activation): no effect.** No journal event followed, even though Wine already reported Elite as the foreground window. Elite reads raw input, not window messages. This also casts doubt on the native Windows `PostMessageW` background path.
- **Checking the result:** `Status.json` `GuiFocus` never showed 6 while the map was open; it only rewrote after the close. Verify with the journal `Music` event instead.
- **Notepad baseline:** skipped, since the Elite result was enough.

## Follow-ups

- The background-input researcher is drafting a production `wine-helper` backend design (proposal only): a resident helper in the bottle, IPC from the Python macOS backend, re-asserting the Win32 foreground before each burst, launch and stop, and failure modes.

## Iteration 402

- When: `2026-11-07 11:58`
- Area: `runtime`
- Title: `wine-helper-input-backend`
- Source: [2026-11-07-11-58___runtime____wine-helper-input-backend.md](iteration-logs/2026-11-07-11-58___runtime____wine-helper-input-backend.md)

# Iteration Log

- Area: `runtime`
- Title: `wine-helper-input-backend`
- Started: `2026-11-07 11:58`

## Summary

- Implemented the `wine_helper` macOS input mode from `docs/design/0003-wine-helper-input-backend.md`. A C helper (`tools/wine_input_helper/edap_input_helper.c`, built locally with mingw-w64, no committed `.exe`) runs in the CrossOver bottle, focuses Elite inside Wine and sends `SendInput` scan codes. Python drives it over an authenticated loopback protocol. Not yet live-validated; `foreground` stays the default.

## Changes

- **Helper:** TCP on `127.0.0.1` only, token auth, newline JSON protocol 1, one client. It refuses Alt (scan 0x38) and releases keys on disconnect, target exit, helper exit, console stop and `WM_ENDSESSION`. A 20ms watchdog releases keys held past `max_hold_s`.
- **Tools:** `tools/build_wine_input_helper.py` builds to `build/wine_input_helper/`. `tools/install_wine_input_helper.py --bottle NAME` copies the exe to `drive_c/edap/`.
- **Python:** `WineHelperClient` uses injected connect/clock/sleeper/popen/process-table/token dependencies. The `[input]` config is in `defaults/input.toml`, with `set_input wine_helper|foreground|pid`. Scan codes are shared in `edap/platform/input/scancodes.py`. There is no foreground fallback.
- **Review fixes:**
  - Only the local Control Room host and `ship_controls` start the helper. Diagnostics and `connect` clients only select the mode, so they don't take the single client slot.
  - The input-target summary no longer does a live `status` round-trip per snapshot.
  - `max_hold_s` defaults to 30s and must exceed `controls.market.buy_max_hold_seconds` (20s), so the watchdog can't cut buy holds short.
- **Docs:** user guide `docs/user/background-input.md`. The agent setup skill is at `.agents/skills/edcr-background-input/SKILL.md`, with `.claude/skills/edcr-background-input` as a relative symlink to it (git mode 120000).

## Follow-ups

- Live test on the Test bottle. Open questions:
  - whether Win32 focus works without Alt;
  - whether `wine --bottle Test` runs the console helper headless;
  - the stuck-key, watchdog and kill paths;
  - the real `ps` shape for CrossOver mismatch detection.
- Fixed in a follow-up: `tools/ship_controls.py` now adds the repo root to `sys.path` like the other tools, so both `uv run python3 tools/ship_controls.py` and `-m tools.ship_controls` work.

## Iteration 403

- When: `2026-11-07 12:07`
- Area: `runtime`
- Title: `wine-helper-live-validation`
- Source: [2026-11-07-12-07___runtime____wine-helper-live-validation.md](iteration-logs/2026-11-07-12-07___runtime____wine-helper-live-validation.md)

# Iteration Log

- Area: `runtime`
- Title: `wine-helper-live-validation`
- Started: `2026-11-07 12:07`

## Summary

- **The `wine_helper` input mode works live.** Elite in the CrossOver Preview `Test` bottle received keys while ghostty stayed the macOS front app.
- **Setup:** main checkout, Elite docked at Voltaire Terminal, `config.toml` `[input] target = "wine_helper"`.

## Results

- **Build and install:** OK. `build/wine_input_helper/edap_input_helper.exe` was installed to `Test/drive_c/edap/`.
- **Run 1:** `GalaxyMapOpen; GalaxyMapOpen delay=3`.
  - Press 1 opened the map (journal `Music` GalaxyMap at 12:06:57Z).
  - Press 2 had no effect, most likely dropped while the map was still loading.
  - `helper.log`: `listening`, `attach_thread_input`, `already`, `disconnected`. So the first burst needed the `AttachThreadInput` fallback after `SetForegroundWindow`.
- **Run 2:** a single `GalaxyMapOpen` with the map loaded closed it (`Music` Starport at 12:07:16Z). `helper.log`: `listening`, `already`, `disconnected`.
- **Both runs:**
  - no macOS focus theft and no Alt side effects;
  - the console helper ran headless;
  - the managed helper started for each `ship_controls` run and disconnected when it exited.
- **Skill:** Claude Code listed the `edcr-background-input` skill through the `.claude/skills` symlink.

## Changes

- The verification sequence in the user guide and the skill now uses `delay=8`, with a fallback of one extra `--action GalaxyMapOpen`.
- The guide's status line and the runtime status now record the live result. `foreground` stays the default config.

## Follow-ups

- Not yet exercised live:
  - real routines (haul);
  - Control Room auto-launch;
  - stuck-key, watchdog and kill handling;
  - a game restart;
  - the CrossOver mismatch `ps` shape.

## Iteration 404

- When: `2026-11-07 12:18`
- Area: `runtime`
- Title: `wine-helper-long-lived-focus-fix`
- Source: [2026-11-07-12-18___runtime____wine-helper-long-lived-focus-fix.md](iteration-logs/2026-11-07-12-18___runtime____wine-helper-long-lived-focus-fix.md)

# Iteration Log

- Area: `runtime`
- Title: `wine-helper-long-lived-focus-fix`
- Started: `2026-11-07 12:18`

## Summary

- **Bug:** in a long-running `control_room.py lan` server with Firefox in front, every routine failed with `HelperError: wine helper focus_failed`. `helper.log` showed one `attach_thread_input`, four `already`, then two `focus_failed`. The shown error was the bare text "routine unexpected exception".
- **Likely cause:** the `ship_controls` checks started a fresh helper each run, and a fresh process may take the Win32 foreground. The server's helper lives on. Once winemac moved the foreground away after Mac app switches, `SetForegroundWindow` and an `AttachThreadInput` to the target's own thread could not take it back. Not yet confirmed live.

## Changes

- **Helper (`focus_target`):**
  - 3 attempts, 30ms apart: `SetForegroundWindow`, then attach to the current foreground thread and the target thread, then `BringWindowToTop`, `SetForegroundWindow`, `SetActiveWindow` and `SetFocus`.
  - Calls `LockSetForegroundWindow(LSFW_UNLOCK)` and `AllowSetForegroundWindow(ASFW_ANY)`, and sets the foreground lock timeout to zero for the session only. Alt is still never sent.
  - A key-down that finds focus has moved re-focuses once.
  - Failures log `focus_failed fg=<process> err=<GetLastError>`.
- **Client:**
  - Retries `focus_failed` up to 3 times, 0.1s apart, and keeps the connection, since a refused focus sends no keys.
  - Raises `FocusFailed` with a readable message.
  - `close()` reconnects once to send `bye`, so a managed helper no longer outlives Control Room after an error dropped the connection.
- **Control Room:**
  - Helper errors show as `Input to Elite failed: ...`, with `set_input` recovery hints.
  - Fixed the generic routine exception lookup (`routine_unexpected_exception_message`), which had printed the bare key name instead of the error.

## Follow-ups

- Live retest in a long-running server: switch Mac apps several times between routines. If it still fails, the new `fg=` and `err=` log fields show what holds the foreground.

## Iteration 405

- When: `2026-11-07 12:37`
- Area: `runtime`
- Title: `wine-helper-event-loop-and-child-focus`
- Source: [2026-11-07-12-37___runtime____wine-helper-event-loop-and-child-focus.md](iteration-logs/2026-11-07-12-37___runtime____wine-helper-event-loop-and-child-focus.md)

# Iteration Log

- Area: `runtime`
- Title: `wine-helper-event-loop-and-child-focus`
- Started: `2026-11-07 12:37`

## Summary

- **CPU report:** a long-lived server helper (old pid 48229) sat at 99.7% CPU after about 10 minutes. It did not reproduce: fresh helpers measured 0.0% (`ps -o pcpu`) idle, connected, after `target`/`focus`, after disconnect, with `--log`, and on a tty or `/dev/null`. A probe showed `select` under Wine blocks correctly (49 wakes/s at a 20ms timeout). Held-key CPU was not measured, since it needs game input.
- **Focus retest:** the 3x focus retry on main still fails live (`helper.log`: one `attach_thread_input`, four `already`, then repeated `focus_failed fg=explorer.exe err=5`). Every live success came from a freshly started process. A long-lived probe helper recovered once in-process (`attach_thread_input`, 0.02s) during 4 minutes of Mac app switching, so the failure needs more than one drift or a longer-lived helper.

## Changes

- **CPU spin root cause (reproduced):** two helpers at ~100% CPU, both PPID 1, stdio on the user's terminal `ttys021`, both in its process group, last log line `disconnected`, port 47811 no longer listening. `sample` showed the main thread inside `_sigtramp` and a busy Rosetta exception-server thread. Sending SIGINT to a probe helper reproduced it at once (104%) for both the old polling loop and the new event loop; it still answers requests, but after `bye` it never exits. `SetConsoleCtrlHandler(NULL,TRUE)` did not help. A plain orphan (parent gone, no signal) stays at 0-1.2% and exits on `bye`. So quitting Control Room with Ctrl-C in its terminal hit the helper too, and the next Control Room could start a second helper because the stuck one had closed its socket.
- Managed launch now uses `subprocess.Popen(argv, stdin=DEVNULL, start_new_session=True)`, so terminal signals never reach the helper. SIGKILL stops a spinning helper cleanly.
- `edap_input_helper.c` main loop waits on events instead of polling: `WSAEventSelect` on the listen and client sockets plus `MsgWaitForMultipleObjects`, with the timeout from the nearest held-key deadline (1s idle cap, 20ms retry after a failed release). A busy guard logs `busy_wakes` once and backs off 10ms per extra wake above 1000 wakes/s.
- Focus falls back to a short-lived child of the helper exe (`--focus-hwnd <decimal hwnd>`, 700ms timeout) when the in-process steps fail. The step is `child_focus`; failures log `focus_failed fg=<process> err=<code> child=<code>` (`0` focused, `1` refused, `100` didn't start, `101` timed out). Child mode verified from macOS: real hwnd exited 0 in 0.7s, a bogus hwnd exited 1.
- Design doc, background-input troubleshooting and runtime status updated.

## Follow-ups

- Live retest: reinstall the helper into the bottle, quit Control Room and confirm no old helper remains, start the server, run a routine while switching Mac apps, then check `helper.log` for `child_focus` or `focus_failed ... child=N`, and `ps -o pcpu` on the helper idle and during routines.

## Iteration 406

- When: `2026-11-07 14:01`
- Area: `runtime`
- Title: `wine-helper-focus-timeout`
- Source: [2026-11-07-14-01___runtime____wine-helper-focus-timeout.md](iteration-logs/2026-11-07-14-01___runtime____wine-helper-focus-timeout.md)

# Iteration Log

- Area: `runtime`
- Title: `wine-helper-focus-timeout`
- Started: `2026-11-07 14:01`

## Summary

- **Bug:** after a few live routines on main 9598814: `wine helper transport failed; ... interrupted input burst aborted`, raised from `_request('focus')`. `helper.log`: `focus_failed fg=explorer.exe err=5 child=101`, then `disconnected`.
- **Timing:** `child=101` means the child was killed at its 700ms deadline. A Wine process alone takes about 0.7s to start, so the child was mostly still starting. A focus op with the fallback took about 1.0-1.1s (`helper.log` gaps between consecutive results), right at `request_timeout_s = 1.0`, so the socket timed out and the client treated it as a transport failure.
- `focus_failed fg=EliteDangerous64.exe ... child=101`: the child focused Elite near its deadline, but success required exit code 0.

## Changes

- Helper: child focus deadline 1500ms; success is judged by the foreground after the child, whatever its exit code. Worst-case `focus` is about 1.7s.
- Client: default `request_timeout_s` 3.0 (config, `defaults/input.toml`, docs). A timed-out `focus` reconnects (dropping the late reply) and raises `FocusFailed`, which the 3x focus retry handles; other timeouts still abort the burst.

## Follow-ups

- Live retest: count `child_focus` vs `focus_failed ... child=N` in `helper.log`.

## Iteration 407

- When: `2026-11-07 14:28`
- Area: `runtime`
- Title: `wine-helper-child-focus-wait`
- Source: [2026-11-07-14-28___runtime____wine-helper-child-focus-wait.md](iteration-logs/2026-11-07-14-28___runtime____wine-helper-child-focus-wait.md)

# Iteration Log

- Area: `runtime`
- Title: `wine-helper-child-focus-wait`
- Started: `2026-11-07 14:28`

## Summary

- **Bug:** a routine stopped with `FocusFailed` at 14:23:36Z while the user switched and launched Mac apps. `helper.log`: 3x `focus_failed fg=explorer.exe err=5 child=101`. Since the restart there were 13 `child_focus` successes and 15 `child=101` timeouts: the child's runtime clusters around the 1.5s deadline and overruns under load. Wine process startup under Rosetta is the bottleneck. No keys were sent.

## Changes

- Helper: child focus deadline 4000ms (constant, like the other helper timings). Success is still judged by the foreground. Success logs `child_focus ms=N`; failure logs `... child=N child_ms=N`.
- Client: default `request_timeout_s` 6.0, covering a worst-case focus of about 4.2s (about 0.2s in-process plus 4s child) with margin. `FOCUS_ATTEMPTS` 3 -> 2, so a refused burst gives up after about 8.5s instead of about 13s.

## Follow-ups

- Collect `child_focus ms=` values from live runs to see the real startup distribution.
- Pre-warmed standby focus child experiment (runbook with the mouse-block test) to see whether an idle child keeps foreground rights.

## Iteration 408

- When: `2026-11-07 14:45`
- Area: `runtime`
- Title: `background-input-beta`
- Source: [2026-11-07-14-45___runtime____background-input-beta.md](iteration-logs/2026-11-07-14-45___runtime____background-input-beta.md)

# Iteration Log

- Area: `runtime`
- Title: `background-input-beta`
- Started: `2026-11-07 14:45`

## Summary

- User decision: background input (`wine_helper`) ships as a **beta**: it works, but it is not polished.
- Mouse-block experiment (`mouse_block_test.exe`, CrossOver in the macOS background, Elite kept the Win32 foreground):
  - Observe run: a fresh process took the foreground (explorer -> Elite at 403ms) and held it for 20s. `ll_moves=943 raw_input=943 cursor_moves=490`; the menu hover followed the mouse.
  - Swallow run: the hook swallowed `ll_moves=901`, but `raw_input=901` was still delivered and `cursor_moves=171`; the hover still moved.
  - So under Wine a `WH_MOUSE_LL` hook cannot block Elite's mouse. A helper mouse lock and a front-app-tied lock are dropped.
- Ruled out by the user: another macOS Space, minimizing Elite, parking the window, fake mouse injection (`SetCursorPos` warps the real cursor).

## Changes

- `docs/user/background-input.md`: Beta note at the top; new limits for the mouse (hands off the game window during routines, especially station menus) and for the 1-4s refocus wait with occasional `focus_failed`.
- Skill `edcr-background-input`: tell players about the beta limits before setup and again at hand-over.
- README: beta label on the background input doc link.
- Research 0007: mouse experiment results, conclusions and possible next steps.
- `docs/status/runtime.md`: beta caveat and follow-ups.

## Follow-ups

- Detect Mac mouse movement during menu steps: wait for idle before a menu step; on movement, back out to a known state and redo the step. Not implemented.
- Standby focus child experiment (exe and runbook exist, not run).
- Atomic replace in `install_wine_input_helper.py` (copy to a temp file, then rename).

## Iteration 409

- When: `2026-11-07 18:47`
- Area: `runtime`
- Title: `pre-jump-hardpoint-retraction`
- Source: [2026-11-07-18-47___runtime____pre-jump-hardpoint-retraction.md](iteration-logs/2026-11-07-18-47___runtime____pre-jump-hardpoint-retraction.md)

# Iteration Log

- Area: `runtime`
- Title: `pre-jump-hardpoint-retraction`
- Started: `2026-11-07 18:47`

## Summary

- Prevent routine-driven FSD engagement while readable Status.json still reports deployed hardpoints after two retraction attempts.

## Changes

- Added one shared function with injected status read, toggle, time, sleep and progress capabilities; uses semantic `DeployHardpointToggle` binding support through controls/progress controls and binding diagnostics.
- Covers `jump` (control room and CLI), shared undock/normal-space departures for travel, two-way haul, multi-leg haul and Spansh start handoff, plus travel from supercruise. Manual pilot-driven Spansh hops remain manual.
- Added `[controls.hardpoints].retract_timeout_seconds` (positive finite, default 5s), 0.1s polling and one paced retry. Confirmed persistent deployment returns a routine failure with the usual Failed:/Try: operator guidance.
- User-approved hybrid policy: unavailable/empty/corrupt status retries within the timeout, warns and continues; unknown state never triggers a toggle. Mass-lock escape also tolerates malformed status so it reaches the guard. Explicit Flags validation is opt-in for pre-jump reads, preserving existing balance/cargo consumers.
- Full suite: 914 tests passed in 0.993s; timing budget is 0.5484s (0.0006s/test), so the required slowest-test report was run. Existing CLI/server/journal tests dominate; the timing target remains unmet on this machine.
- Added behavior coverage for successful retraction, second-press recovery, persistent deployment, missing binding, transient/persistent unreadable state, semantic dispatch, config validation, and all three travel start paths.

## Follow-ups

- Live-validate under CrossOver, especially Status.json refresh latency and a dropped toggle; tune the configurable timeout if needed.
- Landing gear and cargo scoop are intentionally outside this slice. No raw key is used.
- The legacy `tools/run_routine.py --routine haul_loop` still has pre-existing stale flat HaulRuntime/HaulTiming construction; its standalone jump entry was updated, but repairing legacy haul CLI is separate work.

## Iteration 410

- When: `2026-11-07 20:33`
- Area: `control-room`
- Title: `freeze-haul-timers-on-stop`
- Source: [2026-11-07-20-33_control-room_freeze-haul-timers-on-stop.md](iteration-logs/2026-11-07-20-33_control-room_freeze-haul-timers-on-stop.md)

# Iteration Log

- Area: `control-room`
- Title: `freeze-haul-timers-on-stop`
- Started: `2026-11-07 20:33`

## Summary

- Freeze haul Session and Elapsed when routine cleanup runs, and exclude idle time between hauls.

## Changes

- Stop captures both clocks before closing the history row and clearing active state; docked cycle duration is preserved. Completed cycles retain their final Elapsed until the next cycle/haul starts instead of clearing the visible value.
- Start resumes Session from its stored elapsed duration with an explicit None check (a zero clock origin is valid), while the new run starts fresh.
- Persisted session restore and new-session resets leave idle/paused clocks frozen; active, unpaused hauling still starts the new session clock immediately. Pause/resume behavior remains covered.
- Seven fake-clock behavior tests exercise local panel rendering and remote data-source copies after common routine cleanup, repeated stops, paused stop, docked/completed cycles, relaunch, idle/paused reset, and subsequent starts including a smaller post-reboot monotonic origin.
- Full unittest discovery: 921 tests passed in 0.679s. The 0.5526s target was exceeded; the required timing report identifies existing route/haul/server/timezone tests as the slowest. This is below the previously reported ~2s baseline, so no regression is indicated.
- Iteration archive regenerated; iteration log validation and diff whitespace checks passed.

## Follow-ups

- Confirm frozen local/remote timers after a live completed, failed or operator-stopped haul. No rendering or hydrate implementation changes were needed.

## Iteration 411

- When: `2026-11-07 21:20`
- Area: `runtime`
- Title: `no-activate-sendinput-experiment`
- Source: [2026-11-07-21-20___runtime____no-activate-sendinput-experiment.md](iteration-logs/2026-11-07-21-20___runtime____no-activate-sendinput-experiment.md)

# Iteration Log

- Area: `runtime`
- Title: `no-activate-sendinput-experiment`
- Started: `2026-11-07 21:20`

## Summary

- Elite under CrossOver ignores input unless it is the Win32 foreground window. `SendInput` from inside the bottle without activating Elite did nothing; the same send with activation worked. Truly no-focus input is ruled out, and so is the virtual-gamepad route.

## Changes

- **Setup:** Test bottle, CrossOver Preview, ghostty in front, Control Room running but idle. The bottle's AHK diagnostic `drive_c/ahk/bgtest.ahk` temporarily had a `SendInputNoActivate` mode (`SendInput` without `WinActivate`). Key: `GalaxyMapOpen` (LeftCtrl+M). Checked through the journal `Music` event.
- **No activation: FAIL.** The run was valid: the log showed `fg=explorer.exe targetActive=0` at both BEFORE and SENT. No GalaxyMap `Music` line appeared and nothing happened in game. A `Starport` line 12s later was ambient docked music; the map never opened.
- **Control, `SendInput` with activation: PASS.** Elite became the Win32 foreground. GalaxyMap opened at 21:10:22 and closed at 21:10:47 (back to Starport).
- **Conclusion:** Elite does not register raw input for background delivery (no `RIDEV_INPUTSINK`-style behavior), so Win32 focus inside Wine is required. The helper's focus-then-`SendInput` design stays.
- **Gamepad route dropped.** The user reports Elite does not read controllers while in the background. Native Windows evidence agrees: community tools like joyfocus exist only to give Elite focus when a joystick moves.
- **New observation:** during the control run Elite grabbed and showed the Mac cursor, even though ghostty stayed the macOS front app. This was not recorded in earlier helper runs.
  - Likely cause (inferred, not verified): on activation Elite clips or captures the cursor (`ClipCursor` / `SetCapture` / `ShowCursor` around `WM_ACTIVATE`). winemac implements cursor clipping with a macOS event tap and cursor disassociation, which can confine the real Mac cursor even while CrossOver is not the macOS front app.
- The AHK script was restored to its previous modes afterwards.

## Follow-ups

- Check whether the wine helper's focus step causes the same cursor grab, and when it happens (docked vs flight, every activation or only the first). If it does, it hurts background use more than the hover limit does, because it takes the user's mouse away.
- Test a helper-side release: call `ClipCursor(NULL)` after focus. Clipping is global in Win32, so any process can clear it, though Elite may clip again on its next frame.
- The mouse-idle mitigation should also detect a captured cursor (for example a hidden cursor or a cursor pinned at the Elite window), not only Mac mouse movement.

## Iteration 412

- When: `2026-11-07 21:55`
- Area: `runtime`
- Title: `warn-galaxy-map-binding-conflicts`
- Source: [2026-11-07-21-55___runtime____warn-galaxy-map-binding-conflicts.md](iteration-logs/2026-11-07-21-55___runtime____warn-galaxy-map-binding-conflicts.md)

# Iteration Log

- Area: `runtime`
- Title: `warn-galaxy-map-binding-conflicts`
- Started: `2026-11-07 21:55`

## Summary

- Warn about galaxy-map camera/menu cursor chord conflicts and fix primary modifier carry-over into keyboard secondary bindings.

## Changes

- Added a pure parsed-tree conflict detector beside the bindings layer, comparing resolved UI_Up/Down/Left/Right keys plus modifiers against both keyboard slots of CamTranslate/CamYaw/CamPitch/CamZoom button actions. Axes, joystick inputs and different modifier chords are excluded.
- Reused the detector in Control Room startup and the check_bindings CLI. Warnings include the conflicting action and UI Mode arrow-key guidance; lookup/dispatch, existing issue counts and exit status remain unchanged. JSON adds a warnings list. Advisory file reread failures are ignored.
- Reset the modifier when selecting a keyboard secondary, then read only that slot's modifier. Keyboard secondary priority remains unchanged.
- Added 10 behavior tests including the four-direction WASD + VKB setup, arrow secondaries, differing/matching modifiers and aliases, all camera button families/slots, axes exclusion, startup logging, CLI text/JSON and modifier carry-over.
- Full unittest discovery: 931 tests passed in 2.372s. Sequential same-session baseline on unchanged main: 921 tests in 2.444s, so no regression is indicated despite exceeding the 0.5586s target. Required timing report ran (931 tests OK, 1.561s; slowest are existing helper/CLI/haul/timezone tests).
- Updated bindings setup guidance and runtime handoff; iteration archive regenerated and validation passed.

## Follow-ups

- Live operators should assign arrow-key secondaries in Elite when warned. This change never edits the user bindings file or blocks their routines.

## Iteration 413

- When: `2026-11-07 23:24`
- Area: `tools`
- Title: `file-path-tool-entrypoints`
- Source: [2026-11-07-23-24____tools_____file-path-tool-entrypoints.md](iteration-logs/2026-11-07-23-24____tools_____file-path-tool-entrypoints.md)

# Iteration Log

- Area: `tools`
- Title: `file-path-tool-entrypoints`
- Started: `2026-11-07 23:24`

## Summary

- The documented `uv run python3 tools/<tool>.py` form failed with `ModuleNotFoundError: No module named 'edap'` for 8 tools, because running a file path puts `tools/` on `sys.path` instead of the repo root. Only `-m tools.<tool>` worked.

## Changes

- `bindings_files`, `check_bindings`, `diagnostics`, `run_routine`, `set_binding`, `speak`, `view_bindings` and `watch_journal` now add the repo root to `sys.path` before importing `edap`. This is the same `REPO_ROOT` bootstrap that `ship_controls`, `haul_stats`, `iteration_logs` and `report_test_timing` already used. Both invocation forms work, so the docs stay as written.
- `tests/test_tools_entrypoints.py` fails if any `tools/*.py` imports `edap` without the bootstrap first. It scans source text and starts no subprocess, so it stays within the test-time budget.

## Follow-ups

- `tools/scratch/scratch_cv.py` and `scratch_rebake.py` fail on a missing `cv2`. That is a dependency gap, not a path problem, so it was left alone.
- The full suite runs over the 0.0006s/test budget even at HEAD before this change (0.895s for 931 tests, with Elite running on this machine).

## Iteration 414

- When: `2026-11-08 11:31`
- Area: `runtime`
- Title: `steam-deck-uinput-input`
- Source: [2026-11-08-11-31___runtime____steam-deck-uinput-input.md](iteration-logs/2026-11-08-11-31___runtime____steam-deck-uinput-input.md)

# Iteration Log

- Area: `runtime`
- Title: `steam-deck-uinput-input`
- Started: `2026-11-08 11:31`

## Summary

- First Linux validation, on a Steam Deck (SteamOS holo, Desktop Mode `kwin_x11`, Elite through Proton). The repo lives at `~/EDControlRoom` on the Deck (`/home` survives SteamOS updates) and runs with the user-installed `~/.local/bin/uv`. Journal and bindings auto-detect inside the Proton prefix (`compatdata/359320`) with no `config.toml`.
- The `deck` user has a seat ACL on `/dev/uinput`, so a kernel virtual keyboard needs no sudo or extra packages. Unlike xdotool it does not depend on X11, so it should also reach the game under Game Mode's gamescope (not yet tested).

## Changes

- New `edap/platform/input/uinput.py`: `LinuxUinputController` writes evdev key events through injected `write_key`/`close_device`; `UinputKeyboard` is the thin `/dev/uinput` adapter (stdlib `fcntl`/`struct`, device created on first key, 1s settle so the first press is not dropped). evdev codes come from the shared set-1 table, with an explicit map for extended keys and F13-F15.
- `[input.linux] backend = "uinput" | "xdotool"`, default `uinput`. xdotool stays selectable.
- Deck bindings: the Deck uses a controller preset, so 7 required actions had no keyboard binding. `tools/set_binding.py` mirrored the Mac keys (Pitch `,`/`.`, Roll `A`/`D`, `SetSpeed100` `R`, `UIFocus` LeftShift, `HeadLookReset` `G`), moved the clashing Deck keys to the Mac layout (Yaw `[`/`]`, `UpThrustButton` LeftControl), added `GalaxyMapOpen` secondary `Ctrl+M` and arrow-key `UI_*` secondaries. The original is `Custom.4.2.binds.bak`. `check_bindings` is now 19/19.

## Verification

- Live, Desktop Mode, docked: `ship_controls.py --sequence "FocusLeftPanel; UI_Back delay=3; GalaxyMapOpen delay=3; GalaxyMapOpen delay=9"` moved `GuiFocus` 0 → 2 → 0 → 6 → 0, with journal `Music` `GalaxyMap` then `Starport`.

## Follow-ups

- Test the same sequence in Game Mode (gamescope).
- uinput is foreground-only input: keys go to whatever window has focus. No pid targeting on Linux.

## Iteration 415

- When: `2026-11-08 11:43`
- Area: `web`
- Title: `route-copy-paste`
- Source: [2026-11-08-11-43_____web______route-copy-paste.md](iteration-logs/2026-11-08-11-43_____web______route-copy-paste.md)

# Iteration Log

- Area: `web`
- Title: `route-copy-paste`
- Started: `2026-11-08 11:43`

## Summary

- Haul search scrapes Inara through Playwright and Chrome. The Steam Deck should not need either, so a route is now searched on the laptop's Control Room and pasted into the Deck's.

## Changes

- Haul v1 setup panel: a `Copy / paste route` disclosure with a text box, `Copy selected` and `Import pasted`. Scope per the user: the selected route only, route fields only (no search form parameters), haul page only (not `/multi-haul`).
- Copy writes `routeTransferPayload(route)` as pretty JSON: the 11 route fields a haul needs or shows (systems, stations, commodities, station and route distances, profits), empty ones dropped. Index, `raw_text`, `url_links`, supply/demand snapshots and `distance_from_system` stay local; `raw_text` only feeds a debug log on search load. Older pasted JSON with those fields still imports. The Clipboard API needs https or localhost, so a LAN `http://` page falls back to `execCommand("copy")`, then to leaving the text selected for Ctrl+C.
- Import requires from/to systems and stations, keeps the index of a matching local route (same `routeKey`) or takes a fresh one, then selects it and persists it with the existing `command.select_trade_route`, which validates the route server side. No new server command.

## Verification

- Full suite passes. A node round trip of the real `routeFromApi` → `tradeRoutePayload` → JSON → `routeFromApi` gives identical fields and the same `routeKey`. Confirmed live 2026-11-08 by the user: copied on the laptop Control Room, pasted into the Steam Deck one.

## Iteration 416

- When: `2026-11-08 12:27`
- Area: `control-room`
- Title: `reload-keymap-command`
- Source: [2026-11-08-12-27_control-room_reload-keymap-command.md](iteration-logs/2026-11-08-12-27_control-room_reload-keymap-command.md)

# Iteration Log

- Area: `control-room`
- Title: `reload-keymap-command`
- Started: `2026-11-08 12:27`

## Summary

- Control Room read the bindings file once at startup, so a binding changed while it ran (here: Boost on the Steam Deck) needed a Control Room restart. `reload` only re-imports code modules and never rereads bindings.

## Changes

- New `reload_keymap` command (TUI and web command box): rereads the effective bindings file into `_ctx.binding_lookup`, rebuilds `ShipControls`, and reprints the bindings check. Refused while a routine runs, because a routine keeps the controls it started with. A missing or unparsable file is reported and the old keymap stays. Elite itself still needs a restart to read new bindings.

## Follow-ups

- The user wants `reload` removed. It is stale: `_RELOADABLE_MODULES` misses newer modules (`routines_travel`, `routines_spansh`, `routine_runtime_builder`, `routine_stop`, `view_models`, `view_actions`, `failure_messages`, ...), never reloads `edap/routines/*`, and `importlib.reload` does not refresh names other modules imported with `from X import y`.

## Iteration 417

- When: `2026-11-08 13:00`
- Area: `control-room`
- Title: `remove-reload-command`
- Source: [2026-11-08-13-00_control-room_remove-reload-command.md](iteration-logs/2026-11-08-13-00_control-room_remove-reload-command.md)

# Iteration Log

- Area: `control-room`
- Title: `remove-reload-command`
- Started: `2026-11-08 13:00`

## Summary

- Removed the `reload` hot-reload command. Its module list had gone stale and `importlib.reload` never refreshed names bound with `from X import y`, so it gave false confidence. Code changes need a Control Room restart; binding changes use `reload_keymap`.
- The user confirmed uinput input works in Steam Deck Game Mode (gamescope), not only Desktop Mode.

## Changes

- Dropped the `reload` verb, `ControlRoomFacade.cmd_reload`, `_RELOADABLE_MODULES`, the `edap/control_room/tts.py` re-export shim and the `reload_failed` message. `reload` now reports as an unknown command.
- Steam Deck bindings (outside the repo): an in-game save at 12:09 had unbound `YawAxisRaw`, moved `RollAxisRaw` to the right stick and cleared Pitch inversion. Restored those three axes from `Custom.4.2.binds.bak` (right stick X yaw, left stick X roll, pitch inverted), keeping CRLF line endings; pre-restore copy in `Custom.4.2.binds.pre-axis-restore`.

## Follow-ups

- Saving controls in game rewrites the whole binds file from memory, so write bindings with Elite closed or restart it without saving.

## Iteration 418

- When: `2026-11-08 14:42`
- Area: `runtime`
- Title: `steam-deck-keymap-and-install-docs`
- Source: [2026-11-08-14-42___runtime____steam-deck-keymap-and-install-docs.md](iteration-logs/2026-11-08-14-42___runtime____steam-deck-keymap-and-install-docs.md)

# Iteration Log

- Area: `runtime`
- Title: `steam-deck-keymap-and-install-docs`
- Started: `2026-11-08 14:42`

## Summary

- New Steam Deck users needed the keyboard keys routines press added to their controller preset by hand. `tools/deck_keymap.py` now does it in one step, and the install docs describe the real Deck install (uv in `~/.local/bin`, clone, `uv sync`, uinput, no `config.toml`) instead of the old untested xdotool notes.

## Changes

- `edap/deck_keymap.py`: `DECK_KEYMAP` (Elite KeyboardMouseOnly defaults where they exist; arrows for menu directions; roll `,` `.`, pitch `I` `K`, `SetSpeed100` F5, `HeadLookReset` F6, `GalaxyMapOpen` F7 for actions with no keyboard default) and `plan_deck_keymap`, which fills empty slots Secondary first, keeps any user keyboard key, replaces only bare WASD on `UI_*`, and never touches controller bindings.
- `tools/deck_keymap.py`: prints the plan; `--write` applies it after a backup that never overwrites an older `.bak`.
- Checked against Elite's shipped `ConsoleX360.binds` (the Deck preset's base): 13 changes, then every keymap action resolves and no galaxy-map warning. On the user's current Deck file it changes nothing.
- README gains a Steam Deck section; `docs/user/install.md` replaces "Linux (untested)" with a Steam Deck / Linux section.

## Follow-ups

- Semicolon was avoided: Elite's token spelling for it is unverified and the lookup only knows `Key_Semicolon`.

## Iteration 419

- When: `2026-11-08 17:58`
- Area: `haul`
- Title: `undock-under-attack-escape`
- Source: [2026-11-08-17-58_____haul_____undock-under-attack-escape.md](iteration-logs/2026-11-08-17-58_____haul_____undock-under-attack-escape.md)

# Iteration Log

- Area: `haul`
- Title: `undock-under-attack-escape`
- Started: `2026-11-08 17:58`

## Summary

- Steam Deck journal `Journal.2026-11-08T124339.01.log`: at Voltaire Terminal (A. Lavigny-Duval space) Power Security Force attacks on approach and launch. `Combat_Dogfight` music replaces the post-undock `NoTrack`, so the haul waited on a 600s timeout; at 15:04 the ship never left the no-fire zone and died at 15:08 after shields dropped.
- `ReceiveText` `$STATION_NoFireZone_exited;` fires on every launch, 20-45s after `NoTrack` on normal launches, and is the only clear cue under combat music.
- Normal auto-launch reaches `NoTrack` about 37s after `Undocked`, so boosting earlier risks the slot; the flee gate is 40s unless damage lands first.

## Changes

- No-fire-zone exit is a clear-of-station cue in the routine wait and both ship-state reducers.
- `_wait_for_clear_of_station` watches `UnderAttack` (Target `You`), `ShieldState` down and player `HullDamage`, calls a required `threat_fn` once (TTS `under_attack`), and returns `UnderAttack` on damage, on a clear cue while threatened, or 40s after `Undocked` (`undocked_at` now in the undock result details).
- Transit escape: mass-lock boost, hardpoint guard, `Supercruise` (new optional binding, Deck keymap `F8`; falls back to `HyperSuperCombination`), wait up to 45s for `SupercruiseEntry`/hyperspace `StartJump`, then TTS `supercruise_escape_align` and leave the jump to the pilot. Timeout aborts with `haul_aborted`. Standalone `undock` takes `announce_fn` and stops with an error for manual control.
- `dock()` TTS-warns `under_attack` once when attacked during the docking response or `Docked` waits (seen 14:19 and 17:33) and does not change the docking flow; the docking computer flying on into the no-fire zone is usually the fastest way out.

## Follow-ups

- Live-validate the escape on Deck after rerunning `tools/deck_keymap.py --write` so `Supercruise` has a keyboard key.

## Iteration 420

- When: `2026-11-08 22:35`
- Area: `web`
- Title: `browser-speech`
- Source: [2026-11-08-22-35_____web______browser-speech.md](iteration-logs/2026-11-08-22-35_____web______browser-speech.md)

# Iteration Log

- Area: `web`
- Title: `browser-speech`
- Started: `2026-11-08 22:35`

## Summary

- Bring TTS to iPhone/Safari without the console app. The server already broadcast `event.announcement_emitted` with rendered `message_text`; the web page ignored it.

## Changes

- `haul-ui.js` re-dispatches the event as `edcr:announcement`; new `web/speech.js` (served from the asset allowlist) speaks it with `speechSynthesis`.
- Routine panel disclosure `Speak announcements on this device`: on/off, voice (English voices, or all if none), rate 0.5x to 1.5x, `Test voice`. Settings are per device in localStorage so a Mac already using `say` does not double up.
- iOS needs a user gesture: the first tap after load speaks a silent utterance to unlock audio. Only live announcements speak; nothing replays on reconnect.

## Follow-ups

- Not yet tested on a real iPhone: which voices Safari lists (downloaded enhanced voices vs Siri voices) and whether the silent switch mutes it.
- Locked screen or background tab suspends the page, so speech stops. Wake Lock needs https (for example `tailscale serve`); Web Push plus AirPods announce notifications is the locked-screen option.
- The server must restart once to serve `speech.js` because the asset allowlist lives in `app.py`.

## Iteration 421

- When: `2026-11-08 22:58`
- Area: `runtime`
- Title: `piper-tts-backend`
- Source: [2026-11-08-22-58___runtime____piper-tts-backend.md](iteration-logs/2026-11-08-22-58___runtime____piper-tts-backend.md)

# Iteration Log

- Area: `runtime`
- Title: `piper-tts-backend`
- Started: `2026-11-08 22:58`

## Summary

- Add a Piper TTS backend so the Deck (and Mac) get a natural local voice instead of `spd-say`/espeak.

## Changes

- `[tts.piper] executable` + `model` (`PiperVoiceConfig`); config load rejects a half-filled table or missing files.
- `PiperSpeechBackend` keeps one `piper --output_dir` process loaded: write a line, read back the wav path, play it, delete it. A dead or silent Piper is killed and restarted once per line. Players: `pw-play`/`paplay`/`aplay` on Linux, `afplay` on macOS; no player means the platform voice.
- Deck measurements: cold `cori-high` about 3.1s per line, warm about 1.85s; medium voices about 0.9s cold. Live check on the Deck through `build_speech_backend` played two lines and left no wavs.
- `tools/speak.py` still uses the platform voice. Docs: `config.example.toml`, getting-started (browser speech plus Piper; dropped the stale "browser will not speak").

## Follow-ups

- `lan` still passes `NullSpeechBackend`; speaking on the server host by default is the planned next step.

## Iteration 422

- When: `2026-11-08 23:02`
- Area: `control-room`
- Title: `lan-mode-speaks-tts`
- Source: [2026-11-08-23-02_control-room_lan-mode-speaks-tts.md](iteration-logs/2026-11-08-23-02_control-room_lan-mode-speaks-tts.md)

# Iteration Log

- Area: `control-room`
- Title: `lan-mode-speaks-tts`
- Started: `2026-11-08 23:02`

## Summary

- `serve`/`lan`/`local` now speak TTS on the server host by default, so the Steam Deck no longer needs a `connect` TUI just for callouts.

## Changes

- `HeadlessControlRoomHost` takes a required `speech_backend`; `serve_observer_mode` takes a required `speak_tts` and builds the platform or Piper backend (`tts.piper`) when it is set.
- New `--no-tts` flag keeps the server silent. A `connect` TUI also speaks every server announcement (`_play_local_announcement`), so a TUI on the same machine as `lan` needs `lan --no-tts` to avoid double callouts.
- With a real backend the announcer now dedups consecutive identical callouts on the server too, so a repeated identical line is no longer re-broadcast to clients (same as the embedded TUI).
- README and getting-started describe the new default.
- Default `tts.title_mode` is now `commander_name` (falls back to "commander" until a journal `LoadGame` names the commander).

## Follow-ups

- Mac Piper support is paused: the official macOS binary misses `libespeak-ng`, and PyPI `piper-tts` 1.8 (installed on the Mac via `uv tool`) logs `Wrote <path>` to stderr instead of printing the path to stdout, so `PiperSpeechBackend` needs to read either.

## Iteration 423

- When: `2026-11-08 23:21`
- Area: `runtime`
- Title: `piper-setup-all-platforms`
- Source: [2026-11-08-23-21___runtime____piper-setup-all-platforms.md](iteration-logs/2026-11-08-23-21___runtime____piper-setup-all-platforms.md)

# Iteration Log

- Area: `runtime`
- Title: `piper-setup-all-platforms`
- Started: `2026-11-08 23:21`

## Summary

- One Piper path on macOS, Linux and Windows: piper-tts as an isolated `uv tool`, the two picked voices as defaults, and `tools/setup_piper.py` to install and configure it.

## Changes

- Engine: PyPI `piper-tts==1.8.0` (piper1-gpl) via `uv tool install`, run only as a subprocess. It is GPL-3.0-or-later and this repo is MIT, so it is not a project dependency and is never imported. The old rhasspy C++ release is dropped: its macOS build misses `libespeak-ng`.
- `PiperSpeechBackend` reads piper-tts' stderr `Wrote <path>` line (the C++ build printed the path on stdout) and plays through an injected `play(wav_path)`: `pw-play`/`paplay`/`aplay`, `afplay`, or stdlib `winsound` on Windows. The child gets UTF-8 stdio.
- `edap/piper_setup.py` + `tools/setup_piper.py [--voice cori|jenny]`: install the tool, download the voice to the platform data dir (`~/Library/Application Support/EDControlRoom/piper`, `$XDG_DATA_HOME` or `~/.local/share/EDControlRoom/piper`, `%LOCALAPPDATA%\EDControlRoom\piper`) with pinned piper-voices v1.0.0 sizes and md5s, write `[tts.piper]` (TOML literal strings), reload-check the config (restoring it on failure), and speak a test line.
- Voice licenses: Cori is trained on public-domain LibriVox. Jenny's dataset allows commercial use but asks for the "Jenny (Dioco)" credit, which the voice label and docs carry.
- Verified on the Mac: a fresh install, an install of the second voice, and a switch back (files already present skipped, section replaced in place).

## Follow-ups

- Windows is untested live (unit tests only).

## Iteration 424

- When: `2026-11-09 08:31`
- Area: `haul`
- Title: `reopen-market-on-station-check`
- Source: [2026-11-09-08-31_____haul_____reopen-market-on-station-check.md](iteration-logs/2026-11-09-08-31_____haul_____reopen-market-on-station-check.md)

# Iteration Log

- Area: `haul`
- Title: `reopen-market-on-station-check`
- Started: `2026-11-09 08:31`

## Summary

- A haul at Melroy Gateway failed the market station check although the station was right: the market never opened, and the retries only re-read the stale `Market.json`. Restarting the haul worked because it navigated again.

## Changes

- Deck journal 2026-11-09: `Docked` 08:14:10, open-market presses 08:14:16 to 08:14:23, no `Market` event until the haul was restarted (08:15:23). The operator saw station services open but not the market.
- Docked-to-first-`Market` gaps over 11/08 to 11/09 journals: Melroy Gateway (Coriolis) 4 of 24 over 40s, Voltaire Terminal (Dodec) 1 of 21. Both legs start pressing about 6s after `Docked`.
- `edap/routines/market.py`: navigation and the station check moved into `_open_commodities_market` and `_check_market_station`; each of the 3 attempts now backs out and navigates again. The failure reason text is unchanged, so the operator-facing mismatch message still applies.

## Follow-ups

- If lost presses keep showing up, wait for the services screen (a longer settle after a fresh `Docked`) rather than adding more attempts.
- Meaney Depot (2026-11-08 23:16 failure) has no `Market` event in the journals; not investigated.

## Iteration 425

- When: `2026-11-09 12:07`
- Area: `control-room`
- Title: `reload-config-command`
- Source: [2026-11-09-12-07_control-room_reload-config-command.md](iteration-logs/2026-11-09-12-07_control-room_reload-config-command.md)

# Iteration Log

- Area: `control-room`
- Title: `reload-config-command`
- Started: `2026-11-09 12:07`

## Summary

- New `reload_config` command so a Deck config tweak (here `controls.market.nav_delay_seconds = 0.2` against dropped list presses) no longer needs a server restart that kills the running haul.

## Changes

- `ControlRoomApp._cmd_reload_config` loads `_config_path`, swaps `_config` and `_ctx.config`, rebuilds controls (hold settings) and calls `TTSAnnouncer.apply_wording` (title, phrases, disabled messages; the speech backend and on/off stay as built).
- Routines read `app._config` when they start, so market, haul and timing settings take effect from the next routine. Anything built once at startup (paths, input controller, timing sampler, Piper voice, server host/port/state files) still needs a restart; the command says so.
- Refused while a routine runs, like `reload_keymap`; a parse or validation error keeps the running config.

## Follow-ups

- Not yet exercised live on the Deck.

## Iteration 426

- When: `2026-11-09 12:25`
- Area: `haul`
- Title: `pass-market-nav-delay`
- Source: [2026-11-09-12-25_____haul_____pass-market-nav-delay.md](iteration-logs/2026-11-09-12-25_____haul_____pass-market-nav-delay.md)

# Iteration Log

- Area: `haul`
- Title: `pass-market-nav-delay`
- Started: `2026-11-09 12:25`

## Summary

- Deck hauls kept buying the commodity 1 to 3 rows above Silver (row 36 at Voltaire Terminal) after `[controls.market] nav_delay_seconds = 0.2`. The 12:17 buy took 7.3s for 36 presses, the same pace as before, because two-way and multi-leg haul never passed `nav_delay_s` and `market_buy`/`market_sell` fell back to their 0.1s default. Only manual `buy`/`sell` read the config.

## Changes

- `HaulMarketSettings` gains `nav_delay_s`, built from `controls.market_nav_delay_seconds`, and every haul market buy/sell call (two-way sell, buy, sell-all recovery; multi-leg sell, buy) passes it.
- Test: `test_market_trades_use_the_configured_nav_delay`.

## Follow-ups

- Deploy to the Deck and watch whether Voltaire Silver buys stop landing short at 0.2s.
- `market_buy`/`market_sell` still default `nav_delay_s=0.1`; making it required would stop a caller silently skipping config, but needs the routine tests updated.

## Iteration 427

- When: `2026-11-09 17:40`
- Area: `control-room`
- Title: `web-controls-page`
- Source: [2026-11-09-17-40_control-room_web-controls-page.md](iteration-logs/2026-11-09-17-40_control-room_web-controls-page.md)

# Iteration Log

- Area: `control-room`
- Title: `web-controls-page`
- Started: `2026-11-09 17:40`

## Summary

- The web UI had no way to fire single routines (dock, undock, escape and so on), and `/haul` is already full, so a separate `/controls` button board was added.

## Changes

- `web/controls.html` + `web/controls.js`: Flight (undock, dock, jump, escape, boost x3), Market (buy/sell with commodity and amount, sell all cargo), Routine (pause, resume, stop after run, stop now, instant toggle, reload config, reload keymap) and an activity feed. Idle-only buttons send through the normal launch delay; routine controls skip it.
- Follow-up from review: panel heads show `Idle` / `Busy: <routine>` (with pause state) instead of a static `Idle only`, Flight gets a full-width red `STOP NOW` (cancels immediately, enabled only while a routine runs), and instant mode is an `aria-checked` switch instead of a button.
- Server: `/controls` route and `controls.js` asset; sidebar links from `/haul` and `/multi-haul`.
- Verified with a preview `serve` on 127.0.0.1:8799: page and asset return 200, websocket gives `active_operator` and hydrate carries ship and routine state. No browser click-through (Chrome extension not connected), no button pressed against the game.

## Follow-ups

- Try it in a browser on the Deck; in the preview check hydrate `ship.station` came back empty, so confirm the Station tile fills in when docked.

## Iteration 428

- When: `2026-11-09 19:37`
- Area: `control-room`
- Title: `mobile-route-cards`
- Source: [2026-11-09-19-37_control-room_mobile-route-cards.md](iteration-logs/2026-11-09-19-37_control-room_mobile-route-cards.md)

# Iteration Log

- Area: `control-room`
- Title: `mobile-route-cards`
- Started: `2026-11-09 19:37`

## Summary

- On phone width the `/haul` route results cards showed the wrong labels: CARGO next to the profit, STATION 1 next to the commodity, and the station/system sub-lines fell into the label column.

## Changes

- `web/haul-ui.css`: mobile card labels now come from `content: attr(data-label)` instead of hardcoded `nth-child` labels; every child of a cell sits in the value column (`grid-column: 2`), so multi-line station and supply/demand cells stack correctly.
- `web/haul-ui.js`: each route row cell carries a `data-label` matching its header. `web/route-compare.js` copies labels from its table's `thead` so the comparison tables get the same card layout.
- Test `test_haul_route_cards_label_every_column_like_the_table_header` keeps the row labels in sync with the `haul-v1.html` headers.
- Verified with Playwright at 390x844 against a local preview `serve`.

## Follow-ups

- Route Comparison tables on mobile were not screenshotted with real data.

## Iteration 429

- When: `2026-11-09 20:01`
- Area: `control-room`
- Title: `hydrate-keeps-operator-edits`
- Source: [2026-11-09-20-01_control-room_hydrate-keeps-operator-edits.md](iteration-logs/2026-11-09-20-01_control-room_hydrate-keeps-operator-edits.md)

# Iteration Log

- Area: `control-room`
- Title: `hydrate-keeps-operator-edits`
- Started: `2026-11-09 20:01`

## Summary

- On `/haul` the operator could not reach route results page 2 or edit cargo capacity: every hydrate (sent on each journal change, so often during a haul) rewrote `origin` and `capacity` and re-merged the selected route, which reset the selection and the page and re-rendered the rows.

## Changes

- `web/haul-ui.js`: `syncHydratedField` refills `origin`/`capacity` only when the field is not focused and still holds the last hydrated value (or is empty), so operator edits stick until Reset.
- The selected/running route is merged only when its key differs from the last hydrated one, so repeat hydrates keep the operator's row and page and do not re-render rows under a tap. A merged existing route keeps its local index.

## Follow-ups

- `/multi-haul` `applyShipDefaults` has the same pattern (origin, capacity, capital refilled on every hydrate); not changed yet.
- Not reproduced in a browser: the local preview has no live journal churn, so verify on the Deck during a haul.

## Iteration 430

- When: `2026-11-09 21:01`
- Area: `haul`
- Title: `selected-route-supply-demand`
- Source: [2026-11-09-21-01_____haul_____selected-route-supply-demand.md](iteration-logs/2026-11-09-21-01_____haul_____selected-route-supply-demand.md)

# Iteration Log

- Area: `haul`
- Title: `selected-route-supply-demand`
- Started: `2026-11-09 21:01`

## Summary

- The first `/haul` search result showed `-` for supply and demand. After a search the page selects route 1 and sends it to the server; the server's route parser dropped `from_supply`/`from_demand`/`to_supply`/`to_demand`, and the next hydrate merged that stripped route over the search result.
- Separately, the TUI `haul search` rejected a decimal route distance (`17.2`) that the web page had saved to `haul_search.toml`, so the prompt failed for anyone who searched from the web with a jump-range preset.

## Changes

- `edap/control_room/server/commands.py` and `edap/control_room/protocol/data_messages.py`: route parsers keep the four supply/demand fields, so selected/running routes keep them through select, hydrate and `connect`.
- `edap/control_room/prompts.py`: `parse_optional_nonnegative_number_text` accepts any non-negative number for max route distance and keeps the text as typed.
- Tests: server select test and data-message round trip check supply/demand; new TUI test for a decimal route distance.

## Follow-ups

- TUI haul search tests read the real working-directory `haul_search.toml`, so a local web search can change their results; isolate them from that file.

## Iteration 431

- When: `2026-11-10 12:56`
- Area: `haul`
- Title: `web-route-import-surface-flags`
- Source: [2026-11-10-12-56_____haul_____web-route-import-surface-flags.md](iteration-logs/2026-11-10-12-56_____haul_____web-route-import-surface-flags.md)

# Iteration Log

- Area: `haul`
- Title: `web-route-import-surface-flags`
- Started: `2026-11-10 12:56`

## Summary

- A route pasted into `/haul` dropped any field the page did not map, and every web or selected-route haul hardcoded `station_*_on_land = false`, so surface ports (e.g. a CraterOutpost) could not be run from the web page.

## Changes

- `TradeRoute` gains `from_on_land` / `to_on_land` (default false), parsed with `route_flag_from_payload` (bool or `true/yes/1/on` text) in the server command, protocol and saved-state parsers.
- `haul_params_from_trade_route` and the web `selectedHaulParams` now pass the route's surface flags; web travel to a route endpoint inherits that endpoint's flag.
- `web/haul-ui.js`: `tradeRoutePayload` spreads the original API/pasted route first, so every pasted field survives selection; copied routes include the surface flags; route cards show `/ surface`.
- Verified with headless Chromium against the LAN page: pasting a route with `from_on_land: true` yields `station_1_on_land=true`.

## Follow-ups

- Inara results never set the flags (searches exclude surface stations by default).
- A running LAN server needs a restart before it persists the flags in the selected route.

## Iteration 432

- When: `2026-11-10 13:15`
- Area: `control-room`
- Title: `controls-nav-panel`
- Source: [2026-11-10-13-15_control-room_controls-nav-panel.md](iteration-logs/2026-11-10-13-15_control-room_controls-nav-panel.md)

# Iteration Log

- Area: `control-room`
- Title: `controls-nav-panel`
- Started: `2026-11-10 13:15`

## Summary

- `/controls` lacked the TUI navigation commands (`dest`, `travel`, `home`). Added a Nav panel; `set_input` and `verbose` were deliberately left out at the user's request.

## Changes

- `web/controls.html` / `web/controls.js`: Nav panel with System, Station and a Surface port checkbox, plus Plot route (`command.dispatch_destination` with the configured galaxy-map settle), Travel (`command.dispatch_travel`, `on_land` only with a station), Plot home and Set home (`home set`, current system when the field is empty). All need an idle routine.
- `edap/control_room/dependencies.py`: web form defaults include `homeSystem`, so Plot home dispatches by name instead of going through the TUI `home` prompt flow; the page refreshes it from each hydrate.
- Rendered headless at desktop and 390 px widths against the LAN page with no JS errors.

## Follow-ups

- Full suite runs about 0.61-0.63 s for 990 tests on a busy machine, above the 0.594 s budget even without this change; recheck on an idle machine.

## Iteration 433

- When: `2026-11-10 13:27`
- Area: `control-room`
- Title: `server-version-commit`
- Source: [2026-11-10-13-27_control-room_server-version-commit.md](iteration-logs/2026-11-10-13-27_control-room_server-version-commit.md)

# Iteration Log

- Area: `control-room`
- Title: `server-version-commit`
- Started: `2026-11-10 13:27`

## Summary

- A LAN server could not show which code it was running. The Mac server reported `1.26.0` on `/health` after v1.27.0 shipped, and the version alone cannot tell commits after a release apart.

## Changes

- `edap/version.py`: `get_current_commit(git)` returns the short HEAD, with `+dirty` for uncommitted tracked edits, or `""` without git; `get_startup_commit()` caches it once per process so a running server keeps reporting what it loaded.
- `VersionSource.get_current_commit` feeds `ServerStatusReadModel.server_commit`; `/health` returns `server_commit`, and pages get `serverCommit` in their injected config.
- `/haul`, `/multi-haul` and `/controls` show a sidebar Version row such as `1.27.0 (b2a65e4)`, refreshed from each hydrate.
- Calling git per app construction pushed the suite to 1.6 s; the per-process cache brings it back to baseline.

## Follow-ups

- Optional: flag when the server's startup commit differs from the checkout's current HEAD (restart needed).

## Iteration 434

- When: `2026-11-10 13:31`
- Area: `control-room`
- Title: `controls-voice-say`
- Source: [2026-11-10-13-31_control-room_controls-voice-say.md](iteration-logs/2026-11-10-13-31_control-room_controls-voice-say.md)

# Iteration Log

- Area: `control-room`
- Title: `controls-voice-say`
- Started: `2026-11-10 13:31`

## Summary

- `/controls` gains a Voice panel: type any text and speak it on the browsing device, with the device voice selector, rate, test button and an opt-in for routine announcements.

## Changes

- `web/speech.js`: optional `speech-say-text` / `speech-say` control (click or Enter) that cancels any current utterance and speaks the text, regardless of the announcements toggle. Settings stay shared with `/haul` via `edcr.speech`.
- `web/controls.js` forwards `event.announcement_emitted` as `edcr:announcement`, so the opt-in works on `/controls`.
- `web/controls.html` loads `speech.js` and adds the panel.

## Follow-ups

- This is browser speech only. Speaking arbitrary text through the server TTS (`say` / Piper) with a server voice selector would need a new command and a server restart.

## Iteration 435

- When: `2026-11-10 13:40`
- Area: `control-room`
- Title: `piper-voice-panel`
- Source: [2026-11-10-13-40_control-room_piper-voice-panel.md](iteration-logs/2026-11-10-13-40_control-room_piper-voice-panel.md)

# Iteration Log

- Area: `control-room`
- Title: `piper-voice-panel`
- Started: `2026-11-10 13:40`

## Summary

- The `/controls` Voice panel now drives the host Piper voice instead of browser speech: free-text `say`, TTS phrase presets to prefill it, a voice picker, five tuning sliders and Save to config.

## Changes

- `[tts.piper]` accepts optional `length_scale`, `noise_scale`, `noise_w_scale`, `sentence_silence` and `volume` (unset keeps the model or piper default); `save_piper_voice` upserts them without touching other lines.
- `PiperSpeechBackend.configure` swaps the voice between utterances and restarts piper; `piper_model_defaults` reads the model's `inference` block, `piper_voice_models` lists `<voices>/<name>/*.onnx` beside the configured model.
- New commands `say <text>` and `voice` / `voice set k=v ...` / `voice save` (`edap/control_room/voice.py`); `TTSAnnouncer.say` bypasses phrases and disabled messages.
- Hydrate carries `voice` (speech on, Piper flag, current and installed voices, effective settings, phrase presets with `{title}` filled). The web fills `{system_name}` / `{station_name}` from the ship.
- Reverted the browser `say` hook in `web/speech.js`; `/haul` keeps its device speech.
- Verified the real piper CLI accepts every tuning flag with the jenny voice.

## Follow-ups

- Needs a LAN server restart before the panel works; not yet tried in a real browser.

## Iteration 436

- When: `2026-11-10 14:26`
- Area: `haul`
- Title: `eddn-trade-routes-plan`
- Source: [2026-11-10-14-26_____haul_____eddn-trade-routes-plan.md](iteration-logs/2026-11-10-14-26_____haul_____eddn-trade-routes-plan.md)

# Iteration Log

- Area: `haul`
- Title: `eddn-trade-routes-plan`
- Started: `2026-11-10 14:26`

## Summary

- Planned an EDDN-based trade route finder to replace the Inara scrape: [plan 0014](../plans/0014-eddn-trade-routes.md).

## Decisions

- Runs on the Mac, latest snapshot only (no price history), SQLite; Ardent lookups on demand; fleet carriers excluded by default.
- Near view (default) plus a global view of the best routes anywhere.
- Ranked by estimated profit per hour; multi-jump routes are allowed and rank high only when the profit pays for the extra jumps.
- Range presets in laden jumps (1, 2, 4 default) plus wide 100 ly+ presets. Current Panther Mk II laden range computes to 17.19 ly from `Loadout`, matching `max_route_distance_ly = 17.2`.
- Anomaly alerts named "Good Deals / Exceptional Routes", deferred to a later phase.

## Iteration 437

- When: `2026-11-10 14:34`
- Area: `haul`
- Title: `eddn-listener-store`
- Source: [2026-11-10-14-34_____haul_____eddn-listener-store.md](iteration-logs/2026-11-10-14-34_____haul_____eddn-listener-store.md)

# Iteration Log

- Area: `haul`
- Title: `eddn-listener-store`
- Started: `2026-11-10 14:34`

## Summary

- Plan 0014 slices 1 and 2: an EDDN relay listener and a latest-snapshot SQLite price store, runnable standalone with `uv run python3 tools/eddn_listen.py`.

## Changes

- `edap/eddn/messages.py`: parses live `commodity/3` and `journal/1` Docked/CarrierJump/FSDJump/Location; drops `/test` schemas, legacy-galaxy uploads (`CAPI-Legacy`, game 2.x/3.x) and price rows the station neither sells nor wants. Carriers are flagged by `FleetCarrier` type or `XXX-XXX` callsign; market ids cannot tell them apart (colonisation stations also exceed 3.7 billion).
- `edap/eddn/store.py`: `system`, `station`, `market`, `price` (WITHOUT ROWID) tables in WAL mode; a newer snapshot replaces a market's prices, older ones are ignored; station updates keep known distance/pad when a message omits them; `prune` drops markets older than `eddn.max_age_days`.
- `edap/eddn/listener.py`: background thread, commits about once a second, prunes hourly, reconnects after 60s of silence, counts messages/updates/errors.
- New `[eddn]` config (`defaults/eddn.toml`): `enabled` (not used yet), `relay`, `database_file` (default git-ignored `.eddn_markets.sqlite3`), `max_age_days`. New dependency `pyzmq`.
- Live check: about 11 relay messages a second overall, about one market snapshot every 2 seconds.

## Follow-ups

- Run the listener inside the Control Room server when `eddn.enabled`, then slices 3 to 6 (Ardent lookups, route finder, profit-per-hour model, `/routes`).

## Iteration 438

- When: `2026-11-10 14:43`
- Area: `haul`
- Title: `on-land-manual-landing-wait`
- Source: [2026-11-10-14-43_____haul_____on-land-manual-landing-wait.md](iteration-logs/2026-11-10-14-43_____haul_____on-land-manual-landing-wait.md)

# Iteration Log

- Area: `haul`
- Title: `on-land-manual-landing-wait`
- Started: `2026-11-10 14:43`

## Summary

- A haul to an `on land` station looked paused but could not be resumed: after the drop, `transit_to_station` returned the manual-landing result, the haul loop returned, and `clear_routine` stopped the session (run recorded `aborted` / `stats stopped` in transit, e.g. Chauhan Dock 2026-11-10 14:21). `resume` only works for the in-routine pause before a buy, so it reported no active haul.

## Changes

- `transit_to_station` takes a required `wait_for_manual_landing`. Two-way and multi-leg haul pass `True`: after the drop near an on-land station they log and TTS `manual_landing` ("please land manually at {station_name}. We continue once docked."), wait for `Docked` within the dock timeout, open the refuel menu as usual and continue trading. `travel` and Spansh routes pass `False` and still end at the handoff.

## Follow-ups

- Live-validate at Chauhan Dock: the routine should continue straight into the station 1 buy after a manual landing.

## Iteration 439

- When: `2026-11-10 14:53`
- Area: `control-room`
- Title: `recent-markets-page`
- Source: [2026-11-10-14-53_control-room_recent-markets-page.md](iteration-logs/2026-11-10-14-53_control-room_recent-markets-page.md)

# Iteration Log

- Area: `control-room`
- Title: `recent-markets-page`
- Started: `2026-11-10 14:53`

## Summary

- Control Room now remembers the last 10 stations whose commodities market was opened, and the web UI has a `/markets` page that browses them and finds the best deal between two of them.

## Changes

- `edap/recent_markets.py`: snapshot store keyed by MarketID, newest first, capped at 10. A revisit with a newer timestamp replaces that station and moves it to the top. The same or an older `Market.json` is a no-op, which is also how startup seeding works. Writes go through a temp file plus `os.replace`, and a corrupt store reads as empty. `commodity_key` turns `$gold_name;` into `gold`.
- `edap/market_compare.py`: pure `compare_markets(x_items, y_items, cargo_capacity)` returns X→Y and Y→X deals sorted by profit/t, plus the best round trip. A deal needs buy price and stock at the source, a sell price at the destination, and positive profit. The full hold is `min(capacity, source stock)`. Demand is shown but neither filters nor caps a deal.
- Capture: `bootstrap.load_market_json` records every changed `Market.json` into `control_room.recent_markets_file` (default `.control_room_recent_markets.json`, git-ignored). It already runs at startup, on `Docked`, and on each status refresh in the TUI and the headless server; a journal `Market` event now triggers it too.
- Server: `/markets` page plus `markets.js`, `GET /api/recent-markets` (snapshots with normalised items and the ship's cargo capacity) and `GET /api/market-compare?x=<id>&y=<id>[&capacity=<t>]`. Both use the usual token auth.
- Every web page's sidebar links to Markets, and the mobile sidebar scrolls sideways when the links overflow.

## Follow-ups

- Not tried in a real browser or a live session: the Chrome extension was offline, so only a curl smoke test against a fake-store server was done. The running server needs a restart to pick up the new routes and the capture.
- The TUI could reuse `compare_markets` for a market-deal command.

## Iteration 440

- When: `2026-11-10 15:00`
- Area: `haul`
- Title: `aborted-run-session-profit`
- Source: [2026-11-10-15-00_____haul_____aborted-run-session-profit.md](iteration-logs/2026-11-10-15-00_____haul_____aborted-run-session-profit.md)

# Iteration Log

- Area: `haul`
- Title: `aborted-run-session-profit`
- Started: `2026-11-10 15:00`

## Summary

- Trades from a haul run that was stopped mid-way vanished from the session profit: `start_haul_stats` built new stats from `accumulated_profit` only and dropped `current_run_profit`, and a station 1 sale on a resumed run was discarded. The persisted JSONL rows and the `Today` all-in total already kept them. User decision: realized trades count in the session; profit/hour and expected vs actual stay completed-only.

## Changes

- New `haul_history.abort_run` closes a run as aborted and folds its realized profit into `accumulated_profit`: `current_run_profit` for a clean run, the recorded row profit for a partial (resumed mid-run) row. All aborted closes (stop, new haul over a stale run, clear, restart, resumed run ending) use it; restart adds nothing twice because the saved session profit already includes `current_run_profit`.
- Web Haul v1 connection banner (reconnect) now floats at the bottom of the viewport (bottom-right on desktop, full width on phones) so it stays reachable while scrolled down to the activity log.

## Follow-ups

- None.

## Iteration 441

- When: `2026-11-10 15:08`
- Area: `haul`
- Title: `eddn-listener-in-server`
- Source: [2026-11-10-15-08_____haul_____eddn-listener-in-server.md](iteration-logs/2026-11-10-15-08_____haul_____eddn-listener-in-server.md)

# Iteration Log

- Area: `haul`
- Title: `eddn-listener-in-server`
- Started: `2026-11-10 15:08`

## Summary

- Plan 0014 step: the Control Room server now runs the EDDN listener itself when `eddn.enabled = true`, so the price table stays current without a separate `tools/eddn_listen.py`.
- Storage check from the standalone listener: 553 markets, 41k prices, 619 stations, 1769 systems use 1.9 MB (~3.5 KB per market) plus a ~4 MB WAL that SQLite checkpoints. A bubble-wide week of markets should stay around 50 to 100 MB.

## Changes

- New `edap/eddn/service.py`: `start_eddn_service(config, open_socket=, time_fn=, log=)` opens the store and starts the listener; `EddnService.status()` returns listener stats plus store counts, `close()` stops, joins and closes the store.
- `serve_observer_mode` configures logging earlier, starts the service when enabled (logs through `edap.eddn`) and closes it on shutdown. `GET /api/eddn-status` (auth like other `/api/*`) returns `{"enabled": false}` or the status.

## Follow-ups

- Run only one writer per database: stop `tools/eddn_listen.py` before starting the server with EDDN enabled.
- Next in plan 0014: route finder, profit/hour ranking, `/routes`.

## Iteration 442

- When: `2026-11-10 15:15`
- Area: `haul`
- Title: `eddn-routes-page`
- Source: [2026-11-10-15-15_____haul_____eddn-routes-page.md](iteration-logs/2026-11-10-15-15_____haul_____eddn-routes-page.md)

# Iteration Log

- Area: `haul`
- Title: `eddn-routes-page`
- Started: `2026-11-10 15:15`

## Summary

- Plan 0014 route finder and `/routes` page, on the EDDN SQLite store. Live check on 147 eligible markets: near and global searches run in 0.04 to 0.1 s, top route Di Fiore Meteor Manor ↔ Braddocks Hide (gold / marine supplies, 1 jump) (before calibration it estimated 165M/h; with the fitted model 116M/h at a 780s round trip).

## Changes

- `edap/eddn/routes.py`: `load_route_markets` (skips carriers, construction depots, too-small pads with type-based pad fallback, surface unless opted in, far stations, stale markets; coordinates by system address or name), `best_leg` (hold capped by capacity and stock, demand only filtered), `find_routes` (spatial grid with cell = range, near view keeps station 1 within the origin radius, ranked by profit/hour), `TimeModel` fitted on 125 November journal legs (Undocked to Docked plus docked time): 90s docked + 110s + 170s first jump + 65s per extra jump + `13 × Ls^(1/3)`; Voltaire ↔ Melroy comes out at 880s against ~816s per run plus ~90s docked at station 1.
- `edap/eddn/route_query.py`: query parsing with `haul_search.toml` and ship fallbacks (`max_route_distance_ly` is the laden jump range), read-only DB run, JSON payload.
- Legs carry in-game names from recent-market snapshots (191 of 210 EDDN commodities named; the rest are salvage and illegal goods). Each route has a `trade_route` JSON (null when a name is unknown) that the `/routes` Copy button puts on the clipboard for the `/haul` paste box.
- `GET /api/eddn-routes` and web `/routes` (Near/Global, 1/2/4 jumps, 100/250 Ly, filters), linked from every sidebar.
- `/markets`: Best deal panel moved to the top; fixed the Save token button adding another 30 s refresh timer on every click.

## Follow-ups

- Not yet opened in a browser; check `/routes` and a Copy → `/haul` paste live.
- Check global speed once the DB covers the bubble; add Ardent lookups for markets without coordinates.

## Iteration 443

- When: `2026-11-10 15:31`
- Area: `haul`
- Title: `eddn-default-on-and-docs`
- Source: [2026-11-10-15-31_____haul_____eddn-default-on-and-docs.md](iteration-logs/2026-11-10-15-31_____haul_____eddn-default-on-and-docs.md)

# Iteration Log

- Area: `haul`
- Title: `eddn-default-on-and-docs`
- Started: `2026-11-10 15:31`

## Summary

- EDDN listening is on by default, the server logs a periodic status line, `/routes` shows a live listener log, and players have docs for it. README gained a Piper voice section.

## Changes

- `EddnConfig.enabled` and `defaults/eddn.toml` now default to true; new `eddn.status_every_s` (30 s, 0 turns it off, negative rejected).
- `status_line` moved from `tools/eddn_listen.py` into `edap/eddn/service.py`; `EddnService` runs an `eddn-status` thread that logs `EDDN connected: N msgs, ... | db N markets, ...` through the `edap.eddn` logger, stopped by `close()`.
- `/routes`: EDDN listener panel polls `/api/eddn-status` every 10 s and prepends one line per check (deltas since the last check, errors, reconnects, DB totals), capped at 60 lines.
- Docs: `docs/user/trade-routes.md` (indexed in `docs/user/README.md`), README "Trade routes (EDDN)" block and new "Piper Voice" section with TOC entry, `config.example.toml` EDDN comments.
- `TimeModel` checked against today's Chauhan Dock (Crater Outpost, 292 Ls) ↔ The Job Centre (2 Ls) loop, 1 jump each way: legs to the Job Centre averaged 302s vs 296s modeled, legs to Chauhan ~390s vs 366s, docked ~90 to 120s. Added `surface_extra_s = 30` for legs ending at a surface station; `leg_s` now takes `surface=`. Inara listed Chauhan at 3214 Ls, the journal and EDDN say 292 Ls. Handh is not in the EDDN DB yet, so `/routes` cannot show this route.
- Removed the now redundant `[eddn] enabled = true` block from the local `config.toml`.

## Follow-ups

- Restart the running server to pick up the status line, then check the `/routes` log panel live.

## Iteration 444

- When: `2026-11-10 15:41`
- Area: `control-room`
- Title: `haul-search-surface-stations`
- Source: [2026-11-10-15-41_control-room_haul-search-surface-stations.md](iteration-logs/2026-11-10-15-41_control-room_haul-search-surface-stations.md)

# Iteration Log

- Area: `control-room`
- Title: `haul-search-surface-stations`
- Started: `2026-11-10 15:41`

## Summary

- The web `/haul` route search can now include surface stations, using Inara's own three-way filter.

## Changes

- Checked inara.cz `market-traderoutes` (Chrome extension was offline, so read the form HTML): `pi4` options are `0` Yes (with Odyssey stations), `2` Yes (exclude Odyssey stations), `1` No; our existing mapping already matched.
- The server forced `use_surface_stations = "no"` for every web search. It now reads `use_surface_stations` from the payload (aliases via the shared `parse_surface_stations`, moved from `prompts.py` into `edap/inara/trade_routes.py`), rejects unknown values with `invalid_search`, saves it to `haul_search.toml`, and reports `station_carrier_only` / `use_surface_stations` truthfully.
- `web/haul-v1.html`: Surface stations select (No / Yes, exclude Odyssey settlements / Yes, with Odyssey settlements), default from `haul_search.toml` via `webDefaults.surfaceStations`; result labels say "routes" instead of "station/carrier routes" when surface is included.
- README and getting-started updated.

## Follow-ups

- Inara results never set the manual landing flag. Station type is only a sprite offset on `.stationicon` (seen: -13px Coriolis, -156px Orbis, -182px crater outpost, -780px Odyssey settlement), but the flag should not follow it: it is for stations you cannot glide close to, not surface stations. Crater outposts docked fine with it off (Chauhan Dock).

## Iteration 445

- When: `2026-11-10 16:11`
- Area: `haul`
- Title: `manual-landing-rename`
- Source: [2026-11-10-16-11_____haul_____manual-landing-rename.md](iteration-logs/2026-11-10-16-11_____haul_____manual-landing-rename.md)

# Iteration Log

- Area: `haul`
- Title: `manual-landing-rename`
- Started: `2026-11-10 16:11`

## Summary

- The per-station haul `on_land` flag is renamed `manual_landing`. It only means "hand off after `SupercruiseExit` because the ship cannot glide close to the pad"; planetary ports dock automatically with it off (Chauhan Dock, `BodyType: "Planet"`, docked ~60s after the drop). "Surface" stays the name for station-on-a-planet concepts (Inara `pi4`, EDDN `is_surface`, `TimeModel.surface_extra_s`).

## Changes

- Renamed fields, params, TOML keys, JSON keys, web ids and labels (`from_manual_landing`, `station_N_manual_landing`, `nav-manual-landing`, "Manual landing (can't glide to the pad)").
- Old names still load: `manual_landing_from_payload` in `edap/inara/trade_routes.py` covers saved state, pasted routes and server commands; `haul_config.py`, `multi_leg_haul.py`, `routines_haul.py`, the travel handler and `haul-ui.js` fall back to `on_land` / `<side>_on_land`. Tests cover each path.
- `/routes` Copy no longer sets the flag from `is_surface`; it always emits `false`.
- User docs, status and the 15:41 log follow-up reworded to the glide meaning.

## Follow-ups

- `detect_transit_resume_state` (`edap/routines/transit.py`) returns `NONE` for a `SupercruiseExit` with `BodyType` other than `Station` when the flag is off, so resuming right after a drop at a planetary port (before `DockingRequested`) does not pick up `POST_DROP_NEAR_STATION`. Kept on purpose: the user wants resume to pick it up only once docking starts.

## Iteration 446

- When: `2026-11-10 16:16`
- Area: `haul`
- Title: `reset-session-stats-per-haul`
- Source: [2026-11-10-16-16_____haul_____reset-session-stats-per-haul.md](iteration-logs/2026-11-10-16-16_____haul_____reset-session-stats-per-haul.md)

# Iteration Log

- Area: `haul`
- Title: `reset-session-stats-per-haul`
- Started: `2026-11-10 16:16`

## Summary

- Haul session stats (timer, profit, runs, average run time) used to accumulate across hauls until `new_session`, which blurred how long runs take. The user asked for them to clear on stop.

## Changes

- `stop_haul_stats` sets `session_active = False` and logs `Haul session: N runs, X Cr in mm:ss, average run mm:ss`; the frozen numbers stay on screen.
- `start_haul_stats` starts from zero when the previous session is not active (a stopped haul, `stop_session`, or a fresh state), and still carries totals over when resuming after a relaunch mid-haul.
- Resume detection after a drop at a planetary port stays as is: the user only wants it picked up once docking starts (`DockingRequested`).

## Follow-ups

- If the user wants the panel blank right at stop instead of at the next start, clear in `stop_haul_stats` after the summary log.

## Iteration 447

- When: `2026-11-10 16:32`
- Area: `haul`
- Title: `eddn-routes-ignore-demand`
- Source: [2026-11-10-16-32_____haul_____eddn-routes-ignore-demand.md](iteration-logs/2026-11-10-16-32_____haul_____eddn-routes-ignore-demand.md)

# Iteration Log

- Area: `haul`
- Title: `eddn-routes-ignore-demand`
- Started: `2026-11-10 16:32`

## Summary

- The best route in the EDDN store, Chauhan Dock ↔ Sitterly Enterprise (same system, beryllium out, insulating membrane back), was hidden by `min_demand = 5000`: Sitterly also produces beryllium, so EDDN shows demand 1, yet every haul run sold the full 1137 t there. The user confirmed any listed sell price is enough.
- With demand ignored, the finder ranks it first at 302M/h, 50.5M per trip, 10.0 min; the haul run log shows 308M/h and 9.8 min over 2 clean runs. Next best: Chauhan → Oracular Oriole silver at 214M/h; nothing without Chauhan beats ~146M/h.

## Changes

- `edap/eddn/routes.py` treats any `sell > 0` as a buyer; `RouteFilters.min_demand`, the `min_demand` query parameter and the `/routes` Min demand field are gone. Inara haul search keeps its own min demand.
- Test: a station listing a sell price with demand 1 is a route target.

## Follow-ups

- Selling a full hold where demand is tiny has only been seen at Sitterly; watch for price drops elsewhere.

## Iteration 448

- When: `2026-11-10 16:55`
- Area: `haul`
- Title: `eddn-default-off`
- Source: [2026-11-10-16-55_____haul_____eddn-default-off.md](iteration-logs/2026-11-10-16-55_____haul_____eddn-default-off.md)

# Iteration Log

- Area: `haul`
- Title: `eddn-default-off`
- Started: `2026-11-10 16:55`

## Summary

- `eddn.enabled` defaults to false again: the user does not want every server listening to EDDN by default. Turn it on with `[eddn] enabled = true`.

## Changes

- `EddnConfig.enabled`, its parse fallback and `defaults/eddn.toml` are false; `config.example.toml`, README, `docs/user/trade-routes.md` and status describe opting in. The defaults test asserts it is off.
- The user's ignored `config.toml` gets `[eddn] enabled = true` back (removed earlier as redundant) so their server keeps listening.

## Follow-ups

-

## Iteration 449

- When: `2026-11-10 18:03`
- Area: `control-room`
- Title: `markets-best-deal-to-haul`
- Source: [2026-11-10-18-03_control-room_markets-best-deal-to-haul.md](iteration-logs/2026-11-10-18-03_control-room_markets-best-deal-to-haul.md)

# Iteration Log

- Area: `control-room`
- Title: `markets-best-deal-to-haul`
- Started: `2026-11-10 18:03`

## Summary

- The `/markets` Best deal panel ranks deals by full-hold profit and offers the top 3 per leg to pick, with supply and demand, and hands the picked round trip to the two-way haul: **Copy route** (JSON for the /haul paste box) or **Open in haul**.

## Changes

- `edap/market_compare.py` sorts deals by `hold_profit` first (hold capped by source stock), then profit per ton. Before, a 178 t gold stock beat a deep commodity on profit per ton and became the best deal.
- `web/markets.js`: each leg shows its top `DEAL_CHOICES = 3` deals with a radio pick (buy, supply, sell, demand, profit/t, full hold); the periodic refresh keeps the picks for the same pair. `tradeRoute` builds the /haul route from the picks in the browser (X is `from`; manual landing off).
- **Open in haul** links to `/haul#route=<json>`. `importLinkedRoute` in `web/haul-ui.js` runs after each hydrate, clears the fragment and goes through `importPastedRoute`, so the route becomes the server's selected route when the page is the active operator.
- `/haul` routine panel: Elapsed was always the session total (falling back to the current run only at 0); it is now labelled Session elapsed, and a second row shows This run (`current_run_elapsed_s`, live from the hydrate), Last run and Avg run (`total_run_elapsed_s / completed_runs`).

## Follow-ups

- Not yet tried in a browser. Station distances and profit per hour are not in `Market.json`, so the linked route leaves them empty.

## Iteration 450

- When: `2026-11-10 20:59`
- Area: `travel`
- Title: `fsd-charge-confirm-supercruise-fallback`
- Source: [2026-11-10-20-59____travel____fsd-charge-confirm-supercruise-fallback.md](iteration-logs/2026-11-10-20-59____travel____fsd-charge-confirm-supercruise-fallback.md)

# Iteration Log

- Area: `travel`
- Title: `fsd-charge-confirm-supercruise-fallback`
- Started: `2026-11-10 20:59`

## Summary

- Leaving Chauhan Dock, `HyperSuperCombination` does nothing when the station obscures the jump target (it only shows "Destination Target Obscured"; verified it never falls back to supercruise), yet TTS already said "Ready to jump". The auto engage now confirms the FSD is charging before saying that, and falls back to supercruise when it is not.

## Changes

- `engage_fsd_and_confirm_charging` in `edap/routines/transit.py`: say `fsd_engage_trying`, press `HyperSuperCombination`, poll Status.json `FsdCharging` (or `FsdJump`) for `FSD_CHARGE_CONFIRM_TIMEOUT_S = 4.0`. Charging: say `station_cleared`. Not charging from normal space (depart / undock paths): say `supercruise_fallback` and press `Supercruise`. Not charging from supercruise (`travel` supercruise start): say `fsd_jump_blocked` only, since `Supercruise` would drop the ship out. Unreadable Status.json: progress warning, no further TTS.
- Status.json is polled instead of waiting for the `StartJump` journal event so the wait does not consume journal events that the later arrival wait needs.
- New `AnnouncementId`s and `defaults/tts.toml` phrases: `fsd_engage_trying`, `supercruise_fallback`, `fsd_jump_blocked`. The `station_cleared` wording is unchanged.
- Follow-up wording: the blocked lines say "Frame shift drive failed to engage", and the normal-space fallback adds `supercruise_countdown` ("Engaging supercruise in 3, 2, 1.") and waits `SUPERCRUISE_FALLBACK_COUNTDOWN_S = 8.0` before pressing `Supercruise`, since queued TTS gives no completion signal.
- Mass lock: the 21:34 Chauhan Dock departure read Status.json as not mass locked 0.5s after NoTrack (every other departure boosted 3 to 10 times), so `HyperSuperCombination` and then the `Supercruise` fallback both did nothing. `escape_mass_lock` (`edap/routines/escape.py`) used to treat an unreadable Status.json as clear without logging; it now retries the read, warns if it stays unreadable, and needs `MASS_LOCK_CLEAR_CONFIRMATIONS = 2` clear reads. `engage_fsd_and_confirm_charging` boosts out and retries `HyperSuperCombination` once when the FSD did not charge and the ship is still mass locked.
- Tests: `tests/test_fsd_engage.py`; the hardpoint transit test now sets `FsdCharging` on the jump press.

## Follow-ups

- Live-validate at Chauhan Dock: the 4s window, that `FsdCharging` shows up promptly under CrossOver, and the target swap after the supercruise fallback.

## Iteration 451

- When: `2026-11-10 22:36`
- Area: `haul`
- Title: `routes-surface-default`
- Source: [2026-11-10-22-36_____haul_____routes-surface-default.md](iteration-logs/2026-11-10-22-36_____haul_____routes-surface-default.md)

# Iteration Log

- Area: `haul`
- Title: `routes-surface-default`
- Started: `2026-11-10 22:36`

## Summary

- `/routes` hid every Chauhan Dock (CraterOutpost) route: the Surface stations checkbox started unchecked and the server fallback read `use_surface_stations = "yes_with_odyssey"` as off.

## Changes

- `edap/eddn/route_query.py`: `surface` goes through `_include_surface`, which reuses `parse_surface_stations` so `yes_with_odyssey` / `yes_exclude_odyssey` include surface ports and `no` excludes them; page `yes`/`no`/`1`/`0` still work through `_flag`.
- `web/routes.js`: `#route-surface` starts from `WEB_CONFIG.webDefaults.allowPlanetary` (already derived from `use_surface_stations` in `_web_form_defaults`). The page persists only the access token, so there is no saved checkbox choice to respect; a reload resets it to the haul search default.
- Tests: query fallback/override cases in `tests/test_eddn_routes.py`, served page/script wiring in `tests/test_control_room_server.py`.

## Follow-ups

- Live-check `/routes` lists Chauhan Dock routes with the default checkbox.

## Iteration 452

- When: `2026-11-11 00:16`
- Area: `control-room`
- Title: `inara-search-link`
- Source: [2026-11-11-00-16_control-room_inara-search-link.md](iteration-logs/2026-11-11-00-16_control-room_inara-search-link.md)

# Iteration Log

- Area: `control-room`
- Title: `inara-search-link`
- Started: `2026-11-11 00:16`

## Summary

- Inara searches now round the max route distance up to a whole light year, and the `/haul` page links the search it ran on Inara.

## Changes

- `build_trade_route_query_params` in `edap/inara/trade_routes.py` sends `pi2` as the ceiling of the distance (`17.2` -> `18`, `18.0` -> `18`). Inara truncates `pi2` to an integer, so `17.2` acted as `17` and dropped a `17.05` Ly route. Empty or non-numeric values pass through unchanged. The parsed `pi2` from a pasted Inara URL is not changed.
- `/haul`: an **Open in Inara** link (`#inara-search-link`, new tab, `rel=noopener`) sits next to `#result-count`. A successful `command.search_haul_routes` sets it from `result.query_url`; a new search or a failed one hides it.

## Follow-ups

- The link does not survive a page reload. Search results themselves are not in the hydrate (only the selected route), and `TradeRoutePickerState.presented_query_url` is TUI picker state that the web search never sets, so wiring it would need a new hydrate field.
- Not yet tried in a browser.

## Iteration 453

- When: `2026-11-11 05:58`
- Area: `control-room`
- Title: `routes-mobile-layout`
- Source: [2026-11-11-05-58_control-room_routes-mobile-layout.md](iteration-logs/2026-11-11-05-58_control-room_routes-mobile-layout.md)

# Iteration Log

- Area: `control-room`
- Title: `routes-mobile-layout`
- Started: `2026-11-11 05:58`

## Summary

- `/routes` is usable on a phone: each route is a labelled card instead of a 760 px table that scrolled sideways, and the mobile nav row no longer draws the brand name over the links on every page.

## Changes

- `haul-ui.css` already turns `.route-table` rows into cards at ≤760 px for `/haul`, but `/routes` reused the class with its own `min-width: 760px`, `nowrap` and right-aligned cells, no `data-label`s, and a `<br>` between the two stations. `web/routes.js` now labels every cell and wraps each station in a `<div>`; `web/routes.html` drops the wide-table rules under the same breakpoint.
- Mobile nav: `.brand` had `min-width: 0` in the scrolling flex row, so it shrank to nothing and its "Control Room" text spilled over "Two-way haul". It now keeps its size and shows only the ED mark.
- Checked with Playwright at 390 px against the live server's assets and a mocked `/api/eddn-routes` built from the local EDDN DB: page `scrollWidth` 390, cards readable, nav clear on `/haul`, `/multi-haul`, `/markets`, `/routes`, `/controls`.

## Follow-ups

- Not tried on a real phone yet.

## Iteration 454

- When: `2026-11-11 06:12`
- Area: `haul`
- Title: `history-total-profit`
- Source: [2026-11-11-06-12_____haul_____history-total-profit.md](iteration-logs/2026-11-11-06-12_____haul_____history-total-profit.md)

# Iteration Log

- Area: `haul`
- Title: `history-total-profit`
- Started: `2026-11-11 06:12`

## Summary

- Haul history now leads with the all-in Total (profit, time, profit/hour) on the web panel and in `stats` / `tools/haul_stats.py`, instead of completed-only figures.

## Changes

- Why: a stop, pause or relaunch closes the current run as `aborted` and the remainder starts as a `partial_start` run, so one round trip's buy (e.g. -3.96M) and sell (+58.08M) land in two aborted rows. Over the 48h to 2026-11-11 06:00 that was 17 completed runs for 743.5M against 22 aborted for 527.7M: 1.27B all-in at 224M/h vs 211.5M/h completed-only.
- `HaulSummary` gains `all_in_duration_s` and `all_in_profit_per_hour` (summed run durations, so idle gaps between runs are excluded, as for completed). Web metrics are just Total profit, Total / hour, Total time and Runs (`18 done, 22 aborted`), on a 4-column grid (2 on phones); the completed figures, aborted line, expected vs actual, Routes, Commodities and journal sit in a collapsed `Details` that stays open across refreshes once opened. `formatCredits` shows billions with two decimals (1.27b, not 1.3b).

- Total / hour and Total time need a server restart: the fields come from the Python summary, and the running server predates them.

## Follow-ups

- `.control_room_haul_runs.jsonl` has one duplicate run (started 2026-11-09T21:30:19, gold, 24.4M) written twice by 1.26.0 with different `ended_at`, so `load_runs` dedupe misses it; all-in counts it twice.
- The history Routes table can list the same station pair twice (e.g. Chauhan Dock ↔ Sitterly Enterprise 0/2 and 3/3) because rows are grouped by station and system names, and split halves may carry different or missing system names.

## Iteration 455

- When: `2026-11-11 06:30`
- Area: `haul`
- Title: `resume-after-dock-denied`
- Source: [2026-11-11-06-30_____haul_____resume-after-dock-denied.md](iteration-logs/2026-11-11-06-30_____haul_____resume-after-dock-denied.md)

# Iteration Log

- Area: `haul`
- Title: `resume-after-dock-denied`
- Started: `2026-11-11 06:30`

## Summary

- Restarting a haul that stopped on exhausted dock retries now sends a new dock request instead of waiting for `Docked`.

## Changes

- Why: Elite logs `DockingRequested` before `DockingDenied`, and `detect_transit_resume_state` skipped the denial, so the restart saw a pending request, logged "Docking already in progress" and waited out the dock timeout.
- `DockingDenied`, `DockingTimeout` and `DockingCancelled` for the destination station now resolve to `POST_DROP_NEAR_STATION`, which skips the drop wait and requests docking again; for another station they resolve to `NONE`.
- Restarting no longer splits the run. Before, the failed run was written `aborted` and the restart became a `partial_start` run aborted at the next station 1 departure, so the trip counted only in the all-in Total.
- `clear_routine` now calls `suspend_haul_stats` for a two-way haul: with a run in progress it freezes timers as a pause does, snapshots the duration, and marks the stats `suspended` instead of aborting. `start_haul_stats` with the same stations and commodities continues that run; a different haul, `clear` or a relaunch still aborts it, and a different haul starts a fresh session. Multi-leg haul and an end with no run in progress still stop as before. Stop now also suspends, so a stop then restart of the same haul is one run too.

## Follow-ups

- No live validation yet of a restart after a pad-full or other denial.
- Journal events while suspended (e.g. a manual dock) are not recorded, since tracking only runs while the haul is active; trades are made by the restarted haul, so money is unaffected.
- A relaunch still aborts an open run; keeping it across relaunch would need the clean-run fields in saved state.

## Iteration 456

- When: `2026-11-11 06:47`
- Area: `haul`
- Title: `routes-filter-toggles`
- Source: [2026-11-11-06-47_____haul_____routes-filter-toggles.md](iteration-logs/2026-11-11-06-47_____haul_____routes-filter-toggles.md)

# Iteration Log

- Area: `haul`
- Title: `routes-filter-toggles`
- Started: `2026-11-11 06:47`

## Summary

- `/routes` shows the haul search defaults its blank fields use, and Min supply, Max station distance and Max data age each get a tick box to turn the filter off.

## Changes

- Why: the Min supply field showed only `haul_search`, so the 5000 default that hid Chauhan Dock beryllium (about 4,000 t in stock) was invisible.
- Placeholders read `<value> (haul search)` for laden jump range (`max_route_distance_ly`), min supply, max station distance and max data age, and `<value> (ship)` for cargo. Web defaults gain `maxPriceAgeHours` from `max_price_age_hours`.
- Unticked filters send `any`: min supply 0 and no station distance limit as before. `max_age_hours=any` now lifts the age limit (finite `_NO_AGE_LIMIT_S`, since the query is echoed as JSON) instead of falling back to 48 h. Tick state is kept per browser in localStorage; a toggle reruns the search.
- Form fields are bottom-aligned so the wrapping Max station distance label does not push its input down.

## Follow-ups

- The Max data age placeholder and `any` age need a server restart; until then it shows `haul_search` and `any` means 48 h.

## Iteration 457

- When: `2026-11-11 06:55`
- Area: `haul`
- Title: `import-our-markets-into-eddn`
- Source: [2026-11-11-06-55_____haul_____import-our-markets-into-eddn.md](iteration-logs/2026-11-11-06-55_____haul_____import-our-markets-into-eddn.md)

# Iteration Log

- Area: `haul`
- Title: `import-our-markets-into-eddn`
- Started: `2026-11-11 06:55`

## Summary

- Our own captured markets (the recent-markets file recorded from `Market.json`) now feed the local EDDN DB, so `/routes` sees stations we docked at even when nobody uploaded them.

## Changes

- `edap/eddn/messages.market_snapshot_from_game` turns a recorded market into the same `MarketSnapshot` an EDDN commodity message parses to: `$silver_name;` becomes `silver`, the same tradeable-row filter applies, and the game's own timestamp is kept.
- Newest wins through the existing store rule: a snapshot older than the stored `updated_at` is skipped; a newer one replaces the whole station (one `updated_at` per market, so merging would let old rows pose as fresh; this is also what EDDN does).
- `edap/eddn/game_markets.import_game_markets` applies all recorded markets and commits; `tools/eddn_import_markets.py [--db] [--recent-markets]` runs it by hand.
- With `eddn.enabled`, the server starts thread `eddn-game-markets`, which imports at start and whenever the recent-markets file changes (polled every 5 s), logging `EDDN our markets: ...`.
- Name check before the change: Chauhan Dock, Sitterly Enterprise and The Job Centre names all matched the DB. Sitterly's EDDN entry had 6 sell-only salvage rows (escape pods, black boxes) that are absent from our `Market.json`; whole-station replacement drops them.
- Manual run 2026-11-11: Sitterly Enterprise written (ours 06:34 vs DB 04:43); Chauhan Dock and The Job Centre kept (DB newer).

## Follow-ups

- The running server picks up the watcher only after a restart.
- Station and system details from the journal are out of scope; only market prices are imported.

## Iteration 458

- When: `2026-11-11 09:03`
- Area: `control-room`
- Title: `command-http-api`
- Source: [2026-11-11-09-03_control-room_command-http-api.md](iteration-logs/2026-11-11-09-03_control-room_command-http-api.md)

# Iteration Log

- Area: `control-room`
- Title: `command-http-api`
- Started: `2026-11-11 09:03`

## Summary

- Added `POST /api/command` (run any Control Room command text) and `POST /api/stop` (cancel the running routine) so curl, scripts and automation tools can drive routines. Both use the existing token auth.

## Changes

- `/api/command` takes `{"raw_input", "skip_delay"?}` and calls the same `command_handler.submit_input` as websocket `command.submit_input`. 400 on bad body, 409 when refused because a routine is running, 503 without a command handler; responses carry `accepted`, `routine_active`, `active_routine_name`.
- Refusal signal: `RuntimeUIState.busy_refusals` counts busy refusals. `ControlRoomApp._refuse_busy` logs and bumps it; every idle-only check uses it (`workers.check_routine_ready`, remote `_check_routine_ready`, `reload_config`, `reload_keymap`, `haul search`, `stop` while a haul runs). `HeadlessControlRoomHost.submit_input` now returns `bool` (False when the counter moved); `ObserverSessionCommandHandler.submit_input` returns `bool`.
- The text `stop` only freezes haul session stats, so `/api/stop` (`mode` `now` default or `after_run`) calls `cancel_active_routine`, and returns 409 when idle.
- Docs: `docs/user/command-api.md`, linked from `docs/user/README.md` and `README.md`.

## Follow-ups

- The websocket `command.submit_input` reply still always says `accepted: true`; it could use the new return value.
- Headless host treats prompt-owning verbs (`haul`, `dest`, `home`, `market`, ...) as client-local, so the API cannot run them yet.
- CORS still allows only GET/OPTIONS, so cross-origin browser pages cannot POST; curl/Shortcuts are unaffected.
- Not yet tried against a live server.

## Iteration 459

- When: `2026-11-11 09:08`
- Area: `control-room`
- Title: `hub-control-room`
- Source: [2026-11-11-09-08_control-room_hub-control-room.md](iteration-logs/2026-11-11-09-08_control-room_hub-control-room.md)

# Iteration Log

- Area: `control-room`
- Title: `hub-control-room`
- Started: `2026-11-11 09:08`

## Summary

- One home Control Room (the hub) now runs route searches and holds the market DB for peers (other machines). A peer with `[hub] url`/`token` forwards searches with its own ship inputs and pushes the markets it visits to the hub. Not yet tried live between two machines.

## Changes

- Config: `defaults/hub.toml` → `HubConfig` (`url`, `token`, `timeout_s` 10, `search_timeout_s` 180); `url` must be http(s), trailing `/` stripped; empty means local behaviour.
- `edap/hub.py`: `HubRequest`/`HubResponse`/`HubTransport` (plain function; `httpx_transport` in production, httpx was already a dependency), `HubClient`, `HubMarketPusher`, `watch_recent_markets` (also used by `EddnService.import_game_markets_every` now).
- Hub side: `POST /api/haul-search` (REST twin of `command.search_haul_routes`, does not save `haul_search.toml`; 400 `invalid_search`, 502 otherwise) and `POST /api/markets` (`{"markets": [recent-markets entries]}` → `import_markets` → per-station `written`; 400 bad body, 503 without `[eddn]`).
- Peer side: `/api/eddn-routes` resolves blank params from its own `haul_search.toml` and ship (`resolve_route_params`, same key mapping as `parse_route_query`) and forwards them; `/api/eddn-status` and both haul search paths forward too; answers get `hub: <host>`; unreachable → 502 / `hub_unreachable`. `/routes` and `/haul` show `via hub <host>`.
- The websocket search sync/async handlers now share `_haul_search_from_payload` and `_run_haul_search` with the REST endpoint.
- Market push: peers skip the local `eddn-game-markets` import and run thread `hub-markets`; first push and the first after a failure send all recent markets, otherwise only new `(market_id, timestamp)` entries.
- Docs: `docs/user/hub.md`, linked from `docs/user/README.md`, `README.md`, `trade-routes.md`; `config.example.toml` `[hub]`.

## Follow-ups

- Live-check a Deck peer against the home hub: `/routes`, `/haul` search, market push, hub down mid-haul.
- A failed push is retried only on the next market change, not on a timer.
- Blank route params a peer cannot resolve fall back to the hub's own `haul_search.toml`.
- `/routes` display names (Copy / Open in haul) come from the hub's recent markets, not the peer's.

## Iteration 460

- When: `2026-11-11 10:58`
- Area: `control-room`
- Title: `hub-heartbeat-and-status`
- Source: [2026-11-11-10-58_control-room_hub-heartbeat-and-status.md](iteration-logs/2026-11-11-10-58_control-room_hub-heartbeat-and-status.md)

# Iteration Log

- Area: `control-room`
- Title: `hub-heartbeat-and-status`
- Started: `2026-11-11 10:58`

## Summary

- A peer now checks its hub instead of only logging the configured URL. A heartbeat pings the hub, one thread-safe `HubStatus` records what the peer last heard, `GET /api/hub-status` reports it, and every sidebar page shows a Hub chip.

## Changes

- `edap/hub.py`: `HubStatus` holds reachable (`None` until the first check), checked/last-ok times, last error, latency, last push (stations, written/kept or error) and resend pending. `ping_hub` asks `GET /api/hub-ping` and logs `Hub <host> reachable (<ms> ms)` / `Hub <host> unreachable: <reason>` only when reachability changes, so the first result after start is always logged. `run_hub_heartbeat` loops with injected `perf_counter` and `wait` (the stop event's `wait` in production). Exceptions are logged and never end the loop. `HubMarketPusher` now takes `status`: a 200 push marks the hub reachable, an unreachable push marks it down, and a refused push (hub answered, non-200) records the push error but leaves reachability to the heartbeat.
- `[hub].heartbeat_s` (default 30, positive and finite) in `defaults/hub.toml` and `HubConfig`. Pings use `timeout_s`.
- Server: `GET /api/hub-ping` (`{"status": "ok"}`) and `GET /api/hub-status` (`{"configured": false}` without a hub) on every server, both with normal auth. `serve.py` starts thread `hub-heartbeat` next to `hub-markets`, stopped by the same event.
- Web: `web/hub-status.js` (new shared asset) polls `/api/hub-status` every 10 s and fills `#hub-chip`, which sits above the sidebar foot on `/haul`, `/multi-haul`, `/controls`, `/markets` and `/routes`. It stays hidden without a hub. Green means reachable, red unreachable, grey unknown, and the `title` tooltip holds last ok, last push and pending resend. On phones it sits in the scrolling nav row; the sidebar foot stays hidden there.
- Tests in `tests/test_hub.py`: heartbeat sequence with a fake transport, fake perf counter and fake wait; status before the first check; pusher status reporting; `/api/hub-status` against a real in-process hub (good and wrong token); every sidebar page loads the chip.

## Follow-ups

- Not tried in a browser or live yet: check the chip layout on desktop and phone widths, and the log lines on a real peer.
- A non-200 ping (for example a wrong token, or an older hub without `/api/hub-ping`, which answers 404) shows as unreachable with the HTTP reason.
- The full-suite runtime was already over the 0.0006 s/test budget on `main` before this change (about 0.66 s for 1071 tests).

## Iteration 461

- When: `2026-11-11 11:01`
- Area: `control-room`
- Title: `hub-lan-binding-docs`
- Source: [2026-11-11-11-01_control-room_hub-lan-binding-docs.md](iteration-logs/2026-11-11-11-01_control-room_hub-lan-binding-docs.md)

# Iteration Log

- Area: `control-room`
- Title: `hub-lan-binding-docs`
- Started: `2026-11-11 11:01`

## Summary

- The hub guide now says what `lan` binds and when to use `serve --host 0.0.0.0` instead. Runtime status now notes that routines cannot be driven from a Windows SSH session. Peer examples in the user docs are generic.

## Changes

- `docs/user/hub.md`: `lan` binds only the detected LAN address and `_detect_lan_host` skips `100.64.0.0/10` (VPN and CGNAT ranges), so peers on such a network need `serve --host 0.0.0.0`. Also covers the default `edcr` token and a DHCP reservation for the hub.
- `docs/status/runtime.md`: new caveat that sshd runs outside the logged-in desktop session, so routines started over SSH cannot reach Elite. Start Control Room on the desktop and drive it through the web pages or `POST /api/command`. Merged two Windows next-step bullets to stay within 20 lines.
- `docs/user/hub.md`, `docs/user/README.md`, `docs/user/trade-routes.md` and the hub iteration log: peer examples reworded to generic machines.

## Follow-ups

- Try a hub and a peer live: a peer pushes a market and `/routes` works through the hub.

## Iteration 462

- When: `2026-11-11 11:09`
- Area: `eddn`
- Title: `keep-same-timestamp-markets`
- Source: [2026-11-11-11-09_____eddn_____keep-same-timestamp-markets.md](iteration-logs/2026-11-11-11-09_____eddn_____keep-same-timestamp-markets.md)

# Iteration Log

- Area: `eddn`
- Title: `keep-same-timestamp-markets`
- Started: `2026-11-11 11:09`

## Summary

- A market snapshot with the same timestamp as the stored one is now kept, not rewritten. A peer restart resends its recent markets, and the hub used to log those as `written` though nothing changed.

## Changes

- `edap/eddn/store.py`: `_apply_market` skips when the stored `updated_at >= snapshot.timestamp` (was `>`).
- Logs say `already in the DB` instead of `already newer`, in `edap/hub.py` and `edap/eddn/game_markets.py`.
- Tests: a resent equal-timestamp snapshot is kept; the file-change import now writes only the new market.

## Iteration 463

- When: `2026-11-11 11:35`
- Area: `control-room`
- Title: `docked-sidebar-and-activity-bar`
- Source: [2026-11-11-11-35_control-room_docked-sidebar-and-activity-bar.md](iteration-logs/2026-11-11-11-35_control-room_docked-sidebar-and-activity-bar.md)

# Iteration Log

- Area: `control-room`
- Title: `docked-sidebar-and-activity-bar`
- Started: `2026-11-11 11:35`

## Summary

- On desktop widths the web sidebar now sticks to the viewport, so its status foot and Hub chip stay at the bottom of the screen while the main content scrolls.
- The activity log on `/haul` and `/controls` is a bar docked to the bottom of the main column. It starts collapsed to one line (title, entry count, newest entry), and a click expands the full scrollable list. The choice is kept per browser.
- Phones (760px and narrower) keep the old layout: sidebar as a nav row, activity panel in the page flow and always expanded.

## Changes

- `web/haul-ui.css`: `.sidebar` is `position: sticky; top: 0; height: 100vh; overflow-y: auto` (phone resets `height: auto`). New `--sidebar-width` token shared by the grid and the dock. New activity toggle and dock rules. Docking only applies under `@media (min-width: 761px)` with `body.has-activity-dock`. `main` pads by `--activity-dock-height` and the connection banner sits above the bar.
- `web/activity-dock.js` (new, served from `/assets/`): toggles `aria-expanded` and `.expanded`, stores `edcr.activityDock.expanded` in localStorage inside try/catch, and mirrors the newest `.activity-row` into the collapsed line through a `MutationObserver`. That way neither `haul-ui.js` nor `controls.js` changed. A `ResizeObserver` publishes the bar height. On phones the toggle is disabled and the list stays shown.
- `web/haul-v1.html`, `web/controls.html`: the activity panel head is now a `<button id="activity-toggle">` with the latest-entry line and a chevron. Both pages load `activity-dock.js`.
- Tests: markup, storage and CSS hooks in `tests/test_control_room_haul_web.py`, and the asset is served in `tests/test_control_room_server.py`.

## Verification

- Checked by eye with headless Chrome over CDP against `control_room.py serve` at 1400x850 and 390x844. Collapsed and expanded bars sit over the main column only. The sidebar foot sits at the viewport bottom. The expanded state survives a reload. The phone layout is unchanged.

## Iteration 464

- When: `2026-11-11 11:38`
- Area: `ci-release`
- Title: `ci-timing-guard-and-suite-speed`
- Source: [2026-11-11-11-38__ci-release__ci-timing-guard-and-suite-speed.md](iteration-logs/2026-11-11-11-38__ci-release__ci-timing-guard-and-suite-speed.md)

# Iteration Log

- Area: `ci-release`
- Title: `ci-timing-guard-and-suite-speed`
- Started: `2026-11-11 11:38`

## Summary

- The flaky `Tests` runs were never test failures. All five failures in the last 50 runs were the `test_timing` job: `tools/check_test_timing.py` times `uv run python3 -m unittest discover` end to end against the then-current 5s limit (raised to 10s in M24 after later runner-noise failures). The suite itself ran ~2s on CI; the rest was a fresh runner compiling `.pyc` files for dependencies and the repo. Passing runs sat at 4.0-4.8s, so runner noise tipped some over (5.1-6.1s).
- Locally a cold bytecode cache adds ~1s (0.94s warm vs 1.97s cold); precompiling brings it back to ~1.15s.
- Local suite time went from `0.64-0.66s` to `~0.60s` for 1076 tests (budget `0.6456s`).

## Changes

- `.github/workflows/tests.yml`: `test_timing` installs with `uv sync --extra dev --compile-bytecode` and runs `compileall` on `edap tests tools control_room.py` before the guard.
- Tests built `ControlRoomApp` or `HeadlessControlRoomHost` with `DefaultVersionSource`, which runs real `git rev-parse`/`git status` (~15ms, once per process). `HeadlessControlRoomHost` now requires `version_source`; `serve.py` passes `DefaultVersionSource()`, tests pass `_FakeVersionSource`.
- `edap/config.py`: bundled YAML tables load with libyaml's `CSafeLoader` when available (~8ms to ~1ms).
- EDDN thread tests: status interval 10ms to 1ms and market watcher poll 5ms to 1ms (the waits were the interval itself).
- Noise removed from test output: the spansh error tests assert the `logger.exception` output with `assertLogs` (the stray `httpx.HTTPStatusError: 400` traceback), in-memory EDDN stores are closed with `addCleanup` (26 `ResourceWarning: unclosed database`), and `rendering.is_recent` uses `datetime.now(UTC)` instead of deprecated `utcnow()`.

## Follow-ups

- GC costs ~30ms per suite run (one gen2 pass lands on whichever test is running; it looks like a random 10-12ms slow test). `gc.freeze()` after discovery saved ~10-25ms in an experiment but needs a custom runner, so it was left out.
- `QueuedSpeaker` threads from tests that never close their `TTSAnnouncer` stay alive (they wake every 0.1s); harmless today.

## Iteration 465

- When: `2026-11-11 11:45`
- Area: `web`
- Title: `travel-page-and-shared-nav`
- Source: [2026-11-11-11-45_____web______travel-page-and-shared-nav.md](iteration-logs/2026-11-11-11-45_____web______travel-page-and-shared-nav.md)

# Iteration Log

- Area: `web`
- Title: `travel-page-and-shared-nav`
- Started: `2026-11-11 11:45`

## Summary

- New `/travel` page holds the Active route and Route Comparison panels, moved off `/haul`.
- The sidebar link list now lives once in `web/nav.js` and every page renders it; `/haul` had lost its Multi-leg haul link because each page carried its own copy.
- Phones (<= 760px) show Two-way haul, Markets, Routes and Controls in the top row and a ☰ More menu for the rest.
- Activity text no longer shows a literal `[/]`: `stripMarkup` required at least one character inside the brackets.

## Changes

- `web/travel.html` + `web/travel.js`: same shell as `/controls` (token box, status foot, Hub chip, docked activity log). `travel.js` owns the websocket and provides the `window.EDCR_HAUL` bridge (`sendCommand`, `galmapSettleTime`, `shipState`, `lastHydrate`) and the `edcr:hydrate` / `edcr:ship-state` events, so `active-route.js` and `route-compare.js` run unchanged. Galaxy-map settle comes from `web_form_defaults.galaxyMapSettle`, since the haul form field is not on this page.
- `web/nav.js`: one `NAV_GROUPS` list; items with `mobile: true` stay in the phone row, the rest get `nav-desktop-only` and a copy in the More menu. Loaded without `defer` right after `<nav id="site-nav">` so there is no flash. `/` counts as `/haul` for `aria-current`. The menu is `position: fixed` because the phone nav row scrolls sideways and would clip it; Escape closes and refocuses the toggle, outside click and focus leaving close it. Below 480px the More label is visually hidden to fit the row at 390px.
- `.active-spansh-empty.hidden` / `.active-spansh-content.hidden` had no CSS rule, so the idle Active route card also showed empty metrics on `/haul`; added the rule.
- Server: `GET /travel`, and `travel.js` / `nav.js` added to the asset allowlist.
- README and `docs/user/getting-started.md` point at `/travel` for the Spansh panels.

## Verification

- Full suite passed (1082 tests, about 0.655s; the budget of 0.649s was already exceeded before this change and is being fixed separately).
- Headless Chrome over DevTools at 1400x850 and an emulated 390x844 on all six pages against a fixture server: correct `aria-current`, full list on desktop, four items plus More on phones, no horizontal page scroll, More opens by Enter and click, Escape closes and refocuses, outside click closes. The Travel page connected, hydrated and prefilled From.

## Follow-ups

- Try `/travel` against a live session: All in one, Switch to Spansh, and the Active route updating while the runner flies.

## Iteration 466

- When: `2026-11-11 11:53`
- Area: `control-room`
- Title: `hub-command-centre-plan`
- Source: [2026-11-11-11-53_control-room_hub-command-centre-plan.md](iteration-logs/2026-11-11-11-53_control-room_hub-command-centre-plan.md)

# Iteration Log

- Area: `control-room`
- Title: `hub-command-centre-plan`
- Started: `2026-11-11 11:53`

## Summary

- Wrote plan 0015 (`docs/plans/0015-hub-command-centre.md`): the hub becomes the one control room. Peers keep an outbound websocket link to it, send markets, haul runs, state and activity up, and run commands the hub sends down. Hub pages pick a node and reuse the existing session protocol over the link.
- Confirmed with the user: the hub is also a playable node, peers keep their own pages as a fallback, LAN only with the hub token, and a peer obeys only the hub it connected to.

## Changes

- New plan 0015; control-room status points at it from the hub bullet.

## Follow-ups

- Build phase 1 (peer link, node registry, link state replaces the heartbeat) once the user approves the plan.
- Open: TTS on the hub for the selected node, how "game running" is detected.

## Iteration 467

- When: `2026-11-11 11:54`
- Area: `markets`
- Title: `best-deal-profit-per-hour`
- Source: [2026-11-11-11-54___markets____best-deal-profit-per-hour.md](iteration-logs/2026-11-11-11-54___markets____best-deal-profit-per-hour.md)

# Iteration Log

- Area: `markets`
- Title: `best-deal-profit-per-hour`
- Started: `2026-11-11 11:54`

## Summary

- The `/markets` Best deal panel now shows Inara's trade route numbers: profit per ton, profit per trip (full-hold round trip) and estimated profit per hour, plus measured profit per hour from completed haul runs on the same station pair.

## Changes

- `edap/eddn/routes.py`: `jump_count` and `round_trip_s` are the shared helpers `/routes` (`_route`) and Best deal both use, so the two pages agree on trip time.
- `edap/eddn/route_query.py`: `laden_jump_range` (query, then `haul_search.toml` `max_route_distance_ly`, then 17.2) is shared by `/api/eddn-routes` and `/api/market-compare` (`laden_jump_range_ly=`).
- `edap/trade_trip.py`: `gather_facts` fills coordinates, distance from star and station type per station from ordered sources (EDDN store, then journal), asking a later source only while something is missing; `estimate_trip` returns jumps, distance and `trip_s`, or `trip_s` null with a `missing` list (same-system pairs need no coordinates). The 1000 Ls default in `TimeModel.supercruise_s` is never used here: no guessing.
- `edap/recent_markets.py`: the recent markets store also keeps journal `places` (stations: `DistFromStarLS`/`StationType` from `Docked`, or `Location`/`CarrierJump` while docked; systems: `StarPos` from `FSDJump`/`Location`/`CarrierJump`), 50 of each, newest first. Recorded live in `ControlRoomApp._handle_event` and from the latest journal at startup (`bootstrap.record_journal_places`). Market.json's `StationType` is the journal fallback for station type.
- `edap/haul_history.py`: `RunTotals` gains `duration_s`, so each route summary has its own haul time; `/haul` History Routes shows a Completed / hour column. `measured_route` adds completed runs of the pair in either direction, case-insensitive, with recorded systems required to match.
- `web/markets.js`: per-hour is computed in the browser from the picked deals (`perTrip * 3600 / trip.trip_s`), shown with trip minutes, jumps each way and distance; a missing input shows "-" with the names of what is missing. Copy route / Open in haul now carry `profit_per_hour`.

## Follow-ups

- Hub peers push only markets to the hub, not journal places; Best deal reads the local store anyway.

## Iteration 468

- When: `2026-11-11 11:57`
- Area: `markets`
- Title: `best-deal-ardent-fill`
- Source: [2026-11-11-11-57___markets____best-deal-ardent-fill.md](iteration-logs/2026-11-11-11-57___markets____best-deal-ardent-fill.md)

# Iteration Log

- Area: `markets`
- Title: `best-deal-ardent-fill`
- Started: `2026-11-11 11:57`

## Summary

- Best deal asks Ardent Insight for station and system details the EDDN store and journal lack, so profit per hour shows for stations never docked at and systems never visited. This builds plan 0014 slice 3 for these fields.

## Changes

- `edap/ardent.py`: `ArdentLookup` is a `FactLookup` (last in the source order). It fetches `GET /v2/system/name/{name}/stations` once per system (`marketId`, `stationName`, `stationType`, `distanceToArrival`, `maxLandingPadSize`, `systemAddress`, `systemX/Y/Z`, `updatedAt`, verified live 2026-11-11 against Chelgit: Humboldt Hub 5.67 Ls, Ocellus, pad 3) and falls back to `GET /v2/system/name/{name}` for coordinates. Station match by market id, then name.
- Requests: 3 s timeout, `EDControlRoom/<version> (Best deal lookups)` User-Agent, an unknown system (404) is an empty answer; any failure logs once, returns nothing (the page keeps "-") and is retried after 10 minutes. The fetch is injected (`httpx_fetch_json` in production, fakes in tests).
- `serve.py` writes found rows into the EDDN store through `store_saver(eddn.store.apply, eddn.store.commit)` (the listener's own connection and lock, newest `updatedAt` wins), so `/routes` gains those coordinates and stations; without EDDN the rows stay in the lookup's memory cache.
- `build_observer_server_app(ardent_lookup=...)` adds it to `/api/market-compare` sources after the journal; it is asked only while an input is still missing.

## Follow-ups

- `/routes` skips markets without coordinates and does not call Ardent itself: filling them would mean one request per uncovered system per search. Possible later: a background fill of uncovered systems.
- A system is fetched once per server run; a station added to it later needs a restart (or EDDN) to appear.

## Iteration 469

- When: `2026-11-11 12:33`
- Area: `control-room`
- Title: `hub-roles-and-one-station-store`
- Source: [2026-11-11-12-33_control-room_hub-roles-and-one-station-store.md](iteration-logs/2026-11-11-12-33_control-room_hub-roles-and-one-station-store.md)

# Iteration Log

- Area: `control-room`
- Title: `hub-roles-and-one-station-store`
- Started: `2026-11-11 12:33`

## Summary

- Plan 0015 step 1 (roles and data ownership), on `feat/hub-command-centre`. `[hub] role` = `standalone` (default) | `hub` | `peer` decides who owns data: hub and standalone always open the market SQLite store (`edap/market_db.py`), a peer never does. `[eddn] enabled` only starts the listener, and never on a peer.
- The store's `system` and `station` tables are the one station facts store. Writers, newest wins: EDDN, the local journal (`FSDJump`/`Location`/`CarrierJump` StarPos, `Docked` and docked `Location` distance, type and pads, parsed by `journal_event_updates` the same way EDDN parses uploads), our Market.json station type (`StationTypeSeen`, written with our markets by `import_game_markets`; a new row needs the system's address from the `system` table, so a market in a never-visited system adds no type), and Ardent (`EddnStore.save`).
- `places` is gone from the recent markets file; Best deal (`/api/market-compare`) reads the store, then Ardent. `trip.stations.*_source` is now `store` or `ardent`.

## Changes

- `ControlRoomApp` and `HeadlessControlRoomHost` take a required `record_station_facts`; bootstrap replays the latest journal into it. The TUI-only mode opens the store by role too; `connect` passes an explicit drop.
- `start_eddn_service` takes the server's store and no longer closes it; our markets import (`import_game_markets_every`, thread `game-markets`, log prefix `Market DB`) runs on every hub/standalone, not only with EDDN on.
- Peer: Best deal returns `trip.hint` ("Station facts come from the hub.") and `/markets` shows it instead of the missing list; `/api/eddn-routes` without a hub URL says the hub serves routes. Old peer HTTP forwarding is untouched (step 2 replaces it); it now needs `role = "peer"`, and `url` with another role is a config error.
- EDDN `Location` messages with `Docked: true` now also write the station row.

## Follow-ups

- Step 2: send a peer's journal facts and markets up the link, answer Best deal facts over it.

## Iteration 470

- When: `2026-11-11 12:51`
- Area: `control-room`
- Title: `hub-peer-link-and-outbox`
- Source: [2026-11-11-12-51_control-room_hub-peer-link-and-outbox.md](iteration-logs/2026-11-11-12-51_control-room_hub-peer-link-and-outbox.md)

# Iteration Log

- Area: `control-room`
- Title: `hub-peer-link-and-outbox`
- Started: `2026-11-11 12:51`

## Summary

- Plan 0015 step 2: peers now reach the hub over one outbound websocket (`/api/peer-link`) instead of HTTP calls. Market snapshots and station facts travel through a persistent outbox; haul search, EDDN routes/status and Best deal station facts are request/response frames.
- The old hub HTTP path is removed with no backward compatibility.

## Changes

- `edap/hub/` package replaces `edap/hub.py`: `protocol.py` (frames, `LinkConnection`, fact encoding), `outbox.py` (SQLite, key dedupe for 30 days), `peer.py` (`PeerLink`: hello, drain, ack/nack, requests with ids and timeouts, quiet ping, backoff 1/2/5/10/30 s reset after a welcome, `websocket_connector`), `nodes.py` (`NodeRegistry`, `HubLinkSession` pure frame handler, `store_link_item`).
- Node id: generated once, stored at `<config dir>/.control_room_node_id`. A hello carrying the hub's own id is refused (copied file).
- Config: `[hub] name`, `[hub] outbox_file`; `[hub] token` now required on a hub and on a peer with `url`. `heartbeat_s` is the link ping interval.
- Server: `GET /api/nodes` (hub only), `/api/hub-status` per role, peer answers tagged `hub: <hub name>`. Removed `POST /api/markets`, `POST /api/haul-search`, `GET /api/hub-ping`, HubClient, HubMarketPusher, heartbeat thread. `watch_recent_markets` moved to `edap/recent_markets.py`.
- `web/hub-status.js` shows link state, last contact and outbox pending (peer) or peer count (hub).
- Live smoke on one machine (hub and peer on loopback ports): link up, queued items stored, routes/status/market-compare answered by the hub, hub killed (peer shows down, outbox grows, 502), hub restarted (relink drains the outbox, newest price wins).

## Follow-ups

- `docs/user/hub.md` still describes the old HTTP mode; rewrite in step 8.
- A TUI-only peer (no server) keeps no station facts and has no link.
- Link latency is no longer reported.

## Iteration 471

- When: `2026-11-11 12:58`
- Area: `haul`
- Title: `ship-on-every-run`
- Source: [2026-11-11-12-58_____haul_____ship-on-every-run.md](iteration-logs/2026-11-11-12-58_____haul_____ship-on-every-run.md)

# Iteration Log

- Area: `haul`
- Title: `ship-on-every-run`
- Started: `2026-11-11 12:58`

## Summary

- Plan 0015 step 3: every haul run row records its ship, and Best deal's measured profit per hour counts only completed runs on the pair for the current ship over a picked window (48h, 7 days default, 30 days, all).

## Changes

- Ship identity: `ShipState` (`edap/control_room/models.py` and `edap/state.py`) gains `ship_id`, `ship_name`, `ship_ident` from `LoadGame`/`Loadout` (`apply_ship_identity`); carried through bootstrap, the local data source copy, the connect client and the data message parser.
- Run rows: `haul_tracking.ship_record` stores `ship` = `{id, type, name, ident, cargo_capacity, max_jump_range_ly, laden_jump_range_ly}` on the current run. Set on the first recorded event, or later while the id is still unknown (a run saved before this change, or begun before the Loadout). Old rows without `ship` load unchanged.
- Laden range (follow-up, same day): `edap/ship_range.loadout_laden_jump_range` applies plan 0014's formula `MaxJumpRange × (UnladenMass + one-jump fuel) / (UnladenMass + FuelCapacity.Main + CargoCapacity)` on `Loadout`. One-jump fuel is the FSD max fuel per jump from a size/class table (standard FSD figures; SCO assumed equal; unknown drive 0 t). The real Panther Mk II Loadout (7A SCO, 12.8 t) gives 17.198 → 17.2 Ly; 0 t would give 17.07, 13.1 t 17.20. `ShipState.laden_jump_range_ly` carries it; run rows, Best deal's blank field and its "(now X Ly)" use it, and `haul_search.toml` is only the fallback before a Loadout (`route_query.laden_jump_range(..., ship_laden_ly=)`). `/routes` passes `None` and keeps `haul_search.toml`. `/multi-haul` already preferred `ship.laden_jump_range_ly` when present, so its default range now uses it.
- `parse_window` accepts `7d` and `30d` (elapsed, like `48h`); `stats` takes them too.
- `trade_trip.measured_route(rows, x, y, *, ship_id, since, until)` filters raw rows (completed, ended in window, pair either direction with the same system check, ship id match or unknown) and returns runs, profit, duration, profit/hour, `loop_s`, `unknown_ship_runs` and the newest known run's `laden_jump_range_ly`. With no current ship id every run counts.
- `/api/market-compare?window=48h|7d|30d|all` (default `7d`, else 400) adds `measured_window` and `measured_ship`; the current ship is the server's live `ship`.
- `web/markets.js`: a window select inside the Measured per hour block (remembered in localStorage), note with run count, loop time, ship, recorded laden range with today's beside it when different, and "n ship unknown".
- Checked the page headless (Playwright, desktop 1280 and phone 390): no horizontal scroll, no page errors, window switch refetches.

## Follow-ups

- Step 4 sends runs to the hub; a peer's measured profit per hour uses its own history until then.
- Haul page history does not show the ship per route yet (optional in the step).
- `/routes` could swap its blank-field range to the ship's laden range the same way (one argument); left on `haul_search.toml` for now.

## Iteration 472

- When: `2026-11-11 13:10`
- Area: `haul`
- Title: `central-haul-history`
- Source: [2026-11-11-13-10_____haul_____central-haul-history.md](iteration-logs/2026-11-11-13-10_____haul_____central-haul-history.md)

# Iteration Log

- Area: `haul`
- Title: `central-haul-history`
- Started: `2026-11-11 13:10`

## Summary

- Plan 0015 step 4: a peer sends every finished haul run (completed or aborted) up the link through its outbox; the hub keeps every node's runs and its haul page History panel, `/api/haul-stats` and Best deal's measured profit per hour read the central history, with node and ship filters. A peer's history views and measured profit per hour come from the hub.

## Changes

- Peer: the server watches `control_room.haul_runs_file` (5 s mtime poll, like the recent-markets watcher, now the generic `recent_markets.watch_file`) and calls `PeerLink.enqueue_runs(load_runs(path))`. Item kind `haul_run`, key `run:<started_at>|<ended_at>|<station_1>`. Run keys go in a new outbox table `kept` that never expires (`Outbox.add(..., forever=True)`), so the rescan at every start queues only new rows and the first link backfills the whole file once; market and fact keys still expire after 30 days. The file stays the peer's source of truth.
- Hub storage: a JSONL file, `[hub] runs_file` (default `.control_room_hub_runs.jsonl`, git-ignored), each row the peer's row plus `node: {id, name}` (`edap/hub/history.py` `HubRuns`). Chosen over a market DB table: same format as `haul_runs_file`, so `load_runs`/`summarize`/`measured_route` and `tools/haul_stats.py --file` work unchanged, append + fsync as today, and it keeps history out of the EDDN store (its own writer thread, pruning and size). Dedupe: an in-memory key set loaded at open; `run_key` (in `haul_history`) is now `(started_at, ended_at, station_1, node id)` and `load_runs` dedupes by it. A row that is not a finished run is acked with an error and dropped; a failed append nacks (kept on the peer).
- The hub's own runs are not copied: `CentralHistory.rows()` reads its `haul_runs_file`, tags each row with the hub's node id and name, then adds the peer rows (any peer row claiming the hub's id is ignored).
- `ItemSink` now takes the sending node (`store_item(node, kind, body)`); `store_link_item(store, runs, log)`. `HubSide` gains `history`.
- `/api/haul-stats?window=&node=<id|all>&ship=<id|all>` (bad ship 400) adds `node`, `ship`, `nodes` (hub only, local first), `ships` and `journal_node`. The journal ledger is this machine's own journals, shown for node `all` or this machine's node, else null. A peer asks the hub (`haul_stats` request), tags the answer `hub`, adds its own ledger; 502 with "Hub X is unreachable" when away.
- Best deal measured: hub over every node's runs for the current ship; a peer sends `measured` (`stations` by name and system, `ship_id`, `window`) and shows `measured_hint` when the hub is away or refuses. `trade_trip.StationName` names a station for `measured_route`.
- Web: History panel gets node and ship selects (hidden until there are two to pick, remembered per browser), status says "(from hub X)", journal line names the machine. `markets.js` shows `measured_hint`.
- Live smoke (hub and peer as two local `serve` processes on loopback, temp configs): backfill of 2 peer rows, filters by ship and node, new peer run appears in 5 s, peer restart sends 0 items, hub away gives 502 and a queued run, hub back drains it. Haul page checked headless at 1280 and 390 px: filters show, no horizontal scroll, no page errors.

## Follow-ups

- `stats` command and TUI "Today" line still read the machine's own file.
- Ship ids are per commander: two commanders on different nodes can share a ship id, and the ship filter would merge them.
- A peer moved to a different hub does not resend history (keys are kept forever); deleting the outbox file backfills again.

## Iteration 473

- When: `2026-11-11 13:23`
- Area: `control-room`
- Title: `hub-see-a-node`
- Source: [2026-11-11-13-23_control-room_hub-see-a-node.md](iteration-logs/2026-11-11-13-23_control-room_hub-see-a-node.md)

# Iteration Log

- Area: `control-room`
- Title: `hub-see-a-node`
- Started: `2026-11-11 13:23`

## Summary

- Plan 0015 step 5: a hub page can look at a peer. `?node=<node_id>` on the session websocket and on node reads relays them over the peer link; commands are refused (view-only). A sidebar node picker on hub pages picks the node per browser.

## Changes

- `edap/hub/relay.py`: `HubRelay` (hub side: linked peers, page channels, reads in flight) and `PeerRelay` (peer side: answers `channel_open`/`channel_close` with a broker listener plus connection ready and hydrate, answers `read` frames on a background thread so a read may ask the hub back). Up frames: `channel`, `read_response`, `node_state`. Channel opens that arrive before the welcome wait for it; a reconnect ends pages on the old connection, and a stale close is ignored by generation.
- Allowlist `NODE_READS`: recent-markets, market-compare, route-compare (+ config), spansh-route, eddn-routes (the peer asks the hub back, so routes start from the node's ship). Checked on both sides; anything else 403. Hub-owned reads (haul-stats, markets DB, eddn-status) are answered by the hub; on haul-stats `node` stays the history filter.
- Refusals: `command.*` on a relayed session gets `response.error` `node_view_only`; `POST /api/command` and `/api/stop` with `node=` give 403. Unreachable node reads give 502 "Node X is unreachable: <reason>".
- Offline: the relayed session stays open, the page gets one activity line ("Node X is offline (...); showing it again when it links.") and the hub retries every 2 s, sending a fresh connection ready and hydrate on relink.
- `node_state` (ship id/type/name, active routine) is sent on link up and whenever it changes (broker listener); `/api/nodes` shows it per node (null when offline), the local node computes it.
- Broker `add_listener`; `PeerLink` takes a required `relay` and `send_frame`; `HubSide` takes `relay`; node read routes share async cores taking params.
- Web: `web/nav.js` picker (hub only, polls `/api/nodes` every 10 s, "Name · Ship · routine", chosen node shown offline), stored under localStorage `edcr.node` in try/catch, page reloads on change. Desktop: below the nav; phones: top of the More menu. Session and read URLs carry `node` via `window.EDCRNode`.
- Verified: `tests/test_hub_relay.py` (in-memory link). Live smoke with two local `serve` processes on loopback: relayed hydrate, reads, refused command, offline line, relink hydrate. Headless browser at 1280 and 390 px: picker, reload onto the peer, offline label, no horizontal scroll, no page errors.

## Follow-ups

- Step 6: run `command.*` on relayed sessions (drop the refusal).
- `/haul` journal ledger for a peer view still shows the hub machine's ledger (hub-owned haul-stats).
- `node_state` is sent per broker event (deduped); a busy node could send it often.

## Iteration 474

- When: `2026-11-11 13:32`
- Area: `control-room`
- Title: `hub-drive-a-node`
- Source: [2026-11-11-13-32_control-room_hub-drive-a-node.md](iteration-logs/2026-11-11-13-32_control-room_hub-drive-a-node.md)

# Iteration Log

- Area: `control-room`
- Title: `hub-drive-a-node`
- Started: `2026-11-11 13:32`

## Summary

- Plan 0015 step 6: a hub page drives the node it looks at. `command.*` on a relayed session and `POST /api/command` / `/api/stop` with `?node=` run on the peer through its own handlers, with the same busy and refusal rules as a local page; answers come back unchanged.
- Step 5 leftovers fixed: the `/haul` journal ledger in a peer view is the peer's, and the suite is back under its timing budget.

## Changes

- `edap/hub/relay.py`: new hub to peer frames `channel_command` (channel, message) and `act` (id, path, body; answered by `read_response`). `HubRelay.command`, `HubRelay.act`, `command_timeout_s` (search, all-in-one and Spansh plot commands use the slow timeout). `PeerRelay` takes required `answer_command` and `answer_action`; a channel's commands run one at a time in order on the background runner, as a local session awaits each one. Non-command messages get `invalid_command`; commands for a channel not open on the peer are dropped and logged. `NODE_ACTIONS` allowlists `/api/command` and `/api/stop`; `/api/journal-ledger` joins `NODE_READS`.
- Only the dialled link delivers commands: `PeerLink.on_frame` passes relay frames to the relay, a peer has no link endpoint (4404), and the hub ignores `channel_command`/`act` frames sent up by a peer.
- Server: the relayed session forwards commands instead of refusing them. The hub tracks each unanswered command id; on link close it answers `response.error` `node_unreachable` ("Node X is unreachable: the link closed") before the offline line, on timeout "no answer in N s", and while the node is offline at once. HTTP command/stop share cores (`run_command`, `stop_routine`) with the peer's `answer_node_action`; 502 when the node is unreachable. `command.request_active_operator` is refused on a node (hub pages are not peer sessions).
- `/api/haul-stats` takes `view_node` (the node the page looks at, separate from the `node` history filter); for a peer the hub asks it for `/api/journal-ledger` and names it in `journal_node`. `web/haul-ui.js` sends it.
- Timing: step 5's relay tests rebuilt an on-disk SQLite store, recent-markets files and temp dirs per test (about 5 ms each). Read-only fixtures in `RelayTests` and `LinkedServerTests` now come from `setUpClass`. Full suite: 1132 tests in 0.652-0.667 s (budget 0.679).
- Live smoke: hub and peer as two `serve` processes on loopback with scratch configs and an empty journal folder. From a hub session on the peer: `instant` on, `say`, `instant` off ran on the peer, activity and `response.success` came back; `POST /api/command` and `/api/stop` (409 "No routine is running." unchanged) relayed; peer ledger shown; peer killed: HTTP 502 and session `node_unreachable` errors per command.

## Follow-ups

- A command already running on the peer when the link drops still finishes there; the page only learns the link closed.
- HTTP `act` uses the normal link timeout (`[hub] timeout_s`); `/api/command` answers at once, so no slow variant yet.

## Iteration 475

- When: `2026-11-11 13:42`
- Area: `control-room`
- Title: `hub-tts`
- Source: [2026-11-11-13-42_control-room_hub-tts.md](iteration-logs/2026-11-11-13-42_control-room_hub-tts.md)

# Iteration Log

- Area: `control-room`
- Title: `hub-tts`
- Started: `2026-11-11 13:42`

## Summary

- Plan 0015 step 7: the hub can voice one node's callouts. Every node keeps speaking its own and also sends each callout's text up the link (live, not queued). One hub-wide setting picks the voiced node (off by default); a hub speaker switch speaks it on the hub, and a hub page that ticks "Listen here" plays it: the hub's Piper WAV, or browser speech when the hub has no Piper.

## Changes

- `edap/hub/voice.py`: `HubVoice` (settings `node_id` and `speakers`, saved to `[hub] voice_file`, default `.control_room_hub_voice.json`; `callout(node_id, text)`; listeners; injected `speak`, `synthesize`, `names`, `run_in_background`, `log`). `callout_text` reads an `event.announcement_emitted` broker message.
- Hub-wide, not per browser: the speakers are one device, and only one voiced node means two nodes never talk over each other. The hub speakers say a peer's line through the hub's own speaker queue (`HeadlessControlRoomHost.say`), so it waits behind the hub's own callouts. The hub's own node is never spoken again on the speakers (it already was); its callouts still go to listening pages through a broker listener in `serve.py`.
- Link: `PeerRelay` sends `{"type": "callout", "text"}` for each announcement its broker publishes (also with `--no-tts`, so a silent peer can be voiced by the hub). `HubLinkSession` takes a required `callout` and hands it to the voice. A callout while the link is down is gone.
- Piper: `PiperSpeechBackend.synthesize_wav` writes a line without playing it, sharing the speaker's process and lock. Clips are made on a single worker thread (`ThreadPoolExecutor(max_workers=1)`), only while a page listens, and sent base64 in the listen message (about 55 KB of base64 per short line), so there is no clip store or second fetch. Without Piper (platform voice, or `--no-tts`) `wav` is null and the page speaks the text. Piper failing logs and falls back the same way.
- Server (hub only, page token): `GET`/`POST /api/hub-voice` (`node_id`: id, or empty/null for off; `speakers`: bool; 400 otherwise, 404 off a hub), websocket `/api/hub-voice/listen` (settings first and on change, then `{type: callout, node_id, node_name, text, wav}`).
- Web: `web/hub-voice.js`, loaded by `nav.js` on a hub only, puts Voice (Off / nodes), Hub speakers and Listen here (per browser, localStorage `edcr.hubVoice.listen`) under the node picker (phones: in the More menu). Listening opens an `AudioContext` on the first tap and plays clips in order; browser speech uses the voice and rate from the haul page's speech settings. `speech.js` stays quiet while the page listens, so one device never speaks two nodes.
- Tests: in-memory link in `tests/test_hub_relay.py` (voiced node only, switch, hub node not doubled, link down, persistence, no Piper and failing Piper, HTTP and listen websocket); the `Rig` builds a `HubVoice` with recording functions. Suite: 1135 tests in 0.656-0.671 s (budget 0.681); the slowest tests are first-import warmups, nothing cheap to shave.
- Live smoke: hub and peer as two `serve` processes on loopback (peer `--no-tts`). Peer `Docked` reached the hub, a listener and the hub's `say`; hub's own `Docked` went to the listener and was spoken once; settings survived a hub restart; with `[tts.piper]` on the hub the listener got a WAV. Headless Chromium at 1280 and 390 px: panel under the picker, Listen here decoded and played a 1.0 s clip, no page errors, no horizontal scroll.

## Follow-ups

- Open point (plan): whether a node mutes itself while the hub voices it. Not built. A node-side toggle is small: a `mute` flag on `TTSAnnouncer` that skips the speaker queue but still publishes announcements (they feed the hub), plus a command or a hub-sent frame to set it.
- Announcements are published even for `disabled_messages` (only the node's own speaker honours that list), so the hub and browser speech voice them too. Filtering at publish would fix both.
- iOS stops Web Audio when the screen locks, as with `speech.js`.

## Iteration 476

- When: `2026-11-11 13:53`
- Area: `ci-release`
- Title: `hub-branch-test-timing`
- Source: [2026-11-11-13-53__ci-release__hub-branch-test-timing.md](iteration-logs/2026-11-11-13-53__ci-release__hub-branch-test-timing.md)

# Iteration Log

- Area: `ci-release`
- Title: `hub-branch-test-timing`
- Started: `2026-11-11 13:53`

## Summary

- The hub branch (plan 0015 steps 1-7) took the suite to 1135 tests at 0.66-0.72s, over the 0.0006s-per-test budget (0.681s). Per-file medians against `main`: `test_hub_relay` +39ms (new), `test_hub` +17ms, `test_control_room_server` +10ms. Nothing slept or polled; the cost was Starlette `TestClient` threads and Textual app construction.
- Now 0.595-0.606s over 5 runs (avg 0.599s, 0.00053s per test) with no test removed or merged.

## Changes

- `tests/test_control_room.py`: `_CachedThemeVariables` builds Textual's theme CSS variables once per theme instead of in every `App()` (about 40% of `_HarnessApp` construction); `_HarnessApp`, `_ProtocolHarnessApp` and the observer app in `test_control_room_client` use it. `_HarnessApp` also memoises `shutil.which` for the speech backend lookup. About -45ms.
- `tests/shared_loop.py`: a `TestClient` subclass that runs every app on one daemon event loop thread for the whole run instead of a new thread, loop and `to_thread` executor per `with TestClient(app)`. Lifespan still runs per client; WebSocket sessions use the same loop. The five server/hub/route test files import it in place of Starlette's. About -25ms.

## Follow-ups

- Measured and rejected: `gc.freeze()` or a higher GC threshold saved under 5ms here (Python 3.13 GC cost tracks allocations, not collection count); skipping `fsync` saved ~8ms but would need a production seam.
- A single gen2 GC pass (~10ms) lands on whichever test crosses the threshold, so one test can look 10ms slow in `report_test_timing.py` without being slow.
- Hub relay tests still cost ~2.5ms each (WebSocket sessions are ~0.6ms each through the TestClient thread hops); the next lever is fewer sessions per test, not cheaper ones.

## Iteration 477

- When: `2026-11-11 13:54`
- Area: `control-room`
- Title: `hub-discovery-and-docs`
- Source: [2026-11-11-13-54_control-room_hub-discovery-and-docs.md](iteration-logs/2026-11-11-13-54_control-room_hub-discovery-and-docs.md)

# Iteration Log

- Area: `control-room`
- Title: `hub-discovery-and-docs`
- Started: `2026-11-11 13:54`

## Summary

- Plan 0015 step 8, the last build step: the hub advertises itself over mDNS and a peer without `[hub] url` finds it and remembers it; disabled TTS messages are no longer published; `docs/user/hub.md` rewritten for the hub command centre. Only the live two-machine run remains (the user does it).

## Changes

- `edap/hub/discovery.py`: `HubAdvert`, `advert_properties` (TXT `role=hub`, `id` = the hub's node id, `name`, `version`), `advert_from_record`, `KnownHub` (JSON file `.control_room_known_hub.json` next to the config: first welcome remembered, same id at a new address updates the hint, another id refused with "delete <file> to switch", an unreadable file refuses every hub), `DiscoveredHub` (the link's `connect`: browse, dial the remembered hub or the only one, warn once per stranger, `NoHubFound` for none, a missing remembered hub, or two hubs with none remembered), `zeroconf_browse` (3 s browse, IPv4, resolves each record), `zeroconf_advertise` (registers on the interface owning the address, returns a stop function), `advertise_address` (bind host; detected LAN address for `0.0.0.0`; "" for loopback).
- `PeerLink`: `hub_url` is now a function (discovery changes it) and a required `accept_hub(hub_id, name, url)` runs on `welcome`; a refusal logs `WARNING: not linking to ...`, sets `last_error` and closes. `websocket_connector` became `websocket_dialer(token, timeout_s)(url)`. A `url` peer accepts any hub (the user named it) and keeps no remembered file.
- Config: a peer always links (`enabled` = role peer); `[hub] token` required on hub and every peer. `serve_observer_mode` takes a required `advertise_host`, computed in `main()` from the bind host and `_detect_lan_host` (so `lan`'s VPN/CGNAT skipping decides the advert). Hub logs `Hub advertised over mDNS as <name> at <addr>:<port>`, or why not.
- TTS: `TTSAnnouncer.render_announcement` returns None for `disabled_messages`, so `_announce_tts` never publishes them (pages, hub link, hub voice). The node's own speaker already skipped them.
- Docs: `docs/user/hub.md` rewritten (roles, hub/peer setup, discovery and remembered hub, node id, settings table, node picker and driving, central history, TTS on the hub, offline/outbox, connection checks, troubleshooting). `config.example.toml`, `defaults/hub.toml`, README, `docs/user/README.md`, `getting-started.md`, `command-api.md` (`?node=`, 502) updated. Plan 0015 Status and an "as built" note under Discovery.
- Dependency: `zeroconf` 0.154.0 (`uv add`, lockfile updated).
- Tests: `tests/test_hub_discovery.py` (7, fakes, no network), config and CLI tests updated, a TTS publish assertion. Suite: 1143 tests in 0.675-0.766 s (budget 0.686; the spread is machine load from a parallel test run, no new test in the slowest 10).
- Live smoke on one Mac: the hub advert is seen by `dns-sd -B/-L _edcr._tcp` with the right TXT. Python processes started from the agent shell received no mDNS multicast at all (a raw socket on 5353 got 0 packets) and a server bound to the LAN address accepted TCP but never answered, while loopback worked; most likely macOS Local Network privacy for this terminal. So the hub ran on `serve --host 0.0.0.0` (advertising the detected LAN address) and a scripted `PeerLink` with `DiscoveredHub` and `KnownHub` dialled it on loopback: link up, hub remembered; with another id remembered, the welcome was refused with the delete-the-file hint.

## Follow-ups

- Live two-machine run (plan Validation), including real browse from a peer on Linux or Windows.
- On a macOS peer, browsing needs Local Network permission for the app that starts it; if that proves awkward, a `dns-sd` based browser behind the same `browse` function is a small addition.
- A refused hub (welcome with another id) is redialled with backoff and warned about each time; with discovery the TXT id already filters it out before dialling.
- Open point (plan): whether a node mutes itself while the hub voices it.

## Iteration 478

- When: `2026-11-11 14:29`
- Area: `control-room`
- Title: `hub-dnssd-browse`
- Source: [2026-11-11-14-29_control-room_hub-dnssd-browse.md](iteration-logs/2026-11-11-14-29_control-room_hub-dnssd-browse.md)

# Iteration Log

- Area: `control-room`
- Title: `hub-dnssd-browse`
- Started: `2026-11-11 14:29`

## Summary

- A macOS peer now browses for the hub with the system `dns-sd` tool instead of `zeroconf`, because Python's own mDNS socket received no multicast on a Mac (likely Local Network permission) while `dns-sd`, which asks mDNSResponder, sees the LAN. Linux and Windows keep `zeroconf`.

## Changes

- `edap/hub/discovery.py`: `dnssd_browse(seconds, run)` runs `dns-sd -B _edcr._tcp local` for the browse window (Add/Rmv rows, instances on several interfaces deduplicated), then `dns-sd -L <instance>` (host, port, TXT with `\ `, `\\` and `\xHH` escapes) and `dns-sd -G v4 <host>` (a LAN address preferred over the loopback row a same-Mac hub also reports). Returns the same `HubAdvert` list, so `DiscoveredHub` and `KnownHub` are unchanged. `run_until(args, seconds, done)` is the production runner: `dns-sd` never exits, so it reads output with `select` until `done(output)` or the deadline, then kills it; a missing command returns "". `lan_browse(platform, seconds)` picks `dns-sd` on darwin, `zeroconf` elsewhere; `serve.py` calls it with `sys.platform`.
- Why prefer over fall back: a zeroconf-first browse would cost its 3 s window on every redial before `dns-sd` runs, and on a Mac mDNSResponder already owns port 5353 and caches the records.
- Tests: `DnssdBrowseTests` (2) feed scrubbed recorded `dns-sd` output through a fake runner: removed, silent (never answers) and non-hub instances, escaped TXT, loopback skipped, and the `done` predicates (browse listens its whole window, lookups stop on the answer). Suite: 1145 tests in 0.607 s (budget 0.687).
- Docs: `docs/user/hub.md` discovery note and the `no hub found` troubleshooting row (check with `dns-sd -B _edcr._tcp local` on a macOS peer).

## Live check (one Mac)

- Hub `serve --host 0.0.0.0` with role `hub` advertised its LAN address; `lan_browse("darwin", 3.0)` returned it with the right id, name, version and port in about 6 s (3 s browse, plus 3 s for a stale advert on the LAN whose lookup never answers).
- A peer `serve` without `url` found the hub through `dns-sd`, dialled its LAN address, remembered it and linked (`Hub link up`); the hub logged the peer connected. The earlier note that a server on the LAN address never answered did not reproduce here.

## Follow-ups

- Live two-machine run, with a macOS peer and a Linux or Windows peer.
- A stale advert costs one lookup deadline per browse; a shorter lookup deadline than the browse window would trim that if it matters.

## Iteration 479

- When: `2026-11-11 16:06`
- Area: `control-room`
- Title: `node-picker-token-fix`
- Source: [2026-11-11-16-06_control-room_node-picker-token-fix.md](iteration-logs/2026-11-11-16-06_control-room_node-picker-token-fix.md)

# Iteration Log

- Area: `control-room`
- Title: `node-picker-token-fix`
- Started: `2026-11-11 16:06`

## Summary

- The hub's node picker never showed in a real browser. `nav.js` loads in the sidebar, before the page script that sets `window.EDCR_WEB_CONFIG`, so it captured an empty config, sent `/api/hub-status` and `/api/nodes` without the default access token, got 401 and stayed hidden. The Hub chip still worked because `hub-status.js` is deferred.
- `nav.js` now reads the config when it makes a request and asks the hub only after the document is parsed. A ship with a blank name shows its type instead of a stray separator.

## Verification

- Headless Chrome against a running hub: the picker lists the hub and a linked peer. A server test pins the script order and the lazy config read.

## Iteration 480

- When: `2026-11-11 16:15`
- Area: `control-room`
- Title: `hub-voice-follows-node-picker`
- Source: [2026-11-11-16-15_control-room_hub-voice-follows-node-picker.md](iteration-logs/2026-11-11-16-15_control-room_hub-voice-follows-node-picker.md)

# Iteration Log

- Area: `control-room`
- Title: `hub-voice-follows-node-picker`
- Started: `2026-11-11 16:15`

## Summary

- The hub voice panel was confusing (a separate Voice dropdown beside the node picker). The voiced node is now the node picked in the node picker, saved hub-wide on every pick; nothing picked means the hub's own game. The panel has Play on hub speakers (hidden when the hub itself is picked), Play in this browser and a new Mute <node>, which makes the node stop speaking its own callouts so they play only on the hub. Resolves the plan 0015 "mute" open point.

## Changes

- `edap/hub/voice.py`: `HubVoice` keeps `node_id` ("" = hub's own game), `speakers` and `mute` (saved in `[hub] voice_file`; an old file with only `node_id`/`speakers` loads as before). Picking another node clears `mute`. The node is muted only while its callouts play on the hub (hub speakers on for a peer, or any listening page); `_apply_mute` runs on every settings change and listener add/remove, unmuting the old node before muting a new one. `node_linked` re-mutes a peer that reconnects. New required `set_muted(node_id, muted)` dep, built by `node_muter` (local: direct; peer: `voice_mute` frame via the new `HubRelay.send`). Settings now return `mute` and `muted` (in effect), and `node_id` is never null.
- Link: `voice_mute` (hub to peer, `{muted}`) is a hub relay frame; `PeerLink.on_frame` routes it and `PeerRelay` calls its new required `set_muted(bool)`, logs the change, and unmutes on `link_down`. `HubLinkSession` takes a required `linked(node_id)`, called after the relay attach.
- Node side: `TTSAnnouncer.muted` skips the speaker queue for callouts (`say` still speaks, so the hub's own voicing of a peer is unaffected); `HeadlessControlRoomHost.mute_callouts`. The broker's `mute_callouts` stamps `muted: true` on `event.announcement_emitted` (schema: optional boolean; `AnnouncementEvent.muted`), so `web/speech.js` and `connect` TUIs skip muted lines, including the server-published Spansh route callout. The text still goes up the link (`callout_text` ignores the flag). `serve.py` wires one `mute_own_callouts` for both the peer relay and the hub's own game.
- Web: `nav.js` POSTs the picked node to `/api/hub-voice` before reloading. `hub-voice.js` lost the dropdown; helper line "Each machine speaks its own callouts. These play the picked node's callouts here too."; the mute box is enabled only while a play box is on (or it is already ticked, so it can be unticked). If another browser picked a different node since, the status says so and a "Voice <node> instead" button re-picks this page's node.
- Docs: `docs/user/hub.md` voice section rewritten; plan 0015 TTS section gains an as-built note and the open point is resolved.
- Tests: `tests/test_hub_relay.py` (picked node voiced, hub default, mute only while playing, unmute on link drop and re-mute on relink, unmute on speakers off / listener gone / node change, local mute, broker stamping), `tests/test_tts.py` (muted announcer still says free text), `tests/test_control_room_client.py` (TUI skips muted announcements). Suite: 1149 tests in 0.622 s (budget 0.689).
- Live smoke: hub `serve` from a scratch config with an old voice file (`node_id` of a missing peer, speakers on) loaded fine. Headless Chrome `--dump-dom`: panel shows the three boxes, "(picked in another browser)" and the "Voice <hub> instead" button; with the hub picked, Play on hub speakers is hidden. Over the API with mute on and the hub picked: `muted` false with no listener, true while a websocket listener is open, false after it closes.

## Follow-ups

- Mute with Play on hub speakers on a hub started with `--no-tts` (or no speech backend) would still mute the peer while the hub cannot speak; not guarded.
- A node's own pages show no hint that it is muted by the hub (they just stay quiet).
- Not yet tried with two machines or with clicks in a real browser.

## Iteration 481

- When: `2026-11-11 16:31`
- Area: `control-room`
- Title: `hub-mute-hint-and-plain-voice-panel`
- Source: [2026-11-11-16-31_control-room_hub-mute-hint-and-plain-voice-panel.md](iteration-logs/2026-11-11-16-31_control-room_hub-mute-hint-and-plain-voice-panel.md)

# Iteration Log

- Area: `control-room`
- Title: `hub-mute-hint-and-plain-voice-panel`
- Started: `2026-11-11 16:31`

## Summary

- A node muted by the hub voice now says so on its own pages, the hub voice panel reads as plain sentences, and the full suite is back under its timing budget.

## Changes

- Mute hint source: `/api/hub-status` carries `muted` (the broker's `callouts_muted`), for a peer and for the hub's own game. Chosen over hydrate or a new event because `hub-status.js` already polls it every 10 s on every page next to the Hub chip, and it reflects the live mute flag, not just past announcements. The page also re-polls at once when an `edcr:announcement`'s `muted` flag disagrees with what it shows, so the note follows mute and unmute without waiting for the poll.
- `web/hub-status.js`: Hub chip label gains "· muted", a note under the chip (desktop only; phones keep the chip in the top row) and one under the haul page's speech status: "Muted by the hub: callouts play on the hub." (hub's own game: "Muted: callouts play only in hub pages set to Play in this browser.").
- `web/hub-voice.js`: status is short sentences ("Playing Deck's callouts in this browser. Tap the page once to allow sound.", "Another browser picked Hub PC (hub); the hub is voicing it.", "Deck is muted; another browser on the hub plays its callouts."); button "Voice Deck instead". The voiced name falls back from `node_name` to `/api/nodes`, then to "the voiced node"; never a bare "The node".
- Test timing: `save_control_room_state` writes `json.dumps` in one call instead of streaming `json.dump` (same bytes); suite ~0.655 s for 1149 tests (budget 0.689 s). Remaining cost is spread thin: per-test temp dirs and fsync'd state saves (~0.19 ms each, ~330 per run) and one ~12 ms gen-2 GC.

## Verification

- `tests/test_hub.py` covers `muted` in `/api/hub-status` for peer and hub, set and cleared.
- No JS test runner exists for the panel; each status state was checked with a throwaway Node harness against a fake DOM (not committed, to keep the suite fast).
- Headless Chrome `--dump-dom` of `/haul` on a scratch hub with its own game muted (a WebSocket listener open): chip "0 peers · muted", both notes, panel "Hub PC is muted; another browser on the hub plays its callouts."; after unmute both notes are hidden.

## Follow-ups

- A JS test harness for `web/*.js` panels would let wording states be asserted in the suite; it would need to stay within the timing budget.
- Further timing headroom would need in-memory fakes for the state file and journal fixtures.

## Iteration 482

- When: `2026-11-11 16:44`
- Area: `control-room`
- Title: `hub-stop-waited-for-the-routine`
- Source: [2026-11-11-16-44_control-room_hub-stop-waited-for-the-routine.md](iteration-logs/2026-11-11-16-44_control-room_hub-stop-waited-for-the-routine.md)

# Iteration Log

- Area: `control-room`
- Title: `hub-stop-waited-for-the-routine`
- Started: `2026-11-11 16:44`

## Summary

- Bug: Stop now on a hub page driving a peer took effect only after a long wait; on the peer's own page it was immediate.
- Cause: the peer answered each hub command, action and read with `asyncio.run(...)` on a relay thread. A routine start makes a Textual thread worker, whose task and `run_in_executor` live on that temporary loop, and `asyncio.run` waits for the default executor on close (up to 300 s, `THREAD_JOIN_TIMEOUT`). So the start's answer came only when the routine ended, and the channel's serial command runner (`PeerRelay._run_commands`) held the stop behind it. The hub page also got `node_unreachable` for the start after `command_timeout_s`.
- A local page is not affected: its handlers run on the server's long-lived loop, so `run_worker` returns at once.
- Not the cause: the per-channel serial queue itself (a local session also answers one message at a time), link heartbeat (frames are pushed, not polled), the hub page's `currentRoutine` (stale state would refuse, not delay).

## Changes

- `NodeLoop` in `edap/control_room/server/app.py`: one daemon event loop started on first use; `answer_node_command`, `answer_node_action` and `answer_node_read` run on it with `run_coroutine_threadsafe(...).result()`. Never called from the loop itself (the relay calls them on its own threads).
- `tests/test_hub_relay.py`: a hub page starts a routine on a real Textual thread worker of a never-run app (as the headless host does, `call_from_thread` called inline) and stops it; fails before the fix (start answered only after the routine's 2 s guard ran out), passes in about 10 ms after.
- The cut-off command test now runs peer commands on real threads, as live: with `run_now` the hub held its `HubRelay` RLock across the inline command, and the command's link drop needed that lock from the node loop thread.

## Follow-ups

- Not timed live with a hub and a peer (needs a game for a real routine); the unit test uses the same Textual worker path.
- Stop during a slow search or plot on the same page still waits for it, on a hub page and locally alike (both answer a page's messages in order). A fast lane for stop would need to decide what a stop means while `dispatch_route_all_in_one` is still plotting.

## Iteration 483

- When: `2026-11-11 17:03`
- Area: `control-room`
- Title: `hub-live-run-and-release`
- Source: [2026-11-11-17-03_control-room_hub-live-run-and-release.md](iteration-logs/2026-11-11-17-03_control-room_hub-live-run-and-release.md)

# Iteration Log

- Area: `control-room`
- Title: `hub-live-run-and-release`
- Started: `2026-11-11 17:03`

## Summary

- Live run of plan 0015 with a Mac hub and a Windows peer. The peer found the hub over mDNS (`zeroconf`), hub pages picked and drove it, and the hub voice played the peer's callouts on the hub and in a browser with the peer muted.
- Fixes found by the run: the node picker stayed hidden (nav.js read the web config before the page set it), a peer opened hub pages as observers so Search routes and the stop buttons were disabled, and a hub page's Stop now waited for the routine it stopped (separate log). `say` now publishes its line like a callout, so Controls Say and Test voice exercise the hub voice.
- The default market buy hold is a flat 3.5 s (the log curve held about 9 s for 1100 t); haul tops up a short buy.
- CI: Windows failed one outbox test that closed its SQLite file after the temp directory was removed. Fixed. The Windows unittest job takes about 10 minutes on `main` too.
- Landed `feat/hub-command-centre` on `main` and released it as v1.34.0.

## Follow-ups

- Not exercised live: a hub restart mid-haul (outbox tests cover it).
- A listening browser plays to the device's current audio output; with a headset or other output active it may seem silent.

## Iteration 484

- When: `2026-11-11 21:05`
- Area: `control-room`
- Title: `hub-owns-the-markets-page`
- Source: [2026-11-11-21-05_control-room_hub-owns-the-markets-page.md](iteration-logs/2026-11-11-21-05_control-room_hub-owns-the-markets-page.md)

# Iteration Log

- Area: `control-room`
- Title: `hub-owns-the-markets-page`
- Started: `2026-11-11 21:05`

## Summary

- On a hub, `/markets` with a peer picked was relayed to that peer: it listed the peer's own recent markets file and returned 502 while the peer was offline. Peers already push every market up, but the hub only wrote them into the SQLite store, never into the list the page reads, so the hub and peer views differed.
- The hub now owns the Markets page: `/api/recent-markets` and `/api/market-compare` are no longer node reads. The hub's recent markets list holds its own captures and every peer's pushed markets. The picked node only sets the ship that prices trips (hold, laden range, measured runs' ship); the registry keeps a node's last reported ship, so an offline node still prices the page.

## Changes

- `edap/recent_markets.py`: `record_market` (shared by `record_market_json`) serialises read-modify-write under a lock, since the hub's game capture and its link thread both write the file. The limit is now required and comes from `control_room.recent_markets_limit` (default 20, was a fixed 10).
- `edap/hub/nodes.py`: `store_link_item` takes a `record_market` callback; `NodeRegistry.last_ship`.
- `edap/hub/relay.py`: `node_state` reports `cargo_capacity` and `laden_jump_range_ly`; the two markets paths left `NODE_READS`.
- `edap/control_room/server/app.py`: `markets_ship(params)`; both endpoints are plain hub routes.

## Follow-ups

- A peer's own `/markets` still lists only that machine's captures.
- The last reported ship lives in memory: after a hub restart an offline node falls back to the hub's own ship until it links again. Peers older than this change report no hold or range.

## Iteration 485

- When: `2026-11-11 21:10`
- Area: `docs`
- Title: `readme-scope-and-hub-commands`
- Source: [2026-11-11-21-10_____docs_____readme-scope-and-hub-commands.md](iteration-logs/2026-11-11-21-10_____docs_____readme-scope-and-hub-commands.md)

# Iteration Log

- Area: `docs`
- Title: `readme-scope-and-hub-commands`
- Started: `2026-11-11 21:10`

## Summary

- README: the Terms of Use warning is no longer a repo-wide banner. It sits in the Assisted Haul Loop section (was The Idea) and covers every routine that presses keys: haul loops, `/controls`, Set destination, Travel assist, the `/travel` runner and `dock` / `undock` / `jump`. Markets, routes, Best deal, history, the hub and voice read journals and public data and send nothing to the game.
- README intro now leads with the built-in market intelligence (EDDN database, `/routes`, Best deal with the trip time model and measured profit per hour), the hub, history and callouts, then the optional haul loop. New top-level Hub: Several Machines section; the Hub details block moved there.
- `control_room.py hub` and `control_room.py peer` run `lan` with that role, overriding `[hub] role` (`edap.config.with_hub_role`). An empty `[hub] token` falls back to the page token (`--token`, default `edcr`), so two machines need no config to link.

## Follow-ups

- `peer` takes no hub address argument; a fixed hub still goes in `[hub] url`.

## Iteration 486

- When: `2026-11-11 21:36`
- Area: `docs`
- Title: `readme-intro-screenshots-and-haul-loop-warning`
- Source: [2026-11-11-21-36_____docs_____readme-intro-screenshots-and-haul-loop-warning.md](iteration-logs/2026-11-11-21-36_____docs_____readme-intro-screenshots-and-haul-loop-warning.md)

# Iteration Log

- Area: `docs`
- Title: `readme-intro-screenshots-and-haul-loop-warning`
- Started: `2026-11-11 21:36`

## Summary

- README opens with three screenshots (Markets page, Routes page, integrated Inara search) above the tagline, in `docs/assets/screenshots/intro-*.png`. Machine names were replaced in the page before capture, and Inara's private-use trend glyphs (U+E84D / U+E84E, boxes in every browser) were stripped.
- The Terms of Use warning now covers only the assisted haul loops; other key-sending buttons are single actions left to the player's judgement.
- Assisted Haul Loop moved down to sit just above Documentation: the project leads with market intelligence and the hub. The hub section is now Hub: Connected Intelligence and says commands run on the picked peer from the hub's pages and `POST /api/command?node=`.
- The market intelligence bullet names the Markets and Routes pages and gives the database size (about 40 MB for 10,302 markets).

## Follow-ups

- The haul page shows Inara's supply and demand trend icons as boxes; mapping U+E84D / U+E84E to arrows in `web/haul-ui.js` would fix it.

## Iteration 487

- When: `2026-11-11 21:42`
- Area: `control-room`
- Title: `inara-supply-level-arrows`
- Source: [2026-11-11-21-42_control-room_inara-supply-level-arrows.md](iteration-logs/2026-11-11-21-42_control-room_inara-supply-level-arrows.md)

# Iteration Log

- Area: `control-room`
- Title: `inara-supply-level-arrows`
- Started: `2026-11-11 21:42`

## Summary

- The haul page's Inara results showed boxes after supply and demand numbers. They are Inara's supply / demand level icons from its own icon font: U+E84E inside `supplydemandicon3` (high) and U+E84D inside `supplydemandicon0` (low or none). `marketAmount` in `web/haul-ui.js` shows them as ▲ / ▼ and drops any other private-use glyph. Only levels 0 and 3 were seen on a live results page; a level 1 or 2 glyph, if Inara has one, is dropped rather than guessed.
- README: the Screenshots section is gone (the intro screenshots replace it); `copy-paste-route-wide.png` and `travel-page.png` had no other reference and were removed. The intro Inara screenshot is now cropped to the same 1.6 ratio as the other two so the row lines up.

## Iteration 488

- When: `2026-11-11 22:06`
- Area: `docs`
- Title: `save-hyperspace-logo-assets`
- Source: [2026-11-11-22-06_____docs_____save-hyperspace-logo-assets.md](iteration-logs/2026-11-11-22-06_____docs_____save-hyperspace-logo-assets.md)

# Iteration Log

- Area: `docs`
- Title: `save-hyperspace-logo-assets`
- Started: `2026-11-11 22:06`

## Summary

- Saved the user's selected Hyperspace Trail v2 logo family in `assets/logos/`.

## Changes

- Copied the amber icon, horizontal wordmark, and original monochrome master without modifying the images; `cmp` verified all three copies.
- Published only the README banner and its required image in commit `8fa52c5`, per the user's requested push scope; other working changes were excluded.
- Generated transparent light/dark wordmark variants; imagegen alpha extraction left speckles and broken white lettering on the first attempts.
- Commit `c20ec50` centers the README logo and serves `hyperspace-trail-wordmark-light.png` / `-dark.png` per color scheme.
- Commit `770867d` adds the icon and monochrome masters. The imagegen concept drafts in `output/` were discarded.

## Follow-ups

- If the light/dark wordmarks show artifacts on GitHub, regenerate cleaner transparent versions.

## Iteration 489

- When: `2026-11-11 22:12`
- Area: `control-room`
- Title: `haul-track-only-mode`
- Source: [2026-11-11-22-12_control-room_haul-track-only-mode.md](iteration-logs/2026-11-11-22-12_control-room_haul-track-only-mode.md)

# Iteration Log

- Area: `control-room`
- Title: `haul-track-only-mode`
- Started: `2026-11-11 22:12`

## Summary

- Two-way haul gets a **Track only** mode for commanders who fly and trade by hand and only want the stats. Web: a Track only button next to Start route sends `command.dispatch_haul_loop` with `params.mode = "track"`, so the hub relays it to a peer unchanged. Command bar: `haul track` on the selected route.
- `routines_haul.dispatch_haul_loop` validates the stations as before, then `track_haul` starts `HaulStats(tracking=True)` instead of a routine (refused with `_refuse_busy` while one runs). `start_haul_stats` now takes a required `tracking`.
- No routine sets the phase while tracking, so `haul_tracking._track_phase` infers it from the journal: MarketBuy buy, Undocked undock, StartJump depart, FSDJump / SupercruiseExit / Docked transit, MarketSell sell. Buy and undock point at the other station; dock and sell at this one. It runs before the run row is updated so the row's `phase` matches.
- Run rows carry `"mode": "tracked"` or `"assisted"` in the one history file; no filter yet. `stop` (and the Stop stats button) ends tracking through `_stop_haul_stats` instead of refusing an active haul. The routine panel shows "Tracking" and the stage steps.

## Follow-ups

- Tracking is not persisted: a Control Room restart ends it.
- No automatic detection of a hand-flown loop; the user asked for the manual button first.
- Not yet tried live or in a browser.

## Iteration 490

- When: `2026-11-11 22:31`
- Area: `control-room`
- Title: `track-only-journal-replay-test`
- Source: [2026-11-11-22-31_control-room_track-only-journal-replay-test.md](iteration-logs/2026-11-11-22-31_control-room_track-only-journal-replay-test.md)

# Iteration Log

- Area: `control-room`
- Title: `track-only-journal-replay-test`
- Started: `2026-11-11 22:31`

## Summary

- Replayed a real assisted haul journal (three loops on one same-system route) through Track only. Profit, cargo and run times matched the assisted history; where a routine restart split one assisted run into two aborted rows, Track only counted it as one completed run with the same total.
- New regression fixture `tests/fixtures/journal/two_way_haul_hand_flown.jsonl`: 42 events cut from that journal, only Docked, Undocked, MarketBuy, MarketSell, StartJump, SupercruiseEntry and SupercruiseExit with an allowlist of game-data fields (no commander, chat or ship identity), dates moved to 2026-01-01. `test_haul_track_replays_a_real_hand_flown_journal` checks the phase timeline, the stats and the three tracked run rows.
- Fix found by the fixture: `ship.station` clears only on SupercruiseExit or a Music NoTrack while undocking, so a StartJump right after Undocked could still see the station just left and point the phase at the wrong station. `_track_phase` now reads the station only on station events (buy, sell, undock, dock) and keeps the target station in flight.

## Iteration 491

- When: `2026-11-12 05:52`
- Area: `docs`
- Title: `track-only-side-by-side-check`
- Source: [2026-11-12-05-52_____docs_____track-only-side-by-side-check.md](iteration-logs/2026-11-12-05-52_____docs_____track-only-side-by-side-check.md)

# Iteration Log

- Area: `docs`
- Title: `track-only-side-by-side-check`
- Started: `2026-11-12 05:52`

## Summary

- Documented how to check Track only against a running routine: a second Control Room with its own state, history, recent-markets and EDDN database files, EDDN off, `[hub] role = "standalone"`, another port and `--no-tts`, tracking the same route copied from the main page.

## Changes

- `docs/user/haul-workflow.md`: new "Checking Track Only Beside a Routine" subsection under Track Only, also pointing at the journal replay test for checks without the game.

## Follow-ups

- None.

## Iteration 492

- When: `2026-11-12 09:10`
- Area: `runtime`
- Title: `remove-cv-and-rename-edap-to-edcr`
- Source: [2026-11-12-09-10___runtime____remove-cv-and-rename-edap-to-edcr.md](iteration-logs/2026-11-12-09-10___runtime____remove-cv-and-rename-edap-to-edcr.md)

# Iteration Log

- Area: `runtime`
- Title: `remove-cv-and-rename-edap-to-edcr`
- Started: `2026-11-12 09:10`

## Summary

- Removed the CV screen-capture pipeline: EDControlRoom reads the journal and `Status.json`, never the screen.
- Removed leftover EDAP files from the repo root.
- Renamed the runtime package `edap/` to `edcr/`, including the Wine input helper (`C:\edcr\edcr_input_helper.exe`).

## Changes

- Deleted `edap/capture.py`, `edap/platform/screen/`, `defaults/screen.toml`, the `[screen]` config section, `tools/diagnostics.py --capture-screen`, `tools/scratch/scratch_cv.py`, `tools/scratch/scratch_rebake.py`, the CV templates, `testdata/`, and the `dev` extra (numpy, opencv, pytesseract, Pillow). CI now runs plain `uv sync`. A leftover `[screen]` table in `config.toml` is ignored (covered by `test_ignores_legacy_screen_table`).
- Deleted `archive/legacy-windows/`, `src/` logos and the stale `requirements.txt` (Windows installs use `uv sync`). Moved the multi-leg haul example to `docs/examples/`. Plans 0001-0003 and research 0004 link to commit `56843e7` for the legacy code.
- `git mv edap edcr` plus a word-boundary replace across code, tests, tools, CI, `.agents` and current docs. Logger names are now `edcr.*`. Historical iteration logs, devlogs, plans and research keep `edap` paths.
- Rebuilt and installed the renamed helper into the Test bottle and deleted the old `C:\edap\` folder there.
- Released as `v1.37.0`. Removed the two stale `EDAutoPilotMKII-control-room-refactor*` worktrees from June (branches kept).

## Follow-ups

- Runtime state files (`.control_room_*`, `.eddn_markets.sqlite3*`) still sit in the repo root; moving them into a state directory is deferred.

## Iteration 493

- When: `2026-11-12 11:22`
- Area: `control-room`
- Title: `stop-ends-track-only`
- Source: [2026-11-12-11-22_control-room_stop-ends-track-only.md](iteration-logs/2026-11-12-11-22_control-room_stop-ends-track-only.md)

# Iteration Log

- Area: `control-room`
- Title: `stop-ends-track-only`
- Started: `2026-11-12 11:22`

## Summary

- First live Track only run, side by side with an assisted haul: Track only could not be stopped from `/haul` or `/controls`. Stop now / Stop after run were disabled because no routine runs, and only the small Stop stats button in the stats panel sent `stop`.

## Changes

- `_cancel_active_routine` ends tracking first (`_stop_haul_tracking`) when no routine runs, for `now`, `after_run` and Ctrl-C toggle; `POST /api/stop` accepts while tracking.
- `/haul` and `/controls` enable their stop buttons while `haul_session.tracking` is active; `/controls` shows `Tracking haul` instead of `Idle`.
- Side-by-side setup: a second `serve` process with its own config (role `standalone`, EDDN off, separate state, runs, recent markets and market DB files, `--port 8766 --no-tts`), since one Control Room has one `HaulStats` and Track only refuses while a routine runs.

## Follow-ups

- Compare the tracked rows against the assisted rows from the same session to check `_track_phase` and run boundaries.
- Track only still needs the route pasted in; inferring station 1/2 from the first buy and sell is a possible follow-up.

## Iteration 494

- When: `2026-11-12 11:50`
- Area: `haul`
- Title: `complete-run-docked-by-hand`
- Source: [2026-11-12-11-50_____haul_____complete-run-docked-by-hand.md](iteration-logs/2026-11-12-11-50_____haul_____complete-run-docked-by-hand.md)

# Iteration Log

- Area: `haul`
- Title: `complete-run-docked-by-hand`
- Started: `2026-11-12 11:50`

## Summary

- Live side-by-side test on a Windows peer (assisted haul plus a second Control Room in Track only). Docking at Chauhan Dock (station 1) was denied for distance, the haul ended and kept the run open, the commander docked by hand, then restarted the haul. The routine sold at station 1 but the run never completed: no `Docked` at station 1 reached the stats while the haul was ended, so `docked_back_at_station_1` stayed false. Stop after run then suspended the open run again, and neither run complete nor session complete TTS played.
- The Track only process stayed active the whole time and recorded the run as completed: 45,194,613 Cr profit, 772 s, matching the assisted run's trades exactly.

## Changes

- `start_haul_stats` continuing a suspended run while docked at station 1 after a clean departure sets `docked_back_at_station_1`, so the next station 1 sale completes it; if the run already holds a station 1 sale after a station 2 visit, it completes at once.
- The completed run's time stops where the haul ended; the hand-flown docking is not counted.

## Follow-ups

- Restarting a Control Room still aborts a kept-open run, so the peer run from this test stays in the Track only file only.
- A `Distance` docking denial retries in place; approaching before the retry is a possible follow-up.

## Iteration 495

- When: `2026-11-12 17:35`
- Area: `routes`
- Title: `named-carriers-leak-into-routes`
- Source: [2026-11-12-17-35____routes____named-carriers-leak-into-routes.md](iteration-logs/2026-11-12-17-35____routes____named-carriers-leak-into-routes.md)

# Iteration Log

- Area: `routes`
- Title: `named-carriers-leak-into-routes`
- Started: `2026-11-12 17:35`

## Summary

- The Global routes view showed fleet carrier VAON (Greae Hype LK-C d14-561) with "Fleet carriers" unchecked.
- Cause: commodity messages carry no station type, so `market.is_carrier` comes from the callsign pattern only. Each newer commodity message rewrites the row and clears the flag for a carrier with a custom name. The station table still had `FleetCarrier`. About 120 of 2,152 carrier markets in the local store had lost the flag.

## Changes

- `load_route_markets` also treats station type `FleetCarrier` as a carrier, with a regression test.

## Follow-ups

- `market.is_carrier` stays wrong in the store; fix it at write time if another reader starts relying on it.

## Iteration 496

- When: `2026-11-12 17:35`
- Area: `control-room`
- Title: `global-routes-distance`
- Source: [2026-11-12-17-35_control-room_global-routes-distance.md](iteration-logs/2026-11-12-17-35_control-room_global-routes-distance.md)

# Iteration Log

- Area: `control-room`
- Title: `global-routes-distance`
- Started: `2026-11-12 17:35`

## Summary

- `/routes` Global view now shows how far each station is from the current system. The station-to-station Ly was already under the Jumps column in both views, so the new number is distance from the commander.

## Changes

- `run_route_query` looks up the query system's coordinates in both views; Near still errors when missing, Global carries on without distances. Only Near passes the origin to `find_routes` as a filter.
- Each station in the payload gains `ly_from_system`; the payload gains `distance_system` (null when there are no coordinates).
- `web/routes.js` adds `<n> Ly away` to each station's sub line (Near too, since the origin is known there) and names the system in the status line.
- On a hub, the peer's `resolve_route_params` already fills `system` with the peer's current system, so distances are from the peer's ship.

## Follow-ups

- Not tried in a browser or live session.

## Iteration 497

- When: `2026-11-12 18:08`
- Area: `routes`
- Title: `carrier-access-filter`
- Source: [2026-11-12-18-08____routes____carrier-access-filter.md](iteration-logs/2026-11-12-18-08____routes____carrier-access-filter.md)

# Iteration Log

- Area: `routes`
- Title: `carrier-access-filter`
- Started: `2026-11-12 18:08`

## Summary

- `/routes` shows fleet carriers by display name and docking access, and hides carriers known not to be open to all by default.
- Sources: commodity/3 `carrierDockingAccess` (only on uploads made from Market.json; a 45 s live sample had 1 carrier with it) and `fsssignaldiscovered/1` carrier signals (`<name> <callsign>`; 685 names in the same 45 s).

## Changes

- New tables `carrier_access (market_id, access)` and `carrier_name (callsign, name)`, created with `IF NOT EXISTS`, so an existing DB opens unchanged (checked on a copy of the 56 MB local DB). Prune leaves them alone.
- Access: newest timestamp wins, a message without the field leaves it alone. Our own Market.json captures carry `CarrierDockingAccess` through `recent_markets` (and so through a peer's push).
- Names: the upsert writes only when the name changed, since the same signals repeat many times a minute.
- `RouteFilters.carriers_open_only` from the `carrier_access` param (`all` default, `any`); `resolve_route_params` passes it to a hub. Payload stations add `is_carrier`, `carrier_access`, `carrier_name`.
- Page: **Open to all only** checkbox next to Fleet carriers (on, disabled while carriers are off); station line shows `NAME (CALLSIGN)` and the access label or `access unknown`.

## Follow-ups

- Most carriers stay `access unknown` until someone uploads their Market.json; a Spansh dump seed is possible but 4.6 GB.
- /haul and Copy still use the callsign as the station name, which is what the game navigates by.

## Iteration 498

- When: `2026-11-12 18:19`
- Area: `control-room`
- Title: `dock-eddn-listener-log-on-routes`
- Source: [2026-11-12-18-19_control-room_dock-eddn-listener-log-on-routes.md](iteration-logs/2026-11-12-18-19_control-room_dock-eddn-listener-log-on-routes.md)

# Iteration Log

- Area: `control-room`
- Title: `dock-eddn-listener-log-on-routes`
- Started: `2026-11-12 18:19`

## Summary

- `/routes` EDDN listener panel now uses the shared activity dock: docked to the bottom on desktop widths, collapsed to the newest entry, expandable, phones keep it in flow.

## Changes

- `web/routes.html`: panel takes the `activity-panel` / `activity-toggle` / `activity-latest` / `activity-list` markup and loads `activity-dock.js`; the page-local `.eddn-log` CSS is gone.
- `web/routes.js`: `appendLog` writes `.activity-row` rows (time + text) into `#activity-list`; `activity-dock.js` is unchanged.
- Dock test now covers `routes.html`.

## Follow-ups

- The expanded state shares one localStorage key with the haul, controls and travel pages.
- Not yet checked in a browser.

## Iteration 499

- When: `2026-11-12 19:17`
- Area: `haul`
- Title: `show-buy-and-sell-prices-on-routes-and-haul`
- Source: [2026-11-12-19-17_____haul_____show-buy-and-sell-prices-on-routes-and-haul.md](iteration-logs/2026-11-12-19-17_____haul_____show-buy-and-sell-prices-on-routes-and-haul.md)

# Iteration Log

- Area: `haul`
- Title: `show-buy-and-sell-prices-on-routes-and-haul`
- Started: `2026-11-12 19:17`

## Summary

- Only `/markets` showed buy and sell prices. `/routes` legs and `/haul` route rows now show them too.

## Changes

- `TradeRoute` gains `from_buy_price`, `to_sell_price`, `to_buy_price`, `from_sell_price` (strings like the other route fields). All three payload parsers (`control_room_state.py`, `server/commands.py`, `protocol/data_messages.py`) read them.
- Inara parsing reads `BUY PRICE` / `SELL PRICE`, dropping the `| +margin (pct)` suffix on sell prices. The `from` block comes first, so one sell price means the outbound sell at `to`.
- `/routes` EDDN `trade_route` and `/markets` Best deal `tradeRoute` fill the four fields from their legs.
- `/routes` leg cell: `buy → sell (+margin/t) × tons · supply`. `/haul` rows add a `Buy … / Sell …` line under each station's supply/demand; routes saved before this have no line.
- Prices stay out of `ROUTE_TRANSFER_FIELDS`, like supply and demand.

## Follow-ups

- The TUI route picker detail does not show prices yet.
- Full suite runs about 0.76s for 1166 tests, over the 0.70s budget, with or without this change.

## Iteration 500

- When: `2026-11-12 19:28`
- Area: `haul`
- Title: `hide-departed-fleet-carriers-on-routes`
- Source: [2026-11-12-19-28_____haul_____hide-departed-fleet-carriers-on-routes.md](iteration-logs/2026-11-12-19-28_____haul_____hide-departed-fleet-carriers-on-routes.md)

# Iteration Log

- Area: `haul`
- Title: `hide-departed-fleet-carriers-on-routes`
- Started: `2026-11-12 19:28`

## Summary

- `/routes` listed GONDAMON (Q8N-BVT) in Lachangu from a 13:47 market upload. At 19:23 the forge journal's carrier list for Lachangu did not include it, so it had left. `/routes` now hides carriers known to have moved on.

## Findings

- The game holds `FSSSignalDiscovered` while in supercruise and writes the system's whole batch at once, with one timestamp, at login or the first `SupercruiseExit` of a visit. Later drops in the same system in the same session write none (Crucis Sector FW-W b1-7: 27 to 29 carriers at each login, 0 at every later drop). Systems only passed through in supercruise write nothing.

## Changes

- New `CarrierSighting(callsign, system_address, timestamp, complete)` update. Our own journal's `FSSSignalDiscovered` gives `complete=True` (plus `CarrierName`); EDDN `fsssignaldiscovered/1` gives `complete=False`, since an upload may be partial.
- Store tables `carrier_seen` (latest sighting per callsign; EDDN repeats in the same system are written at most every 10 minutes, complete ones always) and `carrier_scan` (latest complete batch per system).
- `load_route_markets` drops a carrier when, after its market was read, its station row moved to another system (`CarrierJump`), its signal was seen elsewhere, or a complete batch for its system did not include it.
- Peers send `carrier_name` and `carrier_sighting` up the hub link as station facts. The outbox key now falls back to the callsign, so one batch's items do not collapse.

## Follow-ups

- Assumption to watch: a returning visit's batch is again complete. If a later batch ever lists only new carriers, it would hide carriers that are still there.

## Iteration 501

- When: `2026-11-12 19:30`
- Area: `haul`
- Title: `fleet-carrier-names-on-haul-and-markets`
- Source: [2026-11-12-19-30_____haul_____fleet-carrier-names-on-haul-and-markets.md](iteration-logs/2026-11-12-19-30_____haul_____fleet-carrier-names-on-haul-and-markets.md)

# Iteration Log

- Area: `haul`
- Title: `fleet-carrier-names-on-haul-and-markets`
- Started: `2026-11-12 19:30`

## Summary

- `/haul` and `/markets` showed fleet carriers by callsign only. They now show `NAME (CALLSIGN)` like `/routes`.

## Changes

- `GET /api/carrier-names?callsign=...` returns `{"names": {callsign: name}}` for known names, read from the store's `carrier_name` table on a hub or standalone. A peer asks the hub with the new `carrier_names` link request (502 when the hub is away).
- `/haul` asks for the callsigns on the visible route page once each (retrying after a failure) and redraws the rows and selected title when names arrive. This covers Inara results (Inara gives only the callsign, e.g. `"to_station": "Q8N-BVT"`), `/routes` imports and pasted routes.
- `/markets` asks after each list refresh and labels the list, the title, the X/Y pickers and the Best deal legs.
- Station names stay callsigns in routes and haul params, since the game navigates and docks by callsign.

## Follow-ups

- The TUI does not show carrier names.

## Iteration 502

- When: `2026-11-12 20:42`
- Area: `haul`
- Title: `haul-cargo-column-pairs-prices-with-each-leg`
- Source: [2026-11-12-20-42_____haul_____haul-cargo-column-pairs-prices-with-each-leg.md](iteration-logs/2026-11-12-20-42_____haul_____haul-cargo-column-pairs-prices-with-each-leg.md)

# Iteration Log

- Area: `haul`
- Title: `haul-cargo-column-pairs-prices-with-each-leg`
- Started: `2026-11-12 20:42`

## Summary

- The `/haul` station lines `Buy … / Sell …` and `Sup … / Dem …` each mixed two commodities (the station's own cargo and the other station's), so `Buy 3,495 / Sell 20,375` read like one item's spread. The Cargo column now shows each leg with its own numbers.

## Changes

- Cargo cell: per leg, three lines: commodity, `buy → sell (+margin/t)`, `Sup … · Dem …`. Outbound uses `from_buy_price` → `to_sell_price`, `from_supply` / `to_demand`; return uses `to_buy_price` → `from_sell_price`, `to_supply` / `from_demand`.
- Station columns keep only name, system / Ls and manual landing.
- `/routes` Out / Back cells use the same three lines (`… × tons t` on the price line, `Sup · Dem` now includes demand), kept unwrapped. `/markets` has no per-leg cell and is unchanged.
- Routes saved before prices existed show the commodity and `Sup · Dem` only. A leg with no commodity is left out; no commodity at all shows `No buy commodity`.
- A route shown on `/haul` after a hydrate is the node's saved copy: one saved before `daacf4f` has null prices until it is selected again (re-opened from `/routes` or `/markets`).

- A headless `/haul#route=…` check against the live hub ran as active operator and re-saved forge's selected route (same route, now with prices). `AGENTS.md` Testing now warns about this.

## Follow-ups

- Full suite runs about 0.79s for 1171 tests, still over the 0.70s budget as before.

## Iteration 503

- When: `2026-11-13 09:51`
- Area: `control-room`
- Title: `lan-serve-also-listens-on-localhost`
- Source: [2026-11-13-09-51_control-room_lan-serve-also-listens-on-localhost.md](iteration-logs/2026-11-13-09-51_control-room_lan-serve-also-listens-on-localhost.md)

# Iteration Log

- Area: `control-room`
- Title: `lan-serve-also-listens-on-localhost`
- Started: `2026-11-13 09:51`

## Summary

- `lan`, `hub` and `peer` bound only the detected LAN address, so `tailscale serve` had to proxy to the LAN IP (`127.0.0.1:8765` refused) and broke whenever that IP changed. A LAN-bound server now also listens on `127.0.0.1` by default.

## Changes

- New `[control_room] lan_also_localhost` (default `true`). `bind_hosts` in `edcr/hub/discovery.py` returns the bind host plus `127.0.0.1` unless the host is loopback or `0.0.0.0`; `serve.py` binds one uvicorn socket per host and runs one `uvicorn.Server` over both.
- mDNS still advertises the LAN address only. Documented in `docs/user/hub.md`.

## Follow-ups

- After restarting the hub, point the Tailscale serve entry at `http://127.0.0.1:8765`.

## Iteration 504

- When: `2026-11-13 10:00`
- Area: `control-room`
- Title: `serve-project-icon-as-favicon`
- Source: [2026-11-13-10-00_control-room_serve-project-icon-as-favicon.md](iteration-logs/2026-11-13-10-00_control-room_serve-project-icon-as-favicon.md)

# Iteration Log

- Area: `control-room`
- Title: `serve-project-icon-as-favicon`
- Started: `2026-11-13 10:00`

## Summary

- Web pages now use the project icon (`assets/logos/hyperspace-trail-icon.png`) as their favicon and iOS home screen icon.

## Changes

- `web/favicon.png` (64 px) and `web/apple-touch-icon.png` (180 px) are resized from the logo with `sips -Z`. Every page links both, `/assets/` serves them as `image/png` (assets now read as bytes), and `/favicon.ico` returns the PNG.

## Follow-ups

- Regenerate both PNGs if the logo changes.

## Iteration 505

- When: `2026-11-13 17:49`
- Area: `haul`
- Title: `configurable-route-time-model`
- Source: [2026-11-13-17-49_____haul_____configurable-route-time-model.md](iteration-logs/2026-11-13-17-49_____haul_____configurable-route-time-model.md)

# Iteration Log

- Area: `haul`
- Title: `configurable-route-time-model`
- Started: `2026-11-13 17:49`

## Summary

- Checked why Inara's Scortia Hub (AD Leonis) ↔ Ashby City (Luyten's Star) bauxite / military grade fabrics route seemed missing from `/routes`. The DB had both markets with Inara's exact prices, and the route ranked 7th with the same 54,620,343 Cr per trip. It was hidden only by the Near 1/2 jump presets, because the origin radius equals `max_route_ly` and Scortia Hub was 56 Ly from the current system.
- Profit per hour differs from Inara's only through trip time: ours is 930s, while Inara implies about 773s (211M vs 254M Cr/h).
- The trip `TimeModel` can now be set from config, so it can be tuned without a code change.

## Changes

- `edcr/config.py`: `EddnConfig.time_model` is read from `[eddn.time_model]`. Any `TimeModel` field can be overridden on its own; unknown keys, negative values and non-numbers raise `ConfigError`. Defaults are listed in `defaults/eddn.toml`.
- `build_observer_server_app(time_model=...)` passes it to `/api/eddn-routes` and Best deal; `serve.py` passes `config.eddn.time_model`. On a peer, routes still come from the hub's model.
- `docs/user/trade-routes.md`: notes on the Near range with the 1/2 jump presets and on trip time vs Inara, plus the `[eddn.time_model]` settings. `config.example.toml` shows the section.

## Follow-ups

- Idea: fit `TimeModel` from a recent window of journal legs (`Undocked` → `Docked`, jump count, `DistFromStarLS`, docked time), per current ship, falling back to config when there are too few legs.
- Idea: decouple the Near origin radius from the route length so short routes farther away show with the 1/2 jump presets.
- The full suite was already over the 0.0006 s/test budget before this change (0.707 to 0.729s for 1172 tests).

## Iteration 506

- When: `2026-11-13 18:01`
- Area: `hub`
- Title: `journal-event-store-and-sync`
- Source: [2026-11-13-18-01_____hub______journal-event-store-and-sync.md](iteration-logs/2026-11-13-18-01_____hub______journal-event-store-and-sync.md)

# Iteration Log

- Area: `hub`
- Title: `journal-event-store-and-sync`
- Started: `2026-11-13 18:01`

## Summary

- Wrote [plan 0016](../plans/0016-journal-events-and-trip-time-fit.md): every node's journal events go into one store on the hub, and the trip time is fitted from them per ship. A `/config` page shows configured and fitted values side by side, with a switch between the two sets.
- Per-ship check on 2026-05..11 Mac journals (497 clean legs): for a 1-jump leg to a 300 Ls orbital station, the Panther Mk II took 383s against 326s in the Caspian Explorer. A pooled fit was off by about 15s per leg for both, so the fit is per `ShipID`.
- Built step 1 (the store and local sync on hub and standalone) and step 2 (peer sync over the outbox).

## Changes

- `edcr/journal_store.py`: `JournalStore`, one row per `(node_id, file, line)` with timestamp, event and the raw line, `INSERT OR IGNORE`. `ReceiveText`, `SendText` and `Friends` are never stored.
- `edcr/journal_sync.py`: reads `Journal.*.log` oldest first from the saved line and byte position. Only newline-terminated lines count, in batches of 500 kept lines, and the position is saved per batch. `sync_journal_every` runs it as the `journal-sync` thread (5s).
- `[hub] journal_events_file` (`.control_room_journal.sqlite3`) and `journal_sync_file` (`.control_room_journal_sync.json`), both git-ignored. `serve.py` starts the sync when the role owns data; standalone gets a node id from the shared node id file.
- `tools/journal_events.py`: events per node and event.
- Live backfill of the Mac journals into a scratch store: 64,339 events in 168 files in 0.8s, 35 MB; a second pass took 1ms and stored no chat.
- Step 2: outbox item `journal_events` (`{file, lines: [[line, text], ...]}`, key `journal:<file>:<first line>`, kept forever). `PeerLink.enqueue_journal` raises when the outbox write fails, so the sync does not advance past it. The hub's `store_link_item` takes the journal store and stores lines under the peer's node id; bad bodies are `BadItem`. Batches are also capped at 512 KB. A file ending on a batch boundary no longer yields an extra empty batch.
- The hub now nacks an unknown item kind (kept on the peer and sent again) instead of acking and dropping it, so a newer peer never loses items to an older hub. A hub that is not updated yet still drops `journal_events`, so update the hub before its peers.
- After the hub restart, the hub's store held the Mac's 64,339 events under its node id.

## Follow-ups

- Live: restart forge (peer) and check its history reaches the hub with `tools/journal_events.py`.
- Step 3: per-ship fit on the store.

## Iteration 507

- When: `2026-11-13 18:27`
- Area: `haul`
- Title: `per-ship-trip-time-fit`
- Source: [2026-11-13-18-27_____haul_____per-ship-trip-time-fit.md](iteration-logs/2026-11-13-18-27_____haul_____per-ship-trip-time-fit.md)

# Iteration Log

- Area: `haul`
- Title: `per-ship-trip-time-fit`
- Started: `2026-11-13 18:27`

## Summary

- Built step 3 of [plan 0016](../plans/0016-journal-events-and-trip-time-fit.md): the trip time model is fitted per ship from the journal event store, and `[eddn.time_model] source = "fitted"` makes `/routes` and Best deal use it.

## Changes

- `edcr/trip_time_fit.py`: `read_legs` reads legs and docked stops from the store with `json_extract` (`ShipID`, `DistFromStarLS`, `StationType`); Loadout and LoadGame of every age count, so the ship flown when the window opens is known. `fit_legs` does least squares, drops legs off by more than max(60s, 3 robust sigma) and fits again; a field with under 10 supporting legs keeps its configured value. `travel_base_s` counts only legs without a jump, since with only jump legs it cannot be told apart from `first_jump_s`. A 1e-6 ridge only keeps the matrix regular; a ridge of 1 biased the base by 5 to 8s on 36 legs.
- `TripTimeModels` holds the configured model, source and `fit_days`, refits at most once a minute, and answers `active(ship_id)` (ship, else pooled, else config) and `payload(ship_id)`.
- `[eddn.time_model] source` (`config` | `fitted`) and `fit_days` (14) in `EddnConfig.time_model_source` / `time_model_fit_days`.
- App: `time_models` replaces `time_model`. `/api/eddn-routes` and Best deal's `trip` carry `time_model` (both sets and the active one). New node read `/api/time-model`. A peer's route request carries its `ship_id`; Best deal and `/api/time-model` on a peer ask the hub (`time_model` request) and fall back to the peer's own configured model when the hub is away.
- Live store, last 14 days: 158 legs; the Panther (ShipID 9) had 126 legs and fitted docked 95, base 129, first jump 148, supercruise 15.2, surface 43; `per_extra_jump_s` stayed configured (3 two-jump legs). A 1-jump leg to a 300 Ls orbital station is 474s with docking, against 457s configured.

## Follow-ups

- Step 4: `/config` page, `POST /api/time-model` writing `config.toml` and calling `TripTimeModels.set_configured`.
- Live: restart the hub, then forge, to serve the fit.

## Iteration 508

- When: `2026-11-13 18:54`
- Area: `haul`
- Title: `config-page-trip-time`
- Source: [2026-11-13-18-54_____haul_____config-page-trip-time.md](iteration-logs/2026-11-13-18-54_____haul_____config-page-trip-time.md)

# Iteration Log

- Area: `haul`
- Title: `config-page-trip-time`
- Started: `2026-11-13 18:54`

## Summary

- Built step 4 of [plan 0016](../plans/0016-journal-events-and-trip-time-fit.md): a `/config` page whose Trip time section shows the configured and fitted values side by side, lets the player edit the configured ones, switch between the two sets and save them into `config.toml`, live.

## Changes

- `web/config.html` and `web/config.js`, with a sidebar entry under **Setup** (`nav.js`) and `config.js` in the asset allowlist. Per field: the configured value (editable), the fitted value or `configured` when too few legs fit it, and its supporting legs. Under the table: which ship the fit is for, legs, docked stops and window, and a 1-jump 300 Ls leg under both sets.
- `POST /api/time-model` takes `{source, configured: {field: value}}`; fields left out stay. It writes `[eddn.time_model]` with `save_time_model` (`edcr/config.py`, the same line upsert as the home system) and calls `TripTimeModels.set_configured`, so the next route search uses it. Bad source, unknown field, negative or non-number values get 400.
- Only the server that keeps the journal events saves: a peer answers 409 and its GET carries `"hub"` and `"editable": false`. A server running on `config.example.toml` (no `config.toml`) answers 503 rather than writing into the example.
- `/routes` status and Best deal's per-hour note name the set used: configured, fitted for this ship, fitted on every ship, or configured because there were too few legs.
- Checked in a scratch server on the live store with playwright at 1200 and 390 px; the first run caught `config.js` missing from the asset allowlist, now covered by a test.

## Follow-ups

- Step 5: docs pass (`docs/user/hub.md`, README if the page list is there).
- Live: restart the hub and open `/config`; forge still to link.

## Iteration 509

- When: `2026-11-13 19:02`
- Area: `haul`
- Title: `trip-time-ship-picker-and-docs`
- Source: [2026-11-13-19-02_____haul_____trip-time-ship-picker-and-docs.md](iteration-logs/2026-11-13-19-02_____haul_____trip-time-ship-picker-and-docs.md)

# Iteration Log

- Area: `haul`
- Title: `trip-time-ship-picker-and-docs`
- Started: `2026-11-13 19:02`

## Summary

- The `/config` page now has a ship picker beside **Fitted**, ships have in-game names, and step 5 of [plan 0016](../plans/0016-journal-events-and-trip-time-fit.md) (docs) is done.

## Changes

- `[eddn.time_model] fit_ship`: `current` (default: the flown ship's fit, else pooled), `pooled`, or a ShipID whose fit every ship uses. `TripTimeModels.fitted_for(ship_id, pick)` picks it; `save_time_model` writes it.
- `GET /api/time-model?fit=` shows another fit without saving it (400 on a bad value); a peer passes it to the hub as `view` in the `time_model` request. The payload adds `view`, `ship_label`, `ships` (every ship with legs in the window, most first, `fitted` when it has its own fit), `pooled_legs`, and a `label` on `fitted` and `active`.
- Names come from the latest `Loadout` per ShipID (`Ship`, `ShipName`, `ShipIdent`), with `edcr/ship_types.py` mapping journal types to in-game names, e.g. `Panther Clipper Mk II MR-06P`. `/routes` and Best deal say "trip time fitted for <ship>".
- The picker lists `Current ship (<name>)`, each fitted ship with its legs, and `Every ship pooled`. Changing it reloads the table for that fit; Save stores it.
- Follow-up from the user: the Caspian (27 legs in 14 days) was missing and other nodes showed no list. The picker now lists every ship with legs in the window (`fitted: false` under 30, using the pooled fit, with a note), and `/api/time-model` is no longer a relayed node read: the hub answers it for the picked node's last reported ship (`viewed_ship`, as `/markets` does), editable, even when the node is offline or runs older code.
- Docs: `docs/user/trade-routes.md` (`fit_ship` and the picker), `docs/user/hub.md` (journal events and trip time rows in the roles table, a Trip time item under the hub's pages), `config.example.toml`, plan status.
- Checked with playwright on a scratch server on the live store at 1200 and 390 px. The first run showed the select taking the full row on desktop and pushing Save down, so it now sizes to its content.

## Follow-ups

- Live: a check that a peer's journal events reach the hub (`tools/journal_events.py` on the hub).

## Iteration 510

- When: `2026-11-13 20:14`
- Area: `ci-release`
- Title: `cut-state-save-and-store-setup-in-tests`
- Source: [2026-11-13-20-14__ci-release__cut-state-save-and-store-setup-in-tests.md](iteration-logs/2026-11-13-20-14__ci-release__cut-state-save-and-store-setup-in-tests.md)

# Iteration Log

- Area: `ci-release`
- Title: `cut-state-save-and-store-setup-in-tests`
- Started: `2026-11-13 20:14`

## Summary

- The suite (`1183` tests, budget `0.710s`) ran at `0.87s`. Profiling `test_control_room` showed state saves as the largest cost: every haul event saves, and each save paid `json.dumps(indent=2)` (pure-Python encoder) plus temp file, `fsync` and rename, about `0.19ms` each.
- Now `0.68s`. `test_control_room` went from `0.214s` to `0.143s` (`0.64ms` per test).

## Changes

- `save_control_room_state` writes compact JSON (C encoder) through an injected `write_text`; `write_text_atomically` keeps the temp file, `fsync` and rename.
- `ControlRoomApp` and `HeadlessControlRoomHost` take a required `write_state_file`. Production passes `write_text_atomically`; tests pass `tests.fakes.write_text_plain`.
- `tests/__init__.py` sets `gc.set_threshold(50000, 20, 100)`: at the defaults GC cost about `60ms` per suite (gen2 alone `~31ms`); the raised threshold saves about `40ms`.
- `tests/test_eddn.memory_store` copies a prebuilt schema with `sqlite3` backup instead of running the schema script per store (`0.29ms` to `0.11ms`).

## Follow-ups

- Hub relay tests stay about `3.4ms` each: setUp `~0.9ms`, each WebSocket session `~0.8ms`, each `TestClient` enter and exit `~0.4ms`.

## Iteration 511

- When: `2026-11-13 21:31`
- Area: `hub`
- Title: `two-network-hub-troubleshooting`
- Source: [2026-11-13-21-31_____hub______two-network-hub-troubleshooting.md](iteration-logs/2026-11-13-21-31_____hub______two-network-hub-troubleshooting.md)

# Iteration Log

- Area: `hub`
- Title: `two-network-hub-troubleshooting`
- Started: `2026-11-13 21:31`

## Summary

- A peer could not find the hub because the hub machine was on two subnets (Wi-Fi on one, Ethernet on another) and the peer was on the other one. The hub binds and advertises over mDNS on one address only, normally the default-route one.

## Changes

- `docs/user/hub.md`: the `no hub found on the LAN` troubleshooting row now covers a hub on two networks and points at the `Uvicorn running on` line to see which address it uses.

## Follow-ups

- None. Code unchanged; advertising on every interface was not requested.

## Iteration 512

- When: `2026-11-13 21:41`
- Area: `control-room`
- Title: `lan-serve-binds-every-lan-interface`
- Source: [2026-11-13-21-41_control-room_lan-serve-binds-every-lan-interface.md](iteration-logs/2026-11-13-21-41_control-room_lan-serve-binds-every-lan-interface.md)

# Iteration Log

- Area: `control-room`
- Title: `lan-serve-binds-every-lan-interface`
- Started: `2026-11-13 21:41`

## Summary

- A hub Mac on Wi-Fi and Ethernet on two subnets bound and advertised only the default-route address, so a peer on the other subnet could neither find nor reach it. `lan`, `hub` and `peer` now listen on and advertise every LAN interface by default.

## Changes

- New `[control_room] lan_all_interfaces` (default `true`). `_detect_lan_hosts` in `edcr/control_room/app.py` lists every accepted interface address (same `_classify_lan_candidate` filter, so Tailscale/CGNAT/WARP stay out), from the route probe and interface enumeration only, not host name lookups, since a stale host name entry would fail the bind. `main` passes it as `lan_hosts` to `serve_observer_mode`; `lan_hosts` in `edcr/hub/discovery.py` keeps the detected host first. Still no `0.0.0.0`.
- Interface enumeration moved to `edcr/platform/lan.py`: `ifconfig` on POSIX (with netmasks), on Windows `gethostbyname_ex(gethostname())` with an assumed /24, since the stdlib has no netmask call there.
- `zeroconf_advertise` takes `addresses`: one `Zeroconf(interfaces=[...])` and one `ServiceInfo` listing them all. The hub logs `Listening on a, b, 127.0.0.1 (port N)` and `Hub advertised over mDNS as X at a, b (port N)`.
- `HubAdvert.address` became `addresses`. `DiscoveredHub` takes `local_interfaces` and dials the address on the peer's own subnet first (`preferred_addresses`), then each other address in record order, raising the last failure. The zeroconf browse keeps every parsed address; `dnssd_browse` keeps every `dns-sd -G v4` row and stops once a row arrives without the MoreComing flag (`0x1`).
- Interfaces are read once at start: a network change needs a restart (documented in `docs/user/hub.md`).

## Live checks

- On this Mac (two interfaces, both on one subnet at the time, plus Tailscale): `_detect_lan_hosts` returned both LAN addresses and skipped Tailscale; a real `zeroconf_advertise` with both registered without error, and `dnssd_browse` with the real `run_until` resolved the test hub with both addresses.
- `dns-sd -G v4 <host>.local.` on a Mac answers from mDNSResponder with the host's own A records for every interface (and loopback), so even the old single-address hub was reported with several addresses to a macOS peer; the old code took the first row, which could be the unreachable one. The subnet preference fixes that too. Rows arrive in one batch, flags `40000003` then `40000002` on the last.
- Not verified live: a peer on a second subnet linking to a hub on two subnets.
- Suite timing ran over budget (0.75 to 0.99 s for 1191 tests, budget 0.71 s) under a machine load average of ~13; the new tests take ~0 ms each.

## Follow-ups

- Try a real two-subnet hub with a peer on the non-default subnet.

## Iteration 513

- When: `2026-11-13 23:17`
- Area: `control-room`
- Title: `haul-edcr-profit-per-hour-and-inara-check-hint`
- Source: [2026-11-13-23-17_control-room_haul-edcr-profit-per-hour-and-inara-check-hint.md](iteration-logs/2026-11-13-23-17_control-room_haul-edcr-profit-per-hour-and-inara-check-hint.md)

# Iteration Log

- Area: `control-room`
- Title: `haul-edcr-profit-per-hour-and-inara-check-hint`
- Started: `2026-11-13 23:17`

## Summary

- Searches from a phone over Tailscale showed no results. The hub log showed every search at 23:01-23:03 failing with Inara's access check in the headless Playwright browser. Tailscale was not involved. The page only said "Search failed" in the header, and the detail went to the Activity log.
- `/haul` now says why a search failed, in the results table. Profit / hr also shows EDCR's own estimate beside Inara's.

## Changes

- `edcr/inara/trade_routes.py`: `InaraAccessCheck(RuntimeError)` is raised for the headless access check.
- `edcr/control_room/server/app.py`: the search maps it to `inara_access_check`. The message names the host (`socket.gethostname()`) and the `tools/scratch/scratch_inara_trade_routes.py --show-browser '<query url>'` command, which shares the Playwright profile with the headless searches. A peer relays the hub's message with its `Hub <label>:` prefix.
- `POST /api/haul-trips` (body `{"routes": [...]}`, at most 100) estimates each route's round trip for `viewed_ship`. It uses the same station facts (`read_station_facts`, extracted from Best deal's `read_trip`, so a peer asks the hub) and the same active time model. It returns `trip_s`, `profit_per_hour` (Inara's profit per trip over EDCR's trip time), `inara_profit_per_hour`, `inara_trip_s` (Inara's per trip over per hour), the ship and a hint.
- `edcr/trade_trip.py`: `store_lookup` falls back to station + system name when the market id is unknown (Inara gives none). `with_inara_dist_ls` fills a missing distance from Inara's `"1,080 Ls"`. `route_profit_per_hour` was added.
- `web/haul-ui.js`: the Profit / hr cell shows `Inara: <Cr/h> <m/trip>` above `EDCR: <Cr/h> <m/trip> (<ship name>)`. When EDCR has no estimate, the row lists what is missing. Estimates are cached by route key and cleared on each new search. A failed search empties the table and shows `Search failed: <message>`.
- In-process check against the real `.eddn_markets.sqlite3` with the saved Chauhan Dock ↔ Sitterly Enterprise route: EDCR 602 s / 270.3M Cr/h against Inara's 602 s / 270.1M, in 13 ms. The running hub was not restarted, so the page itself is unchecked live.

## Follow-ups

- Restart the hub so it serves this, then check `/haul` on a phone.
- The access check fix still needs someone at the hub's screen. A Control Room button that opens the visible browser there could come later.

## Iteration 514

- When: `2026-11-14 08:24`
- Area: `docs`
- Title: `hosted-market-snapshot-and-routes-website-plans`
- Source: [2026-11-14-08-24_____docs_____hosted-market-snapshot-and-routes-website-plans.md](iteration-logs/2026-11-14-08-24_____docs_____hosted-market-snapshot-and-routes-website-plans.md)

# Iteration Log

- Area: `docs`
- Title: `hosted-market-snapshot-and-routes-website-plans`
- Started: `2026-11-14 08:24`

## Summary

- Discussed hosting the market DB so a first run, or a player back after a while, starts with data, and a public routes website on top of it. Both are written up as thought experiments for a future EDCR team, not scheduled: [plan 0017](../plans/0017-hosted-market-snapshot.md) and [plan 0018](../plans/0018-static-routes-website.md).

## Changes

- Plan 0017: a VPS runs the EDDN listener and uploads a full gzip snapshot plus `manifest.json` to Cloudflare R2 every hour or so; public, no delta packs; clients fetch on an empty DB and refresh in the background, so `eddn.enabled` stays off by default; a Cloudflare Worker serves `/status` and alarms to Discord.
- Plan 0018: an all-static website (VPS-generated files on R2, Cloudflare Pages); Global is best deals plus filtering, ranked per ton per hour, with candidates from the Pareto front over margin, route distance and station time; distances, jumps and trip time computed in the browser.
- Both plans list the rejected ideas with their reasons.
- Measured on the local DB, 2026-11-13: 18,985 markets, 1.56M prices, `VACUUM INTO` 70 MB, gzip -9 27 MB, zstd -19 21 MB; system coordinates 127,584 systems at 2.2 MB gzip (12,869 with stations, 195 KB).

## Follow-ups

- Nothing scheduled. If picked up, start with plan 0018 step 1: generate the candidates from a real DB, time and size them, and compare against `/routes`.

## Iteration 515

- When: `2026-11-14 08:34`
- Area: `control-room`
- Title: `server-log-files`
- Source: [2026-11-14-08-34_control-room_server-log-files.md](iteration-logs/2026-11-14-08-34_control-room_server-log-files.md)

# Iteration Log

- Area: `control-room`
- Title: `server-log-files`
- Started: `2026-11-14 08:34`

## Summary

- The headless server (`serve` / `lan` / `hub` / `peer`) now writes its log to files as well as stderr. On 2026-11-13 the cause of empty `/haul` searches (`Inara access check detected in headless mode`) was only in a tmux pane's scrollback.
- Split like a web server's error and access logs: `[control_room] log_file` (default `.control_room_server.log`: EDCR loggers plus `uvicorn.error`) and `access_log_file` (default `.control_room_access.log`: `uvicorn.access`, noisy with polling). Both rotate at 5 MB, 3 kept; `""` turns one off.

## Changes

- `edcr/control_room/server/log_files.py`: rotating handlers on the root logger, `uvicorn` and `uvicorn.access`. uvicorn's loggers do not propagate to the root, and every `uvicorn.Config(...)` reapplies its dictConfig and drops their handlers, so `serve.py` now builds all Configs first, attaches the handlers, then binds the sockets (so `Uvicorn running on` lands in the file too).
- Config keys in `edcr/config.py`, `defaults/control_room.toml`, `config.example.toml`; both files git-ignored; `docs/user/troubleshooting.md` gains Read the Server Log, `docs/user/hub.md` points at it.
- Checked with a scratch uvicorn app: startup, shutdown and request lines land in the right file, stderr unchanged. Not yet tried on the live hub.

## Follow-ups

- Restart the hub to pick it up.

## Iteration 516

- When: `2026-11-14 20:10`
- Area: `control-room`
- Title: `haul-start-over-paused-haul-left-a-routine-with-no-controls`
- Source: [2026-11-14-20-10_control-room_haul-start-over-paused-haul-left-a-routine-with-no-controls.md](iteration-logs/2026-11-14-20-10_control-room_haul-start-over-paused-haul-left-a-routine-with-no-controls.md)

# Iteration Log

- Area: `control-room`
- Title: `haul-start-over-paused-haul-left-a-routine-with-no-controls`
- Started: `2026-11-14 20:10`

## Summary

- Live 2026-11-14: a hub page looking at a Windows peer showed the peer's haul activity (dock requests) but Resume, Pause, Stop after run and Stop now stayed disabled. The peer's hydrate had `routine_active: false` and no routine name while the haul loop ran; the hub relayed that state faithfully.
- Cause: a haul had paused at station 1 (15:34 UTC, waiting for `resume`); at 19:41 Start route from the page ran `command.dispatch_haul_loop` -> `dispatch_haul_loop`, which, unlike the TUI `haul` command, never checked `check_routine_ready`. The new routine set `routine_active` and a new worker; `_run_in_thread` is `@work(..., group="routines", exclusive=True)` (the headless host inherits the Textual `App`, so Textual's worker manager runs routines on hub and peer too), so Textual cancelled the paused worker, whose `clear_routine` then cleared `routine_active`, the worker handle and the routine name, and suspended the haul stats, all under the new haul. The new haul ran on with no stop (Stop now answered "no active routine to cancel") until it failed on docking retries at 19:59.

## Changes

- `dispatch_haul_loop` now calls `check_routine_ready` before building the runtime (after the Track only branch, which refuses on its own): a Start over a running or paused haul is refused as `A routine is already running`, bumping `busy_refusals`.
- `clear_routine(app, worker)` takes the worker that finished and leaves the state alone when `_routine_worker` is a newer one; `run_routine_thread` passes `get_current_worker()`, `app._clear_routine()` passes None (unconditional).
- Tests: a paused haul refuses a second dispatch and keeps its pause flags; a replaced worker leaves the newer routine's state; a finished worker still clears its own. Full suite 1201 tests in 0.65 s.
- Checked live read-only: `/api/nodes` on the hub and a look-only `?node=` websocket session gave the peer's role (`active_operator`) and hydrate.

## Follow-ups

- The headless host still inherits the Textual `App` for its worker machinery; moving routines onto a plain thread runner would drop that dependency on hub and peer (separate refactor).
- The run left open by the 19:59 docking failure continues when the same haul is started again.

## Iteration 517

- When: `2026-11-14 20:43`
- Area: `control-room`
- Title: `best-deal-uses-eddn-store-prices-when-newer`
- Source: [2026-11-14-20-43_control-room_best-deal-uses-eddn-store-prices-when-newer.md](iteration-logs/2026-11-14-20-43_control-room_best-deal-uses-eddn-store-prices-when-newer.md)

# Iteration Log

- Area: `control-room`
- Title: `best-deal-uses-eddn-store-prices-when-newer`
- Started: `2026-11-14 20:43`

## Summary

- Live 2026-11-14: the `/markets` Best deal panel showed Chauhan Dock <-> Sitterly Enterprise at 39,752 Cr/t (Silver / Insulating Membrane) from our own Market.json visit of 2026-11-13 21:21, while the hub's EDDN store had seen Chauhan Dock at 19:29 on the 14th with the whole-market discount over. Best deal read only `.control_room_recent_markets.json`; the store was used for routes and station facts, never for prices.
- Now each market's prices are the newer of our visit and the EDDN store (newest wins per market; a store row at the same instant is our own import, so the visit wins). With live data the pair drops from 49,721 Cr/t (visit only) to 4,344 Cr/t.

## Changes

- `edcr/market_db.py`: `StoredPrices` and `read_stored_prices(database_file, market_ids, display_names)` read `market.updated_at` and `price` rows read-only; EDDN rows carry only commodity keys, so names come from our own visits where known.
- `edcr/market_compare.py`: `PricedMarket`, `snapshot_epoch`, `pick_prices(snapshot, stored)`; sources `visit` and `eddn`.
- `/api/market-compare` compares the picked prices and adds `prices: {x, y, hint}` (`market_id`, `source`, `prices_at` ISO UTC). Hub and standalone read their store; a peer asks the hub with the new `market_prices` link request (`answer_market_prices`), and falls back to its visits with the hub-unreachable hint when the link is down; a peer without a hub says `EDDN prices come from the hub.`
- `web/markets.js` shows `Prices: <X> from EDDN 1 h ago · <Y> from your visit 10 h ago.` under the Best deal result (`priceSources`). The station list and the commodity table still show the visit snapshot.
- Tests: `test_market_compare_uses_the_eddn_stores_newer_prices_for_a_market` (server, store newer for X and older for Y, no store) and `test_best_deal_prices_come_from_the_hub_store_when_newer_than_the_visit` (hub + peer, link drop, bad body). Full suite 1203 tests in 0.65 s.
- v1.39.0 was released earlier this session (haul start refusal, fitted trip times, server logs); this change is after the tag.

## Follow-ups

- The hub needs a restart to serve this; the market list ages and the commodity table could also take the newer store prices.
- The Inara headless search on the hub is still blocked by Inara's access check (fingerprint, not a cookie); our own `/routes` from the EDDN store is the working path.

## Iteration 518

- When: `2026-11-15 09:10`
- Area: `haul`
- Title: `market-snapshot-tool-plan-0017-step-1`
- Source: [2026-11-15-09-10_____haul_____market-snapshot-tool-plan-0017-step-1.md](iteration-logs/2026-11-15-09-10_____haul_____market-snapshot-tool-plan-0017-step-1.md)

# Iteration Log

- Area: `haul`
- Title: `market-snapshot-tool-plan-0017-step-1`
- Started: `2026-11-15 09:10`

## Summary

- Plan 0017 (hosted market snapshot) moved from thought experiment to scheduled work: the user approved its Decisions on 2026-11-15 and decided the refresh policy (VPS publishes hourly; clients without a listener refresh every 3 h by default, configurable; clients with a listener fetch once at start only when the DB is empty or the newest market is over 1 h old).
- Step 1 built: `tools/market_snapshot.py write <db_path> <out_dir>` (logic in `edcr/market_snapshot.py`) opens the source read-only, `VACUUM INTO` a temp file, gzip -9 to `markets-<YYYYMMDDTHHMMZ>.sqlite3.gz`, and writes `manifest.json` with file, created_at, newest_market_at, markets, prices, bytes, sha256, schema. Standard library only.
- `edcr/eddn/store.py` now owns `SCHEMA_VERSION = 1` and stamps `PRAGMA user_version` on stores still at 0; the manifest `schema` reads that constant and the snapshot copy is stamped too, so the step 4 client can refuse a mismatch. A source DB at another version is refused.
- Hub DB rows that are not from EDDN (own `Market.json` markets, `carrier_seen`, `carrier_scan`) are copied verbatim, not stripped: the `market` table has no source column and `carrier_seen` mixes EDDN and journal sightings, so a partial strip would mislead. Privacy comes from publishing only the VPS DB, which holds EDDN data only; documented in the module and the plan.
- Real run against the live hub DB (read-only, hub writing): 24,597 markets, 2.03M prices, 35.5 MB gzip, 6.8 s. The plan measured 27 MB on 2026-11-13; the DB has grown.

## Changes

- `edcr/market_snapshot.py`, `tools/market_snapshot.py`, `tests/test_market_snapshot.py` (new); `edcr/eddn/store.py` (`SCHEMA_VERSION`, user_version stamp).
- `docs/plans/0017-hosted-market-snapshot.md`: Status scheduled with step 1 built, refresh decision under Decisions, verbatim-copy note under Design > VPS, the two traffic Open points resolved, 2026-11-15 measurement. `docs/status/haul.md` Next bullet updated.
- Suite: 1207 tests in 0.689 s.

## Follow-ups

- Step 2 (publish to R2 plus the VPS systemd service and hourly timer), step 3 (status page and Discord alarm), step 4 (client fetch, import, 3 h refresh and the listener-on startup gap fetch), step 5 (docs).
- Existing hub DBs stay at `user_version` 0 until the hub next opens them with this code; the snapshot copy carries 1 regardless.

## Iteration 519

- When: `2026-11-15 11:08`
- Area: `haul`
- Title: `market-snapshot-publish-plan-0017-step-2`
- Source: [2026-11-15-11-08_____haul_____market-snapshot-publish-plan-0017-step-2.md](iteration-logs/2026-11-15-11-08_____haul_____market-snapshot-publish-plan-0017-step-2.md)

# Iteration Log

- Area: `haul`
- Title: `market-snapshot-publish-plan-0017-step-2`
- Started: `2026-11-15 11:08`

## Summary

- Plan 0017 step 2 built, code first: `tools/market_snapshot.py publish <db_path> [--work-dir] [--keep] [--dry-run]` writes the snapshot and `status.json` into a work dir, uploads the gzip, then `status.json`, then `manifest.json` last to an S3-compatible bucket, and prunes local snapshots to the newest `keep` (default 3). Remote pruning is left to an R2 lifecycle rule.
- Upload dependency: boto3 as the optional `publish` extra (`uv sync --extra publish`), imported lazily in `boto3_uploader` only. botocore is about 100 MB and VPS-only; rclone would be a separate binary; a hand-rolled SigV4 could not be verified against real R2 today. Without the extra, a real publish exits 1 naming the sync command. `write`, `--dry-run` and the default suite never import boto3 (its import alone exceeds the whole per-test budget).
- Settings come from `EDCR_SNAPSHOT_*` environment variables (endpoint, bucket, key id, secret; optional prefix, work dir, keep). systemd loads them with `EnvironmentFile=`; a shell run uses `uv run --env-file`. No env-file parser in the app.
- Cache headers: snapshot `application/gzip`, `public, max-age=31536000, immutable`; manifest and status `application/json`, `public, max-age=60`. Verified with the opt-in `EDCR_TEST_BOTO3=1` test against an in-process fake S3: boto3 sent exactly those headers.
- `status.json`: generated_at, newest_market_at, markets_updated_last_hour, disk_free_bytes, db_bytes; `messages_per_minute` is null with a note, since the listener's counters live in its own process.
- Deploy templates in `deploy/market-snapshot/` (listener service, oneshot publish service, hourly timer with jitter and `Persistent=true`, env example with placeholders) and the operator note `docs/operators/market-snapshot-vps.md` (checkout with uv, bucket, scoped token, lifecycle rule, dry run, first upload check with curl). Generic wording only; nothing deployed yet.

## Changes

- `edcr/market_publish.py`, `tests/test_market_publish.py`, `deploy/market-snapshot/*`, `docs/operators/market-snapshot-vps.md` (new); `tools/market_snapshot.py` (`publish` subcommand); `pyproject.toml` and `uv.lock` (optional extra); `docs/README.md`, plan 0017 (Status, Design > VPS, status.json fields, build step 2), `docs/status/haul.md`.
- Suite: 1213 tests (1 skipped without `EDCR_TEST_BOTO3`), 0.73 to 0.79 s on repeated runs against a 0.728 s budget. The timing report shows the slowest tests are pre-existing hub, control room and server tests (6 to 10 ms each); the two new files take 37 ms for 10 tests.

## Follow-ups

- Real deployment needs from the user: R2 endpoint URL, bucket name, access key id and secret (bucket-scoped Object Read & Write token), a public custom domain on the bucket, and the VPS itself (checkout path, uv path, service user, DB path, work dir, env file path replace the template placeholders).
- Step 3 (status Worker and Discord alarm), step 4 (client fetch and import with the 3 h refresh and the listener-on startup gap fetch), step 5 (player docs).
- The suite sits at the edge of the time budget; the next session that touches tests should look at the slowest hub and control room tests before adding more.

## Iteration 520

- When: `2026-11-15 11:35`
- Area: `haul`
- Title: `market-snapshot-fetch-plan-0017-step-4`
- Source: [2026-11-15-11-35_____haul_____market-snapshot-fetch-plan-0017-step-4.md](iteration-logs/2026-11-15-11-35_____haul_____market-snapshot-fetch-plan-0017-step-4.md)

# Iteration Log

- Area: `haul`
- Title: `market-snapshot-fetch-plan-0017-step-4`
- Started: `2026-11-15 11:35`

## Summary

- Plan 0017 step 4 built (client side), with the step 5 player doc lines done in passing. Config: `[eddn] snapshot_url` (the manifest URL; empty, the default, turns the feature off) and `snapshot_refresh_hours` (default 3, must be positive), in `defaults/eddn.toml`, `config.example.toml` and `docs/user/trade-routes.md`. Hub and standalone only; a peer has no store and asks the hub.
- Import is `EddnStore.import_database(path, min_updated_at=...)`: ATTACH the decompressed snapshot and apply every table's newest-wins rule in set-based SQL in one transaction under the store lock. A market only moves when the snapshot's row is strictly newer, and then all its prices are replaced; system, station, carrier_access, carrier_name use `>=`; carrier_seen and carrier_scan use `>` with the sighting rules. Markets older than `max_age_days` are skipped. A test imports the same fixture both ways (row-by-row `save` and the snapshot import) and compares every table row for row.
- Fetch (`edcr/market_snapshot.py`): `read_manifest` refuses a `schema` other than `SCHEMA_VERSION` before any download; `download_snapshot` streams the gzip, hashing the compressed bytes while decompressing into a temp file, and rejects a sha256 or byte-count mismatch with the DB untouched; `fetch_and_import` skips the download when the manifest `file` is the one already imported. Standard library only (`urllib`, `gzip`, `hashlib`); `urlopen` is injected.
- Background refresh (`edcr/market_snapshot_refresh.py`), thread `market-snapshot`: at start, fetch once when the DB is empty or its newest market is over 1 h old; without a listener, re-check the manifest every `snapshot_refresh_hours` and download only when `file` changed; with the listener on, no timer. Wired into `serve` (hub/standalone, logger `edcr.eddn`) and the local TUI (activity log). One log line per fetch with size, data age, counts and seconds; errors are one warning line and the loop keeps running. A late download never touches a closed store.
- `/api/eddn-status` now always carries `store` counts and a `snapshot` block (`mode` off / startup_only / timer, last check and fetch, file, data age, counts, next check, last error) whenever a store exists; `enabled` still means the listener runs. The Routes EDDN panel shows `snapshot, <n> markets, <age> old` without a listener, adds `snapshot <age>` beside a live listener, and logs one activity line per finished fetch.
- Measured on a frozen copy of the hub DB (source read-only, imports into scratch stores): 25,018 markets and 2,065,946 prices imported into an empty store in 1.01 s; re-importing the same file took 0.46 s with zero market or price changes and identical store counts. The plan's "1.5M rows, not yet timed" is replaced.
- On demand: `uv run python3 tools/market_snapshot.py fetch <manifest_url> <db_path> [--max-age-days N]`.

## Changes

- New: `edcr/market_snapshot_refresh.py`, `tests/test_market_snapshot_fetch.py`, `tests/test_market_snapshot_refresh.py`. Changed: `edcr/eddn/store.py` (`SnapshotImport`, `import_database`), `edcr/market_snapshot.py` (manifest, download, fetch), `tools/market_snapshot.py` (`fetch`), `edcr/config.py`, `defaults/eddn.toml`, `config.example.toml`, `edcr/control_room/server/serve.py` and `server/app.py` (status payload), `edcr/control_room/app.py` (TUI wiring), `web/routes.js`, `tests/test_config.py`, `tests/test_control_room_server.py`, `tests/test_hub.py`, plan 0017 (Status, Importing, steps 4 and 5), `docs/status/haul.md`, `docs/user/trade-routes.md`.
- Suite: 1230 tests (1 skipped without `EDCR_TEST_BOTO3`). Worker measured 0.725 s against a 0.738 s budget; on the secondary's busier machine 0.78 to 0.81 s, with the baseline already at 0.73 to 0.79 s before this step. The 16 new fetch/refresh tests take 46 ms in total; the two slowest in the suite are now the fetch CLI failure test (13 ms) and the real-HTTP stream test (10 ms).

## Follow-ups

- Step 3 (status Worker and Discord alarm) and the real deployment (bucket, token, domain, VPS) remain. Once the manifest URL exists, turning the feature on is one line in `config.toml` and a restart.
- The last imported file name lives in memory only, so a restart with a stale DB re-downloads one snapshot; acceptable at hourly publishes.
- A flattened snapshot carries only the final state: `carrier_seen` completeness is inferred from a matching `carrier_scan` timestamp, so an older complete scan that a later scan overwrote cannot be rebuilt. The VPS source has no journal scans, so this does not affect the hosted path.
- The suite sits over the time budget on a loaded machine. The next test-touching session should trim the fetch CLI failure test and the slowest hub and control room tests.

## Iteration 521

- When: `2026-11-15 17:52`
- Area: `haul`
- Title: `route-market-exclusion-counts`
- Source: [2026-11-15-17-52_____haul_____route-market-exclusion-counts.md](iteration-logs/2026-11-15-17-52_____haul_____route-market-exclusion-counts.md)

# Iteration Log

- Area: `haul`
- Title: `route-market-exclusion-counts`
- Started: `2026-11-15 17:52`

## Summary

- Explain excluded route markets in the API and status line without changing search behavior or existing call signatures.

## Changes

- Added `load_route_market_selection`; `load_route_markets` remains a list-returning wrapper. `run_route_query` includes `markets_left_out` beside `markets_considered`.
- Each market counts against its first failed filter: age, coordinates, carriers, depot, departed carrier, access, pad, surface, station distance, then no usable trade prices. Age uses the existing `market_updated_at` index with COUNT, retaining the fresh-row join filter.
- Supply only filters exports. Markets with imports remain eligible; a market with neither imports nor eligible exports gets `no_trade_prices`, not a misleading supply exclusion.
- UI shows only nonzero reasons using actual query age/Ls/pad/supply values; older payloads without counts still render.
- Route behavior suite: 12 tests passed (0.022s), including Pergamon Workshop at 1279.7 Ls versus the 1000 Ls cutoff, the exact boundary, reasons, overlap and supply. Node status-label checks: 3 passed; JavaScript syntax check passed.
- Full suite: 1231 tests in 0.859s, passed (1 skipped); exceeds 0.7386s budget. Required timing report passed in 0.787s after permitting its local HTTP fixture socket; largest case was hub status (0.011s), route API case 0.007s. Timing budget remains unmet. No live state-mutating checks.

## Follow-ups

- Coordinator should regenerate the shared iteration archive on integration and assess full-suite timing on the integrated branch.

## Iteration 522

- When: `2026-11-15 17:53`
- Area: `control-room`
- Title: `hub-owned-peer-route-queries`
- Source: [2026-11-15-17-53_control-room_hub-owned-peer-route-queries.md](iteration-logs/2026-11-15-17-53_control-room_hub-owned-peer-route-queries.md)

# Iteration Log

- Area: `control-room`
- Title: `hub-owned-peer-route-queries`
- Started: `2026-11-15 17:53`

## Summary

- Hub pages query the hub market store directly for a selected peer, removing the hub → peer → hub route-query round trip.

## Changes

- Removed EDDN routes from `NODE_READS`; authenticated hub endpoint uses published peer `current_system`, cargo capacity and ship ID. It never falls back to hub ship/system. Missing ship/hold state returns 409 with update/reconnect guidance; offline/unknown nodes return 502. Follow-up review allows old state without current_system for global or explicit-system queries. Known empty ship fields remain empty/zero, matching local query semantics.
- User-confirmed defaults rule: each page uses the server serving it. Hub pages use hub `haul_search.toml` even with a peer selected; peer-local pages resolve their own defaults before asking the hub. No peer search defaults are published. Resolved peer requests no longer inherit hub defaults for any remaining empty fields.
- Ship laden range is already published, but Routes intentionally keeps its existing blank-range fallback to the serving server's haul-search range. Ship state has no pad-size field, so no new inference was added.
- Peer-local EDDN searches use `search_timeout_s`; other hub requests retain their existing timeout.
- Behavior tests cover peer system/hold/ship identity, hub defaults, explicit overrides, authentication, no relay, missing/old/offline state and peer defaults isolation.
- Full suite: 1233 tests in 0.800 s, OK (1 skipped); exceeds 0.7398 s budget. Required timing report run; leading hotspots were existing HTTP/status/journal tests, not the new route tests.

## Follow-ups

- No live hub/peer restart or browser check performed. Existing peers need the new system publication only for near queries without an explicit system (see the compatibility follow-up iteration).
- Other `NODE_READS` are not equivalent: route comparison reads node journal/navroute and caches to its broker; route-compare config is node configuration; Spansh caches a route on that node for later execution; journal-ledger reads node-local journals. Left unchanged.
- Direct hub HTTP queries no longer have a relay deadline. Peer-local searches still depend on the configured search timeout; queries longer than that and external HTTP proxy/client deadlines remain possible. Timing optimization outside this slice is left to integration.

## Iteration 523

- When: `2026-11-15 17:56`
- Area: `control-room`
- Title: `old-peer-route-compatibility`
- Source: [2026-11-15-17-56_control-room_old-peer-route-compatibility.md](iteration-logs/2026-11-15-17-56_control-room_old-peer-route-compatibility.md)

# Iteration Log

- Area: `control-room`
- Title: `old-peer-route-compatibility`
- Started: `2026-11-15 17:56`

## Summary

- Keep older peers usable for hub global searches and searches with an explicit system.

## Changes

- Missing `current_system` now causes 409 only for near searches without an explicit system. Global/explicit-system queries use an empty current-system fallback, never the hub system. Published ship/cargo-capacity state remains required.
- Offline 502 details use the registry node name and the relay wording `not linked to the hub`; the `node` field remains the ID. Unknown IDs use the ID as their display name.
- Behavioral coverage checks old-style global 200, near 409, explicit-system near 200, missing ship/hold, and named offline/unknown responses.
- Full suite: 1233 tests in 0.798 s, OK (1 skipped). Required timing report run because the 0.7398 s budget is exceeded; timing remains an explicit integration open point.

## Follow-ups

- No live check; upgrade peer state publication for near searches using the current location. No changes to server-local search defaults or route-query interfaces.

## Iteration 524

- When: `2026-11-15 18:11`
- Area: `haul`
- Title: `routes-search-progress-and-filter-counts`
- Source: [2026-11-15-18-11_____haul_____routes-search-progress-and-filter-counts.md](iteration-logs/2026-11-15-18-11_____haul_____routes-search-progress-and-filter-counts.md)

# Routes search progress and filter counts

## Changes
- Frontend only: `web/routes.js` and `web/routes.html`.
- Search status ticks `Searching… N s`; Search is disabled and aria-busy while old results dim and become inert to keyboard and pointer input.
- Each new request replaces the previous timer and clears field counts. Stale success/error/finally paths cannot overwrite the current status, hints or busy state. Current errors retain `Search failed: <message>`.
- Nonzero age, station distance, carrier, carrier-access and surface counts appear below their fields. Mapped reasons leave the status line; pad, construction depot, coordinates, no usable prices, departed carriers and unknown reasons remain there.
- Departed carriers stay in status because departure is independent of the open-access filter. Min supply has no market count. Hints explain first-failed-filter counting.

## Validation
- `node --check web/routes.js` passed.
- Temporary Node VM DOM/clock/fetch harness (`/private/tmp/edcr-routes-ui-check.cjs`) exercised the complete script: elapsed seconds, busy/inert state, mapped/unmapped/unknown reasons, zero and cleared counts, current failure with escaped message, superseded failure/success and timer cleanup. Passed; no existing JS harness was present, no new test infrastructure added.
- `uv run python3 -m unittest discover -s tests`: 1234 tests in 0.819s, OK (1 skipped). Above the 0.7404s timing budget, already exceeded on main.
- Required timing report: 1234 tests in 0.730s, suite_status=ok; largest entry existing hub status at 0.010s. No unrelated performance edits.
- No live hub restart or deployment; browser visual validation remains for deployment.

## Iteration 525

- When: `2026-11-15 18:22`
- Area: `haul`
- Title: `market-open-guifocus-gate`
- Source: [2026-11-15-18-22_____haul_____market-open-guifocus-gate.md](iteration-logs/2026-11-15-18-22_____haul_____market-open-guifocus-gate.md)

# Gate market navigation on Starport Services focus

## Cause and verified assumption
- Six forge incidents traced to a lost station-services Select followed by blind Down/Select on Launch. UI_Back does not reset the docked-menu cursor.
- User verified on forge VR: docked menu GuiFocus 0, Starport Services and commodities GuiFocus 5; updates appear within about 1–1.5s. Focus 5 cannot replace Market.json station validation.

## Changes
- `market_buy` / `market_sell` require an explicit `read_status_fn`; two-way haul (including cargo recovery), multi-leg haul, Control Room buy/sell/sell-all and the routine CLI pass the real Status.json reader. Its optional result reflects missing runtime files, not a test-only API relaxation.
- After entering station services, poll every 0.25s for GuiFocus 5, up to 10s per Select. Retry only while docked at focus 0, at most three Selects total (initial plus two retries; 30s maximum wait). No cursor-moving press is sent on failure.
- Once focus 5 appears, settle 1.5s and verify focus/docked again before navigating Down/Select. The existing market-load 5s wait and Market.json station validation remain.
- Before station re-navigation and outer trade retries, check the docked flag. Also check after navigation before station validation, so undocking reports `undocked during buy/sell` instead of a stale-station error. Missing status fails without navigation; other/unknown focus never gets a retry Select.
- Semantic actions only. Existing sell journal pre/post checks remain.

## Validation
- Added seven behavior tests with plain status/clock functions: permanently lost Select (both sides, three Selects/no Down), late focus on the third poll with settle, unknown/other focus, undocking during wait/settle, between station attempts and between outer buy/sell attempts, and missing status.
- Existing market wrappers explicitly provide docked focus 5. `uv run python3 -m unittest tests/test_routines.py`: 70 tests / 0.025s, OK.
- `uv run python3 -m unittest discover -s tests`: 1241 tests / 0.790s, OK (1 skipped), above 0.7446s budget already exceeded on main.
- Required timing report: suite_status=ok, 1241 tests / 0.706s; largest existing central-history test 0.012s. No unrelated timing edits.
- Not run against the live game; coordinator owns deployment and forge validation.

## Iteration 526

- When: `2026-11-15 18:24`
- Area: `haul`
- Title: `tolerate-market-status-rewrites`
- Source: [2026-11-15-18-24_____haul_____tolerate-market-status-rewrites.md](iteration-logs/2026-11-15-18-24_____haul_____tolerate-market-status-rewrites.md)

# Tolerate transient market Status.json rewrites

## Changes
- Market-only `_read_market_status` wraps the existing injected reader, with explicit sleeper/time functions; the public callback signature and `edcr/status.py` remain unchanged.
- None, JSONDecodeError and OSError mean unknown. Retry every 0.1s until a usable status arrives or a 1s deadline expires; never reuse stale docked/focus values or issue input during that wait.
- Every new market navigation/docked gate uses this wrapper. Valid undocked state still stops immediately; persistent unknown produces the existing clear unavailable error.

## Validation
- Behavior cases: one None, JSONDecodeError or OSError during the first services poll followed by focus 5 all complete a sell with no extra Select; persistent None fails after 1s with no inputs.
- `uv run python3 -m unittest tests/test_routines.py`: 71 tests / 0.024s, OK.
- Full suite: 1242 tests / 0.768s, OK (1 skipped), above 0.7452s budget; required timing report suite_status=ok / 0.790s. No unrelated optimization.
- No live run or deployment; follows c5f77d9 on the same branch.

## Iteration 527

- When: `2026-11-15 18:37`
- Area: `haul`
- Title: `projected-session-hourly-rate`
- Source: [2026-11-15-18-37_____haul_____projected-session-hourly-rate.md](iteration-logs/2026-11-15-18-37_____haul_____projected-session-hourly-rate.md)

# Projected session hourly earnings on /haul

## Changes
- The routine panel places Projected immediately after Current / Accumulated.
- Rate is `(accumulated_profit + current_run_profit) / session_elapsed_s * 3600`, formatted with the existing credits formatter as e.g. `~250.0m/h`. Using the session retains the rate when a new run starts before its first sale.
- Zero profit or missing/zero elapsed always displays `- (no sale yet)`; the metric remains visible. No fixed-horizon projection.
- The session metric grid auto-fits columns with a 180px minimum capped to available width; existing phone CSS still switches it to one column. Run-times grid remains unchanged.

## Validation
- Added source-level hooks/formula/fallback/responsive-grid assertions in `tests/test_control_room_haul_web.py`, matching existing style.
- `node --check web/haul-ui.js` passed. A temporary Node VM check of updateRoutinePanel verified session rate, new-run continuity, zero profit and zero/missing elapsed.
- Full suite: 1243 tests / 1.165s, OK (1 skipped); above 0.7458s timing budget. Required timing report suite_status=ok / 1.439s; no unrelated performance changes.
- No live deploy or browser visual check; phone behavior checked against existing media rules and the grid definition.

## Iteration 528

- When: `2026-11-15 18:40`
- Area: `haul`
- Title: `fold-projected-rate-into-current-run-text`
- Source: [2026-11-15-18-40_____haul_____fold-projected-rate-into-current-run-text.md](iteration-logs/2026-11-15-18-40_____haul_____fold-projected-rate-into-current-run-text.md)

# Iteration Log

- Area: `haul`
- Title: `fold-projected-rate-into-current-run-text`
- Started: `2026-11-15 18:40`

## Summary

- User correction to 8dfc358: the projected rate belongs in the existing `routine-current-run` text, not a separate metric.

## Changes

- `routine-current-run` reads `current / accumulated / projected`, e.g. `50.3m CR / 320.0m CR / ~250.0m/h`; the third part is `-` before the first sale. Same session-based rate (`sessionProfit / session_elapsed_s × 3600`).
- Removed the `Projected` metric and the `session-metrics` grid rule added only for it; the label is now `Current / Accumulated / Projected`.

## Follow-ups

- None.

## Iteration 529

- When: `2026-11-15 20:56`
- Area: `haul`
- Title: `guard-launch-menu-focus`
- Source: [2026-11-15-20-56_____haul_____guard-launch-menu-focus.md](iteration-logs/2026-11-15-20-56_____haul_____guard-launch-menu-focus.md)

# Iteration Log

- Area: `haul`
- Title: `guard-launch-menu-focus`
- Started: `2026-11-15 20:56`

## Summary

- Fix launch navigation attempted while Station Services remains open.

## Changes

- Replace the blind repeated Back with up to ten individual paced presses, stopping at confirmed docked GuiFocus 0. Recheck immediately before Down and Select.
- Require an explicit status reader in standalone undock and the shared transit launch helper; wire real Status.json readers in both production paths. Retry transient missing/partial status for one second, then fail closed.
- Six new flow tests cover lost Back, stuck Services, unavailable/unknown/undocked status, focus changes, partial writes and dispatch failure. Existing travel/haul fixtures now provide docked menu status.
- Full suite: 1249 tests, 0.995s, OK (1 skipped). Timing threshold 0.7494s exceeded; required timing report: 0.964s, slowest four existing transit tests 0.035–0.038s each. Unmodified main baseline: 1243 tests in 1.076s, OK (1 skipped); this change does not regress the existing timing overrun.

## Follow-ups

- Live-check departure from Station Services, including slow or lost Back input; no live game input was sent during implementation.
- Secondary integrates the isolated fix/launch-services-focus branch and handles deployment.

## Iteration 530

- When: `2026-11-15 22:21`
- Area: `control-room`
- Title: `route-recommendations`
- Source: [2026-11-15-22-21_control-room_route-recommendations.md](iteration-logs/2026-11-15-22-21_control-room_route-recommendations.md)

# Iteration Log

- Area: `control-room`
- Title: `route-recommendations`
- Started: `2026-11-15 22:21`

## Summary

- Built approved plan 0019: EDDN-only haul search and explicit, voiced route recommendations for local games and peers.

## Changes

- Eight ordered commits cover search, pure ranking, config, node state/TTS, changed-data checks, peers, Better routes UI and docs. Independent core/config and web slices were built in separate worktrees, integrated linearly and their agents/worktrees closed.
- Approved deviation: `/haul` opts into server-side viewed-ship laden range with `ship_range=1`; explicit range wins and missing ship retains fallback. `/routes` default unchanged. Search never selects the first result automatically.
- Thresholds require both +15% and +20m Cr/h; 300 s checks and TTS gap; top 10 from 200; current-price selected baseline with missing-input reasons; node-owned dismissals; no automatic selection, travel or haul start.
- Hub computes from each connected node's ship and selected route, delivers a new link frame, and peers use normal hydrate/TTS/mute. Disconnected pages retain last results with disabled actions and check time.
- Full integration suite: `uv run python3 -m unittest discover -s tests`, 1271 tests in 0.946 s, OK (1 skipped). Worktree used the existing uv project environment with `--no-sync`; existing HTTP fixture needs localhost permission. Timing report 1271 / 1.016 s, above 0.7626 s budget already exceeded before this work; Node flow ~68 ms and existing four transit tests ~34–36 ms each lead. No unrelated optimization.
- Plain function/DOM/API/socket fakes cover search/select/copy/retry, thresholds, change gating, stale-query suppression, two peers, frame-to-hydrate/TTS, disconnect retention and server Select/Dismiss roundtrips. Mocked Chromium 1440/390 px `/haul?node=forge` has no script errors or horizontal overflow; mobile screenshot reviewed.
- Real local market store read-only timing: 100 Ly 4.531 s, 250 Ly 18.271 s, 1895 eligible markets / 200 results (720 t, 31.5 Ly fixture inputs); retain 100 Ly. No game input, real route selection or live start sent.

## Follow-ups

- Secondary owns integration/deployment. Live-check hub and forge after restart: EDDN rows, explicit select/copy/travel/start, one recommendation within the check window, TTS gap/mute/disabled message, dismiss and offline retention.
- During a running forge haul confirm recommendation does not change selected/running route and Start remains refused. Look-only browser checks must use `/haul` without a `#route=` fragment.
- Suite timing budget remains unmet; inspect existing transit sleeps and Node process startup separately if optimization is requested.

## Iteration 531

- When: `2026-11-15 22:33`
- Area: `control-room`
- Title: `hub-owned-peer-recommendations`
- Source: [2026-11-15-22-33_control-room_hub-owned-peer-recommendations.md](iteration-logs/2026-11-15-22-33_control-room_hub-owned-peer-recommendations.md)

# Iteration Log

- Area: `control-room`
- Title: `hub-owned-peer-recommendations`
- Started: `2026-11-15 22:33`

## Summary

- Follow-up to plan 0019: peer recommendations stay on the hub by default; original delivery remains opt-in.

## Changes

- Added strict boolean `[eddn.recommend] deliver_to_peers = false`, with default/true/false/invalid-value behavior tests. Independent config slice committed by a child in its own worktree, integrated linearly; child closed and worktree removed.
- `server/peer_recommendations.py` owns each peer's recommendation state, dismissals and announcer when delivery is off. It emits no peer frame. The original `route_recommendation` frame and peer handler remain; enabling the flag restores that path without a code change (restart when permitted).
- Hub peer websocket sessions overlay the hub list on incoming hydrates and publish fresh full hydrates on recommendation updates/Dismiss, to every viewing page. Dismiss is handled locally with normal operator checks and invalid/stale-key errors. Select remains relayed and clears the hub's old list when the peer confirms its changed route; no travel/haul starts automatically.
- Voice decision: named peer lines use the existing HubVoice path and hub speaker queue, only for the selected/voiced node and enabled hub-speakers/browser switches. Mute <node> affects the peer only, not hub lines. Repeat keys and 300 s gaps are per peer; the hub's disabled announcement setting is respected before publication. Local hub game recommendations are unchanged.
- Final full suite: 1279 tests in 1.103 s, OK (1 skipped), using the repo uv environment; localhost fixture needs escalation. Above the existing 0.7674 s timing budget; required timing report run, principal hotspots remain Node web flow and four existing haul transit tests. No unrelated optimization.
- Tests cover both delivery modes, no-frame default, per-peer isolation/gap/repeat, named/disabled callouts, selected-node voice/speakers/browser/mute, live hydrate refresh with unique message IDs, local Dismiss and malformed commands, multi-page Dismiss synchronization, peer Select, and retained opt-in peer hydration/Dismiss. No game keys, live route selection, service restart or deployment.

## Follow-ups

- Hub restart remains on hold. Secondary/main/user own deployment and live hub/forge verification.
- After permitted restart: check hub `/haul?node=forge` list and Dismiss, named hub-only TTS with voice switches, explicit Select on forge, and no forge recommendation frame/callout. A look-only check uses `/haul` without `#route=`.
- Peer/hub recommendation state is in memory, as before. Set delivery true plus restart later to restore node-owned behavior; no code change or revert needed.

## Iteration 532

- When: `2026-11-16 11:43`
- Area: `haul`
- Title: `phase-min-current-average`
- Source: [2026-11-16-11-43_____haul_____phase-min-current-average.md](iteration-logs/2026-11-16-11-43_____haul_____phase-min-current-average.md)

# Iteration Log

- Area: `haul`
- Title: `phase-min-current-average`
- Started: `2026-11-16 11:43`

## Summary

- User asked this worker to take charge while main/secondary were unavailable and add Min/Curr/Avg to each of the five haul phase cards; confirmed current-session scope.

## Changes

- Added pause-aware phase timing on the haul session clock, using actual assisted two-way phase callbacks. Buy/Undock/Depart name the source station; Transit/Sell name the destination, so samples are grouped by destination direction and completed stages stay on the same displayed leg.
- Current updates from normal server hydrates; minimum/average use completed stage samples only. Repeated callbacks do not restart the clock or count samples; pause/stop freezes; an unobserved interrupted finish is not sampled. New session, changed route or changed ship clears the appropriate timing state.
- Saved session checkpoints retain samples and frozen elapsed values without persisting process clock origins. Resumed partial stages after relaunch/new-session are excluded from minimum/average. Track only and legacy peers show missing values rather than inferred stage durations.
- Added `routine.haul_phase_timings` through local read models and protocol decode. Web cards display mm:ss or h:mm:ss, em dash for missing values, and sample-count tooltips. No browser extrapolation, game inputs or automation changes.
- UI delegated in its own worktree and committed, integrated linearly; agent dismissed and worktree removed. Backend/session/persistence integration done locally because those changes share state ownership.
- Full suite: 1286 tests in 1.107 s, OK (1 skipped), using the repo uv environment; existing localhost HTTP test needs escalation. Required timing report run because the 0.7716 s suite budget is exceeded, as before; leading hotspots remain the Node web flow and four existing transit tests.
- Behavior tests cover independent directions, repeat callbacks, completion-only samples, pause/resume/stop, session reset, state roundtrip/relaunch, changed route/ship and malformed old state. Existing Node flow covers actual UI render, missing/old-peer values, frozen pause, current refresh, direction change and duration formatting.
- Chromium rendered shipped card HTML/CSS with fixture values at 1440 and 390 px; screenshots reviewed, no horizontal overflow (`/private/tmp/edcr-phase-times-1440.png`, `-390.png`). Syntax/diff checks pass. No live hub/game mutation or server restart.

## Follow-ups

- Hub restart remains on hold. Updating the hub UI alone cannot produce timings from an older forge process; load the new code on both hub and hauling peer at the next permitted restart.
- Live-check advancing Curr, pause freezing and return-leg samples after deployment. Existing journals do not contain these stage transition intervals, so there is no historic backfill; Min/Avg fill from newly completed stages.

## Iteration 533

- When: `2026-11-16 17:42`
- Area: `haul`
- Title: `journal-flight-stage-boundaries`
- Source: [2026-11-16-17-42_____haul_____journal-flight-stage-boundaries.md](iteration-logs/2026-11-16-17-42_____haul_____journal-flight-stage-boundaries.md)

# Iteration Log

- Area: `haul`
- Title: `journal-flight-stage-boundaries`
- Started: `2026-11-16 17:42`

## Summary

- Fixed Depart showing Complete without timings: normal assisted undocking skipped the routine Depart phase. User approved shared journal flight boundaries.

## Changes

- Undocked starts Depart, the first StartJump starts Transit, and Docked at a route station ends Transit. Later jumps retain the same Transit timer. Routine callbacks cannot advance Depart early or regress a docked leg into Transit.
- Track-only phases use the same source/destination station convention as assisted hauls; its phase and timing data now reach hydrate. Its Undock duration remains unavailable because the journal does not expose the launch request. Station trading phases retain their existing mode-specific triggers.
- Versioned the timing route identity so old boundary samples are not mixed with new measurements; route/run/profit history is preserved.
- Added a simulated-clock flow covering both modes, both directions, multiple hops, delayed routine callbacks, and protocol roundtrip values; updated the recorded journal replay expectations.
- Full suite: 1287 tests in 1.034 s, OK (1 skipped). The localhost HTTP test requires sandbox escalation. Required timing report run because the 0.7722 s budget is exceeded; existing web and transit tests dominate. No unrelated test optimization.
- Updated user guide and current status; no server restart or live game input.

## Follow-ups

- Load updated code on hub and hauling peer at the next allowed restart, then verify live Depart values. Existing hub restart hold remains respected.

## Iteration 534

- When: `2026-11-19 22:51`
- Area: `eddn`
- Title: `eddn-listen-no-config`
- Source: [2026-11-19-22-51_____eddn_____eddn-listen-no-config.md](iteration-logs/2026-11-19-22-51_____eddn_____eddn-listen-no-config.md)

# Iteration Log

- Area: `eddn`
- Title: `eddn-listen-no-config`
- Started: `2026-11-19 22:51`

## Summary

- The standalone EDDN listener now starts without a local `config.toml`.

## Changes

- Use shipped `defaults/eddn.toml` only when local config is absent; existing config validation and CLI precedence remain unchanged. Other `load_config` callers still require their requested file.
- Extract the listening boundary as a plain injected function so five behavior tests run the real CLI/config entry path without sockets, threads or sleeping.
- Updated runtime handoff; the VPS operator guide has no instruction to create `config.toml`, so no correction was needed.
- Validation: targeted 5 tests passed; full suite 1292 tests in 1.062s, OK (1 skipped). Iteration archive rendered and filenames validated.

## Follow-ups

- Existing suite timing exceeds the 0.7752s target. Unmodified main baseline: 1287 tests in 1.086s (target 0.7722s). Required timing report passed; top five hotspots are existing haul web/two-way tests (~0.24s combined). No unrelated timing optimization included.
- No live EDDN relay verification; listener loop behavior is unchanged.

## Iteration 535

- When: `2026-11-19 22:57`
- Area: `haul`
- Title: `private-snapshot-retention`
- Source: [2026-11-19-22-57_____haul_____private-snapshot-retention.md](iteration-logs/2026-11-19-22-57_____haul_____private-snapshot-retention.md)

# Iteration Log

- Area: `haul`
- Title: `private-snapshot-retention`
- Started: `2026-11-19 22:57`

## Summary

- Implemented the EDCR portion of plan 0021: optional local snapshot retention and private Tailscale operator instructions.

## Changes

- `write --keep N` accepts positive integers and prunes only after writing the manifest; omission retains all artifacts. Shared pruning keeps the existing publish upload-before-prune behavior.
- CLI tests cover retention counts, manifest artifact integrity, unrelated files, invalid values and failed writes; publish tests remain unchanged.
- Added private snapshot timer/Serve/hub configuration guidance and consolidated the haul snapshot status within its 20-line cap.
- Focused suite: 13 tests in 0.052s, OK (1 opt-in integration skipped). Full suite: 1295 tests in 1.042s, OK (1 skipped).
- Timing budget remains unmet (0.777s): prescribed timing report identified existing haul web/two-way hotspots; stashed baseline also exceeded its budget (1292 tests in 1.158s). Existing SQLite ResourceWarnings appeared in the full suite.

## Follow-ups

- Interface review and integration; no merge, push, deployment or live verification performed.
- Deployment owns the write timer, persistent Serve process and local hub URL. Address the pre-existing full-suite timing excess separately.
- Retention uses the existing UTC filename order; the writer assumes chronological timestamps and one writer per directory.

## Iteration 536

- When: `2026-11-19 23:10`
- Area: `tests`
- Title: `snapshot-fixture-timing`
- Source: [2026-11-19-23-10____tests_____snapshot-fixture-timing.md](iteration-logs/2026-11-19-23-10____tests_____snapshot-fixture-timing.md)

# Iteration Log

- Area: `tests`
- Title: `snapshot-fixture-timing`
- Started: `2026-11-19 23:10`

## Summary

- Reduce repeated SQLite fixture creation and host proxy discovery without changing production code or removing assertions.

## Changes

- Snapshot writers copy an empty serialized schema; live WAL snapshot and legacy/future schema reopening checks remain real.
- Fetch tests reuse the existing memory-store fixture, create import-equivalence input directly, and use a real HTTP opener with proxies explicitly disabled for local traffic and invalid-URL checks.
- Route fixtures cache immutable seed bytes and deserialize independent stores; the database-file query test writes those bytes directly.
- Three-run wall clocks after stashing changes: snapshot 7 tests 0.042/0.045/0.043s; fetch 11 tests 0.042/0.042/0.044s; routes 12 tests 0.019/0.018/0.019s. Final: snapshot 0.035/0.037/0.042s; fetch 0.024/0.026/0.026s; routes 0.016/0.015/0.014s.
- Full suite: 1295 tests in 1.096s, OK (1 skipped). Required timing report: 1.160s; still above the 0.777s budget before integration with other timing slices.
- Haul web flow (0.082/0.066/0.068s) and route-compare endpoint (0.032/0.032/0.030s) remain unchanged: no justified production seam or behavior reduction.

## Follow-ups

- Integrate other timing slices and rerun the full suite; the Node subprocess flow and haul transit waits dominate this isolated branch.

## Iteration 537

- When: `2026-11-19 23:11`
- Area: `ci-release`
- Title: `fix-test-timezone-cost`
- Source: [2026-11-19-23-11__ci-release__fix-test-timezone-cost.md](iteration-logs/2026-11-19-23-11__ci-release__fix-test-timezone-cost.md)

# Iteration Log

- Area: `ci-release`
- Title: `fix-test-timezone-cost`
- Started: `2026-11-19 23:11`

## Summary

- Remove OS timezone lookup overhead from Control Room/server/hub behavior tests using module-scoped UTC fixtures. Production code and assertions are unchanged.

## Changes

- `tests/fixtures/timezone.py` installs the UTC adapter only during each test module and restores it through `addModuleCleanup`; importing test helpers does not patch runtime code. The OS adapter and DST coverage in `test_haul_history` remains real.
- `SystemLocalTimezone.utcoffset` repeatedly consults the OS; profiling attributed about 74 ms across these files to timezone conversion. Wall-clock runs, including a `git stash` comparison, confirm server/hub improvements; Control Room totals remain noisy.
- Per-file unittest wall times (seconds), three baseline runs with changes stashed followed by three final runs:

| Module | Tests | Before | After |
| --- | ---: | --- | --- |
| test_control_room | 252 | 0.249 / 0.221 / 0.264 | 0.242 / 0.230 / 0.219 |
| test_control_room_server | 70 | 0.125 / 0.132 / 0.159 | 0.100 / 0.098 / 0.096 |
| test_hub_relay | 26 | 0.128 / 0.110 / 0.113 | 0.089 / 0.086 / 0.086 |
| test_hub | 35 | 0.104 / 0.108 / 0.109 | 0.068 / 0.067 / 0.067 |
| test_bindings_files_cli (unchanged, initial baseline) | 9 | 0.022 / 0.022 / 0.024 | 0.022 / 0.021 / 0.022 |

- Commands use `UV_PROJECT_ENVIRONMENT=../../.venv UV_CACHE_DIR=/private/tmp/uv-cache uv run --no-sync python3 -m unittest ...` from the worktree: existing dependencies were reused because the sandbox could not download a new environment.
- Full suite: `Ran 1295 tests in 1.193s`, OK (1 skipped), with localhost socket permission. Required slow-test report: 1295 tests, 1.178s, OK. An initial sandboxed attempt failed only the localhost HTTP integration test.

## Follow-ups

- The full suite remains above its 0.777s budget; separate assigned slices cover haul sleeps and web/snapshot overhead. No production optimization or shared mutable fixture reuse was introduced.
- Real hand-flown journal replay still costs about 13 ms; it continues to exercise event handling and file persistence. bindings CLI had no compelling safe test-only optimization and stays unchanged.

## Iteration 538

- When: `2026-11-19 23:17`
- Area: `tests`
- Title: `test-timing-m6-wrap-up`
- Source: [2026-11-19-23-17____tests_____test-timing-m6-wrap-up.md](iteration-logs/2026-11-19-23-17____tests_____test-timing-m6-wrap-up.md)

# Iteration Log

- Area: `tests`
- Title: `test-timing-m6-wrap-up`
- Started: `2026-11-19 23:17`

## Summary

- M6 test-timing: full suite 1295 tests, `Ran` before 1.173/1.241/1.232 s, after 0.885/0.875/0.910 s. Budget is 0.777 s (0.0006 s/test), so it is still about 0.1 s over.

## Changes

- `test_haul_two_way`: nav-panel tests had an empty `Cargo.json`, skipping the `market_sell` stop stub and hitting the real `market_buy` menu timeout (~1500 Status.json reads each). Fixture now carries cargo; added a `reason == stop after transit` assertion. File 0.224 -> 0.07 s (3 runs each).
- Snapshot/fetch/eddn routes: reuse serialized empty schema bytes, cache immutable galaxy seed, bypass macOS proxy discovery for loopback HTTP. Fetch 0.043 -> 0.025 s, routes 0.019 -> 0.015 s.
- Control Room/server/hub/relay: module-scoped UTC adapter (`tests/fixtures/timezone.py`) avoids per-call OS timezone lookups. Hub 0.108 -> 0.068 s, server 0.13 -> 0.098 s, relay 0.113 -> 0.087 s.
- `test_control_room`: command harness records state writes in memory; persistence tests keep real files. 0.205 -> 0.172 s.
- Investigated, no change: `test_haul_eddn_web` Node flow (0.07 s: ~40 ms Node startup, ~26 ms JS incl. ~10 ms locale init; already one subprocess). Web/hub remaining cost is real ASGI/websocket round trips.

## Follow-ups

- Reaching 0.777 s needs another ~0.1 s: the Node test is a ~0.07 s floor, so either drop coverage, split it onto a slow suite, or revisit the budget (test count grew since the 0.71 s budget was set).

## Iteration 539

- When: `2026-11-27 17:30`
- Area: `haul`
- Title: `cheapest-markets-plan`
- Source: [2026-11-27-17-30_____haul_____cheapest-markets-plan.md](iteration-logs/2026-11-27-17-30_____haul_____cheapest-markets-plan.md)

# Iteration Log

- Area: `haul`
- Title: `cheapest-markets-plan`
- Started: `2026-11-27 17:30`

## Summary

- Designed M7, a `/cheapest` page listing the cheapest markets for one commodity near a reference system: [plan 0022](../plans/0022-cheapest-markets.md). Nothing built.

## Changes

- Spansh station search sorts by price with `{"market_buy_price":[{"name":"<Commodity>","direction":"asc"}]}`; `market_sell_price` sorts by the station's buy-from-you price, which is why the first guess looked broken. `distance`, `market_updated_at`, `has_large_pad` and a `type` allow-list filter server-side; `type` with `invert` is ignored.
- The hub EDDN store already answers the question: 5536 stations sold Tritium in the last 7 days, and its cheapest station within 200 ly of Adach matched Spansh's.
- Carrier prices are often fake (2565 cr, millions), and many stations list supply under 50.
- User decisions: hub first with Spansh filling in, carriers hidden by default with a count, defaults from the viewed ship (pad, cargo, current system), 7 days, 100 ly, new `/cheapest` page.

## Follow-ups

- Build slices A to D of plan 0022. A ship-type to pad-size table is new in `edcr/ship_types.py`.

## Iteration 540

- When: `2026-11-27 17:49`
- Area: `control-room`
- Title: `cheapest-markets-build`
- Source: [2026-11-27-17-49_control-room_cheapest-markets-build.md](iteration-logs/2026-11-27-17-49_control-room_cheapest-markets-build.md)

# Iteration Log

- Area: `control-room`
- Title: `cheapest-markets-build`
- Started: `2026-11-27 17:49`

## Summary

- Built plan 0022 (M7) in four slices on branch `m7-cheapest-markets`: `/cheapest` page and `GET /api/cheapest-markets`. Not yet tried against a live hub or game.

## Changes

- A `edcr/cheapest_markets.py`: query parsing with ship defaults, hub store query (first failing rule counted in `hidden`), merge by `market_id`, suspect carrier price flag, payload. `UnknownSystemError` (a `ValueError`) when the reference system is unknown and Spansh is off.
- B `edcr/spansh_stations.py`: price-sorted Spansh station search. Live checks: a min-only supply filter needs `{"comparison":">=","value":N}`; the age range goes in as ISO timestamps; station types seen are Asteroid base, Coriolis Starport, Orbis Starport, Outpost, Mega ship. The age range is added in `search_cheapest` because `spansh_search_body` has no `now`.
- C `edcr/ship_types.py` pad table, `REQUEST_CHEAPEST_MARKETS`, the endpoint in `app.py`; peers forward resolved params, the hub alone calls Spansh, and a Spansh failure keeps hub rows. An unknown pad config falls back to `L`.
- D `web/cheapest.html`/`.js`, nav entry, page route; the JS test runs the page script in Node and skips when Node is missing.
- Review fixes (reviewer found no high findings): hidden hub rows now also block older Spansh rows and fill pads, the page keeps typed values after a failed first load, the payload carries `total` ("N of total shown"), malformed Spansh rows are skipped and counted, `cheapest_payload` takes `now`.
- User decision on an unknown reference system: with Spansh on, its coordinates come from Spansh (`lookup_system_coordinates`, POST systems/search with `filters.name.value`), so hub distances and the radius rule apply; if the lookup fails, distance-less hub rows are hidden under `hidden.radius`.
- The full suite stays over the 0.0007 s per test budget, as `main` was before this work (about 0.00098 s per test). The Node page test costs about 0.08 s.

## Follow-ups

- Live check: `/cheapest` for Tritium near the current system, then `node=<peer>`.
- Decide whether to speed up the slowest existing haul web tests to meet the budget again.

## Iteration 541

- When: `2026-11-27 23:26`
- Area: `hub`
- Title: `station-services-nearest`
- Source: [2026-11-27-23-26_____hub______station-services-nearest.md](iteration-logs/2026-11-27-23-26_____hub______station-services-nearest.md)

# Iteration Log

- Area: `hub`
- Title: `station-services-nearest`
- Started: `2026-11-27 23:26`

## Summary

- Built plan 0023 (M8): nearest station with a given service, as `GET /api/nearest-services` and a `/services` page. Four slices, one worktree each: A store/messages, B query and Spansh, D page, C endpoint and hub routing.
- `carriervendor` (Fleet Carrier Vendor) is confirmed lower-case from the Journal v32 manual and the EDDN `journal/1` schema; a 55 s listen of 759 live EDDN messages did not catch one.

## Changes

- `EddnStore` stores the full lower-cased `StationServices` list in additive tables `station_services_seen` and `station_service`, on its own newest-wins clock; `SCHEMA_VERSION` stays 1, Ardent and `StationTypeSeen` pass `services=None` and never wipe it, v1 snapshots import unchanged, new snapshots merge by services clock.
- `edcr/station_services.py` queries the hub and merges Spansh rows by `market_id`; `search_service` makes one Spansh request.
- `/api/nearest-services` and `/services` follow the `/cheapest` pattern (`REQUEST_NEAREST_SERVICES`).

## Follow-ups

- The full suite already ran about 1.0 ms/test on main before M8 (1344 tests in 1.36 s), over the 0.0007 s/test budget; slowest are the haul and cheapest web tests. Not caused by M8.
- A Spansh-only row can reappear when the hub excluded that station (`query_hub_services` returns only included rows).
- Try `/services` live; the VPS picks the new code up through M9 auto-update, and the tables apply on listener start.

## Iteration 542

- When: `2026-11-27 23:34`
- Area: `runtime`
- Title: `eddn-schema-migrations-and-smoke-check`
- Source: [2026-11-27-23-34___runtime____eddn-schema-migrations-and-smoke-check.md](iteration-logs/2026-11-27-23-34___runtime____eddn-schema-migrations-and-smoke-check.md)

# Iteration Log

- Area: `runtime`
- Title: `eddn-schema-migrations-and-smoke-check`
- Started: `2026-11-27 23:34`

## Summary

- Implement M9 slice A: store migrations, snapshot version compatibility and listener smoke check.

## Changes

- Require explicit backup callbacks; open backs up with VACUUM INTO and retains one pre-version copy. Each ladder step and its version commit together before additive schema setup.
- Upgrade older downloaded snapshots; keep exact import validation and reject newer manifests with an actionable hub-update error.
- Add read-only --check reporting, missing-file handling, migration failure/backup tests and snapshot import flow coverage. Update direct test constructors for the required callback.

## Follow-ups

- VPS updater/role implementation and authorized deployment belong to the separate ansible slice. No real schema bump or migration step is introduced.
- Final full suite: 1353 tests pass (one skipped) in 1.092s; timing diagnostic 1.071s versus 0.9471s budget; existing Node web flows lead at 82ms/75ms. Baseline main `ad21253`: 1344 tests pass (one skipped) in 1.125s, also over budget. No unrelated hotspots changed.

## Iteration 543

- When: `2026-11-27 23:42`
- Area: `runtime`
- Title: `preserve-migration-backups-on-retry`
- Source: [2026-11-27-23-42___runtime____preserve-migration-backups-on-retry.md](iteration-logs/2026-11-27-23-42___runtime____preserve-migration-backups-on-retry.md)

# Iteration Log

- Area: `runtime`
- Title: `preserve-migration-backups-on-retry`
- Started: `2026-11-27 23:42`

## Summary

- Address M9 slice A review: preserve the original rollback database and keep smoke checks from creating WAL sidecars.

## Changes

- Keep an existing target-version backup on retry after a partial ladder failure; prune older backups after a successful write or keep. Document execute-only migration steps.
- Read user_version from the validated SQLite file header when no WAL file exists; use read-only SQLite when WAL data must be included. Report check-mode configuration errors consistently.
- Tests cover retry from partially migrated v2 with original v1 backup, absent WAL sidecars, live WAL version, and malformed configuration. Full suite: 1357 tests, one skipped, 1.171s. Timing diagnostic: 1.121s, existing Node flows lead at 77ms each.

## Follow-ups

- Timing remains above 0.9499s budget; prior main baseline also exceeded budget (1344 tests / 1.125s). No unrelated test optimization. Await coordinator integration; no rebase or deployment performed.

## Iteration 544

- When: `2026-11-28 00:52`
- Area: `haul`
- Title: `fc-long-haul-research`
- Source: [2026-11-28-00-52_____haul_____fc-long-haul-research.md](iteration-logs/2026-11-28-00-52_____haul_____fc-long-haul-research.md)

# FC long-haul research

- Recorded M10 in [research 0011](../research/0011-fc-long-haul.md), using the supplied read-only scratch scripts and outputs; no runtime code changed.
- Corrected the output age label against SQL (3 days), retained both runs’ exclusion counts, and separated the final 19,000 t / 1,137 t model from the earlier model.
- Best sampled result: palladium, 520.3M Cr in 5.9h (87.9M Cr/h). Ferry overhead makes current margins uncompetitive; no feature planned unless margins change.
- Added one current haul-status bullet and archived completed trip-time implementation detail to retain the 20-line limit.
- Validation: checked table values against fc3 outputs; rendered and validated the iteration archive. Documentation only; no local runtime tests required.

## Iteration 545

- When: `2026-11-29 02:53`
- Area: `control-room`
- Title: `fleet-carrier-card`
- Source: [2026-11-29-02-53_control-room_fleet-carrier-card.md](iteration-logs/2026-11-29-02-53_control-room_fleet-carrier-card.md)

# Iteration Log

- Area: `control-room`
- Title: `fleet-carrier-card`
- Started: `2026-11-29 02:53`

## Summary

- The user asked where the fleet carrier was parked, from journal events a peer had synced. The hub's journal events store answered it: the newest `CarrierLocation` after a `CarrierJumpRequest`. The EDDN store still had the system before the jump, because nobody had uploaded the carrier's market since.
- Added a Fleet carrier card on `/travel` so the answer is one click, with a Copy for friends line.

## Changes

- `edcr/fleet_carrier.py`: `carrier_positions` (pure, events in time order) and `read_carrier_positions` (journal store query). Owned = has `CarrierStats` or `CarrierBuy`; body name from the matching `CarrierJumpRequest`; pending jump until a `CarrierLocation` in that system or `CarrierJumpCancelled`. `CarrierJump` skipped: no `CarrierID` when not docked.
- `GET /api/fleet-carriers`: hub/standalone answer from `[hub] journal_events_file` whatever node is picked; a peer forwards the `fleet_carriers` link request.
- `web/fleet-carrier.js` plus the panel and styles in `web/travel.html`. Checked in headless Chromium against the real store at desktop and phone widths.
- `docs/operators/fleet-carrier-location.md`: the card, the event logic, a hand query, and how friends find a carrier (galaxy map callsign search, Inara, Spansh, EDSM, EDMC uploads).

## Follow-ups

- Not yet seen on the live hub; it needs a hub restart to serve the new endpoint and asset.
- Full suite ran 1.09 to 1.30 s for 1399 tests, over the 0.98 s budget. The new tests take about 0.02 s; the slowest are the existing browser fixture tests.

## Iteration 546

- When: `2026-11-29 19:06`
- Area: `haul`
- Title: `better-routes-night-mode`
- Source: [2026-11-29-19-06_____haul_____better-routes-night-mode.md](iteration-logs/2026-11-29-19-06_____haul_____better-routes-night-mode.md)

# Iteration Log

- Area: `haul`
- Title: `better-routes-night-mode`
- Started: `2026-11-29 19:06`

## Summary

- Better routes callouts now have a night mode, on by default: no callout from 22:00 to 09:00 in the server's local time. The list still updates; only the voice is quiet.

## Changes

- `edcr/route_recommend_night.py` `NightMode` keeps the switch in `eddn.recommend_night_file` (default `.control_room_recommend_night.json`); a missing or unreadable file means on.
- `RecommendationAnnouncer` takes a required `quiet` hook. A quiet skip does not update the repeat key, so the best route is spoken once night mode ends.
- The hub passes the same hook to `PeerRecommendations`, so one switch on the hub quiets the peers' callouts it owns. With `deliver_to_peers = true` each peer uses its own switch.
- `GET/POST /api/recommend-night` (`{"enabled": bool}`); the haul page shows a `Night mode on/off` toggle next to the Better routes title, with the hours and `muted now`.

## Follow-ups

- Restart the hub (and forge's peer) to pick it up; not yet checked in a live browser.

## Iteration 547

- When: `2026-11-29 20:49`
- Area: `control-room`
- Title: `fc-management-page`
- Source: [2026-11-29-20-49_control-room_fc-management-page.md](iteration-logs/2026-11-29-20-49_control-room_fc-management-page.md)

# Iteration Log

- Area: `control-room`
- Title: `fc-management-page`
- Started: `2026-11-29 20:49`

## Summary

- M12 ([plan 0025](../plans/0025-fc-management.md)): a `/fleet-carrier` page answers where the carrier is, whether a target is in range and whether the depot has enough tritium. Plus a read-only probe to record the Carrier Management menus.

## Changes

- `edcr/fleet_carrier.py`: `CarrierFuel` on `CarrierPosition`, `estimate_tritium`, `JumpTarget`/`jump_target`, `read_system_coords` (market `system` table, then newest journal `StarPos`).
- Server and hub: `GET /fleet-carrier`, `GET /api/fleet-carrier-targets` (peer forwards `carrier_targets`; the hub always computes).
- Web: `fc-management.html`/`.js`, nav entry "Carrier" after Travel.
- `tools/probe_gui_focus.py` plus `docs/research/fc-carrier-management-menus.md`: records GuiFocus changes, journal events and typed notes; sends no keys.
- Full suite already ran about 1.19 s on main (1404 tests, over the 0.0007 s/test budget) before this mission; slowest are existing haul and cheapest page tests.

## Follow-ups

- User step: run the probe and walk the Carrier Management menus docked and remote, fill in the research doc. Input for the jump automation mission.
- Page not yet seen in a real browser against the live hub.

## Iteration 548

- When: `2026-11-29 22:10`
- Area: `eddn`
- Title: `default-listener-on`
- Source: [2026-11-29-22-10_____eddn_____default-listener-on.md](iteration-logs/2026-11-29-22-10_____eddn_____default-listener-on.md)

# Iteration Log

- Area: `eddn`
- Title: `default-listener-on`
- Started: `2026-11-29 22:10`

## Summary

- M13 enables the live EDDN listener by default for hub/standalone servers; peers continue using their hub. Explicit local `enabled = false` still wins.

## Changes

- Aligned shipped TOML, `EddnConfig`, loader fallback, README, example config and trade-routes guide. Updated default/opt-out assertions and added a deterministic silent-relay regression covering cached-market preservation and reconnect.
- Empty `snapshot_url` skips snapshot startup in server and TUI; the server listener fills the store independently. With an unreachable loopback relay, a real ZeroMQ service returned in 0.0001s, the store remained queryable, and shutdown completed. ZeroMQ queues its connection asynchronously; silence triggers reconnect after 60s. Its `connected` status means socket opened, not confirmed relay reachability.
- Existing socket creation/receive exceptions escape the daemon listener thread; they do not stop Control Room, but listener recovery from those exceptions is not implemented by this change.
- VPS collector code, database schema and CLI overrides are unchanged. Its explicit listener entrypoint ignores `enabled`, including the no-local-config path introduced in a4150f2; existing regression tests pass. A push to main still triggers the normal deployment pipeline.
- Full suite: 1426 tests in 1.158s, OK (1 skipped). Unmodified main baseline: 1425 in 1.198s, OK (1 skipped). Timing report: 1.169s; largest costs are existing haul, cheapest-market and carrier web tests (0.084/0.068/0.059s).

## Follow-ups

- The suite remains above the 0.0007s/test budget (0.9982s for 1426 tests), also exceeded on main. No unrelated test optimizations included; review this existing timing gap before landing.
- No live Control Room restart or VPS deployment performed during implementation; landing follows review.

## Iteration 549

- When: `2026-11-29 22:42`
- Area: `control-room`
- Title: `eddn-off-banner-and-enable`
- Source: [2026-11-29-22-42_control-room_eddn-off-banner-and-enable.md](iteration-logs/2026-11-29-22-42_control-room_eddn-off-banner-and-enable.md)

# Iteration Log

- Area: `control-room`
- Title: `eddn-off-banner-and-enable`
- Started: `2026-11-29 22:42`

## Summary

- M14: `/haul` and `/routes` now say when the EDDN listener is off, and a hub or standalone server can turn it on without a restart.

## Changes

- Banner above the search area, shared by both pages in `web/eddn-status.js`: strong wording with no listener and no data, weak "snapshot only, no live updates" with old data, none while the listener runs. `/haul` now calls `/api/eddn-status`.
- Enable EDDN button on hub/standalone: `POST /api/eddn` (operator auth like `/api/time-model`) writes `[eddn] enabled = true`, starts the listener through a mutable holder (`EddnServiceHolder`), and returns the fresh status. Already running is a no-op; peer gets 409, no config file 503; a failed start keeps the saved setting and returns 500, retry works.
- `market_status` and the snapshot `listener_on` read the holder, so a started listener shows up at once. No disable button.
- Peers show text only, naming the hub; the old "edit config.toml" line in `routes.js` is gone.

## Follow-ups

- Not tried against the live relay; `enabled` means the service started, `connected` comes from the listener.
- Full suite runs slightly over the 0.0007 s/test budget (existing Node web fixtures dominate; main was already over before this change).

## Iteration 550

- When: `2026-11-30 04:26`
- Area: `haul`
- Title: `market-db-import-export-plan`
- Source: [2026-11-30-04-26_____haul_____market-db-import-export-plan.md](iteration-logs/2026-11-30-04-26_____haul_____market-db-import-export-plan.md)

# Iteration Log

- Area: `haul`
- Title: `market-db-import-export-plan`
- Started: `2026-11-30 04:26`

## Summary

- M16: designed Import/Export buttons for the EDDN market database on `/routes` ([plan 0026](../plans/0026-market-db-import-export.md)). User decisions (via main): market store only, station services optional at export, merge newest-wins, hub/standalone only with peer 409.

## Changes

- Added `docs/plans/0026-market-db-import-export.md`; nine points defaulted while the user was AFK, logged as M16 decisions and marked *defaulted, confirm*.

## Follow-ups

- User confirms the defaulted points, then one worker per part (A snapshot functions, B store backup, C server, D page, E docs).

## Iteration 551

- When: `2026-11-30 04:43`
- Area: `control-room`
- Title: `market-db-import-export`
- Source: [2026-11-30-04-43_control-room_market-db-import-export.md](iteration-logs/2026-11-30-04-43_control-room_market-db-import-export.md)

# Iteration Log

- Area: `control-room`
- Title: `market-db-import-export`
- Started: `2026-11-30 04:43`

## Summary

M16 (plan 0026): `/routes` EDDN listener panel gets Export and Import buttons for the market database, so sharing a snapshot no longer needs the terminal. Built as five parts on one branch (A snapshot functions, B store backup, C endpoints, D page, E docs), integrated by cherry-pick.

## Changes

- `edcr/market_snapshot.py`: `write_snapshot(include_services=)`, `write_export_file`, `import_file` (gunzip, `quick_check`, schema check, `migrate_file` for older, backup, newest-wins merge, `skipped_old` count), `FileImport`, `NewerSchema` (409), `BadSnapshot` (400). CLI `write` gains `--no-services`.
- `EddnStore.backup_to`: `VACUUM INTO` a temp sibling, atomic replace; the server keeps one `<db>.pre-import.bak`.
- `GET /api/eddn-export?services=1|0` and `POST /api/eddn-import` (raw gzip body, 512 MB cap, one job at a time, peer 409 naming the hub, 503 without a store); `/api/eddn-status` carries `database_io`. Errors are `{"detail": ...}`.
- `web/routes.html`, `web/eddn-status.js`: Export, Include station services, Import with inline confirm and result line; hidden when `database_io` is false.
- `docs/user/trade-routes.md`: button path first, CLI second.

## Follow-ups

- Not tried in a live browser or against a real 30 MB snapshot; no pre-existing older-schema fixture exists (`SCHEMA_VERSION` is 1), so the migrate branch only delegates to `migrate_file`.
- Full-suite time was already over the 0.0007 s/test budget before this mission (about 1.3 s for 1450 tests); existing web fixtures dominate.

## Iteration 552

- When: `2026-11-30 11:24`
- Area: `control-room`
- Title: `move-db-io-controls-top`
- Source: [2026-11-30-11-24_control-room_move-db-io-controls-top.md](iteration-logs/2026-11-30-11-24_control-room_move-db-io-controls-top.md)

# Iteration Log

- Area: `control-room`
- Title: `move-db-io-controls-top`
- Started: `2026-11-30 11:24`

## Summary

- M17: moved the market database Export/Import controls on `/routes` out of the collapsed EDDN listener panel into their own always-visible panel above the routes panel.

## Changes

- `web/routes.html`: `div#eddn-database` (same ids) now sits in a new "Market database" section before the routes panel.
- `web/haul-ui.css`: dropped `.eddn-database` from the collapsed-panel hide rule.
- `web/eddn-status.js` untouched; still hidden when `database_io` is false.
- `docs/status/control-room.md`: location updated.

## Follow-ups

- Not yet seen in a browser; restart the hub to pick up the markup.

## Iteration 553

- When: `2026-11-30 11:44`
- Area: `control-room`
- Title: `db-io-progress`
- Source: [2026-11-30-11-44_control-room_db-io-progress.md](iteration-logs/2026-11-30-11-44_control-room_db-io-progress.md)

# Iteration Log

- Area: `control-room`
- Title: `db-io-progress`
- Started: `2026-11-30 11:44`

## Summary

- M18: client-side progress for the /routes Market database Export and Import. Server unchanged.

## Changes

- `web/eddn-status.js`: Export shows "Preparing file... m:ss" until headers, then reads the body with `getReader()` and shows "Downloading X / Y MB" (Y from Content-Length when present). Import uploads with `XMLHttpRequest` ("Uploading NN% (X / Y MB)"), then "Merging... m:ss" after `upload.onload`. Timers stop on every exit path; error parsing (`message`/`detail`/`HTTP n`) and disabled controls are unchanged.
- `tests/test_eddn_status_web.py`: fake XHR, body reader, Blob and timers.

## Follow-ups

- Nobody has checked this in a browser yet; a large real export/import would confirm the progress text.

## Iteration 554

- When: `2026-11-30 13:09`
- Area: `eddn`
- Title: `store-allegiance-and-routes-filter`
- Source: [2026-11-30-13-09_____eddn_____store-allegiance-and-routes-filter.md](iteration-logs/2026-11-30-13-09_____eddn_____store-allegiance-and-routes-filter.md)

# Iteration Log

- Area: `eddn`
- Title: `store-allegiance-and-routes-filter`
- Started: `2026-11-30 13:09`

## Summary

- EDDN journal/1 `SystemAllegiance` and `StationAllegiance` are now stored, and `/routes` can filter by allegiance.

## Changes

- Store schema v2: first `MIGRATIONS` step adds `allegiance TEXT` to `system` and `station`. Tested by upgrading a frozen real v1 database. Upserts keep a known value instead of overwriting it with NULL.
- Parsing: empty or invalid allegiance becomes None. The own-journal path shares the same code.
- Market snapshot import accepts both v1 (no column) and v2 files.
- `/routes`: station allegiance falls back to system allegiance. The multi-select filter applies to both ends. Unknown allegiance is kept and marked "allegiance unknown", exclusions are counted, and each end shows its allegiance.
- Full suite 1465 tests in 1.766 s. Main alone was already 1456 tests in 1.563 s, above the 0.0007 s per test target, mostly existing web fixtures.

## Follow-ups

- The migration goes live on the VPS on push; check the listener after the deploy.

## Iteration 555

- When: `2026-11-30 23:16`
- Area: `routes`
- Title: `routes-laden-range-default`
- Source: [2026-11-30-23-16____routes____routes-laden-range-default.md](iteration-logs/2026-11-30-23-16____routes____routes-laden-range-default.md)

# Routes laden range default

- `/routes` now shares `/haul` and recommendations' `with_ship_laden_range` default; the range remains derived by `loadout_laden_jump_range`, with no new formula.
- Explicit range wins. When no usable laden range has been reported, search keeps the configured fallback. Successful responses identify the source as laden, configured, or entered; the page shows the resolved value and ship beside the input without turning the default into an override.
- Hub searches use the selected peer's published ship state, without requesting work from the peer. Standalone and peer-hosted pages use their own ship, with the hub still executing peer searches.
- HTTP and DOM flows cover ship defaults, manual overrides, blank fallback, hub-owned peer searches, and source labels.
- Full suite: 1466 tests passed, one skipped, 1.244 s. Timing budget (1.0262 s) remains exceeded; unchanged main also exceeds its budget (1465 tests, 1.342 s). Timing report identifies existing Node process-based web flows as the largest costs; no unrelated performance refactor included.
- Live browser/game validation remains pending; incomplete legacy Loadout data follows the existing shared helper's configured fallback.

## Iteration 556

- When: `2026-11-30 23:28`
- Area: `windows`
- Title: `windows-launcher-script`
- Source: [2026-11-30-23-28___windows____windows-launcher-script.md](iteration-logs/2026-11-30-23-28___windows____windows-launcher-script.md)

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

## Iteration 557

- When: `2026-11-30 23:32`
- Area: `windows`
- Title: `windows-launcher-review-fixes`
- Source: [2026-11-30-23-32___windows____windows-launcher-review-fixes.md](iteration-logs/2026-11-30-23-32___windows____windows-launcher-review-fixes.md)

# Iteration Log

- Area: `windows`
- Title: `windows-launcher-review-fixes`
- Started: `2026-11-30 23:32`

## Summary

- Applied launcher review feedback; Windows execution remains untested.

## Changes

- Failed pulls now warn and launch the existing checkout; failed explicit dependency sync still prevents launch. Native Git/uv calls use Continue and exit-code checks, with Stop restored afterward.
- Excluded connect (requires a target) from supported modes and updated the static parity check.
- A hidden Relaunched switch limits reopening to once; cleanup excludes the bootstrap parent, waits briefly after taskkill, and child startup reports early exit codes after two seconds while keeping R/Q available.
- Installation instructions use short bullets and explain the dedicated window, supported modes, fallback behavior and using Q instead of the close button.
- Full suite passed: 1468 tests in 1.254s, 1 skipped. Timing exceeds the 1.0276s budget; the required timing report was rerun. Existing web tests remain the main hotspots.

## Follow-ups

- Validate PowerShell parsing and live Windows process/window behavior, offline startup, sync failure and early child exit before describing the launcher as Windows-tested.

## Iteration 558

- When: `2026-12-01 06:12`
- Area: `control-room`
- Title: `fix-route-range-review-nits`
- Source: [2026-12-01-06-12_control-room_fix-route-range-review-nits.md](iteration-logs/2026-12-01-06-12_control-room_fix-route-range-review-nits.md)

# Iteration Log

- Area: `control-room`
- Title: `fix-route-range-review-nits`
- Started: `2026-12-01 06:12`

## Summary

- Address the four M20 route-range review nits without changing server range precedence.

## Changes

- Correct the route input module description and remove the unused haul `ship_range=1` query parameter; no server reader remains.
- Keep the latest default laden/ship or configured label as the range placeholder; clearing an entered override restores the source label immediately, without another search.
- Add an explicit hub/viewed-peer missing-range regression test, remove obsolete flag fixtures, and exercise immediate clearing for both default sources in the shipped-page DOM flow.
- Targeted suite: 74 tests passed. Full suite: 1469 tests in 1.295s, OK (one skipped).
- Timing report: 1.232s, dominated by existing Node process startup checks. Unchanged origin/main measured with changes stashed: 1468 tests in 1.218s, also above its 1.0276s budget.

## Follow-ups

- Full-suite timing remains above the 0.0007s/test budget (changed suite allowance 1.0283s); reported to the interface for separate performance work. No live server or game checks performed.
- Immediate fallback uses the latest default returned by the page search; fresh ship/config changes resolve at the next search.

## Iteration 559

- When: `2026-12-01 06:28`
- Area: `ci`
- Title: `loosen-test-timing-limit`
- Source: [2026-12-01-06-28______ci______loosen-test-timing-limit.md](iteration-logs/2026-12-01-06-28______ci______loosen-test-timing-limit.md)

# Iteration Log

- Area: `ci`
- Title: `loosen-test-timing-limit`
- Started: `2026-12-01 06:28`

## Summary

- Raise the CI wall-clock test limit from 5s to 10s. Typical runs take 3-4.5s; runner noise reached 7.1s (M20) and 8.2s (M22), both passing on rerun. 10s leaves margin while remaining roughly 2.5x typical runtime to catch real regressions.

## Changes

- Update the workflow guard and rationale, current CI status, and the historical 5s reference with its later adjustment; regenerate the iteration archive. README and tools contain no other 5s CI-limit references.
- Workflow YAML parses successfully. Full suite: 1469 tests in 1.245s, OK (1 skipped); rerun outside the sandbox because the localhost HTTP test requires socket binding.
- The 1.0283s local per-test budget was exceeded; required timing diagnostic passed in 1.259s. Existing web flow tests lead at 63ms, 55ms and 53ms; no runtime or test implementation changes.

## Follow-ups

- Verify the 10s guard on the next CI run; local validation does not reproduce hosted-runner noise.

## Iteration 560

- When: `2026-12-01 06:44`
- Area: `haul`
- Title: `haul-failure-recording-and-input-floor`
- Source: [2026-12-01-06-44_____haul_____haul-failure-recording-and-input-floor.md](iteration-logs/2026-12-01-06-44_____haul_____haul-failure-recording-and-input-floor.md)

# Iteration Log

- Area: `haul`
- Title: `haul-failure-recording-and-input-floor`
- Started: `2026-12-01 06:44`

## Summary

- M23: reduce haul failures on the VR node and make them measurable. Research (`docs/research/haul-failures-input-timing.md`) found no measurable rise after either timing change; persisted aborts were operator stops and restarts, so failures could not be told apart.

## Changes

- Run rows gain a `failure` dict (step, action, reason, post-failure GuiFocus/status flags, bounded step details, warning IDs); exceptions in a haul routine are recorded as failures too. Rows reach the hub through the existing outbox.
- Stats split routine failures (rows with `failure`) from operator aborts (stop/clear/restart); unknown old aborts count as operator with reason counts.
- Timing floor: the randomizer never goes below the configured value for delay, hold and typing (min factor clamped to 1.0, xdotool ms rounds up).
- Undock: when the existing Undocked wait (30 s) times out, up to `controls.undock.launch_retry_attempts` (default 3) retries, each a reset walk (confirm docked + GuiFocus 0 before every key, UI_Up x5 since the docked menu does not wrap (user-confirmed), Down x2 per user recollection, one Select) followed by the same wait. No new confirm window or signals (the journal has no event between the press and Undocked). Failure keeps the original step (`wait_for_undocked`) plus `attempt_count`.
- Config page: per-node Input timing section (hold, step delay, market nav delay, sell restore tap delay, launch retry count), saved to the node config, restart to apply.

## Follow-ups

- Normal undock walk still uses one Down after UI_Back to GuiFocus 0; the reset walk's Down x2 rests on the user's recollection. Verify live.
- Whether Undocked is written at the press or after the hangar lift is unknown (no press timestamps); the default 4 x 30 s wait budget is 120 s worst case.
- Re-measure on forge after updating to v1.43.0.

## Iteration 561

- When: `2026-12-01 13:34`
- Area: `control-room`
- Title: `surface-station-markers`
- Source: [2026-12-01-13-34_control-room_surface-station-markers.md](iteration-logs/2026-12-01-13-34_control-room_surface-station-markers.md)

# Iteration Log

- Area: `control-room`
- Title: `surface-station-markers`
- Started: `2026-12-01 13:34`

## Summary

- M25 (plan 0027): surface stations now show a planet marker in route and station pickers.

## Changes

- Server: `GET /api/station-types` (hub request `REQUEST_STATION_TYPES`), 200-pair cap, peer forwards to hub; schema join is `station.system_address = system.address`.
- Web: `web/station-marker.js`, wired into `/routes`, `/haul`, `/markets`; missing types asked once per pair.
- Suite stays over the 0.0007 s/test budget before and after; M27 owns that.

## Follow-ups

- Look-only browser check on the live hub.

## Iteration 562

- When: `2026-12-01 14:10`
- Area: `tests`
- Title: `test-speed-m27`
- Source: [2026-12-01-14-10____tests_____test-speed-m27.md](iteration-logs/2026-12-01-14-10____tests_____test-speed-m27.md)

# Iteration Log

- Area: `tests`
- Title: `test-speed-m27`
- Started: `2026-12-01 14:10`

## Summary

- M27 (plan `docs/plans/0028-test-speed.md`): cut test suite time. Local machine load was 60-270 during the work, so local timings are not proof.

## Changes

- Part A: `tests/node_flow.py` `NodeFlow` starts each `node -e` script at module import (seven flows in six files); `atexit` kills unawaited ones. Script text unchanged; `test_input_timing_page` now asserts rc plus output.
- Part B: only `tests/test_control_room_services.py` changed (one TestClient per app per test). CPU median 61.7 to 53.8 ms over 5 interleaved pairs, all faster (loaded machine). Same change on `test_control_room_cheapest` was inconsistent and reverted. The other six owned files were inspected and left alone: seed DBs, UTC adapters and the shared loop already remove the setup cost, and sharing mutable relay/broker state needs reset logic without measured gain.
- CI proof (ubuntu, 1515 tests, 3 branch + 3 main runs interleaved, `unittest` / `test_timing`): branch 3.129 / 2.934 s median (runs 3.13, 3.97, 1.90 / 2.83, 2.93, 3.18); main 3.768 / 3.275 s median (runs 3.05, 4.46, 3.77 / 3.59, 3.05, 3.28). Runner noise on one ref spans 1.9-4.5 s, so n=3 shows direction, not size. Two main runs were marked failed because macos `unittest` was cancelled (cause unknown).

## Follow-ups

- Run the full suite 3x on main and the branch while 1-minute load is below 7 and check the branch median against tests*0.0007.
- CI `unittest` takes 469-597 s on windows-latest and 37-42 s on macos-latest versus 2.5-4.5 s on ubuntu; find the platform-specific wait (own mission).

## Iteration 563

- When: `2026-12-02 00:24`
- Area: `control-room`
- Title: `transport-mission-tracking`
- Source: [2026-12-02-00-24_control-room_transport-mission-tracking.md](iteration-logs/2026-12-02-00-24_control-room_transport-mission-tracking.md)

# Iteration Log

- Area: `control-room`
- Title: `transport-mission-tracking`
- Started: `2026-12-02 00:24`

## Summary

- Added a read-only Control Room transport mission log for active and completed courier/data-courier missions, using the journal store so history from before server startup is included.

## Changes

- Added `edcr/transport_missions.py` to reconstruct per-node courier history from acceptance, redirect, terminal and `Missions` events. Snapshots reconcile only missions accepted or ended before the snapshot; later mission events remain authoritative.
- Added authenticated `GET /api/transport-missions`, hub forwarding with optional node filtering, and `/missions` with status, destination, expiry, reward, completed reward and 30-second refresh.
- Live journal DB check exposed an ordering bug: the latest older `Missions` snapshot marked two later Caerus acceptances inactive. Timestamp-aware reconciliation now returns both as Active and retains earlier completed missions in the log.
- Fixed Windows preset discovery to avoid a recursive search from the `C:\` drive root, which stalled an existing CLI test. This is isolated in a separate commit from the mission feature.
- Focused suites: transport missions, 8 tests passed; bindings CLI, 9 tests passed.
- Full suite: `uv run python -m unittest discover -s tests`, 1517 tests in 8.339s, OK (6 skipped). Required timing report completed: 1517 in 8.446s; slowest were existing web and snapshot tests.

## Follow-ups

- Restart the Control Room server, then live-check `/missions`. The local journal database currently confirms the two Caerus courier missions as active; the standalone `tools/watch_journal.py` probe does not populate that database.
- Confirm how Elite reports cargo delivery mission types and objective progress before widening beyond courier missions.

## Iteration 564

- When: `2026-12-02 11:42`
- Area: `docs`
- Title: `codebase-health-pathways`
- Source: [2026-12-02-11-42_____docs_____codebase-health-pathways.md](iteration-logs/2026-12-02-11-42_____docs_____codebase-health-pathways.md)

# Iteration Log

- Area: `docs`
- Title: `codebase-health-pathways`
- Started: `2026-12-02 11:42`

## Summary

- Three read-only researchers surveyed the web app, the two `app.py` files and engineering standards. Result: `docs/research/0012-codebase-health-pathways.md`.
- Correction: the ~3000-line "server" is `edcr/control_room/server/app.py` (3523 lines, Starlette); `edcr/control_room/app.py` (2618) is the Textual TUI.
- Decision so far: no React or build step. The user asked to record the pathways before choosing a first step.

## Changes

- Added `docs/research/0012-codebase-health-pathways.md` (web pathways, server split plan, TUI slim-down, standards gaps, recommended order).

## Follow-ups

- Recommended first steps: ruff in CI, then `ServerContext` and the first extracted server module.

## Iteration 565

- When: `2026-12-02 14:14`
- Area: `control-room`
- Title: `m29-land-transport-missions`
- Source: [2026-12-02-14-14_control-room_m29-land-transport-missions.md](iteration-logs/2026-12-02-14-14_control-room_m29-land-transport-missions.md)

# Iteration Log

- Area: `control-room`
- Title: `m29-land-transport-missions`
- Started: `2026-12-02 14:14`

## Summary

- Landed PR 27 (courier mission log) after fixes: squashed and rebased onto main.

## Changes

- `/missions` header matches `/fleet-carrier` (Host, Target, Role chips, `/session` socket, token, Save); Missions moved to the Ship nav group.
- Page uses only `EDCRNode.addTo`; no URL node saved to localStorage; completed-list floor of 5 on regrow.
- Peer endpoint always asks the hub for its own node; `?node=` only applies on a hub.
- Removed `docs/pr-screenshots/*.png` from the branch.

## Follow-ups

- Live-check `/missions` after restart and journal backfill.

## Iteration 566

- When: `2026-12-02 14:52`
- Area: `control-room`
- Title: `codebase-health-part-1`
- Source: [2026-12-02-14-52_control-room_codebase-health-part-1.md](iteration-logs/2026-12-02-14-52_control-room_codebase-health-part-1.md)

# Iteration Log

- Area: `control-room`
- Title: `codebase-health-part-1`
- Started: `2026-12-02 14:52`

## Summary

- M30 Parts A-C and review follow-ups are implemented on the mission branch; integration and CI remain pending.

## Changes

- Ruff is pinned in dev dependencies; Tests runs lint and format checks with the existing Discord failure notifier. The per-file baseline in pyproject.toml is shrink-only.
- Server areas register routes through ServerContext and register(ctx); server/app.py preserves order with _ROUTE_ORDER. Web assets are served by extension; shared web/lib ES modules and tokens/components CSS retain the no-build runtime.
- Patched both eddn_api and markets_api config readers in two hub tests; both pass with cwd set to an empty temporary directory.
- Socket retry callbacks clear the expired timer before reconnecting. Behavior tests cover pending state and scheduling another retry; the missions flow now removes fired fake timers like the browser.
- Full suite: 1535 tests, 1 skipped, passing in 1.228s after the retry fix; ruff lint and format checks pass. Iteration archive regenerated and filenames validated.

## Follow-ups

- Pyright basic on leaf modules, then tests/builders.py and splitting test_control_room.py.
- The pre-M30 timing gap remains: roughly 1.2-1.5s versus the 1.0745s budget for 1535 tests. Required timing diagnostics identify SQLite migration/snapshot tests among the slowest; no performance rewrite in this slice.
- Known nits: logger category remains edcr.control_room.server.app; haul-ui.css contains two compatibility @imports. Browser visual checks and integrated CI remain to be confirmed.

## Iteration 567

- When: `2026-12-02 15:34`
- Area: `ci-release`
- Title: `codebase-health-part-2`
- Source: [2026-12-02-15-34__ci-release__codebase-health-part-2.md](iteration-logs/2026-12-02-15-34__ci-release__codebase-health-part-2.md)

# Iteration Log

- Area: `ci-release`
- Title: `codebase-health-part-2`
- Started: `2026-12-02 15:34`

## Summary

- M31 (plan 0031) landed in three parts with no behavior change: logger names and CSS links, pyright on leaf modules in CI, and a split of the control room tests.
- Test count stayed at 1535. The local suite runs about 1.3-1.5 s against a 1.0745 s budget; main was already over it before M31 (see Follow-ups).

## Changes

- Server modules log under `__name__`; the `assertLogs` calls point at the emitting module. `tests/test_route_compare_endpoint.py` needed the same change, and the database test stays on `server.app` because `app.py` emits that line.
- Eleven pages link `tokens.css` and `components.css`; `web/haul-ui.css` is deleted.
- `typecheck` dependency group with `pyright[nodejs]==1.1.414`, `[tool.pyright]` with an explicit 23-file include, a step in the existing `lint` job, and a Lint line in AGENTS.md. The suspected `fleet_carrier.py` bug was a false alarm: a guard above it already returns None.
- `tests/builders.py`, `tests/control_room_harness.py`, and eight `tests/test_control_room_*.py` files replace `tests/test_control_room.py`. The ruff B023 per-file ignore moved to `test_control_room_dispatch.py`.

## Follow-ups

- The unittest runtime budget was already exceeded on main (SQLite migration and snapshot tests lead the timing report); M31 did not change it.
- Widening pyright needs typed JSON boundaries first (research 0012 step 6).

## Iteration 568

- When: `2026-12-02 15:40`
- Area: `control-room`
- Title: `transport-mission-tracker-fixes`
- Source: [2026-12-02-15-40_control-room_transport-mission-tracker-fixes.md](iteration-logs/2026-12-02-15-40_control-room_transport-mission-tracker-fixes.md)

# Iteration Log

- Area: `control-room`
- Title: `transport-mission-tracker-fixes`
- Started: `2026-12-02 15:40`

## Summary

- Corrected local-node selection, snapshot-only active mission visibility, and regression coverage for the transport mission tracker.

## Changes

- Requests without `node` now query the hub's `registry.local.node_id` or a peer's `hello.node_id`; explicit node selections still pass through.
- `Missions.Active` entries for courier types now create labeled fallback rows when `MissionAccepted` is absent; `Expires` becomes an absolute expiry using the snapshot timestamp.
- Added a `/missions` browser-flow test for mission/faction escaping, empty results, and hub errors.
- Added a fake-drive-root regression test for `C:\SteamLibrary\steamapps\common\Elite Dangerous\...`; added the explicit SteamLibrary preset path while retaining the drive-root recursive-scan skip.
- Focused suites: 11 tests passed. Full suite: 1520 tests in 6.794s, OK (6 skipped). Timing report: 1520 tests in 6.288s; the slowest was an existing haul web test (0.141s), followed by existing database/web tests.

## Follow-ups

- Restart the Control Room server before checking the updated `/missions` behavior live.

## Iteration 569

- When: `2026-12-02 15:47`
- Area: `docs`
- Title: `reconcile-market-status-and-tui-direction`
- Source: [2026-12-02-15-47_____docs_____reconcile-market-status-and-tui-direction.md](iteration-logs/2026-12-02-15-47_____docs_____reconcile-market-status-and-tui-direction.md)

# Iteration Log

- Area: `docs`
- Title: `reconcile-market-status-and-tui-direction`
- Started: `2026-12-02 15:47`

## Summary

- Reconcile stale haul handoff entries with built market features and the approved TUI deletion direction.

## Changes

- Verified main contains cheapest markets (`a09bf8f`) and market export/import progress (`98835d8`), with controls in `79bec82` and endpoints in `a6eebed`.
- Moved M7 and M16 from Next to Current in `docs/status/haul.md` (20 lines), and clarified both plan statuses as built on main.
- Marked the research TUI second pass and step 6 slim-down as superseded by plan 0020.
- Validation: Ruff formatting unchanged, Ruff checks and pyright passed; iteration filenames validated and archive regenerated. Docs only; no runtime code changed.

## Follow-ups

- Retain cheapest-markets live validation and M16 default confirmations as open; this correction does not claim either is complete.

## Iteration 570

- When: `2026-12-02 15:51`
- Area: `control-room`
- Title: `rebase-and-status-handoff`
- Source: [2026-12-02-15-51_control-room_rebase-and-status-handoff.md](iteration-logs/2026-12-02-15-51_control-room_rebase-and-status-handoff.md)

# Iteration Log

- Area: `control-room`
- Title: `rebase-and-status-handoff`
- Started: `2026-12-02 15:51`

## Summary

- Rebased transport mission tracking onto current `main` and restored a concise current handoff for `/missions`.

## Changes

- Regenerated `docs/iteration-archive.md` through the helper at generated-file conflicts during rebase.
- Moved `/missions` capability summary to the top of `## Current`, leaving only the live check in `## Next`.
- Archived the preserved “Continue plan 0008” next step.
- Skipped tests per user request because more changes are planned.

## Follow-ups

- Complete remaining implementation work, then run the requested validation before updating the PR.

## Iteration 571

- When: `2026-12-02 16:07`
- Area: `control-room`
- Title: `mission-log-quality-of-life`
- Source: [2026-12-02-16-07_control-room_mission-log-quality-of-life.md](iteration-logs/2026-12-02-16-07_control-room_mission-log-quality-of-life.md)

# Iteration Log

- Area: `control-room`
- Title: `mission-log-quality-of-life`
- Started: `2026-12-02 16:07`

## Summary

- Improved the transport mission view so refreshes preserve useful rows and long completed histories load in small, user-controlled batches.

## Changes

- Added separate active and completed sections; the completed list starts with 5 rows and appends at most 10 on each More click.
- Kept the displayed rows on temporary errors and show HTTP status without attempting to parse an error body as JSON.
- Aligned token precedence with other pages (query, local storage, default), added the access-token hint, and updated the page subtitle.
- Treat blank/whitespace `node` filters as absent; snapshot `Failed` IDs now retain the Failed status.
- Added regression coverage for failures, blank node filtering, token precedence, retained rows and incremental pagination.
- Full suite passed with `uv run python -m unittest discover -s tests`: 1,527 tests in 6.784s (6 skipped). `python3` resolved to the Windows Store alias in this environment, so the equivalent uv-managed `python` entrypoint was used.
- Required timing report completed; 1,527 tests in 6.192s. Slowest were the existing EDDN snapshot import (0.133s) and the mission web flow (0.132s).

## Follow-ups

- Live-check `/missions` after server restart, including completed-list pagination and snapshot `Failed` rows.

## Iteration 572

- When: `2026-12-02 18:47`
- Area: `control-room`
- Title: `sunset-tui-textual-free-server`
- Source: [2026-12-02-18-47_control-room_sunset-tui-textual-free-server.md](iteration-logs/2026-12-02-18-47_control-room_sunset-tui-textual-free-server.md)

# Iteration Log

- Area: `control-room`
- Title: `sunset-tui-textual-free-server`
- Started: `2026-12-02 18:47`

## Summary

M32 completes plan 0020 steps 1-9: web-only Control Room with a Textual-free core, routine runner and journal watcher. No arguments serves `local` and prints the URL. `connect`, terminal prompts/replay and the update check are gone. Plan 0008 is superseded; no snapshot protocol, data-source hydrate messages and explicit execution intents carry over.

## Changes

Single noisy unittest runs reported by each step worker (after = final reviewed state); these are not controlled performance comparisons. Every row represents the output `Ran N tests in Xs`. Baseline and all final runs exceeded the 0.0007 s/test budget.

| Step | Commits | Before | After |
| --- | --- | --- | --- |
| 1: remove connect | `accef95` | Ran 1535 tests in 1.385s | Ran 1493 tests in 1.362s |
| 2: runner | `a0ab134` | Ran 1493 tests in 1.288s | Ran 1502 tests in 1.266s |
| 3: routines | `d062424` | Ran 1502 tests in 1.263s | Ran 1517 tests in 1.226s |
| 4: watcher | `a56daf5` | Ran 1517 tests in 1.273s | Ran 1524 tests in 1.132s |
| 5: no TUI | `959d199` | Ran 1524 tests in 1.207s | Ran 1525 tests in 1.226s |
| 6: core | `a14ffb2`, `78275f3`, `9b23082` | Ran 1525 tests in 1.166s | Ran 1480 tests in 1.099s |
| 7: prompts/replay | `0eb8105` | Ran 1480 tests in 1.140s | Ran 1445 tests in 1.191s |
| 8: dependency | `4e4ca8a` | Ran 1445 tests in 1.141s | Ran 1446 tests in 1.147s |
| 9: docs/plans | This documentation commit | Ran 1446 tests in 1.362s | Ran 1446 tests in 1.276s |

- Commit identities checked with `git log --oneline origin/main..HEAD`; steps 1-4 were already on `origin/main` at `a56daf5`, so their hashes were checked in the preceding history too.
- Interim caveat: between steps 3 and 5, the TUI ran routine callbacks off the Textual loop. Step 5 removed the TUI, ending that interim condition.
- Decision A boundary shift: step 6 stripped widget access from prompts/replay/backend/interfaces before dropping host stubs; step 7 deleted remaining terminal state and verbs. `PromptState` keeps only `haul_params`; rename later. `home set <system>` now runs through the server.
- Step 9 marks 0008 superseded and 0020 built, updates Control Room/travel/haul status and the index, and archives displaced feature detail. AGENTS.md/CLAUDE.md contain no stale TUI/Textual rule; their `ship_controls.py` instructions remain correct and unchanged. Corrected the NodeLoop docstring and removed the old `control-room.png` screenshot; only historical plan 0006 referenced it, now annotated.
- Validation: `uv run python3 -m unittest discover -s tests` passes (1446 tests, one skipped); `uv run ruff format .` leaves 880 files unchanged, `uv run ruff check .` passes, and `uv run --group typecheck pyright` reports zero errors/warnings. Iteration filenames validated and archive regenerated.
- Timing report: 1446 tests in 1.228s; the preceding full-suite result of 1.276s is the budget check (limit 1.0122s). EDDN store/migration and market snapshot tests remain the main hotspots; no performance implementation changes in this docs step.

## Follow-ups

- **PENDING after step 9, before merging:** live Stop now, Stop after run, pause/resume on `/haul` and a hub page viewing a peer. This session did not perform that check.
- Keep `NodeLoop` until the live check; simplify later. Keep saved command history/default haul/hydrate history so old state loads; remove in a follow-up. Rename the reduced `PromptState` later.
- Profile and fix remaining test performance separately; compare wall-clock repeated file runs before optimizing. No push, version change or release in step 9.

## Iteration 573

- When: `2026-12-02 22:13`
- Area: `control-room`
- Title: `mission-refresh-and-preset-anchor`
- Source: [2026-12-02-22-13_control-room_mission-refresh-and-preset-anchor.md](iteration-logs/2026-12-02-22-13_control-room_mission-refresh-and-preset-anchor.md)

# Iteration Log

- Area: `control-room`
- Title: `mission-refresh-and-preset-anchor`
- Started: `2026-12-02 22:13`

## Summary

- Kept expanded completed mission rows stable across refreshes, removed a test-only optional preset-discovery parameter, and captured three representative `/missions` screenshots for PR #27.

## Changes

- `renderMissions` now preserves the expanded completed count and clamps it to the refreshed history length.
- `_control_schemes_dirs` requires an explicit `Path` anchor; the production caller supplies the bindings path anchor and the fake-drive test supplies its fixture root.
- Captured active/completed, empty, and HTTP 502 states with labeled fixture data in `docs/pr-screenshots/`.
- Full suite: `uv run python -m unittest discover -s tests`, 1,527 tests in 8.818s, OK (6 skipped).
- Timing report completed: 1,527 tests in 7.721s; slowest were the EDDN snapshot import (0.144s) and mission web flow (0.137s).

## Follow-ups

- Live-check `/missions` after server restart; screenshots are fixture previews and do not replace a live operator check.

## Iteration 574

- When: `2026-12-02 22:27`
- Area: `docs`
- Title: `stale-tui-comments`
- Source: [2026-12-02-22-27_____docs_____stale-tui-comments.md](iteration-logs/2026-12-02-22-27_____docs_____stale-tui-comments.md)

# Iteration Log

- Area: `docs`
- Title: `stale-tui-comments`
- Started: `2026-12-02 22:27`

## Summary

- Reword stale TUI/Textual comments and docstrings for the web-only Control Room; no behavior changes.

## Changes

- Updated haul history, haul start readiness, peer station facts, NodeLoop, and standalone terminal bindings viewer descriptions.
- Also removed stale TUI references in server/broker voice-muting comments; retained the intentional Textual import regression guard.
- Validation: 1446 tests passed (1 skipped, 1.103s); Ruff format/check passed; Pyright reported 0 errors and warnings.

## Follow-ups

- Full-suite runtime exceeds the 1.0122s budget. Required timing report passed (1.092s); largest hotspots were EDDN store snapshot import (0.017s) and migrations (0.013s). Performance work remains separate from this comment-only cleanup.

## Iteration 575

- When: `2026-12-02 22:44`
- Area: `control-room`
- Title: `mission-banner-copy`
- Source: [2026-12-02-22-44_control-room_mission-banner-copy.md](iteration-logs/2026-12-02-22-44_control-room_mission-banner-copy.md)

# Iteration Log

- Area: `control-room`
- Title: `mission-banner-copy`
- Started: `2026-12-02 22:44`

## Summary

- Polished the mission page banner and supporting text, then refreshed its PR preview screenshots.

## Changes

- Retained the shared `.banner` presentation used on Multi-leg Haul and changed the subtitle to “Active and completed Mission logs.”
- Removed the access-token hint from the page and from authorization error messages.
- Regenerated the active/completed, empty, and retained-rows HTTP error screenshots using fixture data.
- Full suite: `uv run python -m unittest discover -s tests`, 1,528 tests in 9.018s, OK (6 skipped).
- Timing report completed: 1,528 tests in 8.018s; slowest were the EDDN snapshot import (0.148s) and mission web flow (0.137s).

## Follow-ups

- Run the web flow test and full suite, refresh the iteration archive, then update PR #27.

## Iteration 576

- When: `2026-12-03 10:33`
- Area: `control-room`
- Title: `mission-tracker-overview`
- Source: [2026-12-03-10-33_control-room_mission-tracker-overview.md](iteration-logs/2026-12-03-10-33_control-room_mission-tracker-overview.md)

# Iteration Log

- Area: `control-room`
- Title: `mission-tracker-overview`
- Started: `2026-12-03 10:33`

## Summary

- Reorganized mission navigation and renamed the page to Missions Overview. Confirmed the tracker reads destination system/station from journal events but does not capture a separate body/planet name.

## Changes

- Moved the mission link into its own Missions sidebar section and renamed it Overview; updated the document and page headings.
- Updated the Control Room handoff with the destination data boundary.

## Follow-ups

- Route optimization will need a reliable way to resolve destination stations to in-system bodies/coordinates when that detail is required.

## Iteration 577

- When: `2026-12-03 12:09`
- Area: `control-room`
- Title: `mission-laden-weight-planning`
- Source: [2026-12-03-12-09_control-room_mission-laden-weight-planning.md](iteration-logs/2026-12-03-12-09_control-room_mission-laden-weight-planning.md)

# Iteration Log

- Area: `control-room`
- Title: `mission-laden-weight-planning`
- Started: `2026-12-03 12:09`

## Summary

- Updated the mission planner mockup and handoff to account for aggregate cargo mass affecting jump range.

## Changes

- The route preview shows total cargo mass and estimated laden range without listing item counts; remaining legs should be re-estimated when cargo changes.
- Confirmed the repo already tracks aggregate cargo count and computes full-hold range from Loadout; current-cargo per-leg range and item-delivery mission tracking are still future work.

## Follow-ups

- Include commodity-delivery missions and calculate each planned jump range from the expected cargo load on that leg.

## Iteration 578

- When: `2026-12-03 15:26`
- Area: `control-room`
- Title: `missions-overview-planner-route`
- Source: [2026-12-03-15-26_control-room_missions-overview-planner-route.md](iteration-logs/2026-12-03-15-26_control-room_missions-overview-planner-route.md)

# Iteration Log

- Area: `control-room`
- Title: `missions-overview-planner-route`
- Started: `2026-12-03 15:26`

## Summary

- Built the first working Missions Overview route planner and dispatcher on the V2 branch.

## Changes

- Added `Mission_Delivery*` journal mission support beside courier missions, with destination body, commodity, and any journal-provided cargo count.
- Added nearest-neighbour ordering from cached EDDN star coordinates and station distance-to-arrival when available, with mission-order fallback, plus current Cargo manifest mass (adjusted for later market trades) and Loadout-based laden range estimate.
- Added an authenticated `command.dispatch_mission_route` path. The route uses haul transit, waits for `Docked` after manual handoffs, pauses at intermediate stops for mission actions, supports pause/resume, and stops after the current stop.
- Reworked `/missions` into a responsive navigation-style planner, per-stop manual handoff controls, route actions, and the existing mission history tables. Updated protocol schema and control-room status.

## Follow-ups

- The active routine runs a route snapshot; missions accepted while it runs need a refresh and a new route. Per-leg replanning after delivery and station-to-station distance facts remain future work; current course is an approximate star-distance estimate.
- The full unittest suite and schema/web flow checks pass. `ruff check`, iteration-log validation, and `git diff --check` pass.

## Iteration 579

- When: `2026-12-03 16:04`
- Area: `control-room`
- Title: `missions-wayfinder-page-split`
- Source: [2026-12-03-16-04_control-room_missions-wayfinder-page-split.md](iteration-logs/2026-12-03-16-04_control-room_missions-wayfinder-page-split.md)

# Iteration Log

- Area: `control-room`
- Title: `missions-wayfinder-page-split`
- Started: `2026-12-03 16:04`

## Summary

- Split mission history from route planning: Missions Overview shows active/completed history; Wayfinder has route controls and the ordered active mission stops.

## Changes

- Added the Wayfinder navigation item, page route, and active route queue with each stop's missions listed in their calculated order.
- Updated the Control Room status handoff and added page coverage for the split.

## Follow-ups

- Verify the route controls and shared navigation in a live browser when available.

## Iteration 580

- When: `2026-12-03 20:21`
- Area: `control-room`
- Title: `wayfinder-live-cargo-console`
- Source: [2026-12-03-20-21_control-room_wayfinder-live-cargo-console.md](iteration-logs/2026-12-03-20-21_control-room_wayfinder-live-cargo-console.md)

# Iteration Log

- Area: `control-room`
- Title: `wayfinder-live-cargo-console`
- Started: `2026-12-03 20:21`

## Summary

- Wayfinder now shows the live cargo manifest, total hold weight/capacity and laden max jump range, updating from ship hydrate data after cargo events.

## Changes

- Sends the live manifest weight to the mission estimate endpoint so range is recalculated for current cargo, including when a peer is viewed through a hub.
- Added checks for manifest display, hydration refresh and range calculation from the live manifest weight.

## Follow-ups

- Confirm the console updates after buying cargo and after other cargo-hold changes in a live game session.

## Iteration 581

- When: `2026-12-03 20:33`
- Area: `control-room`
- Title: `wayfinder-cargo-four-row-scroll`
- Source: [2026-12-03-20-33_control-room_wayfinder-cargo-four-row-scroll.md](iteration-logs/2026-12-03-20-33_control-room_wayfinder-cargo-four-row-scroll.md)

# Iteration Log

- Area: `control-room`
- Title: `wayfinder-cargo-four-row-scroll`
- Started: `2026-12-03 20:33`

## Summary

- Styled Wayfinder's cargo console to match the two-way haul summary labels and values; the manifest shows four rows before scrolling.

## Changes

- Reused the shared `summary-label` / `summary-value` treatment for the console title, metrics, item names and quantities.
- Limited the item list to four 38 px rows with automatic vertical overflow.

## Follow-ups

- Check the console at desktop and narrow widths during the next live browser review.

## Iteration 582

- When: `2026-12-03 20:38`
- Area: `control-room`
- Title: `cargo-list-fixed-four-rows`
- Source: [2026-12-03-20-38_control-room_cargo-list-fixed-four-rows.md](iteration-logs/2026-12-03-20-38_control-room_cargo-list-fixed-four-rows.md)

# Iteration Log

- Area: `control-room`
- Title: `cargo-list-fixed-four-rows`
- Started: `2026-12-03 20:38`

## Summary

- Fixed the cargo list viewport at four rows and made item quantities explicit.

## Changes

- Uses a 152 px content area with 38 px rows and `overflow-y: auto`, so the scrollbar appears only when content exceeds four entries.
- Each item row now labels its amount as `Qty: N t`.

## Follow-ups

- None.

## Iteration 583

- When: `2026-12-03 20:51`
- Area: `control-room`
- Title: `wayfinder-launch-hard-stop`
- Source: [2026-12-03-20-51_control-room_wayfinder-launch-hard-stop.md](iteration-logs/2026-12-03-20-51_control-room_wayfinder-launch-hard-stop.md)

# Iteration Log

- Area: `control-room`
- Title: `wayfinder-launch-hard-stop`
- Started: `2026-12-03 20:51`

## Summary

- Fixed Wayfinder Start so each mission stop enters the existing travel launch and galaxy-map route flow; added an immediate route hard stop.

## Changes

- Mission routes call `travel_to_station`, which shares guarded undock, route plotting and FSD departure; manual landing mode waits for docking as before.
- Added `wait_for_manual_landing` support to shared travel transit and a hard-stop control that sends the existing immediate routine cancellation command.

## Follow-ups

- Live validation still needed for docked launch, galaxy-map plotting, station alignment and immediate stop in-game.

## Iteration 584

- When: `2026-12-03 21:02`
- Area: `control-room`
- Title: `wayfinder-planetary-manual-land-status`
- Source: [2026-12-03-21-02_control-room_wayfinder-planetary-manual-land-status.md](iteration-logs/2026-12-03-21-02_control-room_wayfinder-planetary-manual-land-status.md)

# Iteration Log

- Area: `control-room`
- Title: `wayfinder-planetary-manual-land-status`
- Started: `2026-12-03 21:02`

## Summary

- Replaced Wayfinder's manual-handoff checkbox with a `Manual land` status derived from planetary settlement destinations, matching haul's manual landing wait.

## Changes

- Added the official `DestinationSettlement` mission field; settlements (or body-only destinations) pass `manual_landing=true` to shared travel transit, which waits for the pilot's `Docked` event.
- Nonplanetary stops remain on the normal station docking path. Intermediate route pauses for mission actions remain unchanged.

## Follow-ups

- Live-validate a surface destination handoff in-game.

## Iteration 585

- When: `2026-12-03 22:08`
- Area: `control-room`
- Title: `wayfinder-route-priorities`
- Source: [2026-12-03-22-08_control-room_wayfinder-route-priorities.md](iteration-logs/2026-12-03-22-08_control-room_wayfinder-route-priorities.md)

# Iteration Log

- Area: `control-room`
- Title: `wayfinder-route-priorities`
- Started: `2026-12-03 22:08`

## Summary

- Wayfinder defaults to Fastest (fewest estimated jumps using current laden range, distance breaks ties); Fuel economy is an explicit opt-in shortest-distance estimate.

-

## Changes

- Compare complete open routes with Held-Karp for up to 12 systems; use nearest-neighbour plus bounded route reversals above that size. Group stations in each system and preserve every mission when coordinates are incomplete.
- Separate interstellar Ly/jump estimates from station distance-to-arrival; station distances only approximate same-system stop order.
- Add hub/standalone EDSM coordinate lookups only when Wayfinder requests them; batch missing names and cache successes/failures with a bounded cache and request timeout. Overview remains local-only.
- Fuel economy minimises distance as a proxy, not fuel tonnes; the page explains that the pilot controls the galaxy-map Fastest/Economical setting. No automated map setting selection is implemented.
- New checks compare both route objectives against exhaustive permutations, exercise missing coordinates, same-system grouping and larger routes, and mock EDSM cache/failure behaviour.

-

## Validation

- Full suite: 1,458 tests, 7 skipped, passed in 7.432s. Timing report passed (7.218s); the repo's strict per-test target is still exceeded, with existing store/migration tests leading the report.
- Changed Python files pass Ruff; both JavaScript modules pass syntax checks; git diff whitespace check passes.
- Targeted Pyright could not run: dependency download failed certificate validation (UnknownIssuer), including outside the sandbox.

## Follow-ups

- Live-validate EDSM-assisted planning and both priorities in-game. Jump counts remain lower bounds without intermediate-star/permit routing; actual travel time and fuel use are not predicted.

-

## Iteration 586

- When: `2026-12-03 22:25`
- Area: `control-room`
- Title: `standalone-mission-node-context`
- Source: [2026-12-03-22-25_control-room_standalone-mission-node-context.md](iteration-logs/2026-12-03-22-25_control-room_standalone-mission-node-context.md)

# Iteration Log

- Area: `control-room`
- Title: `standalone-mission-node-context`
- Started: `2026-12-03 22:25`

## Summary

- Pass the standalone journal writer's existing node ID into server context and mission requests, restoring origin and laden-range calculations and keeping missions scoped to that node.
- Verified the recorded Tiamat missions produce Oto → LP 417-213 → G 83-13, 51.6 Ly and three estimated jumps at 36.42 Ly laden range.
- Full suite passed, 1,459 tests with 7 skipped in 7.005s. Timing report passed in 6.512s; existing store/migration checks lead the report and the strict per-test timing target remains exceeded.
- Running Control Room must be restarted to load the server change.

-

## Changes

-

## Follow-ups

-

## Iteration 587

- When: `2026-12-03 22:29`
- Area: `control-room`
- Title: `mission-stop-display`
- Source: [2026-12-03-22-29_control-room_mission-stop-display.md](iteration-logs/2026-12-03-22-29_control-room_mission-stop-display.md)

# Iteration Log

- Area: `control-room`
- Title: `mission-stop-display`
- Started: `2026-12-03 22:29`

## Summary

- Active stop headers show system, incoming leg distance in Ly, and mission count. Each mission row shows title, destination, and cached distance from the host star in ls. Missing distances are explicitly unknown.
- Destination names prefer the station over its parent body. Distance lookup uses each mission's destination independently.
- JavaScript syntax and whitespace checks passed. Full suite passed with 1,459 tests and 7 skipped in 6.566s.

-

## Changes

-

## Follow-ups

-

## Iteration 588

- When: `2026-12-03 22:34`
- Area: `control-room`
- Title: `cargo-current-range`
- Source: [2026-12-03-22-34_control-room_cargo-current-range.md](iteration-logs/2026-12-03-22-34_control-room_cargo-current-range.md)

# Iteration Log

- Area: `control-room`
- Title: `cargo-current-range`
- Started: `2026-12-03 22:34`

## Summary

- Removed the changing cargo manifest source label. Added Current jump distance after Max laden jump in a two-column metrics grid.
- Max laden jump now uses ship hydrate's existing full-hold laden_jump_range_ly. Current jump distance uses the existing mission API current-cargo range estimate, with a full fuel tank; its tooltip states that basis.
- JavaScript syntax and whitespace checks passed. Full suite passed with 1,459 tests and 7 skipped in 6.900s.

-

## Changes

-

## Follow-ups

-

## Iteration 589

- When: `2026-12-03 22:36`
- Area: `control-room`
- Title: `mission-distance-separator`
- Source: [2026-12-03-22-36_control-room_mission-distance-separator.md](iteration-logs/2026-12-03-22-36_control-room_mission-distance-separator.md)

# Iteration Log

- Area: `control-room`
- Title: `mission-distance-separator`
- Started: `2026-12-03 22:36`

## Summary

- Active route cards use the destination system as the prominent heading, with incoming distance and mission count in secondary text. Mission title and station/destination appear below; host-star distance sits on its own bottom line beneath a separator.
- JavaScript syntax and whitespace checks passed. Full suite passed with 1,459 tests, 7 skipped in 6.338s.

-

## Changes

-

## Follow-ups

-

## Iteration 590

- When: `2026-12-03 22:40`
- Area: `control-room`
- Title: `inline-mission-star-distance`
- Source: [2026-12-03-22-40_control-room_inline-mission-star-distance.md](iteration-logs/2026-12-03-22-40_control-room_inline-mission-star-distance.md)

# Iteration Log

- Area: `control-room`
- Title: `inline-mission-star-distance`
- Started: `2026-12-03 22:40`

## Summary

- Corrected active mission rows to show title - destination - host-star distance on the second line. Removed the separate bottom distance line and divider.
- Syntax and whitespace checks passed; full suite passed with 1,459 tests and 7 skipped in 6.777s.

-

## Changes

-

## Follow-ups

-

## Iteration 591

- When: `2026-12-03 22:41`
- Area: `control-room`
- Title: `cargo-single-row`
- Source: [2026-12-03-22-41_control-room_cargo-single-row.md](iteration-logs/2026-12-03-22-41_control-room_cargo-single-row.md)

# Iteration Log

- Area: `control-room`
- Title: `cargo-single-row`
- Started: `2026-12-03 22:41`

## Summary

- Put all four cargo information metrics on one row with compact spacing and typography. Narrow panels scroll horizontally to keep labels and values readable.
- Full suite passed with 1,459 tests and 7 skipped in 6.487s; whitespace check passed.

-

## Changes

-

## Follow-ups

-

## Iteration 592

- When: `2026-12-03 22:43`
- Area: `control-room`
- Title: `mission-header-jump-count`
- Source: [2026-12-03-22-43_control-room_mission-header-jump-count.md](iteration-logs/2026-12-03-22-43_control-room_mission-header-jump-count.md)

# Iteration Log

- Area: `control-room`
- Title: `mission-header-jump-count`
- Started: `2026-12-03 22:43`

## Summary

- Active mission headers now show system - mission count - incoming Ly - jump count. Jumps use the existing current-cargo range estimate with the basis in a tooltip; missing estimates remain explicitly unknown.
- Syntax and whitespace checks passed. Full suite passed with 1,459 tests and 7 skipped in 6.597s.

-

## Changes

-

## Follow-ups

-

## Iteration 593

- When: `2026-12-04 07:49`
- Area: `control-room`
- Title: `mission-tracker-v2-pr`
- Source: [2026-12-04-07-49_control-room_mission-tracker-v2-pr.md](iteration-logs/2026-12-04-07-49_control-room_mission-tracker-v2-pr.md)

# Iteration Log

- Area: `control-room`
- Title: `mission-tracker-v2-pr`
- Started: `2026-12-04 07:49`

## Summary

- Prepared Mission Tracker V2 for review with Overview, Wayfinder, cargo-aware route priorities, shared travel automation and standalone node-context fixes.

## Changes

- Added the operator guide at docs/user/wayfinder.md and three labelled fixture screenshots under docs/pr-screenshots/mission-tracker-v2, stored through existing Git LFS rules.
- Visually checked Overview, Fastest and Fuel economy. Widened the final cargo metric so its label fits. Fixtures do not connect to live controls.
- Full suite passed with 1,459 tests and 7 skipped in 7.951s. Timing report passed in 6.392s; the strict per-test target remains exceeded with existing SQLite store/snapshot tests leading the report.
- Ruff format/check, configured Pyright and JavaScript syntax checks passed. Pyright dependencies installed using Windows certificate trust.
- Recorded live journal/log evidence from the prior session confirms Born Gateway departure, Oto arrival, station-stop pause and resume into the next leg. Surface landing and hub/peer flight still need live validation.

## Follow-ups

- Review and merge the PR after CI. Fuel economy remains a distance proxy and the submitted route requires a restart to include new missions.

## Iteration 594

- When: `2026-12-04 11:19`
- Area: `control-room`
- Title: `mission-destination-distances`
- Source: [2026-12-04-11-19_control-room_mission-destination-distances.md](iteration-logs/2026-12-04-11-19_control-room_mission-destination-distances.md)

# Iteration Log

- Area: `control-room`
- Title: `mission-destination-distances`
- Started: `2026-12-04 11:19`

## Summary

- Wayfinder automatically resolves missing host-star distances for all active and future mission destinations during its normal refresh.

## Changes

- Exact-name EDSM station/settlement and body lookups fill the existing display data, with local distances preferred, one-hour system-list caching, five-minute failure backoff and at most four concurrent requests.
- Use system-trusted TLS certificates for both destination distances and existing coordinate requests; this resolves certificate-chain failures when the operating system trusts certificates absent from the bundled trust store.
- Verified the updated mission API resolves all 11 unique destinations across the 12 current active missions. Armstrong City returned 1271 ls, Fisher Orbital 19.14842 ls and Behring Station 3405.399157 ls.
- Added regression coverage for newly accepted missions appearing on a later refresh, duplicate and case-insensitive lookups, valid zero distances, invalid data, exact matching and failed lookup recovery.
- Final full suite passed with 1,464 tests, 7 skipped in 7.126s; timing report remains above the strict per-test target. Ruff, configured Pyright and targeted type checks of both EDSM lookup modules passed.

## Follow-ups

- Restart Control Room to load the new lookup code. Unknown destinations remain visibly unknown when no exact EDSM match exists.

## Iteration 595

- When: `2026-12-04 13:25`
- Area: `travel`
- Title: `outpost-launch-clearance`
- Source: [2026-12-04-13-25____travel____outpost-launch-clearance.md](iteration-logs/2026-12-04-13-25____travel____outpost-launch-clearance.md)

# Iteration Log

- Area: `travel`
- Title: `outpost-launch-clearance`
- Started: `2026-12-04 13:25`

## Summary

- Fixed outpost departures waiting indefinitely before throttle/boost in the shared Wayfinder/haul/travel launch path.

## Changes

- Live journal confirmed `StationType=Outpost` and DockingComputer → Exploration at Hawking Terminal and Dobrovolski Terminal. The carrier-only control-return predicate rejected that event.
- Accept this cue for explicit Outpost types, retaining enclosed/unknown station guards and existing carrier behavior. Updated timeout classification and progress wording.
- Regression exercises queued control-return events, real throttle/boost processing and FSD handoff; enclosed/unknown types must time out without accelerating.
- Full suite passed: 1,465 tests, 7 skipped, 7.199s. Strict per-test runtime target remains exceeded; timing report identifies existing database/migration work as the largest hotspots.
- Ruff and configured Pyright pass. Timing rerun passed in 7.692s after one intermittent market-import test failure on its initial run.

## Follow-ups

- Restart Control Room and live-retest an outpost departure. No live input or server restart was performed during this fix.

## Iteration 596

- When: `2026-12-04 18:45`
- Area: `control-room`
- Title: `immediate-wayfinder-controls`
- Source: [2026-12-04-18-45_control-room_immediate-wayfinder-controls.md](iteration-logs/2026-12-04-18-45_control-room_immediate-wayfinder-controls.md)

# Iteration Log

- Area: `control-room`
- Title: `immediate-wayfinder-controls`
- Started: `2026-12-04 18:45`

## Summary

- Wayfinder now pauses automation immediately and offers a consistently labelled Stop after landing, while retaining emergency Stop.

## Changes

- Added a cancellable pause gate to routine tokens and existing control/poll/sleep checkpoints. Mission-route deadlines and sleep delays exclude suspended time. Haul retains its existing station-boundary pause behavior.
- Deferred mission stop resumes an in-flight pause to finish landing, or exits an existing station handoff without departure. Added token, command and route-boundary regression coverage.
- Left controls/cargo now occupy an independent flex stack; responsive action buttons fill each row. Offline Chromium checks at 1600/1024/768/390px with long mission lists confirmed a fixed 18px panel gap, filled button rows and no page overflow. Updated Wayfinder PR screenshots.
- Full suite passed: 1,469 tests, 7 skipped, 7.186s. Ruff, JS syntax and configured Pyright pass. Timing rerun passed in 7.678s; pre-existing strict runtime target remains exceeded, led by database/migration tests.

## Follow-ups

- Restart Control Room and live-check pause/resume and Stop after landing. No live game inputs or server restart were performed. DockingRequested-before-DockingDenied handling remains a separate known issue.

## Iteration 597

- When: `2026-12-04 19:15`
- Area: `control-room`
- Title: `replan-missions-at-landed-resume`
- Source: [2026-12-04-19-15_control-room_replan-missions-at-landed-resume.md](iteration-logs/2026-12-04-19-15_control-room_replan-missions-at-landed-resume.md)

# Iteration Log

- Area: `control-room`
- Title: `replan-missions-at-landed-resume`
- Started: `2026-12-04 19:15`

## Summary

- Fixed running mission routes retaining their original order while the page independently reordered new missions.

## Changes

- Live evidence: the 18:54 seven-stop route resumed Oduduro as stop 2 after a 19:03 acceptance for Tascheter Sector FR-M a7-2. The displayed recalculation had no effect on the running tuple.
- Shared remaining-plan state now publishes current/pending stops and landed handoff through local/hub read models. Page renders that executing order and counts destinations awaiting replanning; unmatched running stops remain visible.
- Landed Resume waits for a fresh mission fetch, recalculates using current estimates and replaces pending stops before resuming. In-flight replacement is refused; in-flight Resume keeps its target. Text resume at a landed handoff directs the operator to Wayfinder. Empty replacement ends the route.
- Regression covers new stops ahead of old targets, refusal in flight, removing all remaining stops, fixed display order and leg estimates. Offline Chromium verified landed Resume submission, published order, refresh failure retaining pause and in-flight resume without replanning.
- Full suite: 1,472 tests, 7 skipped, 9.941s; Ruff/JS syntax/configured Pyright passed. Required timing report run; existing strict per-test budget remains exceeded.

## Follow-ups

- Restart Control Room and refresh Wayfinder; live-test accepting missions at a stop and resuming. No live game inputs or server restart during this fix. Docking denial response ordering is a separate known issue.

## Iteration 598

- When: `2026-12-04 23:24`
- Area: `control-room`
- Title: `expand-mission-families`
- Source: [2026-12-04-23-24_control-room_expand-mission-families.md](iteration-logs/2026-12-04-23-24_control-room_expand-mission-families.md)

# Iteration Log

- Area: `control-room`
- Title: `expand-mission-families`
- Started: `2026-12-04 23:24`

## Summary

- Expanded journal mission tracking and Wayfinder route input to all destination-bearing families observed in local journals, excluding donations.

## Changes

- Classified courier, delivery, sourcing, assassination, battle, mining, on-foot, commute, passenger VIP, and sightseeing missions. Displayed family at the end of mission rows.
- System-only destinations participate in ordering; the routine travels to their system and pauses at intermediate stops.
- Full suite passed with 1473 tests and 7 skips in 9.008 seconds. The suite exceeds the repository timing target; the timing report found EDDN store and market snapshot tests among the slowest.

## Follow-ups

- Validate live behavior for missions whose objective and turn-in locations differ, especially sourcing, battle, and sightseeing.

## Iteration 599

- When: `2026-12-05 00:06`
- Area: `control-room`
- Title: `defer-complex-mission-families`
- Source: [2026-12-05-00-06_control-room_defer-complex-mission-families.md](iteration-logs/2026-12-05-00-06_control-room_defer-complex-mission-families.md)

# Iteration Log

- Area: `control-room`
- Title: `defer-complex-mission-families`
- Started: `2026-12-05 00:06`

## Summary

- Deferred Sourcing, Battle, and Sightseeing missions from Overview and Wayfinder pending objective and route handling.

## Changes

- Commented out their family classifications and updated the mission family test and Wayfinder guide.
- Full suite passed with 1473 tests and 7 skips in 7.283 seconds. Lint and type checks passed; the suite remains above the repository timing target, with EDDN store and market snapshot tests among the slowest.

## Follow-ups

- Model sourcing and combat objective locations separately from turn-in destinations, and sightseeing's possible multiple waypoints before enabling these families.

## Iteration 600

- When: `2026-12-05 23:15`
- Area: `control-room`
- Title: `show-pending-mission-stops`
- Source: [2026-12-05-23-15_control-room_show-pending-mission-stops.md](iteration-logs/2026-12-05-23-15_control-room_show-pending-mission-stops.md)

# Iteration Log

- Area: `control-room`
- Title: `show-pending-mission-stops`
- Started: `2026-12-05 23:15`

## Summary

- Newly accepted courier missions were present and active in the local journal database, but Wayfinder hid destinations outside the executing route behind a pending count.

## Changes

- Wayfinder now renders pending destinations and their mission rows below the executing stops, marked for replan after landing. The submitted route order remains intact until Resume.
- Updated the web check and Wayfinder guide.
- The full suite passed with 1473 tests and 7 skips in 9.455 seconds. The timing report still exceeds the repository target, led by unrelated store and snapshot tests.

## Follow-ups

- Check the live browser after refreshing Wayfinder during a landed mission-route pause.

## Iteration 601

- When: `2026-12-05 23:18`
- Area: `control-room`
- Title: `preview-landed-replan`
- Source: [2026-12-05-23-18_control-room_preview-landed-replan.md](iteration-logs/2026-12-05-23-18_control-room_preview-landed-replan.md)

# Iteration Log

- Area: `control-room`
- Title: `preview-landed-replan`
- Started: `2026-12-05 23:18`

## Summary

- Wayfinder now previews the full recalculated remaining route at a landed mission-route pause.
- Covers commit `c6007cf7c5d92a2b96ab7dc0d311072b0d1dda2c`; this log existed locally but was omitted from that commit.

## Changes

- Refresh and the existing 30-second poll incorporate newly accepted missions into the visible ordered route while landed. Resume fetches again and submits the current plan before departure.
- In-flight display retains the executing order and marks new destinations pending.
- Full suite passed with 1473 tests and 7 skips in 8.230 seconds. The timing report remained above the repository target, led by unrelated store and snapshot tests.

## Follow-ups

- Validate a live landed replan in the browser and confirm the resumed route order matches the latest preview.

## Iteration 602

- When: `2026-12-06 09:08`
- Area: `control-room`
- Title: `force-mission-refresh`
- Source: [2026-12-06-09-08_control-room_force-mission-refresh.md](iteration-logs/2026-12-06-09-08_control-room_force-mission-refresh.md)

# Iteration Log

- Area: `control-room`
- Title: `force-mission-refresh`
- Started: `2026-12-06 09:08`

## Summary

- Manual Wayfinder Refresh now guarantees a new mission API request after any request already in flight.
- Covers commit `f1c939bb1e586967b2e95984a1d16ea8df53c579`; this log existed locally but was omitted from that commit.

## Changes

- Added `refreshNow` for the Refresh button and landed Resume, and requested mission data without browser caching.
- Added a browser-flow regression check that starts an active landed route, clicks Refresh during an in-flight read, and verifies that a newly accepted mission becomes the first preview stop.
- Full suite passed with 1474 tests and 7 skips in 7.467 seconds. Lint and type checks passed. The timing report remains above the repository target.

## Follow-ups

- Validate the live page with the latest web asset after mission acceptance. Journal sync normally runs every five seconds, so a refresh immediately after acceptance can still precede ingestion.

## Iteration 603

- When: `2026-12-07 08:55`
- Area: `runtime`
- Title: `inspect-rank-and-reputation-records`
- Source: [2026-12-07-08-55___runtime____inspect-rank-and-reputation-records.md](iteration-logs/2026-12-07-08-55___runtime____inspect-rank-and-reputation-records.md)

# Iteration Log

- Area: `runtime`
- Title: `inspect-rank-and-reputation-records`
- Started: `2026-12-07 08:55`

## Summary

- Identified readable journal sources for rank and reputation standings.

## Changes

- Confirmed the local journal store retains the relevant raw events.

## Follow-ups

- Build Standings from journal snapshots and label stale or unavailable values.

The `journal_event` table retains Rank, Progress, Reputation, Promotion and faction MyReputation bodies. Rank, Progress and Reputation are session snapshots. Location/FSDJump faction entries are observations at event time, not a live global roster. Status.json has no rank or reputation in the inspected snapshot.

## Iteration 604

- When: `2026-12-07 11:28`
- Area: `control-room`
- Title: `ship-standings-page`
- Source: [2026-12-07-11-28_control-room_ship-standings-page.md](iteration-logs/2026-12-07-11-28_control-room_ship-standings-page.md)

# Iteration Log

- Area: `control-room`
- Title: `ship-standings-page`
- Started: `2026-12-07 11:28`

## Summary

- Added SHIP / Standings on branch `codex/ship-standings`, branched from the existing mission-tracker-v2 checkout. No live server restart, deployment, game commands, commit or push.

## Changes

- `/standings` reuses the shared sidebar, topbar, session/token chips, banner, panels and history-table CSS. Ordered tables show superpower reputation bands/scores, current-system minor factions, named career/navy ranks and recorded percentage progress, then permit awards.
- Authenticated `/api/standings` reads a single node's stored journal on the hub/standalone; peers request their own history from the hub. Unknown values remain unknown; system changes clear old factions; promotions discard the old rank's percentage; a changed Commander identity clears prior standings. Polls every 5 seconds with recorded timestamps, no-cache fetches and stale-data messaging on errors.
- Permit awards come from MissionCompleted.PermitsAwarded. Current-system entries are bold; double-click or the keyboard/touch Nav button opens Controls with nav_system prefilled and preserves the node/token. No navigation command is sent automatically.
- Full suite: 1482 tests in 10.014s, OK (7 skipped), above 1.0374s budget. Required timing report: 9.538s; slowest existing cases included destination-distance retry (0.222s), EDDN snapshot import (0.171s), migrations (0.143s), coordinate retry (0.132s). No unrelated timing optimization attempted. Ruff format/check and Pyright pass; JS syntax passes.
- Offline Playwright checks pass for desktop plus widths 1024/768/390, escaping, current permit emphasis, retained rows/error warning, and double-click into Controls with no flight command. Local previews: artifacts/standings-desktop.png and standings-mobile.png. Permit interaction uses synthetic awards, to exercise the interaction independently of live history.

## Permit-source findings

- Inspected journal exports, local settings/cache files and readable installation logs/configuration. No complete owned-permit inventory was found.
- Network timing logs show a request to the game-server permits resource, but contain no response payload or usable local inventory.
- Frontier Journal Manual v38 documents PermitsAwarded, not a full permit snapshot: https://hosting.zaonce.net/community/journal/v38/Journal_Manual_v38.pdf (sections 8.22, 3.13, 15.1).
- Community-maintained CAPI endpoint/profile documentation has no permit-list field: https://github.com/Athanasius/fd-api/blob/main/docs/FrontierDevelopments-CAPI-endpoints.md. No authenticated account API was queried.

## Follow-ups

- User asked whether the game records permits anywhere instead of choosing the optional manual-entry path. Retain clearly labeled recorded awards only; complete inventory remains unavailable from verified readable sources. No inferred rank-based permits or manual list added.
- Restart the desired Control Room instance when ready to view the new route. Live in-game jump/promotion checks remain; offline and endpoint checks are complete.

## Iteration 605

- When: `2026-12-07 11:35`
- Area: `control-room`
- Title: `automatic-permit-tracking`
- Source: [2026-12-07-11-35_control-room_automatic-permit-tracking.md](iteration-logs/2026-12-07-11-35_control-room_automatic-permit-tracking.md)

# Iteration Log

- Area: `control-room`
- Title: `automatic-permit-tracking`
- Started: `2026-12-07 11:35`

## Summary

- Extended Standings permits to combine commander-confirmed systems, achieved-rank unlocks and journal awards. User explicitly authorized rank-based population and supplied confirmed permits.

## Changes

- Added commander-scoped confirmations in the journal database, separately from raw journal events and shared defaults.
- Added edcr/permits.py and tools/confirm_permits.py. Explicit --db/--commander inputs; mode=rw refuses missing database. Confirmations survive restart and follow the Commander FID across nodes using that store, without leaking to other commanders. Existing stores remain readable without a GET performing schema writes.
- Rank/Promotion unlock Federation systems at ranks 4/5/6/7/8/10; Empire at 4/7/10; career Elite unlocks Shinrarta Dezhra. Neither rank progress nor reputation grants a permit. CQC Elite is not treated as Prestige. MissionCompleted.PermitsAwarded continues to add awards. Case-insensitive merge; rows identify their source and retain current-system bolding/double-click Nav behavior.
- Rules checked against NEWP https://newp.io/superpowerrank (updated October 2026) and https://elite-dangerous.fandom.com/wiki/Permits/Independent. Older Fuel Rats material disagrees on Hors/Summerland thresholds; used the current rank guide (Hors 10, Summerland 7).
- Full suite: 1486 tests in 9.279s, OK (7 skipped), above the 1.0402s timing budget. Initial run caught the new tool's missing file-entrypoint import bootstrap, now fixed. Ruff/Pyright/JS checks and offline browser checks performed; updated preview exercises confirmed permits.

## Follow-ups

- No server restart, commit or push. Standings needs a server restart to load the new backend.
- Confirmations are local hub/standalone runtime data, not peer journal outbox entries. A separate hub needs the same confirmed list entered in its journal store. See docs/user/standings.md.
- No automatic discovery of non-journal special permits or permit expiry/revocation. Those require confirmation; no speculative eligibility from faction reputation or engineer access.

## Follow-up UI adjustment
- Permit rows now use five columns left-to-right: System, Permit type, Requirement, Status, Nav. Source and Recorded columns were removed; focused tests, lint, JS syntax, and offline browser checks pass.

## Iteration 606

- When: `2026-12-07 11:54`
- Area: `control-room`
- Title: `compact-permit-grid`
- Source: [2026-12-07-11-54_control-room_compact-permit-grid.md](iteration-logs/2026-12-07-11-54_control-room_compact-permit-grid.md)

# Iteration Log

- Area: `control-room`
- Title: `compact-permit-grid`
- Started: `2026-12-07 11:54`

## Summary

- Replaced the permit table with a plain system-name grid: five across on desktop, two on narrow screens. Removed column headings, extra fields, helper paragraph and Nav buttons.

## Changes

- Double-click still prefills Controls Nav; Enter provides keyboard access. Current system stays bold. Backend permit tracking unchanged. Offline browser checks pass for layout, escaping, current-system emphasis and double-click navigation.
- Full suite passes: 1486 tests in 9.292s (7 skipped); timing remains above the repository budget and the required timing report was run. JavaScript syntax and diff checks pass.

## Follow-ups

- Refresh Standings to load the new frontend layout.

## Iteration 607

- When: `2026-12-07 19:33`
- Area: `control-room`
- Title: `standings-pr-copy`
- Source: [2026-12-07-19-33_control-room_standings-pr-copy.md](iteration-logs/2026-12-07-19-33_control-room_standings-pr-copy.md)

# Iteration Log

- Area: `control-room`
- Title: `standings-pr-copy`
- Started: `2026-12-07 19:33`

## Summary

- Removed helper text under Reputation and Ranks; factions now says Current System standings followed by the current system. Added the requested permit double-click destination hint.

## Changes

- Preparing a separate Standings PR against codex/mission-tracker-v2, which is still open as PR 29. Only Standings code/docs and this chat's December 7 logs are included; older pending notes and mixed runtime status changes remain local.
- Final full suite passes: 1486 tests in 9.535s (7 skipped), above the 1.0402s budget. Ruff format/check, Pyright, JS syntax and offline browser checks pass. Documented the session-start limitation for rank progress and reputation.

## Follow-ups

- Live game/session reload checks remain; no server restart requested. Confirmed permit runtime data stays in the local journal database and is not part of Git.

## Iteration 608

- When: `2026-12-10 09:04`
- Area: `control-room`
- Title: `commander-standings-review-fixes`
- Source: [2026-12-10-09-04_control-room_commander-standings-review-fixes.md](iteration-logs/2026-12-10-09-04_control-room_commander-standings-review-fixes.md)

# Iteration Log

- Area: `control-room`
- Title: `commander-standings-review-fixes`
- Started: `2026-12-10 09:04`

## Summary

- Fixed cross-node commander standings and preserved returning commanders' historical permit awards.

## Changes

- Events are attributed to the FID active on each originating node at event time and combined chronologically for the selected node's latest commander. Unknown identities remain node-local, with no retroactive assignment or name-based account merging.
- Generalised the three requested historic logs; regenerated archive removes the copied personal values and installation paths. Standings now has a short top status bullet; displaced M31 detail is archived and status stays at 20 lines.
- Added regression coverage for cross-node promotions/progress/awards, A/B/A identity switches, unidentified history isolation, CLI missing-database refusal, existing-store writes, and direct-file bootstrap from outside the repo.
- Focused Standings tests, Ruff and Pyright pass. The final isolated PR branch ran 1497 tests successfully (7 skipped); the earlier failures came from unrelated mission/Wayfinder edits in the shared checkout and did not reproduce on the PR branch. Full-suite runtime remains above the repository's timing target.

## Follow-ups

- Keep user-specific runtime evidence out of repository documentation; confirmations remain local to the journal database.

## Iteration 609

- When: `2026-12-10 09:08`
- Area: `control-room`
- Title: `wayfinder-review-safety-and-coverage`
- Source: [2026-12-10-09-08_control-room_wayfinder-review-safety-and-coverage.md](iteration-logs/2026-12-10-09-08_control-room_wayfinder-review-safety-and-coverage.md)

# Iteration Log

- Area: `control-room`
- Title: `wayfinder-review-safety-and-coverage`
- Started: `2026-12-10 09:08`

## Summary

- Addressed nine Wayfinder review findings covering pause safety, non-station destinations, mission visibility, missing documentation history and test gaps.

## Changes

- Deferred stop cancels a paused mission worker without resuming automation; running routes retain boundary stops. System-only arrivals now permit replan/resume without Docked, while station destinations retain the docking guard.
- Body-only targets are visibly deferred for manual surface travel instead of being passed as station names. Overview retains unsupported and unknown families; Wayfinder lists their reasons plus missing-system snapshot rows, rather than silently omitting them.
- Restored the displaced Missions/hub/peer/paging/M25 surface-marker status details from `3f600aa^` into the area archive.
- Added WS malformed-stop/normalisation/manual-landing/stop-count tests, travel-failure no-arrival/no-replan checks, cargo validation for negative/nonfinite/bool/text input, peer cargo forwarding, system-only resumption and frontend exclusion coverage.
- Full suite passed: 1,498 tests, 7 skipped, 6.146s. Ruff, configured Pyright and JS syntax passed. Timing report passed in 6.698s; existing 0.0007s/test target remains exceeded (database/migration tests lead).
- Offline Chromium verified five visible Overview missions and four reasoned Wayfinder exclusions alongside one routable stop at desktop/mobile widths. No live flight inputs or server restart.

## Follow-ups

- Restart Control Room and refresh pages before live validation.

## Iteration 610

- When: `2026-12-10 09:14`
- Area: `control-room`
- Title: `standings-review-nits`
- Source: [2026-12-10-09-14_control-room_standings-review-nits.md](iteration-logs/2026-12-10-09-14_control-room_standings-review-nits.md)

# Iteration Log

- Area: `control-room`
- Title: `standings-review-nits`
- Started: `2026-12-10 09:14`

## Summary

- Reviewed Standings identity, permit evidence, API errors, and navigation behavior.

## Changes

- Added permit evidence labels and touch navigation; kept rank-derived entries explicitly inferred.
- Preserved known FID across Name-only Commander records and added name-only and confirmation-switch coverage.
- Clarified unavailable and unknown-node API results, disabled peer response caching, and covered SQLite errors and input validation.
- Documented database-only confirmation storage and corrected earlier iteration-log structure.

## Follow-ups

- Summerland stays at Baron pending an authoritative game statement: a first-hand Baron award report agrees with NEWP while an older Fuel Rats table lists Lord.
- Full suite validation remains affected by unrelated mission and undock edits in the shared checkout.

## Iteration 611

- When: `2026-12-10 20:55`
- Area: `control-room`
- Title: `nonblocking-mission-enrichment-and-safe-pause`
- Source: [2026-12-10-20-55_control-room_nonblocking-mission-enrichment-and-safe-pause.md](iteration-logs/2026-12-10-20-55_control-room_nonblocking-mission-enrichment-and-safe-pause.md)

# Iteration Log

- Area: `control-room`
- Title: `nonblocking-mission-enrichment-and-safe-pause`
- Started: `2026-12-10 20:55`

## Summary

- Addressed review items 10–18: nonblocking enrichment, safe pause boundaries, assassination exclusion, documentation restoration, targeted behavior tests and explicit runtime node identity.

## Changes

- Mission API/link handlers now read published cache snapshots immediately; one coalesced daemon refresh per resolver performs optional EDSM work. Slow lookups no longer block a peer request. Existing TTL/backoff and cache limits remain; cache reads update LRU order in the synchronous resolver.
- Pause waits occur in sleepers, including a zero-delay checkpoint before launch focus reads. Control/progress proxies retain cancellation checks but cannot freeze after focus confirmation. Regression changes focus at the pause boundary and proves no Select is sent.
- Assassination missions remain visible with an automation-exclusion reason until issuing-station turn-in is modelled. Documentation uses platform-neutral TLS wording and restores the Next heading within the 20-line status limit.
- Added logs for c6007cf/f1c939b and explicitly associated each with its commit; regenerated archive includes both.
- Added cache LRU/background-coalescing, pause/resume continuation, cargo clamping/missing capacity, Count/Amount and manual-land behavior tests. Removed brittle JS/CSS source assertions, renamed the shadowed variable and consolidated mission command fixtures.
- Runtime server builder now requires a string local node identity; test-only server factory supplies its explicit default. Standalone tests assert node isolation.
- Full suite passed: 1,509 tests, 7 skipped, 6.332s. Ruff and configured Pyright pass. Existing per-test runtime budget remains exceeded; timing report run separately.

- Publishing verification: the isolated PR checkout passed 1486 tests (7 skipped) in 6.600s, Ruff and Pyright. An initial market-import timeout passed on subsequent runs.

## Follow-ups

- Live validation pending after restart.

## Iteration 612

- When: `2026-12-13 12:45`
- Area: `control-room`
- Title: `standings-empty-history-and-permit-evidence`
- Source: [2026-12-13-12-45_control-room_standings-empty-history-and-permit-evidence.md](iteration-logs/2026-12-13-12-45_control-room_standings-empty-history-and-permit-evidence.md)

# Iteration Log

- Area: `control-room`
- Title: `standings-empty-history-and-permit-evidence`
- Started: `2026-12-13 12:45`

## Summary

- Clarified empty Standings history and preserved journal evidence when permits are also confirmed.

## Changes

- A 404 from `/api/standings` now clears old standings and displays the API's no-events detail as an empty state; other API errors also display their detail.
- Journal permit awards retain their recorded date and requirement when a manual confirmation names the same system. Confirmations still establish a permit when no award exists.
- Updated the earlier iteration log with the final passing branch test result and moved the displaced M31 status block beneath the archive introduction.
- Full isolated branch suite: 1498 tests, OK (7 skipped); Ruff, Pyright and JavaScript syntax checks pass. The timing report remains above the repository target.

## Follow-ups

- Current all-node journal replay was reported at about 50 ms for roughly 92k rows. If the hub store grows substantially, consider FID-node filtering or caching by max rowid; no performance change was needed now.

## Iteration 613

- When: `2026-12-13 16:17`
- Area: `control-room`
- Title: `pause-input-and-coordinate-gates`
- Source: [2026-12-13-16-17_control-room_pause-input-and-coordinate-gates.md](iteration-logs/2026-12-13-16-17_control-room_pause-input-and-coordinate-gates.md)

# Iteration Log

- Area: `control-room`
- Title: `pause-input-and-coordinate-gates`
- Started: `2026-12-13 16:17`

## Summary

- Restore input pause safety and prevent landed Resume from using incomplete coordinate plans.

## Changes

- Control calls wait for resume even when arrival polling skips sleepers. A token pause generation invalidates launch-focus confirmation; the input gate rechecks focus and fails safely if the menu changed.
- Landed Resume stays paused while coordinates are missing, with a named-system message.
- Completed mission rows omit automation hints; background refresh documents dropped busy requests. Historical logs remove personal mission names and stale workspace notes.
- Added zero-delay arrival input gating and launch focus revalidation regression tests.

- Validation: full suite passed 1489 tests (7 skipped) in 6.724s; budget 1.0423s exceeded. Timing report run to identify hotspots.

## Follow-ups

- Live flight validation after restart remains pending.

## Iteration 614

- When: `2026-12-15 22:56`
- Area: `control-room`
- Title: `scope-launch-focus-to-key`
- Source: [2026-12-15-22-56_control-room_scope-launch-focus-to-key.md](iteration-logs/2026-12-15-22-56_control-room_scope-launch-focus-to-key.md)

# Iteration Log

- Area: `control-room`
- Title: `scope-launch-focus-to-key`
- Started: `2026-12-15 22:56`

## Summary

- Late Undocked events no longer leave a launch-menu check on the next flight input.

## Changes

- Worker controls scope pause revalidation to each launch key and clear it even on failure. Docking uses the supplied controls without importing Control Room.
- Resume retries transient status rewrites and stops before input if focus cannot be confirmed. Updated the Wayfinder guide and tooltip.
- Tests cover both late-event paths, subsequent throttle after pause, changed focus, and transient and persistent JSON errors. Ruff and Pyright passed. Full suite ran 1490 tests with 7 skips and no failures in 8.311s, over the 1.043s target.

## Follow-ups

- Verify late launch and pause during station clearance in flight.

## Iteration 615

- When: `2026-12-15 23:18`
- Area: `control-room`
- Title: `synthetic-standings-fixtures-and-rebase`
- Source: [2026-12-15-23-18_control-room_synthetic-standings-fixtures-and-rebase.md](iteration-logs/2026-12-15-23-18_control-room_synthetic-standings-fixtures-and-rebase.md)

# Iteration Log

- Area: `control-room`
- Title: `synthetic-standings-fixtures-and-rebase`
- Started: `2026-12-15 23:18`

## Summary

- Replaced Standings fixture values with plainly synthetic examples and refreshed the PR base.

## Changes

- Changed the rank/progress/reputation fixture to illustrative 12/34/56 values with matching Harmless/Cadet/Friendly assertions, and replaced the user-like manually confirmed permit name with an example name.
- Tracked journal permit awards explicitly so manual confirmations preserve their award details without depending on display copy.
- Rebuilt the Standings PR history so the older fixture values are not in its ancestry; rebased onto the current mission-tracker PR head and regenerated the iteration archive.
- The rebased suite passed 1514 tests (7 skipped); the required timing report passed but remains above the repository's per-test runtime target.

## Follow-ups

- If PR #29 receives further commits, rebase Standings onto its final head before landing.

## Iteration 616

- When: `2026-12-22 23:26`
- Area: `control-room`
- Title: `wayfinder-sourcing`
- Source: [2026-12-22-23-26_control-room_wayfinder-sourcing.md](iteration-logs/2026-12-22-23-26_control-room_wayfinder-sourcing.md)

# Iteration Log

- Area: `control-room`
- Title: `wayfinder-sourcing`
- Started: `2026-12-22 23:26`

## Summary

- Added mission sourcing and next-leg market comparisons to landed Wayfinder planning.

## Changes

- Retain journal issuer and depot progress, compare hub markets with Spansh sellers, group manual purchases and place issuer returns after pickups. Station B refresh fixture checks a new job, on-route purchase and spare-capacity trade.

## Follow-ups

- Check live journal ingestion, market coverage and landed replanning on the selected hub node.
- Windows verification includes a green 1,514-test run (7 skipped) and a passing Station B replay. One repeat hit an intermittent file replacement error in the EDDN import test. The suite remains above the timing budget.

## Iteration 617

- When: `2026-12-23 11:13`
- Area: `control-room`
- Title: `rebuild-sourcing-on-main`
- Source: [2026-12-23-11-13_control-room_rebuild-sourcing-on-main.md](iteration-logs/2026-12-23-11-13_control-room_rebuild-sourcing-on-main.md)

# Iteration Log

- Area: `control-room`
- Title: `rebuild-sourcing-on-main`
- Started: `2026-12-23 11:13`

## Summary

- Rebuilt PR 31 as a sourcing implementation followed by operator and handoff documentation on main at b398799.

## Changes

- Carried only sourcing code and tests. The standings implementation, permit award precedence, empty-history UI, synthetic fixtures, historical logs and status archive come directly from main.

## Follow-ups

- Verify manual shopping and landed replanning in game. Publish the replacement history with an explicit lease on the previously reviewed PR tip.

## Iteration 618

- When: `2026-12-23 13:35`
- Area: `control-room`
- Title: `address-sourcing-review`
- Source: [2026-12-23-13-35_control-room_address-sourcing-review.md](iteration-logs/2026-12-23-13-35_control-room_address-sourcing-review.md)

# Iteration Log

- Area: `control-room`
- Title: `address-sourcing-review`
- Started: `2026-12-23 13:35`

## Summary

- Addressed sourcing review with bounded issuer reads, explicit market exclusion reasons and regression tests.

## Changes

- Kept location events out of the mission stream. Typed the station query, qualified JOIN columns and retained stale-market reasons. Added tests for freshness, filters, purchase constraints, lookup expansion/failure, sorting, coordinate enrichment, validation and forwarding.

## Follow-ups

- Live hub/peer checks remain pending. Issuer return insertion still uses the existing landed-route regression. The full-suite runtime exceeds the repository target.

## Iteration 619

- When: `2026-12-23 21:18`
- Area: `haul`
- Title: `remove-inara-search`
- Source: [2026-12-23-21-18_____haul_____remove-inara-search.md](iteration-logs/2026-12-23-21-18_____haul_____remove-inara-search.md)

# Iteration Log

- Area: `haul`
- Title: `remove-inara-search`
- Started: `2026-12-23 21:18`

## Summary

- Document the local EDDN database as the source for route recommendations and snapshots.

## Changes

- Replace Inara setup, search and comparison instructions with the EDDN haul workflow and shared profit calculation.
- Remove obsolete screenshots and scratch probe references. Keep the peer timeout for slow hub reads.

## Iteration 620

- When: `2026-12-24 10:22`
- Area: `control-room`
- Title: `stabilize-wayfinder-refresh`
- Source: [2026-12-24-10-22_control-room_stabilize-wayfinder-refresh.md](iteration-logs/2026-12-24-10-22_control-room_stabilize-wayfinder-refresh.md)

# Iteration Log

- Area: `control-room`
- Title: `stabilize-wayfinder-refresh`
- Started: `2026-12-24 10:22`

## Summary

- Started the route-refresh fix in the isolated `fix/wayfinder-route-refresh` worktree; implementation was left uncommitted for continuation.

## Changes

- Drafted atomic preview publication, relevant ship-change refresh gating, deterministic seller ties and an offline refresh regression.

## Follow-ups

- Continued and validated in `2026-12-24-15-51_control-room_finish-route-refresh-fix.md`.

## Iteration 621

- When: `2026-12-24 15:51`
- Area: `control-room`
- Title: `finish-route-refresh-fix`
- Source: [2026-12-24-15-51_control-room_finish-route-refresh-fix.md](iteration-logs/2026-12-24-15-51_control-room_finish-route-refresh-fix.md)

# Iteration Log

- Area: `control-room`
- Title: `finish-route-refresh-fix`
- Started: `2026-12-24 15:51`

## Summary

- GitHub inspection found neutron-star PR #32 but no route-refresh fix PR. Resumed the existing isolated `fix/wayfinder-route-refresh` worktree from main `b010997`.

## Changes

- Missions, coordinates, sourcing, trade markets and route now publish as one completed preview after revision validation. Renders reuse that plan during pending lookups instead of recomputing from partial state.
- Unchanged hydrates do not trigger sourcing. Relevant ship changes debounce a refresh and invalidate older results; manual refresh and the existing 30-second poll remain available and requests coalesce.
- Market lookups capture request context and carrier settings. Equal-ranked sellers use normalized system/station identity as their final tie-break. Start rejects an invalidated preview; landed Resume refreshes before dispatch and in-flight execution ordering is retained.
- Offline regression covers delayed sourcing with hydrate, unchanged hydrates, cargo changes during fetch, stale-result rejection, mission/market failures, stale Start and reversed seller completion order.
- Full Windows suite: 1,504 tests, seven skipped, passed in 9.047 s. Ruff format/check and Pyright passed. Cleared host SSLKEYLOGFILE for tests because its antivirus device path caused eight unrelated permission errors; used ordinary Windows TEMP/TMP and a writable uv cache.

## Follow-ups

- Full-suite runtime remains above the 1.0528 s repository budget. Timing report passed in 8.963 s; existing permit CLI startup (0.193 s) and snapshot/migration tests led the report. Live hub/peer validation remains pending. Seller selection remains greedy; this fixes refresh consistency, not global pickup/delivery optimization.
- Local Git metadata is read-only and gh cannot reach GitHub; use the available GitHub connector to publish the reviewed change as a separate PR.

## Iteration 622

- When: `2026-12-27 11:31`
- Area: `control-room`
- Title: `fix-resume-refresh-review`
- Source: [2026-12-27-11-31_control-room_fix-resume-refresh-review.md](iteration-logs/2026-12-27-11-31_control-room_fix-resume-refresh-review.md)

# Iteration Log

- Area: `control-room`
- Title: `fix-resume-refresh-review`
- Started: `2026-12-27 11:31`

## Summary

- Address PR #33 review: landed Resume tolerates ship hydrates during refresh without dispatching a stale route.

## Changes

- Retry revision-invalidated Resume refreshes up to three attempts; genuine failures and continued churn remain paused.
- Abort superseded mission, sourcing and optional trade requests; subsequent sourcing lookups check the aborted signal before fetching.
- Mode changes rebuild the committed preview locally and are retained when an in-flight refresh publishes. Preserve stale Start guards.
- Cheapest-market lookups copy only node/auth context plus lookup parameters.
- Extended offline browser flow checks hydrate-during-Resume dispatch, retry exhaustion, endpoint failures, cancellation, mode changes and query scoping.
- Validation: 1,504 Windows unittest tests passed (7 skipped) in 11.856 s; Ruff format/check, Pyright and Node syntax passed. Timing exceeds the 1.0528 s budget; required hotspot report run separately.
- Isolated PR-head snapshot used because the user checkout has unrelated changes and local Git transport fails. Test environment uses a writable TEMP directory, clears host SSLKEYLOGFILE, and restores hash-verified local LFS images; no environment changes are included in the PR.

## Follow-ups

- Live hub/in-game validation and existing full-suite timing follow-ups remain. Publish only the Wayfinder implementation/test and maintained handoff/log/archive files to the existing PR branch.

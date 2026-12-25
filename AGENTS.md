# AGENTS

## Purpose

This repository is being refactored from a Windows-only Elite Dangerous autopilot prototype into a macOS-first project that keeps future Windows compatibility in mind.

Near-term work should optimize for:

- macOS runtime support
- Elite Dangerous running through CrossOver
- explicit user configuration for paths and hotkeys
- separation of platform-specific code from autopilot logic

## Current Direction

The immediate product goal is not a full rewrite and not a full-featured autopilot. The macOS MVP portability milestone is complete. Current work focuses on journal-driven routines (haul, travel), the Control Room web surface, and the hub. Computer vision is out of scope: routines read the journal and `Status.json`, never the screen.

See [docs/status/README.md](docs/status/README.md) for the maintained status entrypoint, current area breakdown, and which area files to read before resuming work.

`docs/status/*.md` are the canonical maintained current-state handoff documents for this repo. They are not frozen snapshots and they are not rolling logs.

- Read `docs/status/README.md` plus the relevant `docs/status/<area>.md` files before starting substantial work.
- Update only the affected `docs/status/<area>.md` files at the end of any session that changes project understanding, port status, completed work, open gaps, or recommended next steps for that area.
- Keep each `docs/status/<area>.md` concise, current, and bounded to at most 20 lines so the next agent can resume from it directly.
- Each status file should contain only high-value current truth: active capabilities, key caveats, and next steps for that area. Iteration logs hold chronology and detail.
- When adding bullets to `docs/status/<area>.md`, insert new bullets at the top of the relevant section so the newest current handoff detail is encountered first.
- Before adding a new bullet to an area status file, check whether the same idea is already present in different words. If it is, update the existing bullet in place instead of adding a parallel one.
- If a `docs/status/<area>.md` file would exceed 20 lines, first compress or replace older bullets that no longer reflect the latest truth. If it still does not fit, move the displaced older bullets into `docs/status/archive/<area>.md`.
- When archiving trimmed status content, prepend the newest archive block at the top of `docs/status/archive/<area>.md`.
- Do not read the whole `docs/status/archive/<area>.md` file just to prepend a new block. Read only enough of the top of the file to insert the new archive block correctly.
- `docs/status/*.md` are handoff documents, not policy documents. If a working rule, architectural constraint, or style preference belongs in `AGENTS.md`, put it there once and keep the area status files focused on current repo truth.

Use [docs/iteration-logs/](docs/iteration-logs/) for concise per-iteration notes.

- Create one iteration log file for each substantive work session that changes project understanding, status, code, docs workflow, or recommended next steps.
- Name each file `YYYY-MM-DD-HH-MM_<area>_<title>.md`.
- `_` separates fields; `-` separates words inside each field.
- `<area>` is a short kebab-case slug center-padded with underscores to width `12` so `control-room` fits exactly. Example: `2026-06-11-13-45_____docs_____iteration-log-migration.md`.
- Always create iteration logs with `uv run python3 tools/iteration_logs.py new "<area>" "<title>"`; do not handcraft filenames. `<title>` must already be lowercase kebab-case (e.g. `remove-cv-and-rename-edap-to-edcr`); the tool rejects spaces.
- Do not hand-edit an iteration number anywhere; derive it from `docs/iteration-logs/` with `uv run python3 tools/iteration_logs.py next-number` or the generated archive.
- `docs/iteration-archive.md` is maintained current from `docs/iteration-logs/`; refresh it whenever iteration logs change before committing, pushing, or opening a PR.
- If `docs/iteration-archive.md` conflicts during a merge or rebase, do not resolve the generated file by hand; regenerate it with `uv run python3 tools/iteration_logs.py render-archive`, then stage the regenerated result.
- Run `uv run python3 tools/iteration_logs.py validate` before committing, pushing, or opening a PR so invalid iteration-log filenames are caught before archive generation or review.
- Treat `docs/status-archive.md` as legacy cold storage for displaced older status/session content from the pre-iteration-log and pre-area-status workflows. Do not open or read it during normal work unless the user explicitly asks for archive/history detail or you are blocked and need older context that is not available in `docs/status/` or `docs/iteration-logs/`.

## Testing

- Use `uv run python3 -m unittest` to run tests, not pytest.
- Run a single file: `uv run python3 -m unittest tests/test_foo.py`
- Run all tests: `uv run python3 -m unittest discover -s tests`
- Do not use the bare system interpreter for test runs; the repo's `uv` environment is the required test entrypoint.
- After implementing any feature or code change, run the full suite with `uv run python3 -m unittest discover -s tests` before wrapping up.
- After implementing any feature or code change, use the runtime reported by the preceding `uv run python3 -m unittest discover -s tests` command as the timing check and keep the full-suite runtime at or under `0.0007` seconds per executed test. If that command reports a runtime slower than `tests_run * 0.0007` seconds, run `UV_CACHE_DIR=/private/tmp/uv-cache uv run python3 tools/report_test_timing.py --top 10 --sort slowest` to identify what is dragging runtime down.
- To time one file, pass its dotted module name: `tools/report_test_timing.py tests.test_hub_relay`. A file path reports a `_FailedTest`.
- Before optimizing a test hotspot, confirm it by wall clock: run the file a few times with and without the change (`git stash`) and compare `Ran N tests in`. cProfile inflates pure-Python calls such as JSON encoding several times over.
- Scripted or headless checks against a live Control Room or hub connect with the shared token as the active operator, so they can change the node's state: opening `/haul#route=…` selects that route and saves it on the viewed node. For a look-only check, open `/haul` without a `#route=` fragment. To view a hub peer, pass `node=<node_id>` (not `view_node`); the IDs come from `/api/nodes`.

### Lint

- Before committing, run `uv run ruff format .` and `uv run ruff check .`.
- Before committing, run `uv run --group typecheck pyright`.

### GitHub Actions Checks

- When operating on GitHub for this repo, use `gh` commands by default for PRs, issues, Actions, releases, and other repo interactions rather than browser/manual UI flows.
- Use compact `gh` queries first so Actions debugging does not flood context.
- Recent run summary: `gh run list --limit 8 --json databaseId,workflowName,displayTitle,headBranch,event,status,conclusion,updatedAt`
- Single run job summary: `gh run view <run-id> --json databaseId,workflowName,displayTitle,headBranch,event,status,conclusion,jobs,updatedAt`
- Failed-step logs only when needed: `gh run view <run-id> --job <job-id> --log-failed`
- Default to summarizing failing jobs, failing test names, and a few key error lines. Do not pull full logs or broad JSON payloads unless the compact view is insufficient.
- Keep Discord failure notifications enabled for GitHub Actions. New or substantially rewritten workflows must continue to trigger the repo-wide `DISCORD_WEBHOOK_URL` failure notification path instead of bypassing or replacing it silently.
- Before pushing any change that adds or edits `.github/workflows/*.yml`, validate the changed workflow YAML locally with `uv run python3 -c "import sys, yaml; [yaml.safe_load(open(path, encoding='utf-8')) for path in sys.argv[1:]]" <workflow-files...>` and fix any parse errors before push or PR update.

## Working Rules

- Every push to `main` deploys the VPS EDDN listener within about 10 minutes of a green `Tests` run. A schema change to an existing table must be a step in the `MIGRATIONS` ladder in `edcr/eddn/store.py`. New tables can still use `IF NOT EXISTS`.
- The VPS publishes snapshots from `main`, and released clients reject newer manifest schemas. Wait until a release carrying the new `SCHEMA_VERSION` has shipped and users have had time to update before bumping it on `main` in `edcr/eddn/store.py`.
- Keep platform-specific code isolated behind interfaces.
- Prefer explicit configuration over hardcoded paths.
- Treat macOS as the primary target until the diagnostic path is stable.
- Preserve existing OpenCV/navigation behavior unless a change is required for portability.
- Make incremental changes that are easy to validate.
- Treat `main` as the active rolling-update branch. Do not assume or document a long-lived `dev` branch workflow; use tags to mark stable features and releases.
- Never use `git reset --hard` as a first option. Always consider safer alternatives first, and if a hard reset truly seems necessary, consult the user before doing it.
- Keep mutating git operations strictly sequential. Do not run `git add`, `git commit`, `git push`, `git amend`, `git rebase`, `git checkout`, or similar write operations in parallel tool calls, because `.git/index` lock races can corrupt or block the workflow; parallelize only read-only inspection commands.
- Prefer strong non-optional types when production/runtime callers always provide a value. Do not widen production APIs to `Optional[...]` just because tests want to omit an argument.
- When tests need silent progress/announcement-style hooks, pass an explicit no-op helper or lambda from the test instead of relying on `None` in the runtime signature.
- Do not give production code default no-op callback parameters. Production-facing APIs must require explicit callbacks; shared no-op callbacks are allowed only in tests or test-local wrappers/helpers.
- Prefer semantic Elite action dispatch through bindings lookup very strongly over direct raw key input. Use raw key injection only when there is no viable semantic action path, keep that exception narrowly scoped, and confirm the runtime assumption with the user before baking a raw key into production behavior.
- Routines that walk game menus must confirm the current screen before every key that could reach Launch, using Status.json GuiFocus or a journal event. Presses get lost, especially at low VR frame rates, and a blind UI_Down/UI_Select from the docked menu can launch the ship.
- If you add, remove, rename, or reorder top-level `README.md` sections, update the hand-written README table of contents in the same change. GitHub exposes an automatic Outline menu, but it does not replace the inline TOC block in the file.
- When writing or updating tests, consider cross-platform behavior explicitly: avoid hardcoded path separators in expectations, and use TOML literal strings (`'...'`) for interpolated filesystem paths so Windows backslashes do not turn into invalid escapes.
- If implementation reveals a new runtime or behavioral assumption, verify it with the user before baking it into defaults, heuristics, or policy-level behavior.
- If the hub already has the data a page needs, the hub answers it, even when the page has another node picked. Example: with a peer picked, Config's trip time is computed by the hub from that peer's ship, without asking the peer. Only ask a node for what exists on that node alone, such as its own journal files.
- Don't silently hide items that miss a threshold or filter. Show them marked with the reason, or say how many were left out. Example: the trip time ship picker lists a ship with 27 legs as `27 legs, under 30: pooled` instead of dropping it.

### Manual Harness Scope

- Keep `ship_controls.py` as the human test surface for live in-game control testing.
- Add only the smallest features that materially improve manual verification loops.
- Avoid turning it into a second app, console, or long-term runtime surface.

### Manual Test Sequencing

- When generating test sequences with contradictory actions, leave time between them so the effect is observable. Examples: `SetSpeedZero -> SetSpeed100 -> SetSpeedZero`, `RollLeftButton -> RollRightButton -> RollLeftButton`.
- Prefer explicit per-step `delay=` in `ship_controls.py` sequences for this spacing.
- Never collapse repeating actions into a single repeated dispatch without delays. When an action needs to fire multiple times, send separate presses/taps with a delay between them.
- If a control helper exposes `repeat`, it must implement that as repeated single actions with built-in pacing, or the call site should be expanded into explicit separate actions instead.

## Agent Loop

When work is delegated to agents:

- start each agent in its own git worktree on its own branch; do not let multiple agents share the main checkout or a branch
- name the branch and worktree for the slice they own so the result is easy to inspect, test, and clean up
- spawn agents only for narrow, disjoint slices that can be integrated independently
- prefer concrete implementation or verification slices over broad analysis
- require the agent to verify its own work locally when practical
- require the agent to commit its completed slice on its own branch before the parent agent pushes or opens a PR that depends on that work
- require the agent to report changed files, what works, what remains unresolved, and key assumptions
- when two or more slices are genuinely independent and could run concurrently (different files, different concerns, no shared decisions), call that out and ask the user before spawning parallel agents — once approved, dispatch them together rather than serially

After an agent finishes:

- capture the result in the affected `docs/status/<area>.md` files if it changes project understanding, status, or next steps
- capture concise operational detail in a new file under `docs/iteration-logs/` when it is useful to retain but does not belong in `docs/status/<area>.md`
- refresh `docs/iteration-archive.md` after adding or editing iteration logs and before any push or PR that includes them
- update any deeper supporting docs only when the change needs more detail than the relevant `docs/status/<area>.md` file should carry
- integrate and commit the work atomically in logically grouped commits
- remove the agent worktree after its changes are integrated or intentionally discarded so stale checkouts do not accumulate
- when bringing work back from a branch or worktree, keep history linear: prefer cherry-pick or rebase, and do not create merge commits
- close the completed agent once its work has been captured

Do not leave completed agent work floating in the worktree without either committing it or intentionally discarding it.

## Commit Style

Use Conventional Commits for new commits.

Examples:

- `feat: add config loader for macOS journal path`
- `refactor: extract journal parsing from dev_autopilot`
- `docs: update README for macOS-first roadmap`
- `fix: handle missing bindings file gracefully`

## PR Title Style

- Use Conventional Commit style for pull request titles too: `feat: ...`, `fix: ...`, `refactor: ...`, `docs: ...`, `chore: ...`.
- PR titles should describe the net effect of the PR, not enumerate every commit inside it.
- If a PR mixes unrelated work, split it instead of stacking multiple type prefixes into one title.
- For normal feature/fix/refactor/docs PRs, use the matching Conventional Commit type in the PR title.
- Reserve `release: ...` titles for versioned release PRs only when the branch is promoting a specific release.

### Mixed Changesets

- If a commit/review diff mixes concerns or includes unrelated edits, tell the user before committing.
- Offer two options:

1. Detailed approach
- Separate and commit only the relevant hunks/files.

2. Rough approach
- Commit the broader tracked change set to save time/tokens.

- Default to detailed unless the user explicitly prefers speed.

## Release Style

- Tag stable releases as semantic versions like `v1.0.0`.
- Prepare releases manually; do not rely on release PR automation.
- Use a release-prep commit message in the existing style: `chore: prepare vX.Y.Z release`.
- When preparing a release tag, update `pyproject.toml` so `[project].version` matches the release version without the leading `v`.
- If a release prep changes `[project].version`, run `uv sync` so `uv.lock` is refreshed to the same version metadata and commit that lockfile update as part of the release-prep changeset.
- Before tagging a release, run `uv run python3 -m unittest discover -s tests`.
- Push the release-prep commit and the semantic version tag, then publish the GitHub release manually.
- Use GitHub release titles in the form `EDControlRoom vX.Y.Z - <short release label>`.
- Release notes should stay high level: summarize the major operator-facing capabilities, especially `control_room.py`, available routines, and any other significant platform/runtime milestones.

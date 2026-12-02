# 0029: Land PR 27, transport missions (M29)

## Goal

Merge PR 27 (`codex/transport-mission-tracking`): the read-only courier mission log at `/missions` and `GET /api/transport-missions`. First fix the header, the sidebar position, node handling and two small defects, and resolve the conflicts.

## Decisions (user, 2026-12-02)

- Data path stays as in the PR, the same pattern as `/fleet-carrier`: the hub or a standalone node answers from its own journal event store (`answer_transport_missions`). A peer forwards the request to the hub with `ask_hub`. The hub already stores every node's journal events, so no node is asked.
- Whose missions are shown:
  - Hub page: the node picked in the sidebar picker (`EDCRNode`). With no pick, the hub's own node.
  - Peer page: always the peer's own node. A peer ignores `node`, as every other page does.
  - Standalone: its own store.
- Sidebar: move Missions from the Haul group to the Ship group, after Carrier. No other grouping change.
- Header: same markup as `/controls` and `/fleet-carrier`. Host, Target and Role chips, then the token field and Save button. Target and Role are live values from a `/session` WebSocket, as on `/fleet-carrier`. When the socket closes, Role shows `disconnected` and the page reconnects.
- Remove `docs/pr-screenshots/*.png` from the branch and attach the images to the PR body instead.
- Keep the `edcr/bindings_inventory.py` SteamLibrary preset change in this PR. Do not split it out.

## Hub and protocol check

- `REQUEST_TRANSPORT_MISSIONS` is one new constant in `edcr/hub/protocol.py`, registered in the hub's request table. No schema or message change, so it is fine as it is.
- `journal_event` is an existing table, so no `MIGRATIONS` step is needed.
- Server bug to fix: `transport_missions_endpoint` sends the request's `node` to the hub even on a peer. On a peer, always send `own_node.node_id`. Use the query `node` only when `hub_side` is set.

## Slices

Run them one after the other on the PR branch, or in parallel worktrees with these disjoint files. M30 refactors `server/app.py` later, so slice B stays small.

### A. Web page (`web/missions.html`, `web/missions.js`, `web/nav.js`)

- `missions.html` header: copy the `/fleet-carrier` topbar block (title, one-line subtitle, `host-label`, `target-label`, `role-label`, `token-control`). Keep the existing shared classes from `haul-ui.css` and add no new header CSS. Use `brand-sub` "haul control" as the other pages do.
- `missions.js`: add a `/session` WebSocket connect, as in `web/fc-management.js` `connect()`: `client_name: "web-missions"`, the token, `EDCRNode.addTo(params)`. Set `target-label` from hydrate `server_status.input_target_summary` and `role-label` from `event.connection_ready`. On close, show `disconnected` and retry after 3 s. With no token, show nothing more than the existing token prompt.
- Mission fetch: use only `EDCRNode.addTo(params)`. Remove the duplicate `params.set("node", ...)` and the `EDCRNode.choose(query.get("node"))` call, which saves the URL value into localStorage.
- Pagination floor: in `renderMissions`, use `const previouslyShown = Math.max(shownCompleted, INITIAL_COMPLETED);`. Then when the list shrinks below 5 and grows again, it shows 5 again, not the smaller count.
- `nav.js`: move the Missions item into the Ship group, after Carrier.
- Tests: extend `tests/test_transport_missions_web.py` to cover the header chip ids and the Ship group placement, in the existing static-check style.

### B. Server (`edcr/control_room/server/app.py`, `tests/test_transport_missions.py`)

- `transport_missions_endpoint`: `node_id = own_node.node_id` when `peer_link is not None`; the query `node` (or the own node) when on a hub; the own node, or `None` if there is none, on a standalone node. Make no other `app.py` change.
- Test: a peer request with `?node=other` asks the hub for the peer's own node id.

### C. Branch hygiene (integrator, after A and B)

- `git rm docs/pr-screenshots/*.png`. Upload the three images to the PR body with `gh` or the web editor, and replace the `media.githubusercontent.com` links.
- Rebase onto `main`. The only conflicts are `docs/iteration-archive.md` (regenerate with `uv run python3 tools/iteration_logs.py render-archive`) and `docs/status/control-room.md` (keep both sides' bullets, 20 lines at most).
- Add one iteration log for the M29 fixes, then run `uv run python3 tools/iteration_logs.py validate` and the full suite `uv run python3 -m unittest discover -s tests`. Force-push the PR branch.

## Done when

- `/missions` header looks like `/controls`: Host, Target and Role chips, the token field and the amber Save button.
- On a hub, picking a peer shows that peer's missions. A peer shows its own missions, even with `?node=`.
- Missions is listed under Ship in the sidebar.
- No PNGs under `docs/pr-screenshots/`. The PR is mergeable and CI is green.

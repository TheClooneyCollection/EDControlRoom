# M23: haul failures vs input timing

## Status / next step

- Status: read-only investigation done on the data available on the Mac (hub). Not committed.
- Next step: get forge data (PC off) and add per-step failure logging, then re-measure. See Proposals.
- Bottom line: the data does not show a rise in haul failures after either timing change, and neither change is recent. The persisted "aborted" rows mostly record operator stops and Control Room restarts, not routine failures, so they cannot answer the question.

## 1. The two timing changes

| Change | Commit | Date | Notes |
|---|---|---|---|
| Timing randomizer | `f85495a` feat: randomize human-facing input timing | 2026-06-29 08:38 +0100 | `defaults/timing.toml`: log-normal, delay factor clamped 0.85..1.35, hold 0.9..1.2 (min 0.02 s), typing 0.65..1.75. Applied to every `sleeper` built by `make_sleep_sleeper`. Package renamed edap to edcr in `adfd3b2` (11-12), no behaviour change. |
| 0.1 s gap | No commit introduced it. `controls.market.nav_delay_seconds = 0.1` and `controls.hold.minimum_action_seconds = 0.1` come from `c52c65a` (2026-06-07) and `98d8b43`, unified in `5be9402` (2026-07-01). | June 2026 | `market_buy`/`market_sell` default `nav_delay_s=0.1`. |
| Config nav delay reaches haul | `bd14539` fix: apply market nav delay config inside haul routines | 2026-11-09 12:26 UTC | Before this, haul ignored `nav_delay_seconds` and always used 0.1 s. The Deck had set 0.2 s and it only took effect for hauls after this commit. |

So the user's "0.1 s gap is now" is not a new default. If anything, hauls on a node with 0.2 s configured got slower (safer) on 11-09. The randomizer is 5 months old, so it predates every row in the failure data (earliest 2026-11-05). No before/after split of either change is possible from this data.

Real timing risk that does exist: the randomizer clamps a 0.1 s gap to as low as 0.085 s, and list navigation (e.g. UI_Down x36 to Silver at Voltaire Terminal) has no per-press confirmation. Iteration log 2026-11-09-12-25 records buys landing 1 to 3 rows above Silver at 0.1 s, the same symptom as lost key presses.

## 2. Data available

| Source | Coverage | Usable? |
|---|---|---|
| `.control_room_haul_runs.jsonl` (Mac, 103 rows) | 2026-11-05 to 11-11 06:39. 26 rows are `journal_backfill`. | Yes, but ends 11-11. |
| `.control_room_hub_runs.jsonl` (hub copy of peer runs, 69 rows, all node `forge`) | 2026-11-10 to 11-29 | Yes. This is forge's history, already synced to the Mac. |
| `.control_room_journal.sqlite3` (hub event store) | Mac/Deck node `235fee0e...` 05-12 to 11-13; forge node `7c58a6ce...` 06-14 to 11-29 21:30 | Yes, best source for per-docking outcomes. |
| `.control_room_state.json` | Snapshot of 11-13, no run in progress | No signal. |
| `.control_room_server.log*` | 11-28 onward, almost all EDDN status lines. 7 hub lines "run from forge (aborted)". | No routine detail. |
| forge's own logs, Status.json, local runs file | PC is powered off | Unavailable. |
| Elite journals on disk | Not read directly; the event store already holds them | n/a |

Gaps: `warnings` is empty in every one of the 172 run rows (no warning IDs ever recorded, so nothing about retries, top-ups or lost keys). `top_ups` not examined. No per-step failure record exists anywhere; the Status.json `GuiFocus` history is not stored. No Mac/Deck data after 11-13, and no forge data after 11-29.

## 3. Stats

### 3.1 Run rows (completed / aborted), by start day

Mac file (Deck, includes backfill): 11-05 8/1, 11-06 12/0, 11-07 16/13, 11-08 9/1, 11-09 4/5, 11-10 13/17, 11-11 2/2. Total 64 completed, 39 aborted.

Hub file (forge): 11-10 0/2, 11-11 3/1, 11-12 11/2, 11-13 1/3, 11-14 3/1, 11-15 10/2, 11-16 11/2, 11-19 2/1, 11-21 4/0, 11-27 0/2, 11-28 0/5, 11-29 1/2. Total 46 completed, 23 aborted.

Abort reasons in the hub file (23): `resumed mid-run, not a clean run` 9, `restart with stale in-progress run` 8, `stats cleared / new session` 4, `new haul started over stale run` 1, `stats stopped` 1. In the Mac file the same set plus `stats stopped` 17 and one backfill. All 62 aborts are operator stops, clears or Control Room restarts. None is a routine-detected failure. Version bumps (1.23 to 1.42, a deploy and restart each) line up with the abort spikes: 11-07 (13) and 11-10 (17) on the Mac, 11-27..29 on forge (9 aborts, 1 completed, around v1.41/v1.42 tags 11-27 22:53 and 11-29 23:07 and FC page work).

The 11-27..29 forge aborts are 5 on 11-28 alone, and the journal shows that session was the fleet carrier page / probe work at carrier N1L-LHM (Shipyard, CarrierStats, Music), not hauling. It is not a haul failure spike.

### 3.2 Journal proxy: dockings with no trade

For each Docked to Undocked, did a MarketBuy/MarketSell happen. This catches routines that docked but never traded.

| Node | Days | Dockings with no trade |
|---|---|---|
| Mac/Deck | 11-05..11-09 | 4 of 122 |
| Mac/Deck | 11-10..11-11 | 0 of 50 |
| forge | 11-10..11-16 | 11 of 108 (11-11 2, 11-12 1, 11-13 1, 11-14 2, 11-15 4, 11-16 0; 11-10 0) |
| forge | 11-19..11-21 | 1 of 16 |
| forge | 11-27..11-29 | 5 of 20, but all at carrier N1L-LHM (manual or probe visits), so 0 real haul failures |

Median Docked to first trade stays 31 to 43 s on every day with normal hauling (forge 11-28 shows 88 s and 11-29 52 s on tiny samples). Several "no-trade" gaps are long idle or game restarts (Shutdown/Fileheader inside the visit), not failures. The 11-15 forge cluster (4) matches the day the GuiFocus gates were added (`c5f77d9` 18:23, `e231280` 20:57) after live Ashby City failures, and 11-09 Melroy Gateway (4 of 24 dockings lost the open-market presses, per `docs/status/haul.md`).

Not available: breakdown by menu step, dock retry count, ship (the hub rows have no ship), GuiFocus mismatches.

## 4. Hypotheses, ranked

1. **No real increase, measurement artefact (strongest).** Evidence for: no timing commit in the window; aborts are restarts/stops; the 11-27..29 forge "failures" are carrier work; journal proxy is flat at about 2 to 8% of dockings across the whole period. Against: no data after 11-29 and none on forge's actual haul sessions after 11-21, so a recent regression could be invisible. Confirm: have the user name the failing runs, then read forge's journals/Status after it is on.
2. **Lost UI presses at low frame rate (forge VR).** Evidence for: iteration logs 11-09 (rows 1 to 3 above Silver at 0.1 s; open-market presses lost on 4 of 24 Melroy dockings), live GuiFocus findings 11-15, the forge no-trade cluster on 11-15, randomizer clamping 0.1 s to 0.085 s, and no per-press confirmation in list navigation. Against: no number tying losses to the gap itself. Confirm: log per press the GuiFocus/row result and test at 0.1 vs 0.2 s at 45 fps VR.
3. **Fixes not yet deployed on the failing node.** forge ran v1.40.0 on 11-27/28 (before `c5f77d9`, `e231280` shipped in v1.41.0 on 11-27 22:53 per tags; rows show 1.40.0 on 11-27 17:40 to 11-28 20:33). Confirm: check forge's installed version and update.
4. **Game or VR changes** (game update, ED-UP uninstall on 11-14/15, 45 fps limit). The ED-UP removal date lines up with the 11-15 cluster. Confirm: correlate with frame rate and game version from forge.
5. **Routes and stations.** Repeats on Melroy Gateway and Voltaire Terminal (Powerplay security, under-attack) and carriers. The hub rows show the Stross Hub run aborted at stale restart. Confirm: group by route once failures are recorded.
6. **Network / hub link.** Peer runs delivered through an outbox since 11-11, so lost run rows are possible, but nothing shows loss. Confirm: compare forge local runs file with hub copy.

## 5. Proposals

1. Record real failures: add a `failure` field (step, expected GuiFocus, actual GuiFocus, attempt count) to the run row and persist warning IDs. Expected effect: next review can split by step instead of guessing. Cheap, no behaviour change.
2. Stop counting stops/restarts as failures in `stats`: show them on a separate "operator" line (aborts with reasons `stats stopped`, `resumed...`, `restart...`, `stats cleared...`). Expected effect: the abort rate stops spiking on deploy days.
3. Per-action minimum gap: floor the sampled delay for UI navigation at the configured `nav_delay_s` (no sampled value below 0.1 s, or raise the default to 0.15 to 0.2 s, which the Deck already runs at 0.2 s). Expected effect: removes the 0.085 s case. Cost: 36 presses go from 3.6 s to 7.2 s.
4. Confirm before every risky key, as the repo rule requires: for list navigation read Status.json `GuiFocus` before each batch and verify the selected row via `Market.json`/menu events at the end of the walk, retry only when confirmed still in the same screen; never send UI_Select/UI_Down from an unconfirmed docked menu. The existing gates already cover open-market and Launch; the gap is the in-market row walk and sell/buy dialog focus (UI_Left/Up x5).
5. Retry policy: bounded (already 3 attempts), with Back x4 only after confirming GuiFocus, and abort with a spoken reason instead of continuing.
6. Randomizer bounds: raise `min_factor` for delay to 1.0 on UI nav channels (keep jitter upward only) so jitter never shortens a gap. Expected effect: identical average human feel, no shorter presses.
7. Update forge to v1.43.0 and re-run, then measure with proposal 1 in place.

## 6. Handoff

- Open question for the user: which runs did they see failing, and on which node/day? None of the persisted data identifies a failure after 11-16.
- Not done: split Mac/Deck 11-09 before/after `bd14539` (12:26 UTC); the aggregate no-trade rate was 4/122 before and 0/50 after, which hints 0.2 s helps but is a small sample.

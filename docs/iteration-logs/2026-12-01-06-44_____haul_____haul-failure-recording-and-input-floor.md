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

# Iteration Log

- Area: `control-room`
- Title: `show-pending-mission-stops`
- Started: `2026-12-05 23:15`

## Summary

- Newly accepted Tum courier missions were present and active in the local journal database, but Wayfinder hid destinations outside the executing route behind a pending count.

## Changes

- Wayfinder now renders pending destinations and their mission rows below the executing stops, marked for replan after landing. The submitted route order remains intact until Resume.
- Updated the web check and Wayfinder guide.
- The full suite passed with 1473 tests and 7 skips in 9.455 seconds. The timing report still exceeds the repository target, led by unrelated store and snapshot tests.

## Follow-ups

- Check the live browser after refreshing Wayfinder during a landed mission-route pause.

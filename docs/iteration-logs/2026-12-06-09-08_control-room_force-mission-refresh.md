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

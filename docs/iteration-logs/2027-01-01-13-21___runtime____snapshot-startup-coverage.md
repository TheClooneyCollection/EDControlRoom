# Iteration Log

- Area: `runtime`
- Title: `snapshot-startup-coverage`
- Started: `2027-01-01 13:21`

## Summary

- Fresh listener writes no longer prevent startup gap filling on sparse databases.

## Changes

- Check manifest coverage and freshness at startup, report skips, and retain timer file checks. Injected HTTP responses and in-memory SQLite cover startup, offline recovery and newest-wins merging.

## Follow-ups

- None.

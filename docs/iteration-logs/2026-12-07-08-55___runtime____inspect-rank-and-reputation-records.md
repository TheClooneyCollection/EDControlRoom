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

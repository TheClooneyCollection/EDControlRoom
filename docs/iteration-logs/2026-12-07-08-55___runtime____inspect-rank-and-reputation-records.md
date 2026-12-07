# Iteration Log

- Area: `runtime`
- Title: `inspect-rank-and-reputation-records`
- Started: `2026-12-07 08:55`

## Summary

-

## Changes

-

## Follow-ups

-

## Findings
- Local Control Room journal_event SQLite table contains 148 Rank, 148 Progress, 148 Reputation and 24 Promotion records; 977 events contain MyReputation. These are raw journal bodies, with no dedicated rank/reputation state or UI found.
- Latest Rank/Progress/Reputation snapshot is 2026-12-05T11:50:24Z, matching lines 4-6 of Journal.2026-12-05T224811.01.log in the Windows Saved Games Frontier Developments/Elite Dangerous directory. Rank codes: Combat 1, Trade 7, Explore 5, Soldier 0, Exobiologist 2, Empire 0, Federation 9, CQC 0. Superpower reputation: Empire 76.089996, Federation 98.070900, Independent 0, Alliance 75.
- Location/FSDJump faction entries provide MyReputation; these are observations at event time, not a live global faction roster. Status.json contains no rank or reputation in the inspected snapshot. Existing readable sources make an install-directory search unnecessary.

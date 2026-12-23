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

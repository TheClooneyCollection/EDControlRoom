# Iteration Log

- Area: `control-room`
- Title: `wire-multi-haul-start`
- Started: `2026-12-25 13:21`

## Summary

- Multi-haul Start now submits inline route JSON through the active operator session.

## Changes

- Added the capability, schema and dispatch path through the existing readiness check. Browser and headless-host tests cover acceptance and rejection. The host publishes a data refresh before returning the dispatch result so observers see the queued routine. Inline JSON bypasses filesystem probes.

## Follow-ups

- Calculate still creates sample data. Validate a real multi-leg run in game.

# Iteration Log

- Area: `control-room`
- Title: `wayfinder-cargo-four-row-scroll`
- Started: `2026-12-03 20:33`

## Summary

- Styled Wayfinder's cargo console to match the two-way haul summary labels and values; the manifest shows four rows before scrolling.

## Changes

- Reused the shared `summary-label` / `summary-value` treatment for the console title, metrics, item names and quantities.
- Limited the item list to four 38 px rows with automatic vertical overflow.

## Follow-ups

- Check the console at desktop and narrow widths during the next live browser review.

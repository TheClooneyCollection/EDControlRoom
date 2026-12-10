# Iteration Log

- Area: `control-room`
- Title: `cargo-list-fixed-four-rows`
- Started: `2026-12-03 20:38`

## Summary

- Fixed the cargo list viewport at four rows and made item quantities explicit.

## Changes

- Uses a 152 px content area with 38 px rows and `overflow-y: auto`, so the scrollbar appears only when content exceeds four entries.
- Each item row now labels its amount as `Qty: N t`.

## Follow-ups

- None.

# Iteration Log

- Area: `control-room`
- Title: `compact-permit-grid`
- Started: `2026-12-07 11:54`

## Summary

- Replaced the permit table with a plain system-name grid: five across on desktop, two on narrow screens. Removed column headings, extra fields, helper paragraph and Nav buttons.

## Changes

- Double-click still prefills Controls Nav; Enter provides keyboard access. Current system stays bold. Backend permit tracking unchanged. Offline browser checks pass for layout, escaping, current-system emphasis and double-click navigation.
- Full suite passes: 1486 tests in 9.292s (7 skipped); timing remains above the repository budget and the required timing report was run. JavaScript syntax and diff checks pass.

## Follow-ups

- Refresh Standings to load the new frontend layout.

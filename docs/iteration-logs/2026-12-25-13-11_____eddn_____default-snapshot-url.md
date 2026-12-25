# Iteration Log

- Area: `eddn`
- Title: `default-snapshot-url`
- Started: `2026-12-25 13:11`

## Summary

- Hub and standalone servers use the public market snapshot by default alongside live EDDN.

## Changes

- Both snapshot download paths use a shared request builder with `User-Agent: EDControlRoom/<version>` to avoid Cloudflare HTTP 403 responses. Offline tests check the manifest and file headers for background refresh and CLI fetch.
- Updated shipped and example settings, tested independent opt-outs, and documented deployment, retention and schema compatibility.
- R2 expires `markets-` objects after 2 days. The VPS snapshot measures about 81 MB gzip for about 27,000 markets.
- Clients read only the file named in the manifest, so older files only cover downloads in flight. At about 81 MB per hourly snapshot, 2 days take about 3.9 GB, well within R2's 10 GB free tier.

## Follow-ups

- Plan 0017 still tracks the status Worker and Discord alarm.

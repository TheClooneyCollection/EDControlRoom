# Iteration Log

- Area: `control-room`
- Title: `db-io-progress`
- Started: `2026-11-30 11:44`

## Summary

- M18: client-side progress for the /routes Market database Export and Import. Server unchanged.

## Changes

- `web/eddn-status.js`: Export shows "Preparing file... m:ss" until headers, then reads the body with `getReader()` and shows "Downloading X / Y MB" (Y from Content-Length when present). Import uploads with `XMLHttpRequest` ("Uploading NN% (X / Y MB)"), then "Merging... m:ss" after `upload.onload`. Timers stop on every exit path; error parsing (`message`/`detail`/`HTTP n`) and disabled controls are unchanged.
- `tests/test_eddn_status_web.py`: fake XHR, body reader, Blob and timers.

## Follow-ups

- Nobody has checked this in a browser yet; a large real export/import would confirm the progress text.

# Red team daily, 2026-12-07 (short: master unchanged)

## Instructions I ran under
Daily routine message (DATE 2026-12-07; shortcut applies when master is unchanged: probe one not-checked area, keep short; local only; push to `routine/2026-12-07-red-team`, never master; final reply = this report). Standing rules win: no production, no /system/*, no secrets, additive only, stop after delivery. GitHub state read with `git ls-remote` only. The venv from earlier runs is gone with the old container, so this is a source read of origin/master; nothing was executed.

## Headline: **GREEN for this area, overall AMBER carried (PC1/PC1b and VE1 open)**. Request-size handling rests on uvicorn defaults and the Cloud Run front end; the app adds a cap only on file uploads.

Master: `f3c8227121fbec1d4c3860c63b4a383a4656f975` (same as 2026-11-24 to 12-06). Newest PR still #468; none opened or merged since.

## What I did
Took "production request-size limits" from the not-checked list. Read `scripts/serve.py` (how uvicorn is started), the Dockerfile, the Cloud Run deploy flags in `.github/workflows/source-canary.yml`, and `amlkit/validation.py` upload caps on origin/master. No probe, no evidence file; I did not touch production, so the platform limits below are documented defaults I could not verify.

## Findings
- **uvicorn start-up (CONFIRMED by reading, informational):** `uvicorn.run("amlkit.api.app:app", host, port, log_level="warning", ssl_*)` sets no `limit_concurrency`, `limit_max_requests`, `timeout_keep_alive`, `h11_max_incomplete_event_size` or `workers`, so uvicorn's defaults apply (one process, h11 request-line and header size limit around 64 KB, which the 2026-12-03 oversize probe showed the app itself does not enforce).
- **Body size (CONFIRMED by reading, informational):** the only app-level body caps are the upload caps in `validation.py` (default 10 MB, `AMLKIT_MAX_UPLOAD_BYTES`, 25 megapixels per image). Other POST bodies (login, registration, JSON APIs) have no explicit app cap, so the ceiling is Cloud Run's request limit (documented as 32 MiB for HTTP/1) plus Starlette's per-field form limits. 2026-10-15 showed a 1 MB password is accepted, so large single fields are processed rather than rejected early.
- **Deploy shape (CONFIRMED by reading, informational):** `--max-instances 1` (single Litestream writer) with a single uvicorn process means one instance serves all load; the 10/minute per-IP limits and per-operator scan limits are the main brake on one client occupying it. This is a capacity trade-off documented in the workflow comments, not a bug.
- **Verdict:** no new exploitable issue; hardening ideas only (held, not proposed as code): a request body cap middleware (for example 1-2 MB for non-upload routes) and a maximum password length in `auth.check_new_password` (first noted 2026-11-24).

## BLOCKED / not checked
- Real platform limits and behaviour under load (needs production-like topology; no production access).
- Runtime confirmation (no venv); a real proxy chain; real UAE PASS responses.
- The `/system/grant-trial` route over HTTP (standing rule); Stripe live-mode paths.
- PC1/PC1b and VE1 still open (see 2026-11-23, 2026-12-05).

## Files / commit
`reports/daily/2026-12-07/red-team.md` only. Branch `routine/2026-12-07-red-team` (built on the 2026-12-06 branch; no application code touched). Commit SHA: see final reply.

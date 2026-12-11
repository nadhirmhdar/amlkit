# UL1 addendum: verify-email and setup pages also lack noindex (HELD, extends 2026-12-03-lead-unlock-noindex.md)

Red-team runtime probe 2026-12-11 (`repro_redteam/probe_noindex_token_pages.py`,
evidence `reports/daily/2026-12-11/evidence/probe_noindex_token_pages_on_f3c8227.txt`
on `routine/2026-12-11-red-team`):

| Page | X-Robots-Tag | meta robots | canonical carries token |
|---|---|---|---|
| `/unlock/{token}` | none | none | yes (already UL1) |
| `/verify-email?token=` | none | none | no |
| `/setup?token=` | none | none | no |
| `/login`, `/register-organization` | none | `noindex, nofollow` | n/a |

Extend the 12-03 proposal's change (render `<meta name="robots" content="noindex, nofollow">`
and omit canonical/og:url) to the verify-email and setup templates too, and add
`Disallow: /unlock`, `/verify-email`, `/setup` to `robots.txt`. Severity stays LOW:
no token is copied into markup for verify-email/setup, and none of these URLs is in the sitemap.
Test: GET each of the three pages and assert the robots meta is present and the token
does not appear in any `<link>`/`<meta>` tag.

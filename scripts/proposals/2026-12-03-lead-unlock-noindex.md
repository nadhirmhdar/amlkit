# UL1: unlock confirmation page is indexable and carries the live token in canonical/og:url (HELD)

Raised: red-team 2026-12-03 (reflection into canonical, escaped), skeptic 2026-12-03 (no `noindex`).
Lead verdict: CONFIRMED on master `f3c8227`, `repro_lead/ul1_unlock_page_indexable_token_2026_12_03.py` exit 0:
`status=200 confirm_page=True noindex=False token_in_canonical=True token_in_og_url=True robots_disallow_unlock=False`.
Severity: LOW (hardening). The token is single-use, 30 min, emailed only to the operator's verified address,
and GET never consumes it (POST + CSRF does). A crawler reaches it only if the URL already leaked.

## Cause
- `amlkit/web/templates/base.html:9` canonical = `{{ public_base_url }}{{ request.url.path }}`; `og:url` likewise.
- `base.html:10` emits `noindex` only `{% if session %}`; `/unlock/{token}` renders with `session=None` (`api/routers/auth.py:431`).
- `unlock_confirm.html` overrides neither block; `robots.txt` (`api/routers/public.py:254-255`) has no `unlock` entry.
- `/unlock/{token}` is the only route with a secret in the path (others take tokens in query/body, which canonical omits).

## Proposed diff (template + robots only; needs owner approval because it touches a route file)
```diff
--- a/amlkit/web/templates/unlock_confirm.html
+++ b/amlkit/web/templates/unlock_confirm.html
 {% extends "base.html" %}
 {% block title %}Unlock your account — groAML{% endblock %}
+{% block robots %}<meta name="robots" content="noindex, nofollow"><meta name="referrer" content="no-referrer">{% endblock %}
+{% block canonical %}{% endblock %}
+{% block og %}{% endblock %}
 {% block public_header %}{% endblock %}
--- a/amlkit/api/routers/public.py
+++ b/amlkit/api/routers/public.py
     private = ("customers", "alerts", "admin", "audit", "reports", "compliance", "billing",
-               "dashboard", "screen", "freeze", "policies", "notifications", "profile")
+               "dashboard", "screen", "freeze", "policies", "notifications", "profile", "unlock")
```
The invalid-token page (`verify_email.html` via `_unlock_invalid_page`) also gets the path in canonical; it carries a dead
token, so it is cosmetic, but passing `robots_noindex=True` or overriding the same blocks there is consistent.
Check that `og` is a block that can be emptied in `base.html` (it is: `{% block og %}` at line 11).

## Test to add
`tests/test_unlock.py`: GET `/unlock/{live}` -> body contains `name="robots" content="noindex` and does not contain the token
outside the form `action`; `/robots.txt` contains `Disallow: /unlock`. The repro above flips to exit 1 once fixed.

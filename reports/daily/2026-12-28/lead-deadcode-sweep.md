# Unreferenced-function sweep, master f3c8227 (owed from 2026-12-27)

Method: `vulture 2.16 amlkit scripts --min-confidence 60` (243 unused function/method/class hits), then each name grepped across `amlkit/` and `scripts/` (`.py`, `.html`, `.js`) excluding its own `def`; kept only names with zero references. Router/mobile/app handlers dropped (registered by decorator). No edits.

## Real dead code with a compliance or security meaning
| Function | Note |
|---|---|
| `cases/manager.py:2738 check_document_expiry` | **DX1**: no caller; and `documents.expiry_date` is never written by any code path, so ongoing ID-document expiry monitoring does not exist. Tested in `tests/test_cases.py:552` only with hand-inserted rows. |
| `queries.py:388 dashboard_kpis` | SL3 (carried, 12-27). |
| `auth.py:395 update_session_activity` | IDLE1 (carried, 12-23). |
| `match/engine.py:535 _already_covered` | Wrapper over `_coverage`; harmless, delete. |
| `auth.py:473 revoke_trusted_device` | Single-token revoke unused; `revoke_trusted_devices_for` is used (account page, password change). No gap. |
| `cases/manager.py:3175 mark_dashboard_reviewed`, `queries.py:1455 contextual_home_card`, `:1530 dashboard_visited`, `:1439 has_screening_history`, `:1448 total_customer_count`, `:176 organization_name` | Orientation/home-card helpers with no caller and no test: an unfinished feature. |
| `ai/gemini.py:290/337/388 explain_risk_score, summarize_adverse_media, suggest_alert_disposition` | AI helpers not wired; no test. |
| `ingest/fatf.py:390 get_country_risk`, `ingest/opensanctions.py:160/165 un_sanctions, global_sanctions` | Unused ingest helpers. |
| `db.py:1932 fetch_all`, `logging_config.py:125-145 get_org_id/get_trace_id/get_span_id`, `billing/stripe_client.py:182 retrieve_subscription` | Utility leftovers. |

## Test-only (used by tests, no app caller)
`check_document_expiry`, `dashboard_kpis`, `customer_completeness`, `is_terrorism`, `run_adverse_media_async`, `datamodel.map_*`, `pii.inspect_document`, `mfa_get_backup_codes`, `money.to_aed_str`, `match/cache.cache_size`, `logging_config.get_request_id`.

## False positives (ignore)
`api/billing.py` route handlers (decorators), `ingest/fatf.py` `handle_*` (HTMLParser overrides), `db._reset_init_cache` (test hook), `billing/stripe_client.sign_payload` (test helper), `helpers._set_csrf_cookie` (check before deleting).

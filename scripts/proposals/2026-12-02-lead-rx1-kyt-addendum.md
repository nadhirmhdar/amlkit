# Addendum to 2026-12-01-lead-future-dated-transactions.md: RX1-KYT (HELD)

Status: HELD for human review. No application code changed.

## Finding
A cash deposit whose year is mistyped (2099 instead of 2026) is evaluated by
`screening/kyt.py:evaluate_transaction` against a structuring window anchored on its
own `occurred_at` (`kyt.py:220-231`, ±`structuring_window_days`) and a velocity window
ending at it (`kyt.py:285-291`). Its real-time siblings are outside both windows, so
the deposit that would have completed a structuring pattern raises nothing, and it
can never join a later window either (every later correctly dated deposit is
decades before it).

Repro: `repro_lead/rx1_kyt_future_date_evades_structuring_2026_12_02.py` (exit 0 on
`f3c8227`): 3 x AED 20,000 cash; correctly dated -> `structuring` on the third;
same third deposit dated 2099 -> no rule.

## Severity
MEDIUM together with RX1 (same root cause). Not a bypass that needs malice to be
useful: the same typo that over-retains (RX1) also silences a structuring alert,
and nothing in the UI shows the date is wrong.

## Fix
No separate fix. The bound proposed in the 12-01 proposal (reject `occurred_at` later
than now + 1 day inside `cases.manager.record_transaction`, before the INSERT) closes
this for web and mobile. Add one test to that change:

```python
def test_future_dated_txn_rejected_so_structuring_not_evaded(conn, org, customer):
    for h in (2, 1):
        record_transaction(conn, customer, org, direction="in", method="cash",
                           amount=20000, occurred_at=_iso(now - timedelta(hours=h)))
    with pytest.raises(ValueError):
        record_transaction(conn, customer, org, direction="in", method="cash",
                           amount=20000, occurred_at=_iso(now.replace(year=2099)))
```

For data already in production: a one-off read-only query
`SELECT org_id, customer_id, id, occurred_at FROM transactions WHERE occurred_at > datetime('now','+1 day')`
tells the owner whether any such row exists. Not run (no production access).

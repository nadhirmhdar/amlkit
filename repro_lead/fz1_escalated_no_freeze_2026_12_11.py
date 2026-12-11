"""Lead repro (2026-12-11): FZ1 -- an "escalated" alert on a UN-list match is
terminal and never creates a freeze obligation.

Runtime, scratch SQLite DB, synthetic data, no network. Four-eyes mode on
(AMLKIT_SINGLE_OPERATOR_MODE unset). Exits 0 when the defect reproduces,
1 when it is fixed.

  A. Officer proposes false_positive on a UN hit -> pending_review.
     MLRO overrides (confirm_disposition agree=False) -> status escalated.
     Expect (defect): 0 freeze obligations, and a later true_positive is refused.
  B. Direct "Escalate to MLRO" disposition on a second UN hit -> escalated,
     0 freeze obligations, later true_positive refused.
  C. Control: direct true_positive on a third UN hit -> 1 freeze obligation.

Run: PYTHONPATH=. python repro_lead/fz1_escalated_no_freeze_2026_12_11.py
"""
import os
import sqlite3
import sys
import tempfile

os.environ.pop("AMLKIT_SINGLE_OPERATOR_MODE", None)

from amlkit.cases import manager  # noqa: E402
from amlkit.cases.review import (  # noqa: E402
    ReviewError, confirm_disposition, propose_disposition)
from amlkit.db import connect, upsert_dataset, utcnow  # noqa: E402
from amlkit.names.arabic import blocking_keys, canonical_key  # noqa: E402

c = connect(os.path.join(tempfile.mkdtemp(), "fz1.db"))
c.row_factory = sqlite3.Row
now = utcnow()
c.execute("INSERT INTO organizations (name,slug,status,created_at) VALUES ('t','t','active',?)", (now,))
c.execute("INSERT INTO operators (org_id,email,password_hash,name,role,is_active,created_at) "
          "VALUES (1,'o@t','x','Omar','officer',1,?)", (now,))
c.execute("INSERT INTO operators (org_id,email,password_hash,name,role,is_active,created_at) "
          "VALUES (1,'m@t','x','Mona','mlro',1,?)", (now,))
omar, mona = [r[0] for r in c.execute("SELECT id FROM operators ORDER BY id")]
upsert_dataset(c, "ae_local_terrorists", "UAE Local (synthetic)", is_mandatory=True)
c.execute("UPDATE datasets SET last_refresh=?, entity_count=1", (now,))
c.commit()


def seed_hit(name, ref):
    ds = upsert_dataset(c, "un_consolidated", "UN (synthetic)", is_mandatory=False)
    eid = c.execute(
        """INSERT INTO entities (dataset_id, source_id, schema_type, caption, countries,
           birth_date, gender, topics, programs, raw, first_seen, last_seen)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        (ds, "SYN-" + ref, "Person", name, '["ae"]', None, "male", '["sanction"]', "[]", "{}", now, now),
    ).lastrowid
    c.execute("INSERT INTO entity_names (entity_id,name,name_type,canonical_key,script) VALUES (?,?,?,?,?)",
              (eid, name, "primary", canonical_key(name), "latin"))
    for t in blocking_keys(name):
        c.execute("INSERT OR IGNORE INTO name_tokens (token,entity_id) VALUES (?,?)", (t, eid))
    c.execute("UPDATE datasets SET last_refresh=?, entity_count=1 WHERE id=?", (now, ds))
    c.commit()
    manager.onboard(c, org_id=1, reference=ref, full_name=name, actor="Omar")
    c.commit()
    return c.execute("SELECT id FROM alerts WHERE org_id=1 AND entity_id=?", (eid,)).fetchone()[0]


def freezes(alert_id):
    return c.execute("SELECT COUNT(*) FROM freeze_obligations WHERE org_id=1 AND alert_id=?",
                     (alert_id,)).fetchone()[0]


def status(alert_id):
    return c.execute("SELECT status FROM alerts WHERE id=?", (alert_id,)).fetchone()[0]


def tp_refused(alert_id):
    try:
        propose_disposition(c, alert_id, org_id=1, status="true_positive", reason_code="confirmed_match",
                            operator="Mona", operator_id=mona, narrative="Listed person confirmed")
        c.commit()
        return False
    except ReviewError as e:
        print(f"  true_positive refused: {e}")
        return True


# A. override path
a = seed_hit("Zarkan Volodar Qestimir", "C-A")
propose_disposition(c, a, org_id=1, status="false_positive", reason_code="different_dob",
                    operator="Omar", operator_id=omar, narrative="dob differs")
c.commit()
print(f"A after propose: status={status(a)}")
out = confirm_disposition(c, a, org_id=1, operator="Mona", operator_id=mona, agree=False,
                          reason_code="confirmed_match", narrative="This is the listed person")
c.commit()
a_ok = status(a) == "escalated" and freezes(a) == 0
print(f"A after override: status={status(a)} message={out.message!r} freeze_obligations={freezes(a)}")
a_term = tp_refused(a)

# B. direct escalate
b = seed_hit("Brovane Tulisk Merrowind", "C-B")
propose_disposition(c, b, org_id=1, status="escalated", reason_code="confirmed_match",
                    operator="Omar", operator_id=omar, narrative="Escalating to MLRO")
c.commit()
b_ok = status(b) == "escalated" and freezes(b) == 0
print(f"B after escalate: status={status(b)} freeze_obligations={freezes(b)}")
b_term = tp_refused(b)

# C. control
d = seed_hit("Hestrel Amonvar Quillon", "C-C")
propose_disposition(c, d, org_id=1, status="true_positive", reason_code="confirmed_match",
                    operator="Mona", operator_id=mona, narrative="Listed person confirmed")
c.commit()
ctrl = freezes(d) == 1
print(f"C control true_positive: status={status(d)} freeze_obligations={freezes(d)}")

ok = a_ok and a_term and b_ok and b_term and ctrl
print(f"FZ1_override_no_freeze={a_ok and a_term} FZ1b_escalate_no_freeze={b_ok and b_term} control_ok={ctrl}")
print(f"FZ1_reproduced={ok}")
sys.exit(0 if ok else 1)

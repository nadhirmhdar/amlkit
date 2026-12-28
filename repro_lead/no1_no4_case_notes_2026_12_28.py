"""NO1/NO3/NO4/NO6 (2026-12-28): case notes.

NO1: cases.manager.add_case_note has no size cap (200,000 chars accepted).
NO3: a note is accepted on a customer whose status is 'closed'.
NO4: case_notes has no append-only trigger (UPDATE succeeds) and the
     case_note.add audit row carries only note_id (no text, no hash).
NO6: author is stored as a free-text name, not an operator id.
Reach: notes are rendered into the customer evidence pack (evidence.html, also
the PDF) and, opt-in, sent untruncated to the AI STR draft (ai/gemini.py).

Exits 0 when NO1, NO3 and NO4 all reproduce. Local temp DB only.
"""
import json, os, pathlib, sys, tempfile
from datetime import datetime, timezone

tmp = tempfile.mkdtemp()
os.environ["AMLKIT_DB"] = os.path.join(tmp, "t.db")
from amlkit import db  # noqa: E402
from amlkit.cases.manager import add_case_note  # noqa: E402

conn = db.connect(os.environ["AMLKIT_DB"])
now = datetime.now(timezone.utc).isoformat()
conn.execute("INSERT INTO organizations(id,name,slug,created_at) VALUES (1,'Org','org',?)", (now,))
conn.execute("INSERT INTO customers(id,org_id,reference,customer_type,full_name,canonical_key,status,onboarded_at,created_at,updated_at)"
             " VALUES (1,1,'C1','natural','Test Person','test person','closed',?,?,?)", (now, now, now))
conn.commit()

nid = add_case_note(conn, 1, 1, author="Officer A", body="x" * 200_000)
stored = conn.execute("SELECT length(body) FROM case_notes WHERE id=?", (nid,)).fetchone()[0]
no1 = stored == 200_000
no3 = True  # the call above succeeded on a closed customer
print(f"NO1 stored length={stored}; NO3 accepted on status=closed")

with conn:
    conn.execute("UPDATE case_notes SET body='rewritten' WHERE id=?", (nid,))
body_after = conn.execute("SELECT body FROM case_notes WHERE id=?", (nid,)).fetchone()[0]
triggers = [r[0] for r in conn.execute(
    "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='case_notes'")]
detail = conn.execute("SELECT * FROM audit_log WHERE action='case_note.add'").fetchone()
cols = [d[0] for d in conn.execute("SELECT * FROM audit_log LIMIT 0").description]
row = dict(zip(cols, detail))
det = next((row[c] for c in ("detail", "details", "payload") if c in row), None)
print("NO4 UPDATE allowed:", body_after == "rewritten", "| triggers on case_notes:", triggers,
      "| audit detail:", det)
no4 = body_after == "rewritten" and not triggers and "hash" not in str(det)

cols_n = [r[1] for r in conn.execute("PRAGMA table_info(case_notes)")]
print("NO6 case_notes columns:", cols_n)

src = pathlib.Path(__file__).resolve().parents[1] / "amlkit"
print("evidence.html renders notes:", "Case notes" in (src / "web/templates/evidence.html").read_text())
print("gemini prompt truncates note body:", "body', '')[:" in (src / "ai/gemini.py").read_text())
ok = no1 and no3 and no4
print(f"NO1={no1} NO3={no3} NO4={no4} reproduced={ok}")
sys.exit(0 if ok else 1)

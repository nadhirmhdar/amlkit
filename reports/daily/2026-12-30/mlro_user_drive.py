import time
import datetime
"""MLRO-user walkthrough driver (local, throwaway DB, no production, no /system/*).

Run: AMLKIT_REGISTRATION_INVITE_CODE=test-invite python reports/daily/2026-10-04/mlro_user_drive.py
Drives the app over HTTP (Starlette TestClient) as a user would; writes evidence to out/.
"""
import os, re, sys, json, tempfile, pathlib
os.environ.setdefault("AMLKIT_REGISTRATION_INVITE_CODE", "test-invite")
tmp = pathlib.Path(tempfile.mkdtemp(prefix="mlro-"))
os.environ["AMLKIT_DB"] = str(tmp / "aml.db")
ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tests"))
OUT = pathlib.Path(__file__).parent / "mlro-user-evidence"; OUT.mkdir(exist_ok=True)

import pyotp
from fastapi.testclient import TestClient
from amlkit.api.app import app
from amlkit import db as _db
from amlkit.db import connect, upsert_dataset, utcnow
from amlkit.names.arabic import blocking_keys, canonical_key
app.state.limiter.enabled = False

LOG = []
def note(step, status, detail=""):
    LOG.append({"step": step, "status": status, "detail": detail})
    print(f"[{status}] {step} {detail}")

def seed(db_path):
    c = connect(db_path)
    now = utcnow()
    rows = [
        ("ae_local_terrorists", "UAE Local Terrorist List", "AHMED ABD AL-JALEEL AL-HASNAWI", "Person", '["ae"]', "1975-03-12", '["sanction"]', ["أحمد عبد الجليل الحسناوي"]),
        ("un_consolidated", "UN Consolidated", "Mohammed Ali Hassan Al-Rashid", "Person", '["ir"]', "1968-01-01", '["sanction"]', ["Muhammad Ali Hasan al-Rashid"]),
        ("ofac", "OFAC SDN", "Viktor Petrovich Sokolov", "Person", '["ru"]', "1971-06-30", '["sanction"]', []),
        ("cia", "CIA World Leaders", "Hassan Rouhani Test", "Person", '["ir"]', None, '["role.pep"]', []),
    ]
    for key, title, cap, schema, ctry, dob, topics, aliases in rows:
        ds = upsert_dataset(c, key, title, is_mandatory=True)
        c.execute("UPDATE datasets SET last_refresh=?, entity_count=1 WHERE id=?", (now, ds))
        eid = c.execute("""INSERT INTO entities (dataset_id,source_id,schema_type,caption,countries,birth_date,gender,topics,raw,first_seen,last_seen)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)""", (ds, key.upper()+"-1", schema, cap, ctry, dob, "male", topics, "{}", now, now)).lastrowid
        for nm, nt in [(cap, "primary")] + [(a, "alias") for a in aliases]:
            c.execute("INSERT INTO entity_names (entity_id,name,name_type,canonical_key,script) VALUES (?,?,?,?,?)",
                      (eid, nm, nt, canonical_key(nm), "arabic" if re.search("[؀-ۿ]", nm) else "latin"))
            for t in blocking_keys(nm):
                c.execute("INSERT OR IGNORE INTO name_tokens (token,entity_id) VALUES (?,?)", (t, eid))
    c.commit(); c.close()

def csrf(cl): return cl.cookies.get("amlkit_csrf")
def post(cl, url, **data):
    data.setdefault("csrf_token", csrf(cl))
    return cl.post(url, data=data, follow_redirects=False)
def save(name, r):
    (OUT / name).write_text(r.text if hasattr(r, "text") else str(r), encoding="utf-8")

def stage1():
    seed(os.environ["AMLKIT_DB"])
    cl = TestClient(app, base_url="https://testserver")
    r = cl.get("/register-organization"); save("01_register.html", r)
    r = post(cl, "/register-organization", org_name="Grovisor Test DNFBP", name="Layla MLRO",
             email="layla@mlro-test.local", password="A-strong-password-1", invite_code="test-invite")
    save("02_register_post.html", r)
    # follow redirects manually
    r2 = cl.get(r.headers["location"]) if r.status_code in (302, 303) else r
    save("02b_after_register.html", r2)
    m = re.search(r"/verify-email\?token=([^\"&<\s]+)", r2.text) or re.search(r"/verify-email\?token=([^\"&<\s]+)", r.text)
    note("register org", "worked" if r.status_code in (200, 302, 303) else "broken", f"status={r.status_code} verify_link_on_page={bool(m)}")
    if m:
        r = cl.get(f"/verify-email?token={m.group(1)}", follow_redirects=False)
        note("verify email", "info", f"status={r.status_code} loc={r.headers.get('location')}")
    r = cl.get("/mfa/setup", follow_redirects=False); save("03_mfa_setup.html", r)
    note("mfa setup page", "info", f"status={r.status_code} loc={r.headers.get('location')}")
    if r.status_code == 200:
        secret = re.search(r"\b([A-Z2-7]{32})\b", r.text).group(1)
        r = post(cl, "/mfa/setup", code=pyotp.TOTP(secret).now()); save("04_mfa_backup.html", r)
        note("mfa enrol", "worked" if "backup" in r.text.lower() else "broken", f"status={r.status_code}")
        cl._secret = secret
    return cl


def text(r):
    t = re.sub(r"(?s)<(script|style).*?</\1>", "", r.text)
    t = re.sub(r"<[^>]+>", " ", t)
    import html as _h
    return re.sub(r"\s+", " ", _h.unescape(t))

def flash(r):
    """pull msg/err banner from a redirect location or body"""
    loc = r.headers.get("location", "")
    import urllib.parse as up
    q = up.parse_qs(up.urlparse(loc).query)
    return {k: q[k][0] for k in ("msg", "err") if k in q}

def login(email, pw, secret=None):
    c = TestClient(app, base_url="https://testserver")
    c.get("/login")
    r = post(c, "/login", email=email, password=pw)
    loc = r.headers.get("location")
    if loc == "/mfa/verify" and secret:
        c.get("/mfa/verify")
        r = post(c, "/mfa/verify", code=pyotp.TOTP(secret).now())
        loc = r.headers.get("location")
    return c, r.status_code, loc

def stage2(cl):
    # org profile
    r = post(cl, "/admin/org-profile", org_address="Office 12, Business Bay, Dubai", reporting_person_name="Layla MLRO",
             reporting_person_title="MLRO", reporting_person_phone="+971501234567", goaml_entity_reference="TEST-ORG-0001")
    note("save goAML profile", "info", f"{r.status_code} {flash(r)}")
    # second operator (officer) for four-eyes
    r = post(cl, "/admin/operators", name="Omar Officer", email="omar@mlro-test.local", password="Officer-password-1", role="officer")
    note("add officer", "info", f"{r.status_code} {flash(r)}")
    r = post(cl, "/admin/operators", name="Second MLRO", email="mlro2@mlro-test.local", password="Mlro2-password-1", role="mlro")
    note("add 2nd MLRO", "info", f"{r.status_code} {flash(r)}")
    adm = cl.get("/admin"); save("10_admin_after_ops.html", adm)
    ids = re.findall(r"/admin/operators/(\d+)/rename", adm.text)
    note("operators listed with Rename", "info", f"ids={ids}")
    return ids


def banner(html):
    return [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m)).strip()
            for m in re.findall(r'(?s)<div class="banner (?:ok|err)[^"]*"[^>]*>(.*?)</div>', html)]

def act(cl, url, follow=None, **data):
    """POST like a browser form, follow the 303, return (status, location, banners, page)."""
    r = post(cl, url, **data)
    loc = r.headers.get("location")
    page = None
    if r.status_code in (302, 303) and loc:
        page = cl.get(follow or loc)
        return r.status_code, loc, banner(page.text), page
    return r.status_code, loc, banner(r.text), r

def op_names(cl):
    h = cl.get("/admin").text
    return re.findall(r'aria-label="New name for ([^"]+)"', h), re.findall(r'name="name" value="([^"]*)" aria-label="New name for', h)

def rename_tests(cl, ids):
    mlro_id, officer_id, mlro2_id = ids
    base = f"/admin/operators/{officer_id}/rename"
    cases = [
        ("valid rename", "Omar Al Officer"),
        ("blank", ""),
        ("whitespace only", "     "),
        ("81 chars", "x" * 81),
        ("80 chars", "y" * 80),
        ("html/script", "<script>alert(1)</script>"),
        ("arabic name", "عمر الضابط"),
        ("same as another operator (exact)", "Layla MLRO"),
        ("same as another operator (case/space)", "  layla  mlro "),
        ("control chars / newline", "Omar\nOfficer"),
        ("restore", "Omar Officer"),
    ]
    for label, nm in cases:
        st, loc, b, page = act(cl, base, follow="/admin", name=nm)
        names, _ = op_names(cl)
        note(f"rename: {label}", "info", f"status={st} banners={b} operators_now={[n.split('@')[0] for n in names]}")
        # xss check on rendered page
        if "<script>alert(1)</script>" in cl.get("/admin").text:
            note("rename xss", "broken", "raw <script> in /admin")
    # rename without csrf
    r = cl.post(base, data={"name": "No Csrf"}, follow_redirects=False)
    note("rename without CSRF token", "info", f"status={r.status_code} loc={r.headers.get('location')} body={text(r)[:120]}")
    # nonexistent operator
    st, loc, b, page = act(cl, "/admin/operators/9999/rename", follow="/admin", name="Ghost")
    note("rename nonexistent id", "info", f"status={st} banners={b}")
    # header shows own name after self-rename?
    st, loc, b, page = act(cl, f"/admin/operators/{mlro_id}/rename", follow="/admin", name="Layla R. MLRO")
    hdr = re.findall(r"Layla[^<]{0,20}", cl.get("/dashboard").text)[:3]
    note("self-rename (MLRO renames self)", "info", f"status={st} banners={b} header_shows={hdr}")
    return


def onboard(cl, ref, name, **kw):
    cl.get("/customers/new")
    d = dict(reference=ref, customer_type="natural", full_name=name, nationality="AE", birth_date="1980-01-01",
             purpose_of_relationship="Property purchase", expected_activity="One-off AED 2m transfer",
             source_of_wealth="Salary", source_of_funds="Emirates NBD account")
    d.update(kw)
    r = post(cl, "/customers", **d)
    loc = r.headers.get("location")
    page = cl.get(loc) if loc else r
    return r.status_code, loc, banner(page.text), page

def stage4(cl, ids):
    mlro_id, officer_id, mlro2_id = ids
    # screening
    for q in ["Ahmed Abd Al-Jaleel Al-Hasnawi", "Ahmad Abdul Jalil Hasnawi", "احمد عبد الجليل الحسناوي", "Muhammad Ali Hasan Rashid", "John Smith", "Mohammed Ali"]:
        r = post(cl, "/screen", name=q)
        t = text(r)
        m = re.findall(r"(\d\.\d+|\d{1,3}%)", t)[:4]
        note(f"screen '{q}'", "info", f"status={r.status_code} scores={m} excerpt={t[t.find('Screen')+0:][:0]}")
        save(f"screen_{abs(hash(q))%10000}.html", r)
    # onboard
    cases = [("C-001", "Ahmed Abd Al-Jaleel Al-Hasnawi"), ("C-002", "Muhammad Ali Hasan Al Rashid"), ("C-003", "Fatima Khan"), ("C-004", "Viktor Sokolov")]
    cust = {}
    for ref, nm in cases:
        st, loc, b, page = onboard(cl, ref, nm)
        cust[ref] = loc
        note(f"onboard {nm}", "info", f"status={st} loc={loc} banners={b}")
        save(f"cust_{ref}.html", page)
    a = cl.get("/alerts"); save("20_alerts.html", a)
    t = text(a)
    note("alerts page", "info", t[t.find("Alerts"):][:700])
    return cust


def alert_ids(cl, status="open"):
    h = cl.get(f"/alerts?status={status}").text
    return sorted(set(int(x) for x in re.findall(r"/alerts/(\d+)/(?:disposition|confirm|assign)", h)))

def stage5(cl, ids):
    mlro_id, officer_id, mlro2_id = ids
    open_ids = alert_ids(cl)
    note("open alert ids", "info", str(open_ids))
    # history / audit evidence for the silent C-002 near-miss
    a = text(cl.get("/audit")); note("audit page excerpt", "info", a[a.find("Audit"):][:900])
    # MLRO proposes dismissal of C-001's alert (sanctions)
    cust_alert = None
    for i in open_ids:
        panel = text(cl.get(f"/alerts/{i}/panel"))
        if "C-001" in panel: cust_alert = i
    note("C-001 alert id", "info", str(cust_alert))
    # 1: dismiss without narrative / reason
    st, loc, b, pg = act(cl, f"/alerts/{cust_alert}/disposition", follow="/alerts", status="false_positive", reason_code="different_dob", narrative="")
    note("propose dismissal (sanction) as MLRO #1", "info", f"{st} {b}")
    st_alerts = alert_ids(cl, "pending_review")
    note("pending_review ids", "info", str(st_alerts))
    # 2: same operator tries to confirm own proposal
    st, loc, b, pg = act(cl, f"/alerts/{cust_alert}/confirm", follow="/alerts", agree="yes", narrative="")
    note("self-confirm own dismissal", "info", f"{st} {b}")
    # 3: self-rename then self-confirm (four-eyes by name?)
    st, loc, b, pg = act(cl, f"/admin/operators/{mlro_id}/rename", follow="/admin", name="Layla Renamed")
    note("MLRO renames self mid-review", "info", f"{b}")
    st, loc, b, pg = act(cl, f"/alerts/{cust_alert}/confirm", follow="/alerts", agree="yes", narrative="")
    note("self-confirm AFTER self-rename", "info", f"{st} {b}")
    detail = text(cl.get(f"/alerts/{cust_alert}/panel"))
    note("panel after", "info", detail[:600])
    return cust_alert


def audit_rows(cl, grep):
    t = text(cl.get("/audit?limit=500") if False else cl.get("/audit"))
    return [x for x in re.split(r"(?=20\d\d-\d\d-\d\d \d\d:\d\d:\d\d )", t) if re.search(grep, x)]

def stage6(cl, ids):
    for r in audit_rows(cl, r"rename|operator|alert"): note("audit", "info", r[:260])
    # bulk-dismiss on sanctions alerts for a new matching customer
    st, loc, b, page = onboard(cl, "C-005", "Ahmad Abdul Jalil Hasnawi", birth_date="1990-05-05", nationality="LY")
    note("onboard C-005 (DOB/nat mismatch)", "info", f"{st} {b}")
    cid = int(loc.rsplit("/", 1)[1]) if loc else 5
    note("C-005 alerts", "info", str(alert_ids(cl)))
    st, loc, b, pg = act(cl, "/alerts/bulk-dismiss", follow="/alerts", customer_id=str(cid), reason_code="name_coincidence", back_to="/alerts")
    note("bulk-dismiss sanctions alerts for C-005 (no narrative)", "info", f"{st} {b}")
    note("pending/dismissed after bulk", "info", f"pending={alert_ids(cl,'pending_review')} open={alert_ids(cl)} dismissed={alert_ids(cl,'false_positive')}")
    # second operators log in
    c2, st, loc = login("omar@mlro-test.local", "Officer-password-1")
    note("officer login", "info", f"{st} {loc}")
    c3, st, loc = login("mlro2@mlro-test.local", "Mlro2-password-1")
    note("2nd MLRO login (before MFA)", "info", f"{st} {loc}")
    r = c2.get("/admin", follow_redirects=False); note("officer GET /admin", "info", f"{r.status_code} {r.headers.get('location')}")
    r = c2.get("/admin/compliance", follow_redirects=False); note("officer GET /admin/compliance", "info", f"{r.status_code} {r.headers.get('location')}")
    r = post(c2, f"/admin/operators/{ids[0]}/rename", name="Hacked"); note("officer POST rename MLRO", "info", f"{r.status_code} {r.headers.get('location')} {text(r)[:100]}")
    return c2, c3, cid


def stage7(cl, ids, c2):
    mlro_id, officer_id, mlro2_id = ids
    # exact-DOB duplicate customer => sanction alert tied to a customer
    st, loc, b, page = onboard(cl, "C-006", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12", nationality="AE")
    cid = int(loc.rsplit("/", 1)[1]); note("onboard C-006 (exact DOB)", "info", f"{b}")
    new = [i for i in alert_ids(cl) if i not in (1, 2)]
    note("C-006 alert ids", "info", str(new))
    # bulk dismiss, no narrative, by single MLRO
    st, loc, b, pg = act(cl, "/alerts/bulk-dismiss", follow="/alerts", customer_id=str(cid), reason_code="name_coincidence", back_to="/alerts")
    note("bulk-dismiss sanctions alert (C-006), MLRO alone, no narrative", "info", f"{st} {b} pending={alert_ids(cl,'pending_review')} dismissed={alert_ids(cl,'false_positive')}")
    # assign to arbitrary name
    if alert_ids(cl):
        i = alert_ids(cl)[0]
        st, loc, b, pg = act(cl, f"/alerts/{i}/assign", follow="/alerts", operator="Nobody Atall")
        note("assign alert to a non-existent operator name", "info", f"{b}")
    # correct four-eyes: MLRO proposes, officer confirms
    # fresh alert: confirm_match path
    rest = alert_ids(cl)
    note("remaining open", "info", str(rest))
    return cid


def stage8(cl, c2, ids, cid):
    # officer confirms pending alert 4
    st, loc, b, pg = act(c2, "/alerts/4/confirm", follow="/alerts", agree="yes", narrative="")
    note("officer confirms MLRO's dismissal (alert 4)", "info", f"{st} {b}")
    t = text(cl.get("/alerts/4/panel")); note("alert 4 panel", "info", t[:500])
    # proposed true_positive without narrative
    st, loc, b, pg = act(cl, "/alerts/1/disposition", follow="/alerts", status="true_positive", reason_code="confirmed_match", narrative="")
    note("confirm match w/o narrative", "info", f"{b}")
    st, loc, b, pg = act(cl, "/alerts/1/disposition", follow="/alerts", status="escalated", reason_code="insufficient_data", narrative="Name only hit; no ID provided")
    note("escalate with narrative", "info", f"{b}")
    # transactions on C-001 (customer id 1)
    cl.get("/customers/1")
    for amt, meth in [(60000, "cash"), (9000, "cash"), (9500, "cash"), (9800, "cash")]:
        st, loc, b, pg = act(cl, "/customers/1/transactions", follow="/customers/1", direction="inbound", method=meth, amount=str(amt), counterparty="Test Cpty", counterparty_country="IR", txn_date="2026-10-01")
        note(f"txn {amt} {meth}", "info", f"{st} {b}")
    t = text(cl.get("/customers/1")); i = t.find("Transaction monitoring"); note("customer 1 txn section", "info", t[i:i+1200])
    return


def stage9(cl):
    for amt in (52000, 53000, 54000):
        st, loc, b, pg = act(cl, "/customers/1/transactions", follow="/customers/1", direction="outbound", method="cash", amount=str(amt), counterparty_name="Gulf Traders", counterparty_country="AE", occurred_at="2026-10-02")
        note(f"structuring txn {amt}", "info", f"{b}")
    r = cl.get("/reports/new"); save("30_reports_new.html", r)
    t = text(r); note("reports/new", "info", t[t.find("New report"):][:500] if "New report" in t else t[300:900])
    opts = re.findall(r'<option value="([^"]+)"', r.text); note("report types/customers options", "info", str(opts)[:300])
    b = cl.get("/reports/build?customer_id=1&report_type=STR"); save("31_str_builder.html", b)
    note("builder status", "info", str(b.status_code))
    vals = dict(re.findall(r'name="(reporting_entity_name|entity_reference|reporter_name|reporter_email|first_name|last_name|nationality|birth_date|id_type|id_number)" value="([^"]*)"', b.text))
    note("STR builder prefill", "info", json.dumps(vals))
    return b


def stage10(cl, ids):
    post(cl, "/admin/org-profile", org_address="Office 12, Business Bay, Dubai", reporting_person_name="Layla MLRO",
         reporting_person_title="MLRO", reporting_person_phone="+971501234567", goaml_entity_reference="TEST-ORG-0001")
    b = cl.get("/reports/build?customer_id=1&report_type=STR")
    d = dict(customer_id="1", report_type="STR", reporting_entity_name="Grovisor Test DNFBP", entity_reference="TEST-ORG-0001",
             reporter_name="Layla MLRO", reporter_email="layla@mlro-test.local", first_name="Ahmed", last_name="Abd Al-Jaleel Al-Hasnawi",
             nationality="AE", birth_date="1980-01-01", gender="male", id_type="Passport", id_number="P1234567",
             amount="60000", transaction_type="cash_deposit", transaction_date="2026-10-01", source_account="", destination_account="",
             reason_description="Customer name matches UAE Local Terrorist List entry; large cash deposit from Iran-linked counterparty.",
             action_taken="Onboarding paused; funds not released.", evidence_pack_attached="yes")
    st, loc, bn, pg = act(cl, "/reports", **d)
    note("create STR draft", "info", f"{st} {loc} {bn}")
    save("32_report_detail.html", pg)
    m = re.search(r"/reports/(\d+)", loc or "")
    rid = m.group(1) if m else "1"
    t = text(pg); note("report detail", "info", t[t.find("Report"):][:700])
    r = cl.get(f"/reports/{rid}/export", follow_redirects=False)
    note("export before submit", "info", f"{r.status_code} {r.headers.get('content-type')} {r.text[:200]!r}")
    st, loc, bn, pg = act(cl, f"/reports/{rid}/submit", follow=f"/reports/{rid}")
    note("submit/finalise", "info", f"{st} {loc} {bn}")
    r = cl.get(f"/reports/{rid}/export", follow_redirects=False)
    note("export after submit", "info", f"{r.status_code} {r.headers.get('content-type')} {r.headers.get('content-disposition')}")
    (OUT / "str_export.xml").write_text(r.text, encoding="utf-8")
    return rid


def stage11(cl, rid):
    # can a finalised report with the missing account be repaired?
    b = cl.get(f"/reports/build?customer_id=1&report_type=STR&report_id={rid}")
    note("edit finalised report (builder)", "info", f"{b.status_code} {text(b)[300:420]}")
    d = dict(customer_id="1", report_type="STR", report_id=rid, reporting_entity_name="Grovisor Test DNFBP", entity_reference="TEST-ORG-0001",
             reporter_name="Layla MLRO", reporter_email="layla@mlro-test.local", first_name="Ahmed", last_name="Abd Al-Jaleel Al-Hasnawi",
             nationality="AE", birth_date="1980-01-01", gender="male", id_type="Passport", id_number="P1234567",
             amount="60000", transaction_type="cash_deposit", transaction_date="2026-10-01", source_account="AE070331234567890123456", destination_account="AE460090000000123456789",
             reason_description="Edited after finalise", action_taken="x", evidence_pack_attached="yes")
    st, loc, bn, pg = act(cl, "/reports", **d)
    note("re-save finalised report", "info", f"{st} {loc} {bn}")
    r = cl.get(f"/reports/{rid}/export")
    note("export after repair attempt", "info", f"{r.status_code} {r.text[:120]!r}")
    # new draft with accounts
    d.pop("report_id"); d["reason_description"] = "Customer name matches UAE Local Terrorist List entry; large cash deposit."
    st, loc, bn, pg = act(cl, "/reports", **d)
    rid2 = re.search(r"/reports/(\d+)", loc).group(1)
    st, loc, bn, pg = act(cl, f"/reports/{rid2}/submit", follow=f"/reports/{rid2}")
    note("submit report 2", "info", f"{bn}")
    r = cl.get(f"/reports/{rid2}/export")
    note("export report 2", "info", f"{r.status_code} {r.headers.get('content-type')} {r.headers.get('content-disposition')} len={len(r.text)}")
    (OUT / "str_export.xml").write_text(r.text, encoding="utf-8")
    return rid2

if __name__ == "__main__" and not os.environ.get("ONLY"):
    cl = stage1()
    ids = stage2(cl)
    stage4(cl, ids)
    stage5(cl, ids)
    c2, c3, cid = stage6(cl, ids)
    stage7(cl, ids, c2)
    stage8(cl, c2, ids, cid)
    stage9(cl)
    rid = stage10(cl, ids)
    stage11(cl, rid)
    json.dump(LOG, open(OUT / "log11.json", "w"), indent=1)

# ---------------------------------------------------------------- 2026-10-05 additions
def mobile_paging():
    """Mobile API alert paging (#402) + web queue ordering, on a fresh org."""
    LOG.clear()
    cl = stage1()
    for i in range(30):
        onboard(cl, f"S-{i:03d}", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1980-01-01")      # sanction, ~0.85
    for i in range(30):
        onboard(cl, f"P-{i:03d}", "Hassan Rouhani Test", birth_date="", nationality="IR")          # PEP, 1.0
    web = cl.get("/alerts?status=open")
    order = re.findall(r"<h\\d[^>]*>\\s*([^<]{3,60}?)\\s*</h\\d>|class=\"tag[^\"]*\">\\s*(sanction|pep|proliferation)", web.text)
    note("web /alerts first categories", "info", str([c for _, c in order][:8]))
    m = TestClient(app, base_url="https://testserver")
    r = m.post("/api/v1/auth/login", json={"email": "layla@mlro-test.local", "password": "A-strong-password-1"})
    tok = r.json()["token"]; H = {"Authorization": f"Bearer {tok}"}
    note("mobile login", "info", f"{r.status_code} mfa_required={r.json().get('mfa_required')}")
    r = m.get("/api/v1/alerts", headers=H); note("alerts while MFA-locked", "info", f"{r.status_code} {r.text[:100]}")
    r = m.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(cl._secret).now()}, headers=H)
    note("mobile mfa verify", "info", f"{r.status_code}")
    seen = []
    for off in (0, 20, 40):
        r = m.get(f"/api/v1/alerts?limit=20&offset={off}", headers=H).json()
        cats = [(a["category"], a["score"]) for a in r["alerts"]]
        note(f"mobile page offset={off}", "info", f"total={r['total']} truncated={r['truncated']} cats={[c for c,_ in cats][:3]}..{[c for c,_ in cats][-3:]} scores={[s for _,s in cats][:2]}..{[s for _,s in cats][-2:]}")
        seen += [a["id"] for a in r["alerts"]]
    note("paging overlap/skip", "info", f"unique={len(set(seen))} of {len(seen)}")
    for q in ("limit=0", "limit=-5", "limit=abc", "offset=-1", "limit=9999"):
        r = m.get(f"/api/v1/alerts?{q}", headers=H)
        note(f"mobile alerts?{q}", "info", f"{r.status_code} {r.text[:90]}")
    d = m.get("/api/v1/dashboard", headers=H).json()
    note("mobile dashboard", "info", f"cap={d.get('alerts_cap')} truncated={d.get('alerts_truncated')} open_total={d.get('alert_open_total')} open_rows={len(d.get('open_alerts', []))}")
    json.dump(LOG, open(OUT / "log_mobile.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "mobile":
    mobile_paging()

def web_order():
    LOG.clear()
    cl = stage1()
    for i in range(30):
        onboard(cl, f"S-{i:03d}", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1980-01-01")
    for i in range(30):
        onboard(cl, f"P-{i:03d}", "Hassan Rouhani Test", birth_date="", nationality="IR")
    t = text(cl.get("/alerts?status=open"))
    items = re.findall(r"(AHMED ABD AL-JALEEL AL-HASNAWI|Hassan Rouhani Test|HASSAN ROUHANI TEST)\s+(sanction|pep|role\.pep|[a-z ]{3,12})\s+(\d\.\d+)", t, re.I)
    note("web queue order (first 25)", "info", str([(a[:6], b, c) for a, b, c in items][:25]))
    d = text(cl.get("/dashboard")); i = d.find("open"); note("web dashboard text", "info", d[i:i+400])

if __name__ == "__main__" and os.environ.get("ONLY") == "web":
    web_order()

def new_workflows():
    LOG.clear()
    anon = TestClient(app, base_url="https://testserver")
    r = anon.get("/login"); save("login.html", r)
    t = text(r)
    note("sign-in page (anonymous)", "info", f"{r.status_code} list names present={[n for n in ('OFAC','UN Consolidated','EOCN','Local Terrorist','sanctions list') if n.lower() in t.lower()]} text={t[:520]}")
    note("signin-strands.js served", "info", str(anon.get("/static/js/signin-strands.js").status_code))
    cl = stage1()
    # PEP / high-risk onboarding
    st, loc, b, pg = onboard(cl, "E-001", "Hassan Rouhani Test", nationality="IR", birth_date="1948-11-12", sector="real_estate", jurisdiction_tier="high", cash_level="predominantly_cash", risk_level="")
    note("onboard PEP-name + IR + high-risk inputs", "info", f"{b}")
    t = text(pg); i = t.find("Risk assessment"); note("risk assessment panel", "info", t[i:i+500])
    # UBO add & screen (listed UBO)
    st, loc, b, pg = onboard(cl, "E-002", "Gulf Holdings LLC", customer_type="legal")
    cid = int(loc.rsplit("/", 1)[1]); note("onboard legal entity", "info", f"{st} {b}")
    st, loc, b, pg = act(cl, f"/customers/{cid}/ubo", follow=f"/customers/{cid}", person_name="Viktor Petrovich Sokolov", ownership_pct="60", control_type="ownership")
    note("add UBO matching OFAC entry", "info", f"{st} {b}")
    st, loc, b, pg = act(cl, f"/customers/{cid}/ubo", follow=f"/customers/{cid}", person_name="Nobody Clean", ownership_pct="45", control_type="ownership")
    note("add UBO to push total over 100%", "info", f"{b}")
    t = text(cl.get(f"/customers/{cid}")); i = t.find("Beneficial owners"); note("UBO section", "info", t[i:i+500])
    note("alerts after UBO", "info", str(alert_ids(cl)))
    # close / reactivate
    st, loc, b, pg = act(cl, f"/customers/{cid}/close", follow=f"/customers/{cid}", exit_reason="str_filed", exit_note="")
    note("close relationship (STR filed)", "info", f"{st} {b}")
    t = text(cl.get(f"/customers/{cid}")); note("closed page marker", "info", str("closed" in t.lower()) + " " + t[t.find("Reactivate"):][:160])
    st, loc, b, pg = act(cl, f"/customers/{cid}/reactivate", follow=f"/customers/{cid}")
    note("reactivate", "info", f"{st} {b}")
    st, loc, b, pg = act(cl, f"/customers/{cid}/close", follow=f"/customers/{cid}", exit_reason="bogus")
    note("close with invalid reason", "info", f"{st} {b}")
    # F4 re-check on new master
    ids = stage2(cl)
    for nm in ("LAYLA MLRO", "layla mlro"):
        st, loc, b, pg = act(cl, f"/admin/operators/{ids[1]}/rename", follow="/admin", name=nm)
        note(f"F4 rename officer to {nm!r}", "info", f"{b}")
    json.dump(LOG, open(OUT / "log_new_workflows.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "new":
    new_workflows()

def pep_onboard():
    LOG.clear()
    cl = stage1()
    st, loc, b, pg = onboard(cl, "E-001", "Hassan Rouhani Test", nationality="IR", birth_date="", jurisdiction_tier="fatf_greylist", cash_level="predominantly_cash")
    note("onboard PEP-list name, grey-list country, cash-heavy", "info", f"{st} {b}")
    t = text(pg); i = t.find("Risk assessment"); note("risk panel", "info", t[i:i+380])
    j = t.find("Alerts"); note("alerts queue", "info", str(alert_ids(cl)))
    a = text(cl.get(f"/alerts/{alert_ids(cl)[0]}/panel")) if alert_ids(cl) else ""
    note("PEP alert panel", "info", a[:420])
    al = text(cl.get("/alerts")); k = al.find("Hassan"); note("PEP alert row (wording)", "info", al[k-60:k+520] if k>0 else al[300:700])
if __name__ == "__main__" and os.environ.get("ONLY") == "pep":
    pep_onboard()
    json.dump(LOG, open(OUT / "log_pep.json", "w"), indent=1)

def run2():
    """Second 2026-10-05 run: single-operator mode, review-trail wording, org-profile save, rescreen vs pending_review."""
    LOG.clear()
    from amlkit.db import connect
    cl = stage1(); ids = stage2(cl)
    dbp = os.environ["AMLKIT_DB"]
    ref = lambda: dict(connect(dbp).execute("select goaml_entity_reference ref, org_address addr from organizations").fetchone())
    note("goAML profile after stage2", "info", str(ref()))
    # (a) browser-style re-save: the form renders the reference blank, so a browser posts it blank
    st, loc, b, pg = act(cl, "/admin/org-profile", follow="/admin", org_address="New address, Dubai", reporting_person_name="Layla MLRO",
                         reporting_person_title="MLRO", reporting_person_phone="+971501234567", goaml_entity_reference="")
    note("re-save profile with the (blank) form value", "info", f"{b} -> db {ref()}")
    # (b) four-eyes via rename: trail wording
    st, loc, b, pg = onboard(cl, "R-001", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12")
    cid = int(loc.rsplit("/", 1)[1]); aid = alert_ids(cl)[-1]
    def trail(c):
        t = text(cl.get(f"/customers/{c}")); i = t.find("propose"); return re.sub(r"\s+", " ", t[max(0, i-60):i+420]) if i >= 0 else t[:0]
    act(cl, f"/alerts/{aid}/disposition", follow="/alerts", status="false_positive", reason_code="different_dob", narrative="")
    act(cl, f"/admin/operators/{ids[0]}/rename", follow="/admin", name="Someone Else")
    st, loc, b, pg = act(cl, f"/alerts/{aid}/confirm", follow="/alerts", agree="yes", narrative="")
    note("rename-bypass confirm", "info", str(b))
    note("review trail shown to an inspector (rename bypass)", "info", trail(cid))
    # (c) honest single-operator mode on a fresh alert
    st, loc, b, pg = act(cl, "/admin/single-operator", follow="/admin", mode="on")
    note("turn single-operator mode on", "info", str(b))
    st, loc, b, pg = onboard(cl, "R-002", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12")
    cid2 = int(loc.rsplit("/", 1)[1]); aid2 = alert_ids(cl)[-1]
    st, loc, b, pg = act(cl, f"/alerts/{aid2}/disposition", follow="/alerts", status="false_positive", reason_code="different_dob", narrative="")
    note("single-operator dismissal banner", "info", str(b))
    note("review trail (single-operator mode)", "info", trail(cid2) or text(cl.get(f"/customers/{cid2}"))[:0])
    au = [r for r in audit_rows(cl, r"alert\.(propose|confirm|dismiss|disposition)") ][:3]
    for r in au: note("audit row", "info", r[:300])
    act(cl, "/admin/single-operator", follow="/admin", mode="off")
    # (d) rescreen while a dismissal awaits review
    st, loc, b, pg = onboard(cl, "R-003", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12")
    aid3 = alert_ids(cl)[-1]
    act(cl, f"/alerts/{aid3}/disposition", follow="/alerts", status="false_positive", reason_code="different_dob", narrative="")
    before = (alert_ids(cl), alert_ids(cl, "pending_review"))
    st, loc, b, pg = act(cl, "/admin/rescreen", follow="/admin")
    after = (alert_ids(cl), alert_ids(cl, "pending_review"))
    note("rescreen with a pending_review dismissal", "info", f"{b} open/pending before={before} after={after}")
    json.dump(LOG, open(OUT / "log_run2.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "run2":
    run2()

# ---------------------------------------------------------------- 2026-10-06 additions
def freeze_flow():
    """Not exercised before: confirmed match -> freeze obligation -> execute -> report -> resolve; plus /adverse-media (#403) and rescreen on an empty org."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    # rescreen on an org with NO customers: does the button report success?
    st, loc, b, pg = act(cl, "/admin/rescreen", follow="/admin")
    note("rescreen, org with zero customers", "info", str(b))
    st, loc, b, pg = onboard(cl, "F-001", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12")
    cid = int(loc.rsplit("/", 1)[1]); aid = alert_ids(cl)[-1]
    st, loc, b, pg = act(cl, "/admin/rescreen", follow="/admin")
    note("rescreen, 1 customer", "info", str(b))
    # disposition: confirmed match
    st, loc, b, pg = act(cl, f"/alerts/{aid}/disposition", follow="/alerts", status="true_positive", reason_code="confirmed_match", narrative="Name, DOB and nationality match the UAE Local Terrorist List entry.")
    note("confirm match (true positive) with narrative", "info", str(b))
    fo = cl.get("/freeze-obligations"); save("fo_list.html", fo)
    t = text(fo); i = t.find("Freeze"); note("freeze obligations list", "info", t[t.find("Obligations", 300):][:700])
    fids = sorted(set(int(x) for x in re.findall(r"/freeze-obligations/(\d+)", fo.text)))
    note("freeze ids", "info", str(fids))
    if not fids:
        note("no freeze obligation after confirmed match", "info", "stopping freeze walk")
        return
    fid = fids[0]
    d = cl.get(f"/freeze-obligations/{fid}"); save("fo_detail.html", d)
    td = text(d); j = td.find("Freeze"); note("freeze detail", "info", re.sub(r"\s+", " ", td[td.find("Log out", 300):][:1100]))
    opts = re.findall(r'<option value="([^"]+)"', d.text); note("detail option values", "info", str(opts)[:300])
    r = cl.get(f"/freeze-obligations/{fid}/execute", follow_redirects=False); note("GET execute form", "info", f"{r.status_code}")
    # execute freeze (blank asset first)
    st, loc, b, pg = act(cl, f"/freeze-obligations/{fid}/execute", follow=f"/freeze-obligations/{fid}", asset_type_1="bank_account", asset_identifier_1="", asset_amount_1="", notes="")
    note("execute freeze with no asset identifier", "info", f"{st} {b}")
    st, loc, b, pg = act(cl, f"/freeze-obligations/{fid}/execute", follow=f"/freeze-obligations/{fid}", asset_type_1="bank_account", asset_identifier_1="AE070331234567890123456", asset_amount_1="25000", notes="Account frozen 10:15, bank notified.")
    note("execute freeze with an account", "info", f"{st} {b}")
    td = text(cl.get(f"/freeze-obligations/{fid}")); note("freeze detail after execute", "info", re.sub(r"\s+", " ", td[td.find("Log out", 300):][:900]))
    st, loc, b, pg = act(cl, f"/freeze-obligations/{fid}/file-ffr", follow=f"/freeze-obligations/{fid}", reporter_email="layla@mlro-test.local")
    note("file FFR/CNMR report", "info", f"{st} {loc} {b}")
    td = text(cl.get(f"/freeze-obligations/{fid}")); note("freeze detail after report", "info", re.sub(r"\s+", " ", td[td.find("Log out", 300):][:700]))
    st, loc, b, pg = act(cl, f"/freeze-obligations/{fid}/resolve", follow=f"/freeze-obligations/{fid}", resolution_reason="bogus", authority_ref="", notes="")
    note("resolve with invalid reason", "info", f"{st} {b}")
    # adverse media list (#403)
    am = cl.get("/adverse-media"); ta = text(am)
    note("/adverse-media (empty state)", "info", f"{am.status_code} " + re.sub(r"\s+", " ", ta[ta.find("Log out", 300):][:520]))
    o = TestClient(app, base_url="https://testserver").get("/adverse-media", follow_redirects=False)
    note("/adverse-media anonymous", "info", f"{o.status_code} {o.headers.get('location')}")
    json.dump(LOG, open(OUT / "log_freeze.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "freeze":
    freeze_flow()

def unicode_variants():
    """#425: names pasted from PDFs (presentation forms, zero-width chars) must still screen."""
    import unicodedata
    LOG.clear()
    cl = stage1()
    def presentation(s):
        out = []
        for ch in s:
            alt = [chr(c) for c in range(0xFB50, 0xFEFF) if unicodedata.normalize("NFKC", chr(c)) == ch]
            out.append(alt[0] if alt else ch)
        return "".join(out)
    cases = {
        "plain Arabic alias": "أحمد عبد الجليل الحسناوي",
        "Arabic presentation forms (copy-paste from PDF)": presentation("أحمد عبد الجليل الحسناوي"),
        "Latin + zero-width space": "Ahmed​ Abd Al-Jaleel Al-Hasnawi",
        "Latin + zero-width joiner inside a token": "Ahmed Abd Al‍Jaleel Al-Hasnawi",
        "Latin + BOM": "﻿Ahmed Abd Al-Jaleel Al-Hasnawi",
        "fullwidth Latin": "Ａｈｍｅｄ Ａｂｄ Ａｌ-Ｊａｌｅｅｌ Ａｌ-Ｈａｓｎａｗｉ",
        "extra middle token": "Ahmed Mohammed Abd Al-Jaleel Al-Hasnawi",
    }
    for label, q in cases.items():
        r = post(cl, "/screen", name=q); t = text(r)
        hit = re.search(r"(\d+) match\(es\) for", t)
        note(f"screen: {label}", "info", f"matches={hit.group(1) if hit else ('none' if 'No match' in t else '?')} repr={q.encode('unicode_escape').decode()[:60]}")
    json.dump(LOG, open(OUT / "log_unicode.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "unicode":
    unicode_variants()

def csrf_and_draft_export():
    LOG.clear()
    cl = stage1()
    r = cl.post("/admin/org-profile", data={"org_address": "x", "goaml_entity_reference": "EVIL-REF"}, follow_redirects=False)
    note("POST /admin/org-profile without CSRF token", "info", f"{r.status_code} {text(r)[:90]}")
    r = cl.post("/logout", data={}, follow_redirects=False)
    note("POST /logout without CSRF token", "info", f"{r.status_code} {r.headers.get('location')}")
    r = cl.get("/dashboard", follow_redirects=False)
    note("still signed in after tokenless logout", "info", str(r.status_code))
    # incomplete draft: the 'Download goAML XML' link
    onboard(cl, "D-001", "Fatima Khan")
    d = dict(customer_id="1", report_type="STR", reporting_entity_name="Grovisor Test DNFBP", entity_reference="TEST", reporter_name="L", reporter_email="l@x.ae",
             first_name="Fatima", last_name="Khan", nationality="AE", reason_description="r", action_taken="a")
    st, loc, b, pg = act(cl, "/reports", **d)
    rid = re.search(r"/reports/(\d+)", loc).group(1)
    link = re.findall(r'href="(/reports/\d+/export)"', pg.text)
    r = cl.get(f"/reports/{rid}/export", follow_redirects=False)
    note("incomplete draft: Download goAML XML", "info", f"link_on_page={bool(link)} {r.status_code} {r.headers.get('content-type')} {r.text[:130]!r}")
    json.dump(LOG, open(OUT / "log_csrf_export.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "csrf":
    csrf_and_draft_export()

# ---------------------------------------------------------------- 2026-10-07 additions
def f1_recheck():
    """#426: four-eyes self-confirm anchored to operator id. Try every dodge reachable from the UI/API."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl)           # ids = [MLRO, officer, 2nd MLRO]
    omar = login("omar@mlro-test.local", "Officer-password-1")[0]
    # (a) web path: propose -> self-confirm -> rename -> self-confirm
    st, loc, b, pg = onboard(cl, "Q-001", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12")
    a1 = alert_ids(cl)[-1]
    act(cl, f"/alerts/{a1}/disposition", follow="/alerts", status="false_positive", reason_code="different_dob", narrative="")
    note("(a) self-confirm before rename", "info", str(act(cl, f"/alerts/{a1}/confirm", follow="/alerts", agree="yes", narrative="")[2]))
    act(cl, f"/admin/operators/{ids[0]}/rename", follow="/admin", name="Totally Different Name")
    note("(a) self-confirm AFTER self-rename", "info", str(act(cl, f"/alerts/{a1}/confirm", follow="/alerts", agree="yes", narrative="")[2]))
    note("(a) alert status after attempt", "info", f"pending={alert_ids(cl,'pending_review')} dismissed={alert_ids(cl,'false_positive')}")
    # (b) rename back to the proposer's original name (history is by id now)
    act(cl, f"/admin/operators/{ids[0]}/rename", follow="/admin", name="Layla MLRO")
    note("(b) self-confirm after renaming back", "info", str(act(cl, f"/alerts/{a1}/confirm", follow="/alerts", agree="yes", narrative="")[2]))
    # (c) officer renamed to the proposer's exact display name (F4) can still confirm: different id
    act(cl, f"/admin/operators/{ids[1]}/rename", follow="/admin", name="LAYLA MLRO")
    st, loc, b, pg = act(omar, f"/alerts/{a1}/confirm", follow="/alerts", agree="yes", narrative="")
    note("(c) different operator (named LAYLA MLRO) confirms", "info", f"{b}")
    trail = text(cl.get(f"/alerts?status=false_positive")); i = trail.find("propose")
    note("(c) trail an inspector reads", "info", re.sub(r"\s+", " ", trail[max(0, i-20):i+300]))
    # (d) mobile API path
    st, loc, b, pg = onboard(cl, "Q-002", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12")
    a2 = alert_ids(cl)[-1]
    m = TestClient(app, base_url="https://testserver")
    tok = m.post("/api/v1/auth/login", json={"email": "layla@mlro-test.local", "password": "A-strong-password-1"}).json()["token"]
    H = {"Authorization": f"Bearer {tok}"}
    m.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(cl._secret).now()}, headers=H)
    r = m.post(f"/api/v1/alerts/{a2}/disposition", json={"status": "false_positive", "reason_code": "different_dob", "narrative": ""}, headers=H)
    note("(d) mobile propose", "info", f"{r.status_code} {r.text[:120]}")
    act(cl, f"/admin/operators/{ids[0]}/rename", follow="/admin", name="Mobile Renamed")
    r = m.post(f"/api/v1/alerts/{a2}/confirm", json={"agree": True, "narrative": ""}, headers=H)
    note("(d) mobile self-confirm after rename", "info", f"{r.status_code} {r.text[:200]}")
    # (e) bulk-dismiss path
    st, loc, b, pg = onboard(cl, "Q-003", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12")
    cid3 = int(loc.rsplit("/", 1)[1]); a3 = alert_ids(cl)[-1]
    act(cl, "/alerts/bulk-dismiss", follow="/alerts", customer_id=str(cid3), reason_code="name_coincidence", back_to="/alerts")
    act(cl, f"/admin/operators/{ids[0]}/rename", follow="/admin", name="Bulk Renamed")
    note("(e) bulk-dismiss then rename then self-confirm", "info", str(act(cl, f"/alerts/{a3}/confirm", follow="/alerts", agree="yes", narrative="")[2]))
    # (f) 2nd MLRO (different id) confirms the bulk one
    c3, st, loc = login("mlro2@mlro-test.local", "Mlro2-password-1")
    note("(f) 2nd MLRO login", "info", f"{st} {loc}")
    json.dump(LOG, open(OUT / "log_f1_recheck.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "f1":
    f1_recheck()

def rule_config():
    """Not exercised before: /admin/rule-config (KYT thresholds) -> effect on alerts, bounds, audit, role gate."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    omar = login("omar@mlro-test.local", "Officer-password-1")[0]
    r = cl.get("/admin/rule-config"); save("rule_config.html", r)
    t = text(r); note("rule-config page", "info", f"{r.status_code} " + re.sub(r"\s+", " ", t[t.find("Transaction Monitoring"):][:900]))
    note("linked from /admin?", "info", str("rule-config" in cl.get("/admin").text))
    o = omar.get("/admin/rule-config", follow_redirects=False); note("officer GET rule-config", "info", f"{o.status_code} {o.headers.get('location')}")
    onboard(cl, "K-001", "Fatima Khan")
    def txn(amount, method="cash"):
        return act(cl, "/customers/1/transactions", follow="/customers/1", direction="inbound", method=method, amount=str(amount), counterparty_name="Gulf Traders", counterparty_country="AE", occurred_at="2026-10-02")[2]
    note("baseline: 60,000 cash (default threshold 55,000)", "info", str(txn(60000)))
    base = dict(large_cash_threshold_aed="55000", structuring_window_days="7", velocity_window_hours="24", velocity_max_count="10", high_risk_countries="IR, KP")
    def save_cfg(**kw):
        d = dict(base); d.update(kw)
        st, loc, b, pg = act(cl, "/admin/rule-config", follow="/admin/rule-config", **d); return st, b
    note("raise threshold to 1,000,000", "info", str(save_cfg(large_cash_threshold_aed="1000000")))
    note("same 60,000 cash after raising to 1,000,000", "info", str(txn(60000)))
    t = text(cl.get("/admin/rule-config")); note("page warns when threshold > AED 55,000?", "info", str("55,000" in t or "55000" in t) + " | " + re.sub(r"\s+", " ", t[t.find("Large"):][:260]))
    note("threshold 0", "info", str(save_cfg(large_cash_threshold_aed="0")))
    note("threshold 1,000,001", "info", str(save_cfg(large_cash_threshold_aed="1000001")))
    note("threshold 'abc'", "info", str(save_cfg(large_cash_threshold_aed="abc")))
    note("lower threshold to 10,000", "info", str(save_cfg(large_cash_threshold_aed="10000")))
    note("12,000 cash after lowering to 10,000", "info", str(txn(12000)))
    note("high-risk countries 'ZZ, not a country'", "info", str(save_cfg(high_risk_countries="ZZ, not a country")))
    note("high-risk countries blank (disable list)", "info", str(save_cfg(high_risk_countries="")))
    au = audit_rows(cl, r"rule|kyt|threshold")[:4]
    for a in au: note("audit row", "info", a[:260])
    json.dump(LOG, open(OUT / "log_rule_config.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "rules":
    rule_config()

# ---------------------------------------------------------------- 2026-10-10 additions
BOM = b'\xef\xbb\xbf'

def exports_and_evidence():
    """Not exercised before: evidence pack (HTML + PDF), alerts/customers/audit CSV exports (formula injection, Arabic, cross-org), compliance calendar."""
    LOG.clear()
    import csv, io
    cl = stage1(); ids = stage2(cl)
    cases = [("X-001", "Ahmed Abd Al-Jaleel Al-Hasnawi", {"birth_date": "1975-03-12"}),
             ("X-002", "=HYPERLINK(\"http://evil.example\",\"click\")", {}),
             ("X-003", "+cmd|' /C calc'!A0", {}),
             ("X-004", "@SUM(1+1)", {}),
             ("X-005", "Fatima \"Fay\", Al Khan\nSecond Line", {}),
             ("X-006", "عمر الضابط", {})]
    cids = {}
    for ref, nm, kw in cases:
        st, loc, b, pg = onboard(cl, ref, nm, **kw)
        cids[ref] = int(loc.rsplit("/", 1)[1]) if loc else None
        note(f"onboard {ref} {nm[:24]!r}", "info", f"{st} {b}")
    # customers.csv
    r = cl.get("/customers.csv"); raw = r.content
    has_bom = raw[:3] == BOM
    note("customers.csv", "info", f"{r.status_code} {r.headers.get('content-type')} {r.headers.get('content-disposition')} bom={has_bom} bytes={len(raw)}")
    (OUT / "customers.csv").write_bytes(raw)
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
    names = [row for row in rows if any(c.startswith(("=", "+", "-", "@", "'=")) or "HYPERLINK" in c or "calc" in c or "SUM(" in c for c in row)]
    note("customers.csv dangerous-looking cells", "info", json.dumps([[c for c in row if any(k in c for k in ("HYPERLINK", "calc", "SUM("))] for row in names], ensure_ascii=False))
    note("customers.csv header", "info", str(rows[0]))
    ar_ok = any("عمر" in ",".join(r_) for r_ in rows); ml_ok = any("Second Line" in ",".join(r_) for r_ in rows)
    note("customers.csv arabic + multiline preserved", "info", f"{ar_ok} {ml_ok}")
    # alerts.csv
    r = cl.get("/alerts.csv"); (OUT / "alerts.csv").write_bytes(r.content)
    note("alerts.csv", "info", f"{r.status_code} {r.headers.get('content-type')} head={r.text[:240]!r}")
    # audit export
    r = cl.get("/audit/export"); (OUT / "audit.csv").write_bytes(r.content)
    note("audit/export (MLRO)", "info", f"{r.status_code} {r.headers.get('content-type')} head={r.text[:200]!r}")
    omar = login("omar@mlro-test.local", "Officer-password-1")[0]
    for p in ("/audit/export", "/customers.csv", "/alerts.csv"):
        o = omar.get(p, follow_redirects=False); note(f"officer GET {p}", "info", f"{o.status_code} {o.headers.get('location')}")
    # evidence pack
    cid = cids["X-001"]
    r = cl.get(f"/customers/{cid}/evidence"); t = text(r); (OUT / "evidence.txt").write_text(t)
    note("evidence page", "info", f"{r.status_code} " + re.sub(r"\s+", " ", t[t.find("Evidence"):][:900]))
    r = cl.get(f"/customers/{cid}/evidence.pdf", follow_redirects=False)
    note("evidence.pdf", "info", f"{r.status_code} {r.headers.get('content-type')} {r.headers.get('content-disposition')} bytes={len(r.content)} magic={r.content[:5]!r} body={r.text[:150] if r.status_code != 200 else ''!r}")
    if r.status_code == 200: (OUT / "evidence.pdf").write_bytes(r.content)
    # cross-org: second org must not read this customer
    other = TestClient(app, base_url="https://testserver"); other.get("/register-organization")
    rr = post(other, "/register-organization", org_name="Other Firm", name="Other MLRO", email="other@mlro-test.local", password="A-strong-password-1", invite_code="test-invite")
    tok = re.search(r"/verify-email\?token=([^\"&<\s]+)", other.get("/register-organization").text or "") or re.search(r"/verify-email\?token=([^\"&<\s]+)", rr.text)
    if tok:
        other.get(f"/verify-email?token={tok.group(1)}", follow_redirects=False)
    for p in (f"/customers/{cid}", f"/customers/{cid}/evidence", f"/customers/{cid}/evidence.pdf"):
        o = other.get(p, follow_redirects=False); note(f"other org GET {p}", "info", f"{o.status_code} {o.headers.get('location')} sees_name={'Hasnawi' in o.text}")
    # compliance calendar
    r = cl.get("/compliance/calendar"); t = text(r); note("compliance calendar", "info", f"{r.status_code} " + re.sub(r"\s+", " ", t[t.find("Compliance"):][:700]))
    h = {"X-CSRF-Token": csrf(cl), "Content-Type": "application/json"}
    for body in ({"title": "Annual goAML re-registration check", "description": "", "due_date": "2026-12-31", "recurrence": "annual"},
                 {"title": "bad date", "description": "", "due_date": "31/12/2026", "recurrence": "annual"},
                 {"title": "bad recurrence", "description": "", "due_date": "2026-12-31", "recurrence": "hourly"},
                 {"title": "x" * 5000, "description": "", "due_date": "2026-12-31", "recurrence": "annual"}):
        r = cl.post("/compliance/deadlines", json=body, headers=h); note(f"deadline {body['title'][:20]!r} due={body['due_date']} rec={body['recurrence']}", "info", f"{r.status_code} {r.text[:120]}")
    r = cl.get("/compliance/deadlines"); note("deadline list", "info", f"{r.status_code} {r.text[:200]}")
    json.dump(LOG, open(OUT / "log_exports.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "exports":
    exports_and_evidence()

def second_org_client(email="other@mlro-test.local"):
    c = TestClient(app, base_url="https://testserver")
    c.get("/register-organization")
    r = post(c, "/register-organization", org_name="Other Firm", name="Other MLRO", email=email, password="A-strong-password-1", invite_code="test-invite")
    m = re.search(r"/verify-email\?token=([^\"&<\s]+)", r.text)
    c.get(f"/verify-email?token={m.group(1)}", follow_redirects=False)
    p = c.get("/mfa/setup", follow_redirects=False)
    secret = re.search(r"\b([A-Z2-7]{32})\b", p.text).group(1)
    post(c, "/mfa/setup", code=pyotp.TOTP(secret).now())
    c._secret = secret
    return c

def cross_org_and_diagram():
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    st, loc, b, pg = onboard(cl, "Y-001", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12")
    cid = int(loc.rsplit("/", 1)[1])
    other = second_org_client()
    note("second org signed in", "info", str(other.get("/dashboard", follow_redirects=False).status_code))
    for p in (f"/customers/{cid}", f"/customers/{cid}/evidence", f"/customers/{cid}/evidence.pdf", "/alerts/1/panel", "/reports/1"):
        o = other.get(p, follow_redirects=False)
        note(f"other org GET {p}", "info", f"{o.status_code} {o.headers.get('location')} leaks_name={'Hasnawi' in o.text or 'HASNAWI' in o.text}")
    o = other.get("/customers.csv"); note("other org customers.csv leaks?", "info", str("Hasnawi" in o.text))
    o = other.get("/alerts.csv"); note("other org alerts.csv leaks?", "info", str("HASNAWI" in o.text))
    # diagram / name edge cases
    for label, nm in [("quote+newline", 'Fatima "Fay", Al Khan\nSecond Line'), ("html in name", '"><img src=x onerror=alert(1)>'), ("svg/dot injection", 'A" -> "B"; label="x')]:
        st, loc, b, pg = onboard(cl, "Y-" + label[:3], nm)
        cid2 = int(loc.rsplit("/", 1)[1]) if loc else None
        pgd = cl.get(f"/customers/{cid2}") if cid2 else pg
        raw = pgd.text
        i = raw.find("UBO ownership"); seg = raw[i:i+2500]
        note(f"customer page, name {label}", "info", f"status={pgd.status_code} raw_onerror_tag={'<img src=x onerror' in raw} diagram_fallback={('could not' in seg.lower() or 'unavailable' in seg.lower())} svg_present={'<svg' in seg}")
    json.dump(LOG, open(OUT / "log_cross_org.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "xorg":
    cross_org_and_diagram()

# ---------------------------------------------------------------- 2026-10-11 additions
def operator_lifecycle():
    """Not exercised before: add / deactivate / reactivate / reset password / change password, session kill, last-MLRO guard, login messages."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl)          # ids = [MLRO, officer(Omar), 2nd MLRO]
    omar, st, loc = login("omar@mlro-test.local", "Officer-password-1")
    note("officer signed in", "info", f"{st} {loc} dashboard={omar.get('/dashboard', follow_redirects=False).status_code}")
    # deactivate officer: does the open session die at once?
    st, loc, b, pg = act(cl, f"/admin/operators/{ids[1]}/deactivate", follow="/admin")
    note("MLRO deactivates officer", "info", str(b))
    r = omar.get("/dashboard", follow_redirects=False); note("officer's open session after deactivation", "info", f"{r.status_code} {r.headers.get('location')}")
    c2, st, loc = login("omar@mlro-test.local", "Officer-password-1")
    def login_msg(email, pw):
        c = TestClient(app, base_url="https://testserver"); c.get("/login")
        r = post(c, "/login", email=email, password=pw)
        pg = c.get(r.headers["location"]) if r.status_code in (302, 303) and r.headers.get("location") else r
        t = text(pg); i = t.find("Sign in to your workspace")
        return r.status_code, r.headers.get("location"), re.sub(r"\s+", " ", t[i:i+150]) if i >= 0 else t[:150]
    note("deactivated officer logs in again", "info", str(login_msg("omar@mlro-test.local", "Officer-password-1")))
    bad, st2, loc2 = login("omar@mlro-test.local", "wrong-password-xx")
    note("wrong password, active account", "info", str(login_msg("mlro2@mlro-test.local", "wrong-password-xx")))
    note("unknown email", "info", str(login_msg("nobody@mlro-test.local", "wrong-password-xx")))
    st, loc, b, pg = act(cl, f"/admin/operators/{ids[1]}/reactivate", follow="/admin")
    note("MLRO reactivates officer", "info", str(b))
    omar2, st, loc = login("omar@mlro-test.local", "Officer-password-1")
    note("officer logs in after reactivation", "info", f"{st} {loc}")
    # reset password
    omar3, _, _ = login("omar@mlro-test.local", "Officer-password-1")
    for label, pw in [("too short", "short"), ("10 chars, no complexity", "aaaaaaaaaa"), ("numeric only", "1234567890"), ("good", "New-officer-pass-9")]:
        try:
            r = cl.post(f"/admin/operators/{ids[1]}/reset-password", data={"new_password": pw, "csrf_token": csrf(cl)}, follow_redirects=False)
            pg = cl.get(r.headers["location"]) if r.status_code in (302, 303) else r
            note(f"reset password: {label}", "info", f"{r.status_code} {banner(pg.text) if r.status_code in (302,303) else text(r)[:140]}")
        except Exception as exc:
            note(f"reset password: {label}", "info", f"UNHANDLED {type(exc).__name__}: {exc} (a live server returns HTTP 500)")
    r = omar3.get("/dashboard", follow_redirects=False); note("officer's older session after reset", "info", f"{r.status_code} {r.headers.get('location')}")
    o_old, st, loc = login("omar@mlro-test.local", "Officer-password-1"); note("old password after reset", "info", f"{st} {loc}")
    o_new, st, loc = login("omar@mlro-test.local", "New-officer-pass-9"); note("new password after reset", "info", f"{st} {loc}")
    # change own password at /profile/change-password
    for label, old, new in [("wrong current", "nope-nope-nope", "Another-pass-77"), ("weak new", "New-officer-pass-9", "aaaaaaaaaa"), ("same as current", "New-officer-pass-9", "New-officer-pass-9"), ("good", "New-officer-pass-9", "Another-pass-77")]:
        try:
            r = o_new.post("/profile/change-password", data={"old_password": old, "new_password": new, "csrf_token": csrf(o_new)}, follow_redirects=False)
            pg = o_new.get(r.headers["location"]) if r.status_code in (302, 303) else r
            note(f"change own password: {label}", "info", f"{r.status_code} {banner(pg.text) if r.status_code in (302,303) else text(r)[:140]}")
        except Exception as exc:
            note(f"change own password: {label}", "info", f"UNHANDLED {type(exc).__name__}: {exc} (a live server returns HTTP 500)")
    # last-MLRO guard + self deactivation
    st, loc, b, pg = act(cl, f"/admin/operators/{ids[2]}/deactivate", follow="/admin"); note("deactivate 2nd MLRO (1 other active)", "info", str(b))
    st, loc, b, pg = act(cl, f"/admin/operators/{ids[0]}/deactivate", follow="/admin"); note("deactivate the LAST active MLRO (self)", "info", str(b))
    # roles
    st, loc, b, pg = act(cl, "/admin/operators", follow="/admin", name="Dup Mail", email="omar@mlro-test.local", password="dup-password-123", role="officer")
    note("add operator with an existing email", "info", str(b))
    st, loc, b, pg = act(cl, "/admin/operators", follow="/admin", name="Weak Pw", email="weak@mlro-test.local", password="aaaaaaaaaa", role="officer")
    note("add operator with a weak password", "info", str(b))
    st, loc, b, pg = act(cl, "/admin/operators", follow="/admin", name="Bad Role", email="role@mlro-test.local", password="strong-password-12", role="superuser")
    note("add operator with an invalid role", "info", str(b))
    au = audit_rows(cl, r"operator\.|password|session")[:8]
    for a in au: note("audit row", "info", a[:230])
    json.dump(LOG, open(OUT / "log_operator_lifecycle.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "ops":
    operator_lifecycle()

# ---------------------------------------------------------------- 2026-10-12 additions
def documents_and_triage():
    """Not exercised before: customer documents (mobile API upload/list/download), case notes, transaction-alert disposition."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    st, loc, b, pg = onboard(cl, "D-001", "Fatima Khan"); cid = int(loc.rsplit("/", 1)[1])
    m = TestClient(app, base_url="https://testserver")
    tok = m.post("/api/v1/auth/login", json={"email": "layla@mlro-test.local", "password": "A-strong-password-1"}).json()["token"]
    H = {"Authorization": f"Bearer {tok}"}
    m.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(cl._secret).now()}, headers=H)
    pdf = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF"
    cases = [("passport.pdf", pdf, "application/pdf", "passport"),
             ("page.html", b"<script>alert(1)</script>", "text/html", "passport"),
             ("pic.svg", b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>", "image/svg+xml", "passport"),
             ("run.exe", b"MZ\x90\x00", "application/octet-stream", "passport"),
             ("../../etc/evil.pdf", pdf, "application/pdf", "passport"),
             ("fake.pdf", b"this is not a pdf", "application/pdf", "passport"),
             ("empty.pdf", b"", "application/pdf", "passport"),
             ("big.pdf", pdf + b"0" * (26 * 1024 * 1024), "application/pdf", "passport"),
             ("ok.pdf", pdf, "application/pdf", "not_a_doc_type")]
    doc_ids = {}
    for fn, data, ct, dt in cases:
        r = m.post(f"/api/v1/customers/{cid}/documents?doc_type={dt}", files={"file": (fn, data, ct)}, headers=H)
        note(f"upload {fn} ({len(data)} B, {dt})", "info", f"{r.status_code} {r.text[:170]}")
        try:
            doc_ids[fn] = r.json().get("document_id")
        except Exception:
            pass
    r = m.get(f"/api/v1/customers/{cid}/documents", headers=H); note("list documents", "info", f"{r.status_code} {r.text[:400]}")
    for fn, did in doc_ids.items():
        if did:
            d = m.get(f"/api/v1/customers/{cid}/documents/{did}", headers=H)
            note(f"download {fn}", "info", f"{d.status_code} ct={d.headers.get('content-type')} cd={d.headers.get('content-disposition')} nosniff={d.headers.get('x-content-type-options')}")
    # cross-org
    other = second_org_client()
    m2 = TestClient(app, base_url="https://testserver")
    t2 = m2.post("/api/v1/auth/login", json={"email": "other@mlro-test.local", "password": "A-strong-password-1"}).json().get("token")
    H2 = {"Authorization": f"Bearer {t2}"}
    import time; time.sleep(30 - time.time() % 30 + 1)   # TOTP replay guard: the enrol code cannot be reused in the same window
    m2.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(other._secret).now()}, headers=H2)
    r = m2.get(f"/api/v1/customers/{cid}/documents", headers=H2); note("other org list documents", "info", f"{r.status_code} {r.text[:80]}")
    for fn, did in list(doc_ids.items())[:1]:
        r = m2.get(f"/api/v1/customers/{cid}/documents/{did}", headers=H2); note("other org download document", "info", f"{r.status_code} len={len(r.content)} {r.text[:60]!r}")
    r = m2.post(f"/api/v1/customers/{cid}/documents?doc_type=passport", files={"file": ("x.pdf", pdf, "application/pdf")}, headers=H2); note("other org upload to this customer", "info", f"{r.status_code} {r.text[:80]}")
    # notes
    for body in ("Reviewed source of funds; bank statement on file.", "<img src=x onerror=alert(1)>", "x" * 20000):
        st, loc, b, pg = act(cl, f"/customers/{cid}/notes", follow=f"/customers/{cid}", body=body)
        raw = pg.text
        note(f"note ({body[:16]!r}, {len(body)} chars)", "info", f"{st} {b} raw_tag_in_page={'<img src=x onerror' in raw}")
    # transaction-alert disposition
    for i in range(3):
        act(cl, f"/customers/{cid}/transactions", follow=f"/customers/{cid}", direction="inbound", method="cash", amount="60000", counterparty_name="Gulf Traders", counterparty_country="IR", occurred_at="2026-10-02")
    t = cl.get(f"/customers/{cid}").text
    tids = sorted(set(int(x) for x in re.findall(r"/transaction-alerts/(\d+)/disposition", t)))
    note("transaction alert ids", "info", str(tids))
    if tids:
        for status, nt in (("false_positive", ""), ("true_positive", "Cash from sanctioned-country counterparty; escalating to STR.")):
            if len(tids) >= 1:
                tid = tids.pop(0)
                st, loc, b, pg = act(cl, f"/transaction-alerts/{tid}/disposition", follow=f"/customers/{cid}", status=status, note=nt)
                note(f"transaction alert {tid} -> {status} note={nt[:20]!r}", "info", f"{st} {b}")
        st, loc, b, pg = act(cl, f"/transaction-alerts/{tids[0] if tids else 999}/disposition", follow=f"/customers/{cid}", status="bogus", note="")
        note("transaction alert -> invalid status", "info", str(b))
        au = audit_rows(cl, r"transaction_alert")[:4]
        for a in au: note("audit row", "info", a[:240])
    json.dump(LOG, open(OUT / "log_documents_triage.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "docs":
    documents_and_triage()

# ---------------------------------------------------------------- 2026-10-13 additions
def policies_notifications_signatures():
    """Not exercised before: policy library upload/versions/download, notifications, feedback form, customer e-signature record, UAE PASS inertness."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    omar = login("omar@mlro-test.local", "Officer-password-1")[0]
    pdf = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF"
    docx = b"PK\x03\x04" + b"\x00" * 60
    r = cl.get("/policies"); t = text(r); note("policies page (empty)", "info", f"{r.status_code} " + re.sub(r"\s+", " ", t[t.find("Polic", 300):][:300]))
    cats = re.findall(r'<option value="([^"]+)"', cl.get("/policies").text); note("policy categories", "info", str(cats))
    cat = cats[0] if cats else "aml_policy"
    def up(title, fn, data, ct, c=cl, category=None):
        r = c.post("/policies/upload", data={"title": title, "category": category or cat, "csrf_token": csrf(c)}, files={"file": (fn, data, ct)}, follow_redirects=False)
        pg = c.get(r.headers["location"]) if r.status_code in (302, 303) and r.headers.get("location") else r
        return r.status_code, banner(pg.text) if r.status_code in (302, 303) else text(r)[:140]
    note("upload AML Policy v1 (pdf)", "info", str(up("AML Policy", "aml_policy_v1.pdf", pdf, "application/pdf")))
    note("upload AML Policy again (v2)", "info", str(up("AML Policy", "aml_policy_v2.pdf", pdf + b"v2", "application/pdf")))
    note("upload docx", "info", str(up("Sanctions SOP", "sop.docx", docx, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")))
    note("upload html as policy", "info", str(up("Bad", "p.html", b"<script>alert(1)</script>", "text/html")))
    note("upload exe renamed .pdf", "info", str(up("Bad2", "p.pdf", b"MZ\x90\x00 not a pdf", "application/pdf")))
    note("upload with bad category", "info", str(up("Bad3", "p3.pdf", pdf, "application/pdf", category="nonsense")))
    note("upload as officer (non-MLRO)", "info", str(up("Officer Policy", "o.pdf", pdf, "application/pdf", c=omar)))
    t = cl.get("/policies").text; pids = sorted(set(int(x) for x in re.findall(r"/policies/(\d+)/download", t))); note("policy ids", "info", str(pids))
    t2 = text(cl.get("/policies")); note("policies list text", "info", re.sub(r"\s+", " ", t2[t2.find("AML Policy"):][:360]))
    for pid in pids[:2]:
        d = cl.get(f"/policies/{pid}/download", follow_redirects=False); note(f"download policy {pid}", "info", f"{d.status_code} ct={d.headers.get('content-type')} cd={d.headers.get('content-disposition')} nosniff={d.headers.get('x-content-type-options')}")
    o = omar.get(f"/policies/{pids[0]}/download" if pids else "/policies/1/download", follow_redirects=False); note("officer downloads policy", "info", f"{o.status_code}")
    other = second_org_client()
    o2 = other.get(f"/policies/{pids[0]}/download" if pids else "/policies/1/download", follow_redirects=False); note("other org downloads policy", "info", f"{o2.status_code} {o2.headers.get('location')}")
    # notifications
    r = cl.get("/notifications"); t = text(r); note("notifications page", "info", f"{r.status_code} " + re.sub(r"\s+", " ", t[t.find("Notification", 300):][:400]))
    r = cl.get("/notifications/unread-count"); note("unread count", "info", f"{r.status_code} {r.text[:80]}")
    st, loc, b, pg = act(cl, "/notifications/read-all", follow="/notifications"); note("mark all read", "info", f"{st} {b}")
    # feedback
    st, loc, b, pg = act(cl, "/feedback", follow="/dashboard", message="The dashboard is clear.", page="/dashboard"); note("send feedback", "info", f"{st} {b}")
    st, loc, b, pg = act(cl, "/feedback", follow="/dashboard", message="", page="/dashboard"); note("send empty feedback", "info", f"{st} {b}")
    st, loc, b, pg = act(cl, "/feedback", follow="/dashboard", message="<script>alert(1)</script>", page="https://evil.example/x"); note("feedback with script and external page", "info", f"{st} {loc} {b}")
    fb = cl.get("/admin/feedback"); tf = text(fb); note("admin feedback list", "info", f"{fb.status_code} raw_script={'<script>alert(1)' in fb.text} " + re.sub(r"\s+", " ", tf[tf.find('Feedback', 300):][:300]))
    # signature record
    st, loc, b, pg = onboard(cl, "S-001", "Fatima Khan"); cid = int(loc.rsplit("/", 1)[1])
    st, loc, b, pg = act(cl, f"/customers/{cid}/signatures", follow=f"/customers/{cid}", purpose="Risk acknowledgment", signer_name="Fatima Khan", signer_role="customer", statement="I confirm the information provided is accurate.")
    note("record e-signature", "info", f"{st} {b}")
    t = text(cl.get(f"/customers/{cid}")); i = t.find("Risk acknowledgment"); note("signature shown on case file", "info", re.sub(r"\s+", " ", t[max(0, i-120):i+420]) if i >= 0 else "not found")
    st, loc, b, pg = act(cl, f"/customers/{cid}/signatures", follow=f"/customers/{cid}", purpose="", signer_name="x", signer_role="customer", statement="")
    note("signature with empty purpose/statement", "info", f"{st} {b}")
    # UAE PASS inert
    for p in ("/auth/uaepass/start", f"/customers/{cid}/uaepass/start"):
        r = cl.get(p, follow_redirects=False); note(f"UAE PASS {p} (no credentials)", "info", f"{r.status_code} {r.headers.get('location')}")
    json.dump(LOG, open(OUT / "log_policies_notifications.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "misc":
    policies_notifications_signatures()

# ---------------------------------------------------------------- 2026-10-14 additions
def search_and_mobile_customers():
    """Not exercised before: customer search (Latin/Arabic/wildcards/injection), mobile create-customer validation, risk-factor edits and their audit."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    for ref, nm, kw in [("Q-001", "Ahmed Abd Al-Jaleel Al-Hasnawi", {"name_arabic": "أحمد عبد الجليل الحسناوي"}),
                        ("Q-002", "Fatima Khan", {}), ("Q-003", "100% Trading_LLC", {}), ("Q-004", "O'Brien Holdings", {})]:
        onboard(cl, ref, nm, **kw)
    other = second_org_client()
    onboard(other, "Z-001", "Ahmed Zeta Outsider")
    def srch(q, c=cl):
        r = c.get("/customers", params={"q": q}); t = r.text
        refs = sorted(set(re.findall(r"\b([QZ]-00\d)\b", text(r))))
        return r.status_code, refs
    for label, q in [("Latin partial 'jaleel'", "jaleel"), ("Arabic surname", "الحسناوي"), ("Arabic without hamza/tashkeel", "احمد عبد الجليل"), ("transliteration 'Ahmad Jalil'", "Ahmad Jalil"), ("reference 'Q-002'", "Q-002"),
                     ("wildcard '%'", "%"), ("underscore '_'", "_"), ("literal '100%'", "100%"), ("quote O'Brien", "O'Brien"), ("injection", "' OR 1=1 --"), ("other org's name", "Zeta"), ("2000 chars", "a" * 2000)]:
        note(f"customer search: {label}", "info", str(srch(q)))
    # mobile create
    m = TestClient(app, base_url="https://testserver")
    tok = m.post("/api/v1/auth/login", json={"email": "layla@mlro-test.local", "password": "A-strong-password-1"}).json()["token"]
    H = {"Authorization": f"Bearer {tok}"}
    m.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(cl._secret).now()}, headers=H)
    base = dict(reference="M-001", full_name="Omar Test Customer", nationality="AE", birth_date="1985-02-02")
    def mk(**kw):
        d = dict(base); d.update(kw); r = m.post("/api/v1/customers", json=d, headers=H); return r.status_code, r.text[:170].replace("\n", " ")
    note("mobile create: valid", "info", str(mk()))
    note("mobile create: duplicate reference", "info", str(mk(full_name="Another Person")))
    note("mobile create: birth_date '31/12/1985'", "info", str(mk(reference="M-002", birth_date="31/12/1985")))
    note("mobile create: future birth_date", "info", str(mk(reference="M-003", birth_date="2999-01-01")))
    note("mobile create: nationality 'UAE' (3 letters)", "info", str(mk(reference="M-004", nationality="UAE")))
    note("mobile create: nationality 'ZZ'", "info", str(mk(reference="M-005", nationality="ZZ")))
    note("mobile create: customer_type 'alien'", "info", str(mk(reference="M-006", customer_type="alien")))
    note("mobile create: empty full_name", "info", str(mk(reference="M-007", full_name="")))
    note("mobile create: 5000-char name", "info", str(mk(reference="M-008", full_name="N" * 5000)))
    note("mobile create: sector 'weapons'", "info", str(mk(reference="M-009", sector="weapons")))
    note("mobile create: UBOs sum to 180%", "info", str(mk(reference="M-010", customer_type="legal", full_name="Gulf Holdings LLC", ubos=[{"name": "A One", "ownership_pct": 90, "control_type": "ownership"}, {"name": "B Two", "ownership_pct": 90, "control_type": "ownership"}])))
    # risk factor edit + audit
    rid = None
    lst = m.get("/api/v1/customers", headers=H).json()
    cust = next((c for c in (lst.get("customers") if isinstance(lst, dict) else lst) if c.get("reference") == "M-001"), None)
    if cust:
        rid = cust["id"]
        r = m.patch(f"/api/v1/customers/{rid}/risk-factors", json={"cash_level": "predominantly_cash", "jurisdiction_tier": "fatf_blacklist"}, headers=H); note("risk-factors up", "info", f"{r.status_code} {r.text[:160]}")
        r = m.patch(f"/api/v1/customers/{rid}/risk-factors", json={"cash_level": "non_cash", "jurisdiction_tier": "standard"}, headers=H); note("risk-factors back down (no reason given)", "info", f"{r.status_code} {r.text[:160]}")
        r = m.patch(f"/api/v1/customers/{rid}/risk-factors", json={"sector": "weapons"}, headers=H); note("risk-factors invalid sector", "info", f"{r.status_code} {r.text[:160]}")
        for a in audit_rows(cl, r"risk\.|customer\.")[:5]: note("audit row", "info", a[:230])
    json.dump(LOG, open(OUT / "log_search_mobile.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "search":
    search_and_mobile_customers()

# ---------------------------------------------------------------- 2026-10-15 additions
def notifications_dashboard_queue():
    """Not exercised before: match notifications (bell, page, who receives, mark read, link), dashboard counts, alert queue filters/assign/panel."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    omar = login("omar@mlro-test.local", "Officer-password-1")[0]
    mlro2 = second_mlro = None
    st, loc, b, pg = onboard(cl, "N-001", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12")
    note("onboard sanctions-match customer", "info", str(b))
    onboard(cl, "N-002", "Hassan Rouhani Test", nationality="IR", birth_date="")
    for who, c in (("MLRO", cl), ("officer", omar)):
        r = c.get("/notifications/unread-count"); note(f"{who} unread count", "info", f"{r.status_code} {r.text[:60]}")
        r = c.get("/notifications"); t = text(r)
        i = t.find("Notifications", 300)
        note(f"{who} notifications page", "info", re.sub(r"\s+", " ", t[i:i+700]))
        links = re.findall(r'href="(/alerts[^"]*|/customers/\d+[^"]*)"', r.text)[:4]
        note(f"{who} notification links", "info", str(links))
    r = cl.get("/notifications"); nids = re.findall(r"/notifications/(\d+)/read", r.text)
    note("notification ids", "info", str(nids))
    if nids:
        st, loc, b, pg = act(cl, f"/notifications/{nids[0]}/read", follow="/notifications"); note("mark one read", "info", f"{st} {loc} {b}")
        note("unread after one read", "info", cl.get("/notifications/unread-count").text[:60])
    st, loc, b, pg = act(cl, "/notifications/read-all", follow="/notifications"); note("mark all read", "info", str(b))
    note("unread after all", "info", cl.get("/notifications/unread-count").text[:60])
    # other org cannot read ours
    other = second_org_client()
    if nids:
        o = other.post(f"/notifications/{nids[0]}/read", data={"csrf_token": csrf(other)}, follow_redirects=False); note("other org marks our notification read", "info", f"{o.status_code} {o.headers.get('location')}")
    # dashboard
    d = cl.get("/dashboard"); t = text(d); i = t.find("Open the queue")
    note("dashboard queue summary", "info", re.sub(r"\s+", " ", t[max(0, i-200):i+500]))
    # alert queue filters
    for q in ("status=open", "status=open&category=sanction", "status=open&category=pep", "status=open&category=proliferation", "status=open&category=bogus", "status=bogus", "status=all", "status=open&group_by=customer", "status=open&sort=age_desc", "status=open&sort=bogus"):
        r = cl.get(f"/alerts?{q}"); nrows = len(re.findall(r"/alerts/(\d+)/assign", r.text)); note(f"/alerts?{q}", "info", f"{r.status_code} assign-forms={nrows}")
    # assign
    aid = alert_ids(cl)[0]
    st, loc, b, pg = act(cl, f"/alerts/{aid}/assign", follow="/alerts", operator="Omar Officer"); note("assign to Omar Officer", "info", str(b))
    t = text(cl.get("/alerts")); note("alerts page shows assignee", "info", str("Omar Officer" in t))
    st, loc, b, pg = act(cl, f"/alerts/{aid}/assign", follow="/alerts", operator=""); note("clear assignment", "info", str(b))
    r = cl.get(f"/alerts/{aid}/panel"); note("alert panel (side panel)", "info", f"{r.status_code} {text(r)[:200]}")
    r = other.get(f"/alerts/{aid}/panel"); note("other org alert panel", "info", str(r.status_code))
    json.dump(LOG, open(OUT / "log_notifications_queue.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "notif":
    notifications_dashboard_queue()

# ---------------------------------------------------------------- 2026-10-16 additions
def scan_endpoints():
    """Not exercised before: passport / trade-licence scan endpoints (failure paths; the success path needs tesseract, absent in this sandbox)."""
    LOG.clear()
    import io, shutil
    from PIL import Image, ImageDraw
    cl = stage1()
    note("tesseract installed", "info", str(shutil.which("tesseract")))
    img = Image.new("RGB", (900, 300), "white"); d = ImageDraw.Draw(img)
    d.text((20, 200), "P<AREDOE<<JOHN<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<", fill="black")
    d.text((20, 230), "L898902C36ARE7408122M1204159ZE184226B<<<<<<<10", fill="black")
    buf = io.BytesIO(); img.save(buf, "PNG"); png = buf.getvalue()
    blank = io.BytesIO(); Image.new("RGB", (400, 200), "white").save(blank, "PNG"); blank = blank.getvalue()
    pdf = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF"
    cases = [("synthetic MRZ png", "passport.png", png, "image/png"), ("blank png", "blank.png", blank, "image/png"), ("pdf", "p.pdf", pdf, "application/pdf"),
             ("html", "p.html", b"<script>alert(1)</script>", "text/html"), ("text renamed .png", "x.png", b"not an image at all", "image/png"),
             ("empty file", "e.png", b"", "image/png"), ("25 MB png-ish", "big.png", png + b"0" * (25 * 1024 * 1024), "image/png")]
    for url in ("/customers/scan-passport", "/customers/scan-trade-licence"):
        for label, fn, data, ct in cases:
            try:
                fld = "passport_file" if "passport" in url else "licence_file"
                r = cl.post(url, files={fld: (fn, data, ct)}, data={"csrf_token": csrf(cl)}, headers={"X-CSRF-Token": csrf(cl)}, follow_redirects=False)
                note(f"{url.rsplit('/',1)[1]}: {label}", "info", f"{r.status_code} {r.headers.get('content-type','')[:20]} {r.text[:200]!r}")
            except Exception as exc:
                note(f"{url.rsplit('/',1)[1]}: {label}", "info", f"UNHANDLED {type(exc).__name__}: {str(exc)[:120]}")
    anon = TestClient(app, base_url="https://testserver")
    r = anon.post("/customers/scan-passport", files={"passport_file": ("p.png", png, "image/png")}, follow_redirects=False); note("scan-passport without a session", "info", f"{r.status_code} {r.headers.get('location')}")
    r = cl.post("/customers/scan-passport", files={"passport_file": ("p.png", png, "image/png")}, follow_redirects=False); note("scan-passport without CSRF token", "info", f"{r.status_code} {r.text[:100]!r}")
    json.dump(LOG, open(OUT / "log_scan.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "scan":
    scan_endpoints()

# ---------------------------------------------------------------- 2026-10-17 additions
def periodic_review():
    """Not exercised before: periodic review (overdue tag, dashboard KPI, what an MLRO can do about an overdue review). The clock is advanced by editing next_review in the local test DB."""
    LOG.clear()
    from amlkit.db import connect
    cl = stage1(); ids = stage2(cl)
    onboard(cl, "R-001", "Fatima Khan"); onboard(cl, "R-002", "Omar Test", sector="real_estate")
    db = connect(os.environ["AMLKIT_DB"])
    cols = [r["name"] for r in db.execute("PRAGMA table_info(risk_assessments)").fetchall()]
    note("risk_assessments columns with 'review'", "info", str([c for c in cols if "review" in c]))
    t = text(cl.get("/customers")); i = t.find("Review due"); note("customers list before", "info", re.sub(r"\s+", " ", t[i:i+260]))
    # advance the clock for customer 1
    db.execute("UPDATE risk_assessments SET next_review='2026-01-15' WHERE customer_id=1"); db.commit()
    t = text(cl.get("/customers")); i = t.find("Review due"); note("customers list with customer 1 overdue", "info", re.sub(r"\s+", " ", t[i:i+300]))
    d = text(cl.get("/dashboard")); j = d.find("periodic review"); note("dashboard KPI", "info", re.sub(r"\s+", " ", d[max(0, j-120):j+120]))
    r = cl.get("/customers.csv"); rows = list(__import__("csv").reader(__import__("io").StringIO(r.text))); note("customers.csv review_overdue column", "info", str([(x[0], x[-1]) for x in rows[:3]]))
    page = cl.get("/customers/1"); tp = text(page)
    k = tp.find("next review"); note("customer page review wording", "info", re.sub(r"\s+", " ", tp[max(0, k-120):k+160]) if k >= 0 else "no 'next review' text")
    acts = re.findall(r'action="(/customers/1/[^"]+)"', page.text); note("POST actions available on the case file", "info", str(sorted(set(acts))))
    review_like = [a for a in set(acts) if "review" in a or "reassess" in a or "risk" in a]; note("review/reassess-like actions", "info", str(review_like))
    # does re-assessing (rescreen / risk) clear the overdue flag?
    st, loc, b, pg = act(cl, "/admin/rescreen", follow="/admin"); note("rescreen all (failure banner known as G9)", "info", str(b))
    nr = db.execute("SELECT next_review FROM risk_assessments WHERE customer_id=1 ORDER BY id DESC LIMIT 1").fetchone()["next_review"]; note("customer 1 next_review after rescreen", "info", str(nr))
    m = TestClient(app, base_url="https://testserver")
    tok = m.post("/api/v1/auth/login", json={"email": "layla@mlro-test.local", "password": "A-strong-password-1"}).json()["token"]; H = {"Authorization": f"Bearer {tok}"}
    m.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(cl._secret).now()}, headers=H)
    r = m.post("/api/v1/customers/1/risk", headers=H); note("mobile re-assess risk", "info", f"{r.status_code} next_review={r.json().get('next_review') if r.status_code==200 else r.text[:80]}")
    nr = db.execute("SELECT next_review FROM risk_assessments WHERE customer_id=1 ORDER BY id DESC LIMIT 1").fetchone()["next_review"]; note("customer 1 next_review after re-assess", "info", str(nr))
    t = text(cl.get("/customers")); i = t.find("Review due"); note("customers list after re-assess", "info", re.sub(r"\s+", " ", t[i:i+300]))
    for a in audit_rows(cl, r"review|risk\.assess")[:4]: note("audit row", "info", a[:220])
    json.dump(LOG, open(OUT / "log_periodic_review.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "review":
    periodic_review()

# ---------------------------------------------------------------- 2026-10-18 additions
def mfa_flow():
    """Not exercised before: MFA lockout (5 misses), backup code use/reuse, remember-device cookie, protected pages while MFA-locked."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    mb = text(cl.get("/account")) if cl.get("/account").status_code == 200 else ""
    # backup codes were shown on enrolment page 04_mfa_backup.html
    codes = re.findall(r"\b([A-Z0-9]{4,5}-?[A-Z0-9]{4,5})\b", (OUT / "04_mfa_backup.html").read_text(errors="ignore")) if (OUT / "04_mfa_backup.html").exists() else []
    note("backup codes found on enrol page", "info", f"n={len(codes)} sample={codes[:2]}")
    secret = cl._secret
    # 1. MFA-locked session cannot see data
    c, st, loc = login("layla@mlro-test.local", "A-strong-password-1")
    note("password login (no code yet)", "info", f"{st} {loc}")
    for p in ("/customers", "/dashboard", "/customers.csv", "/reports", "/admin"):
        r = c.get(p, follow_redirects=False); note(f"locked session GET {p}", "info", f"{r.status_code} {r.headers.get('location')}")
    r = c.get("/api/v1/customers", follow_redirects=False); note("locked web session on mobile API path", "info", str(r.status_code))
    # 2. five wrong codes -> lockout; then correct code while locked
    msgs = []
    for i in range(6):
        st, loc, b, pg = act(c, "/mfa/verify", follow="/mfa/verify", code="000000"); msgs.append((st, b))
    note("6 wrong codes", "info", str(msgs))
    st, loc, b, pg = act(c, "/mfa/verify", follow="/mfa/verify", code=pyotp.TOTP(secret).now())
    note("correct code while locked", "info", f"{st} {loc} {b}")
    r = c.get("/customers", follow_redirects=False); note("customers after correct code during lockout", "info", f"{r.status_code} {r.headers.get('location')}")
    # lockout from a different session / device
    c2, st2, loc2 = login("layla@mlro-test.local", "A-strong-password-1", secret=secret)
    note("fresh login with valid TOTP while account locked out", "info", f"{st2} {loc2}")
    for a in audit_rows(cl, r"mfa")[:8]: note("audit", "info", a[:200])
    # mobile path under same lockout
    m = TestClient(app, base_url="https://testserver")
    tk = m.post("/api/v1/auth/login", json={"email": "layla@mlro-test.local", "password": "A-strong-password-1"})
    note("mobile login during lockout", "info", f"{tk.status_code} {str(tk.json())[:160]}")
    H = {"Authorization": f"Bearer {tk.json()['token']}"}
    r = m.get("/api/v1/customers", headers=H); note("mobile token before verify, GET customers", "info", f"{r.status_code} {r.text[:100]}")
    r = m.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(secret).now()}, headers=H); note("mobile verify with valid TOTP during web lockout", "info", f"{r.status_code} {r.text[:140]}")
    r = m.get("/api/v1/customers", headers=H); note("mobile customers after verify attempt", "info", f"{r.status_code}")
    # backup code + remember device on a different operator-free path: reset lockout in local DB, then use a backup code
    from amlkit.db import connect as _c
    d = _c(os.environ["AMLKIT_DB"]); cols = [x["name"] for x in d.execute("PRAGMA table_info(operators)").fetchall()]
    note("operators lockout columns", "info", str([x for x in cols if "mfa" in x or "lock" in x]))
    for t in ("mfa_failures", "operator_mfa"):
        try: note(f"table {t}", "info", str([dict(x) for x in d.execute(f"SELECT * FROM {t}").fetchall()])[:300])
        except Exception as e: note(f"table {t}", "info", "n/a")
    json.dump(LOG, open(OUT / "log_mfa_flow.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "mfa":
    mfa_flow()

def mfa_backup():
    LOG.clear()
    cl = stage1(); stage2(cl)
    html = (OUT / "04_mfa_backup.html").read_text(errors="ignore")
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)); i = t.lower().find("backup")
    note("enrol page backup wording", "info", t[i:i+300])
    codes = [x for x in re.findall(r"<span>([A-Za-z0-9-]{6,16})</span>", html)]
    note("codes", "info", f"n={len(codes)} len={[len(x) for x in codes]}")
    secret = cl._secret
    c, st, loc = login("layla@mlro-test.local", "A-strong-password-1")
    st, loc, b, pg = act(c, "/mfa/verify", follow="/", code=codes[0]); note("login with backup code", "info", f"{st} {loc} {b}")
    r = c.get("/customers", follow_redirects=False); note("customers after backup login", "info", str(r.status_code))
    c2, _, _ = login("layla@mlro-test.local", "A-strong-password-1")
    st, loc, b, pg = act(c2, "/mfa/verify", follow="/mfa/verify", code=codes[0]); note("reuse same backup code", "info", f"{st} {loc} {b}")
    # remember device
    c3, _, _ = login("layla@mlro-test.local", "A-strong-password-1")
    c3.get("/mfa/verify"); r = post(c3, "/mfa/verify", code=pyotp.TOTP(secret).now(), remember_device="1")
    note("verify + remember device", "info", f"{r.status_code} set-cookie trusted={'amlkit_trusted_device' in r.headers.get('set-cookie','')} flags={[x for x in ('HttpOnly','SameSite=strict','Secure') if x.lower() in r.headers.get('set-cookie','').lower()]}")
    r = c3.post("/logout", data={"csrf_token": c3.cookies.get("amlkit_csrf", "")}, follow_redirects=False); note("logout", "info", f"{r.status_code} {r.headers.get('location')}")
    c4 = TestClient(app, base_url="https://testserver"); c4.cookies.set("amlkit_trusted_device", c3.cookies.get("amlkit_trusted_device") or "")
    c4.get("/login"); r = post(c4, "/login", email="layla@mlro-test.local", password="A-strong-password-1")
    note("login with trusted-device cookie", "info", f"{r.status_code} {r.headers.get('location')}")
    for a in audit_rows(cl, r"mfa")[:6]: note("audit", "info", a[:180])
    json.dump(LOG, open(OUT / "log_mfa_backup.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "mfabackup":
    mfa_backup()

# ---------------------------------------------------------------- 2026-10-19 additions
def pwchange():
    """Not exercised before: self-service password change at /account/password and forget-devices; session/token/trusted-device revocation."""
    LOG.clear()
    cl = stage1(); stage2(cl); secret = cl._secret
    page = text(cl.get("/account/password")); note("form", "info", page[page.find("Password"):][:260])
    def ch(c, cur, new, conf=None):
        st, loc, b, pg = act(c, "/account/password", follow="/account/password", current_password=cur, new_password=new, confirm_password=new if conf is None else conf)
        return st, loc, b or banner(pg.text if pg else "") or (re.findall(r'class="[^"]*err[^"]*"[^>]*>([^<]+)', pg.text)[:1] if pg else [])
    note("wrong current", "info", str(ch(cl, "nope", "Another-strong-pw-9")))
    note("mismatch", "info", str(ch(cl, "A-strong-password-1", "Another-strong-pw-9", "different")))
    note("weak new", "info", str(ch(cl, "A-strong-password-1", "abc")))
    note("same as current", "info", str(ch(cl, "A-strong-password-1", "A-strong-password-1")))
    # other sessions: second web session, a mobile token, a trusted-device cookie
    c2, _, _ = login("layla@mlro-test.local", "A-strong-password-1"); c2.get("/mfa/verify")
    post(c2, "/mfa/verify", code=pyotp.TOTP(secret).now(), remember_device="1"); dev = c2.cookies.get("amlkit_trusted_device")
    m = TestClient(app, base_url="https://testserver"); tk = m.post("/api/v1/auth/login", json={"email": "layla@mlro-test.local", "password": "A-strong-password-1"}).json()["token"]
    H = {"Authorization": f"Bearer {tk}"}; m.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(secret).now()}, headers=H)
    note("cl (first session) status after creating other sessions", "info", str(cl.get("/customers", follow_redirects=False).status_code))
    note("before change: 2nd web session / mobile", "info", f"{c2.get('/customers', follow_redirects=False).status_code} / {m.get('/api/v1/customers', headers=H).status_code}")
    note("CHANGE password", "info", str(ch(cl, "A-strong-password-1", "Another-strong-pw-9")))
    note("current session still valid", "info", str(cl.get("/customers", follow_redirects=False).status_code))
    note("2nd web session after change", "info", str(c2.get("/customers", follow_redirects=False).status_code))
    note("mobile token after change", "info", str(m.get("/api/v1/customers", headers=H).status_code))
    c4 = TestClient(app, base_url="https://testserver"); c4.cookies.set("amlkit_trusted_device", dev or ""); c4.get("/login")
    r = post(c4, "/login", email="layla@mlro-test.local", password="Another-strong-pw-9")
    note("trusted-device cookie after pw change (loc / means MFA skipped)", "info", f"{r.status_code} {r.headers.get('location')}")
    c5, st, loc = login("layla@mlro-test.local", "A-strong-password-1"); note("old password login", "info", f"{st} {loc}")
    # forget devices
    c7, _, _ = login("layla@mlro-test.local", "Another-strong-pw-9"); c7.get("/mfa/verify"); post(c7, "/mfa/verify", code=pyotp.TOTP(secret).now(), remember_device="1"); dev2 = c7.cookies.get("amlkit_trusted_device")
    st, loc, b, pg = act(c7, "/account/forget-devices", follow="/account/password"); note("forget devices", "info", f"{st} {loc} {b}")
    c8 = TestClient(app, base_url="https://testserver"); c8.cookies.set("amlkit_trusted_device", dev2 or ""); c8.get("/login")
    r = post(c8, "/login", email="layla@mlro-test.local", password="Another-strong-pw-9"); note("trusted cookie after forget (expect /mfa/verify)", "info", f"{r.status_code} {r.headers.get('location')}")
    for a in audit_rows(cl, r"password|device")[:6]: note("audit", "info", a[:180])
    json.dump(LOG, open(OUT / "log_pwchange.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "pw":
    pwchange()

def which_kills():
    LOG.clear()
    cl = stage1(); stage2(cl); secret = cl._secret
    s = lambda: cl.get("/customers", follow_redirects=False).status_code
    note("start", "info", str(s()))
    c3, _, _ = login("layla@mlro-test.local", "A-strong-password-1"); note("after 2nd password login (MFA-locked)", "info", str(s()))
    c3.get("/mfa/verify"); post(c3, "/mfa/verify", code=pyotp.TOTP(secret).now(), remember_device="1"); note("after 2nd session MFA verify+remember", "info", str(s()))
    m = TestClient(app, base_url="https://testserver"); tk = m.post("/api/v1/auth/login", json={"email": "layla@mlro-test.local", "password": "A-strong-password-1"}); note("after mobile login", "info", str(s()))
    H = {"Authorization": f"Bearer {tk.json()['token']}"}; m.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(secret).now()}, headers=H); note("after mobile mfa verify", "info", f"{s()} mobile={m.get('/api/v1/customers', headers=H).status_code}")
    c9, _, _ = login("layla@mlro-test.local", "A-strong-password-1", secret=secret); note("after 3rd web full login", "info", f"{s()} third={c9.get('/customers', follow_redirects=False).status_code}")
    json.dump(LOG, open(OUT / "log_which_kills.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "kills":
    which_kills()

# ---------------------------------------------------------------- 2026-10-20 additions
def audit_paging():
    """Not exercised before: audit trail pagination (50/page), bad page params, role access, about/privacy pages."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    for i in range(1, 31): onboard(cl, f"P-{i:03d}", f"Paging Customer {i}")
    d = connect(os.environ["AMLKIT_DB"]); n = d.execute("SELECT COUNT(*) c FROM audit_log").fetchone()["c"] if d.execute("SELECT name FROM sqlite_master WHERE name='audit_log'").fetchone() else None
    note("audit rows in DB", "info", str(n))
    for p in ("", "?page=1", "?page=2", "?page=3", "?page=0", "?page=-1", "?page=abc", "?page=99999999999999999999"):
        try:
            r = cl.get("/audit" + p, follow_redirects=False)
        except Exception as e:
            note(f"GET /audit{p}", "info", f"SERVER EXCEPTION (would be HTTP 500): {type(e).__name__}: {str(e)[:80]}"); continue
        t = text(r) if r.status_code == 200 else ""
        rows = len(re.findall(r"<tr", r.text)) - 1 if r.status_code == 200 else None
        nav = re.findall(r'href="(/audit\?page=\d+)"', r.text) if r.status_code == 200 else []
        note(f"GET /audit{p}", "info", f"{r.status_code} rows~{rows} nav={sorted(set(nav))} loc={r.headers.get('location')}")
    first = text(cl.get("/audit?page=1")); second = text(cl.get("/audit?page=2"))
    ts = lambda h: re.findall(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", h)
    a, b = ts(first), ts(second); note("page1 newest/oldest vs page2 newest", "info", f"{a[:1]} {a[-1:]} | {b[:1]}")
    r = cl.get("/audit/export"); lines = r.text.count("\n"); note("audit export rows (lines)", "info", f"{r.status_code} lines={lines}")
    # officer access
    om, st, loc = login("omar@mlro-test.local", "Officer-password-1"); note("officer login", "info", f"{st} {loc}")
    for p in ("/audit", "/audit/export", "/about", "/privacy", "/policies"):
        r = om.get(p, follow_redirects=False); note(f"officer GET {p}", "info", f"{r.status_code} {r.headers.get('location')}")
    anon = TestClient(app, base_url="https://testserver")
    for p in ("/about", "/privacy", "/audit"):
        r = anon.get(p, follow_redirects=False); note(f"anon GET {p}", "info", f"{r.status_code} {r.headers.get('location')}")
    t = text(cl.get("/privacy")); note("privacy excerpt", "info", re.sub(r"\s+", " ", t[t.find("Privacy", 300):][:500]))
    t = text(cl.get("/about")); note("about excerpt", "info", re.sub(r"\s+", " ", t[t.find("About", 300):][:400]))
    json.dump(LOG, open(OUT / "log_audit_paging.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "auditpage":
    audit_paging()

# ---------------------------------------------------------------- 2026-10-21 additions
def login_hardening():
    """Not exercised before: login errors/enumeration, per-account rate limit (3/min), whether an outsider can block the MLRO's own login."""
    LOG.clear()
    cl = stage1(); stage2(cl); secret = cl._secret
    def attempt(email, pw, c=None):
        c = c or TestClient(app, base_url="https://testserver"); c.get("/login")
        r = post(c, "/login", email=email, password=pw)
        return c, r.status_code, r.headers.get("location"), banner(r.text) or re.findall(r'class="[^"]*err[^"]*"[^>]*>\s*([^<]+)', r.text)[:1]
    note("unknown email", "info", str(attempt("nobody@x.test", "Wrong-password-1")[1:]))
    note("known email, wrong password", "info", str(attempt("omar@mlro-test.local", "Wrong-password-1")[1:]))
    note("empty password", "info", str(attempt("omar@mlro-test.local", "")[1:]))
    note("email case/whitespace", "info", str(attempt("  OMAR@mlro-test.local ", "Officer-password-1")[1:]))
    # outsider hammers the MLRO's account from fresh clients (different 'IP' is not simulable; same IP here)
    res = []
    for i in range(5):
        res.append(attempt("layla@mlro-test.local", f"Wrong-password-{i}")[1:3])
    note("5 wrong passwords on MLRO account in a row", "info", str(res))
    c, st, loc, b = attempt("layla@mlro-test.local", "A-strong-password-1")
    note("MLRO correct password right after the wrong ones", "info", f"{st} {loc} {b}")
    for a in audit_rows(cl, r"login|auth")[:6]: note("audit", "info", a[:160])
    json.dump(LOG, open(OUT / "log_login_hardening.json", "w"), indent=1)

if __name__ == "__main__" and os.environ.get("ONLY") == "loginhard":
    login_hardening()

def login_lock():
    LOG.clear()
    cl = stage1(); stage2(cl)
    out = []
    for i in range(14):
        c = TestClient(app, base_url="https://testserver"); c.get("/login")
        r = post(c, "/login", email="omar@mlro-test.local", password=f"Wrong-password-{i}")
        out.append((i + 1, r.status_code, (banner(r.text) or re.findall(r'class="[^"]*err[^"]*"[^>]*>\s*([^<]+)', r.text)[:1] or [""])[0][:90]))
    note("14 wrong passwords on the officer account", "info", str(out))
    c = TestClient(app, base_url="https://testserver"); c.get("/login")
    r = post(c, "/login", email="omar@mlro-test.local", password="Officer-password-1"); note("correct password after wrongs", "info", f"{r.status_code} {r.headers.get('location')} {banner(r.text)[:1]}")
    json.dump(LOG, open(OUT / "log_login_lock.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "loginlock":
    login_lock()

# ---------------------------------------------------------------- 2026-10-22 additions
def seo_heads():
    """#427 changed <head> on every page (canonical, og/twitter, robots). Check public vs signed-in pages from an MLRO's view."""
    LOG.clear()
    cl = stage1(); stage2(cl); onboard(cl, "S-001", "Fatima Khan")
    def head(c, path):
        r = c.get(path, follow_redirects=False)
        if r.status_code != 200: return f"{r.status_code} {r.headers.get('location')}"
        h = r.text[:r.text.find("</head>")]
        g = lambda p: (re.findall(p, h) or [""])[0]
        q = '"'
        t = g(r"<title>(.*?)</title>"); cn = g(r"rel=.canonical. href=.([^" + q + r"]+)"); rb = g(r"name=.robots. content=.([^" + q + r"]+)")
        ot = g(r"property=.og:title. content=.([^" + q + r"]*)")[:60]; ou = g(r"property=.og:url. content=.([^" + q + r"]+)")
        return "title=%r canonical=%s robots=%r og:title=%r og:url=%s xrobots=%s" % (t, cn, rb, ot, ou, r.headers.get("x-robots-tag"))
    anon = TestClient(app, base_url="https://testserver")
    for p in ("/login", "/register-organization", "/about", "/privacy", "/apply", "/blog", "/blog?topic=sanctions", "/blog?q=aml", "/robots.txt", "/sitemap.xml"):
        if p.endswith((".txt", ".xml")):
            r = anon.get(p); note(f"anon {p}", "info", f"{r.status_code} {r.text[:400]!r}")
        else:
            note(f"anon {p}", "info", head(anon, p))
    for p in ("/", "/dashboard", "/customers", "/customers/1", "/audit", "/reports", "/account/password", "/customers?q=Fatima"):
        note(f"signed-in {p}", "info", head(cl, p))
    json.dump(LOG, open(OUT / "log_seo_heads.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "seo":
    seo_heads()

# ---------------------------------------------------------------- 2026-10-23 additions
def aux_screens():
    """Not exercised before: /customers/{id}/kg-screen and /gdelt-bq JSON endpoints (external-lookup helpers): auth, cross-tenant, failure behaviour offline, UI exposure."""
    LOG.clear()
    cl = stage1(); stage2(cl); onboard(cl, "K-001", "Fatima Khan")
    other = second_org_client(); onboard(other, "X-001", "Other Org Person")
    page = cl.get("/customers/1").text
    note("case file links to kg-screen / gdelt-bq?", "info", str({k: (k in page) for k in ("kg-screen", "gdelt-bq")}))
    anon = TestClient(app, base_url="https://testserver")
    for p in ("kg-screen", "gdelt-bq"):
        r = anon.get(f"/customers/1/{p}", follow_redirects=False); note(f"anon /{p}", "info", f"{r.status_code} {r.headers.get('location')} {r.text[:80]!r}")
        try:
            r = cl.get(f"/customers/1/{p}", follow_redirects=False); note(f"MLRO /{p} (offline sandbox)", "info", f"{r.status_code} {r.text[:300]!r}")
        except Exception as e:
            note(f"MLRO /{p} (offline sandbox)", "info", f"EXCEPTION {type(e).__name__}: {str(e)[:160]}")
        r = cl.get(f"/customers/999/{p}", follow_redirects=False); note(f"MLRO /{p} missing customer", "info", f"{r.status_code} {r.text[:80]!r}")
        # other org's customer id 2 (X-001 is customer 2 globally)
        r = cl.get(f"/customers/2/{p}", follow_redirects=False); note(f"MLRO /{p} other org's customer", "info", f"{r.status_code} {r.text[:80]!r}")
    for a in audit_rows(cl, r"kg|gdelt|screen")[:5]: note("audit", "info", a[:170])
    json.dump(LOG, open(OUT / "log_aux_screens.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "aux":
    aux_screens()

# ---------------------------------------------------------------- 2026-10-24 additions
def gzip_check():
    """#428-#431: selective gzip, legal name FZE, share card. Check compression only reaches public/anonymous content and exports still arrive intact."""
    LOG.clear()
    cl = stage1(); stage2(cl); onboard(cl, "Z-001", "Fatima Khan")
    AE = {"Accept-Encoding": "gzip"}
    def ce(c, path, hdr=AE):
        r = c.get(path, headers=hdr, follow_redirects=False)
        return f"{r.status_code} ce={r.headers.get('content-encoding')} ct={r.headers.get('content-type')} len={len(r.content)} vary={r.headers.get('vary')}"
    anon = TestClient(app, base_url="https://testserver")
    for p in ("/about", "/blog", "/privacy", "/login", "/register-organization", "/robots.txt", "/sitemap.xml", "/static/img/og-card.png"):
        note(f"anon {p}", "info", ce(anon, p))
    r = anon.get("/about", headers=AE); note("anon /about decodes and has csrf token in body?", "info", f"csrf_in_body={'csrf' in r.text.lower()} FZE={'FZE' in r.text} LLC={'LLC' in r.text}")
    r = anon.get("/blog?q=%3Cscript%3E", headers=AE); note("anon /blog?q= reflects input?", "info", f"{r.status_code} reflected={'<script>' in r.text} ce={r.headers.get('content-encoding')}")
    for p in ("/about", "/blog", "/dashboard", "/customers", "/customers/1", "/customers.csv", "/audit", "/audit/export", "/customers/1/evidence", "/customers/1/evidence.pdf", "/alerts.csv"):
        note(f"MLRO(signed-in) {p}", "info", ce(cl, p))
    # download integrity when the client asks for gzip
    r = cl.get("/customers.csv", headers=AE); note("CSV with Accept-Encoding gzip parses", "info", f"rows={len(r.text.splitlines())}")
    r = cl.get("/customers/1/evidence.pdf", headers=AE); note("evidence pdf magic", "info", repr(r.content[:5]))
    # session cookie edge: a stale/invalid session cookie on a public page
    stale = TestClient(app, base_url="https://testserver"); stale.cookies.set("amlkit_session", "bogus")
    note("public /about with bogus session cookie", "info", ce(stale, "/about"))
    # goAML export under gzip
    for t in (cl.get("/reports").text,):
        note("reports page ce", "info", ce(cl, "/reports"))
    json.dump(LOG, open(OUT / "log_gzip_check.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "gz":
    gzip_check()

# ---------------------------------------------------------------- 2026-10-31 additions
def freeze_edges():
    """Not exercised before: repeat/out-of-order actions on a freeze obligation (second CNMR, valid resolve, resolve twice, act after resolve), officer and cross-org attempts."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    st, loc, b, pg = onboard(cl, "F-001", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12")
    aid = alert_ids(cl)[-1]
    act(cl, f"/alerts/{aid}/disposition", follow="/alerts", status="true_positive", reason_code="confirmed_match", narrative="Name, DOB and nationality match the UAE Local Terrorist List entry.")
    fo = cl.get("/freeze-obligations"); fid = sorted(set(int(x) for x in re.findall(r"/freeze-obligations/(\d+)", fo.text)))[0]
    d = cl.get(f"/freeze-obligations/{fid}"); opts = re.findall(r'<option value="([^"]+)"', d.text); note("resolve options", "info", str(opts))
    S = f"/freeze-obligations/{fid}"
    def tail(): t = text(cl.get(S)); return re.sub(r"\s+", " ", t[t.find("Log out", 300):][:420])
    # resolve BEFORE the freeze is executed
    reasons = ["authority_clearance", "delisted", "false_positive"]
    note("resolve before executing the freeze (no reason)", "info", str(act(cl, S + "/resolve", follow=S, resolution_reason="", authority_ref="", notes="")[2]))
    note("FZ1 retest: resolve confirmed-match obligation as false_positive, no notes", "info", str(act(cl, S + "/resolve", follow=S, resolution_reason="false_positive", authority_ref="", notes="")[2]))
    note("FZ1 retest: same with a 30-char note", "info", str(act(cl, S + "/resolve", follow=S, resolution_reason="false_positive", authority_ref="", notes="This was entered by mistake, honest.")[2]) + " | " + tail())
    st, loc, b, pg = act(cl, S + "/execute", follow=S, asset_type_1="bank_account", asset_identifier_1="AE070331234567890123456", asset_amount_1="25000", notes="frozen")
    note("execute", "info", str(b))
    st, loc, b, pg = act(cl, S + "/execute", follow=S, asset_type_1="bank_account", asset_identifier_1="AE460090000000123456789", asset_amount_1="1", notes="again")
    note("execute a second time", "info", f"{b}")
    st, loc, b, pg = act(cl, S + "/file-ffr", follow=S, reporter_email="layla@mlro-test.local"); note("file CNMR #1", "info", f"{st} {loc} {b}")
    st, loc2, b, pg = act(cl, S + "/file-ffr", follow=S, reporter_email="layla@mlro-test.local"); note("file CNMR #2 (same obligation)", "info", f"{st} {loc2} {b}")
    rids = sorted(set(re.findall(r"/reports/(\d+)", cl.get("/reports").text))); note("report ids after two CNMR filings", "info", str(rids))
    # officer attempts
    om = login("omar@mlro-test.local", "Officer-password-1")[0]
    for name, path, data in (("execute", "/execute", dict(asset_type_1="bank_account", asset_identifier_1="X", asset_amount_1="1")), ("file CNMR", "/file-ffr", {}), ("resolve", "/resolve", dict(resolution_reason=(reasons or ["x"])[0]))):
        st, loc3, b, pg = act(om, S + path, follow=S, **data); note(f"officer {name}", "info", f"{st} {b}")
    # valid resolve(s)
    for rr in reasons[1:3]:
        st, loc4, b, pg = act(cl, S + "/resolve", follow=S, resolution_reason=rr, authority_ref="EOCN-REF-001", notes="Released by order."); note(f"resolve reason={rr}", "info", f"{st} {b}")
    note("detail after resolve", "info", tail())
    st, loc5, b, pg = act(cl, S + "/execute", follow=S, asset_type_1="bank_account", asset_identifier_1="AE000", asset_amount_1="1"); note("execute AFTER resolve", "info", str(b))
    st, loc6, b, pg = act(cl, S + "/file-ffr", follow=S, reporter_email="x@y.ae"); note("file CNMR AFTER resolve", "info", f"{st} {loc6} {b}")
    other = second_org_client(); 
    st, loc7, b, pg = act(other, S + "/resolve", follow="/", resolution_reason=(reasons or ["x"])[0]); note("other org resolves this obligation", "info", f"{st} {b}")
    r = other.get(S, follow_redirects=False); note("other org GET obligation", "info", f"{r.status_code}")
    for a in audit_rows(cl, r"freeze")[:8]: note("audit", "info", a[:170])
    json.dump(LOG, open(OUT / "log_freeze_edges.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "freezeedge":
    freeze_edges()

# ---------------------------------------------------------------- 2026-11-01 additions
def retest():
    """Re-test of earlier findings against the WP-1..WP-12 fix wave (#432-#442) plus new controls (periodic-review action, MLRO unlock)."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl); secret = cl._secret
    d = connect(os.environ["AMLKIT_DB"])
    # --- periodic review action (#438)
    onboard(cl, "R-001", "Fatima Khan"); onboard(cl, "R-002", "Omar Test", sector="real_estate")
    d.execute("UPDATE risk_assessments SET next_review='2026-01-15' WHERE customer_id=1"); d.commit()
    def pr(outcome, n): r = post(cl, "/customers/1/periodic-review", outcome=outcome, note=n); return r.status_code, r.headers.get("location"), (banner(cl.get(r.headers["location"]).text) if r.status_code in (302, 303) else r.text[:120])
    note("periodic review: short note", "info", str(pr("no_change", "ok")))
    note("periodic review: bad outcome", "info", str(pr("bogus", "Reviewed documents and screening; nothing changed.")))
    note("periodic review: valid", "info", str(pr("no_change", "Reviewed documents and screening; nothing changed.")))
    nr = d.execute("SELECT next_review FROM risk_assessments WHERE customer_id=1 ORDER BY id DESC LIMIT 1").fetchone(); note("next_review after review", "info", str(nr["next_review"] if nr else None))
    t = text(cl.get("/customers/1")); i = t.find("Periodic"); note("case file review history", "info", re.sub(r"\s+", " ", t[i:i+400]))
    for a in audit_rows(cl, r"review")[:3]: note("audit", "info", a[:170])
    om = login("omar@mlro-test.local", "Officer-password-1")[0]
    r = om.post("/customers/1/periodic-review", data={"outcome": "no_change", "note": "Officer review of the file, all fine.", "csrf_token": csrf(om)}, follow_redirects=False); note("officer completes a review", "info", f"{r.status_code} {r.headers.get('location')}")
    # --- MLRO unlock route (#435): lock the officer, MLRO unlocks
    for i in range(9):
        c = TestClient(app, base_url="https://testserver"); c.get("/login"); post(c, "/login", email="omar@mlro-test.local", password=f"Wrong-pass-{i}")
    c = TestClient(app, base_url="https://testserver"); c.get("/login"); r = post(c, "/login", email="omar@mlro-test.local", password="Officer-password-1")
    note("officer correct password after 9 failures", "info", f"{r.status_code} {r.headers.get('location')} {banner(c.get('/login').text)}")
    adm = cl.get("/admin"); note("admin shows unlock control", "info", str("/unlock" in adm.text))
    st, loc, b, pg = act(cl, f"/admin/operators/{ids[1]}/unlock", follow="/admin"); note("MLRO unlocks officer", "info", f"{st} {b}")
    c = TestClient(app, base_url="https://testserver"); c.get("/login"); r = post(c, "/login", email="omar@mlro-test.local", password="Officer-password-1"); note("officer logs in after unlock", "info", f"{r.status_code} {r.headers.get('location')}")
    r = om.post(f"/admin/operators/{ids[0]}/unlock", data={"csrf_token": csrf(om)}, follow_redirects=False); note("officer tries to unlock MLRO", "info", f"{r.status_code} {r.text[:80]!r}")
    # --- weak passwords at entry points (OP1/OP2)
    st, loc, b, pg = act(cl, "/admin/operators", follow="/admin", name="Weak Op", email="weak@mlro-test.local", password="abc", role="officer"); note("admin creates operator with weak password", "info", f"{st} {b}")
    st, loc, b, pg = act(cl, "/admin/operators", follow="/admin", name="Weak Op", email="weak@mlro-test.local", password="alllowercase12", role="officer"); note("admin creates operator, no uppercase", "info", f"{st} {b}")
    # --- OFAC match must not create a freeze obligation, UN must (#433)
    onboard(cl, "O-001", "Viktor Petrovich Sokolov", birth_date="1971-06-30", nationality="RU"); onboard(cl, "U-001", "Mohammed Ali Hassan Al-Rashid", birth_date="1968-01-01", nationality="IR")
    for aid in alert_ids(cl):
        act(cl, f"/alerts/{aid}/disposition", follow="/alerts", status="true_positive", reason_code="confirmed_match", narrative="Name and date of birth match the listed person; confirmed.")
    fo = cl.get("/freeze-obligations"); fr = sorted(set(re.findall(r"/freeze-obligations/(\d+)", fo.text))); tf = text(fo)
    note("freeze obligations after confirming OFAC + UN hits", "info", re.sub(r"\s+", " ", tf[tf.find("Pending:"):][:100]) + " rows=" + str(fr))
    # --- re-screen: decided alerts not re-raised (G10), banner (G9)
    before = len(alert_ids(cl)); st, loc, b, pg = act(cl, "/admin/rescreen", follow="/admin"); note("rescreen", "info", f"{b} alerts before={before} after={len(alert_ids(cl))}")
    # --- blank customer name (C1), bad sector (#436)
    st, loc, b, pg = onboard(cl, "B-001", "   "); note("onboard blank name", "info", f"{st} {loc} {b}")
    # --- noindex on private pages + security headers (#442)
    r = cl.get("/customers/1"); rb = re.findall(r'name=.robots. content=.([^"]+)', r.text); h = r.headers
    note("private page robots/headers", "info", "robots=%s xrobots=%s csp=%s xfo=%s hsts=%s nosniff=%s referrer=%s" % (rb, h.get("x-robots-tag"), bool(h.get("content-security-policy")), h.get("x-frame-options"), bool(h.get("strict-transport-security")), h.get("x-content-type-options"), h.get("referrer-policy")))
    # --- removed helpers (#440)
    for p in ("kg-screen", "gdelt-bq"): note(f"/customers/1/{p}", "info", str(cl.get(f"/customers/1/{p}", follow_redirects=False).status_code))
    # --- session UX (#442): third login, eviction message; password change signs out
    s1 = login("layla@mlro-test.local", "A-strong-password-1", secret=secret)[0]; s2 = login("layla@mlro-test.local", "A-strong-password-1", secret=secret)[0]; s3 = login("layla@mlro-test.local", "A-strong-password-1", secret=secret)[0]
    r = cl.get("/customers", follow_redirects=False); note("oldest session after 4 logins", "info", f"{r.status_code} {r.headers.get('location')}")
    if r.status_code == 303: note("evicted page message", "info", str(banner(cl.get(r.headers['location']).text) or text(cl.get(r.headers['location']))[:200]))
    st, loc, b, pg = act(s3, "/account/password", follow="/account/password", current_password="A-strong-password-1", new_password="A-strong-password-1", confirm_password="A-strong-password-1"); note("password change to same password", "info", f"{st} {b}")
    st, loc, b, pg = act(s3, "/account/password", follow="/", current_password="A-strong-password-1", new_password="Another-strong-pw-9", confirm_password="Another-strong-pw-9"); note("password change banner", "info", f"{st} {loc} {b}")
    note("session used for change still valid?", "info", str(s3.get("/customers", follow_redirects=False).status_code))
    json.dump(LOG, open(OUT / "log_retest.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "retest":
    retest()

def dbg_alerts():
    cl = stage1(); stage2(cl)
    for nm in ("Viktor Petrovich Sokolov", "Viktor Sokolov", "Mohammed Ali Hassan Al-Rashid", "Muhammad Ali Hasan al-Rashid", "Ahmed Abd Al-Jaleel Al-Hasnawi", "Hassan Rouhani Test"):
        r = post(cl, "/screen", name=nm); t = text(r); i = t.find("match(es) for"); print(nm, "->", t[max(0,i-20):i+60] if i>=0 else t[t.find("Log out",200):][:160])
    d = connect(os.environ["AMLKIT_DB"])
    print([dict(r) for r in d.execute("SELECT d.key, d.is_mandatory, d.last_refresh, d.entity_count FROM datasets d").fetchall()])
if __name__ == "__main__" and os.environ.get("ONLY") == "dbg":
    dbg_alerts()

def rescreen_dupes():
    """G10 retest: does a re-screen re-raise alerts that were already decided (true positive / false positive)?"""
    LOG.clear()
    cl = stage1(); stage2(cl)
    onboard(cl, "O-001", "Viktor Petrovich Sokolov", birth_date="1971-06-30", nationality="RU")
    onboard(cl, "E-001", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12", nationality="AE")
    d = connect(os.environ["AMLKIT_DB"])
    cnt = lambda: [(r["id"], r["status"]) for r in d.execute("SELECT id, status FROM alerts ORDER BY id").fetchall()]
    note("alerts after onboarding", "info", str(cnt()))
    a = alert_ids(cl); note("open alert ids", "info", str(a))
    # false-positive the OFAC one, confirm the UAE one
    for aid in a:
        st, loc, b, pg = act(cl, f"/alerts/{aid}/disposition", follow="/alerts", status="false_positive", reason_code="different_dob", narrative="Different date of birth and nationality; documents verified on file with the customer.")
        note(f"disposition alert {aid} false_positive", "info", f"{b}")
    note("alerts after dispositions", "info", str(cnt()))
    for i in range(2):
        st, loc, b, pg = act(cl, "/admin/rescreen", follow="/admin"); note(f"rescreen #{i+1}", "info", f"{b} alerts={cnt()}")
    # now a confirmed true positive on a second customer, plus the four-eyes second confirmation by the other MLRO
    onboard(cl, "U-001", "Mohammed Ali Hassan Al-Rashid", birth_date="1968-01-01", nationality="IR")
    a2 = [x for x in alert_ids(cl)]; note("open alerts now", "info", str(a2))
    for aid in a2:
        st, loc, b, pg = act(cl, f"/alerts/{aid}/disposition", follow="/alerts", status="true_positive", reason_code="confirmed_match", narrative="Name, date of birth and nationality all match the listed person.")
        note(f"disposition alert {aid} true_positive", "info", f"{b}")
    note("alerts after true-positive disposition", "info", str(cnt()))
    for i in range(2):
        st, loc, b, pg = act(cl, "/admin/rescreen", follow="/admin"); note(f"rescreen after true positive #{i+1}", "info", f"{b} alerts={cnt()}")
    json.dump(LOG, open(OUT / "log_rescreen_dupes.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "dupes":
    rescreen_dupes()

def pw_retest():
    LOG.clear()
    cl = stage1(); stage2(cl)
    st, loc, b, pg = act(cl, "/account/password", follow="/account/password", current_password="A-strong-password-1", new_password="A-strong-password-1", confirm_password="A-strong-password-1"); note("change to same password", "info", f"{st} {b}")
    st, loc, b, pg = act(cl, "/account/password", follow="/", current_password="A-strong-password-1", new_password="Another-strong-pw-9", confirm_password="Another-strong-pw-9"); note("change password", "info", f"{st} {loc} {b}")
    r = cl.get("/customers", follow_redirects=False); note("session used for change afterwards", "info", f"{r.status_code} {r.headers.get('location')}")
    cl2 = TestClient(app, base_url="https://testserver"); cl2.get("/login"); r = post(cl2, "/login", email="layla@mlro-test.local", password="Another-strong-pw-9"); note("login with new password", "info", f"{r.status_code} {r.headers.get('location')}")
    # eviction message: 3 more password logins (MFA-locked sessions still count)
    cs = []
    for i in range(3):
        c = TestClient(app, base_url="https://testserver"); c.get("/login"); post(c, "/login", email="layla@mlro-test.local", password="Another-strong-pw-9"); cs.append(c)
    r = cl2.get("/mfa/verify", follow_redirects=False); note("oldest of 4 sessions hits /mfa/verify", "info", f"{r.status_code} {r.headers.get('location')}")
    if r.status_code in (302, 303):
        pgx = cl2.get(r.headers["location"]); note("message on landing page", "info", str(banner(pgx.text)) + " | " + re.sub(r"\s+", " ", text(pgx))[200:420])
    json.dump(LOG, open(OUT / "log_pw_retest.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "pwre":
    pw_retest()

# ---------------------------------------------------------------- 2026-11-02 additions
def wave2():
    """Re-test of the second fix wave (#443-#451): self-unlock, eviction notice, review errors, draft-CNMR resolution, TP standing record, UBO validation, ops page, changelog, onboarding checklist."""
    LOG.clear()
    from unittest import mock
    from amlkit import mail
    cl = stage1(); ids = stage2(cl); secret = cl._secret
    d = connect(os.environ["AMLKIT_DB"])
    # --- first-run checklist / changelog / ops page
    for p in ("/", "/dashboard", "/changelog", "/admin/ops"):
        r = cl.get(p, follow_redirects=False); t = text(r)
        i = t.find("Log out", 200)
        note(f"MLRO GET {p}", "info", f"{r.status_code} {re.sub(chr(10), ' ', t[i:i+380]) if r.status_code == 200 else r.headers.get('location')}")
    om = login("omar@mlro-test.local", "Officer-password-1")[0]
    for p in ("/changelog", "/admin/ops"):
        r = om.get(p, follow_redirects=False); note(f"officer GET {p}", "info", f"{r.status_code} {r.headers.get('location')}")
    r = TestClient(app, base_url="https://testserver").get("/admin/ops", follow_redirects=False); note("anon GET /admin/ops", "info", f"{r.status_code} {r.headers.get('location')}")
    r = TestClient(app, base_url="https://testserver").get("/changelog", follow_redirects=False); note("anon GET /changelog", "info", f"{r.status_code}")
    st, loc, b, pg = act(cl, "/dashboard/onboarding/dismiss", follow="/dashboard"); note("dismiss onboarding checklist", "info", f"{st} {loc} {b}")
    # --- self-unlock (L-101)
    captured = []
    real = mail.send_unlock_email
    def cap(email, name, raw): captured.append((email, raw)); return real(email, name, raw)
    with mock.patch.object(mail, "send_unlock_email", cap):
        for i in range(9):
            c = TestClient(app, base_url="https://testserver"); c.get("/login"); post(c, "/login", email="omar@mlro-test.local", password=f"Wrong-pass-{i}")
        c = TestClient(app, base_url="https://testserver"); c.get("/login"); post(c, "/login", email="omar@mlro-test.local", password="Wrong-pass-again")
    note("unlock emails sent after 9 failures + 1 more attempt", "info", f"count={len(captured)} to={[e for e, _ in captured]}")
    c = TestClient(app, base_url="https://testserver"); c.get("/login"); r = post(c, "/login", email="omar@mlro-test.local", password="Officer-password-1"); note("locked: correct password", "info", f"{r.status_code} {r.headers.get('location')}")
    if captured:
        tok = captured[-1][1]; anon = TestClient(app, base_url="https://testserver")
        r = anon.get(f"/unlock/{tok}", follow_redirects=False); note("open unlock link", "info", f"{r.status_code} {r.headers.get('location')}")
        r = anon.get(f"/unlock/{tok}", follow_redirects=False); note("open the same link again", "info", f"{r.status_code} {text(r)[text(r).find('Unlock'):][:160] if r.status_code == 200 else r.headers.get('location')}")
        r = anon.get("/unlock/not-a-real-token", follow_redirects=False); note("bogus token", "info", f"{r.status_code}")
        c = TestClient(app, base_url="https://testserver"); c.get("/login"); r = post(c, "/login", email="omar@mlro-test.local", password="Officer-password-1"); note("login after self-unlock", "info", f"{r.status_code} {r.headers.get('location')}")
    for a in audit_rows(cl, r"unlock")[:5]: note("audit", "info", a[:170])
    # MLRO MFA lock not cleared by email link: lock MLRO MFA, lock password, use link
    # --- review error banners (PR4)
    onboard(cl, "R-001", "Fatima Khan")
    r = post(cl, "/customers/1/periodic-review", outcome="no_change", note="ok"); note("review with short note", "info", f"{r.status_code} {r.headers.get('location')} {banner(cl.get(r.headers['location']).text) if r.status_code in (302, 303) else r.text[:100]}")
    # --- eviction notice (SS1)
    cs = []
    for i in range(3):
        c = TestClient(app, base_url="https://testserver"); c.get("/login"); post(c, "/login", email="layla@mlro-test.local", password="A-strong-password-1"); cs.append(c)
    r = cl.get("/customers", follow_redirects=False); note("oldest session after 3 more logins", "info", f"{r.status_code} {r.headers.get('location')}")
    if r.status_code in (302, 303):
        pgx = cl.get(r.headers["location"]); note("eviction message", "info", str(banner(pgx.text)) + " | " + ("signed in elsewhere" if "elsewhere" in pgx.text.lower() or "signed out" in pgx.text.lower() else "no notice"))
    json.dump(LOG, open(OUT / "log_wave2.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "wave2":
    wave2()

def wave2b():
    """G10 standing record, FZ4 draft-CNMR resolution, UBO validation / look-through, eviction notice text."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    cnt = lambda: [(r["id"], r["status"]) for r in d.execute("SELECT id, status FROM alerts ORDER BY id").fetchall()]
    # G10: confirmed true positive, then re-screen twice
    st, loc, b, pg = onboard(cl, "E-001", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12", nationality="AE")
    aid = alert_ids(cl)[-1]
    st, loc, b, pg = act(cl, f"/alerts/{aid}/disposition", follow="/alerts", status="true_positive", reason_code="confirmed_match", narrative="Name, date of birth and nationality all match the listed person.")
    note("confirm true positive", "info", f"{b} alerts={cnt()}")
    for i in range(2):
        st, loc, b, pg = act(cl, "/admin/rescreen", follow="/admin"); note(f"rescreen #{i+1}", "info", f"{b} alerts={cnt()}")
    fo = cl.get("/freeze-obligations"); fid = sorted(set(int(x) for x in re.findall(r"/freeze-obligations/(\d+)", fo.text)))[0]; S = f"/freeze-obligations/{fid}"
    td = text(cl.get(S)); note("standing record on the customer/alert page", "info", re.sub(r"\s+", " ", text(cl.get("/customers/1"))[text(cl.get("/customers/1")).find("Alerts"):][:300]))
    # FZ4: execute, draft CNMR, then try to resolve with the draft unfiled
    act(cl, S + "/execute", follow=S, asset_type_1="bank_account", asset_identifier_1="AE070331234567890123456", asset_amount_1="25000", notes="frozen")
    act(cl, S + "/file-ffr", follow=S, reporter_email="layla@mlro-test.local")
    st, loc, b, pg = act(cl, S + "/resolve", follow=S, resolution_reason="delisted", authority_ref="EOCN-REF-001", notes="Delisted by EOCN notice."); note("resolve delisted with CNMR draft unfiled", "info", f"{b}")
    # UBO validation and look-through
    st, loc, b, pg = onboard(cl, "L-001", "Gulf Holdings LLC", customer_type="legal", nationality="AE", birth_date="")
    note("onboard legal entity", "info", f"{st} {loc} {b}")
    if loc:
        cid = loc.rsplit("/", 1)[1]
        for nm, pct, ct in (("Viktor Petrovich Sokolov", "60", "ownership"), ("Second Owner", "50", "ownership"), ("Third Owner", "-5", "ownership"), ("Fourth Owner", "abc", "ownership"), ("Nominee Person", "", "senior_managing_official"), ("Gulf Holdings LLC", "30", "ownership")):
            st, loc2, b, pg = act(cl, f"/customers/{cid}/ubo", follow=f"/customers/{cid}", person_name=nm, ownership_pct=pct, control_type=ct); note(f"UBO {nm!r} {pct!r} {ct}", "info", f"{b}")
        t = text(cl.get(f"/customers/{cid}")); note("UBO section", "info", re.sub(r"\s+", " ", t[t.find("Beneficial owners"):][:500]))
    # eviction notice last
    cs = []
    for i in range(3):
        c = TestClient(app, base_url="https://testserver"); c.get("/login"); post(c, "/login", email="layla@mlro-test.local", password="A-strong-password-1"); cs.append(c)
    r = cl.get("/customers", follow_redirects=False); pgx = cl.get(r.headers["location"]); t = re.sub(r"\s+", " ", text(pgx)); i = t.lower().find("elsewhere"); note("eviction notice text", "info", t[max(0, i-120):i+160] if i >= 0 else "NO NOTICE: " + t[t.find("Sign in to your workspace"):][:330])
    json.dump(LOG, open(OUT / "log_wave2b.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "wave2b":
    wave2b()

def totp_replay():
    """Is a TOTP code accepted twice in the same 30 s window? (web enrol then mobile verify)"""
    import time
    LOG.clear()
    other = second_org_client()
    m = TestClient(app, base_url="https://testserver")
    t = m.post("/api/v1/auth/login", json={"email": "other@mlro-test.local", "password": "A-strong-password-1"}).json()["token"]; H = {"Authorization": f"Bearer {t}"}
    code = pyotp.TOTP(other._secret).now()
    r = m.post("/api/v1/auth/mfa/verify", json={"code": code}, headers=H); note("mobile verify, code just used for web enrolment", "info", f"{r.status_code} {r.text[:100]}")
    time.sleep(31)
    r = m.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(other._secret).now()}, headers=H); note("mobile verify with a fresh code (31 s later)", "info", f"{r.status_code} {r.text[:100]}")
    r2 = m.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(other._secret).now()}, headers=H); note("same fresh code again", "info", f"{r2.status_code} {r2.text[:100]}")
if __name__ == "__main__" and os.environ.get("ONLY") == "replay":
    totp_replay()

# ---------------------------------------------------------------- 2026-11-03 additions
def wave3():
    """Re-test of #452-#456: two-step self-unlock, UBO structure guard (self-owner / cycle / depth / row cap), name screening residuals, operator-name hardening."""
    LOG.clear()
    from unittest import mock
    from amlkit import mail
    cl = stage1(); ids = stage2(cl)
    # --- name screening residuals (#452): homoglyph, Urdu yeh, split token, extra token
    cases = {
        "Cyrillic а/е/о homoglyphs in a Latin name": "Ahmеd Abd Al-Jаlееl Al-Hаsnаwi",
        "split token 'Al Hasnawi' vs 'Al-Hasnawi'": "Ahmed Abd Al Jaleel Al Hasnawi",
        "joined token 'AlHasnawi'": "Ahmed AbdAl-Jaleel AlHasnawi",
        "extra middle token": "Ahmed Mohammed Abd Al-Jaleel Al-Hasnawi",
        "Arabic with Urdu yeh (ی) for ي": "أحمد عبد الجلیل الحسناوي",
        "Arabic with Persian kaf (ک)": "أحمد عبد الجليل الحسناوي".replace("ك", "ک"),
        "unrelated common name": "John Smith",
    }
    for label, q in cases.items():
        r = post(cl, "/screen", name=q); t = text(r); hit = re.search(r"(\d+) match\(es\) for", t)
        note(f"screen: {label}", "info", f"matches={hit.group(1) if hit else ('none' if 'No match' in t else '?')}")
    # --- operator-name hardening (O1)
    for nm in ("<script>alert(1)</script>", "Name\nWith Newline", "A" * 300, "   ", "Omar‮Evil", "=cmd|' /C calc'!A0"):
        st, loc, b, pg = act(cl, f"/admin/operators/{ids[1]}/rename", follow="/admin", name=nm); note(f"rename operator {nm[:20]!r}", "info", f"{b}")
    # --- UBO structure guard (#455)
    st, loc, b, pg = onboard(cl, "L-001", "Gulf Holdings LLC", customer_type="legal", nationality="AE", birth_date="")
    cid = loc.rsplit("/", 1)[1]
    for nm, pct in (("Gulf Holdings LLC", "30"), ("GULF HOLDINGS L.L.C.", "20"), ("Gulf  Holdings  LLC ", "10"), ("Real Person", "40")):
        st, loc2, b, pg = act(cl, f"/customers/{cid}/ubo", follow=f"/customers/{cid}", person_name=nm, ownership_pct=pct, control_type="ownership"); note(f"UBO {nm!r} {pct}", "info", f"{b}")
    n = 0
    for i in range(60):
        st, loc2, b, pg = act(cl, f"/customers/{cid}/ubo", follow=f"/customers/{cid}", person_name=f"Control Person {i}", ownership_pct="", control_type="senior_managing_official")
        if "added" not in " ".join(b).lower(): note(f"UBO row cap hit at row {i+1}", "info", f"{b}"); break
        n += 1
    note("UBO rows accepted before cap", "info", str(n))
    # --- two-step self-unlock (#454)
    captured = []
    real = mail.send_unlock_email
    def cap(email, name, raw): captured.append(raw); return real(email, name, raw)
    with mock.patch.object(mail, "send_unlock_email", cap):
        for i in range(9):
            c = TestClient(app, base_url="https://testserver"); c.get("/login"); post(c, "/login", email="omar@mlro-test.local", password=f"Wrong-pass-{i}")
    note("unlock mails sent", "info", str(len(captured)))
    if captured:
        tok = captured[-1]; a = TestClient(app, base_url="https://testserver")
        r = a.get(f"/unlock/{tok}", follow_redirects=False); note("GET unlock link (what an email scanner does)", "info", f"{r.status_code} {text(r)[text(r).find('Unlock'):][:140]}")
        r = a.get(f"/unlock/{tok}", follow_redirects=False); note("GET again (still live?)", "info", f"{r.status_code} {'live' if 'invalid' not in text(r) else 'dead'}")
        c = TestClient(app, base_url="https://testserver"); c.get("/login"); r = post(c, "/login", email="omar@mlro-test.local", password="Officer-password-1"); note("still locked after GET only", "info", f"{r.status_code} {r.headers.get('location')}")
        csrfc = a.cookies.get("amlkit_csrf") or csrf(a)
        r = a.post(f"/unlock/{tok}", data={"csrf_token": csrfc}, follow_redirects=False); note("POST confirm", "info", f"{r.status_code} {r.headers.get('location')}")
        r = a.post(f"/unlock/{tok}", data={"csrf_token": csrfc}, follow_redirects=False); note("POST again", "info", f"{r.status_code} {r.headers.get('location')}")
        c = TestClient(app, base_url="https://testserver"); c.get("/login"); r = post(c, "/login", email="omar@mlro-test.local", password="Officer-password-1"); note("login after POST", "info", f"{r.status_code} {r.headers.get('location')}")
    json.dump(LOG, open(OUT / "log_wave3.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "wave3":
    wave3()

# ---------------------------------------------------------------- 2026-11-04 additions
def public04():
    """#457/#458: public landing, AML-law explainer, pricing, payment-gated sign-up. Read as an MLRO evaluating the product, and check signed-in navigation is intact."""
    LOG.clear()
    cl = stage1(); stage2(cl)
    anon = TestClient(app, base_url="https://testserver")
    for p in ("/", "/pricing", "/aml-law", "/about", "/blog", "/apply", "/register-organization", "/login", "/billing"):
        r = anon.get(p, follow_redirects=False); t = text(r) if r.status_code == 200 else ""
        rb = re.findall(r'name=.robots. content=.([^"]+)', r.text) if r.status_code == 200 else []
        note(f"anon {p}", "info", f"{r.status_code} loc={r.headers.get('location')} robots={rb} title={re.findall(r'<title>(.*?)</title>', r.text)[:1]}")
    (OUT / "landing.txt").write_text(text(anon.get("/")), encoding="utf-8")
    (OUT / "aml_law.txt").write_text(text(anon.get("/aml-law")), encoding="utf-8")
    (OUT / "pricing.txt").write_text(text(anon.get("/pricing")), encoding="utf-8")
    reg = anon.get("/register-organization"); (OUT / "register.txt").write_text(text(reg), encoding="utf-8")
    note("register page mentions invite/payment/trial", "info", str({k: (k in text(reg).lower()) for k in ("invite", "payment", "trial", "card", "stripe")}))
    # sign-up attempts without and with the invite code
    r = anon.post("/register-organization", data={"org_name": "NoInvite Co", "name": "No Invite", "email": "noinvite@x.test", "password": "A-strong-password-1", "csrf_token": anon.cookies.get("amlkit_csrf") or ""}, follow_redirects=False)
    note("register without invite code", "info", f"{r.status_code} loc={r.headers.get('location')} {banner(r.text)[:2] or text(r)[text(r).find('Register'):][:200]}")
    # signed-in navigation
    for p in ("/", "/pricing", "/aml-law", "/billing"):
        r = cl.get(p, follow_redirects=False); t = text(r)
        note(f"MLRO {p}", "info", f"{r.status_code} loc={r.headers.get('location')} {re.sub(chr(10), ' ', t[t.find('Log out', 150):][:200])}")
    json.dump(LOG, open(OUT / "log_public04.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "pub04":
    public04()

# ---------------------------------------------------------------- 2026-11-05 additions
def bulk05():
    """Not exercised before: bulk-dismiss beyond the sanctions case: PEP alerts, contradictory reason codes, already-decided alerts, officer, other org."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    cnt = lambda: [(r["id"], r["status"], r["reason_code"] if "reason_code" in r.keys() else None) for r in d.execute("SELECT * FROM alerts ORDER BY id").fetchall()]
    # customer 1: PEP name (CIA list) ; customer 2: sanctions hit (UAE) ; customer 3: UN hit
    onboard(cl, "P-001", "Hassan Rouhani Test", nationality="IR", birth_date="1948-11-12")
    onboard(cl, "S-001", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12", nationality="AE")
    onboard(cl, "U-001", "Mohammed Ali Hassan Al-Rashid", birth_date="1968-01-01", nationality="IR")
    note("alerts", "info", str(cnt()))
    cats = {r["id"]: r for r in d.execute("SELECT a.id, ds.key FROM alerts a JOIN entities e ON e.id=a.entity_id JOIN datasets ds ON ds.id=e.dataset_id").fetchall()}
    note("alert datasets", "info", str({k: v["key"] for k, v in cats.items()}))
    st, loc, b, pg = act(cl, "/alerts/bulk-dismiss", follow="/alerts", customer_id="1", reason_code="confirmed_match", back_to="/alerts"); note("bulk-dismiss PEP customer with reason 'confirmed_match'", "info", f"{b} -> {cnt()}")
    st, loc, b, pg = act(cl, "/alerts/bulk-dismiss", follow="/alerts", customer_id="1", reason_code="bogus", back_to="/alerts"); note("bulk-dismiss with bogus reason", "info", f"{b}")
    st, loc, b, pg = act(cl, "/alerts/bulk-dismiss", follow="/alerts", customer_id="999", reason_code="name_coincidence", back_to="/alerts"); note("bulk-dismiss unknown customer", "info", f"{b}")
    # decide customer 3's alert as a true positive, then bulk dismiss that customer
    aid3 = [k for k, v in cats.items() if v["key"] == "un_consolidated"]
    if aid3:
        act(cl, f"/alerts/{aid3[0]}/disposition", follow="/alerts", status="true_positive", reason_code="confirmed_match", narrative="Name, date of birth and nationality all match the listed person.")
        st, loc, b, pg = act(cl, "/alerts/bulk-dismiss", follow="/alerts", customer_id="3", reason_code="name_coincidence", back_to="/alerts"); note("bulk-dismiss customer whose alert is a confirmed true positive", "info", f"{b} -> {cnt()}")
    # sanctions customer 2 via officer
    om = login("omar@mlro-test.local", "Officer-password-1")[0]
    st, loc, b, pg = act(om, "/alerts/bulk-dismiss", follow="/alerts", customer_id="2", reason_code="name_coincidence", back_to="/alerts"); note("officer bulk-dismisses sanctions customer", "info", f"{b} -> {cnt()}")
    # same operator confirms own staged dismissal? (four-eyes)
    pend = [a for a in cnt() if a[1] == "pending_review"]; note("pending", "info", str(pend))
    if pend:
        st, loc, b, pg = act(om, f"/alerts/{pend[0][0]}/confirm", follow="/alerts"); note("same officer confirms the dismissal they staged", "info", f"{st} {b}")
        st, loc, b, pg = act(cl, f"/alerts/{pend[0][0]}/confirm", follow="/alerts"); note("MLRO confirms it", "info", f"{st} {b} -> {cnt()}")
    # other org
    other = second_org_client(); st, loc, b, pg = act(other, "/alerts/bulk-dismiss", follow="/alerts", customer_id="1", reason_code="name_coincidence", back_to="/alerts"); note("other org bulk-dismisses customer 1", "info", f"{b} -> {cnt()}")
    for a in audit_rows(cl, r"alert|dismiss")[:8]: note("audit", "info", a[:200])
    json.dump(LOG, open(OUT / "log_bulk05.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "bulk05":
    bulk05()

def single05():
    LOG.clear()
    cl = stage1(); stage2(cl)
    onboard(cl, "P-001", "Hassan Rouhani Test", nationality="IR", birth_date="1948-11-12"); onboard(cl, "P-002", "Hassan Rouhani Test", nationality="IR", birth_date="1948-11-12")
    a = alert_ids(cl); note("alerts", "info", str(a))
    st, loc, b, pg = act(cl, f"/alerts/{a[0]}/disposition", follow="/alerts", status="false_positive", reason_code="confirmed_match", narrative=""); note("single: PEP false_positive + reason confirmed_match + no narrative", "info", f"{b}")
    st, loc, b, pg = act(cl, f"/alerts/{a[0]}/disposition", follow="/alerts", status="false_positive", reason_code="name_coincidence", narrative=""); note("single: PEP false_positive + name_coincidence + no narrative", "info", f"{b}")
    st, loc, b, pg = act(cl, "/alerts/bulk-dismiss", follow="/alerts", customer_id="2", reason_code="other", back_to="/alerts"); note("bulk: PEP customer 2, reason 'other', no narrative", "info", f"{b}")
    d = connect(os.environ["AMLKIT_DB"]); note("alerts", "info", str([(r["id"], r["status"], r["reason_code"], r["narrative"] if "narrative" in r.keys() else None) for r in d.execute("SELECT * FROM alerts").fetchall()]))
if __name__ == "__main__" and os.environ.get("ONLY") == "single05":
    single05()

# ---------------------------------------------------------------- 2026-11-07 additions
def correct07():
    """Not exercised before: correcting a customer record after onboarding (no edit route), duplicate references/people, re-onboarding after closure."""
    LOG.clear()
    cl = stage1(); stage2(cl)
    st, loc, b, pg = onboard(cl, "C-001", "Fatma Khan", birth_date="1985-02-03"); note("onboard with a typo'd name", "info", f"{st} {loc} {b}")
    t = cl.get("/customers/1"); links = sorted(set(re.findall(r'(?:href|action)="(/customers/1[^"]*)"', t.text))); note("every link/action on the case file", "info", str(links))
    note("edit-like controls on page", "info", str({k: (k in t.text.lower()) for k in ("edit", "correct", "update details", "amend")}))
    for method, path in (("get", "/customers/1/edit"), ("post", "/customers/1/edit"), ("post", "/customers/1/update"), ("patch", "/customers/1")):
        r = getattr(cl, method)(path, **({"data": {"csrf_token": csrf(cl)}} if method == "post" else {}), follow_redirects=False) if method != "patch" else cl.patch(path, json={"full_name": "Fatima Khan"})
        note(f"{method.upper()} {path}", "info", str(r.status_code))
    st, loc, b, pg = onboard(cl, "C-001", "Fatima Khan", birth_date="1985-02-03"); note("re-onboard same reference with corrected name", "info", f"{st} {loc} {b}")
    st, loc, b, pg = onboard(cl, "C-002", "Fatma Khan", birth_date="1985-02-03"); note("same person, new reference (duplicate person)", "info", f"{st} {loc} {b}")
    st, loc, b, pg = onboard(cl, "C-003", "fatma khan", birth_date="1985-02-03"); note("same person, case variant", "info", f"{st} {loc} {b}")
    st, loc, b, pg = onboard(cl, "c-001", "Case Ref", birth_date="1990-01-01"); note("reference differing only by case", "info", f"{st} {loc} {b}")
    # close the typo'd record, then reuse its reference
    act(cl, "/customers/1/close", follow="/customers/1", exit_reason="relationship_ended", exit_note="Entered with wrong name")
    st, loc, b, pg = onboard(cl, "C-001", "Fatima Khan", birth_date="1985-02-03"); note("reuse reference after closing the typo'd record", "info", f"{st} {loc} {b}")
    t = text(cl.get("/customers")); note("customers list", "info", re.sub(r"\s+", " ", t[t.find("Review due"):][:520]))
    for a in audit_rows(cl, r"customer")[:5]: note("audit", "info", a[:170])
    json.dump(LOG, open(OUT / "log_correct07.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "correct07":
    correct07()

# ---------------------------------------------------------------- 2026-11-08 additions
def enum08():
    """#462: sign-up enumeration. Compare registering a new email vs an existing operator's email, an unverified email, and a weak password."""
    LOG.clear()
    cl = stage1(); stage2(cl)
    def reg(email, pw="A-strong-password-1", org="Probe Co", code="test-invite"):
        c = TestClient(app, base_url="https://testserver"); c.get("/register-organization")
        r = post(c, "/register-organization", org_name=org, name="Probe", email=email, password=pw, invite_code=code)
        t = text(r) if r.status_code == 200 else ""
        pg = text(c.get(r.headers["location"])) if r.status_code in (302, 303) else t
        k = pg.find("We sent")
        return r.status_code, r.headers.get("location"), banner(r.text)[:2], re.sub(r"\s+", " ", pg[k:k+260]) if k >= 0 else re.sub(r"\s+", " ", pg[:200]), ("verify-email?token" in r.text)
    note("new email", "info", str(reg("brandnew@probe.test")))
    note("existing MLRO email", "info", str(reg("layla@mlro-test.local", org="Another Co")))
    note("existing officer email (case changed)", "info", str(reg("OMAR@mlro-test.local", org="Third Co")))
    note("same new email again (unverified)", "info", str(reg("brandnew@probe.test", org="Probe Co 2")))
    note("weak password", "info", str(reg("weak@probe.test", pw="abc")))
    note("existing org name", "info", str(reg("another@probe.test", org="Grovisor Test DNFBP")))
    json.dump(LOG, open(OUT / "log_enum08.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "enum08":
    enum08()

def head08():
    LOG.clear()
    cl = stage1(); stage2(cl)
    anon = TestClient(app, base_url="https://testserver")
    for p in ("/", "/about", "/blog", "/pricing", "/login", "/customers", "/dashboard", "/audit", "/static/app.css", "/sitemap.xml"):
        r = anon.head(p, follow_redirects=False); note(f"anon HEAD {p}", "info", f"{r.status_code} loc={r.headers.get('location')} len={len(r.content)} ct={r.headers.get('content-type')}")
    for p in ("/customers", "/audit", "/customers.csv", "/customers/1/evidence.pdf"):
        r = cl.head(p, follow_redirects=False); note(f"MLRO HEAD {p}", "info", f"{r.status_code} len={len(r.content)}")
    r = anon.get("/about", headers={"Accept-Encoding": "gzip"}); note("anon /about gzip", "info", f"{r.headers.get('content-encoding')} csrf_in_body={'csrf' in r.text.lower()}")
if __name__ == "__main__" and os.environ.get("ONLY") == "head08":
    head08()

# ---------------------------------------------------------------- 2026-11-09 additions
def reptypes09():
    """Which goAML report types can an MLRO create? DNFBP sector reports (DPMSR, REAR), HRCA/HRCT."""
    LOG.clear()
    cl = stage1(); stage2(cl); onboard(cl, "G-001", "Fatima Khan", sector="real_estate")
    b = cl.get("/reports/build?customer_id=1&report_type=STR")
    opts = re.findall(r'<option value="([^"]*)"[^>]*>([^<]*)</option>', b.text)
    rt = [o for o in opts if o[0].upper() in ("STR", "SAR", "FFR", "CNMR", "DPMSR", "REAR", "HRCA", "HRCT", "FIU", "AIF", "RFI")]
    note("report-type options on builder", "info", str(rt) + " | all selects: " + str([o[0] for o in opts][:14]))
    for t in ("DPMSR", "REAR", "HRCA", "HRCT", "CNMR", "FFR", "SAR"):
        r = cl.get(f"/reports/build?customer_id=1&report_type={t}", follow_redirects=False); note(f"GET builder report_type={t}", "info", f"{r.status_code} {r.headers.get('location')} {text(r)[text(r).find('Log out', 200):][:140] if r.status_code == 200 else ''}")
    d = dict(customer_id="1", report_type="DPMSR", reporting_entity_name="Grovisor Test DNFBP", entity_reference="TEST-ORG-0001", reporter_name="Layla MLRO", reporter_email="layla@mlro-test.local",
             first_name="Fatima", last_name="Khan", nationality="AE", birth_date="1985-02-03", gender="female", id_type="Passport", id_number="P1234567", amount="75000", transaction_type="cash_deposit",
             transaction_date="2026-11-01", source_account="", destination_account="", reason_description="Cash purchase of gold above AED 55,000.", action_taken="Reported.", evidence_pack_attached="yes")
    st, loc, bn, pg = act(cl, "/reports", **d); note("save a DPMSR draft", "info", f"{st} {loc} {bn}")
    d["report_type"] = "REAR"; st, loc, bn, pg = act(cl, "/reports", **d); note("save a REAR draft", "info", f"{st} {loc} {bn}")
    t = text(cl.get("/reports")); note("reports list", "info", re.sub(r"\s+", " ", t[t.find("Log out", 200):][:300]))
    json.dump(LOG, open(OUT / "log_reptypes09.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "rep09":
    reptypes09()

# ---------------------------------------------------------------- 2026-11-10 additions
def mobile_admin10():
    """Not exercised before: the mobile API admin endpoints (create/reset/deactivate operator, threshold): role gate, self-deactivation, last-MLRO, weak passwords, name/email abuse, audit parity with web."""
    import time
    LOG.clear()
    cl = stage1(); ids = stage2(cl); secret = cl._secret
    def mob(email, pw, secret=None):
        m = TestClient(app, base_url="https://testserver")
        t = m.post("/api/v1/auth/login", json={"email": email, "password": pw}).json().get("token"); H = {"Authorization": f"Bearer {t}"}
        if secret:
            time.sleep(30 - time.time() % 30 + 1)
            m.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(secret).now()}, headers=H)
        return m, H
    m, H = mob("layla@mlro-test.local", "A-strong-password-1", secret)
    mo, HO = mob("omar@mlro-test.local", "Officer-password-1")
    for label, call in (("create operator", lambda c, h: c.post("/api/v1/admin/operators", json={"name": "X Op", "email": "x@mlro-test.local", "password": "A-strong-password-1", "role": "officer"}, headers=h)),
                        ("reset password", lambda c, h: c.post(f"/api/v1/admin/operators/{ids[1]}/reset-password", json={"new_password": "Zzz-strong-password-9"}, headers=h)),
                        ("deactivate operator", lambda c, h: c.post(f"/api/v1/admin/operators/{ids[2]}/deactivate", headers=h)),
                        ("set threshold", lambda c, h: c.post("/api/v1/admin/threshold", json={"threshold": 0.9}, headers=h)),
                        ("list admin", lambda c, h: c.get("/api/v1/admin", headers=h))):
        r = call(mo, HO); note(f"officer: {label}", "info", f"{r.status_code} {r.text[:100]}")
    r = m.post("/api/v1/admin/operators", json={"name": "Weak Op", "email": "weak@mlro-test.local", "password": "abc", "role": "officer"}, headers=H); note("MLRO creates operator with weak password", "info", f"{r.status_code} {r.text[:100]}")
    r = m.post("/api/v1/admin/operators", json={"name": "<b>Bold</b>\nOp", "email": "bold@mlro-test.local", "password": "A-strong-password-1", "role": "officer"}, headers=H); note("MLRO creates operator with HTML/newline in name", "info", f"{r.status_code} {r.text[:140]}")
    r = m.post("/api/v1/admin/operators", json={"name": "Bad Role", "email": "badrole@mlro-test.local", "password": "A-strong-password-1", "role": "super_admin"}, headers=H); note("create operator with role super_admin", "info", f"{r.status_code} {r.text[:100]}")
    r = m.post("/api/v1/admin/operators", json={"name": "Dup", "email": "OMAR@mlro-test.local", "password": "A-strong-password-1", "role": "officer"}, headers=H); note("create operator with existing email (case)", "info", f"{r.status_code} {r.text[:100]}")
    r = m.post(f"/api/v1/admin/operators/{ids[0]}/deactivate", headers=H); note("MLRO deactivates THEMSELF", "info", f"{r.status_code} {r.text[:140]}")
    r = m.post(f"/api/v1/admin/operators/{ids[2]}/deactivate", headers=H); note("MLRO deactivates the 2nd MLRO", "info", f"{r.status_code} {r.text[:140]}")
    r = m.get("/api/v1/customers", headers=H); note("MLRO session still valid after those calls", "info", str(r.status_code))
    r = m.post("/api/v1/admin/operators/999/deactivate", headers=H); note("deactivate unknown operator", "info", f"{r.status_code} {r.text[:80]}")
    for a in audit_rows(cl, r"operator|threshold")[:7]: note("audit", "info", a[:190])
    json.dump(LOG, open(OUT / "log_mobadmin10.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "mobadm10":
    mobile_admin10()

def lastmlro10():
    LOG.clear()
    cl = stage1(); ids = stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    act_ = lambda: [(r["id"], r["role"], r["is_active"]) for r in d.execute("SELECT id, role, is_active FROM operators ORDER BY id").fetchall()]
    note("operators", "info", str(act_()))
    st, loc, b, pg = act(cl, f"/admin/operators/{ids[2]}/deactivate", follow="/admin"); note("web: deactivate the 2nd MLRO (leaves me as the only MLRO)", "info", f"{b} {act_()}")
    st, loc, b, pg = act(cl, f"/admin/operators/{ids[0]}/deactivate", follow="/admin"); note("web: deactivate MYSELF, the only active MLRO", "info", f"{b} {act_()}")
    r = cl.get("/customers", follow_redirects=False); note("my session afterwards", "info", f"{r.status_code} {r.headers.get('location')}")
    c, st, loc = login("layla@mlro-test.local", "A-strong-password-1"); note("can I log back in?", "info", f"{st} {loc}")
    note("final operators", "info", str(act_()))
if __name__ == "__main__" and os.environ.get("ONLY") == "last10":
    lastmlro10()

def lastmlro_mobile10():
    import time
    LOG.clear()
    cl = stage1(); ids = stage2(cl); secret = cl._secret; d = connect(os.environ["AMLKIT_DB"])
    ops = lambda: [(r["id"], r["role"], r["is_active"]) for r in d.execute("SELECT id, role, is_active FROM operators ORDER BY id").fetchall()]
    m = TestClient(app, base_url="https://testserver")
    t = m.post("/api/v1/auth/login", json={"email": "layla@mlro-test.local", "password": "A-strong-password-1"}).json()["token"]; H = {"Authorization": f"Bearer {t}"}
    time.sleep(30 - time.time() % 30 + 1); m.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(secret).now()}, headers=H)
    r = m.post(f"/api/v1/admin/operators/{ids[2]}/deactivate", headers=H); note("mobile: deactivate the 2nd MLRO", "info", f"{r.status_code} {ops()}")
    r = m.post(f"/api/v1/admin/operators/{ids[0]}/deactivate", headers=H); note("mobile: deactivate MYSELF, the only active MLRO", "info", f"{r.status_code} {r.text[:120]} {ops()}")
    c, st, loc = login("layla@mlro-test.local", "A-strong-password-1"); note("web login as the deactivated MLRO", "info", f"{st} {loc}")
    a = TestClient(app, base_url="https://testserver"); a.get("/login"); r = post(a, "/login", email="omar@mlro-test.local", password="Officer-password-1"); note("officer can still log in (org has no active MLRO)", "info", f"{r.status_code} {r.headers.get('location')}")
if __name__ == "__main__" and os.environ.get("ONLY") == "lastm10":
    lastmlro_mobile10()

# ---------------------------------------------------------------- 2026-11-11 additions
def mobreport11():
    """Mobile report save/finalise/export: input validation parity with the web builder, XML well-formedness, officer gate."""
    import time, xml.dom.minidom as md
    LOG.clear()
    cl = stage1(); ids = stage2(cl); secret = cl._secret
    cl.post("/admin/org-profile", data={"org_address": "Office 12, Business Bay, Dubai", "reporting_person_name": "Layla MLRO", "reporting_person_title": "MLRO", "reporting_person_phone": "+971501234567", "goaml_entity_reference": "TEST-ORG-0001", "csrf_token": csrf(cl)})
    onboard(cl, "R-001", "Fatima Khan")
    m = TestClient(app, base_url="https://testserver")
    t = m.post("/api/v1/auth/login", json={"email": "layla@mlro-test.local", "password": "A-strong-password-1"}).json()["token"]; H = {"Authorization": f"Bearer {t}"}
    time.sleep(30 - time.time() % 30 + 1); m.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(secret).now()}, headers=H)
    base = dict(customer_id=1, report_type="STR", reporting_entity_name="Grovisor Test DNFBP", entity_reference="TEST-ORG-0001", reporter_name="Layla MLRO", reporter_email="layla@mlro-test.local",
                first_name="Fatima", last_name="Khan", nationality="AE", birth_date="1985-02-03", gender="female", id_type="Passport", id_number="P1234567", amount=60000, transaction_type="cash_deposit",
                transaction_date="2026-11-01", source_account="AE070331234567890123456", destination_account="AE460090000000123456789", reason_description="Cash deposit inconsistent with profile.", action_taken="Escalated.", evidence_pack_attached=True)
    cases = {
        "valid": {},
        "bad email": {"reporter_email": "not-an-email"},
        "birth date in the future": {"birth_date": "2999-01-01"},
        "garbage birth date": {"birth_date": "yesterday"},
        "transaction date in the future": {"transaction_date": "2030-01-01"},
        "nationality ZZ": {"nationality": "ZZ"},
        "gender 'attack helicopter'": {"gender": "attack helicopter"},
        "IBAN with spaces/lowercase": {"source_account": "ae07 0331 2345 6789 0123 456"},
        "invalid IBAN": {"source_account": "12345"},
        "vertical tab in narrative": {"reason_description": "Cash\x0bdeposit"},
        "2,000-char narrative": {"reason_description": "x" * 2000},
        "script in names": {"first_name": "<script>alert(1)</script>"},
        "amount NaN": {"amount": float("nan")},
        "amount 1e30": {"amount": 1e30},
        "empty reason": {"reason_description": ""},
        "empty entity reference": {"entity_reference": ""},
    }
    saved = {}
    for label, patch in cases.items():
        body = {**base, **patch}
        try:
            r = m.post("/api/v1/reports", json=body, headers=H)
        except Exception as e:
            note(f"mobile save: {label}", "info", f"EXCEPTION {type(e).__name__}: {str(e)[:100]}"); continue
        note(f"mobile save: {label}", "info", f"{r.status_code} {r.text[:150]}")
        if r.status_code == 200 and "report_id" in r.text: saved[label] = r.json().get("report_id")
    # finalise + export a few and check XML is well formed
    for label in ("valid", "bad email", "birth date in the future", "garbage birth date", "transaction date in the future", "nationality ZZ", "gender 'attack helicopter'", "invalid IBAN", "empty reason", "empty entity reference", "vertical tab in narrative", "script in names", "IBAN with spaces/lowercase", "amount 1e30", "2,000-char narrative"):
        rid = saved.get(label)
        if not rid: continue
        r = m.post(f"/api/v1/reports/{rid}/submit", headers=H); note(f"mobile finalise: {label}", "info", f"{r.status_code} {r.text[:120]}")
        r = m.get(f"/api/v1/reports/{rid}/export", headers=H)
        try:
            md.parseString(r.content); ok = "well-formed"
        except Exception as e:
            ok = f"NOT well-formed: {str(e)[:80]}"
        note(f"mobile export: {label}", "info", f"{r.status_code} {ok} len={len(r.content)}")
    mo = TestClient(app, base_url="https://testserver"); to = mo.post("/api/v1/auth/login", json={"email": "omar@mlro-test.local", "password": "Officer-password-1"}).json()["token"]; HO = {"Authorization": f"Bearer {to}"}
    if saved.get("valid"):
        r = mo.post(f"/api/v1/reports/{saved['valid']}/submit", headers=HO); note("officer finalises a report", "info", f"{r.status_code} {r.text[:100]}")
    json.dump(LOG, open(OUT / "log_mobreport11.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "mobrep11":
    mobreport11()

# ---------------------------------------------------------------- 2026-11-12 additions
def webreport12():
    """Web builder parity for the finalisation checks tested on mobile yesterday."""
    import xml.dom.minidom as md
    LOG.clear()
    cl = stage1(); stage2(cl)
    post(cl, "/admin/org-profile", org_address="Office 12, Business Bay, Dubai", reporting_person_name="Layla MLRO", reporting_person_title="MLRO", reporting_person_phone="+971501234567", goaml_entity_reference="TEST-ORG-0001")
    onboard(cl, "R-001", "Fatima Khan")
    base = dict(customer_id="1", report_type="STR", reporting_entity_name="Grovisor Test DNFBP", entity_reference="TEST-ORG-0001", reporter_name="Layla MLRO", reporter_email="layla@mlro-test.local",
                first_name="Fatima", last_name="Khan", nationality="AE", birth_date="1985-02-03", gender="female", id_type="Passport", id_number="P1234567", amount="60000", transaction_type="cash_deposit",
                transaction_date="2026-11-01", source_account="AE070331234567890123456", destination_account="AE460090000000123456789", reason_description="Cash deposit inconsistent with profile.", action_taken="Escalated.", evidence_pack_attached="yes")
    cases = {"valid": {}, "bad email": {"reporter_email": "not-an-email"}, "birth date in the future": {"birth_date": "2999-01-01"}, "garbage birth date": {"birth_date": "yesterday"},
             "transaction date in the future": {"transaction_date": "2030-01-01"}, "nationality ZZ": {"nationality": "ZZ"}, "gender 'attack helicopter'": {"gender": "attack helicopter"},
             "invalid IBAN": {"source_account": "12345"}, "amount 1e30": {"amount": "1e30"}, "amount -5": {"amount": "-5"}, "amount abc": {"amount": "abc"},
             "empty reason": {"reason_description": ""}, "vertical tab": {"reason_description": "Cash\x0bdeposit"}}
    for label, patch in cases.items():
        d = {**base, **patch}
        st, loc, bn, pg = act(cl, "/reports", **d)
        rid = re.search(r"/reports/(\d+)", loc or "")
        if not rid: note(f"web save: {label}", "info", f"{st} {loc} {bn}"); continue
        rid = rid.group(1)
        st2, loc2, bn2, pg2 = act(cl, f"/reports/{rid}/submit", follow=f"/reports/{rid}")
        r = cl.get(f"/reports/{rid}/export", follow_redirects=False)
        try: md.parseString(r.content); xml_ok = "well-formed"
        except Exception: xml_ok = "not XML"
        note(f"web: {label}", "info", f"saved=#{rid} finalise={bn2} export={r.status_code} {xml_ok}")
    json.dump(LOG, open(OUT / "log_webreport12.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "webrep12":
    webreport12()

# ---------------------------------------------------------------- 2026-11-13 additions
def roles13():
    """Operator lifecycle not exercised before: deactivate -> reactivate, and whether a role can be changed (promote/demote)."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    adm = cl.get("/admin"); t = text(adm)
    actions = sorted(set(re.findall(r'action="(/admin/[^"]+)"', adm.text))); note("admin page form actions", "info", str(sorted(set(re.sub(r"/\d+/", "/N/", a) for a in actions))))
    note("role-change controls on the admin page", "info", str({k: (k in t.lower()) for k in ("promote", "demote", "change role", "make mlro", "set role")}))
    for path in ("role", "set-role", "promote", "demote"):
        r = cl.post(f"/admin/operators/{ids[1]}/{path}", data={"csrf_token": csrf(cl), "role": "mlro"}, follow_redirects=False); note(f"POST /admin/operators/N/{path}", "info", str(r.status_code))
    # deactivate -> reactivate officer
    om = login("omar@mlro-test.local", "Officer-password-1")[0]
    st, loc, b, pg = act(cl, f"/admin/operators/{ids[1]}/deactivate", follow="/admin"); note("deactivate officer", "info", str(b))
    r = om.get("/customers", follow_redirects=False); note("officer's open session after deactivation", "info", f"{r.status_code} {r.headers.get('location')}")
    c = TestClient(app, base_url="https://testserver"); c.get("/login"); r = post(c, "/login", email="omar@mlro-test.local", password="Officer-password-1"); note("deactivated officer logs in", "info", f"{r.status_code} {r.headers.get('location')} {banner(c.get('/login').text)}")
    st, loc, b, pg = act(cl, f"/admin/operators/{ids[1]}/reactivate", follow="/admin"); note("reactivate officer", "info", str(b))
    c = TestClient(app, base_url="https://testserver"); c.get("/login"); r = post(c, "/login", email="omar@mlro-test.local", password="Officer-password-1"); note("reactivated officer logs in with the OLD password", "info", f"{r.status_code} {r.headers.get('location')}")
    st, loc, b, pg = act(cl, f"/admin/operators/{ids[1]}/reactivate", follow="/admin"); note("reactivate an already-active operator", "info", str(b))
    st, loc, b, pg = act(cl, "/admin/operators/9999/reactivate", follow="/admin"); note("reactivate unknown operator", "info", str(b))
    for a in audit_rows(cl, r"operator\.(deactivate|reactivate)")[:4]: note("audit", "info", a[:170])
    json.dump(LOG, open(OUT / "log_roles13.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "roles13":
    roles13()

def single13():
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    onboard(cl, "S-001", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12", nationality="AE")
    a = alert_ids(cl)[-1]
    st, loc, b, pg = act(cl, f"/alerts/{a}/disposition", follow="/alerts", status="false_positive", reason_code="name_coincidence", narrative="Different person, verified.")
    note("sanctions dismissal, default mode", "info", str(b))
    st, loc, b, pg = act(cl, f"/alerts/{a}/confirm", follow="/alerts"); note("same MLRO confirms their own dismissal (default mode)", "info", str(b))
    st, loc, b, pg = act(cl, "/admin/single-operator", follow="/admin", mode="on"); note("MLRO switches single-operator mode ON (org has 3 operators)", "info", str(b))
    t = text(cl.get("/admin")); i = t.lower().find("single-operator"); note("admin page wording", "info", re.sub(r"\s+", " ", t[max(0, i-80):i+420]))
    st, loc, b, pg = act(cl, f"/alerts/{a}/confirm", follow="/alerts"); note("same MLRO confirms own dismissal (mode on)", "info", str(b))
    st2 = onboard(cl, "S-002", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12", nationality="AE"); note("S-002 onboard on stale lists", "info", f"{st2[0]} {st2[1]} {st2[2]}")
    a2 = alert_ids(cl)[-1]
    st, loc, b, pg = act(cl, f"/alerts/{a2}/disposition", follow="/alerts", status="false_positive", reason_code="name_coincidence", narrative="Different person, verified.")
    note("new sanctions dismissal in single-operator mode", "info", str(b))
    om = login("omar@mlro-test.local", "Officer-password-1")[0]
    r = om.post("/admin/single-operator", data={"mode": "off", "csrf_token": csrf(om)}, follow_redirects=False); note("officer switches it off", "info", f"{r.status_code} {r.text[:80]}")
    for x in audit_rows(cl, r"single_operator|alert\.(confirm|propose)")[:6]: note("audit", "info", x[:200])
if __name__ == "__main__" and os.environ.get("ONLY") == "single13":
    single13()

# ---------------------------------------------------------------- 2026-11-14 additions
def fx14():
    """Foreign-currency transactions: the AED equivalent is typed by the operator; does monitoring cross-check it?"""
    LOG.clear()
    cl = stage1(); stage2(cl)
    onboard(cl, "T-001", "Fatima Khan")
    def tx(**kw):
        d = dict(direction="in", method="cash", amount="60000", currency="AED", amount_aed="", counterparty_name="Test Counterparty", counterparty_country="AE", occurred_at="2026-11-10")
        d.update(kw); st, loc, b, pg = act(cl, "/customers/1/transactions", follow="/customers/1", **d); return f"{st} {b}"
    note("AED 60,000 cash (baseline, threshold 55,000)", "info", tx())
    note("USD 100,000 cash, AED equivalent entered honestly (367,250)", "info", tx(currency="USD", amount="100000", amount_aed="367250"))
    note("USD 100,000 cash, AED equivalent entered as 1", "info", tx(currency="USD", amount="100000", amount_aed="1"))
    note("USD 100,000 cash, AED equivalent entered as 1,000", "info", tx(currency="USD", amount="100000", amount_aed="1000"))
    note("USD 100,000 cash, no AED equivalent", "info", tx(currency="USD", amount="100000", amount_aed=""))
    note("currency 'XXX' (not a currency)", "info", tx(currency="XXX", amount="100000", amount_aed="367250"))
    note("currency lower-case 'usd'", "info", tx(currency="usd", amount="100000", amount_aed="367250"))
    note("AED amount with a different amount_aed (60,000 vs 10)", "info", tx(currency="AED", amount="60000", amount_aed="10"))
    t = text(cl.get("/customers/1")); i = t.find("Transaction monitoring"); note("case-file transactions", "info", re.sub(r"\s+", " ", t[i:i+900]))
    for a in audit_rows(cl, r"transaction")[:5]: note("audit", "info", a[:220])
    json.dump(LOG, open(OUT / "log_fx14.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "fx14":
    fx14()

# ---------------------------------------------------------------- 2026-11-16 additions
def close16():
    """Closing a relationship while compliance obligations are open: open sanctions alert, executed freeze with CNMR unfiled. Retention fields."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    onboard(cl, "Z-000", "Zed Plain", birth_date="1990-01-01")
    XRs = re.findall(r'<option value="([a-z_]+)"', cl.get("/customers/1").text); note("exit reason options", "info", str(XRs))
    XR = next((x for x in XRs if x not in ("true_positive", "false_positive", "male", "female")), "str_filed")
    onboard(cl, "A-001", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12", nationality="AE")
    st, loc, b, pg = act(cl, "/customers/2/close", follow="/customers/2", exit_reason=XR, exit_note="Customer left"); note(f"close customer 2 (open sanctions alert), reason {XR}", "info", f"{b}")
    t = text(cl.get("/customers/2")); i = t.find("Relationship closed"); note("case file after close", "info", re.sub(r"\s+", " ", t[i:i+240]) if i >= 0 else "not closed")
    note("alert status after close", "info", str([(r["id"], r["status"]) for r in d.execute("SELECT id, status FROM alerts")]))
    onboard(cl, "B-001", "Mohammed Ali Hassan Al-Rashid", birth_date="1968-01-01", nationality="IR")
    aid = [r["id"] for r in d.execute("SELECT id FROM alerts WHERE status='open'")][-1]
    act(cl, f"/alerts/{aid}/disposition", follow="/alerts", status="true_positive", reason_code="confirmed_match", narrative="Name, date of birth and nationality all match the listed person.")
    fo = cl.get("/freeze-obligations"); fids = sorted(set(re.findall(r"/freeze-obligations/(\d+)", fo.text))); note("freeze obligations", "info", str(fids))
    if fids:
        S = f"/freeze-obligations/{fids[0]}"
        act(cl, S + "/execute", follow=S, asset_type_1="bank_account", asset_identifier_1="AE070331234567890123456", asset_amount_1="25000", notes="frozen")
        st, loc, b, pg = act(cl, "/customers/3/close", follow="/customers/3", exit_reason=XR, exit_note="Customer left"); note("close customer 3 (executed freeze, CNMR unfiled)", "info", f"{b}")
        t = text(cl.get(S)); note("freeze detail after the customer was closed", "info", re.sub(r"\s+", " ", t[t.find("Freeze Obligation"):][:260]))
        st, loc, b, pg = act(cl, "/customers/3/reactivate", follow="/customers/3", reason="Closed by mistake while a freeze is in force."); note("reactivate", "info", f"{b}")
    for r in d.execute("SELECT * FROM customers").fetchall():
        cols = [c for c in r.keys() if "retain" in c or "closed" in c or "exit" in c]
        note(f"customer {r['id']} retention columns", "info", str({c: r[c] for c in cols}))
    json.dump(LOG, open(OUT / "log_close16.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "close16":
    close16()

# ---------------------------------------------------------------- 2026-11-17 additions
def queue17():
    """Alert queue at volume (120 open alerts) and malformed filter/sort parameters; do the dashboard, queue, group view and CSV agree?"""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    for i in range(120):
        onboard(cl, f"V-{i:03d}", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12", nationality="AE")
    n_db = d.execute("SELECT COUNT(*) c FROM alerts WHERE status='open'").fetchone()["c"]; note("open alerts in the database", "info", str(n_db))
    q = cl.get("/alerts"); ids = set(re.findall(r'id="alert-(\d+)"', q.text)) or set(re.findall(r"/alerts/(\d+)/disposition", q.text)); note("alerts rendered on /alerts", "info", f"{len(ids)} ; page size bytes={len(q.content)}")
    t = text(q); m = re.findall(r"(\d+)\s+(?:open|alerts|waiting)", t[:1500]); note("counts mentioned at top of /alerts", "info", str(m[:6]))
    dash = text(cl.get("/dashboard")); i = dash.find("waiting for a decision"); note("dashboard queue summary", "info", re.sub(r"\s+", " ", dash[max(0, i-60):i+120]))
    r = cl.get("/alerts.csv"); rows = max(0, len(list(__import__("csv").reader(__import__("io").StringIO(r.text)))) - 1); note("alerts.csv rows", "info", f"{rows}")
    g = cl.get("/alerts?group_by=customer"); gids = set(re.findall(r"customer_id[^0-9]{0,6}(\d+)", g.text)); note("grouped view", "info", f"status={g.status_code} customers shown~{len(gids)} bytes={len(g.content)}")
    for p in ("?status=bogus", "?sort=bogus", "?group_by=bogus", "?category=bogus", "?status=&sort=", "?status=false_positive", "?status=all", "?page=2", "?limit=5", "?q=Ahmed"):
        try:
            r = cl.get("/alerts" + p, follow_redirects=False); note(f"GET /alerts{p}", "info", f"{r.status_code} loc={r.headers.get('location')} bytes={len(r.content)}")
        except Exception as e:
            note(f"GET /alerts{p}", "info", f"SERVER EXCEPTION {type(e).__name__}: {str(e)[:80]}")
    json.dump(LOG, open(OUT / "log_queue17.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "queue17":
    queue17()

# ---------------------------------------------------------------- 2026-11-18 additions
def reasons18():
    """Alert explainability: how clearly does an alert say WHY it matched and what the MLRO should check? (false-positive fatigue)"""
    LOG.clear()
    cl = stage1(); stage2(cl)
    cases = [("E-001", "Ahmed Abd Al-Jaleel Al-Hasnawi", "1975-03-12", "AE"), ("E-002", "Ahmad Abdul Jalil Hasnawi", "1990-05-05", "LY"), ("E-003", "Mohammed Ali", "1990-01-01", "AE"), ("E-004", "Viktor Sokolov", "1971-06-30", "RU"), ("E-005", "Hassan Rouhani", "1948-11-12", "IR")]
    for ref, nm, dob, nat in cases: onboard(cl, ref, nm, birth_date=dob, nationality=nat)
    ids = alert_ids(cl); note("alerts raised", "info", str(ids))
    for aid in ids:
        r = cl.get(f"/alerts/{aid}/panel"); t = re.sub(r"\s+", " ", text(r)); (OUT / f"alert_panel_{aid}.txt").write_text(t)
        note(f"alert {aid} panel ({r.status_code})", "info", t[:520])
    q = text(cl.get("/alerts")); (OUT / "alert_queue.txt").write_text(re.sub(r"\s+", " ", q)); i = q.find("Log out", 200); note("queue row text (first 700)", "info", re.sub(r"\s+", " ", q[i:i+700]))
    json.dump(LOG, open(OUT / "log_reasons18.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "reasons18":
    reasons18()

# ---------------------------------------------------------------- 2026-11-19 additions
def ctry19():
    """Reference lists publish country NAMES (India, Russian Federation); customers carry ISO codes. Seed list entries the way the real lists spell countries and see whether exact-name hits survive."""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    names = {"AHMED ABD AL-JALEEL AL-HASNAWI": "United Arab Emirates", "Viktor Petrovich Sokolov": "Russian Federation", "Mohammed Ali Hassan Al-Rashid": "Iran, Islamic Republic of", "Hassan Rouhani Test": "Iran"}
    for cap, ctry in names.items():
        d.execute("UPDATE entities SET countries=? WHERE caption=?", (json.dumps([ctry]), cap))
    d.commit()
    note("entity countries now spelled as names", "info", str([(r["caption"], r["countries"]) for r in d.execute("SELECT caption, countries FROM entities")]))
    for ref, nm, dob, nat in [("N-001", "Viktor Petrovich Sokolov", "1971-06-30", "RU"), ("N-002", "Mohammed Ali Hassan Al-Rashid", "1968-01-01", "IR"), ("N-003", "Hassan Rouhani Test", "1948-11-12", "IR"), ("N-004", "Ahmed Abd Al-Jaleel Al-Hasnawi", "1975-03-12", "AE"), ("N-005", "Viktor Petrovich Sokolov", "1971-06-30", "FR")]:
        st, loc, b, pg = onboard(cl, ref, nm, birth_date=dob, nationality=nat); note(f"onboard {nm} ({nat}, matching DOB)", "info", f"{b}")
    r = post(cl, "/screen", name="Viktor Petrovich Sokolov"); t = text(r); i = t.find("match(es) for"); note("ad-hoc screen of an exact listed name", "info", t[max(0, i-20):i+80])
    note("alerts", "info", str([(a["id"], a["status"]) for a in d.execute("SELECT id, status FROM alerts")]))
    json.dump(LOG, open(OUT / "log_ctry19.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "ctry19":
    ctry19()

# ---------------------------------------------------------------- 2026-11-20 additions
def dob20():
    """#466: which date-of-birth typos still silence an exact name match? #465: one alert per PEP across lists."""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    cases = [("exact", "1975-03-12"), ("day/month swapped", "1975-12-03"), ("same month, other day", "1975-03-21"), ("month typo (03 -> 08)", "1975-08-12"), ("year digits transposed (1957)", "1957-03-12"),
             ("year off by one (1976)", "1976-03-12"), ("year off by one, other direction (1974)", "1974-03-12"), ("different decade", "1985-03-12"), ("completely different", "1990-05-05"), ("no DOB on file", "")]
    for i, (label, dob) in enumerate(cases):
        st, loc, b, pg = onboard(cl, f"D-{i:03d}", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date=dob, nationality="AE")
        raised = d.execute("SELECT COUNT(*) c FROM alerts").fetchone()["c"]
        note(f"DOB {dob or '(none)'}: {label}", "info", f"alert_total={raised} | {'MATCH' if 'MATCH FOUND' in ' '.join(b) else 'no match'}")
    # PEP dedupe: the same person on two PEP lists
    from amlkit.db import upsert_dataset, utcnow
    from amlkit.names.arabic import blocking_keys, canonical_key
    now = utcnow(); ds = upsert_dataset(d, "wikidata_peps", "Wikidata PEPs", is_mandatory=True)
    eid = d.execute("INSERT INTO entities (dataset_id,source_id,schema_type,caption,countries,birth_date,gender,topics,raw,first_seen,last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?)", (ds, "WD-1", "Person", "Hassan Rouhani Test", '["Iran"]', "1948-11-12", "male", '["role.pep"]', "{}", now, now)).lastrowid
    d.execute("INSERT INTO entity_names (entity_id,name,name_type,canonical_key,script) VALUES (?,?,?,?,?)", ("%d" % eid, "Hassan Rouhani Test", "primary", canonical_key("Hassan Rouhani Test"), "latin"))
    for t in blocking_keys("Hassan Rouhani Test"): d.execute("INSERT OR IGNORE INTO name_tokens (token,entity_id) VALUES (?,?)", (t, eid))
    d.execute("UPDATE datasets SET last_refresh=?, entity_count=1 WHERE id=?", (now, ds)); d.commit()
    before = d.execute("SELECT COUNT(*) c FROM alerts WHERE category='pep'").fetchone()["c"] if "category" in [c[1] for c in d.execute("PRAGMA table_info(alerts)").fetchall()] else None
    st, loc, b, pg = onboard(cl, "P-001", "Hassan Rouhani Test", birth_date="1948-11-12", nationality="IR"); note("PEP listed on two lists: onboarding banner", "info", str(b))
    rows = [(r["id"], r["status"]) for r in d.execute("SELECT a.id, a.status FROM alerts a JOIN entities e ON e.id=a.entity_id WHERE e.caption LIKE 'Hassan Rouhani%'").fetchall()]
    note("PEP alerts for that customer", "info", str(rows) + f" (lists holding the person: cia + wikidata_peps)")
    t = text(cl.get("/alerts")); i = t.find("Hassan Rouhani"); note("queue text for the PEP", "info", re.sub(r"\s+", " ", t[i:i+500]))
    json.dump(LOG, open(OUT / "log_dob20.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "dob20":
    dob20()

# ---------------------------------------------------------------- 2026-11-21 additions
def edd21():
    """High-risk customer: is Enhanced Due Diligence only a label, or does the system record and enforce senior-management approval, source-of-wealth evidence and a shorter review cycle?"""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    st, loc, b, pg = onboard(cl, "H-001", "Hassan Rouhani Test", nationality="IR", birth_date="1948-11-12", sector="real_estate", source_of_wealth="", source_of_funds="", purpose_of_relationship="", expected_activity="")
    note("onboard PEP, IR, real estate, blank SoW/SoF/purpose", "info", f"{st} {loc} {b}")
    if not loc or "customers/" not in loc:
        st, loc, b, pg = onboard(cl, "H-001", "Hassan Rouhani Test", nationality="IR", birth_date="1948-11-12", sector="real_estate"); note("retry with SoW etc. filled", "info", f"{st} {loc} {b}")
    t = text(cl.get("/customers/1")); i = t.find("Risk assessment"); note("risk panel", "info", re.sub(r"\s+", " ", t[i:i+520]))
    note("EDD / approval wording on the case file", "info", str({k: (k in t.lower()) for k in ("edd", "senior management", "senior-management", "approval", "approve", "source of wealth", "enhanced due diligence")}))
    acts = sorted(set(re.findall(r'action="(/customers/1/[^"]+)"', cl.get("/customers/1").text))); note("POST actions on the case file", "info", str(acts))
    r = d.execute("SELECT * FROM risk_assessments ORDER BY id DESC LIMIT 1").fetchone(); note("risk row", "info", str({k: r[k] for k in r.keys() if k in ("rating", "score", "edd_required", "next_review", "factors")}))
    # does anything stop a high-risk customer from transacting before EDD is complete?
    st, loc2, b2, pg = act(cl, "/customers/1/transactions", follow="/customers/1", direction="in", method="cash", amount="300000", currency="AED", amount_aed="", counterparty_name="X", counterparty_country="IR", occurred_at="2026-11-20"); note("record AED 300,000 cash from IR before any EDD step", "info", f"{b2}")
    cs = [dict(x) for x in d.execute("SELECT id, reference, risk_rating FROM customers").fetchall()] if "risk_rating" in [c[1] for c in d.execute("PRAGMA table_info(customers)").fetchall()] else None
    note("dashboard high-risk KPI", "info", re.sub(r"\s+", " ", text(cl.get("/dashboard"))[text(cl.get("/dashboard")).find("High-risk"):][:120]))
    json.dump(LOG, open(OUT / "log_edd21.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "edd21":
    edd21()

# ---------------------------------------------------------------- 2026-11-22 additions
def arabic22():
    """Arabic customer name end to end: case file, STR XML (encoding), evidence PDF (glyphs), CSV."""
    import xml.dom.minidom as md, subprocess
    LOG.clear()
    cl = stage1(); stage2(cl)
    post(cl, "/admin/org-profile", org_address="Office 12, Business Bay, Dubai", reporting_person_name="Layla MLRO", reporting_person_title="MLRO", reporting_person_phone="+971501234567", goaml_entity_reference="TEST-ORG-0001")
    AR = "عبد الله بن محمد الكعبي"
    st, loc, b, pg = onboard(cl, "AR-001", AR, birth_date="1982-04-09"); note("onboard Arabic-name customer", "info", f"{st} {loc} {b}")
    t = text(cl.get("/customers/1")); note("case file shows the Arabic name intact", "info", str(AR in t))
    d = dict(customer_id="1", report_type="STR", reporting_entity_name="شركة الاختبار للاستشارات", entity_reference="TEST-ORG-0001", reporter_name="Layla MLRO", reporter_email="layla@mlro-test.local",
             first_name="عبد الله", last_name="الكعبي", nationality="AE", birth_date="1982-04-09", gender="male", id_type="Passport", id_number="P1234567", amount="60000", transaction_type="cash_deposit",
             transaction_date="2026-11-01", source_account="AE070331234567890123456", destination_account="AE460090000000123456789", reason_description="إيداع نقدي لا يتناسب مع نشاط العميل. Cash deposit inconsistent with profile.", action_taken="تم التصعيد.", evidence_pack_attached="yes")
    st, loc, bn, pg = act(cl, "/reports", **d); rid = re.search(r"/reports/(\d+)", loc).group(1); act(cl, f"/reports/{rid}/submit", follow=f"/reports/{rid}")
    r = cl.get(f"/reports/{rid}/export"); x = r.content
    try: md.parseString(x); ok = "well-formed"
    except Exception as e: ok = f"NOT well-formed {e}"
    note("STR XML with Arabic", "info", f"{r.status_code} {ok} declaration={x[:60]!r} ctype={r.headers.get('content-type')} arabic_present={'الكعبي'.encode() in x}")
    (OUT / "str_arabic.xml").write_bytes(x)
    r = cl.get("/customers/1/evidence.pdf"); (OUT / "evidence_arabic.pdf").write_bytes(r.content); note("evidence.pdf", "info", f"{r.status_code} bytes={len(r.content)}")
    try:
        out = subprocess.run(["pdftotext", str(OUT / "evidence_arabic.pdf"), "-"], capture_output=True, text=True, timeout=30).stdout
        note("Arabic name present in the PDF text layer", "info", str("الكعبي" in out or "ﻲﻌﺒﻜﻟﺍ" in out) + f" | sample={out[:140]!r}")
    except Exception as e: note("pdftotext", "info", f"unavailable: {e}")
    c = cl.get("/customers.csv"); note("customers.csv keeps Arabic", "info", str(AR in c.text))
    json.dump(LOG, open(OUT / "log_arabic22.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "arabic22":
    arabic22()

def pdf22():
    LOG.clear()
    cl = stage1(); stage2(cl)
    onboard(cl, "EN-001", "Fatima Khan", birth_date="1985-02-03")
    r = cl.get("/customers/1/evidence.pdf"); (OUT / "evidence_english.pdf").write_bytes(r.content); print("pdf bytes", len(r.content))
if __name__ == "__main__" and os.environ.get("ONLY") == "pdf22":
    pdf22()

# ---------------------------------------------------------------- 2026-11-23 additions
def evpdf23():
    """Follow-up on EV1: is the modal in the HTML evidence page too, and what do the other PDF pages look like?"""
    LOG.clear()
    cl = stage1(); stage2(cl)
    onboard(cl, "EN-001", "Fatima Khan", birth_date="1985-02-03")
    h = cl.get("/customers/1/evidence"); (OUT / "evidence_page.html").write_text(h.text, encoding="utf-8")
    i = h.text.find("Important Notice"); note("'Important Notice' in the HTML evidence page", "info", f"found={i>=0}")
    if i >= 0: note("surrounding markup", "info", re.sub(r"\s+", " ", h.text[max(0, i-700):i+500]))
    note("scripts/styles that could hide it", "info", str({"<dialog": "<dialog" in h.text, "role=\"dialog\"": 'role="dialog"' in h.text, "hidden attr near notice": "hidden" in h.text[max(0, i-400):i+100] if i >= 0 else None, "inline <script>": "<script" in h.text}))
    r = cl.get("/customers/1/evidence.pdf"); (OUT / "evidence_english.pdf").write_bytes(r.content)
    note("pdf", "info", f"{r.status_code} bytes={len(r.content)}")
    json.dump(LOG, open(OUT / "log_evpdf23.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "evpdf23":
    evpdf23()

def evpdf23b():
    LOG.clear()
    cl = stage1(); stage2(cl)
    onboard(cl, "EN-001", "Fatima Khan", birth_date="1985-02-03")
    note("disclaimer dialog before acknowledging", "info", str('id="disclaimer-modal"' in cl.get("/customers/1/evidence").text))
    r = post(cl, "/acknowledge-disclaimer"); note("POST /acknowledge-disclaimer", "info", f"{r.status_code} {r.headers.get('location')}")
    h = cl.get("/customers/1/evidence"); note("disclaimer dialog after acknowledging", "info", str('id="disclaimer-modal"' in h.text))
    r = cl.get("/customers/1/evidence.pdf"); (OUT / "evidence_ack.pdf").write_bytes(r.content); note("pdf after acknowledging", "info", f"{r.status_code} bytes={len(r.content)}")
    for p in ("/", "/dashboard", "/customers", "/alerts", "/reports"):
        note(f"disclaimer on {p} for a fresh user vs acknowledged", "info", str('id="disclaimer-modal"' in cl.get(p).text))
    c, st, loc = login("omar@mlro-test.local", "Officer-password-1"); note("fresh officer sees the disclaimer on /customers", "info", str('id="disclaimer-modal"' in c.get("/customers").text))
    rr = c.get("/customers/1/evidence.pdf"); (OUT / "evidence_officer_unack.pdf").write_bytes(rr.content); note("officer (not acknowledged) evidence pdf", "info", f"{rr.status_code}")
    json.dump(LOG, open(OUT / "log_evpdf23b.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "evpdf23b":
    evpdf23b()

# ---------------------------------------------------------------- 2026-11-24 additions
def newlist24():
    """Ongoing monitoring: a person is added to a sanctions list AFTER the customer was onboarded. Does 'Re-screen all' catch it, and how is the MLRO told?"""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    from amlkit.db import upsert_dataset, utcnow
    from amlkit.names.arabic import blocking_keys, canonical_key
    onboard(cl, "M-001", "Karim Nasser Al-Fahim", birth_date="1979-09-09", nationality="AE"); onboard(cl, "M-002", "Fatima Khan", birth_date="1985-02-03", nationality="AE")
    note("alerts at onboarding", "info", str(d.execute("SELECT COUNT(*) c FROM alerts").fetchone()["c"]))
    now = utcnow(); ds = d.execute("SELECT id FROM datasets WHERE key='ae_local_terrorists'").fetchone()["id"]
    eid = d.execute("INSERT INTO entities (dataset_id,source_id,schema_type,caption,countries,birth_date,gender,topics,raw,first_seen,last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?)", (ds, "NEW-1", "Person", "KARIM NASSER AL-FAHIM", '["United Arab Emirates"]', "1979-09-09", "male", '["sanction"]', "{}", now, now)).lastrowid
    d.execute("INSERT INTO entity_names (entity_id,name,name_type,canonical_key,script) VALUES (?,?,?,?,?)", (eid, "KARIM NASSER AL-FAHIM", "primary", canonical_key("KARIM NASSER AL-FAHIM"), "latin"))
    for t in blocking_keys("KARIM NASSER AL-FAHIM"): d.execute("INSERT OR IGNORE INTO name_tokens (token,entity_id) VALUES (?,?)", (t, eid))
    d.commit(); note("listed person added to the UAE list after onboarding", "info", "KARIM NASSER AL-FAHIM, 1979-09-09, UAE")
    t0 = text(cl.get("/dashboard")); note("dashboard before any re-screen", "info", re.sub(r"\s+", " ", t0[t0.find("waiting for a decision")-40:][:120]))
    st, loc, b, pg = act(cl, "/admin/rescreen", follow="/admin"); note("Re-screen all", "info", str(b))
    note("alerts after re-screen", "info", str([(r["id"], r["status"]) for r in d.execute("SELECT id, status FROM alerts")]))
    t1 = text(cl.get("/dashboard")); note("dashboard after", "info", re.sub(r"\s+", " ", t1[t1.find("waiting for a decision")-40:][:120]))
    n = text(cl.get("/notifications")); note("notification for the new hit", "info", re.sub(r"\s+", " ", n[n.find("Notifications"):][:300]))
    st, loc, b, pg = act(cl, "/admin/rescreen", follow="/admin"); note("Re-screen all again (idempotent?)", "info", str(b))
    r = post(cl, "/screen", name="Karim Nasser Al-Fahim"); tt = text(r); i = tt.find("match(es) for"); note("ad-hoc screen of the newly listed name", "info", tt[max(0, i-20):i+80] if i >= 0 else "no match text: " + tt[tt.find("Log out", 200):][:120])
    st, loc, b, pg = onboard(cl, "M-003", "Karim Nasser Al-Fahim", birth_date="1979-09-09", nationality="AE"); note("onboard a NEW customer with the listed name", "info", str(b))
    note("entity row is in the database", "info", str([(x["caption"], x["countries"]) for x in d.execute("SELECT caption, countries FROM entities WHERE source_id='NEW-1'")]))
    import subprocess, sys
    probe = "import os,sys;sys.path.insert(0,%r);from amlkit.db import connect;c=connect(os.environ['AMLKIT_DB']);from amlkit.match.engine import screen_name;print(screen_name)" % str(ROOT)
    json.dump(LOG, open(OUT / "log_newlist24.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "newlist24":
    newlist24()

# ---------------------------------------------------------------- 2026-11-25 additions
def health25():
    """Compliance Health / Ops pages: does the status shown match facts I can check independently (stale lists, overdue review, open alerts)?"""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    def page(p):
        r = cl.get(p, follow_redirects=False); t = text(r); return r.status_code, re.sub(r"\s+", " ", t[t.find("Log out", 200):])
    for p in ("/admin/compliance", "/admin/ops", "/dashboard"):
        s, t = page(p); (OUT / ("health_" + p.strip("/").replace("/", "_") + "_baseline.txt")).write_text(t); note(f"baseline {p}", "info", f"{s} {t[:500]}")
    d.execute("UPDATE datasets SET last_refresh='2026-11-20T00:00:00+00:00'"); d.commit()
    onboard(cl, "H-001", "Fatima Khan", birth_date="1985-02-03")
    d.execute("UPDATE risk_assessments SET next_review='2026-01-15' WHERE customer_id=1"); d.commit()
    onboard(cl, "H-002", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12", nationality="AE")
    note("open alerts", "info", str(alert_ids(cl)) + " rows=" + str(d.execute("select count(*) from alerts").fetchone()[0]))
    for p in ("/admin/compliance", "/admin/ops", "/dashboard"):
        s, t = page(p); (OUT / ("health_" + p.strip("/").replace("/", "_") + "_degraded.txt")).write_text(t); note(f"degraded {p}", "info", f"{s} {t[:900]}")
    json.dump(LOG, open(OUT / "log_health25.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "health25":
    health25()

# ---------------------------------------------------------------- 2026-11-26 additions
def stale26():
    """HP4 controlled re-run: same customer onboarded with fresh lists, then with lists aged 5 days. Does staleness change screening results?"""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    def n(): return d.execute("select count(*) from alerts").fetchone()[0]
    onboard(cl, "S-001", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12", nationality="AE")
    note("fresh lists: alerts after S-001", "info", f"{n()} ids={alert_ids(cl)}")
    d.execute("UPDATE datasets SET last_refresh='2026-11-20T00:00:00+00:00'"); d.commit()
    st2 = onboard(cl, "S-002", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12", nationality="AE"); note("S-002 onboard on stale lists", "info", f"{st2[0]} {st2[1]} {st2[2]}")
    note("stale lists: alerts after S-002", "info", f"{n()} ids={alert_ids(cl)}")
    d.execute("UPDATE datasets SET last_refresh=?", (datetime.datetime.now(datetime.timezone.utc).isoformat(),)); d.commit()
    onboard(cl, "S-003", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12", nationality="AE")
    note("lists fresh again: alerts after S-003", "info", f"{n()} ids={alert_ids(cl)} per-customer={[tuple(x) for x in d.execute('select s.customer_id,count(*) from alerts a join screenings s on s.id=a.screening_id group by 1')]}")
    r = cl.get("/screen?name=Ahmed+Abd+Al-Jaleel+Al-Hasnawi", follow_redirects=True); t = text(r)
    note("manual screen on stale lists", "info", f"{r.status_code} {re.sub(chr(10),' ',t[t.find('Screen'):][:600])}")
    note('customers', 'info', str([tuple(x) for x in d.execute('select id,full_name from customers')]) + ' screenings=' + str([tuple(x) for x in d.execute('select id,customer_id from screenings')]))
    json.dump(LOG, open(OUT / "log_stale26.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "stale26":
    stale26()

# ---------------------------------------------------------------- 2026-11-27 additions
def review27():
    """HP3 follow-up: is an overdue periodic review visible to the MLRO (customers list, dashboard, JSON feed)? Plus /screen with stale vs fresh lists."""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    onboard(cl, "R-001", "Fatima Khan", birth_date="1985-02-03")
    d.execute("UPDATE risk_assessments SET next_review='2026-01-15' WHERE customer_id=1"); d.commit()
    for p in ("/customers", "/dashboard", "/customers/1"):
        r = cl.get(p); t = re.sub(r"\s+", " ", text(r))
        hits = [m.group(0) for m in re.finditer(r".{60}(?:[Oo]verdue|review due|Review due).{60}", t)][:3]
        (OUT / ("review_" + p.strip("/").replace("/", "_") + ".txt")).write_text(t)
        note(f"overdue marker on {p}", "info", f"{r.status_code} hits={hits}")
    for p in ("/dashboard.json", "/api/dashboard", "/dashboard/data"):
        r = cl.get(p, follow_redirects=False)
        if r.status_code == 200: note(f"feed {p}", "info", r.text[:400])
    def scr(tag):
        r = post(cl, "/screen", name="Ahmed Abd Al-Jaleel Al-Hasnawi", country="AE", birth_date="1975-03-12", gender="")
        t = re.sub(r"\s+", " ", text(r)); note(f"/screen {tag}", "info", f"{r.status_code} {t[t.find('Screen'):][200:800]}")
    scr("fresh")
    d.execute("UPDATE datasets SET last_refresh='2026-11-20T00:00:00+00:00'"); d.commit()
    scr("stale")
    json.dump(LOG, open(OUT / "log_review27.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "review27":
    review27()

def review27b():
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    onboard(cl, "R-001", "Fatima Khan", birth_date="1985-02-03")
    d.execute("UPDATE risk_assessments SET next_review='2026-01-15' WHERE customer_id=1"); d.commit()
    r = cl.get("/api/alerts-summary"); note("alerts-summary", "info", f"{r.status_code} {r.text[:500]}")
    t = text(cl.get("/dashboard")); note("dashboard mentions customer / review", "info", f"{'Fatima' in t} {'review' in t.lower()}")
    d.execute("UPDATE datasets SET last_refresh='2026-11-20T00:00:00+00:00'"); d.commit()
    r = post(cl, "/screen", name="Ahmed Abd Al-Jaleel Al-Hasnawi", country="AE", birth_date="1975-03-12", gender="")
    t = re.sub(r"\s+", " ", text(r)); i = t.find("match(es)")
    note("/screen stale: result + any warning", "info", f"{t[i-10:i+400]} || warn={[w for w in ('stale','24','refresh','not current','out of date') if w in t.lower()]}")
    json.dump(LOG, open(OUT / "log_review27b.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "review27b":
    review27b()

# ---------------------------------------------------------------- 2026-11-28 additions
def mobstale28():
    """Mobile API with 5-day-old lists: /screen, /datasets, /dashboard, POST /customers. Does mobile fail closed like web onboarding?"""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    time.sleep(30 - time.time() % 30 + 1)
    m = TestClient(app, base_url="https://testserver")
    tok = m.post("/api/v1/auth/login", json={"email": "layla@mlro-test.local", "password": "A-strong-password-1"}).json()["token"]
    H = {"Authorization": f"Bearer {tok}"}
    r = m.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(cl._secret).now()}, headers=H); note("mobile mfa", "info", str(r.status_code))
    def create(ref):
        r = m.post("/api/v1/customers", json=dict(reference=ref, full_name="Ahmed Abd Al-Jaleel Al-Hasnawi", nationality="AE", birth_date="1975-03-12"), headers=H)
        return r.status_code, r.text[:260].replace("\n", " ")
    note("mobile create, fresh", "info", str(create("MS-001")))
    d.execute("UPDATE datasets SET last_refresh='2026-11-20T00:00:00+00:00'"); d.commit()
    note("mobile create, stale", "info", str(create("MS-002")))
    r = m.post("/api/v1/screen", json={"name": "Ahmed Abd Al-Jaleel Al-Hasnawi", "country": "AE", "birth_date": "1975-03-12"}, headers=H)
    j = r.json() if r.status_code == 200 else {}
    note("mobile /screen, stale", "info", f"{r.status_code} clear={j.get('clear')} hits={len(j.get('hits', []))} keys={sorted(j)} raw={r.text[:160] if r.status_code != 200 else ''}")
    r = m.get("/api/v1/datasets", headers=H); note("mobile /datasets, stale", "info", f"{r.status_code} {r.text[:500]}")
    j = m.get("/api/v1/dashboard", headers=H).json(); note("mobile /dashboard keys + staleness fields", "info", f"{sorted(j)} stale-ish={ {k: v for k, v in j.items() if 'stale' in k.lower() or 'fresh' in k.lower() or 'breach' in k.lower() or 'dataset' in k.lower()} }")
    json.dump(LOG, open(OUT / "log_mobstale28.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "mobstale28":
    mobstale28()

# ---------------------------------------------------------------- 2026-11-29 additions
def rescreen29():
    """Manual bulk rescreen (/admin/rescreen) with fresh vs 5-day-old lists: does the MLRO get told the result rests on stale data?"""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    onboard(cl, "RS-001", "Fatima Khan", birth_date="1985-02-03")
    onboard(cl, "RS-002", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12", nationality="AE")
    note("alerts before", "info", str(alert_ids(cl)))
    st, loc, b, pg = act(cl, "/admin/rescreen", follow="/admin"); note("rescreen, fresh", "info", f"{st} {loc} {b}")
    d.execute("UPDATE datasets SET last_refresh='2026-11-20T00:00:00+00:00'"); d.commit()
    st, loc, b, pg = act(cl, "/admin/rescreen", follow="/admin"); note("rescreen, stale", "info", f"{st} {loc} {b}")
    t = re.sub(r"\s+", " ", text(pg)); (OUT / "rescreen_stale_admin_page.txt").write_text(t)
    note("admin page after stale rescreen: staleness words", "info", str([w for w in ("breach", "stale", "24", "overdue", "past their refresh") if w in t.lower()]))
    rows = [tuple(x) for x in d.execute("select action,actor from audit_log where action like '%rescreen%' order by id")]
    note("audit rows for rescreen", "info", str(rows))
    json.dump(LOG, open(OUT / "log_rescreen29.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "rescreen29":
    rescreen29()

# ---------------------------------------------------------------- 2026-11-30 additions
def retention30():
    """Retention date lifecycle: close -> retention_until; reactivate; re-close; is the date shown to the MLRO and does it only ever extend?"""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    onboard(cl, "RT-001", "Fatima Khan", birth_date="1985-02-03")
    def ret(tag):
        r = d.execute("select status, exit_date, retention_until from customers where id=1").fetchone()
        note(f"retention {tag}", "info", str(tuple(r)))
    XRs = re.findall(r'<option value="([a-z_]+)"', cl.get("/customers/1").text); XR = next((x for x in XRs if x not in ("true_positive", "false_positive", "male", "female")), "str_filed"); note("exit reason used", "info", XR)
    ret("after onboard")
    t0 = re.sub(r"\s+", " ", text(cl.get("/customers/1"))); note("customer page mentions retention (open)", "info", str([m.group(0) for m in re.finditer(r".{50}[Rr]etain.{90}|.{50}[Rr]etention.{90}", t0)][:2]))
    st, loc, b, pg = act(cl, "/customers/1/close", follow="/customers/1", exit_reason=XR, exit_note="Client left"); note("close", "info", f"{st} {b}")
    ret("after close")
    t1 = re.sub(r"\s+", " ", text(cl.get("/customers/1"))); (OUT / "retention_closed_page.txt").write_text(t1)
    note("customer page mentions retention (closed)", "info", str([m.group(0) for m in re.finditer(r".{50}[Rr]etain.{90}|.{50}[Rr]etention.{90}|.{50}[Rr]etained.{90}", t1)][:3]))
    st, loc, b, pg = act(cl, "/customers/1/reactivate", follow="/customers/1", reason="Client returned"); note("reactivate", "info", f"{st} {b}")
    ret("after reactivate")
    d.execute("UPDATE customers SET exit_date='2026-06-01' WHERE id=1"); d.commit()
    st, loc, b, pg = act(cl, "/customers/1/close", follow="/customers/1", exit_reason=XR, exit_note="Left again"); note("close again", "info", f"{st} {b}")
    ret("after second close")
    r = cl.get("/customers.csv"); note("csv has retention column", "info", str("retention" in r.text.split("\n")[0].lower()) + " header=" + r.text.split("\n")[0][:200])
    ev = cl.get("/customers/1/evidence"); t = re.sub(r"\s+", " ", text(ev)); note("evidence pack mentions retention", "info", f"{ev.status_code} " + str([m.group(0) for m in re.finditer(r".{60}[Rr]etention.{120}|.{60}[Rr]etain.{120}", t)][:2]))
    json.dump(LOG, open(OUT / "log_retention30.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "retention30":
    retention30()

# ---------------------------------------------------------------- 2026-12-01 additions
def retext01():
    """Retention extension: a transaction dated after closure+... on a closed customer, a future-dated one, and a backdated one. Latest-of, extend-only, audited?"""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    onboard(cl, "RX-001", "Fatima Khan", birth_date="1985-02-03")
    XRs = re.findall(r'<option value="([a-z_]+)"', cl.get("/customers/1").text); XR = next((x for x in XRs if x not in ("true_positive", "false_positive", "male", "female")), "str_filed")
    def ret(tag):
        r = d.execute("select status, exit_date, retention_until from customers where id=1").fetchone(); note(f"retention {tag}", "info", str(tuple(r)))
    def audits():
        return [dict(x) for x in d.execute("select * from audit_log where action like 'retention%' order by id")]
    def txn(tag, when):
        st, loc, b, pg = act(cl, "/customers/1/transactions", follow="/customers/1", direction="inbound", method="cash", amount="1000", counterparty_name="Gulf Traders", counterparty_country="AE", occurred_at=when)
        note(f"txn {tag}", "info", f"{st} {b}"); ret("after " + tag)
    ret("onboard")
    txn("dated 2026-12-01 (today)", "2026-12-01")
    act(cl, "/customers/1/close", follow="/customers/1", exit_reason=XR, exit_note="left")
    ret("after close")
    txn("dated 2031-05-05 (future, on CLOSED customer)", "2031-05-05")
    txn("dated 2020-01-01 (backdated)", "2020-01-01")
    txn("dated 2099-01-01 (absurd future)", "2099-01-01")
    note("retention audit rows", "info", str(audits())[:900])
    t = re.sub(r"\s+", " ", text(cl.get("/customers/1"))); i = t.find("Records retained"); note("page text", "info", t[i:i+160])
    json.dump(LOG, open(OUT / "log_retext01.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "retext01":
    retext01()

# ---------------------------------------------------------------- 2026-12-02 additions
def retsub02():
    """Retention via finalised STR (web), and mobile transaction with future date on a closed customer."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    onboard(cl, "C-001", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1980-01-01", nationality="AE")
    def ret(tag):
        r = d.execute("select status, exit_date, retention_until from customers where id=1").fetchone(); note(f"retention {tag}", "info", str(tuple(r)))
    d.execute("UPDATE customers SET retention_until='2030-01-01' WHERE id=1"); d.commit()
    ret("forced to 2030-01-01 before STR")
    rid = stage10(cl, ids); ret("after STR draft, finalise refused"); stage11(cl, rid); ret("after STR finalised (web)")
    note("retention audit", "info", str([r["detail"] for r in d.execute("select detail from audit_log where action='retention.extended'")]))
    # mobile
    time.sleep(30 - time.time() % 30 + 1)
    m = TestClient(app, base_url="https://testserver")
    tok = m.post("/api/v1/auth/login", json={"email": "layla@mlro-test.local", "password": "A-strong-password-1"}).json()["token"]
    H = {"Authorization": f"Bearer {tok}"}
    m.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(cl._secret).now()}, headers=H)
    XRs = re.findall(r'<option value="([a-z_]+)"', cl.get("/customers/1").text); XR = next((x for x in XRs if x not in ("true_positive", "false_positive", "male", "female")), "str_filed")
    r = m.post("/api/v1/customers/1/close", json={"reason": XR, "note": "x"}, headers=H); note("mobile close", "info", f"{r.status_code} {r.text[:160]}")
    r = m.post("/api/v1/customers/1/transactions", json={"direction": "inbound", "method": "cash", "amount": 1000, "counterparty_name": "Gulf Traders", "counterparty_country": "AE", "occurred_at": "2099-01-01"}, headers=H)
    note("mobile txn 2099 on closed customer", "info", f"{r.status_code} {r.text[:200]}")
    ret("after mobile 2099 txn")
    json.dump(LOG, open(OUT / "log_retsub02.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "retsub02":
    retsub02()

# ---------------------------------------------------------------- 2026-12-03 additions
def mobret03():
    """Retention extension via MOBILE report finalisation, and a second finalise of the same report."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl); secret = cl._secret; d = connect(os.environ["AMLKIT_DB"])
    cl.post("/admin/org-profile", data={"org_address": "Office 12, Business Bay, Dubai", "reporting_person_name": "Layla MLRO", "reporting_person_title": "MLRO", "reporting_person_phone": "+971501234567", "goaml_entity_reference": "TEST-ORG-0001", "csrf_token": csrf(cl)})
    onboard(cl, "R-001", "Fatima Khan")
    d.execute("UPDATE customers SET retention_until='2030-01-01' WHERE id=1"); d.commit()
    def ret(tag):
        r = d.execute("select status, retention_until from customers where id=1").fetchone(); note(f"retention {tag}", "info", str(tuple(r)))
    ret("forced 2030-01-01")
    m = TestClient(app, base_url="https://testserver")
    t = m.post("/api/v1/auth/login", json={"email": "layla@mlro-test.local", "password": "A-strong-password-1"}).json()["token"]; H = {"Authorization": f"Bearer {t}"}
    time.sleep(30 - time.time() % 30 + 1); m.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(secret).now()}, headers=H)
    base = dict(customer_id=1, report_type="STR", reporting_entity_name="Grovisor Test DNFBP", entity_reference="TEST-ORG-0001", reporter_name="Layla MLRO", reporter_email="layla@mlro-test.local",
                first_name="Fatima", last_name="Khan", nationality="AE", birth_date="1985-02-03", gender="female", id_type="Passport", id_number="P1234567", amount=60000, transaction_type="cash_deposit",
                transaction_date="2026-11-01", source_account="AE070331234567890123456", destination_account="AE460090000000123456789", reason_description="Cash deposit inconsistent with profile.", action_taken="Escalated.", evidence_pack_attached=True)
    r = m.post("/api/v1/reports", json=base, headers=H); note("mobile save", "info", f"{r.status_code} {r.text[:160]}")
    rid = r.json().get("report_id")
    ret("after save (draft)")
    r = m.post(f"/api/v1/reports/{rid}/submit", headers=H); note("mobile finalise", "info", f"{r.status_code} {r.text[:260]}")
    ret("after mobile finalise")
    r = m.post(f"/api/v1/reports/{rid}/submit", headers=H); note("mobile finalise AGAIN", "info", f"{r.status_code} {r.text[:200]}")
    ret("after second finalise")
    note("retention audit rows", "info", str([x["detail"] for x in d.execute("select detail from audit_log where action='retention.extended'")]))
    r = m.post(f"/api/v1/reports", json={**base, "report_id": rid, "reason_description": "edited after finalise"}, headers=H); note("mobile re-save finalised report", "info", f"{r.status_code} {r.text[:200]}")
    json.dump(LOG, open(OUT / "log_mobret03.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "mobret03":
    mobret03()

# ---------------------------------------------------------------- 2026-12-04 additions
def whatsnew04():
    """What's new / changelog: unseen dot per operator, clears after viewing, unauth redirect, and how current the content is."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    dot = lambda c, p="/dashboard": "whatsnew-dot" in c.get(p).text.replace("&quot;", '"') and 'class="whatsnew-dot"' in c.get(p).text
    note("MLRO dot before viewing", "info", str(dot(cl)))
    r = cl.get("/changelog"); t = re.sub(r"\s+", " ", text(r)); (OUT / "changelog_page.txt").write_text(t)
    heads = re.findall(r"\b\d{1,2} (?:January|February|March|April|May|June|July|August|September|October|November|December) 20\d\d", t)
    note("changelog page", "info", f"{r.status_code} release headings={heads} words={len(t.split())}")
    note("MLRO dot after viewing", "info", str(dot(cl)))
    c2, st, loc = login("omar@mlro-test.local", "Officer-password-1")
    note("officer dot (never viewed)", "info", str(dot(c2)))
    r = c2.get("/changelog"); note("officer opens changelog", "info", str(r.status_code))
    note("officer dot after viewing", "info", str(dot(c2)))
    anon = TestClient(app, base_url="https://testserver")
    r = anon.get("/changelog", follow_redirects=False); note("anonymous /changelog", "info", f"{r.status_code} {r.headers.get('location')}")
    for k in ("country", "disclaimer", "retention", "UAE PASS", "four-eyes", "MFA", "trial"):
        note(f"changelog mentions '{k}'", "info", str(k.lower() in t.lower()))
    json.dump(LOG, open(OUT / "log_whatsnew04.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "whatsnew04":
    whatsnew04()

# ---------------------------------------------------------------- 2026-12-05 additions
def audit05():
    """Audit log view + CSV export: access by role, completeness, formula escaping, PII redaction, export self-audit, paging."""
    import csv, io
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    # generate varied audit activity incl. hostile / PII-bearing inputs
    s, loc, b, pg = onboard(cl, "AUD-1", "=HYPERLINK(\"http://evil.example\",\"x\")Test Person"); note("onboard formula-name customer", "info", f"{s} {loc} {b}")
    s, loc, b, pg = onboard(cl, "AUD-2", "Layla Test", purpose_of_relationship="contact layla.test@example.com EID 784-1980-1234567-1 passport: N1234567"); note("onboard PII-in-free-text customer", "info", f"{s} {loc} {b}")
    s, loc, b, pg = onboard(cl, "AUD-3", "Mohammed Ali Hassan Al-Rashid", birth_date="1968-01-01"); note("onboard sanctions-hit customer", "info", f"{s} {loc} {b}")
    c2, st, l2 = login("omar@mlro-test.local", "Officer-password-1")
    for u in ("/audit", "/audit/export"):
        r = c2.get(u, follow_redirects=False); note(f"officer GET {u}", "info", f"{r.status_code} {r.headers.get('location')}")
    anon = TestClient(app, base_url="https://testserver")
    for u in ("/audit", "/audit/export"):
        r = anon.get(u, follow_redirects=False); note(f"anonymous GET {u}", "info", f"{r.status_code} {r.headers.get('location')}")
    r = cl.get("/audit"); save("audit_page.html", r); t = text(r)
    note("MLRO /audit page", "info", f"{r.status_code} words={len(t.split())} rows~{len(re.findall('<tr', r.text))}")
    r = cl.get("/audit?page=2"); note("MLRO /audit?page=2", "info", f"{r.status_code} rows~{len(re.findall('<tr', r.text))}")
    r = cl.get("/audit?page=abc"); note("page=abc", "info", f"{r.status_code}")
    d = connect(os.environ["AMLKIT_DB"]); n_db = d.execute("select count(*) from audit_log").fetchone()[0]
    r = cl.get("/audit/export"); (OUT / "audit_log.csv").write_text(r.text, encoding="utf-8")
    rows = list(csv.reader(io.StringIO(r.text)))
    note("export", "info", f"{r.status_code} {r.headers.get('content-type')} {r.headers.get('content-disposition')} csv_rows={len(rows)-1} db_rows_before={n_db}")
    note("export header", "info", str(rows[0]))
    body = r.text
    note("formula cell escaped", "info", str([c for row in rows for c in row if "HYPERLINK" in c][:3]))
    note("raw email in export", "info", str("layla.test@example.com" in body))
    note("raw EID in export", "info", str("784-1980-1234567-1" in body))
    note("raw passport in export", "info", str("N1234567" in body))
    note("export.audit_csv row in export itself", "info", str(any(row[1] == "export.audit_csv" for row in rows[1:])))
    n_db2 = d.execute("select count(*) from audit_log").fetchone()[0]
    note("db rows after export", "info", str(n_db2))
    acts = sorted({row[1] for row in rows[1:]}); note("distinct actions", "info", str(acts))
    note("ordering (first,last ts)", "info", f"{rows[1][0]} .. {rows[-1][0]}")
    note("rows with empty user", "info", str(sum(1 for row in rows[1:] if not row[2])))
    r = cl.get("/audit/export?limit=5"); note("export ignores params", "info", str(len(list(csv.reader(io.StringIO(r.text)))) - 1))
    json.dump(LOG, open(OUT / "log_audit05.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "audit05":
    audit05()

def audit05b():
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    s, loc, b, pg = onboard(cl, "AUD-3", "Mohammed Ali Hassan Al-Rashid", birth_date="1968-01-01", nationality="IR"); note("onboard exact UN name", "info", f"{s} {loc} {b}")
    d = connect(os.environ["AMLKIT_DB"])
    note("screenings/alerts", "info", str(d.execute("select id,status from alerts").fetchall()) + str([tuple(x) for x in d.execute("select detail from audit_log where action='screening.run'")]))
    r = post(cl, f"/admin/operators/{ids[0]}/rename", name='=cmd|" /C calc"!A0'); note("rename operator to formula", "info", f"{r.status_code}")
    r = cl.get("/audit/export"); import csv, io
    rows = list(csv.reader(io.StringIO(r.text)))
    note("actor cells with cmd", "info", str([row[2] for row in rows if "cmd" in row[2]][:3]))
    json.dump(LOG, open(OUT / "log_audit05b.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "audit05b":
    audit05b()

def nat05():
    """Exact-name + exact-DOB sanctioned person with a different declared nationality / no nationality."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    cases = [("N-AE", "AE", "1968-01-01"), ("N-IR", "IR", "1968-01-01"), ("N-US", "US", "1968-01-01"), ("N-none", "", "1968-01-01"), ("N-AE-nodob", "AE", ""), ("N-AE-baddob", "AE", "1969-01-01")]
    d = connect(os.environ["AMLKIT_DB"])
    for ref, nat, dob in cases:
        s, loc, b, pg = onboard(cl, ref, "Mohammed Ali Hassan Al-Rashid", nationality=nat, birth_date=dob)
        n = d.execute("select count(*) from alerts").fetchone()[0]
        note(f"onboard {ref} nat={nat!r} dob={dob!r}", "info", f"{s} alerts_total={n} {b}")
    for ctry in ("AE", "IR", "US", ""):
        r = cl.get("/screen"); r = post(cl, "/screen", name="Mohammed Ali Hassan Al-Rashid", country=ctry, birth_date="1968-01-01")
        t = re.sub(r"\s+", " ", text(r if r.status_code == 200 else cl.get(r.headers.get("location", "/screen"))))
        note(f"/screen country={ctry!r}", "info", f"{r.status_code} match={'Al-Rashid' in t and ('MATCH' in t.upper() or 'score' in t.lower())} snippet={t[t.find('Result'):t.find('Result')+160] if 'Result' in t else t[:120]}")
    json.dump(LOG, open(OUT / "log_nat05.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "nat05":
    nat05()

def nat05b():
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    for ctry in ("AE", "IR", "US", ""):
        cl.get("/screen"); r = post(cl, "/screen", name="Mohammed Ali Hassan Al-Rashid", country=ctry, birth_date="1968-01-01")
        t = re.sub(r"\s+", " ", text(r)); save(f"screen_{ctry or 'none'}.html", r)
        note(f"/screen country={ctry!r}", "info", f"{r.status_code} no-match-text={'No match' in t or 'no match' in t.lower()} un-listed-shown={'UN Consolidated' in t} hits={re.findall(r'(\d+) (?:possible )?(?:match|hit)', t)[:2]}")
    json.dump(LOG, open(OUT / "log_nat05b.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "nat05b":
    nat05b()

# ---------------------------------------------------------------- 2026-12-06 additions
def policy06():
    """Policies page: upload/version/download, roles, validation, filename handling, audit."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
    def up(c, title, cat, fn, content=PDF, ctype="application/pdf"):
        cl_ = c; cl_.get("/policies")
        r = cl_.post("/policies/upload", data={"title": title, "category": cat, "csrf_token": csrf(cl_)}, files={"file": (fn, content, ctype)}, follow_redirects=False)
        loc = r.headers.get("location"); pg = cl_.get(loc) if loc else r
        return r.status_code, banner(pg.text), pg
    for label, args in [("v1", ("AML Policy", "AML_Policy", "aml.pdf")), ("v2 same title", ("AML Policy", "AML_Policy", "aml_v2.pdf")),
                        ("same title other category", ("AML Policy", "Other", "aml_o.pdf")),
                        ("invalid category", ("X", "Bogus", "x.pdf")), ("empty title", ("", "Other", "e.pdf")),
                        ("ext/content mismatch (txt as .pdf)", ("T", "Other", "t.pdf", b"hello plain text")),
                        ("exe renamed .pdf", ("T2", "Other", "t2.pdf", b"MZ\x90\x00"+b"0"*50)),
                        ("quote+CRLF filename", ("Hdr", "Other", 'a"b\r\nX-Evil: 1.pdf')),
                        ("uppercase .PDF", ("Up", "Other", "UP.PDF")),
                        ("html-title", ("<script>alert(1)</script>", "Other", "s.pdf")),
                        ("very long title", ("T"*500, "Other", "l.pdf"))]:
        s, b, pg = up(cl, *args); note(f"upload {label}", "info", f"{s} {b}")
    r = cl.get("/policies"); save("policies_page.html", r); t = re.sub(r"\s+", " ", text(r))
    note("page", "info", f"{r.status_code} versions={re.findall(r'[Vv]ersion \\d+|v\\d+', t)[:10]} raw-script-tag={'<script>alert(1)' in r.text}")
    dl = re.findall(r"/policies/(\d+)/download", r.text); note("download links", "info", str(dl))
    for i in dl[:3]:
        r = cl.get(f"/policies/{i}/download"); note(f"download {i}", "info", f"{r.status_code} {r.headers.get('content-type')} {r.headers.get('content-disposition')} bytes={len(r.content)}")
    r = cl.get("/policies/9999/download", follow_redirects=False); note("download missing id", "info", f"{r.status_code} {r.headers.get('location')} {r.text[:80]!r}")
    c2, st, l2 = login("omar@mlro-test.local", "Officer-password-1")
    s, b, pg = up(c2, "Officer try", "Other", "o.pdf"); note("officer upload", "info", f"{s} {b}")
    r = c2.get("/policies"); note("officer sees list", "info", f"{r.status_code} upload-form={'/policies/upload' in r.text}")
    if dl: r = c2.get(f"/policies/{dl[0]}/download"); note("officer download", "info", f"{r.status_code}")
    anon = TestClient(app, base_url="https://testserver")
    for u in ("/policies", f"/policies/{dl[0] if dl else 1}/download"):
        r = anon.get(u, follow_redirects=False); note(f"anon {u}", "info", f"{r.status_code} {r.headers.get('location')}")
    d = connect(os.environ["AMLKIT_DB"])
    note("audit policy rows", "info", str([(x[0], x[1][:90]) for x in d.execute("select action, coalesce(detail,'') from audit_log where action like 'policy%'")]))
    note("retention/expiry/review-date fields on page", "info", str([k for k in ("review", "expir", "approved", "effective", "next review") if k in t.lower()]))
    json.dump(LOG, open(OUT / "log_policy06.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "policy06":
    policy06()

# ---------------------------------------------------------------- 2026-12-07 additions
def iso07():
    """Tenant isolation of Policies, audit trail/export, rule-config, alerts.csv, alert panel across two orgs."""
    import csv, io
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
    cl.get("/policies")
    r = cl.post("/policies/upload", data={"title": "ORG1 SECRET POLICY", "category": "AML_Policy", "csrf_token": csrf(cl)}, files={"file": ("org1.pdf", PDF, "application/pdf")}, follow_redirects=False)
    note("org1 upload", "info", str(r.status_code))
    st, loc, b, pg = onboard(cl, "ISO-1", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12")
    cid = int(loc.rsplit("/", 1)[1])
    o = second_org_client()
    note("org2 signed in", "info", str(o.get("/dashboard", follow_redirects=False).status_code))
    r = o.get("/policies"); note("org2 /policies leaks title", "info", f"{r.status_code} {'ORG1 SECRET' in r.text}")
    for i in (1, 2):
        r = o.get(f"/policies/{i}/download", follow_redirects=False); note(f"org2 download org1 policy id {i}", "info", f"{r.status_code} bytes={len(r.content)} {r.headers.get('content-disposition')}")
    r = o.get("/audit"); note("org2 /audit leaks org1 rows", "info", f"{r.status_code} {'ISO-1' in r.text or 'Hasnawi' in r.text or 'ORG1 SECRET' in r.text or 'layla@' in r.text}")
    r = o.get("/audit/export"); rows = list(csv.reader(io.StringIO(r.text)))
    note("org2 export", "info", f"{r.status_code} rows={len(rows)-1} leaks={'ISO-1' in r.text or 'Hasnawi' in r.text or 'ORG1' in r.text or 'layla@mlro' in r.text}")
    r = o.get("/admin/rule-config"); note("org2 rule-config", "info", f"{r.status_code}")
    r = o.post("/admin/rule-config", data={"large_cash_threshold_aed": "99999", "csrf_token": csrf(o)}, follow_redirects=False)
    r1 = cl.get("/admin/rule-config"); note("org2 changed threshold; org1 value", "info", str(re.findall(r'name="large_cash_threshold_aed"[^>]*value="([^"]*)"', r1.text) or re.findall(r'value="([\d.]+)"', r1.text)[:2]))
    for p in (f"/customers/{cid}", f"/customers/{cid}/transactions", "/alerts/1/panel", "/alerts.csv", "/customers.csv", "/reports"):
        r = o.get(p, follow_redirects=False); note(f"org2 GET {p}", "info", f"{r.status_code} leaks={'Hasnawi' in r.text or 'HASNAWI' in r.text or 'ISO-1' in r.text}")
    r = o.post("/policies/upload", data={"title": "ORG2 P", "category": "Other", "csrf_token": csrf(o)}, files={"file": ("o2.pdf", PDF, "application/pdf")}, follow_redirects=False)
    r = cl.get("/policies"); note("org1 sees org2 policy", "info", str("ORG2 P" in r.text))
    json.dump(LOG, open(OUT / "log_iso07.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "iso07":
    iso07()

# ---------------------------------------------------------------- 2026-12-08 additions
def edit08():
    """Can an MLRO correct a customer's recorded details after onboarding?"""
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    s, loc, b, pg = onboard(cl, "EDT-1", "Mohamed Al Rashidd", nationality="AE", birth_date="1980-31-02" if False else "1980-02-03")
    note("onboard with typo name", "info", f"{s} {loc} {b}"); cid = int(loc.rsplit("/", 1)[1]); save("cust_page.html", pg)
    t = pg.text
    note("edit affordances on case file", "info", str([k for k in ("Edit", "Correct", "Update details", "Amend", "/edit", "/update") if k in t]))
    forms = sorted(set(re.findall(r'<form[^>]*action="([^"]+)"', t))); note("forms on case file", "info", str(forms))
    for meth in ("post", "put", "patch"):
        for u in (f"/customers/{cid}", f"/customers/{cid}/edit", f"/customers/{cid}/update"):
            r = getattr(cl, meth)(u, data={"full_name": "Mohamed Al Rashid", "csrf_token": csrf(cl)}, follow_redirects=False)
            note(f"{meth.upper()} {u}", "info", str(r.status_code))
    d = connect(os.environ["AMLKIT_DB"])
    # re-onboard with corrected name, same reference
    s2, l2, b2, p2 = onboard(cl, "EDT-1", "Mohamed Al Rashid", nationality="AE", birth_date="1980-02-03")
    note("re-onboard corrected name, same reference", "info", f"{s2} {l2} {b2}")
    s3, l3, b3, p3 = onboard(cl, "EDT-1b", "Mohamed Al Rashid", nationality="AE", birth_date="1980-02-03")
    note("re-onboard corrected name, new reference (dup warning?)", "info", f"{s3} {l3} {b3}")
    note("customers now", "info", str([tuple(x) for x in d.execute("select id,reference,full_name,status from customers")]))
    r = cl.get("/customers.csv"); note("csv rows", "info", str(r.text.count("\n") - 1))
    json.dump(LOG, open(OUT / "log_edit08.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "edit08":
    edit08()

# ---------------------------------------------------------------- 2026-12-09 additions
def console09():
    """Vendor/super-admin console: can ordinary MLROs reach it; when a super-admin views an org, can that org's MLRO see it?"""
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    st, loc, b, pg = onboard(cl, "CON-1", "Ahmed Abd Al-Jaleel Al-Hasnawi", birth_date="1975-03-12"); note("org1 onboard hit", "info", f"{st} {b}")
    o = second_org_client()
    paths = ["/console", "/console/org/1/alerts", "/console/org/1/customers", "/console/org/1/alerts?status=all"]
    for who, c in (("org1 MLRO", cl), ("org2 MLRO", o)):
        for p in paths:
            r = c.get(p, follow_redirects=False)
            note(f"{who} GET {p}", "info", f"{r.status_code} {r.headers.get('location')} leaks={'Hasnawi' in r.text or 'HASNAWI' in r.text or 'CON-1' in r.text}")
    anon = TestClient(app, base_url="https://testserver")
    r = anon.get("/console", follow_redirects=False); note("anon /console", "info", f"{r.status_code} {r.headers.get('location')}")
    d = connect(os.environ["AMLKIT_DB"])
    # local-only: promote org2's operator to super-admin directly in the throwaway DB (the /system route is off limits)
    d.execute("UPDATE operators SET super_admin=1 WHERE org_id=2"); d.commit()
    o2 = second_org_client2() if "second_org_client2" in globals() else o
    for p in paths:
        r = o.get(p, follow_redirects=False)
        note(f"org2 SUPER-ADMIN GET {p}", "info", f"{r.status_code} {r.headers.get('location')} shows_org1_data={'Hasnawi' in r.text or 'HASNAWI' in r.text or 'CON-1' in r.text}")
    r = cl.get("/audit"); t = text(r)
    note("org1 /audit shows the super-admin view?", "info", f"{'console.org' in t} actor-email-shown={'second' in t.lower() or 'org2' in t.lower()}")
    r = cl.get("/audit/export"); rows = [x for x in r.text.splitlines() if "console." in x]
    note("org1 export rows for console views", "info", str(rows[:3]))
    note("org2 own audit rows of console views", "info", str([tuple(x) for x in d.execute("select org_id,action,actor from audit_log where action like 'console.%'")]))
    json.dump(LOG, open(OUT / "log_console09.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "console09":
    console09()

# ---------------------------------------------------------------- 2026-12-10 additions
def cal10():
    """Compliance calendar: deadlines CRUD, overdue logic on the due date, completion, recurrence, isolation."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    H = lambda c: {"X-CSRF-Token": csrf(c)}
    today = datetime.date.today(); iso = lambda d: d.isoformat()
    def mk(c, title, due, rec="none"): return c.post("/compliance/deadlines", json={"title": title, "due_date": iso(due), "recurrence": rec}, headers=H(c))
    cl.get("/compliance/calendar")
    made = {}
    for k, d in (("yesterday", today - datetime.timedelta(1)), ("today", today), ("tomorrow", today + datetime.timedelta(1))):
        r = mk(cl, f"Due {k}", d, "annual"); made[k] = r.json().get("id"); note(f"create deadline due {k}", "info", f"{r.status_code} {r.text[:120]}")
    r = cl.get("/compliance/calendar"); save("calendar.html", r); t = r.text
    for k in made:
        i = t.find(f"Due {k}"); seg = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t[max(0, i-200):i+400])) if i >= 0 else ""
        note(f"calendar row 'Due {k}' overdue?", "info", str("overdue" in seg.lower()) + " | " + seg[:150])
    forms = sorted(set(re.findall(r'(?:action|hx-\w+|data-[\w-]*url|fetch\(["\'])=?["\']?([^"\' >]*(?:deadline|complete)[^"\' >]*)', t))); note("calendar actions", "info", str(forms))
    note("complete/done control on page", "info", str([k for k in ("Complete", "Done", "Mark", "completed") if k in t]))
    r = cl.patch(f"/compliance/deadlines/{made['today']}", json={"completed_at": "2026-12-10"}, headers=H(cl)); note("PATCH completed_at", "info", f"{r.status_code} completed_at={r.json().get('completed_at') if r.status_code==200 else r.text[:80]}")
    r = cl.patch(f"/compliance/deadlines/{made['today']}", json={"due_date": "2025-02-30"}, headers=H(cl)); note("PATCH impossible date", "info", f"{r.status_code} {r.text[:80]}")
    r = cl.patch(f"/compliance/deadlines/{made['today']}", json={"title": ""}, headers=H(cl)); note("PATCH empty title", "info", f"{r.status_code}")
    r = mk(cl, "x" * 3000, today); note("3000-char title", "info", str(r.status_code))
    r = cl.post("/compliance/deadlines", json={"title": "<img src=x onerror=1>", "due_date": iso(today)}, headers=H(cl)); r2 = cl.get("/compliance/calendar"); note("html title escaped", "info", f"{r.status_code} raw={'<img src=x' in r2.text}")
    d = connect(os.environ["AMLKIT_DB"])
    note("completed_at column / any writer", "info", str(d.execute("select count(*) from compliance_deadlines where completed_at is not null").fetchone()[0]))
    c2, st, l2 = login("omar@mlro-test.local", "Officer-password-1")
    r = c2.get("/compliance/calendar"); note("officer calendar", "info", str(r.status_code))
    r = c2.post("/compliance/deadlines", json={"title": "off", "due_date": iso(today)}, headers=H(c2)); note("officer create", "info", str(r.status_code))
    o = second_org_client()
    r = o.get("/compliance/deadlines"); note("org2 list leaks", "info", f"{r.status_code} {'Due today' in r.text}")
    r = o.patch(f"/compliance/deadlines/{made['today']}", json={"title": "hijack"}, headers=H(o)); note("org2 patch org1 deadline", "info", str(r.status_code))
    r = o.delete(f"/compliance/deadlines/{made['today']}", headers=H(o)); note("org2 delete org1 deadline", "info", str(r.status_code))
    r = cl.delete(f"/compliance/deadlines/{made['tomorrow']}", headers=H(cl)); note("MLRO delete", "info", str(r.status_code))
    note("audit rows", "info", str([x[0] for x in d.execute("select action from audit_log where action like 'compliance.%'")]))
    json.dump(LOG, open(OUT / "log_cal10.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "cal10":
    cal10()

# ---------------------------------------------------------------- 2026-12-11 additions
def notif11():
    """Which MLRO-relevant events raise an in-app notification?"""
    LOG.clear()
    cl = stage1(); ids = stage2(cl)
    d = connect(os.environ["AMLKIT_DB"])
    def counts(label):
        rows = d.execute("select o.name, n.kind, count(*) from notifications n join operators o on o.id=n.operator_id group by 1,2").fetchall()
        note(label, "info", str([tuple(r) for r in rows]) or "none")
    c2, st, l2 = login("omar@mlro-test.local", "Officer-password-1")
    counts("start")
    s, loc, b, pg = onboard(c2, "N-1", "Mohammed Ali Hassan Al-Rashid", nationality="IR", birth_date="1968-01-01"); note("officer onboards a hit", "info", f"{s} {b}")
    counts("after officer-onboarded hit")
    aid = alert_ids(cl)[0]
    st, loc, b, pg = act(c2, f"/alerts/{aid}/disposition", follow="/alerts", status="false_positive", reason_code="different_dob", narrative="Officer thinks DOB differs")
    note("officer proposes dismissal (four-eyes pending)", "info", f"{st} {b}")
    counts("after officer dismissal awaiting review")
    r = cl.get("/notifications"); t = re.sub(r"\s+", " ", text(r)); note("MLRO bell/page mentions awaiting review", "info", str("review" in t.lower()))
    r = cl.get("/notifications/unread-count"); note("MLRO unread count", "info", r.text)
    r = c2.get("/notifications/unread-count"); note("officer unread count", "info", r.text)
    st, loc, b, pg = act(cl, f"/alerts/{aid}/confirm", follow="/alerts", agree="no", narrative="Disagree; true match")
    note("MLRO disagrees with dismissal", "info", f"{st} {b}")
    counts("after MLRO disagreement")
    r = c2.get("/notifications"); note("officer sees the disagreement via bell?", "info", f"{r.status_code} items={len(re.findall('notification', r.text))}")
    st, loc, b, pg = act(cl, f"/alerts/{aid}/disposition", follow="/alerts", status="true_positive", reason_code="confirmed_match", narrative="Confirmed")
    note("MLRO marks true positive", "info", f"{st} {b}")
    counts("after true positive")
    n = d.execute("select count(*) from freeze_obligations").fetchone()[0] if d.execute("select name from sqlite_master where name='freeze_obligations'").fetchone() else "no table"
    note("freeze obligations created", "info", str(n))
    r = cl.get("/notifications"); save("notifications.html", r)
    r = cl.post("/notifications/read-all", data={"csrf_token": csrf(cl)}, follow_redirects=False); note("read-all", "info", f"{r.status_code}")
    r = cl.get("/notifications/unread-count"); note("unread after read-all", "info", r.text)
    json.dump(LOG, open(OUT / "log_notif11.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "notif11":
    notif11()

def esc11():
    LOG.clear()
    cl = stage1(); ids = stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    c2, st, l2 = login("omar@mlro-test.local", "Officer-password-1")
    onboard(c2, "E-1", "Mohammed Ali Hassan Al-Rashid", nationality="IR", birth_date="1968-01-01")
    aid = alert_ids(cl)[0]
    act(c2, f"/alerts/{aid}/disposition", follow="/alerts", status="false_positive", reason_code="different_dob", narrative="Officer thinks DOB differs")
    st, loc, b, pg = act(cl, f"/alerts/{aid}/confirm", follow="/alerts", agree="no", narrative="Disagree; this is the listed person")
    note("MLRO disagrees", "info", f"{st} {b}")
    r = cl.get("/alerts?status=all"); t = r.text; save("alerts_after_override.html", r)
    i = t.find(f'alert-{aid}'); seg = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t[i:i+3500]))
    note("alert card after override", "info", seg[:700])
    forms = re.findall(r'<form[^>]*action="([^"]+)"', t[i:i+6000]); note("actions offered on escalated alert", "info", str(forms))
    for status, rc in (("true_positive", "confirmed_match"), ("escalated", "insufficient_data"), ("false_positive", "different_dob")):
        st, loc, b, pg = act(cl, f"/alerts/{aid}/disposition", follow="/alerts", status=status, reason_code=rc, narrative="x")
        note(f"MLRO re-disposition -> {status}", "info", f"{st} {b}")
    note("status in DB", "info", str(tuple(d.execute("select status, reason_code from alerts where id=?", (aid,)).fetchone())))
    r = cl.get("/freeze-obligations"); note("freeze obligations page", "info", f"{r.status_code} " + re.sub(r"\s+", " ", text(r))[-300:])
    r = cl.get("/"); note("dashboard mentions escalated/freeze", "info", str(re.findall(r"(?i)[^.]{0,60}(?:escalat|freeze)[^.]{0,60}", text(r))[:4]))
    json.dump(LOG, open(OUT / "log_esc11.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "esc11":
    esc11()

# ---------------------------------------------------------------- 2026-12-12 additions
def mobfz12():
    """FZ1 re-check on the mobile API: override of a staged false-positive on a UN hit."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    onboard(cl, "M-1", "Mohammed Ali Hassan Al-Rashid", nationality="IR", birth_date="1968-01-01")
    aid = alert_ids(cl)[0]
    mo = TestClient(app, base_url="https://testserver")
    r = mo.post("/api/v1/auth/login", json={"email": "omar@mlro-test.local", "password": "Officer-password-1"}); Ho = {"Authorization": f"Bearer {r.json()['token']}"}
    r = mo.post(f"/api/v1/alerts/{aid}/disposition", headers=Ho, json={"status": "false_positive", "reason_code": "different_dob", "narrative": "officer: DOB differs"}); note("mobile officer proposes dismissal", "info", f"{r.status_code} {r.text[:220]}")
    mm = TestClient(app, base_url="https://testserver")
    r = mm.post("/api/v1/auth/login", json={"email": "layla@mlro-test.local", "password": "A-strong-password-1"}); Hm = {"Authorization": f"Bearer {r.json()['token']}"}
    time.sleep(30 - time.time() % 30 + 1)
    r = mm.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(cl._secret).now()}, headers=Hm); note("mobile MLRO mfa", "info", str(r.status_code))
    r = mm.get("/api/v1/review-queue", headers=Hm); note("review queue", "info", f"{r.status_code} {r.text[:200]}")
    r = mm.post(f"/api/v1/alerts/{aid}/confirm", headers=Hm, json={"agree": False, "narrative": "Disagree: this is the listed person"}); note("mobile MLRO overrides", "info", f"{r.status_code} {r.text[:400]}")
    for status, rc in (("true_positive", "confirmed_match"), ("escalated", "insufficient_data")):
        r = mm.post(f"/api/v1/alerts/{aid}/disposition", headers=Hm, json={"status": status, "reason_code": rc, "narrative": "x"}); note(f"mobile re-disposition {status}", "info", f"{r.status_code} {r.text[:160]}")
    r = mm.get(f"/api/v1/alerts/{aid}", headers=Hm); note("mobile alert detail", "info", f"{r.status_code} {r.text[:300]}")
    paths = [p for p in app.openapi()["paths"] if "freeze" in p.lower()]; note("API paths mentioning freeze", "info", str(paths))
    note("freeze obligations rows", "info", str(d.execute("select count(*) from freeze_obligations").fetchone()[0]))
    json.dump(LOG, open(OUT / "log_mobfz12.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "mobfz12":
    mobfz12()

# ---------------------------------------------------------------- 2026-12-13 additions
def ai13():
    """AI STR narrative drafting endpoint: access, isolation, degraded state, audit, what is sent."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    for k in ("GEMINI_API_KEY", "AMLKIT_GEMINI_BACKEND", "GOOGLE_CLOUD_PROJECT", "AMLKIT_VERTEX_PROJECT"): os.environ.pop(k, None)
    s, loc, b, pg = onboard(cl, "AI-1", "Mohammed Ali Hassan Al-Rashid", nationality="IR", birth_date="1968-01-01"); cid = int(loc.rsplit("/", 1)[1])
    cl.post(f"/customers/{cid}/notes", data={"csrf_token": csrf(cl), "body": "Spoke to client Mr Rashid on +971501112222 re source of funds; do NOT tell him about STR"}, follow_redirects=False)
    post_ = lambda c, **kw: c.post("/api/ai/draft-narrative", data={"csrf_token": csrf(c), **kw}, follow_redirects=False)
    r = post_(cl, customer_id=str(cid)); note("MLRO draft, no key configured", "info", f"{r.status_code} {r.text[:200]}")
    r = post_(cl, customer_id=str(cid), include_notes="true"); note("MLRO draft include_notes", "info", f"{r.status_code} {r.text[:120]}")
    r = post_(cl, customer_id="9999"); note("unknown customer", "info", f"{r.status_code} {r.text[:80]}")
    r = cl.post("/api/ai/draft-narrative", data={"customer_id": str(cid), "csrf_token": "bad"}, follow_redirects=False); note("bad csrf", "info", f"{r.status_code}")
    anon = TestClient(app, base_url="https://testserver"); r = anon.post("/api/ai/draft-narrative", data={"customer_id": str(cid)}, follow_redirects=False); note("anonymous", "info", f"{r.status_code}")
    c2, st, l2 = login("omar@mlro-test.local", "Officer-password-1"); c2.get("/customers")
    r = post_(c2, customer_id=str(cid)); note("officer draft", "info", f"{r.status_code} {r.text[:100]}")
    o = second_org_client(); r = post_(o, customer_id=str(cid)); note("org2 draft for org1 customer", "info", f"{r.status_code}")
    note("audit rows for AI drafts", "info", str(d.execute("select count(*) from audit_log where action like '%ai%' or action like '%draft%' or action like '%narrative%'").fetchone()[0]))
    r = cl.get("/reports/build?customer_id=%d" % cid); t = r.text; note("report builder uses AI button?", "info", f"{r.status_code} ai-button={'draft-narrative' in t or 'AI' in t} advisory-shown={'AI-GENERATED' in t}")
    import inspect, amlkit.ai.gemini as g
    note("what is sent: fields in prompt", "info", str(sorted(set(re.findall(r"customer\.get\('(\w+)'", inspect.getsource(g.draft_str_narrative))))) + " + matched_name,score,status per alert; notes author/body if include_notes")
    json.dump(LOG, open(OUT / "log_ai13.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "ai13":
    ai13()

def ai13b():
    LOG.clear()
    cl = stage1(); ids = stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    os.environ.pop("GEMINI_API_KEY", None)
    s, loc, b, pg = onboard(cl, "AI-1", "Layla Test"); cid = int(loc.rsplit("/", 1)[1])
    cl.post("/api/ai/draft-narrative", data={"customer_id": str(cid), "csrf_token": csrf(cl)})
    note("audit actions overall", "info", str(sorted({x[0] for x in d.execute("select action from audit_log")})))
    r = cl.get(f"/reports/build?customer_id={cid}"); t = r.text; save("report_build.html", r)
    note("builder page", "info", f"{r.status_code} draft-narrative-ref={'draft-narrative' in t} 'AI-GENERATED'={'AI-GENERATED' in t.upper()} 'Draft with AI'={'with AI' in t}")
    note("builder js/refs", "info", str(re.findall(r"[^\"'<>\s]*(?:ai|AI)[^\"'<>\s]{0,30}", t)[:8]))
    json.dump(LOG, open(OUT / "log_ai13b.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "ai13b":
    ai13b()

# ---------------------------------------------------------------- 2026-12-14 additions
def leaver14():
    """Leaver: deactivating an officer who owns alerts and a staged proposal."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    oid = d.execute("select id from operators where email='omar@mlro-test.local'").fetchone()[0]
    c2, st, l2 = login("omar@mlro-test.local", "Officer-password-1")
    onboard(cl, "L-1", "Mohammed Ali Hassan Al-Rashid", nationality="IR", birth_date="1968-01-01")
    onboard(cl, "L-2", "Viktor Petrovich Sokolov", nationality="RU", birth_date="1971-06-30")
    a1, a2 = alert_ids(cl)[:2]
    st, loc, b, pg = act(cl, f"/alerts/{a1}/assign", follow="/alerts", operator="Omar Officer"); note("assign alert 1 to Omar", "info", f"{st} {b}")
    st, loc, b, pg = act(c2, f"/alerts/{a2}/disposition", follow="/alerts", status="false_positive", reason_code="different_dob", narrative="officer proposal"); note("Omar proposes dismissal on alert 2", "info", f"{st} {b}")
    st, loc, b, pg = act(cl, f"/admin/operators/{oid}/deactivate", follow="/admin"); note("MLRO deactivates Omar", "info", f"{st} {b}")
    r = c2.get("/dashboard", follow_redirects=False); note("Omar's old session", "info", f"{r.status_code} {r.headers.get('location')}")
    r = cl.get("/alerts?status=open"); t = re.sub(r"\s+", " ", text(r))
    note("queue still shows 'Omar Officer' as assignee", "info", str("Omar Officer" in t))
    note("any 'inactive/left' marker next to the assignee", "info", str(bool(re.search(r"Omar Officer[^.]{0,40}(inactive|deactivated|left|disabled)", t, re.I))))
    st, loc, b, pg = act(cl, f"/alerts/{a1}/assign", follow="/alerts", operator="Omar Officer"); note("assign another alert to the deactivated officer", "info", f"{st} {b}")
    r = cl.get("/alerts"); sel = re.findall(r'<option[^>]*value="([^"]*)"[^>]*>', r.text); note("assignee choices offered", "info", str(sel[:8]))
    st, loc, b, pg = act(cl, f"/alerts/{a2}/confirm", follow="/alerts", agree="yes", narrative=""); note("MLRO confirms the leaver's staged proposal", "info", f"{st} {b}")
    note("alert 2 final state", "info", str(tuple(d.execute("select status, reason_code from alerts where id=?", (a2,)).fetchone())))
    r = cl.get("/admin"); t = re.sub(r"\s+", " ", text(r)); note("admin shows open work for the leaver?", "info", str(bool(re.search(r"(open|assigned|pending)[^.]{0,30}Omar|Omar[^.]{0,60}(open|assigned|pending)", t, re.I))))
    json.dump(LOG, open(OUT / "log_leaver14.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "leaver14":
    leaver14()

# ---------------------------------------------------------------- 2026-12-15 additions
def react15():
    """Reactivating a leaver: old password, sessions, assignments, audit, who can do it."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    oid = d.execute("select id from operators where email='omar@mlro-test.local'").fetchone()[0]
    onboard(cl, "R-1", "Mohammed Ali Hassan Al-Rashid", nationality="IR", birth_date="1968-01-01"); a1 = alert_ids(cl)[0]
    act(cl, f"/alerts/{a1}/assign", follow="/alerts", operator="Omar Officer")
    c_old, st, loc = login("omar@mlro-test.local", "Officer-password-1"); note("Omar logs in before leaving", "info", f"{st} {loc}")
    act(cl, f"/admin/operators/{oid}/deactivate", follow="/admin")
    c, st, loc = login("omar@mlro-test.local", "Officer-password-1"); note("deactivated Omar tries to log in", "info", f"{st} {loc}")
    r = post(c, "/login", email="omar@mlro-test.local", password="Officer-password-1"); note("login POST while deactivated (message)", "info", f"{r.status_code} {banner(c.get('/login').text)} {re.sub(chr(10),' ',r.text[:0])}")
    st, loc, b, pg = act(cl, f"/admin/operators/{oid}/reactivate", follow="/admin"); note("MLRO reactivates Omar", "info", f"{st} {b}")
    c2, st, loc = login("omar@mlro-test.local", "Officer-password-1"); note("Omar logs in with the OLD password", "info", f"{st} {loc}")
    r = c_old.get("/dashboard", follow_redirects=False); note("pre-deactivation session still dead", "info", f"{r.status_code} {r.headers.get('location')}")
    row = d.execute("select must_change_password from operators where id=?", (oid,)).fetchone() if "must_change_password" in [x[1] for x in d.execute("pragma table_info(operators)")] else None
    note("forced password change flag after reactivation", "info", str(tuple(row) if row else "no such column"))
    r = c2.get("/alerts"); note("Omar's old assignment visible again", "info", str("Omar Officer" in text(r)))
    note("audit rows", "info", str([x[0] for x in d.execute("select action from audit_log where action like 'operator.%activ%'")]))
    c3, st, loc = login("omar@mlro-test.local", "Officer-password-1")
    r = post(c3, f"/admin/operators/{oid}/deactivate"); note("officer tries to deactivate", "info", f"{r.status_code}")
    json.dump(LOG, open(OUT / "log_react15.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "react15":
    react15()

# ---------------------------------------------------------------- 2026-12-16 additions
def txn16():
    """KYT alert disposition on the mobile API: who can close, re-open, overwrite."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    onboard(cl, "T-1", "Karim Test Trader", nationality="AE", birth_date="1980-02-02")
    cid = d.execute("select id from customers order by id desc limit 1").fetchone()[0]
    mo = TestClient(app, base_url="https://testserver")
    r = mo.post("/api/v1/auth/login", json={"email": "omar@mlro-test.local", "password": "Officer-password-1"}); Ho = {"Authorization": f"Bearer {r.json()['token']}"}
    for i, (amt, ctry) in enumerate([(70000, "AE"), (65000, "AE"), (40000, "IR"), (9500, "AE"), (9400, "AE"), (9300, "AE")]):
        r = mo.post(f"/api/v1/customers/{cid}/transactions", headers=Ho, json={"direction": "in", "method": "cash", "amount": amt, "currency": "AED", "amount_aed": amt, "counterparty_name": "Cpty", "counterparty_country": ctry, "occurred_at": "2026-12-%02d" % (10 + i)})
        note(f"txn {amt} {ctry}", "info", f"{r.status_code} {r.text[:200]}")
    r = mo.get("/api/v1/transaction-alerts", headers=Ho); al = r.json().get("transaction_alerts", []); note("open KYT alerts", "info", f"{r.status_code} n={len(al)} " + json.dumps([{k: a.get(k) for k in ('id','rule_key','severity')} for a in al])[:500])
    if not al: json.dump(LOG, open(OUT / "log_txn16.json", "w"), indent=1); return
    a0 = al[0]["id"]
    r = mo.post(f"/api/v1/transaction-alerts/{a0}/disposition", headers=Ho, json={"status": "true_positive", "note": ""}); note("officer true_positive, empty note", "info", f"{r.status_code} {r.text[:120]}")
    r = mo.post(f"/api/v1/transaction-alerts/{a0}/disposition", headers=Ho, json={"status": "false_positive", "note": "Customer sold a vehicle, receipt seen"}); note("officer flips closed TP to FP", "info", f"{r.status_code} {r.text[:120]}")
    row = d.execute("select status,disposition,dispositioned_by from transaction_alerts where id=?", (a0,)).fetchone(); note("alert row after flip", "info", str(tuple(row)))
    n = d.execute("select count(*) from audit_log where action='transaction_alert.disposition'").fetchone()[0]; note("audit rows for alert dispositions", "info", str(n))
    if len(al) > 1:
        a1 = al[1]["id"]
        r = mo.post(f"/api/v1/transaction-alerts/{a1}/disposition", headers=Ho, json={"status": "false_positive", "note": "ok ok ok ok ok"}); note("officer closes 2nd alert FP w/ 14-char filler note", "info", f"{r.status_code} {r.text[:120]}")
    r = mo.post(f"/api/v1/transaction-alerts/{a0}/disposition", headers=Ho, json={"status": "escalated", "note": "x"}); note("invalid status", "info", f"{r.status_code} {r.text[:120]}")
    paths = [p for p in app.openapi()["paths"] if "transaction" in p.lower() and ("report" in p.lower() or "str" in p.lower())]; note("any link from KYT alert to STR/report", "info", str(paths))
    web = cl.get("/transactions"); note("web KYT page", "info", f"{web.status_code}")
    json.dump(LOG, open(OUT / "log_txn16.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "txn16":
    txn16()

# ---------------------------------------------------------------- 2026-12-17 additions
def doc17():
    """Customer evidence documents on the mobile API: types, mislabeling, downloads, tenancy."""
    import io, base64
    LOG.clear()
    cl = stage1(); ids = stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    onboard(cl, "D-1", "Sara Document Test", nationality="AE", birth_date="1985-05-05")
    cid = d.execute("select id from customers order by id desc limit 1").fetchone()[0]
    mo = TestClient(app, base_url="https://testserver")
    r = mo.post("/api/v1/auth/login", json={"email": "omar@mlro-test.local", "password": "Officer-password-1"}); Ho = {"Authorization": f"Bearer {r.json()['token']}"}
    png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")
    pdf = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
    def up(fn, data, ct, doc_type="passport", cust=cid, cl_=mo, H=Ho):
        return cl_.post(f"/api/v1/customers/{cust}/documents", params={"doc_type": doc_type}, headers=H, files={"file": (fn, data, ct)})
    r = up("passport.png", png, "image/png"); note("upload png as passport", "info", f"{r.status_code} {r.text[:160]}"); d1 = r.json().get("document_id")
    r = up("passport.png", png, "image/png"); note("same file uploaded twice", "info", f"{r.status_code} dup_warning={'duplicate' in r.text.lower()}")
    r = up("licence.pdf", pdf, "application/pdf", "trade_licence"); note("upload pdf trade_licence", "info", f"{r.status_code} {r.text[:120]}")
    r = up("licence.docx", b"PK\x03\x04" + b"0" * 100, "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "trade_licence"); note("upload docx", "info", f"{r.status_code} {r.text[:160]}")
    r = up("scan.png", pdf, "image/png"); note("pdf bytes named .png", "info", f"{r.status_code} {r.text[:160]}")
    r = up("x.pdf", pdf, "application/pdf", "<script>alert(1)</script>"); note("arbitrary doc_type", "info", f"{r.status_code} {r.text[:120]}")
    r = up("big.pdf", pdf + b"0" * (11 * 1024 * 1024), "application/pdf"); note("11 MB pdf", "info", f"{r.status_code} {r.text[:160]}")
    r = mo.get(f"/api/v1/customers/{cid}/documents", headers=Ho); note("list docs", "info", f"{r.status_code} n={len(r.json().get('documents', []))} keys={list((r.json().get('documents') or [{}])[0].keys())}")
    n0 = d.execute("select count(*) from audit_log where action like 'document.%'").fetchone()[0]
    r = mo.get(f"/api/v1/customers/{cid}/documents/{d1}", headers=Ho); note("download doc", "info", f"{r.status_code} ct={r.headers.get('content-type')} cd={r.headers.get('content-disposition')} nosniff={r.headers.get('x-content-type-options')}")
    n1 = d.execute("select count(*) from audit_log where action like 'document.%'").fetchone()[0]; note("download audited?", "info", f"before={n0} after={n1}")
    # web side
    r = cl.get(f"/customers/{cid}"); t = text(r); note("web case file mentions documents", "info", f"{r.status_code} " + re.sub(r"\s+", " ", t[t.lower().find('document'):][:200]))
    # delete / replace routes
    dp = [p for p in app.openapi()["paths"] if "document" in p.lower()]; note("document paths", "info", str(dp))
    # tenancy
    o = second_org_client(); 
    try:
        ro = o.get(f"/customers/{cid}/documents/{d1}", follow_redirects=False); note("other org web download", "info", f"{ro.status_code}")
    except Exception as e: note("other org web download", "info", f"err {e}")
    # close customer then upload
    r = mo.post(f"/api/v1/customers/{cid}/close", headers=Ho, json={"reason": "str_filed", "note": "closing for test"}); note("close customer", "info", f"{r.status_code} {r.text[:120]}")
    r = up("late.png", png, "image/png"); note("upload to closed customer", "info", f"{r.status_code} {r.text[:120]}")
    json.dump(LOG, open(OUT / "log_doc17.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "doc17":
    doc17()

# ---------------------------------------------------------------- 2026-12-18 additions
def sig18():
    """Case notes and typed signatures on the mobile API: who can sign for whom, tamper-evidence, edits."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    onboard(cl, "S-1", "Nadia Signer Test", nationality="AE", birth_date="1990-03-03")
    cid = d.execute("select id from customers order by id desc limit 1").fetchone()[0]
    mo = TestClient(app, base_url="https://testserver")
    r = mo.post("/api/v1/auth/login", json={"email": "omar@mlro-test.local", "password": "Officer-password-1"}); Ho = {"Authorization": f"Bearer {r.json()['token']}"}
    r = mo.post(f"/api/v1/customers/{cid}/notes", headers=Ho, json={"body": "Called customer, source of funds explained"}); note("note", "info", f"{r.status_code} {r.text[:80]}")
    r = mo.post(f"/api/v1/customers/{cid}/notes", headers=Ho, json={"body": "   "}); note("blank note", "info", f"{r.status_code} {r.text[:100]}")
    r = mo.post(f"/api/v1/customers/{cid}/notes", headers=Ho, json={"body": "x" * 200000}); note("200k note", "info", f"{r.status_code} {r.text[:100]}")
    S = lambda **k: mo.post(f"/api/v1/customers/{cid}/signatures", headers=Ho, json=k)
    r = S(purpose="cdd_declaration", statement="I confirm the information is true.", signer_name="Nadia Signer Test"); note("signature by customer name", "info", f"{r.status_code} {r.text[:80]}")
    r = S(purpose="cdd_declaration", statement="I confirm the information is true.", signer_name="Someone Else Entirely", signer_role="customer"); note("signature, signer name != customer, role customer", "info", f"{r.status_code} {r.text[:80]}")
    r = S(purpose="cdd_declaration", statement="I confirm the information is true.", signer_name="Nadia Signer Test"); note("identical signature again", "info", f"{r.status_code} {r.text[:80]}")
    r = S(purpose="x", statement="y", signer_name="z", signer_role="President of Mars"); note("free-text role", "info", f"{r.status_code}")
    rows = d.execute("select signer_name,signer_role,signed_by,ip_address,substr(content_hash,1,10) h from signatures order by id").fetchall(); note("signature rows", "info", json.dumps([tuple(x) for x in rows]))
    # DB-level tamper test
    for tbl, sql in (("signatures", "update signatures set signer_name='Forged' where id=1"), ("case_notes", "update case_notes set body='edited' where id=1")):
        try:
            d.execute(sql); d.commit(); note(f"direct UPDATE {tbl}", "info", "ALLOWED")
        except Exception as e: note(f"direct UPDATE {tbl}", "info", f"blocked: {str(e)[:60]}")
    # content hash verification
    import hashlib
    row = d.execute("select purpose,statement,signer_name,content_hash from signatures where id=1").fetchone()
    exp = hashlib.sha256("\x1f".join([row[0], row[1], row[2]]).encode()).hexdigest(); note("stored hash matches recompute after tamper", "info", str(exp == row[3]))
    # visibility
    r = mo.get(f"/api/v1/customers/{cid}", headers=Ho); j = r.json(); note("customer detail keys", "info", f"{r.status_code} sig_in_detail={'signatures' in json.dumps(j)} notes_in_detail={'notes' in json.dumps(j)}")
    r = cl.get(f"/customers/{cid}"); t = text(r); note("web page shows signatures/notes", "info", f"sig={'ignature' in t} note={'source of funds' in t}")
    paths = [p for p in app.openapi()["paths"] if "signature" in p.lower() or "note" in p.lower()]; note("note/signature routes", "info", str(paths))
    json.dump(LOG, open(OUT / "log_sig18.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "sig18":
    sig18()

# ---------------------------------------------------------------- 2026-12-19 additions
def thr19():
    """Org alert threshold + MLRO password reset of another operator (mobile admin API)."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    mo = TestClient(app, base_url="https://testserver")
    r = mo.post("/api/v1/auth/login", json={"email": "omar@mlro-test.local", "password": "Officer-password-1"}); Ho = {"Authorization": f"Bearer {r.json()['token']}"}
    oldtok = Ho["Authorization"]
    r = mo.post("/api/v1/admin/threshold", headers=Ho, json={"threshold": 0.9}); note("officer sets threshold", "info", f"{r.status_code}")
    mm = TestClient(app, base_url="https://testserver")
    r = mm.post("/api/v1/auth/login", json={"email": "layla@mlro-test.local", "password": "A-strong-password-1"}); Hm = {"Authorization": f"Bearer {r.json()['token']}"}
    time.sleep(30 - time.time() % 30 + 1)
    r = mm.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(cl._secret).now()}, headers=Hm); note("mlro mfa", "info", str(r.status_code))
    r = mm.get("/api/v1/admin", headers=Hm); j = r.json(); note("admin view", "info", f"{r.status_code} threshold={j.get('threshold')} default={j.get('default_threshold')}")
    for v in (0.0, 0.3, 0.5, 0.999, 1.0, 1.5, -1):
        r = mm.post("/api/v1/admin/threshold", headers=Hm, json={"threshold": v}); note(f"set threshold {v}", "info", f"{r.status_code} {r.text[:90]}")
    # effect: borderline name screening at low and high threshold
    r = mm.post("/api/v1/admin/threshold", headers=Hm, json={"threshold": 1.0}); 
    r = mm.post("/api/v1/screen", headers=Hm, json={"name": "Mohammed Ali Al-Rashid", "country": "", "birth_date": ""}); note("screen near-miss name at threshold 1.0", "info", f"{r.status_code} {r.text[:200]}")
    r = mm.post("/api/v1/admin/threshold", headers=Hm, json={"threshold": None}); note("reset to default", "info", f"{r.status_code} {r.text[:60]}")
    n = d.execute("select action,count(*) from audit_log where action like 'org.threshold%' group by action").fetchall(); note("audit rows for threshold", "info", str([tuple(x) for x in n]))
    note("threshold audit details", "info", str([tuple(x) for x in d.execute("select detail from audit_log where action='org.threshold_set' order by id").fetchall()]))
    # password reset of officer
    r = mm.post("/api/v1/admin/operators/2/reset-password", headers=Hm, json={"new_password": "short"}); note("reset weak pw", "info", f"{r.status_code} {r.text[:100]}")
    oid = d.execute("select id from operators where email='omar@mlro-test.local'").fetchone()[0]
    r = mm.post(f"/api/v1/admin/operators/{oid}/reset-password", headers=Hm, json={"new_password": "Brand-new-Pass-77"}); note("MLRO resets officer pw", "info", f"{r.status_code}")
    r = mo.get("/api/v1/auth/me", headers={"Authorization": oldtok}); note("officer's old mobile token after reset", "info", f"{r.status_code}")
    o2 = TestClient(app, base_url="https://testserver")
    r = o2.post("/login", data={"email": "omar@mlro-test.local", "password": "Officer-password-1"}, follow_redirects=False); note("old pw login", "info", f"{r.status_code} {r.headers.get('location')}")
    r = o2.post("/api/v1/auth/login", json={"email": "omar@mlro-test.local", "password": "Brand-new-Pass-77"}); note("new pw login (known to MLRO)", "info", f"{r.status_code}")
    r = mm.post(f"/api/v1/admin/operators/{oid}/reset-password", headers=Hm, json={"new_password": "A-strong-password-1"}); note("MLRO sets officer pw to the MLRO's own pw", "info", f"{r.status_code}")
    row = d.execute("select action,detail from audit_log where action='operator.password_reset' order by id desc limit 1").fetchone(); note("reset audit row", "info", str(tuple(row)))
    json.dump(LOG, open(OUT / "log_thr19.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "thr19":
    thr19()

# ---------------------------------------------------------------- 2026-12-20 additions
def thr20():
    """TH4 follow-up: a near-miss customer onboarded at threshold 1.0, then threshold restored; rescreen behaviour."""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    st, loc, b, pg = act(cl, "/admin/threshold", follow="/admin", threshold="1.0"); note("web: set threshold 1.0", "info", f"{st} {b}")
    t = re.sub(r"\s+", " ", text(cl.get("/admin"))); note("admin page shows non-default warning?", "info", str([w for w in ("weaker", "warning", "default", "1.0") if w in t.lower()]))
    r = cl.get("/"); t0 = re.sub(r"\s+", " ", text(r)); note("dashboard mentions threshold", "info", str("threshold" in t0.lower()))
    onboard(cl, "TH-1", "Mohammed Ali Al-Rashid", nationality="IR", birth_date="1968-01-01")
    note("alerts at 1.0 for near-miss name", "info", str(alert_ids(cl)))
    cust = d.execute("select id, risk_level from customers order by id desc limit 1").fetchone(); note("customer row", "info", str(tuple(cust)))
    st, loc, b, pg = act(cl, "/admin/threshold", follow="/admin", threshold=""); note("web: reset threshold", "info", f"{st} {b}")
    note("audit rows after web reset", "info", str([tuple(x) for x in d.execute("select action,detail from audit_log where action like 'org.threshold%'")]))
    note("alerts right after restoring default (no rescreen)", "info", str(alert_ids(cl)))
    st, loc, b, pg = act(cl, "/admin/rescreen", follow="/admin"); note("manual rescreen at default", "info", f"{st} {b}")
    note("alerts after manual rescreen", "info", str(alert_ids(cl)))
    json.dump(LOG, open(OUT / "log_thr20.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "thr20":
    thr20()

# ---------------------------------------------------------------- 2026-12-21 additions
def dng21():
    """Risk downgrade controls: officer lowers a high-risk customer's rating on mobile; reason quality; periodic-review path; PEP."""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    onboard(cl, "R-1", "Rami High Risk Trader", nationality="AE", birth_date="1979-04-04", sector="real_estate")
    cid = d.execute("select id from customers order by id desc limit 1").fetchone()[0]
    mo = TestClient(app, base_url="https://testserver")
    r = mo.post("/api/v1/auth/login", json={"email": "omar@mlro-test.local", "password": "Officer-password-1"}); Ho = {"Authorization": f"Bearer {r.json()['token']}"}
    rs = mo.get("/api/v1/risk/ruleset", headers=Ho); note("ruleset", "info", f"{rs.status_code} {rs.text[:500]}")
    P = lambda **k: mo.patch(f"/api/v1/customers/{cid}/risk-factors", headers=Ho, json=k)
    r = P(jurisdiction_tier="fatf_greylist", cash_level="predominantly_cash", sector="money_exchange"); note("officer raises risk", "info", f"{r.status_code} {r.text[:200]}")
    first = d.execute("select rating,score from risk_assessments where customer_id=? order by id desc limit 1", (cid,)).fetchone(); note("rating now", "info", str(tuple(first)))
    r = P(jurisdiction_tier="standard", cash_level="non_cash", sector="professional_services"); note("officer lowers all factors, no reason", "info", f"{r.status_code} {r.text[:160]}")
    r = P(jurisdiction_tier="standard", cash_level="non_cash", sector="professional_services", reason="aaaaaaaaaa"); note("lowers with 10-char filler reason", "info", f"{r.status_code} {r.text[:200]}")
    last = d.execute("select rating,score from risk_assessments where customer_id=? order by id desc limit 1", (cid,)).fetchone(); note("rating after", "info", str(tuple(last)))
    a = d.execute("select detail from audit_log where action='customer.risk_factors_changed' order by id desc limit 1").fetchone(); note("audit of downgrade", "info", str(a[0])[:300] if a else "none")
    # periodic review path as officer
    r = mo.post(f"/api/v1/customers/{cid}/periodic-review", headers=Ho, json={"outcome": "no_change", "note": "reviewed", "new_risk_rating": "low"}); note("officer periodic review sets low", "info", f"{r.status_code} {r.text[:200]}")
    r = mo.post(f"/api/v1/customers/{cid}/periodic-review", headers=Ho, json={"outcome": "no_change", "note": "reviewed ok", "new_risk_rating": "high"}); note("officer periodic review sets high", "info", f"{r.status_code} {r.text[:200]}")
    # is there any approval step for a downgrade
    n = d.execute("select count(*) from audit_log where action like '%approv%'").fetchone()[0]; note("approval-type audit rows", "info", str(n))
    # PEP customer downgrade
    onboard(cl, "R-2", "Hassan Rouhani Test", nationality="IR", birth_date="1948-11-12", sector="real_estate")
    pid = d.execute("select id from customers order by id desc limit 1").fetchone()[0]
    pr = d.execute("select rating,score,factors from risk_assessments where customer_id=? order by id desc limit 1", (pid,)).fetchone(); note("PEP rating", "info", str(tuple(pr))[:300])
    r = mo.patch(f"/api/v1/customers/{pid}/risk-factors", headers=Ho, json={"jurisdiction_tier": "standard", "cash_level": "non_cash", "sector": "professional_services", "reason": "customer moved, reviewed"}); note("officer lowers PEP factors", "info", f"{r.status_code} {r.text[:200]}")
    pr2 = d.execute("select rating,score from risk_assessments where customer_id=? order by id desc limit 1", (pid,)).fetchone(); note("PEP rating after", "info", str(tuple(pr2)))
    json.dump(LOG, open(OUT / "log_dng21.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "dng21":
    dng21()

# ---------------------------------------------------------------- 2026-12-22 additions
def csv22():
    """CSV formula injection across every export: hostile names, assignee, counterparty."""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    evil = ['=HYPERLINK("http://evil.example/x","click")', '+1+1', '-2+3', '@SUM(1+1)', '\t=1+1', '\r=1+1', ' =1+1', '=cmd|\' /C calc\'!A0']
    for i, nm in enumerate(evil):
        onboard(cl, f"E-{i}", nm, nationality="AE", birth_date="1990-01-01")
    n = d.execute("select count(*) from customers").fetchone()[0]; note("customers created with hostile names", "info", f"{n}/{len(evil)}")
    names = [r[0] for r in d.execute("select full_name from customers order by id")]; note("stored names", "info", json.dumps(names)[:400])
    paths = [p for p in app.openapi()["paths"] if "csv" in p.lower() or "export" in p.lower()]; note("csv/export paths", "info", str(paths))
    mo = TestClient(app, base_url="https://testserver")
    r = mo.post("/api/v1/auth/login", json={"email": "omar@mlro-test.local", "password": "Officer-password-1"}); Ho = {"Authorization": f"Bearer {r.json()['token']}"}
    def check(label, resp):
        body = resp.text; rows = body.splitlines()
        bad = [x for x in rows if re.search(r'(^|,)"?[=+\-@\t\r]', x) and not re.search(r"(^|,)\"?'", x)]
        note(f"{label}", "info", f"{resp.status_code} lines={len(rows)} unescaped_formula_cells={len(bad)} sample={bad[:2]}")
    check("mobile customers.csv", mo.get("/api/v1/customers.csv", headers=Ho))
    check("web customers.csv", cl.get("/customers.csv")) if "/customers.csv" in paths else None
    for p in paths:
        if p.startswith("/api/v1") or "{" in p: continue
        try: check(f"web {p}", cl.get(p))
        except Exception as e: note(f"web {p}", "info", f"err {e}")
    # assignee + counterparty + alert caption paths
    aids = alert_ids(cl); note("alerts", "info", str(aids))
    cid = d.execute("select id from customers limit 1").fetchone()[0]
    mo2 = mo.post(f"/api/v1/customers/{cid}/transactions", headers=Ho, json={"direction": "in", "method": "cash", "amount": 90000, "currency": "AED", "amount_aed": 90000, "counterparty_name": "=1+1", "counterparty_country": "AE", "occurred_at": "2026-12-10"}); note("txn with hostile counterparty", "info", f"{mo2.status_code}")
    json.dump(LOG, open(OUT / "log_csv22.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "csv22":
    csv22()

def csv22b():
    """Show raw first lines of the customers CSV, and the assign free-text path on an alert."""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    onboard(cl, "E-0", '=HYPERLINK("http://evil.example/x","click")', nationality="AE", birth_date="1990-01-01")
    onboard(cl, "A-1", "Ahmed Abd Al-Jaleel Al-Hasnawi", nationality="AE", birth_date="1975-03-12")
    aid = alert_ids(cl)[0]
    mo = TestClient(app, base_url="https://testserver")
    r = mo.post("/api/v1/auth/login", json={"email": "omar@mlro-test.local", "password": "Officer-password-1"}); Ho = {"Authorization": f"Bearer {r.json()['token']}"}
    note("customers.csv", "info", mo.get("/api/v1/customers.csv", headers=Ho).text[:400].replace("\n", " | "))
    r = mo.post(f"/api/v1/alerts/{aid}/assign", headers=Ho, json={"operator": '=HYPERLINK("http://evil.example","x")'}); note("assign hostile string", "info", f"{r.status_code} {r.text[:100]}")
    r = mo.post(f"/api/v1/alerts/{aid}/assign", headers=Ho, json={"operator": ' @SUM(1)'}); note("assign leading space + @", "info", f"{r.status_code}")
    t = mo.get("/api/v1/alerts.csv", headers=Ho).text; note("alerts.csv", "info", t[:500].replace("\n", " | "))
    json.dump(LOG, open(OUT / "log_csv22b.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "csv22b":
    csv22b()

# ---------------------------------------------------------------- 2026-12-23 additions
def mob23():
    """Mobile sign-in: MFA-locked token, wrong-code lockout, logout revoke, login error wording (enumeration), concurrent tokens."""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    onboard(cl, "M-1", "Mobile Auth Test", nationality="AE", birth_date="1990-01-01")
    mm = TestClient(app, base_url="https://testserver")
    def login(email, pw): return mm.post("/api/v1/auth/login", json={"email": email, "password": pw})
    r1 = login("layla@mlro-test.local", "wrong-password-1"); r2 = login("nobody@mlro-test.local", "wrong-password-1"); r3 = login("omar@mlro-test.local", "wrong-password-1")
    note("wrong pw (real MLRO) / unknown email / wrong pw (real officer)", "info", f"{r1.status_code} {r1.text[:80]} | {r2.status_code} {r2.text[:80]} | {r3.status_code} {r3.text[:80]}")
    r = login("layla@mlro-test.local", "A-strong-password-1"); j = r.json(); note("MLRO login body", "info", f"{r.status_code} keys={list(j.keys())} mfa={ {k: j[k] for k in j if 'mfa' in k.lower()} }")
    H = {"Authorization": f"Bearer {j['token']}"}
    for p in ("/api/v1/customers", "/api/v1/alerts", "/api/v1/customers.csv", "/api/v1/audit", "/api/v1/admin", "/api/v1/auth/me"):
        rr = mm.get(p, headers=H); note(f"locked MLRO token GET {p}", "info", f"{rr.status_code} {rr.text[:70]}")
    # wrong codes -> lockout
    out = []
    for i in range(7):
        rr = mm.post("/api/v1/auth/mfa/verify", json={"code": "000000"}, headers=H); out.append(rr.status_code)
    note("7 wrong TOTP codes (limiter off in driver)", "info", str(out))
    right = mm.post("/api/v1/auth/mfa/verify", json={"code": pyotp.TOTP(cl._secret).now()}, headers=H); note("correct code after lockout", "info", f"{right.status_code} {right.text[:100]}")
    aud = [tuple(x) for x in d.execute("select action,count(*) from audit_log where action like '%mfa%' group by action")]; note("mfa audit rows", "info", str(aud))
    # officer: no MFA
    ro = login("omar@mlro-test.local", "Officer-password-1"); Ho = {"Authorization": f"Bearer {ro.json()['token']}"}
    note("officer reads customers without MFA", "info", f"{mm.get('/api/v1/customers', headers=Ho).status_code}")
    # logout revokes; second concurrent token
    ro2 = login("omar@mlro-test.local", "Officer-password-1"); Ho2 = {"Authorization": f"Bearer {ro2.json()['token']}"}
    lo = mm.post("/api/v1/auth/logout", headers=Ho); note("logout token 1", "info", f"{lo.status_code}")
    note("token 1 after logout / token 2 still live", "info", f"{mm.get('/api/v1/auth/me', headers=Ho).status_code} / {mm.get('/api/v1/auth/me', headers=Ho2).status_code}")
    n = d.execute("select count(*) from sessions where revoked_at is null").fetchone()[0]; note("live session rows", "info", str(n))
    row = d.execute("select created_at, expires_at from sessions order by id desc limit 1").fetchone(); note("session lifetime", "info", f"{row[0]} -> {row[1]}")
    json.dump(LOG, open(OUT / "log_mob23.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "mob23":
    mob23()

# ---------------------------------------------------------------- 2026-12-24 additions
def lock24():
    """Password lockout: can a stranger lock an MLRO out; what does the user see; who can unlock; audit and mail."""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    atk = TestClient(app, base_url="https://testserver")
    atk.get("/login")
    msgs = []
    for i in range(10):
        r = post(atk, "/login", email="layla@mlro-test.local", password=f"guess-number-{i}-xx")
        loc = r.headers.get("location"); body = text(atk.get(loc)) if loc else text(r)
        msgs.append((i + 1, r.status_code, re.sub(r"\s+", " ", body[body.lower().find("sign"):][:0]) or banner(r) if False else ""))
        if i in (0, 6, 7, 8, 9):
            note(f"attacker attempt {i+1}", "info", f"{r.status_code} loc={loc} page={re.sub(chr(10), ' ', body[:0])}{[w for w in ('incorrect','locked','too many','try again','unlock') if w in body.lower()]}")
    row = d.execute("select failed_login_count, locked_until from operators where email='layla@mlro-test.local'").fetchone(); note("operator row", "info", str(tuple(row)))
    # the real MLRO now signs in with the right password
    me = TestClient(app, base_url="https://testserver"); me.get("/login")
    r = post(me, "/login", email="layla@mlro-test.local", password="A-strong-password-1"); loc = r.headers.get("location"); body = text(me.get(loc)) if loc else text(r)
    note("real MLRO, correct password, during lock", "info", f"{r.status_code} loc={loc} words={[w for w in ('incorrect','locked','too many','try again','unlock','minutes') if w in body.lower()]}")
    # what the other MLRO / admin page shows
    ev = [tuple(x) for x in d.execute("select event, detail from auth_events order by id desc limit 3")] if d.execute("select name from sqlite_master where name='auth_events'").fetchone() else None; note("auth events (last 3)", "info", str(ev))
    ad = [tuple(x) for x in d.execute("select action,object_type from audit_log where action like '%lock%' or action like '%login%' order by id desc limit 5")]; note("audit rows about lock/login", "info", str(ad))
    unl = d.execute("select count(*) from unlock_tokens").fetchone()[0]; note("unlock tokens issued", "info", str(unl))
    # second MLRO unlocks
    m2 = login(cl.__class__ and None, None, None) if False else None
    json.dump(LOG, open(OUT / "log_lock24.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "lock24":
    lock24()

def lock24b():
    """Enumeration check: attempt 8 against a real account vs an unknown email; exact wording."""
    LOG.clear()
    cl = stage1(); stage2(cl)
    for label, em in (("real", "layla@mlro-test.local"), ("unknown", "ghost@mlro-test.local")):
        c = TestClient(app, base_url="https://testserver"); c.get("/login")
        for i in range(9):
            r = post(c, "/login", email=em, password=f"guess-{i}-xxxxxx")
            if i in (0, 7, 8):
                b = re.sub(r"\s+", " ", text(r)); k = b.lower().find("incorrect") if "incorrect" in b.lower() else b.lower().find("locked")
                note(f"{label} attempt {i+1}", "info", b[max(k-10, 0):k+230])
    json.dump(LOG, open(OUT / "log_lock24b.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "lock24b":
    lock24b()

# ---------------------------------------------------------------- 2026-12-25 additions
def fb25():
    """In-app feedback widget: who can submit/read, escaping, size cap, PII in the CSV, tenant scope, audit."""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    om = login("omar@mlro-test.local", "Officer-password-1") if False else None
    omar = TestClient(app, base_url="https://testserver"); omar.get("/login")
    r = post(omar, "/login", email="omar@mlro-test.local", password="Officer-password-1"); note("officer login", "info", str(r.status_code))
    def fb(c, page, msg):
        return c.post("/feedback", data={"page": page, "message": msg, "csrf_token": csrf(c)}, follow_redirects=False)
    r = fb(omar, "/customers/1", "Customer Fatima Khan (EID 784-1985-1234567-1) passport 'X1234567' was wrongly flagged"); note("officer submits feedback with customer PII", "info", f"{r.status_code} {r.text[:80]}")
    r = fb(omar, "/x", '<script>alert(1)</script><img src=x onerror=alert(2)>'); note("script in message", "info", f"{r.status_code}")
    r = fb(omar, '"><script>alert(3)</script>', "page field xss"); note("script in page field", "info", f"{r.status_code}")
    r = fb(omar, "/x", "x" * 5001); note("5001 chars", "info", f"{r.status_code} {r.text[:80]}")
    r = fb(omar, "/x", "=HYPERLINK(\"http://evil\",\"x\")"); note("formula message", "info", f"{r.status_code}")
    r = omar.get("/admin/feedback", follow_redirects=False); note("officer opens /admin/feedback", "info", f"{r.status_code} {r.headers.get('location')}")
    r = omar.get("/admin/feedback/export", follow_redirects=False); note("officer exports feedback", "info", f"{r.status_code}")
    pg = cl.get("/admin/feedback"); t = pg.text
    note("MLRO view: raw script tag present unescaped", "info", f"{pg.status_code} raw_script={'<script>alert(1)' in t} raw_img={'<img src=x' in t} raw_page_script={'<script>alert(3)' in t} escaped={'&lt;script&gt;' in t}")
    note("MLRO view shows author and page", "info", str(("Omar" in t, "/customers/1" in t)))
    note("PII visible in view", "info", str(("784-1985-1234567-1" in t, "X1234567" in t)))
    ex = cl.get("/admin/feedback/export"); note("export PII redacted?", "info", f"{ex.status_code} eid_in_csv={'784-1985-1234567-1' in ex.text} passport_in_csv={'X1234567' in ex.text} formula_escaped={chr(39)+'=HYPERLINK' in ex.text}")
    o = second_org_client(); r = o.get("/admin/feedback"); note("other org sees feedback", "info", f"{r.status_code} leak={'Fatima' in r.text}")
    r = TestClient(app, base_url="https://testserver").post("/feedback", data={"page": "/", "message": "anon"}, follow_redirects=False); note("anonymous submit", "info", f"{r.status_code}")
    a = d.execute("select detail from audit_log where action='feedback.submit' order by id desc limit 1").fetchone(); note("audit detail", "info", str(a[0]) if a else "none")
    json.dump(LOG, open(OUT / "log_fb25.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "fb25":
    fb25()

def fb25b():
    """Feedback CSV redaction with a Luhn-valid Emirates ID and several passport/email wordings."""
    LOG.clear()
    cl = stage1(); stage2(cl)
    omar = TestClient(app, base_url="https://testserver"); omar.get("/login")
    post(omar, "/login", email="omar@mlro-test.local", password="Officer-password-1")
    msgs = ["EID 784-1985-1234567-3 flagged", "EID 784198512345673 flagged", "passport X1234567 wrong", "passport no: X1234567 wrong", "Passport Number X1234567 wrong", "passport 'X1234567' wrong", "my passport is X1234567", "mail me fatima.khan@example.com", "IBAN AE070331234567890123456", "phone +971 50 123 4567"]
    for m in msgs:
        omar.post("/feedback", data={"page": "/c", "message": m, "csrf_token": csrf(omar)})
    ex = cl.get("/admin/feedback/export").text
    pg = text(cl.get("/admin/feedback"))
    for m, tok in zip(msgs, ("784-1985-1234567-3", "784198512345673", "X1234567", "X1234567", "X1234567", "X1234567", "X1234567", "fatima.khan@example.com", "AE070331234567890123456", "50 123 4567")):
        note(m, "info", f"csv_leaks={tok in ex} page_shows={tok in pg}")
    json.dump(LOG, open(OUT / "log_fb25b.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "fb25b":
    fb25b()

# ---------------------------------------------------------------- 2026-12-26 additions
def apply26():
    """Public /apply quotation form: validation, consent, header injection, echo escaping, honeypot, storage."""
    import importlib
    LOG.clear()
    cl = stage1(); d = connect(os.environ["AMLKIT_DB"])
    from amlkit.cases import applications as apps
    anon = TestClient(app, base_url="https://testserver"); r = anon.get("/apply"); note("GET /apply", "info", f"{r.status_code}")
    base = dict(applicant_type=apps.APPLICANT_TYPES[0][0] if isinstance(apps.APPLICANT_TYPES[0], (tuple, list)) else apps.APPLICANT_TYPES[0], org_name="Test Firm LLC", category=apps.CATEGORIES[0] if isinstance(apps.CATEGORIES[0], str) else apps.CATEGORIES[0][0], jurisdiction=apps.JURISDICTIONS[0] if isinstance(apps.JURISDICTIONS[0], str) else apps.JURISDICTIONS[0][0], contact_name="Sam Applicant", job_title="MLRO", email="sam@example.com", phone="+971 50 123 4567", team_size=apps.TEAM_SIZES[0], customers_per_year=apps.CUSTOMERS_PER_YEAR[0], screenings_per_month=apps.SCREENINGS_PER_MONTH[0], message="hello", consent="on")
    def sub(**ov):
        data = dict(base); data.update(ov); data["csrf_token"] = csrf(anon)
        return anon.post("/apply", data=data, follow_redirects=False)
    r = sub(); note("valid", "info", f"{r.status_code} {r.headers.get('location')}")
    r = sub(consent=""); note("no consent", "info", f"{r.status_code} consent_error={'tick the box' in r.text}")
    r = sub(contact_name="Sam\r\nBcc: victim@example.com", email="sam@example.com\r\nBcc: victim@example.com"); note("CRLF in name/email", "info", f"{r.status_code} {r.headers.get('location')}")
    r = sub(message='<script>alert(1)</script>' + "x" * 5000, contact_name='"><img src=x onerror=alert(2)>', email="bad"); note("xss echo on error page", "info", f"{r.status_code} raw_script={'<script>alert(1)' in r.text} raw_img={'<img src=x onerror' in r.text}")
    r = sub(company_website="http://spam.example"); note("honeypot", "info", f"{r.status_code} {r.headers.get('location')}")
    r = anon.post("/apply", data={"applicant_type": "x"}, follow_redirects=False); note("no CSRF token", "info", f"{r.status_code} csrf_msg={'csrf' in r.text.lower() or 'token' in r.text.lower()}")
    rows = d.execute("select id, contact_name, email, length(message) m, consent_version, consent_at is not null c, email_delivery from applications order by id").fetchall(); note("stored applications", "info", json.dumps([tuple(x) for x in rows]))
    ev = [tuple(x) for x in d.execute("select event, detail from auth_log where event like 'application%' order by id desc limit 3")] if d.execute("select name from sqlite_master where name='auth_log'").fetchone() else None; note("auth_log rows", "info", str(ev))
    # can a tenant MLRO see applications?
    for p in ("/console", "/admin/applications", "/applications"):
        rr = cl.get(p, follow_redirects=False); note(f"MLRO opens {p}", "info", f"{rr.status_code}")
    json.dump(LOG, open(OUT / "log_apply26.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "apply26":
    apply26()

# ---------------------------------------------------------------- 2026-12-27 additions
def sla27():
    """Alert ageing / SLA breach KPI: do pending_review and old alerts count; do web pages and mobile summary agree."""
    LOG.clear()
    cl = stage1(); ids = stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    from amlkit import queries
    for ref, nm, kw in [("C-001", "Ahmed Abd Al-Jaleel Al-Hasnawi", {}), ("C-002", "Mohammed Ali Hassan Al-Rashid", {"nationality": "IR", "birth_date": "1968-01-01"}), ("C-004", "Viktor Petrovich Sokolov", {"nationality": "RU"}), ("C-005", "Ahmad Abdul Jalil Hasnawi", {"nationality": "AE", "birth_date": "1975-03-12"}), ("C-006", "Hassan Rouhani Test", {"nationality": "IR"})]:
        st, loc, b, pg = onboard(cl, ref, nm, **kw); note(f"onboard {ref}", "info", f"{st} open_now={alert_ids(cl)}")
    open_ids = alert_ids(cl); note("open alert ids", "info", str(open_ids))
    if len(open_ids) < 2:
        json.dump(LOG, open(OUT / "log_sla27.json", "w"), indent=1); return
    # MLRO proposes dismissal of one alert -> pending_review
    act(cl, f"/alerts/{open_ids[0]}/disposition", follow="/alerts", status="false_positive", reason_code="different_dob", narrative="DOB differs from list entry")
    pend = alert_ids(cl, "pending_review"); note("pending_review ids", "info", str(pend))
    org = d.execute("select org_id from alerts limit 1").fetchone()[0]
    old = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=45)).isoformat()
    openl = alert_ids(cl)
    targets = [("open", openl[0])] + [("pending_review", p) for p in pend[:1]]
    for st, i in targets:
        d.execute("update alerts set created_at=? where id=?", (old, i))
    d.commit(); note("backdated 45 days", "info", str(targets))
    k = queries.dashboard_kpis(d, org); note("dashboard_kpis", "info", json.dumps(k))
    cutoff = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=30)).isoformat()
    n_open = d.execute("select count(*) from alerts where org_id=? and status='open' and created_at<?", (org, cutoff)).fetchone()[0]
    n_pend = d.execute("select count(*) from alerts where org_id=? and status='pending_review' and created_at<?", (org, cutoff)).fetchone()[0]
    note("alerts older than 30 days", "info", f"open={n_open} pending_review={n_pend} kpi_sla_breaches={k['sla_breaches']}")
    for pth in ("/", "/dashboard", "/alerts", "/alerts?status=pending_review"):
        r = cl.get(pth, follow_redirects=True); t = text(r)
        hit = re.findall(r"[^.]{0,50}(?:SLA|breach|overdue|days old|older than)[^.]{0,50}", t, re.I)[:3]
        note(f"web {pth}", "info", f"{r.status_code} sla_text={hit}")
    t = text(cl.get("/alerts?status=pending_review")); note("pending_review page age text", "info", str(re.findall(r"\b4[45]\s?(?:d|days)\b", t)[:3]))
    m = TestClient(app, base_url="https://testserver")
    r = m.post("/api/v1/auth/login", json={"email": "omar@mlro-test.local", "password": "Officer-password-1"}); note("mobile login officer", "info", f"{r.status_code}")
    H = {"Authorization": "Bearer " + r.json()["token"]}
    s_ = m.get("/api/v1/alerts/summary", headers=H); note("mobile /alerts/summary", "info", f"{s_.status_code} {s_.text[:300]}")
    q = m.get("/api/v1/alerts?status=open", headers=H); note("mobile /alerts open", "info", f"{q.status_code} {q.text[:200]}")
    json.dump(LOG, open(OUT / "log_sla27.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "sla27":
    sla27()

# ---------------------------------------------------------------- 2026-12-28 additions
def note28():
    """Web case notes: escaping, size, who can add, cross-tenant, closed customer, edit/delete, audit content."""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    st, loc, b, pg = onboard(cl, "N-1", "Note Test Customer"); cid = int(loc.rsplit("/", 1)[1]); note("customer", "info", f"{st} {loc}")
    def add(c, body, cust=cid):
        return c.post(f"/customers/{cust}/notes", data={"body": body, "csrf_token": csrf(c)}, follow_redirects=False)
    omar = TestClient(app, base_url="https://testserver"); omar.get("/login"); post(omar, "/login", email="omar@mlro-test.local", password="Officer-password-1")
    r = add(omar, "Officer note: SoW verified via payslip"); note("officer adds note", "info", f"{r.status_code}")
    r = add(cl, "<script>alert(1)</script><img src=x onerror=alert(2)>"); note("script in note", "info", f"{r.status_code}")
    t = cl.get(f"/customers/{cid}").text; note("note rendering", "info", f"raw_script={'<script>alert(1)' in t} raw_img={'<img src=x onerror' in t} escaped={'&lt;script&gt;' in t}")
    r = add(cl, "x" * 200000); note("200k-char note", "info", f"{r.status_code} stored={d.execute('select max(length(body)) from case_notes').fetchone()[0]}")
    r = add(cl, "   "); note("blank note", "info", f"{r.status_code} {r.headers.get('location')}")
    r = add(cl, "=HYPERLINK(\"http://evil\",\"x\")"); note("formula note", "info", f"{r.status_code}")
    o = second_org_client(); r = add(o, "cross-tenant note", cust=cid); note("other org writes to our customer", "info", f"{r.status_code} {r.headers.get('location')} stored_for_other={d.execute('select count(*) from case_notes where body like ?', ('cross-tenant%',)).fetchone()[0]}")
    r = TestClient(app, base_url="https://testserver").post(f"/customers/{cid}/notes", data={"body": "anon"}, follow_redirects=False); note("anonymous", "info", f"{r.status_code} {r.headers.get('location')}")
    r = cl.post(f"/customers/{cid}/notes", data={"body": "no csrf"}, follow_redirects=False); note("no CSRF", "info", f"{r.status_code} {r.headers.get('location')}")
    for p in ("edit", "delete"):
        rr = cl.post(f"/customers/{cid}/notes/1/{p}", data={"body": "x", "csrf_token": csrf(cl)}, follow_redirects=False); note(f"note {p} route", "info", f"{rr.status_code}")
    d.execute("update customers set status='closed' where id=?", (cid,)); d.commit()
    r = add(cl, "note after close"); note("note on closed customer", "info", f"{r.status_code} {r.headers.get('location')} stored={d.execute('select count(*) from case_notes where body=?', ('note after close',)).fetchone()[0]}")
    a = d.execute("select detail from audit_log where action='case_note.add' order by id desc limit 1").fetchone(); note("audit detail", "info", str(a[0])[:200] if a else "none")
    try:
        d.execute("update case_notes set body='tampered' where id=1"); d.commit(); note("direct UPDATE of a note in DB", "info", "allowed (no trigger)")
    except Exception as e:
        note("direct UPDATE of a note in DB", "info", f"blocked: {e}")
    ex = cl.get("/customers/%d/export" % cid, follow_redirects=False); note("customer export route", "info", f"{ex.status_code}")
    json.dump(LOG, open(OUT / "log_note28.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "note28":
    note28()

def note28b():
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    st, loc, b, pg = onboard(cl, "N-1", "Note Test Customer"); cid = int(loc.rsplit("/", 1)[1])
    r = cl.post(f"/customers/{cid}/notes", data={"body": "no csrf"}, follow_redirects=True); note("no-CSRF note", "info", f"{r.status_code} stored={d.execute('select count(*) from case_notes where body=?', ('no csrf',)).fetchone()[0]} banner={banner(r.text)}")
    r = cl.post(f"/customers/{cid}/notes", data={"body": "   ", "csrf_token": csrf(cl)}, follow_redirects=True); note("blank note", "info", f"banner={banner(r.text)}")
    r = cl.post(f"/customers/{cid}/notes", data={"body": "x" * 200000, "csrf_token": csrf(cl)}, follow_redirects=True); note("200k note page", "info", f"{r.status_code} page_bytes={len(r.content)} banner={banner(r.text)}")
    o = second_org_client(); r = o.post(f"/customers/{cid}/notes", data={"body": "cross", "csrf_token": csrf(o)}, follow_redirects=True); note("cross-tenant", "info", f"{r.status_code} banner={banner(r.text)}")
    d.execute("update customers set status='closed' where id=?", (cid,)); d.commit()
    r = cl.post(f"/customers/{cid}/notes", data={"body": "after close", "csrf_token": csrf(cl)}, follow_redirects=True); note("closed customer note", "info", f"banner={banner(r.text)}")
    json.dump(LOG, open(OUT / "log_note28b.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "note28b":
    note28b()

# ---------------------------------------------------------------- 2026-12-29 additions
def ubo29():
    """Web UBO add on a legal customer: sanctions screening of the UBO, 25% flag, totals, control types, edit/delete, tenant."""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    st, loc, b, pg = onboard(cl, "L-1", "Gulf Trading LLC", customer_type="legal", nationality="AE", birth_date=""); note("legal customer", "info", f"{st} {loc} {b}")
    cid = int(loc.rsplit("/", 1)[1]) if loc else 1
    def ubo(c, name, pct, ct="ownership", cust=cid):
        r = c.post(f"/customers/{cust}/ubo", data={"person_name": name, "ownership_pct": pct, "control_type": ct, "csrf_token": csrf(c)}, follow_redirects=True)
        return banner(r.text)
    note("clean 30%", "info", str(ubo(cl, "Sara Clean", "30")))
    note("sanctioned UBO 10% (below 25%)", "info", str(ubo(cl, "Mohammed Ali Hassan Al-Rashid", "10")))
    note("alerts after sanctioned UBO", "info", f"open={alert_ids(cl)} row={[tuple(x) for x in d.execute('select person_name,ownership_pct,is_ubo from ubo_links')]}")
    note("total over 100 (30+10+70)", "info", str(ubo(cl, "Over Hundred", "70")))
    note("negative pct", "info", str(ubo(cl, "Neg Pct", "-5")))
    note("non-numeric pct", "info", str(ubo(cl, "Text Pct", "abc")))
    note("blank pct, senior official", "info", str(ubo(cl, "Senior Person", "", "senior_official")))
    note("blank pct, ownership", "info", str(ubo(cl, "Blank Pct", "")))
    note("same name twice", "info", str(ubo(cl, "Sara Clean", "5")))
    note("bad control type", "info", str(ubo(cl, "Odd Control", "5", "wizard")))
    note("arabic-only sanctioned name", "info", str(ubo(cl, "احمد عبد الجليل الحسناوي", "1")))
    note("alerts after all", "info", f"open={alert_ids(cl)}")
    o = second_org_client(); note("other org adds UBO to our customer", "info", str(ubo(o, "Intruder", "5")))
    c = TestClient(app, base_url="https://testserver"); r = c.post(f"/customers/{cid}/ubo", data={"person_name": "Anon", "ownership_pct": "5"}, follow_redirects=False); note("anonymous", "info", f"{r.status_code} {r.headers.get('location')}")
    om = TestClient(app, base_url="https://testserver"); om.get("/login"); post(om, "/login", email="omar@mlro-test.local", password="Officer-password-1")
    note("officer adds UBO (no review)", "info", str(ubo(om, "Officer Added", "2")))
    for p in ("edit", "delete", "remove"):
        rr = cl.post(f"/customers/{cid}/ubo/1/{p}", data={"csrf_token": csrf(cl)}, follow_redirects=False); note(f"ubo {p} route", "info", f"{rr.status_code}")
    page = text(cl.get(f"/customers/{cid}")); note("customer page shows UBOs", "info", str([n for n in ("Sara Clean", "Al-Rashid", "Senior Person") if n in page]))
    rk = d.execute("select rating, score from risk_assessments where customer_id=? order by id desc limit 1", (cid,)).fetchone() if d.execute("select name from sqlite_master where name='risk_assessments'").fetchone() else None
    note("risk after UBOs", "info", str(tuple(rk)) if rk else "no risk table/row")
    a = [tuple(x) for x in d.execute("select action, detail from audit_log where action like 'ubo%' order by id")]; note("audit ubo rows", "info", json.dumps(a)[:700])
    json.dump(LOG, open(OUT / "log_ubo29.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "ubo29":
    ubo29()

def ubo29b():
    LOG.clear()
    cl = stage1(); stage2(cl)
    st, loc, b, pg = onboard(cl, "L-1", "Gulf Trading LLC", customer_type="legal", nationality="AE", birth_date=""); cid = int(loc.rsplit("/", 1)[1])
    cl.post(f"/customers/{cid}/ubo", data={"person_name": "Mohammed Ali Hassan Al-Rashid", "ownership_pct": "10", "control_type": "ownership", "csrf_token": csrf(cl)})
    ids = alert_ids(cl); note("alert ids", "info", str(ids))
    p = text(cl.get(f"/alerts/{ids[0]}/panel")); note("panel mentions customer and UBO role", "info", f"Gulf_Trading={'Gulf Trading' in p} L-1={'L-1' in p} ubo_word={bool(re.search(r'beneficial|UBO|owner', p, re.I))} excerpt={p[:300]}")
    lst = text(cl.get("/alerts")); note("queue row mentions UBO role", "info", f"ubo_word={bool(re.search(r'beneficial|UBO', lst, re.I))} Gulf={'Gulf Trading' in lst}")
    json.dump(LOG, open(OUT / "log_ubo29b.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "ubo29b":
    ubo29b()

# ---------------------------------------------------------------- 2026-12-30 additions
def ubo30():
    """Mobile UBO paths: add via /customers/{id}/ubo and via onboarding body; totals, self-ownership, NaN, cap, natural person, cross-tenant."""
    LOG.clear()
    cl = stage1(); stage2(cl); d = connect(os.environ["AMLKIT_DB"])
    st, loc, b, pg = onboard(cl, "L-1", "Gulf Trading LLC", customer_type="legal", nationality="AE", birth_date=""); cid = int(loc.rsplit("/", 1)[1])
    st, loc2, b, pg = onboard(cl, "P-1", "Natural Person One"); pid = int(loc2.rsplit("/", 1)[1])
    m = TestClient(app, base_url="https://testserver")
    r = m.post("/api/v1/auth/login", json={"email": "omar@mlro-test.local", "password": "Officer-password-1"}); H = {"Authorization": "Bearer " + r.json()["token"]}
    def u(body, cust=cid, c=m, h=H):
        r = c.post(f"/api/v1/customers/{cust}/ubo", headers=h, json=body); return f"{r.status_code} {r.text[:160]}"
    note("clean 40%", "info", u({"person_name": "Sara Clean", "ownership_pct": 40}))
    note("total 40+70", "info", u({"person_name": "Over Hundred", "ownership_pct": 70}))
    note("pct 101", "info", u({"person_name": "Too Much", "ownership_pct": 101}))
    m2 = TestClient(app, base_url="https://testserver", raise_server_exceptions=False)
    note("pct NaN (raw JSON)", "info", (lambda r: f"{r.status_code} {r.text[:120]}")(m2.post(f"/api/v1/customers/{cid}/ubo", headers={**H, "Content-Type": "application/json"}, content='{"person_name":"Nan Person","ownership_pct":NaN}')))
    note("customer as own UBO", "info", u({"person_name": "Gulf Trading LLC", "ownership_pct": 10}))
    note("sanctioned UBO 5%", "info", u({"person_name": "Mohammed Ali Hassan Al-Rashid", "ownership_pct": 5}))
    note("control_type wizard", "info", u({"person_name": "Odd Control", "ownership_pct": 1, "control_type": "wizard"}))
    note("empty name", "info", u({"person_name": "   ", "ownership_pct": 1}))
    note("10k-char name", "info", u({"person_name": "A" * 10000, "ownership_pct": 1})[:80])
    note("UBO on natural-person customer", "info", u({"person_name": "Hidden Owner", "ownership_pct": 50}, cust=pid))
    n = 0; last = ""
    for i in range(1, 400):
        last = u({"person_name": f"Filler Person {i}", "ownership_pct": 0.01}); n += 1
        if not last.startswith("200"): break
    note("rows until cap", "info", f"stopped_after={n} last={last[:120]} rows={d.execute('select count(*) from ubo_links').fetchone()[0]}")
    o = second_org_client()
    r = o.post("/api/v1/auth/login", json={"email": "other@mlro-test.local", "password": "A-strong-password-1"}); note("other org mobile login", "info", f"{r.status_code}")
    note("cross-tenant mobile UBO add", "info", u({"person_name": "Intruder", "ownership_pct": 1}, c=TestClient(app, base_url="https://testserver"), h={"Authorization": "Bearer " + (r.json().get("token") or "")}) if r.status_code == 200 else "no login")
    # onboarding via mobile with UBO list over 100%
    r = m.post("/api/v1/customers", headers=H, json={"reference": "L-2", "customer_type": "legal", "full_name": "Over Own LLC", "nationality": "AE", "purpose_of_relationship": "trade", "expected_activity": "x", "source_of_wealth": "x", "source_of_funds": "x", "ubos": [{"person_name": "A Owner", "ownership_pct": 80}, {"person_name": "B Owner", "ownership_pct": 80}]})
    note("mobile onboarding with UBOs totalling 160%", "info", f"{r.status_code} {r.text[:200]}")
    note("rows for that customer", "info", str(d.execute("select count(*) from ubo_links where customer_id=(select id from customers where reference='L-2')").fetchone()[0]))
    json.dump(LOG, open(OUT / "log_ubo30.json", "w"), indent=1)
if __name__ == "__main__" and os.environ.get("ONLY") == "ubo30":
    ubo30()

"""DX1 (2026-12-28, from the owed dead-code sweep): ongoing ID-document expiry
monitoring is dead.

documents.expiry_date (db.py migration) is read only by
cases.manager.check_document_expiry, which no route, scheduler, script or
template calls; and no code path ever writes documents.expiry_date (OCR
extracts an expiry and checks it at scan time only). So an identity document
that expires after onboarding is never flagged.

Exits 0 when: no non-test caller of check_document_expiry AND no write of
documents.expiry_date anywhere in amlkit/ or scripts/.
"""
import pathlib, re, sys

root = pathlib.Path(__file__).resolve().parents[1]
files = [p for d in ("amlkit", "scripts") for p in (root / d).rglob("*")
         if p.is_file() and p.suffix in (".py", ".html", ".js", ".yaml", ".yml")]
callers, writers = [], []
for p in files:
    t = p.read_text(errors="ignore")
    rel = str(p.relative_to(root))
    for m in re.finditer(r"check_document_expiry", t):
        line = t[:m.start()].count("\n") + 1
        if not re.match(r"\s*def ", t.splitlines()[line - 1]):
            callers.append(f"{rel}:{line}")
    # any INSERT/UPDATE on documents that names expiry_date
    for m in re.finditer(r"(INSERT INTO documents|UPDATE documents)[^;]{0,400}", t, re.S):
        if "expiry_date" in m.group(0):
            writers.append(rel)
print("non-def references to check_document_expiry:", callers)
print("writes of documents.expiry_date:", writers)
ok = not callers and not writers
print(f"DX1 reproduced={ok}")
sys.exit(0 if ok else 1)

"""VE1 (lead L-189, 2026-12-05): GET /verify-email consumes the token and mints a session.

Source read only (ast), no server. Exit 0 = defect present (the GET handler calls
consume_email_verify_token and create_session); exit 1 = fixed.
"""
import ast
import sys
from pathlib import Path

src = Path(__file__).resolve().parents[1] / "amlkit/api/routers/auth.py"
tree = ast.parse(src.read_text(encoding="utf-8"))
for fn in ast.walk(tree):
    if isinstance(fn, ast.FunctionDef) and any(
        isinstance(d, ast.Call) and getattr(d.func, "attr", "") == "get"
        and d.args and getattr(d.args[0], "value", None) == "/verify-email"
        for d in fn.decorator_list
    ):
        calls = {getattr(n.func, "attr", getattr(n.func, "id", ""))
                 for n in ast.walk(fn) if isinstance(n, ast.Call)}
        bad = sorted(calls & {"consume_email_verify_token", "create_session"})
        print(f"GET /verify-email handler={fn.name} line={fn.lineno} side_effect_calls={bad}")
        sys.exit(0 if bad else 1)
print("GET /verify-email handler not found")
sys.exit(1)

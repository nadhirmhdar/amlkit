"""RT4 (2026-11-30): /customers.csv carries no retention_until / exit_date column.

Exits 0 when the defect reproduces (header lacks both columns), 1 when fixed.
Static check of the route source on the checked-out tree; no server, no network.
"""
import ast
import pathlib
import sys

src = pathlib.Path(__file__).resolve().parents[1] / "amlkit/api/routers/customers.py"
tree = ast.parse(src.read_text())
header = None
for node in ast.walk(tree):
    if isinstance(node, ast.FunctionDef) and node.name == "customers_csv":
        for call in ast.walk(node):
            if isinstance(call, ast.Call) and getattr(call.func, "id", "") == "_csv_response":
                header = [e.value for e in call.args[1].elts]
if header is None:
    print("customers_csv/_csv_response not found; cannot judge")
    sys.exit(2)
print("customers.csv header:", header)
missing = [c for c in ("retention_until", "exit_date") if c not in header]
print("missing:", missing)
sys.exit(0 if missing else 1)

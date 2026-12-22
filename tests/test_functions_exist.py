import ast, builtins, sys
tree = ast.parse(open("lambda/incident_handler.py", encoding="utf-8").read())
have = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
need = ["parse_event", "decide", "send_runbook_command", "verify_command", "build_record", "save_record", "send_alert", "acquire_lock", "release_lock", "skip_duplicate", "lambda_handler"]
missing = [n for n in need if n not in have]
defined = set(dir(builtins))
for n in ast.walk(tree):
    if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
        defined.add(n.name)
    elif isinstance(n, ast.arg):
        defined.add(n.arg)
    elif isinstance(n, ast.ExceptHandler) and n.name:
        defined.add(n.name)
    elif isinstance(n, (ast.Import, ast.ImportFrom)):
        for a in n.names:
            defined.add((a.asname or a.name).split(".")[0])
    elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
        defined.add(n.id)
called = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
undefined = sorted(called - defined)
bad = False
if missing:
    print("FAIL missing functions:", ", ".join(missing)); bad = True
if undefined:
    print("FAIL calls to undefined names:", ", ".join(undefined)); bad = True
if bad:
    sys.exit(1)
print("PASS all required functions exist, no undefined calls")
print("FUNCTIONS_OK")
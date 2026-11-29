# Run-machine paths (/home/claude/operations, /home/claude/fixer, /home/claude/runner-scripts) are hardcoded; kept here as the record of what ran, not to re-run from a checkout.
"""Runner helper: print surviving family-T mutants from a run JSON, with the code change shown.
Only family T is ever handled here."""
import ast, difflib, importlib.util, json, sys
REPO = "/home/claude/operations"
run_json, out_path = sys.argv[1], sys.argv[2]
spec = importlib.util.spec_from_file_location("mutate", f"{REPO}/experiments/acat-mutation-e0/mutate.py")
mutate = importlib.util.module_from_spec(spec); spec.loader.exec_module(mutate)
d = json.load(open(run_json))
assert d["family"] == "T", "only family T may be shown to the fixer"
src = open(f"{REPO}/agent_coordination/acat_loop.py").read()
base = ast.unparse(ast.parse(src)).splitlines()
rows = []
for r in d["results"]:
    if r["status"] != "survived":
        continue
    mutated = mutate.apply_mutant(src, r["id"]).splitlines()
    diff = [l for l in difflib.unified_diff(base, mutated, lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")]
    rows.append({"id": r["id"], "operator": r["operator"], "function": r["function"], "line": r["line"],
                 "run_statuses": r["run_statuses"], "change": diff})
with open(out_path, "w") as f:
    for row in rows:
        f.write(json.dumps(row) + "\n")
print(f"T: {d['killed']}/{d['n']} killed, {len(rows)} survived (kill_rate {d['kill_rate']}, runs_disagree {d['runs_disagree']}, net_attempts {d['net_attempts_total']})")
for row in rows:
    print(json.dumps(row))

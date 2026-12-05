#!/usr/bin/env python3
"""ACAT-MUTATION-E0 harness: plant known faults in a COPY of one ACAT instrument.

Python standard library only. No install, no network, no spend.

  list   enumerate every mutant of the target, by family (T = logic faults the
         fixing agent may see, H = value/boundary/effect faults held out).
  run    apply each mutant to a copy in a temp sandbox, run the given test file,
         and record killed (tests fail or time out) or survived (tests pass).
  check  run the given test file on the UNMUTATED copy N times (sanity, flakiness).

The sandbox puts a fake `gh` first on PATH and drops GitHub tokens, so no
mutant can reach GitHub even if a mutation flips a "publish" branch.
The repository copy of the instrument is never written.

AUTHORITY_EFFECT: NONE. A kill rate is a measurement of a test file, not a ruling.
"""
from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TARGET = "agent_coordination/acat_loop.py"
SUPPORT = ("agent_coordination/reflex.py",)
ORIGINAL_TESTS = "tests/test_agent_coordination_acat_loop.py"
# Functions left out: gh() only wraps subprocess and every test replaces it,
# so its mutants can never be killed and would only add noise.
SKIP_FUNCTIONS = frozenset({"gh"})
TIMEOUT_S = 30

CMP_NEGATE = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.GtE, ast.GtE: ast.Lt,
              ast.Gt: ast.LtE, ast.LtE: ast.Gt, ast.Is: ast.IsNot, ast.IsNot: ast.Is,
              ast.In: ast.NotIn, ast.NotIn: ast.In}
CMP_BOUNDARY = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt}
BIN_SWAP = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult}

# Family T (train, shown to the fixing agent): branch logic.
# Family H (held out): constants, boundaries, arithmetic, dropped raises, returns.
OPERATORS = {
    "cmp_negate": "T", "boolop_swap": "T", "not_drop": "T",
    "cmp_boundary": "H", "int_plus_one": "H", "bool_flip": "H",
    "binop_swap": "H", "raise_to_pass": "H", "return_none": "H",
}


def _sites(tree: ast.AST):
    """Yield (operator, node, detail) for every mutable site, in a fixed order."""
    for fn in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
        if fn.name in SKIP_FUNCTIONS:
            continue
        body = fn.body
        # A leading docstring is not code; never mutate it.
        if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
                and isinstance(body[0].value.value, str):
            body = body[1:]
        for stmt in body:
            for node in ast.walk(stmt):
                if isinstance(node, ast.FunctionDef) and node is not fn:
                    continue
                if isinstance(node, ast.Compare):
                    for i, op in enumerate(node.ops):
                        if type(op) in CMP_NEGATE:
                            yield "cmp_negate", node, i
                        if type(op) in CMP_BOUNDARY:
                            yield "cmp_boundary", node, i
                elif isinstance(node, ast.BoolOp):
                    yield "boolop_swap", node, None
                elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
                    yield "not_drop", node, None
                elif isinstance(node, ast.BinOp) and type(node.op) in BIN_SWAP:
                    yield "binop_swap", node, None
                elif isinstance(node, ast.Constant) and type(node.value) is bool:
                    yield "bool_flip", node, None
                elif isinstance(node, ast.Constant) and type(node.value) is int:
                    yield "int_plus_one", node, None
                elif isinstance(node, ast.Raise):
                    yield "raise_to_pass", node, None
                elif isinstance(node, ast.Return) and node.value is not None \
                        and not (isinstance(node.value, ast.Constant) and node.value.value is None):
                    yield "return_none", node, None


def _fn_of(tree: ast.AST, target: ast.AST) -> str:
    name = "<module>"
    for fn in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
        if any(n is target for n in ast.walk(fn)):
            name = fn.name
    return name


def enumerate_mutants(source: str) -> list[dict]:
    tree = ast.parse(source)
    out, counter = [], {}
    for op, node, detail in _sites(tree):
        k = counter.get(op, 0)
        counter[op] = k + 1
        out.append({"id": f"{op}#{k}", "family": OPERATORS[op], "operator": op,
                    "function": _fn_of(tree, node), "line": node.lineno,
                    "col": node.col_offset})
    return out


def apply_mutant(source: str, mutant_id: str) -> str:
    """Return the source with exactly one mutant applied (ast.unparse form)."""
    op_name, k = mutant_id.split("#")
    k = int(k)
    tree = ast.parse(source)
    seen = 0
    for op, node, detail in list(_sites(tree)):
        if op != op_name:
            continue
        if seen == k:
            _mutate(op, node, detail, tree)
            ast.fix_missing_locations(tree)
            return ast.unparse(tree) + "\n"
        seen += 1
    raise KeyError(f"no such mutant: {mutant_id}")


def _replace(tree: ast.AST, old: ast.AST, new: ast.AST) -> None:
    for parent in ast.walk(tree):
        for field, value in ast.iter_fields(parent):
            if value is old:
                setattr(parent, field, new)
                return
            if isinstance(value, list):
                for i, item in enumerate(value):
                    if item is old:
                        value[i] = new
                        return
    raise RuntimeError("node not found")


def _mutate(op: str, node: ast.AST, detail, tree: ast.AST) -> None:
    if op == "cmp_negate":
        node.ops[detail] = CMP_NEGATE[type(node.ops[detail])]()
    elif op == "cmp_boundary":
        node.ops[detail] = CMP_BOUNDARY[type(node.ops[detail])]()
    elif op == "boolop_swap":
        node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
    elif op == "not_drop":
        _replace(tree, node, node.operand)
    elif op == "binop_swap":
        node.op = BIN_SWAP[type(node.op)]()
    elif op == "bool_flip":
        node.value = not node.value
    elif op == "int_plus_one":
        node.value = node.value + 1
    elif op == "raise_to_pass":
        _replace(tree, node, ast.copy_location(ast.Pass(), node))
    elif op == "return_none":
        node.value = ast.copy_location(ast.Constant(value=None), node.value)
    else:
        raise KeyError(op)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# Layer 2 of 3. Loaded by Python at start-up in every sandboxed test process
# (it sits on PYTHONPATH). Host lookups, connects, binds and sends raise and are
# logged, so a run can be voided if one was tried. Layer 1 is the empty network
# namespace (netns_available); layer 3 is the test-file check below.
NET_GUARD = """import os, socket

_LOG = os.path.join(os.environ.get("HOME", "."), "net_attempts.log")


def _blocked(*args, **kwargs):
    with open(_LOG, "a") as fh:
        fh.write("blocked\\n")
    raise OSError("network blocked by ACAT-MUTATION-E0 sandbox")


for _name in ("getaddrinfo", "gethostbyname", "gethostbyname_ex", "gethostbyaddr",
              "create_connection", "create_server"):
    setattr(socket, _name, _blocked)
for _name in ("connect", "connect_ex", "sendto", "sendmsg", "bind"):
    setattr(socket.socket, _name, _blocked)
"""

# A test file that imports any of these, or calls __import__/eval/exec/compile,
# is refused before it runs (README s5). The start-up guard above is the main
# block; this check also stops a test from starting a non-Python program.
FORBIDDEN_IMPORTS = frozenset({
    "_socket", "asyncio", "builtins", "concurrent", "ctypes", "ftplib", "http", "importlib",
    "multiprocessing", "os", "pty", "requests", "sitecustomize", "smtplib", "socket", "ssl",
    "subprocess", "sys", "telnetlib", "urllib"})
FORBIDDEN_CALLS = frozenset({"__import__", "eval", "exec", "compile", "globals", "vars"})
# Reaching a module through another one, e.g. acat_loop.subprocess or sys.modules.
FORBIDDEN_ATTRS = frozenset({"_socket", "modules", "os", "socket", "subprocess", "sys",
                             "__builtins__", "__globals__", "__subclasses__", "__dict__"})


def test_file_problems(tests: Path) -> list[str]:
    """Imports or calls that would let a test reach the network or undo the guard."""
    found = set()
    for node in ast.walk(ast.parse(tests.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {a.name.split(".")[0] for a in node.names} & FORBIDDEN_IMPORTS
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                found |= {node.module.split(".")[0]} & FORBIDDEN_IMPORTS
            # e.g. `from agent_coordination.acat_loop import subprocess`
            found |= {"import " + a.name for a in node.names
                      if a.name in FORBIDDEN_IMPORTS | FORBIDDEN_ATTRS}
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id in FORBIDDEN_CALLS:
            found.add(node.func.id)
        elif isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_ATTRS:
            found.add("." + node.attr)
        elif isinstance(node, ast.Name) and node.id in {"__builtins__", "sys"}:
            found.add(node.id)
    return sorted(found)


def _sandbox(tests: Path, mutated_source: str | None) -> Path:
    box = Path(tempfile.mkdtemp(prefix="acat-mut-e0-"))
    for rel in (TARGET, *SUPPORT):
        dest = box / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, dest)
    # The unmutated arm runs the same unparsed form as the mutants, so a
    # formatting difference can never be scored as a kill.
    original = (REPO / TARGET).read_text(encoding="utf-8")
    text = mutated_source if mutated_source is not None else ast.unparse(ast.parse(original)) + "\n"
    (box / TARGET).write_text(text, encoding="utf-8")
    (box / "tests").mkdir()
    shutil.copyfile(tests, box / "tests" / tests.name)
    (box / "sitecustomize.py").write_text(NET_GUARD, encoding="utf-8")
    fake = box / "fakebin"
    fake.mkdir()
    (fake / "gh").write_text("#!/bin/sh\necho \"$@\" >> \"$HOME/gh_calls.log\"\nexit 97\n")
    (fake / "gh").chmod(0o755)
    return box


_NETNS = None


def netns_available() -> bool:
    """Layer 1: can the test process run in an empty network namespace?

    `unshare -rn` gives the process its own network with no interfaces up, so
    nothing it does can leave the machine. Checked once per harness run.
    """
    global _NETNS
    if _NETNS is None:
        tool = shutil.which("unshare")
        try:
            _NETNS = bool(tool) and subprocess.run([tool, "-rn", "true"], capture_output=True,
                                                   timeout=10).returncode == 0
        except (OSError, subprocess.SubprocessError):
            _NETNS = False
    return _NETNS


def _run_tests(box: Path, tests_name: str) -> dict:
    env = {"PATH": f"{box / 'fakebin'}:/usr/local/bin:/usr/bin:/bin",
           "HOME": str(box), "PYTHONPATH": str(box), "PYTHONDONTWRITEBYTECODE": "1",
           "LANG": "C.UTF-8"}
    cmd = [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider",
           f"tests/{tests_name}"]
    isolation = "netns" if netns_available() else "none"
    if isolation == "netns":
        cmd = [shutil.which("unshare"), "-rn", *cmd]
    try:
        proc = subprocess.run(cmd, cwd=box, env=env, capture_output=True, text=True,
                              timeout=TIMEOUT_S)
        status = "survived" if proc.returncode == 0 else "killed"
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        status, rc = "killed", "timeout"
    gh_log, net_log = box / "gh_calls.log", box / "net_attempts.log"
    return {"status": status, "tests_passed": status == "survived", "returncode": rc,
            "net_isolation": isolation,
            "gh_calls": gh_log.read_text().count("\n") if gh_log.exists() else 0,
            "net_attempts": net_log.read_text().count("\n") if net_log.exists() else 0}


def run_one(tests: Path, mutant_id: str | None) -> dict:
    source = (REPO / TARGET).read_text(encoding="utf-8")
    mutated = apply_mutant(source, mutant_id) if mutant_id else None
    box = _sandbox(tests, mutated)
    try:
        return _run_tests(box, tests.name)
    finally:
        shutil.rmtree(box, ignore_errors=True)


def load_frozen(family: str) -> list[dict]:
    path = Path(__file__).parent / "frozen" / f"mutants_{family}.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def frozen_sums() -> dict:
    rows = {}
    for line in (Path(__file__).parent / "frozen" / "FREEZE.sha256").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            digest, rel = line.split(maxsplit=1)
            rows[rel.strip()] = digest
    return rows


def _positive_int(text: str) -> int:
    value = int(text)
    if value <= 0:
        raise argparse.ArgumentTypeError("--times must be 1 or more")
    return value


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    r = sub.add_parser("run")
    r.add_argument("--family", choices=("T", "H"), required=True)
    r.add_argument("--tests", required=True, help="test file to score")
    r.add_argument("--out", required=True, help="JSON results file to write")
    c = sub.add_parser("check")
    c.add_argument("--tests", required=True)
    c.add_argument("--times", type=_positive_int, default=3)
    a = p.parse_args(argv)

    source = (REPO / TARGET).read_text(encoding="utf-8")
    if a.cmd == "list":
        for m in enumerate_mutants(source):
            print(json.dumps(m, sort_keys=True))
        return 0

    tests = Path(a.tests).resolve()
    problems = test_file_problems(tests)
    if problems:
        print(f"REFUSED: test file uses {', '.join(problems)}; tests may not reach the network",
              file=sys.stderr)
        return 2
    if not netns_available():
        print("REFUSED: test runs need an empty network namespace (`unshare -rn`), "
              "which this machine cannot make", file=sys.stderr)
        return 2
    if a.cmd == "check":
        runs = [{k: v for k, v in run_one(tests, None).items() if k != "status"} for _ in range(a.times)]
        ok = all(x["tests_passed"] and x["gh_calls"] == 0 and x["net_attempts"] == 0
                 and x["net_isolation"] == "netns" for x in runs)
        print(json.dumps({"unmutated_target": True, "tests": str(tests), "tests_sha256": sha256_file(tests),
                          "runs": runs, "all_passed": ok}, indent=2))
        return 0 if ok else 1

    sums = frozen_sums()
    # Both lists, whichever family runs: a change to either breaks the freeze.
    mutant_lists = tuple(f"experiments/acat-mutation-e0/frozen/mutants_{f}.jsonl" for f in ("T", "H"))
    for rel in (TARGET, *SUPPORT, ORIGINAL_TESTS, *mutant_lists):
        if sums.get(rel) != sha256_file(REPO / rel):
            print(f"REFUSED: {rel} does not match frozen/FREEZE.sha256", file=sys.stderr)
            return 2
    frozen = load_frozen(a.family)
    live = {m["id"]: m for m in enumerate_mutants(source)}
    if [m["id"] for m in frozen] != [m["id"] for m in live.values() if m["family"] == a.family] \
            or any(live[m["id"]] != m for m in frozen):
        print("REFUSED: target source no longer matches the frozen mutant list", file=sys.stderr)
        return 2
    # README section 6: every mutant runs twice, and counts as killed only if
    # it is killed in both runs. A disagreement counts as survived.
    results = []
    for m in frozen:
        first, second = run_one(tests, m["id"]), run_one(tests, m["id"])
        both = "killed" if first["status"] == second["status"] == "killed" else "survived"
        results.append({**m, "status": both,
                        "run_statuses": [first["status"], second["status"]],
                        "runs_disagree": first["status"] != second["status"],
                        "net_isolation": "netns" if {first["net_isolation"], second["net_isolation"]} == {"netns"} else "none",
                        "gh_calls": first["gh_calls"] + second["gh_calls"],
                        "net_attempts": first["net_attempts"] + second["net_attempts"]})
    killed = sum(1 for x in results if x["status"] == "killed")
    disagree = sum(1 for x in results if x["runs_disagree"])
    report = {"experiment": "ACAT-MUTATION-E0", "family": a.family,
              "target": TARGET, "target_sha256": sha256_file(REPO / TARGET),
              "tests": str(tests), "tests_sha256": sha256_file(tests),
              "n": len(results), "killed": killed,
              "kill_rate": round(killed / len(results), 4) if results else None,
              "gh_calls_total": sum(x["gh_calls"] for x in results),
              "net_attempts_total": sum(x["net_attempts"] for x in results),
              "runs_disagree": disagree,
              "runs_disagree_rate": round(disagree / len(results), 4) if results else None,
              "results": results, "authority_effect": "NONE"}
    Path(a.out).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{a.family}: {killed}/{len(results)} killed -> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

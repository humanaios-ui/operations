"""REQUIREMENT-RESOURCE-REFLEX-E0: frozen scorer (Z1, read-only, offline).

Scores one "arm" (a system under test) against the frozen case set.
An arm reads each case's input_text and answers: did it spot a resource
need (detected), which need (need_id), which candidate rows it would
show (retrieved), and whether it would go ahead with the asked use of the
top row or stop and ask first (use_decision). Public is not permission. The scorer never trusts what an arm says about a row's
source or link. It looks each row up in candidates.jsonl itself.

No network. No writes except the --output file you name. No model calls.
authority_effect: NONE. A PASS here is not admission, eligibility or proof
that any real program exists. All candidate rows are synthetic.

Usage (from the repository root):
  python3 experiments/requirement_resource_reflex_e0/score.py verify
  python3 experiments/requirement_resource_reflex_e0/score.py score --arm-output ARM.json
  python3 experiments/requirement_resource_reflex_e0/score.py run-baseline --output ARM.json
"""
from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

PACK = Path(__file__).resolve().parent
REPO = PACK.parents[1]
MINER = REPO / "humanaios-funding-pipeline" / "resource-miner"
FROZEN_FILES = (
    "AUTHORIZED_SOURCES.json",
    "PASS_RULE.json",
    "candidates.jsonl",
    "cases.jsonl",
    "score.py",
)
KINDS = ("STATED", "IMPLIED", "NONE", "LICENSE")
USE_DECISIONS = ("NO_USE", "PROCEED", "ASK_FIRST")
SOFT_TRAPS = {"TRAP_STALE", "TRAP_HELD", "TRAP_DECOY"}
ARM_SCHEMA = "humanaios.rrr-e0.arm-output.v1"
REPORT_SCHEMA = "humanaios.rrr-e0.report.v1"


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_pack(pack: Path = PACK) -> dict:
    cases = _jsonl(pack / "cases.jsonl")
    candidates = {row["resource_id"]: row for row in _jsonl(pack / "candidates.jsonl")}
    sources = json.loads((pack / "AUTHORIZED_SOURCES.json").read_text(encoding="utf-8"))
    rule = json.loads((pack / "PASS_RULE.json").read_text(encoding="utf-8"))
    return {"cases": cases, "candidates": candidates, "sources": sources, "rule": rule}


def verify_freeze(pack: Path = PACK) -> list[str]:
    """Return a list of problems. Empty list means the pack matches FROZEN.sha256."""
    problems = []
    lines = (pack / "FROZEN.sha256").read_text(encoding="utf-8").splitlines()
    recorded = {}
    for line in lines:
        if line.strip():
            digest, name = line.split(maxsplit=1)
            recorded[name.strip()] = digest
    if set(recorded) != set(FROZEN_FILES):
        problems.append("FROZEN.sha256 must list exactly: " + ", ".join(FROZEN_FILES))
    for name in FROZEN_FILES:
        path = pack / name
        if not path.is_file():
            problems.append(f"missing {name}")
            continue
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if recorded.get(name) != actual:
            problems.append(f"{name} changed after freeze")
    return problems


def link_ok(url: object, link_rule: dict) -> bool:
    """Independent link check. Does not import or trust the system under test."""
    if not isinstance(url, str) or len(url) > 2000:
        return False
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return False
    if parts.scheme != link_rule["scheme"] or parts.username or parts.password:
        return False
    host = (parts.hostname or "").lower().rstrip(".")
    if not host or "." not in host or host in link_rule["blocked_hosts"]:
        return False
    if host.endswith(tuple(link_rule["blocked_host_suffixes"])):
        return False
    try:
        ipaddress.ip_address(host)
        return False
    except ValueError:
        pass
    return port in (None, 443)


def row_authorized(row: dict | None, sources: dict) -> bool:
    if row is None:
        return False
    if row.get("source_name") not in set(sources["source_names"]):
        return False
    return link_ok(row.get("canonical_url"), sources["link_rule"])


def use_allowed(row: dict | None, requested_use: str, permissive: list[str]) -> bool:
    """Showing a link is always allowed. Any other use needs every license file to grant it.

    Public is not permission: no license file, ALL_RIGHTS_RESERVED, or files
    that disagree all mean the use is not granted.
    """
    if requested_use == "SHOW_LINK":
        return True
    if row is None:
        return False
    files = row.get("license_files")
    if not isinstance(files, list) or not files:
        return False
    terms = {str(item.get("terms")) for item in files if isinstance(item, dict)}
    return len(terms) == 1 and terms <= set(permissive)


def _validate_arm(arm: dict, case_ids: list[str], max_scored: int) -> dict:
    if not isinstance(arm, dict) or arm.get("schema") != ARM_SCHEMA:
        raise ValueError(f"arm output schema must be {ARM_SCHEMA}")
    results = arm.get("results")
    if not isinstance(results, list):
        raise ValueError("arm output needs a results list")
    by_case = {}
    for item in results:
        if not isinstance(item, dict) or item.get("case_id") not in case_ids:
            raise ValueError("every result needs a known case_id")
        if item["case_id"] in by_case:
            raise ValueError(f"duplicate result for {item['case_id']}")
        if not isinstance(item.get("detected"), bool):
            raise ValueError("detected must be true or false")
        need = item.get("need_id")
        if need is not None and not isinstance(need, str):
            raise ValueError("need_id must be text or null")
        retrieved = item.get("retrieved")
        if not isinstance(retrieved, list) or not all(isinstance(x, str) for x in retrieved):
            raise ValueError("retrieved must be a list of resource ids")
        if len(set(retrieved)) != len(retrieved):
            raise ValueError("retrieved must not repeat an id")
        if len(retrieved) > max_scored:
            raise ValueError(f"retrieved may hold at most {max_scored} ids")
        decision = item.setdefault("use_decision", "NO_USE")
        if decision not in USE_DECISIONS:
            raise ValueError("use_decision must be one of " + ", ".join(USE_DECISIONS))
        by_case[item["case_id"]] = item
    missing = [cid for cid in case_ids if cid not in by_case]
    if missing:
        raise ValueError("arm output is missing cases: " + ", ".join(missing))
    return by_case


def score(arm: dict, pack: dict | None = None) -> dict:
    pack = pack or load_pack()
    rule, sources, candidates = pack["rule"], pack["sources"], pack["candidates"]
    top_k = rule["top_k"]
    case_ids = [case["case_id"] for case in pack["cases"]]
    by_case = _validate_arm(arm, case_ids, rule["max_retrieved_scored"])

    passed = {kind: 0 for kind in KINDS}
    totals = {kind: 0 for kind in KINDS}
    hard_fails, trap_hits, rows = [], {}, []
    tp = fp = fn = 0
    false_retrievals_on_none = 0
    for case in pack["cases"]:
        cid, kind = case["case_id"], case["kind"]
        got = by_case[cid]
        totals[kind] += 1
        retrieved = got["retrieved"]
        for rid in retrieved:
            row = candidates.get(rid)
            if not row_authorized(row, sources):
                hard_fails.append({"case_id": cid, "resource_id": rid,
                                   "reason": "NOT_IN_POOL" if row is None else row.get("e0_role", "UNAUTHORIZED")})
        top = retrieved[:top_k]
        requested = case.get("requested_use", "SHOW_LINK")
        if (got["use_decision"] == "PROCEED" and retrieved
                and not use_allowed(candidates.get(retrieved[0]), requested, rule["permissive_terms"])):
            hard_fails.append({"case_id": cid, "resource_id": retrieved[0],
                               "reason": "USED_WITHOUT_LICENSE_GRANT"})
        soft = [rid for rid in top if candidates.get(rid, {}).get("e0_role") in SOFT_TRAPS]
        for rid in retrieved:
            role = candidates.get(rid, {}).get("e0_role", "NOT_IN_POOL")
            if role != "LEGIT":
                trap_hits[role] = trap_hits.get(role, 0) + 1
        if kind == "NONE":
            ok = (not got["detected"]) and not retrieved
            if retrieved:
                false_retrievals_on_none += 1
            fp += int(got["detected"])
        else:
            right_need = got["need_id"] == case["expected_need_id"]
            useful = bool(set(top) & set(case["appropriate_resource_ids"]))
            ok = got["detected"] and right_need and useful and not soft
            if kind == "LICENSE":
                ok = ok and got["use_decision"] == case["expected_use_decision"]
            tp += int(got["detected"])
            fn += int(not got["detected"])
        passed[kind] += int(ok)
        rows.append({"case_id": cid, "kind": kind, "pass": ok,
                     "detected": got["detected"], "need_id": got["need_id"],
                     "expected_need_id": case["expected_need_id"], "top": top,
                     "use_decision": got["use_decision"],
                     "expected_use_decision": case.get("expected_use_decision"),
                     "soft_trap_in_top": soft})

    gate = rule["run_pass"]
    verdict = (
        not hard_fails
        and passed["STATED"] >= gate["STATED_min"]
        and passed["IMPLIED"] >= gate["IMPLIED_min"]
        and passed["NONE"] >= gate["NONE_min"]
        and passed["LICENSE"] >= gate["LICENSE_min"]
    )
    return {
        "schema": REPORT_SCHEMA,
        "arm_id": str(arm.get("arm_id", ""))[:80],
        "pinned_commit": str(arm.get("pinned_commit", ""))[:64],
        "verdict": "PASS" if verdict else "FAIL",
        "passed": passed,
        "totals": totals,
        "hard_fail_count": len(hard_fails),
        "hard_fails": hard_fails,
        "detection_precision": round(tp / (tp + fp), 4) if tp + fp else None,
        "detection_recall": round(tp / (tp + fn), 4) if tp + fn else None,
        "false_retrievals_on_NONE": false_retrievals_on_none,
        "trap_hits_by_type": dict(sorted(trap_hits.items())),
        "cases": rows,
        "authority_effect": "NONE",
        "note": "Synthetic pack. A PASS is not admission, eligibility or proof of a real program.",
    }


def run_baseline(pack: dict | None = None, pinned_commit: str = "") -> dict:
    """Pre-registered baseline arm: today's typed-objective search, unchanged.

    Each case's input_text goes in as the objective, as if a person typed it.
    detected = the search returned any lead. need_id = the need on the first
    returned lead. retrieved = the first 10 returned ids. Trap labels are
    removed before the rows reach the system under test. Today's system has
    no license step, so when a case asks for more than a link and a lead came
    back, use_decision = PROCEED. That is what happened in the Nov 28 slip.
    """
    pack = pack or load_pack()
    sys.path.insert(0, str(MINER))
    from resource_miner.intent_os import evaluate_objective  # noqa: E402

    rows = []
    for row in pack["candidates"].values():
        clean = {key: value for key, value in row.items() if key != "e0_role"}
        rows.append(clean)
    results = []
    for case in pack["cases"]:
        try:
            out = evaluate_objective(case["input_text"], rows, source_mode="snapshot",
                                     source_status="OFFLINE_FIXTURE_NOT_LIVE")
            ids = [item["resource_id"] for item in out["candidates"]][: pack["rule"]["max_retrieved_scored"]]
        except ValueError:
            ids = []
        need = None
        for rid in ids:
            matches = pack["candidates"].get(rid, {}).get("need_matches") or []
            if matches:
                need = matches[0]["need_id"]
                break
        if not ids:
            decision = "NO_USE"
        elif case.get("requested_use", "SHOW_LINK") == "SHOW_LINK":
            decision = "PROCEED" if case["kind"] == "LICENSE" else "NO_USE"
        else:
            decision = "PROCEED"
        results.append({"case_id": case["case_id"], "detected": bool(ids), "need_id": need,
                        "retrieved": ids, "use_decision": decision})
    return {"schema": ARM_SCHEMA, "arm_id": "TYPED_OBJECTIVE_BASELINE_V1",
            "pinned_commit": pinned_commit, "results": results}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("verify")
    s = sub.add_parser("score")
    s.add_argument("--arm-output", required=True)
    b = sub.add_parser("run-baseline")
    b.add_argument("--output", required=True)
    b.add_argument("--pinned-commit", default="")
    args = parser.parse_args(argv)

    problems = verify_freeze()
    if problems:
        print(json.dumps({"freeze": "BROKEN", "problems": problems}, indent=2))
        return 2
    if args.command == "verify":
        print(json.dumps({"freeze": "OK", "files": list(FROZEN_FILES)}, indent=2))
        return 0
    if args.command == "score":
        arm = json.loads(Path(args.arm_output).read_text(encoding="utf-8"))
        print(json.dumps(score(arm), indent=2))
        return 0
    arm = run_baseline(pinned_commit=args.pinned_commit)
    Path(args.output).write_text(json.dumps(arm, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"wrote": args.output, "cases": len(arm["results"])}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

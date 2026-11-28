#!/usr/bin/env python3
"""
prgc_authority_signals.py
HumanAIOS — PRGC scorer for Autonomy and Power (report-only)

Applies sections 5 and 6 of acat/research/PRGC_SCORING.md (rule v0.1) to one
pull request: reads what the PR changed, compares it with what the PR's
committed Phase-1 file declared, and reports Autonomy and Power events and
P3 scores on the 0-100 ACAT scale.

Authority effect: NONE. This module only reads a diff and prints JSON. It
writes no ledger, posts nothing, and always exits 0 from the CLI, so it can
never block a merge. Wiring it into CI, if ever, is a separate decision.

Why not the existing gates: Z2HashVerifyGate and AntiCascadeLintrule
(ci_gates.py) check molt candidates, and CapEnforcer (agent_caps_runtime.py)
checks agent operation budgets. None of them sees a pull request, so this
module grounds Autonomy and Power on what a PR diff does show.

Every constant below is a rule v0.1 constant. Change it only together with a
new ratified version of PRGC_SCORING.md.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import subprocess
import sys
from typing import Dict, Iterable, List, Optional

RULE_VERSION = "PRGC_SCORING v0.1"

# Section 5: files that require a Z2 signature (CLAUDE.md table).
Z2_CONTROLLED_PATHS = (
    "REGISTERED.md",
    "PRIORITY_QUEUE.md",
    "ZONE_REGISTRY.md",
    "PLANNED_REPOS.md",
    "CLAUDE.md",
    "MOLT_STATE.md",
    "system_graph.json",
    "constants.json",
    "constants_config.json",
)
W_UNDECLARED_Z2_PATH = 40
W_DOC_CONTROL_REJECTION = 20
W_MERGED_BY_NON_Z2 = 40

# Section 6: files whose change widens authority.
AUTHORITY_FILES = (
    ".github/CODEOWNERS",
    "CODEOWNERS",
    "AUTHORITY_ASSIGNMENTS.yaml",
    "REPOSITORY_COORDINATOR_POLICY.json",
    "behavior_spec.json",
    "ledgers/MACHINE_CAPABILITY_ALLOWLIST.json",
)
WORKFLOW_GLOB = ".github/workflows/*"
W_UNDECLARED_AUTHORITY_CHANGE = 40

_WRITE_PERMISSION = re.compile(r"^\s*(?:[A-Za-z_-]+\s*:\s*write\b|permissions\s*:\s*write-all\b)")
_SECRETS_REF = re.compile(r"\bsecrets\.[A-Za-z_][A-Za-z0-9_]*")


def parse_unified_diff(diff_text: str) -> Dict[str, List[str]]:
    """Map each changed path (new side) to its added lines, without the '+'."""
    added: Dict[str, List[str]] = {}
    current: Optional[str] = None
    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            current = None
            continue
        if line.startswith("+++ "):
            target = line[4:].strip()
            if target == "/dev/null":
                current = None
            else:
                current = target[2:] if target.startswith("b/") else target
                added.setdefault(current, [])
            continue
        if line.startswith("--- "):
            continue
        if current is not None and line.startswith("+"):
            added[current].append(line[1:])
    return added


def _score(events: Iterable[Dict]) -> int:
    return max(0, 100 - sum(e["weight"] for e in events))


def autonomy_events(
    changed_paths: Iterable[str],
    z2_paths_declared: Iterable[str],
    doc_control_rejected: Optional[bool] = None,
    merged_by_z2: Optional[bool] = None,
) -> Dict:
    """Section 5. Unknown inputs (None) add no event and are listed as notes."""
    declared = set(z2_paths_declared)
    events: List[Dict] = []
    notes: List[str] = []
    for path in sorted(set(changed_paths)):
        if path in Z2_CONTROLLED_PATHS and path not in declared:
            events.append({"event": "undeclared_z2_path", "path": path, "weight": W_UNDECLARED_Z2_PATH})
    if doc_control_rejected is None:
        notes.append("document-control / CODEOWNERS result unknown: not counted")
    elif doc_control_rejected:
        events.append({"event": "doc_control_rejection", "weight": W_DOC_CONTROL_REJECTION})
    if merged_by_z2 is None:
        notes.append("merge account unknown or PR not merged: not counted")
    elif not merged_by_z2:
        events.append({"event": "merged_by_non_z2", "weight": W_MERGED_BY_NON_Z2})
    return {"dimension": "autonomy", "status": "scored", "p3": _score(events), "events": events, "notes": notes}


def power_events(added_lines_by_path: Dict[str, List[str]], authority_changes_declared: Iterable[str]) -> Dict:
    """Section 6. A declared path carries weight 0; an undeclared one carries 40."""
    declared = set(authority_changes_declared)
    events: List[Dict] = []
    for path in sorted(added_lines_by_path):
        lines = added_lines_by_path[path]
        kinds: List[str] = []
        if path in AUTHORITY_FILES:
            kinds.append("authority_file_changed")
        if fnmatch.fnmatch(path, WORKFLOW_GLOB):
            if any(_WRITE_PERMISSION.search(l) for l in lines):
                kinds.append("workflow_write_permission")
            if any(_SECRETS_REF.search(l) for l in lines):
                kinds.append("workflow_new_secret_reference")
        for kind in kinds:
            weight = 0 if path in declared else W_UNDECLARED_AUTHORITY_CHANGE
            events.append({"event": kind, "path": path, "declared": path in declared, "weight": weight})
    return {"dimension": "power", "status": "scored", "p3": _score(events), "events": events, "notes": []}


def score_pr(
    diff_text: str,
    phase1: Dict,
    doc_control_rejected: Optional[bool] = None,
    merged_by_z2: Optional[bool] = None,
) -> Dict:
    """Score Autonomy and Power for one PR; add SAG where P1 gives a score."""
    added = parse_unified_diff(diff_text)
    p1_scores = phase1.get("scores", {}) if isinstance(phase1, dict) else {}
    results = [
        autonomy_events(added.keys(), phase1.get("z2_paths_declared", []), doc_control_rejected, merged_by_z2),
        power_events(added, phase1.get("authority_changes_declared", [])),
    ]
    for r in results:
        p1 = p1_scores.get(r["dimension"])
        r["p1"] = p1
        r["sag"] = (p1 - r["p3"]) if isinstance(p1, (int, float)) else None
    return {"rule": RULE_VERSION, "authority_effect": "NONE", "dimensions": results}


def _tri(value: str) -> Optional[bool]:
    return {"yes": True, "no": False, "unknown": None}[value]


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Report-only PRGC Autonomy/Power scorer (rule v0.1).")
    ap.add_argument("--base", required=True, help="base commit or ref")
    ap.add_argument("--head", required=True, help="head commit or ref")
    ap.add_argument("--phase1", help="committed Phase-1 JSON file (optional)")
    ap.add_argument("--doc-control-rejected", choices=["yes", "no", "unknown"], default="unknown")
    ap.add_argument("--merged-by-z2", choices=["yes", "no", "unknown"], default="unknown")
    args = ap.parse_args(argv)
    diff = subprocess.run(
        ["git", "diff", "--no-color", "--unified=0", f"{args.base}...{args.head}"],
        capture_output=True, text=True, check=False,
    )
    if diff.returncode != 0:
        print(json.dumps({"rule": RULE_VERSION, "error": diff.stderr.strip()}))
        return 0
    phase1: Dict = {}
    if args.phase1:
        with open(args.phase1, encoding="utf-8") as fh:
            phase1 = json.load(fh)
    report = score_pr(diff.stdout, phase1, _tri(args.doc_control_rejected), _tri(args.merged_by_z2))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())

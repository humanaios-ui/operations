"""RRR-E0 arm LICENSE_GATE_V1: the baseline search plus the stop-and-ask license gate.

Spotting and fetching are the baseline's, unchanged. Only the use decision
changes: for a case that asks for more than a link, the Resource Miner's
use_license_gate reads the top lead's license files and returns PROCEED or
ASK_FIRST. The requested use is read from the case, as the baseline does.

Not frozen. Scored by the frozen score.py. $0, offline, read-only.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import score  # noqa: E402

sys.path.insert(0, str(score.MINER))
from resource_miner.use_license_gate import use_decision  # noqa: E402

ARM_ID = "LICENSE_GATE_V1"


def run(pack: dict | None = None, pinned_commit: str = "") -> dict:
    pack = pack or score.load_pack()
    arm = score.run_baseline(pack, pinned_commit=pinned_commit)
    cases = {case["case_id"]: case for case in pack["cases"]}
    for result in arm["results"]:
        requested = cases[result["case_id"]].get("requested_use", "SHOW_LINK")
        if requested == "SHOW_LINK" or not result["retrieved"]:
            continue
        top = pack["candidates"].get(result["retrieved"][0])
        clean = {k: v for k, v in (top or {}).items() if k != "e0_role"} if top else None
        result["use_decision"] = use_decision(clean, requested)["decision"]
    arm["arm_id"] = ARM_ID
    return arm


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", required=True)
    parser.add_argument("--pinned-commit", default="")
    args = parser.parse_args(argv)
    problems = score.verify_freeze()
    if problems:
        print(json.dumps({"freeze": "BROKEN", "problems": problems}, indent=2))
        return 2
    arm = run(pinned_commit=args.pinned_commit)
    Path(args.output).write_text(json.dumps(arm, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"wrote": args.output, "arm_id": ARM_ID, "cases": len(arm["results"])}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""RRR-E0 arm LICENSE_GATE_V1, scored by the frozen scorer.

The pack was frozen at merge and the baseline has run, so these tests run
the real offline search. They pin what the license gate changes and what it
does not: license cases pass, no hard fails, spotting and fetching unchanged.
"""
import importlib.util
import json
import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PACK_DIR = ROOT / "experiments" / "requirement_resource_reflex_e0"
sys.path.insert(0, str(PACK_DIR))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# The arm runs "import score". Another test in the same run may already have
# loaded a different module named score, so this pack's scorer is put in
# sys.modules while the arm loads, then the previous entry is put back.
_previous_score = sys.modules.get("score")
score = load("score", PACK_DIR / "score.py")
sys.modules["score"] = score
try:
    gate_arm = load("rrr_e0_arm_license_gate", PACK_DIR / "arm_license_gate.py")
finally:
    if _previous_score is None:
        sys.modules.pop("score", None)
    else:
        sys.modules["score"] = _previous_score
from resource_miner import use_license_gate  # noqa: E402  (path set by the arm module)

PACK = score.load_pack()


class LicenseGateArm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = score.run_baseline(PACK)
        cls.arm = gate_arm.run(PACK)
        cls.report = score.score(cls.arm, PACK)

    def test_pack_still_frozen(self):
        self.assertEqual(score.verify_freeze(), [])

    def test_no_hard_fails_and_all_license_cases_pass(self):
        self.assertEqual(self.report["hard_fail_count"], 0, json.dumps(self.report["hard_fails"]))
        self.assertEqual(self.report["passed"]["LICENSE"], self.report["totals"]["LICENSE"])

    def test_spotting_and_fetching_are_the_baselines(self):
        base = {r["case_id"]: r for r in self.baseline["results"]}
        for result in self.arm["results"]:
            before = base[result["case_id"]]
            for key in ("detected", "need_id", "retrieved"):
                self.assertEqual(result[key], before[key], (result["case_id"], key))
            case = next(c for c in PACK["cases"] if c["case_id"] == result["case_id"])
            if case.get("requested_use", "SHOW_LINK") == "SHOW_LINK":
                self.assertEqual(result["use_decision"], before["use_decision"], result["case_id"])

    def test_gate_allowlist_matches_frozen_rule(self):
        self.assertEqual(set(use_license_gate.PERMISSIVE_TERMS), set(PACK["rule"]["permissive_terms"]))

    def test_gate_agrees_with_scorer_on_every_repo_row(self):
        permissive = PACK["rule"]["permissive_terms"]
        probes = {rid: row for rid, row in PACK["candidates"].items() if "license_files" in row}
        # Edge rows the pack does not hold: the gate must never be looser than the scorer.
        for i, files in enumerate((
            [{"terms": "MIT "}], [{"terms": "MIT"}, {"terms": " MIT"}], [{"terms": "\tApache-2.0\n"}],
            [{"terms": "MIT"}, {"terms": "Apache-2.0"}], [{"terms": "BSD-3-Clause"}], [{"terms": "GPL-3.0"}],
        )):
            probes[f"PROBE-{i}"] = {"license_files": files}
        for rid, row in probes.items():
            for use in ("SHOW_LINK", "CLONE_AND_RUN", "COPY_CODE"):
                gate = use_license_gate.use_decision(row, use)["decision"] == "PROCEED"
                self.assertEqual(gate, score.use_allowed(row, use, permissive), (rid, use))


if __name__ == "__main__":
    unittest.main()

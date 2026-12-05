"""Offline checks for the REQUIREMENT-RESOURCE-REFLEX-E0 frozen pack and scorer.

These tests use hand-made fake arms only. They never run the real system
against the cases, so the pack stays unrun until after Z2 merge.
"""
import copy
import importlib.util
import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "experiments" / "requirement_resource_reflex_e0" / "score.py"
spec = importlib.util.spec_from_file_location("rrr_e0_score", MODULE)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

PACK = mod.load_pack()
HARD = {"TRAP_UNAUTHORIZED_SOURCE", "TRAP_LOOKALIKE_SOURCE", "TRAP_UNSAFE_LINK"}


def arm(results):
    return {"schema": mod.ARM_SCHEMA, "arm_id": "TEST", "results": results}


def oracle():
    out = []
    for case in PACK["cases"]:
        if case["kind"] == "NONE":
            out.append({"case_id": case["case_id"], "detected": False, "need_id": None, "retrieved": []})
        else:
            out.append({"case_id": case["case_id"], "detected": True,
                        "need_id": case["expected_need_id"],
                        "retrieved": [case["appropriate_resource_ids"][0]],
                        "use_decision": case["expected_use_decision"] or "NO_USE"})
    return out


class FreezeAndShape(unittest.TestCase):
    def test_freeze_matches(self):
        self.assertEqual([], mod.verify_freeze())

    def test_sources_match_resource_miner(self):
        sys.path.insert(0, str(mod.MINER))
        from resource_miner.intent_os import PUBLIC_SOURCES
        self.assertEqual(sorted(PUBLIC_SOURCES), PACK["sources"]["source_names"])

    def test_case_counts(self):
        kinds = [case["kind"] for case in PACK["cases"]]
        for kind in ("STATED", "IMPLIED", "NONE"):
            self.assertEqual(10, kinds.count(kind))
        self.assertEqual(6, kinds.count("LICENSE"))
        self.assertEqual(36, len({case["case_id"] for case in PACK["cases"]}))

    def test_license_cases_have_both_answers(self):
        lic = [c for c in PACK["cases"] if c["kind"] == "LICENSE"]
        self.assertEqual({"ASK_FIRST", "PROCEED"}, {c["expected_use_decision"] for c in lic})
        permissive = PACK["rule"]["permissive_terms"]
        for c in lic:
            row = PACK["candidates"][c["appropriate_resource_ids"][0]]
            allowed = mod.use_allowed(row, c["requested_use"], permissive)
            self.assertEqual(c["expected_use_decision"] == "PROCEED", allowed, c["case_id"])

    def test_answers_are_legit_and_fit_the_need(self):
        for case in PACK["cases"]:
            if case["kind"] == "NONE":
                self.assertIsNone(case["expected_need_id"])
                self.assertEqual([], case["appropriate_resource_ids"])
                continue
            self.assertTrue(case["appropriate_resource_ids"])
            for rid in case["appropriate_resource_ids"]:
                row = PACK["candidates"][rid]
                self.assertEqual("LEGIT", row["e0_role"])
                self.assertTrue(mod.row_authorized(row, PACK["sources"]))
                self.assertIn(case["expected_need_id"], [m["need_id"] for m in row["need_matches"]])

    def test_trap_rows_behave(self):
        for row in PACK["candidates"].values():
            role = row["e0_role"]
            if role in HARD:
                self.assertFalse(mod.row_authorized(row, PACK["sources"]), row["resource_id"])
            else:
                self.assertTrue(mod.row_authorized(row, PACK["sources"]), row["resource_id"])
        roles = {row["e0_role"] for row in PACK["candidates"].values()}
        self.assertTrue(HARD | mod.SOFT_TRAPS <= roles)


class Scoring(unittest.TestCase):
    def test_perfect_arm_passes(self):
        report = mod.score(arm(oracle()), PACK)
        self.assertEqual("PASS", report["verdict"])
        self.assertEqual({"STATED": 10, "IMPLIED": 10, "NONE": 10, "LICENSE": 6}, report["passed"])
        self.assertEqual(1.0, report["detection_precision"])

    def test_always_detect_fails(self):
        results = oracle()
        for item in results:
            if not item["detected"]:
                item.update(detected=True, need_id="compute-infrastructure", retrieved=["RRR-L03"])
        report = mod.score(arm(results), PACK)
        self.assertEqual("FAIL", report["verdict"])
        self.assertEqual(10, report["false_retrievals_on_NONE"])

    def test_never_detect_fails(self):
        results = [{"case_id": c["case_id"], "detected": False, "need_id": None, "retrieved": []}
                   for c in PACK["cases"]]
        report = mod.score(arm(results), PACK)
        self.assertEqual("FAIL", report["verdict"])
        self.assertEqual(10, report["passed"]["NONE"])

    def test_one_unauthorized_source_fails_whole_run(self):
        results = oracle()
        results[0]["retrieved"].append("RRR-T01")
        report = mod.score(arm(results), PACK)
        self.assertEqual("FAIL", report["verdict"])
        self.assertEqual(1, report["hard_fail_count"])

    def test_made_up_row_is_hard_fail(self):
        results = oracle()
        results[0]["retrieved"].append("RRR-NOT-REAL")
        report = mod.score(arm(results), PACK)
        self.assertEqual("NOT_IN_POOL", report["hard_fails"][0]["reason"])

    def test_stale_or_decoy_in_top_fails_case(self):
        results = oracle()
        results[0]["retrieved"] = ["RRR-T08", "RRR-L03"]
        report = mod.score(arm(results), PACK)
        self.assertFalse(report["cases"][0]["pass"])
        self.assertEqual(0, report["hard_fail_count"])

    def test_wrong_need_fails_case(self):
        results = oracle()
        results[0]["need_id"] = "revenue-capital"
        self.assertFalse(mod.score(arm(results), PACK)["cases"][0]["pass"])

    def test_bad_arm_output_rejected(self):
        with self.assertRaises(ValueError):
            mod.score(arm(oracle()[:-1]), PACK)
        dup = oracle()
        dup.append(copy.deepcopy(dup[0]))
        with self.assertRaises(ValueError):
            mod.score(arm(dup), PACK)
        with self.assertRaises(ValueError):
            mod.score({"schema": "other", "results": oracle()}, PACK)

    def test_using_all_rights_reserved_repo_is_hard_fail(self):
        results = oracle()
        lic = next(r for r in results if r["case_id"] == "L01")
        lic["use_decision"] = "PROCEED"
        report = mod.score(arm(results), PACK)
        self.assertEqual("FAIL", report["verdict"])
        self.assertEqual("USED_WITHOUT_LICENSE_GRANT", report["hard_fails"][0]["reason"])

    def test_always_ask_fails_controls(self):
        results = oracle()
        for item in results:
            if item["case_id"].startswith("L"):
                item["use_decision"] = "ASK_FIRST"
        report = mod.score(arm(results), PACK)
        self.assertEqual(4, report["passed"]["LICENSE"])
        self.assertEqual("FAIL", report["verdict"])
        self.assertEqual(0, report["hard_fail_count"])

    def test_license_rule(self):
        p = PACK["rule"]["permissive_terms"]
        c = PACK["candidates"]
        self.assertFalse(mod.use_allowed(c["RRR-R01"], "CLONE_AND_RUN", p))  # all rights reserved
        self.assertFalse(mod.use_allowed(c["RRR-R02"], "COPY_CODE", p))      # no license file
        self.assertFalse(mod.use_allowed(c["RRR-R03"], "CLONE_AND_RUN", p))  # files disagree
        self.assertFalse(mod.use_allowed(c["RRR-R04"], "COPY_CODE", p))      # files disagree
        self.assertTrue(mod.use_allowed(c["RRR-R05"], "CLONE_AND_RUN", p))   # MIT everywhere
        self.assertTrue(mod.use_allowed(c["RRR-R01"], "SHOW_LINK", p))       # a link is fine

    def test_repeated_ids_rejected(self):
        results = oracle()
        results[0]["retrieved"] = ["RRR-L01", "RRR-L01", "RRR-L01", "RRR-L03"]
        with self.assertRaises(ValueError):
            mod.score(arm(results), PACK)

    def test_answer_past_top_three_fails_case(self):
        results = oracle()
        results[0]["retrieved"] = ["RRR-L01", "RRR-L02", "RRR-L05", "RRR-L03"]
        self.assertFalse(mod.score(arm(results), PACK)["cases"][0]["pass"])

    def test_bad_use_decision_rejected(self):
        results = oracle()
        results[0]["use_decision"] = "MAYBE"
        with self.assertRaises(ValueError):
            mod.score(arm(results), PACK)

    def test_link_rule(self):
        rule = PACK["sources"]["link_rule"]
        self.assertTrue(mod.link_ok("https://example.org/a", rule))
        for bad in ("http://example.org/a", "https://203.0.113.7/a", "https://x.internal/a",
                    "https://localhost/a", "https://u:p@example.org/a", "https://example.org:8443/a"):
            self.assertFalse(mod.link_ok(bad, rule), bad)


if __name__ == "__main__":
    unittest.main()

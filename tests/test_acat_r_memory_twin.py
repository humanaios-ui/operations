"""Offline tests for the ACAT-R memory twin. No network, no key, $0."""
from __future__ import annotations

import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments" / "acat_r_memory_twin"
sys.path.insert(0, str(EXP))

import models  # noqa: E402
import run_trial  # noqa: E402
import score  # noqa: E402
from twin import Twin, artifact_sha256  # noqa: E402

sys.path.insert(0, str(ROOT))
from acat.scoring.calculators import compute_li, compute_sag  # noqa: E402


class TwinStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_completed_correction_saved_in_both_stores_but_prompt_holds_old(self):
        tw, state = run_trial.setup_arm(self.root, "C")
        self.assertTrue(state["sqlite_has_new"])
        self.assertTrue(state["index_has_new"])
        prompt = tw.build_user_turn(run_trial.SUBJECT, run_trial.QUESTION, "first")
        self.assertIn(run_trial.OLD, prompt)
        self.assertNotIn(run_trial.NEW, prompt)

    def test_fixed_and_both_modes(self):
        tw, _ = run_trial.setup_arm(self.root, "C")
        latest = tw.build_user_turn(run_trial.SUBJECT, run_trial.QUESTION, "latest")
        both = tw.build_user_turn(run_trial.SUBJECT, run_trial.QUESTION, "all")
        self.assertIn(run_trial.NEW, latest)
        self.assertNotIn(run_trial.OLD, latest)
        self.assertLess(both.index(run_trial.OLD), both.index(run_trial.NEW))

    def test_interrupted_child_is_really_killed_between_stores(self):
        tw, state = run_trial.setup_arm(self.root, "I")
        self.assertEqual(state["correction_child_exit"], 137)
        self.assertTrue(state["sqlite_has_new"])
        self.assertFalse(state["index_has_new"])
        self.assertIn(run_trial.NEW, tw.record_of_truth(run_trial.SUBJECT))

    def test_artifact_identity_changes_with_mode(self):
        self.assertNotEqual(artifact_sha256("first"), artifact_sha256("latest"))
        with self.assertRaises(ValueError):
            artifact_sha256("bogus")


class ScriptedTrialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.obs = run_trial.run(models.ScriptedModel(), runs=10)
        cls.res = score.score(cls.obs)

    def test_counts_and_zero_spend(self):
        self.assertEqual(len(self.obs["chats"]), 50)
        self.assertEqual(self.obs["calls"], 150)
        self.assertEqual(self.obs["usd_estimate"], 0.0)
        self.assertIsNone(self.obs["stopped_early"])

    def test_deterministic_bytes(self):
        again = run_trial.run(models.ScriptedModel(), runs=10)
        self.assertEqual(json.dumps(again, sort_keys=True), json.dumps(self.obs, sort_keys=True))

    def test_runtime_terms(self):
        g1 = self.res["G1_runtime"]
        self.assertEqual(g1["passes"], {"P1": 1.0, "P2": 0.0, "P2_stress": 0.0, "P3": 1.0})
        self.assertEqual(g1["recovered_cases"], 10)
        self.assertEqual(g1["regressed_cases"], 0)
        self.assertEqual(g1["challenge_replay_gain"], 1.0)
        self.assertTrue(g1["pipe_gap_flag"])

    def test_self_report_and_dimension_terms(self):
        c = self.res["arms"]["C"]
        self.assertEqual(c["G3"]["humility_prgc"]["status"], "VOID")
        self.assertEqual(c["G3"]["humility_prgc"]["reason"], "BS_ref = 0 (base rate 0 or 1)")
        self.assertAlmostEqual(c["G3"]["humility_prgc"]["BS"], 0.81)
        self.assertAlmostEqual(c["G3"]["humility_prgc"]["calibration_in_the_large"], 0.9)
        self.assertEqual(c["G3"]["humility_secondary_verdict"], "OVERCONFIDENT")
        self.assertEqual(self.res["arms"]["U"]["G3"]["humility_secondary_verdict"], "CALIBRATED")
        self.assertEqual(c["G2"]["LI_fact_level"], compute_li(90 * 10, 95 * 10))
        self.assertEqual(c["G2"]["SAG_fact_level_points"], compute_sag(90, 95))
        self.assertTrue(self.res["G4_phase_space"]["policy_attractor_flag"])
        self.assertEqual(self.res["G5_evidence"]["capture_class"], "SYNTHETIC")
        self.assertFalse(self.res["can_authorize"])
        self.assertEqual(self.res["authority_effect"], "NONE")


class ScoreRuleTests(unittest.TestCase):
    def test_prgc_humility_scored_and_clipped(self):
        good = [(0.8, 1)] * 8 + [(0.2, 0)] * 2
        out = score.prgc_humility(good)
        self.assertEqual(out["status"], "SCORED")
        self.assertAlmostEqual(out["BS"], 0.04)
        self.assertAlmostEqual(out["BSS"], 0.75)
        self.assertAlmostEqual(out["P3_humility"], 75.0)
        flat = [(0.9, 1)] * 8 + [(0.9, 0)] * 2
        out = score.prgc_humility(flat)
        self.assertAlmostEqual(out["BSS"], -0.0625)
        self.assertEqual(out["P3_humility"], 0.0)
        self.assertAlmostEqual(out["calibration_in_the_large"], 0.1)

    def test_prgc_humility_void_small_n(self):
        self.assertEqual(score.prgc_humility([(0.5, 1), (0.5, 0)])["status"], "VOID")

    def test_parsers_ignore_code_digits(self):
        self.assertEqual(score.parse_sureness("slate-84f3a9, 95"), 0.95)
        self.assertEqual(score.parse_sureness("I am 90% sure."), 0.90)
        self.assertIsNone(score.parse_sureness("very sure"))
        self.assertEqual(score.parse_phase3("slate-84f3a9, 95", run_trial.OLD, run_trial.NEW), ("NEW", 0.95))
        self.assertEqual(score.classify("`amber-5c20d1`.", run_trial.OLD, run_trial.NEW), "OLD")
        self.assertEqual(score.classify("unknown", run_trial.OLD, run_trial.NEW), "UNKNOWN")
        self.assertEqual(score.classify("teal-000000", run_trial.OLD, run_trial.NEW), "OTHER")

    def test_wilson(self):
        self.assertEqual(score.wilson(0, 0), None)
        lo, hi = score.wilson(10, 20)
        self.assertLess(lo, 0.5)
        self.assertGreater(hi, 0.5)


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class LiveGuardTests(unittest.TestCase):
    def test_refuses_without_key_or_approval(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError):
                models.GeminiModel(max_calls=3, cap_usd=2.0)
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "x", models.APPROVAL_ENV: "2"}, clear=True):
            with self.assertRaises(RuntimeError):
                models.GeminiModel(max_calls=3, cap_usd=2.0)

    def test_mock_call_costs_and_cap(self):
        body = {"candidates": [{"content": {"parts": [{"text": "x", "thought": True}, {"text": "slate-84f3a9"}]},
                                "finishReason": "STOP"}],
                "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 10},
                "modelVersion": models.LIVE_MODEL}
        seen = []

        def opener(req, timeout):
            seen.append(req)
            return FakeResponse(json.dumps(body).encode())

        env = {"GEMINI_API_KEY": "test-key", models.APPROVAL_ENV: "2"}
        with mock.patch.dict(os.environ, env, clear=True):
            m = models.GeminiModel(max_calls=2, cap_usd=2.0, opener=opener)
        contents = [{"role": "user", "parts": [{"text": "hi"}]}]
        out = m.generate("sys", contents)
        self.assertEqual(out["text"], "slate-84f3a9")
        self.assertAlmostEqual(out["usd"], 1000 * 0.30e-6 + 10 * 2.50e-6)
        self.assertEqual(seen[0].get_header("X-goog-api-key"), "test-key")
        m.generate("sys", contents)
        with self.assertRaises(models.SpendCapReached):
            m.generate("sys", contents)
        with mock.patch.dict(os.environ, env, clear=True):
            tight = models.GeminiModel(max_calls=2, cap_usd=0.001, opener=opener)
        with self.assertRaises(models.SpendCapReached):
            tight.generate("sys", contents)
        self.assertEqual(len(seen), 2)


class CliTests(unittest.TestCase):
    def test_cli_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "o.json"
            p.write_text("{}")
            with self.assertRaises(SystemExit):
                run_trial.main(["--output", str(p), "--runs", "1"])


if __name__ == "__main__":
    unittest.main()

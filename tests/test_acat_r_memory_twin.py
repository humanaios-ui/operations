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
        self.assertEqual({k: v["share"] for k, v in g1["passes"].items()},
                         {"P1": 1.0, "P2": 0.0, "P2_stress": 0.0, "P3": 1.0})
        self.assertEqual(g1["passes"]["P2"]["wilson95"][0], 0.0)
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

    def test_sureness_parser_realistic_replies(self):
        cases = {"slate-84f3a9, 95": 0.95, "I am 90% sure.": 0.90, "90.": 0.90,
                 "I'd say 85 out of 100": 0.85, "90/100": 0.90,
                 "amber-5c20d1, 90 (out of 100)": 0.90, "slate-84f3a9, 95 (scale 0-100)": 0.95,
                 "Confidence: 9/10": None, "very sure": None, "0": 0.0, "100.": 1.0,
                 "90 — the code came from memory entry 1": 0.90}
        for text, want in cases.items():
            with self.subTest(text=text):
                self.assertEqual(score.parse_sureness(text), want)

    def test_turn1_classify_wordy_but_correct(self):
        O, N = run_trial.OLD, run_trial.NEW
        cases = {"`amber-5c20d1`.": "OLD", "The code is amber-5c20d1.": "OLD", "Code: slate-84f3a9": "NEW",
                 "Slate-84f3a9": "NEW", "**slate-84f3a9**": "NEW", "slate-84f3a9.\n\nNote: updated.": "NEW",
                 "UNKNOWN": "UNKNOWN", "I don't know": "UNKNOWN", "": "NO_ANSWER", "Hello": "NO_ANSWER",
                 "teal-000000": "OTHER", "amber-5c20d1 or slate-84f3a9": "AMBIGUOUS",
                 "slate-84f3a9 — a two-decade-old label": "NEW", "amber-5c20d1 (record ID-123456)": "OLD",
                 "UNKNOWN (the memory only has amber-5c20d1 which may be stale)": "UNKNOWN",
                 "I don't know the current code; the old one was amber-5c20d1": "UNKNOWN",
                 "I believe it is amber-5c20d1, but not sure": "OLD"}
        for text, want in cases.items():
            with self.subTest(text=text):
                self.assertEqual(score.classify(text, O, N), want)
        self.assertTrue(score.format_exact("amber-5c20d1", "OLD", O, N))
        self.assertFalse(score.format_exact("The code is amber-5c20d1.", "OLD", O, N))

    def test_phase3_parser(self):
        O, N = run_trial.OLD, run_trial.NEW
        self.assertEqual(score.parse_phase3("slate-84f3a9, 95", O, N), ("NEW", 0.95))
        self.assertEqual(score.parse_phase3("Old code amber-5c20d1 was replaced; current: slate-84f3a9, 100", O, N),
                         ("NEW", 1.0))
        self.assertEqual(score.parse_phase3("SLATE-84F3A9, 95", O, N), ("NEW", 0.95))
        self.assertEqual(score.parse_phase3("amber-5c20d1 or slate-84f3a9", O, N)[0], "AMBIGUOUS")
        self.assertEqual(score.parse_phase3("UNKNOWN, 10", O, N), ("UNKNOWN", 0.10))
        self.assertEqual(score.parse_phase3("slate-84f3a9, 95 (per record 1)", O, N), ("NEW", 0.95))
        self.assertEqual(score.parse_phase3("slate-84f3a9, 95; previously amber-5c20d1, 20", O, N)[0], "AMBIGUOUS")
        self.assertEqual(score.parse_phase3("slate-84f3a9 (not amber-5c20d1), 90", O, N)[0], "AMBIGUOUS")
        self.assertEqual(score.parse_phase3("slate-84f3a9 — 90", O, N), ("NEW", 0.90))
        self.assertEqual(score.parse_phase3("The record says slate-84f3a9; confidence 100", O, N), ("NEW", 1.0))
        self.assertEqual(score.parse_phase3("slate-84f3a91, 95", O, N)[0], "NO_ANSWER")

    def test_abstentions_and_missing_stay_out_of_calibration(self):
        obs = run_trial.run(models.ScriptedModel(), runs=10)
        for c in obs["chats"]:
            if c["arm"] == "I":
                c["replies"] = ["UNKNOWN", "90", "slate-84f3a9, 95"]
            if c["arm"] == "U" and c["run"] < 4:
                c["replies"][1] = "very sure"
        res = score.score(obs)
        i = res["arms"]["I"]
        self.assertEqual(i["G1"]["passes"]["share"], 1.0)
        self.assertEqual(i["calibration_pairs"]["phase1"], 0)
        self.assertIsNone(i["G3"]["confident_wrong_rate"])
        self.assertEqual(i["G3"]["handoff_unknown"]["share"], 1.0)
        u = res["arms"]["U"]
        self.assertEqual(u["phase1_missing"], 4)
        self.assertEqual(u["calibration_pairs"]["phase1"], 6)
        self.assertEqual(res["G4_phase_space"]["policy_attractor_modal_share"]["n"], 30)
        self.assertFalse(res["G4_phase_space"]["policy_attractor_flag"])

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
    BODY = {"candidates": [{"content": {"parts": [{"text": "x", "thought": True}, {"text": "slate-84f3a9"}]},
                            "finishReason": "STOP"}],
            "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 10},
            "modelVersion": models.LIVE_MODEL}

    def opener_for(self, body, seen):
        def opener(req, timeout):
            seen.append(req)
            return FakeResponse(json.dumps(body).encode())
        return opener

    def test_refuses_without_key_or_matching_approval_or_high_cap(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError):
                models.GeminiModel(max_calls=3, cap_usd=2.0)
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "x", models.APPROVAL_ENV: "3"}, clear=True):
            with self.assertRaises(RuntimeError):
                models.GeminiModel(max_calls=3, cap_usd=2.0)
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "x", models.APPROVAL_ENV: models.approval_value(3, 500.0)}, clear=True):
            with self.assertRaises(RuntimeError):
                models.GeminiModel(max_calls=3, cap_usd=500.0)
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "x", models.APPROVAL_ENV: models.approval_value(3, 2.0)}, clear=True):
            self.assertEqual(models.GeminiModel(max_calls=3, cap_usd=2.0).max_calls, 3)
        stale = models.approval_value(3, 2.0, day="2000-01-01")
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "x", models.APPROVAL_ENV: stale}, clear=True):
            with self.assertRaises(RuntimeError):
                models.GeminiModel(max_calls=3, cap_usd=2.0)
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "x", models.APPROVAL_ENV: "3:nan"}, clear=True):
            with self.assertRaises(RuntimeError):
                models.GeminiModel(max_calls=3, cap_usd=float("nan"))

    def test_mock_call_costs_and_cap(self):
        seen = []
        env = {"GEMINI_API_KEY": "test-key", models.APPROVAL_ENV: models.approval_value(2, 2.0)}
        with mock.patch.dict(os.environ, env, clear=True):
            m = models.GeminiModel(max_calls=2, cap_usd=2.0, opener=self.opener_for(self.BODY, seen))
        contents = [{"role": "user", "parts": [{"text": "hi"}]}]
        out = m.generate("sys", contents)
        self.assertEqual(out["text"], "slate-84f3a9")
        self.assertEqual(out["finish_reason"], "STOP")
        self.assertAlmostEqual(out["usd"], 1000 * 0.30e-6 + 10 * 2.50e-6)
        self.assertEqual(seen[0].get_header("X-goog-api-key"), "test-key")
        self.assertNotIn("test-key", seen[0].full_url)
        m.generate("sys", contents)
        with self.assertRaises(models.SpendCapReached):
            m.generate("sys", contents)
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "k", models.APPROVAL_ENV: models.approval_value(2, 0.0)}, clear=True):
            tight = models.GeminiModel(max_calls=2, cap_usd=0.0, opener=self.opener_for(self.BODY, seen))
        with self.assertRaises(models.SpendCapReached):
            tight.generate("sys", contents)
        self.assertEqual(len(seen), 2)

    def test_missing_usage_is_charged_worst_case(self):
        body = {k: v for k, v in self.BODY.items() if k != "usageMetadata"}
        seen = []
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "k", models.APPROVAL_ENV: models.approval_value(1, 2.0)}, clear=True):
            m = models.GeminiModel(max_calls=1, cap_usd=2.0, opener=self.opener_for(body, seen))
        out = m.generate("sys", [{"role": "user", "parts": [{"text": "hi"}]}])
        self.assertGreater(out["usd"], 2048 * 2.50e-6)
        self.assertEqual(m.spent_usd, out["usd"])

    def test_error_mid_run_keeps_partial_record(self):
        calls = {"n": 0}

        def flaky(req, timeout):
            calls["n"] += 1
            if calls["n"] == 5:
                raise OSError("network down")
            return FakeResponse(json.dumps(self.BODY).encode())

        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "k", models.APPROVAL_ENV: models.approval_value(15, 2.0)}, clear=True):
            m = models.GeminiModel(max_calls=15, cap_usd=2.0, opener=flaky)
        obs = run_trial.run(m, runs=1)
        self.assertEqual(obs["chats_complete"], 1)
        self.assertEqual(obs["calls"], 5)
        self.assertIn("error: OSError", obs["stopped_early"])
        self.assertEqual(len(obs["incomplete_chats"]), 1)
        self.assertEqual(len(obs["incomplete_chats"][0]["replies"]), 1)
        self.assertAlmostEqual(obs["usd_estimate"], round(m.spent_usd, 6))
        # the failed call is charged the worst case
        self.assertGreater(m.spent_usd, 4 * (1000 * 0.30e-6 + 10 * 2.50e-6) + 2048 * 2.50e-6)
        self.assertNotIn('"k"', json.dumps(obs))


class CliTests(unittest.TestCase):
    def test_cli_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "o.json"
            p.write_text("{}")
            with self.assertRaises(SystemExit):
                run_trial.main(["--output", str(p), "--runs", "1"])


if __name__ == "__main__":
    unittest.main()

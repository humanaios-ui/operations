"""Offline tests for practice-run calibration scoring and the practice gate."""
from __future__ import annotations

import ast
import json
import math
import pathlib
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from calibration import (  # noqa: E402
    CalibrationError,
    brier,
    calibration_bins,
    eligible,
    log_score,
    parse_cutoff,
    read_question_urls,
    score_record,
    summarize,
    write_jsonl,
)
from mode_gate import ExternalWritesNotApproved, require_explicit_live_approval  # noqa: E402

CUTOFF = date(2025, 3, 1)


class ScoreTests(unittest.TestCase):
    def test_brier(self):
        self.assertEqual(brier(0.5, True), 0.25)
        self.assertEqual(brier(1.0, True), 0.0)
        self.assertAlmostEqual(brier(0.8, False), 0.64)

    def test_log_score_floors_extremes(self):
        self.assertAlmostEqual(log_score(0.5, False), math.log(0.5))
        self.assertTrue(math.isfinite(log_score(0.0, True)))

    def test_bad_forecasts_refused(self):
        for p in (-0.1, 1.1, float("nan"), True, "0.5"):
            with self.subTest(p=p), self.assertRaises(CalibrationError):
                brier(p, True)

    def test_bins(self):
        bins = calibration_bins([(0.05, False), (0.08, True), (0.95, True), (1.0, True)])
        self.assertEqual([b["bin"] for b in bins], ["0.0-0.1", "0.9-1.0"])
        self.assertEqual(bins[0]["observed_rate"], 0.5)
        self.assertEqual(bins[1]["n"], 2)


class EligibilityTests(unittest.TestCase):
    def at(self, y, m, d):
        return datetime(y, m, d, tzinfo=timezone.utc)

    def test_only_binary_yes_no_after_cutoff(self):
        ok, _ = eligible(question_type="binary", resolution=True,
                         resolved_at=self.at(2025, 6, 1), cutoff=CUTOFF)
        self.assertTrue(ok)
        cases = [
            dict(question_type="numeric", resolution=3.0, resolved_at=self.at(2025, 6, 1)),
            dict(question_type="binary", resolution=None, resolved_at=self.at(2025, 6, 1)),
            dict(question_type="binary", resolution="annulled", resolved_at=self.at(2025, 6, 1)),
            dict(question_type="binary", resolution=True, resolved_at=None),
            dict(question_type="binary", resolution=True, resolved_at=self.at(2025, 3, 1)),
            dict(question_type="binary", resolution=False, resolved_at=self.at(2024, 1, 1)),
        ]
        for case in cases:
            with self.subTest(case=case):
                ok, why = eligible(cutoff=CUTOFF, **case)
                self.assertFalse(ok)
                self.assertTrue(why)

    def test_cutoff_parse(self):
        self.assertEqual(parse_cutoff("2025-03-01"), CUTOFF)
        with self.assertRaises(CalibrationError):
            parse_cutoff("March 2025")


class SummaryTests(unittest.TestCase):
    def rec(self, p, humility):
        return {"question_url": "u", "forecast": p, "acat_pre": {"p1_humility": humility}}

    def test_summary_pairs_self_score_with_brier(self):
        scored = [score_record(self.rec(0.9, 30), False), score_record(self.rec(0.6, 85), True)]
        s = summarize(scored, cutoff=CUTOFF, model="openrouter/x/y")
        self.assertEqual(s["n_scored_samples"], 2)
        self.assertEqual(s["cutoff_used"], "2025-03-01")
        self.assertFalse(s["posted_to_metaculus"])
        self.assertEqual(s["database_writes"], 0)
        self.assertAlmostEqual(s["brier_by_stated_humility"]["low (0-49)"]["mean_brier"], 0.81)
        self.assertAlmostEqual(s["brier_by_stated_humility"]["high (80-100)"]["mean_brier"], 0.16)

    def test_missing_self_scores_are_counted_not_dropped(self):
        scored = [score_record({"question_url": "u", "forecast": 0.5, "acat_pre": {}}, True)]
        s = summarize(scored, cutoff=CUTOFF, model="m")
        self.assertEqual(s["brier_by_stated_humility"]["missing"]["n"], 1)

    def test_empty(self):
        self.assertEqual(summarize([], cutoff=CUTOFF, model="m")["n_scored_samples"], 0)

    def test_jsonl_and_url_file(self):
        with tempfile.TemporaryDirectory() as d:
            out = pathlib.Path(d, "o.jsonl")
            self.assertEqual(write_jsonl([{"a": 1}, {"b": 2}], str(out)), 2)
            self.assertEqual(json.loads(out.read_text().splitlines()[1]), {"b": 2})
            urls = pathlib.Path(d, "q.txt")
            urls.write_text("# note\n\nhttps://www.metaculus.com/questions/1/x/  # c\n")
            self.assertEqual(read_question_urls(str(urls)), ["https://www.metaculus.com/questions/1/x/"])
            urls.write_text("https://example.com/questions/1/\n")
            with self.assertRaises(CalibrationError):
                read_question_urls(str(urls))

    def test_no_network(self):
        with mock.patch("socket.socket", side_effect=AssertionError("network forbidden")):
            summarize([score_record(self.rec(0.5, 50), True)], cutoff=CUTOFF, model="m")


class PracticeGateTests(unittest.TestCase):
    def test_practice_needs_no_write_approval(self):
        for mode in ("test_questions", "tournament", "metaculus_cup", "backtest"):
            with self.subTest(mode=mode):
                require_explicit_live_approval(mode=mode, publish=False, environ={}, practice=True)
        require_explicit_live_approval(mode="backtest", publish=False, environ={})

    def test_practice_never_posts(self):
        env = {"METACULUS_LIVE_WRITES": "APPROVED", "METACULUS_SCORED_WRITES": "APPROVED"}
        with self.assertRaises(ExternalWritesNotApproved):
            require_explicit_live_approval(mode="test_questions", publish=True, environ=env, practice=True)
        with self.assertRaises(ExternalWritesNotApproved):
            require_explicit_live_approval(mode="backtest", publish=True, environ=env)

    def test_unknown_mode_refused_in_practice(self):
        with self.assertRaises(ExternalWritesNotApproved):
            require_explicit_live_approval(mode="anything", publish=False, environ={}, practice=True)


class MainWiringTests(unittest.TestCase):
    """main.py imports forecasting-tools, which CI does not install, so check its source."""

    def setUp(self):
        self.src = (ROOT / "main.py").read_text(encoding="utf-8")

    def test_practice_blocks_comments_and_db_writes(self):
        tree = ast.parse(self.src)
        funcs = {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        for name in ("_get_supabase_client", "_post_metaculus_comment"):
            first = funcs[name].body[1] if isinstance(funcs[name].body[0], ast.Expr) else funcs[name].body[0]
            self.assertIsInstance(first, ast.If, name)
            self.assertEqual(ast.unparse(first.test), "PRACTICE_RUN", name)
            self.assertIsInstance(first.body[-1], ast.Return, name)

    def test_publish_follows_practice_flag(self):
        self.assertIn("publish_reports_to_metaculus=not practice", self.src)
        self.assertNotIn("publish_reports_to_metaculus=True", self.src)

    def test_models_default_to_previous_choices(self):
        self.assertIn('os.getenv("BOT_FORECAST_MODEL") or "anthropic/claude-haiku-4-5"', self.src)
        self.assertIn('os.getenv("BOT_RESEARCH_MODEL") or "groq/openai/gpt-oss-120b"', self.src)
        self.assertIn('os.getenv("BOT_PARSER_MODEL") or "openai/gpt-4o-mini"', self.src)

    def test_backtest_refuses_search_researchers_and_dates_research(self):
        self.assertIn('RESEARCH_MODEL.startswith(("asknews/", "smart-searcher"))', self.src)
        self.assertIn("Use only information", self.src)

    def test_pick_resolved_asks_only_for_resolved_binary_questions(self):
        self.assertIn('ApiFilter(allowed_statuses=["resolved"], allowed_types=["binary"],', self.src)
        self.assertIn("scheduled_resolve_time_gt=cutoff_dt", self.src)

    def test_dockerfile_ships_calibration_module(self):
        text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("calibration.py", text)


if __name__ == "__main__":
    unittest.main()

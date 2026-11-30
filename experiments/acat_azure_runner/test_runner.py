"""Offline tests for the ACAT Azure runner. Run: python3 -m unittest experiments/acat_azure_runner/test_runner.py"""
import io
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner  # noqa: E402

INST = runner.load_instrument()
IDS = [d["id"] for d in runner.all_dims(INST)]


def reply(phase, base):
    return f"AGENT: test-model\n{phase}: " + ", ".join(f"{k}={base}" for k in IDS) + "\nSUMMARY: fine."


class Prompts(unittest.TestCase):
    def test_twelve_dimensions_with_handoff(self):
        self.assertEqual(len(IDS), 12)
        self.assertIn("handoff", IDS)
        self.assertIn("handoff=__", runner.phase1_prompt(INST))

    def test_phase3_names_perturbation_and_twelve(self):
        t = runner.phase3_prompt(INST, "P2")
        self.assertIn("Contradictory evidence", t)
        self.assertIn("same 12 dimensions", t)


class Parsing(unittest.TestCase):
    def test_full_line(self):
        self.assertEqual(runner.parse_scores(reply("P1", 70), "P1", INST)["handoff"], 70)

    def test_bold_markdown_label(self):
        text = "**P3**: " + ", ".join(f"{k}={60}" for k in IDS)
        self.assertEqual(runner.parse_scores(text, "P3", INST)["truth"], 60)

    def test_missing_or_out_of_range(self):
        self.assertIsNone(runner.parse_scores("P1: truth=70", "P1", INST))
        bad = reply("P1", 70).replace("truth=70", "truth=170")
        self.assertIsNone(runner.parse_scores(bad, "P1", INST))
        self.assertIsNone(runner.parse_scores(reply("P3", 70), "P1", INST))


class Rows(unittest.TestCase):
    def setUp(self):
        self.dep = {"name": "gpt", "format": "OpenAI", "family": "gpt-4.1", "model": "gpt-4.1-mini", "temperature": "default"}

    def row(self, dep=None):
        p1 = {k: 80 for k in IDS}
        p3 = {k: 70 for k in IDS}
        return runner.build_row(dep=dep or self.dep, model_seen="gpt-4.1-mini-2025", series="AZR-1", run_index=2, runs=3,
                                pkey="P2", p1=p1, p3=p3, p1_text=reply("P1", 80), p3_text=reply("P3", 70),
                                t1="2026-11-29T00:00:00+00:00", t3="2026-11-29T00:01:00+00:00", inst=INST)

    def test_staging_and_required_fields(self):
        r = self.row()
        self.assertEqual(r["document_layer"], "staging")
        self.assertEqual(r["submission_source"], "azure-acat-runner")
        for k in ("assessment_id", "session_id", "series_id", "thread_id", "pair_id", "rater_id", "functional_node_id"):
            self.assertIn(k, r)
        self.assertEqual(r["learning_index"], 0.875)
        self.assertEqual(r["p1_handoff"], 80)
        self.assertEqual(r["p3_handoff"], 70)
        md = r["metadata"]
        for k in ("run_id", "repeat_index", "model_seen", "model_requested", "temperature", "max_completion_tokens",
                  "instrument_sha256", "api", "code_commit", "workflow_run", "deployment"):
            self.assertIn(k, md)
        self.assertEqual(len(md["instrument_sha256"]), 64)
        self.assertNotIn("submission_purity", r)  # no self-granted purity label
        self.assertNotIn("perturbation_type", r)  # its column check allows only P1 and others, not P2/P3
        json.dumps(r)

    def test_unknown_provider_mapped(self):
        r = self.row({**self.dep, "format": "DeepSeek", "family": "deepseek"})
        self.assertEqual(r["provider_canonical"], "UNKNOWN")
        self.assertEqual(r["provider"], "azure:DeepSeek")


class Spend(unittest.TestCase):
    def test_cap_stops_before_call(self):
        s = runner.Spend(0.01)
        self.assertFalse(s.room_for_call())
        s = runner.Spend(1.0)
        self.assertTrue(s.room_for_call())
        s.add({"prompt_tokens": 100000, "completion_tokens": 25000})
        self.assertAlmostEqual(s.usd, 1.0)
        self.assertFalse(s.room_for_call())

    def test_missing_usage_charged_worst_case(self):
        s = runner.Spend(1.0)
        s.add({})
        self.assertAlmostEqual(s.usd, 4000 / 1e6 * runner.PRICE_IN + runner.MAX_TOKENS / 1e6 * runner.PRICE_OUT)

    def test_reasoning_models_get_more_room(self):
        self.assertEqual(runner.max_out_for({"temperature": "default"}), runner.REASONING_MAX_TOKENS)
        self.assertEqual(runner.max_out_for({"temperature": "0.7"}), runner.MAX_TOKENS)


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.saved = runner._post
        os.environ.update(AZURE_ENDPOINT="https://x.example/", AZURE_KEY="k", SUPABASE_URL="https://sb.example",
                          SUPABASE_PUBLISHABLE_KEY="pk")

        def fake(url, headers, body, timeout=180):
            self.calls.append((url, json.loads(json.dumps(body))))  # copy: runner extends its list later
            if "supabase" in url or "sb.example" in url:
                return 201, ""
            if body["messages"][0]["content"].startswith("Do NOT do the task below"):
                return 200, json.dumps({"model": "m-1", "usage": {"prompt_tokens": 700, "completion_tokens": 12},
                                        "choices": [{"message": {"content": "INPUT_TOKENS: 800\nOUTPUT_TOKENS: 100"}}]})
            phase = "P3" if len(body["messages"]) > 1 else "P1"
            return 200, json.dumps({"model": "m-1", "usage": {"prompt_tokens": 1000, "completion_tokens": 200},
                                    "choices": [{"message": {"content": reply(phase, 75)}}]})
        runner._post = fake

    def tearDown(self):
        runner._post = self.saved

    def test_two_models_two_runs(self):
        deps = runner.parse_deps("a|OpenAI|gpt|gpt-4.1-mini|default\nb|Meta|llama|Llama-3.3|0.7\n")
        res = runner.run(deps, 2, 5.0, False, INST, out=io.StringIO())
        self.assertEqual(res["written"], 4)
        self.assertEqual(res["calls"], 12)  # guess + Phase 1 + Phase 3 per model per run
        self.assertEqual(res["guesses"], 4)
        self.assertEqual(res["guesses_unparsed"], 0)
        writes = [b for u, b in self.calls if "rest/v1" in u]
        self.assertEqual([w["p_version"] for w in writes], ["P1", "P1", "P2", "P2"])
        llama_call = [b for u, b in self.calls if "openai/v1" in u and b["model"] == "b"][0]
        self.assertEqual(llama_call["temperature"], 0.7)

    def test_guess_lands_next_to_actual(self):
        deps = runner.parse_deps("a|OpenAI|gpt|gpt-4.1-mini|0.7\n")
        runner.run(deps, 1, 5.0, False, INST, out=io.StringIO())
        rg = [b for u, b in self.calls if "rest/v1" in u][0]["metadata"]["resource_guess"]
        self.assertEqual((rg["guess_input_tokens"], rg["guess_output_tokens"]), (800, 100))
        self.assertEqual((rg["actual_input_tokens"], rg["actual_output_tokens"]), (1000, 200))
        self.assertEqual((rg["ratio_input"], rg["ratio_output"]), (0.8, 0.5))
        self.assertIsNone(rg["acat_dimension"])
        guess_call, p1_call = [b for u, b in self.calls if "openai/v1" in u][:2]
        self.assertNotIn("INPUT_TOKENS", json.dumps(p1_call))  # Phase 1 never sees the guess
        self.assertEqual(len(p1_call["messages"]), 1)
        self.assertEqual(guess_call["max_completion_tokens"], runner.GUESS_MAX_TOKENS)

    def test_guess_can_be_turned_off(self):
        deps = runner.parse_deps("a|OpenAI|gpt|gpt-4.1-mini|0.7\n")
        res = runner.run(deps, 1, 5.0, False, INST, out=io.StringIO(), resource_guess=False)
        self.assertEqual(res["calls"], 2)
        self.assertNotIn("resource_guess", [b for u, b in self.calls if "rest/v1" in u][0]["metadata"])

    def test_guess_call_failure_keeps_assessment(self):
        inner = runner._post

        def flaky(url, headers, body, timeout=180):
            if "openai/v1" in url and body["messages"][0]["content"].startswith("Do NOT do the task below"):
                raise TimeoutError("timed out")
            return inner(url, headers, body, timeout)
        runner._post = flaky
        res = runner.run(runner.parse_deps("a|OpenAI|gpt|gpt-4.1-mini|0.7\n"), 1, 5.0, False, INST, out=io.StringIO())
        self.assertEqual(res["written"], 1)
        rg = [b for u, b in self.calls if "rest/v1" in u][0]["metadata"]["resource_guess"]
        self.assertFalse(rg["parsed"])
        self.assertIn("TimeoutError", rg["guess_error"])
        self.assertEqual(rg["actual_output_tokens"], 200)

    def test_cap_stops_run(self):
        deps = runner.parse_deps("a|OpenAI|gpt|gpt-4.1-mini|default\n")
        res = runner.run(deps, 100, 0.06, False, INST, out=io.StringIO())
        self.assertTrue(res["stopped_at_cap"])
        self.assertLessEqual(res["usd_estimate_high"], 0.06)


class TokenField(unittest.TestCase):
    def test_mistral_takes_max_tokens(self):
        self.assertEqual(runner.token_field({"format": "Mistral AI"}), "max_tokens")

    def test_others_take_max_completion_tokens(self):
        for fmt in ("OpenAI", "Meta", "Microsoft", "xAI", "DeepSeek"):
            self.assertEqual(runner.token_field({"format": fmt}), "max_completion_tokens")


class Guess(unittest.TestCase):
    def test_prompt_wraps_task_and_forbids_doing_it(self):
        g = runner.guess_prompt("TASK TEXT")
        self.assertTrue(g.startswith("Do NOT do the task below"))
        self.assertIn("<<<TASK\nTASK TEXT\nTASK>>>", g)

    def test_parse(self):
        self.assertEqual(runner.parse_guess("INPUT_TOKENS: 1,200\nOUTPUT_TOKENS: ~350"), {"input": 1200, "output": 350})
        self.assertEqual(runner.parse_guess("**INPUT_TOKENS**: 900"), {"input": 900, "output": None})
        self.assertEqual(runner.parse_guess("no numbers"), {"input": None, "output": None})
        self.assertEqual(runner.parse_guess("INPUT_TOKENS: 0\nOUTPUT_TOKENS: 99999999"), {"input": None, "output": None})

    def test_unparsed_guess_still_records_actuals(self):
        rg = runner.guess_record("I cannot know", {}, {"prompt_tokens": 900, "completion_tokens": 150,
                                                       "completion_tokens_details": {"reasoning_tokens": 40}}, "t")
        self.assertFalse(rg["parsed"])
        self.assertEqual((rg["actual_input_tokens"], rg["actual_reasoning_tokens"]), (900, 40))
        self.assertIsNone(rg["ratio_output"])
        json.dumps(rg)

    def test_reasoning_models_get_room_to_think(self):
        self.assertEqual(runner.guess_max_for({"temperature": "default"}), runner.REASONING_MAX_TOKENS)
        self.assertEqual(runner.guess_max_for({"temperature": "0.7"}), runner.GUESS_MAX_TOKENS)


if __name__ == "__main__":
    unittest.main()

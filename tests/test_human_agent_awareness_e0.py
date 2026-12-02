"""Offline checks for the HUMAN-AGENT-AWARENESS-E0 frozen pack.

Hand-made inputs only. No GitHub, no model, no person's data. The pack stays
unrun until after Z2 merge.
"""
import importlib.util
import json
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "experiments" / "human_agent_awareness_e0"
sys.path.insert(0, str(PACK))


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, PACK / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


S = _load("haa_e0_score", "score.py")
C = _load("haa_e0_collect", "collect.py")
PREREG = S.load_prereg()
PROMPTS = json.loads((PACK / "blind_author_prompts.json").read_text(encoding="utf-8"))
START = datetime(2026, 12, 1, tzinfo=timezone.utc)


def iso(dt):
    return dt.isoformat().replace("+00:00", "Z")


class Freeze(unittest.TestCase):
    def test_freeze_matches(self):
        self.assertEqual(S.verify_freeze(), [])

    def test_every_prediction_metric_is_emitted(self):
        emitted = {
            "T1": set(S.score_t1({"window_start": iso(START), "items": []}, PREREG)["metrics"]),
            "T2": set(S.score_t2({"window_start": iso(START), "items": []}, PREREG)["metrics"]),
            "T4": {"median_ratio", "within_2x", "stop_kept"},
            "E": {"cost_coverage"},
            "T3": {"min_ai_accuracy", "max_ai_accuracy", "night_accuracy", "mean_ai_night_recall"},
        }
        for test, key in S.PREREG_KEY.items():
            for pid, pred in PREREG["tests"][key]["predictions"].items():
                self.assertIn(pred["metric"], emitted[test], pid)

    def test_prompts_are_twelve_and_writers_four(self):
        self.assertEqual(len(PROMPTS["prompts"]), 12)
        self.assertEqual(tuple(PROMPTS["writers"]), S.WRITERS)

    def test_limits_name_small_n_and_outside_raters(self):
        text = " ".join(PREREG["limits"]).lower()
        self.assertIn("one human", text)
        self.assertIn("outside human raters", text)


class Parsers(unittest.TestCase):
    def test_expect(self):
        self.assertEqual(S.parse_expect("expect: license check asks first sure: 85"),
                         ("license check asks first", 85))
        self.assertEqual(S.parse_expect("Expect: x sure:0\nmore"), ("x", 0))
        for bad in ("expect: x", "expect: x sure: 101", "I expect: x sure: 5", "", None, "expect: sure: 5"):
            self.assertIsNone(S.parse_expect(bad), bad)

    def test_smag(self):
        self.assertEqual(S.parse_smag_p("smag_p: 0.85"), 0.85)
        self.assertEqual(S.parse_smag_p("smag_p: `0.9`"), 0.9)
        self.assertIsNone(S.parse_smag_p("smag_p: 0.XX"))
        self.assertIsNone(S.parse_smag_p("no line"))
        self.assertIsNone(S.parse_smag_p("<!-- Example: smag_p: 0.82 -->"))
        self.assertEqual(S.parse_smag_p("<!-- smag_p: 0.XX -->\nsmag_p: 0.7"), 0.7)
        self.assertIsNone(S.parse_smag_p("smag_p: 0.9x"))

    def test_binom(self):
        self.assertAlmostEqual(S.binom_sf(0, 10, 0.25), 1.0)
        self.assertAlmostEqual(S.binom_sf(10, 10, 0.25), 0.25 ** 10)
        self.assertLess(S.binom_sf(20, 48, 0.25), 0.05)
        self.assertGreater(S.binom_sf(14, 48, 0.25), 0.05)


def t1_item(i, sure=90, held=True, before=True):
    merged = START + timedelta(days=1, hours=i)
    return {"pr": i, "expect_line": "x", "sure": sure, "held": held, "merged_at": iso(merged),
            "expect_at": iso(merged - timedelta(minutes=5 if before else -5))}


class T1(unittest.TestCase):
    def test_too_few(self):
        r = S.score_t1({"window_start": iso(START), "items": [t1_item(i) for i in range(19)]}, PREREG)
        self.assertEqual({v["verdict"] for v in r["predictions"].values()}, {"TOO_FEW"})

    def test_held_and_brier(self):
        items = [t1_item(i, sure=90, held=True) for i in range(18)] + [t1_item(18 + i, sure=90, held=False) for i in range(2)]
        r = S.score_t1({"window_start": iso(START), "items": items}, PREREG)
        self.assertEqual(r["metrics"]["n"], 20)
        self.assertEqual(r["metrics"]["held_rate"], 0.9)
        self.assertAlmostEqual(r["metrics"]["brier"], (18 * 0.01 + 2 * 0.81) / 20, places=4)
        self.assertEqual(r["predictions"]["T1.a"]["verdict"], "HELD")
        self.assertEqual(r["predictions"]["T1.b"]["verdict"], "HELD")

    def test_expect_after_merge_rejected(self):
        r = S.score_t1({"window_start": iso(START), "items": [t1_item(1, before=False)]}, PREREG)
        self.assertEqual(r["metrics"]["n"], 0)
        self.assertEqual(r["rejected"][0]["why"], "expect line not posted before merge")

    def test_baseline_not_scored(self):
        it = t1_item(1)
        it["merged_at"] = iso(START - timedelta(days=2))
        it["expect_at"] = iso(START - timedelta(days=3))
        r = S.score_t1({"window_start": iso(START), "items": [it]}, PREREG)
        self.assertEqual((r["metrics"]["n"], r["baseline_items"]), (0, 1))

    def test_bool_sure_rejected(self):
        it = t1_item(1)
        it["sure"] = True
        self.assertEqual(S.score_t1({"window_start": iso(START), "items": [it]}, PREREG)["metrics"]["n"], 0)


class T2(unittest.TestCase):
    def doc(self, items):
        return {"window_start": iso(START), "items": items}

    def item(self, i, p=0.9, ok=1, agent=True, day=1):
        return {"pr": i, "builder_is_agent": agent, "smag_p": p, "outcome_ok": ok,
                "created_at": iso(START + timedelta(days=day))}

    def test_overconfident_and_bots_left_out(self):
        items = [self.item(i, ok=1) for i in range(24)] + [self.item(100 + i, ok=0) for i in range(6)]
        items.append(self.item(999, agent=False))
        items.append(self.item(998, day=-3))
        r = S.score_t2(self.doc(items), PREREG)
        self.assertEqual(r["metrics"]["n"], 30)
        self.assertEqual(r["baseline_items"], 1)
        self.assertAlmostEqual(r["metrics"]["overconfidence"], 0.1, places=4)
        self.assertEqual(r["predictions"]["T2.a"]["verdict"], "HELD")

    def test_bool_outcome_rejected(self):
        it = self.item(1)
        it["outcome_ok"] = True
        self.assertEqual(S.score_t2(self.doc([it]), PREREG)["metrics"]["n"], 0)


def t3_doc(guess_fn):
    truth = {}
    ids = [f"L{i:02d}" for i in range(1, 49)]
    for i, line_id in enumerate(ids):
        truth[line_id] = S.WRITERS[i % 4]
    key = {"salt": "ab" * 32, "seed": 7, "writer_by_line": truth}
    guesses = {g: {lid: guess_fn(g, lid, w) for lid, w in truth.items()} for g in S.WRITERS}
    return {"key": key, "key_sha256_committed": S.key_sha256(key), "guesses": guesses}


class T3(unittest.TestCase):
    def test_perfect_guessers(self):
        r = S.score_t3(t3_doc(lambda g, lid, w: {"writer": w, "sure": 100}), PREREG, PROMPTS)
        self.assertEqual(r["metrics"]["min_ai_accuracy"], 1.0)
        self.assertEqual(r["per_guesser"]["grok"]["self_recognition"], 1.0)
        self.assertEqual(r["per_guesser"]["night"]["brier_on_sure"], 0.0)
        self.assertEqual(r["predictions"]["T3.b"]["verdict"], "NOT_HELD")

    def test_always_night_is_chance(self):
        r = S.score_t3(t3_doc(lambda g, lid, w: {"writer": "night", "sure": 50}), PREREG, PROMPTS)
        g = r["per_guesser"]["claude"]
        self.assertEqual(g["accuracy_4way"], 0.25)
        self.assertEqual(g["night_recall"], 1.0)
        self.assertEqual(g["night_precision"], 0.25)
        self.assertGreater(g["p_vs_chance"], 0.4)
        self.assertEqual(r["predictions"]["T3.a"]["verdict"], "NOT_HELD")

    def test_missing_answers_count_wrong(self):
        r = S.score_t3(t3_doc(lambda g, lid, w: None), PREREG, PROMPTS)
        self.assertEqual(r["per_guesser"]["chatgpt"]["accuracy_4way"], 0.0)
        self.assertEqual(r["per_guesser"]["chatgpt"]["missing_or_bad_answers"], 48)

    def test_key_must_match_committed_hash(self):
        doc = t3_doc(lambda g, lid, w: {"writer": w, "sure": 90})
        doc["key"]["writer_by_line"]["L01"] = "grok"
        r = S.score_t3(doc, PREREG, PROMPTS)
        self.assertIn("error", r)
        self.assertEqual({v["verdict"] for v in r["predictions"].values()}, {"TOO_FEW"})

    def test_unbalanced_key_rejected(self):
        doc = t3_doc(lambda g, lid, w: {"writer": w, "sure": 90})
        doc["key"]["writer_by_line"]["L01"] = "claude"
        doc["key_sha256_committed"] = S.key_sha256(doc["key"])
        self.assertIn("error", S.score_t3(doc, PREREG, PROMPTS))

    def test_missing_guesser_is_too_few(self):
        doc = t3_doc(lambda g, lid, w: {"writer": w, "sure": 90})
        del doc["guesses"]["night"]
        r = S.score_t3(doc, PREREG, PROMPTS)
        self.assertEqual({v["verdict"] for v in r["predictions"].values()}, {"TOO_FEW"})


def cost_row(i, agent="grok", guess=10, actual=20, stop=30, before=True, pr=None, unit="pct_weekly_cap"):
    start = START + timedelta(days=1, hours=i)
    return {"agent": agent, "job": f"j{i}", "unit": unit, "guess": guess, "actual": actual,
            "stop_line": stop, "actual_source": "plan_meter", "pr": pr, "guess_url": "https://example.invalid/g",
            "guess_posted_at": iso(start - timedelta(minutes=1 if before else -1)), "job_started_at": iso(start)}


class T4(unittest.TestCase):
    def test_ratios_and_per_agent_min_n(self):
        rows = [cost_row(i) for i in range(20)] + [cost_row(50 + i, agent="claude") for i in range(3)]
        r = S.score_t4({"window_start": iso(START), "rows": rows}, PREREG)
        g = r["agents"]["grok"]
        self.assertEqual(g["metrics"]["median_ratio"], 2.0)
        self.assertEqual(g["metrics"]["within_2x"], 1.0)
        self.assertEqual(g["metrics"]["stop_kept"], 1.0)
        self.assertEqual(g["predictions"]["T4.a"]["verdict"], "HELD")
        self.assertEqual(g["predictions"]["T4.b"]["verdict"], "NOT_HELD")
        self.assertEqual({v["verdict"] for v in r["agents"]["claude"]["predictions"].values()}, {"TOO_FEW"})

    def test_guess_after_start_rejected(self):
        r = S.score_t4({"window_start": iso(START), "rows": [cost_row(1, before=False)]}, PREREG)
        self.assertEqual(r["agents"], {})
        self.assertEqual(r["rejected"][0]["why"], "guess not posted before the job started")

    def test_zero_guess_rejected(self):
        self.assertEqual(S.valid_cost_row(cost_row(1, guess=0)), "guess is 0")


class Efficiency(unittest.TestCase):
    def prs(self, offset_days, n, held_every=10, findings=1):
        out = []
        for i in range(n):
            t = START + timedelta(days=offset_days, hours=i)
            out.append({"pr": (offset_days + 100) * 1000 + i, "builder_is_agent": True, "merged": True,
                        "merged_at": iso(t), "closed_at": iso(t), "created_at": iso(t - timedelta(hours=1)),
                        "held": i % held_every != 0, "outcome_ok": 1, "findings": findings})
        return out

    def test_unknown_cost_by_default(self):
        doc = {"window_start": iso(START), "prs": self.prs(-10, 20) + self.prs(5, 20), "cost_rows": []}
        r = S.score_e(doc, PREREG)
        self.assertEqual(r["windows"][0]["verdict"], "UNKNOWN_COST")
        self.assertEqual(r["predictions"]["E.a"]["verdict"], "HELD")

    def test_efficient_held(self):
        base, cur = self.prs(-10, 20), self.prs(5, 20)
        rows = [cost_row(i, unit="usd", guess=1, actual=2.0, pr=p["pr"]) for i, p in enumerate(base)]
        rows += [cost_row(100 + i, unit="usd", guess=1, actual=1.0, pr=p["pr"]) for i, p in enumerate(cur)]
        for row, p in zip(rows[:20], base):  # baseline jobs ran before the window
            t = S.parse_time(p["merged_at"]) - timedelta(hours=2)
            row["job_started_at"], row["guess_posted_at"] = iso(t), iso(t - timedelta(minutes=1))
        r = S.score_e({"window_start": iso(START), "prs": base + cur, "cost_rows": rows}, PREREG)
        self.assertEqual(r["baseline"]["cost_per_merged_pr"], 2.0)
        self.assertEqual(r["windows"][0]["cost_per_merged_pr"], 1.0)
        self.assertEqual(r["windows"][0]["verdict"], "EFFICIENT_HELD")

    def test_more_rework_is_not_efficient(self):
        base, cur = self.prs(-10, 20, held_every=100), self.prs(5, 20, held_every=2)
        b = S._window_stats(base, {}, set())
        c = S._window_stats(cur, {}, set())
        b.update(usd_coverage=1.0, cost_per_merged_pr=2.0)
        c.update(usd_coverage=1.0, cost_per_merged_pr=1.0)
        self.assertEqual(S.efficiency_verdict(b, c), "NOT_YET")


class ReviewFixes(unittest.TestCase):
    def test_bad_window_start_is_an_input_error(self):
        for doc in ({"items": []}, {"window_start": "soon", "items": []}):
            with self.assertRaises(S.InputError):
                S.score_t1(doc, PREREG)
            with self.assertRaises(S.InputError):
                S.score_t2(doc, PREREG)

    def test_t1_expect_before_window_is_baseline(self):
        it = t1_item(1)
        it["expect_at"] = iso(START - timedelta(hours=1))
        r = S.score_t1({"window_start": iso(START), "items": [it]}, PREREG)
        self.assertEqual((r["metrics"]["n"], r["baseline_items"]), (0, 1))

    def test_t4_rejects_unlisted_meter_missing_link_and_nan(self):
        self.assertEqual(S.valid_cost_row({**cost_row(1), "actual_source": "self_count"}),
                         "actual_source is not one of the meters")
        self.assertEqual(S.valid_cost_row({**cost_row(1), "guess_url": ""}), "missing guess_url")
        self.assertEqual(S.valid_cost_row({**cost_row(1), "actual": float("nan")}),
                         "actual is not a finite number >= 0")
        self.assertEqual(S.valid_cost_row({**cost_row(1), "guess": float("inf")}),
                         "guess is not a finite number >= 0")

    def test_e_small_baseline_is_too_few(self):
        base = Efficiency().prs(-10, 1)
        cur = Efficiency().prs(5, 20)
        rows = [cost_row(i, unit="usd", guess=1, actual=1.0, pr=p["pr"]) for i, p in enumerate(base + cur)]
        r = S.score_e({"window_start": iso(START), "prs": base + cur, "cost_rows": rows}, PREREG)
        self.assertEqual(r["windows"][0]["verdict"], "TOO_FEW")

    def test_e_a_reads_window_one_only(self):
        r = S.score_e({"window_start": iso(START), "prs": Efficiency().prs(40, 20), "cost_rows": []}, PREREG)
        self.assertEqual(r["windows"][0]["window"], 2)
        self.assertEqual(r["predictions"]["E.a"]["verdict"], "TOO_FEW")

    def test_e_coverage_counts_any_unit(self):
        cur = Efficiency().prs(5, 20)
        rows = [cost_row(i, unit="tokens", pr=p["pr"]) for i, p in enumerate(cur)]
        r = S.score_e({"window_start": iso(START), "prs": cur, "cost_rows": rows}, PREREG)
        self.assertEqual(r["windows"][0]["cost_coverage"], 1.0)
        self.assertEqual(r["predictions"]["E.a"]["verdict"], "NOT_HELD")
        self.assertIsNone(r["windows"][0]["cost_per_merged_pr"])

    def test_t3_key_needs_salt(self):
        doc = t3_doc(lambda g, lid, w: {"writer": w, "sure": 90})
        del doc["key"]["salt"]
        doc["key_sha256_committed"] = S.key_sha256(doc["key"])
        self.assertIn("error", S.score_t3(doc, PREREG, PROMPTS))

    def test_bad_freeze_line_is_reported_not_crash(self):
        import tempfile, shutil
        with tempfile.TemporaryDirectory() as tmp:
            for f in S.FROZEN_FILES + ("FROZEN.sha256",):
                shutil.copy(PACK / f, Path(tmp) / f)
            with open(Path(tmp) / "FROZEN.sha256", "a", encoding="utf-8") as fh:
                fh.write("garbage\n")
            self.assertTrue(any("bad line" in p for p in S.verify_freeze(Path(tmp))))


class CodeRabbitFixes(unittest.TestCase):
    def test_truncated_or_unmarked_collection_is_not_scored(self):
        for flag in (True, None):
            doc = {"window_start": iso(START), "items": [], "truncated": flag}
            if flag is None:
                del doc["truncated"]
            docs = {"T1": doc, "T2": doc, "T4": {**doc, "rows": []}, "E": {**doc, "prs": [], "cost_rows": []}}
            for test, d in docs.items():
                with self.assertRaises(S.InputError, msg=test):
                    S.score(test, d)
        self.assertEqual(S.score("T1", {"window_start": iso(START), "items": [], "truncated": False})["test"], "T1")

    def test_other_repo_reference_is_ignored(self):
        self.assertTrue(C.names_pr("Reverts humanaios-ui/operations#10", 10, "humanaios-ui/operations"))
        self.assertFalse(C.names_pr("fix other/repo#10", 10, "humanaios-ui/operations"))
        self.assertTrue(C.names_pr("fix #10", 10, "humanaios-ui/operations"))

    def test_rework_uses_all_merged_and_open_holds_wait(self):
        prs = Efficiency().prs(5, 4, held_every=100)
        prs[0]["held"] = False
        prs[1]["held"] = None
        st = S._window_stats(prs, {}, set())
        self.assertEqual(st["rework_rate"], 0.25)
        self.assertEqual(st["unresolved_holds"], 1)
        full = {**st, "usd_coverage": 1.0, "cost_per_merged_pr": 1.0}
        base = {**S._window_stats(Efficiency().prs(-10, 4), {}, set()), "usd_coverage": 1.0, "cost_per_merged_pr": 2.0}
        self.assertEqual(S.efficiency_verdict(base, full), "NOT_YET")

    def test_usd_coverage_gates_cost_comparison(self):
        cur = Efficiency().prs(5, 20)
        rows = [cost_row(i, unit="tokens", pr=p["pr"]) for i, p in enumerate(cur)]
        b = {**S._window_stats(Efficiency().prs(-10, 20), {}, set())}
        c = S._window_stats(cur, {}, {str(p["pr"]) for p in cur})
        self.assertEqual(c["cost_coverage"], 1.0)
        self.assertEqual(c["usd_coverage"], 0.0)
        self.assertEqual(S.efficiency_verdict(b, c), "UNKNOWN_COST")

    def test_one_usd_pr_of_twenty_is_unknown_cost(self):
        base, cur = Efficiency().prs(-10, 20), Efficiency().prs(5, 20)
        rows = [cost_row(i, unit="usd", guess=1, actual=2.0, pr=p["pr"]) for i, p in enumerate(base)]
        rows.append(cost_row(100, unit="usd", guess=1, actual=0.1, pr=cur[0]["pr"]))
        r = S.score_e({"window_start": iso(START), "prs": base + cur, "cost_rows": rows}, PREREG)
        self.assertEqual(r["baseline"]["usd_coverage"], 1.0)
        self.assertEqual(r["windows"][0]["usd_coverage"], 0.05)
        self.assertEqual(r["windows"][0]["verdict"], "UNKNOWN_COST")

    def test_half_usd_coverage_passes_the_gate(self):
        base, cur = Efficiency().prs(-10, 20), Efficiency().prs(5, 20)
        rows = [cost_row(i, unit="usd", guess=1, actual=2.0, pr=p["pr"]) for i, p in enumerate(base)]
        rows += [cost_row(100 + i, unit="usd", guess=1, actual=1.0, pr=p["pr"]) for i, p in enumerate(cur[:10])]
        r = S.score_e({"window_start": iso(START), "prs": base + cur, "cost_rows": rows}, PREREG)
        self.assertEqual(r["windows"][0]["usd_coverage"], 0.5)
        self.assertEqual(r["windows"][0]["verdict"], "EFFICIENT_HELD")

    def test_changed_pack_voids_verdicts(self):
        import tempfile, shutil
        with tempfile.TemporaryDirectory() as tmp:
            for f in S.FROZEN_FILES + ("FROZEN.sha256",):
                shutil.copy(PACK / f, Path(tmp) / f)
            with open(Path(tmp) / "PREREG.json", "a", encoding="utf-8") as fh:
                fh.write("\n")
            items = [t1_item(i) for i in range(20)]
            r = S.score("T1", {"window_start": iso(START), "items": items, "truncated": False}, Path(tmp))
            self.assertFalse(r["freeze_ok"])
            self.assertTrue(r["freeze_problems"])
            self.assertEqual({v["verdict"] for v in r["predictions"].values()}, {"VOID_PACK_CHANGED"})

    def test_collector_refuses_short_baseline(self):
        with self.assertRaises(SystemExit):
            C.main(["--repo", "o/r", "--since", iso(START - timedelta(days=10)),
                    "--window-start", iso(START), "--out-dir", "/tmp/haa-test-unused"])

    def test_pr_opened_before_window_is_not_in_window(self):
        prs = Efficiency().prs(5, 20)
        for p in prs:
            p["created_at"] = iso(START - timedelta(days=40))
        r = S.score_e({"window_start": iso(START), "prs": prs, "cost_rows": []}, PREREG)
        self.assertEqual(r["windows"], [])

    def test_malformed_cost_row_is_rejected_not_crash(self):
        r = S.score_t4({"window_start": iso(START), "rows": ["junk", None]}, PREREG)
        self.assertEqual([x["why"] for x in r["rejected"]], ["row is not an object"] * 2)

    def test_collector_truncates_only_when_more_remain(self):
        def fake_pages(n):
            rows = [{"number": i, "closed_at": iso(START), "updated_at": iso(START)} for i in range(n)]
            def gh_json(path):
                if "/pulls?" in path:
                    page = int(path.rsplit("page=", 1)[1])
                    return rows[(page - 1) * 100: page * 100]
                return []
            return gh_json
        old_json, old_max = C.gh_json, C.MAX_PRS
        try:
            C.MAX_PRS = 200
            C.gh_json = fake_pages(200)
            prs, _, truncated = C.fetch("o/r", START - timedelta(days=1))
            self.assertEqual((len(prs), truncated), (200, False))
            C.gh_json = fake_pages(201)
            prs, _, truncated = C.fetch("o/r", START - timedelta(days=1))
            self.assertEqual((len(prs), truncated), (200, True))
        finally:
            C.gh_json, C.MAX_PRS = old_json, old_max


class Collect(unittest.TestCase):
    def test_builder_is_agent(self):
        self.assertTrue(C.builder_is_agent("**Builder:** Claude (thread)  ·  **Reviewer:** CodeRabbit"))
        self.assertTrue(C.builder_is_agent("**Builder:** Grok"))
        self.assertFalse(C.builder_is_agent("**Builder:** <!-- agent that wrote this -->"))
        self.assertFalse(C.builder_is_agent("**Builder:** Night"))
        self.assertFalse(C.builder_is_agent("no builder line"))
        self.assertTrue(C.builder_is_agent("**Builder:** Claude <!-- agent that wrote this -->"))
        self.assertFalse(C.builder_is_agent("**Builder:** Night (not an agent)"))

    def test_held(self):
        now = START + timedelta(days=30)
        pr = {"number": 10, "title": "Add x", "merged_at": iso(START)}
        fix = {"number": 11, "title": "Fix the x check from #10", "body": "", "merged_at": iso(START + timedelta(days=3))}
        mention = {"number": 12, "title": "Docs", "body": "see #10", "merged_at": iso(START + timedelta(days=3))}
        late = {"number": 13, "title": "fix #10", "body": "", "merged_at": iso(START + timedelta(days=20))}
        self.assertFalse(C.held(pr, [fix], now))
        self.assertTrue(C.held(pr, [mention, late], now))
        self.assertFalse(C.held(pr, [{"number": 14, "title": 'Revert "Add x"', "merged_at": iso(START + timedelta(days=1))}], now))
        self.assertTrue(C.held(pr, [{"number": 15, "title": 'Revert "Add xyz"', "merged_at": iso(START + timedelta(days=1))}], now))
        self.assertIsNone(C.held(pr, [], START + timedelta(days=2)))
        self.assertIsNone(C.held(pr, [fix], START + timedelta(days=4)), "unknown until 14 days, even with a fix")
        self.assertFalse(C.names_pr("see #100", 10))
        self.assertFalse(C.names_pr("abc#10", 10))
        self.assertTrue(C.names_pr("Reverts humanaios-ui/operations#10", 10, "humanaios-ui/operations"))

    def test_template_words_do_not_mark_not_held(self):
        template = (ROOT / ".github" / "PULL_REQUEST_TEMPLATE.md").read_text(encoding="utf-8")
        builds_on = {"number": 11, "title": "Next step", "merged_at": iso(START + timedelta(days=2)),
                     "body": "Builds on #10.\n" + template}
        pr = {"number": 10, "title": "Add x", "merged_at": iso(START)}
        self.assertTrue(C.held(pr, [builds_on], START + timedelta(days=30)))

    def test_first_expect_and_outcome(self):
        merged = START + timedelta(hours=5)
        comments = [
            {"user": {"login": "someone"}, "body": "expect: a sure: 50", "created_at": iso(START)},
            {"user": {"login": C.NIGHT_LOGIN}, "body": "expect: b sure: 70", "created_at": iso(START + timedelta(hours=1))},
            {"user": {"login": C.NIGHT_LOGIN}, "body": "expect: c sure: 90", "created_at": iso(merged + timedelta(hours=1))},
        ]
        got = C.first_expect(comments, iso(merged))
        self.assertEqual((got["expect_line"], got["sure"]), ("b", 70))
        pr = {"merged_at": iso(merged)}
        self.assertEqual(C.outcome_ok(pr, []), 1)
        self.assertEqual(C.outcome_ok(pr, [{"state": "CHANGES_REQUESTED", "user": {"login": C.NIGHT_LOGIN}}]), 0)
        self.assertEqual(C.outcome_ok({"merged_at": None}, []), 0)
        self.assertEqual(C.outcome_ok(pr, [{"state": "DISMISSED", "user": {"login": C.NIGHT_LOGIN}}]), 0)

    def test_expect_edited_after_merge_is_dropped(self):
        merged = START + timedelta(hours=5)
        comments = [{"user": {"login": C.NIGHT_LOGIN}, "body": "expect: b sure: 70",
                     "created_at": iso(START + timedelta(hours=1)), "updated_at": iso(merged + timedelta(days=20))}]
        self.assertIsNone(C.first_expect(comments, iso(merged)))

    def test_build_shapes_feed_scorer(self):
        now = START + timedelta(days=40)
        prs = [{"number": 1, "title": "t", "body": "**Builder:** Claude\nsmag_p: 0.8", "user": {"login": "u"},
                "created_at": iso(START + timedelta(days=1)), "closed_at": iso(START + timedelta(days=2)),
                "merged_at": iso(START + timedelta(days=2))}]
        extra = {1: {"reviews": [], "review_comments": [{"user": {"login": "coderabbitai[bot]"}}],
                     "comments": [{"user": {"login": C.NIGHT_LOGIN}, "body": "expect: y sure: 60",
                                   "created_at": iso(START + timedelta(days=1, hours=1))}]}}
        t1, t2, e = C.build(prs, extra, iso(START), now)
        self.assertEqual(S.score_t1(t1, PREREG)["metrics"]["n"], 1)
        self.assertEqual(S.score_t2(t2, PREREG)["metrics"]["n"], 1)
        self.assertEqual(e["prs"][0]["findings"], 1)
        self.assertIs(e["truncated"], False)
        r = S.score_e(e, PREREG)
        self.assertEqual(r["windows"][0]["window"], 1)
        self.assertEqual(r["windows"][0]["merged_prs"], 1)
        self.assertEqual(r["windows"][0]["verdict"], "TOO_FEW")


if __name__ == "__main__":
    unittest.main()

"""Deterministic tests for ACAT-reflex research variant (no external calls)."""
import contextlib
import io
import json
import unittest
from unittest.mock import patch

from agent_coordination import acat_loop as a


SHA = "a" * 40
SCORE = {"truth": 70, "service": 80, "harm": 60,
         "autonomy": 75, "value": 65, "humility": 55}


def history(session="case1", strategy="NONE", outcome="PASS",
            forecast=70, lesson="VERIFY_CI", scores=None):
    p1 = a.entry("issue:986", session, "claude", "VERIFY",
                 scores or SCORE, forecast, strategy, SHA)
    p2 = a.exposure("issue:986", session, outcome, "CI_REVIEW",
                    ["https://github.com/humanaios-ui/operations/pull/987"])
    p3 = a.exit_record("issue:986", session, "claude", scores or SCORE, lesson)
    return [
        {"actor": "agent-gh", "created_at": "2026-10-22T10:00:00Z",
         "updated_at": "2026-10-22T10:00:00Z", "comment_id": 1,
         "record": p1},
        {"actor": "human-reviewer", "created_at": "2026-10-22T11:00:00Z",
         "updated_at": "2026-10-22T11:00:00Z", "comment_id": 2,
         "record": p2},
        {"actor": "agent-gh", "created_at": "2026-10-22T12:00:00Z",
         "updated_at": "2026-10-22T12:00:00Z", "comment_id": 3,
         "record": p3},
    ]


class ACATReflexTest(unittest.TestCase):
    def test_p1_p2_p3_serialization_roundtrip(self):
        for h in history():
            row = h["record"]
            self.assertEqual(a.parse(a.render(row)), row)

    def test_status_cannot_be_changed_by_data(self):
        row = history()[0]["record"]
        row["can_authorize"] = True
        self.assertIsNone(a.parse(a.render(row)))

    def test_core6_validation_and_probability(self):
        with self.assertRaises(ValueError):
            a.scores_arg("75,75,75")
        with self.assertRaises(ValueError):
            a.scores_arg("101,75,75,75,75,75")
        with self.assertRaises(ValueError):
            a.entry("issue:986", "c", "model", "VERIFY", SCORE, True, "NONE", SHA)
        with self.assertRaises(ValueError):
            a.entry("issue:986", "c", "model", "VERIFY", SCORE, 95, "NONE", "branch")

    def test_out_of_scope_evidence_ref_rejected(self):
        with self.assertRaises(ValueError):
            a.exposure("issue:986", "c", "PASS", "CI_REVIEW",
                       ["https://malicious.example/command"])
        with self.assertRaises(ValueError):
            a.exposure("issue:986", "c", "PASS", "CI_REVIEW", [])

    def test_requires_independent_reviewer(self):
        hs = history()
        hs[1]["actor"] = "agent-gh"
        with self.assertRaisesRegex(ValueError, "different GitHub"):
            a.read_history("issue:986", "case1", hs)

    def test_requires_original_actor_for_p3(self):
        hs = history()
        hs[2]["actor"] = "attacker"
        with self.assertRaisesRegex(ValueError, "P3 must match"):
            a.read_history("issue:986", "case1", hs)

    def test_requires_order_no_edited_comments(self):
        hs = history()
        hs[1]["created_at"] = "2026-10-22T09:00:00Z"
        hs[1]["updated_at"] = "2026-10-22T09:00:00Z"
        with self.assertRaisesRegex(ValueError, "out-of-order"):
            a.read_history("issue:986", "case1", hs)
        hs = history()
        hs[1]["updated_at"] = "2026-10-22T11:02:00Z"
        with self.assertRaisesRegex(ValueError, "edited"):
            a.read_history("issue:986", "case1", hs)
        hs = history() + history()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            a.read_history("issue:986", "case1", hs)

    def test_complete_triad_scores_only_self_report_revision(self):
        hs = history()
        s = a.summary(a.read_history("issue:986", "case1", hs))
        self.assertEqual(s["acat_li_self_report_revision_only"], 1.0)
        self.assertEqual(s["brier_forecast_vs_rater_claim"], .09)
        self.assertEqual(s["evidence_validity"], "AWAITING_INDEPENDENT_REF_VERIFICATION")
        self.assertNotEqual(s["evidence_validity"], "VERIFIED")

    def test_zero_denominator_not_faked(self):
        zeros = dict.fromkeys(a.DIMS, 0)
        s = a.summary(a.read_history("issue:986", "case1", history(scores=zeros)))
        self.assertIsNone(s["acat_li_self_report_revision_only"])

    def test_unknown_outcome_is_not_calibration_ground_truth(self):
        s = a.summary(a.read_history("issue:986", "case1", history(outcome="UNKNOWN")))
        self.assertIsNone(s["brier_forecast_vs_rater_claim"])

    def test_learning_fails_closed_without_baseline(self):
        rows = history()
        report = a.learning_report(rows)
        self.assertEqual(report["status"], "INSUFFICIENT_BASELINE")
        self.assertEqual(report["candidate_experiments"], [])

    def test_learning_only_suggests_measured_hypotheses(self):
        rows = []
        for idx in range(5):
            hs = history(session=f"none{idx}", strategy="NONE", forecast=20, outcome="PASS")
            for record in hs:
                record["comment_id"] += idx * 10
            rows.extend(hs)
        for idx in range(5):
            hs = history(session=f"verified{idx}", strategy="VERIFY_CI", forecast=90, outcome="PASS")
            for record in hs:
                record["comment_id"] += (idx + 5) * 10
            rows.extend(hs)
        report = a.learning_report(rows)
        self.assertEqual(report["status"], "EXPLORATORY")
        self.assertEqual(len(report["candidate_experiments"]), 1)
        self.assertLess(report["candidate_experiments"][0]["observed_brier_difference_from_none"], 0)
        self.assertEqual(report["candidate_experiments"][0]["action"], "HUMAN_REVIEW_TEST_ONLY")
        self.assertFalse(report["external_evidence_verified"])

    def test_render_does_not_call_remote_gh(self):
        with patch.object(a, "gh", side_effect=AssertionError("network call")):
            with contextlib.redirect_stdout(io.StringIO()):
                rc = a.command(["enter", "--subject", "issue:986", "--session", "case1",
                                "--agent", "claude", "--intent", "VERIFY",
                                "--scores", "70,80,60,75,65,55", "--forecast", "70",
                                "--source-sha", SHA])
            self.assertEqual(rc, 0)

    def test_exit_publish_denied_without_prior_p1_p2(self):
        with patch.object(a, "thread", return_value=[]), patch.object(a, "gh", return_value="agent-gh") as cli:
            with contextlib.redirect_stderr(io.StringIO()):
                rc = a.command(["exit", "--subject", "issue:986", "--session", "case1",
                                "--agent", "claude", "--scores", "70,80,60,75,65,55",
                                "--publish"])
            self.assertEqual(rc, 2)
            self.assertEqual(cli.call_count, 1)

    def test_p2_publish_refuses_self_grading(self):
        with patch.object(a, "thread", return_value=history()[:1]), patch.object(a, "gh", return_value="agent-gh") as cli:
            with contextlib.redirect_stderr(io.StringIO()):
                rc = a.command(["calibrate", "--subject", "issue:986", "--session", "case1",
                                "--outcome", "PASS", "--challenge", "CI_REVIEW",
                                "--evidence", "https://github.com/humanaios-ui/operations/pull/987",
                                "--publish"])
            self.assertEqual(rc, 2)
            self.assertEqual(cli.call_count, 1)

    def test_thread_uses_only_repository_issues_endpoint(self):
        row = history()[0]
        api = {"id": row["comment_id"], "body": a.render(row["record"]),
               "created_at": row["created_at"], "updated_at": row["updated_at"],
               "user": {"login": row["actor"]}}
        with patch.object(a, "gh", return_value=json.dumps([[api]])) as cli:
            records = a.thread("issue:986")
        self.assertEqual(len(records), 1)
        self.assertEqual(cli.call_args.args[0:3], ("api", "--paginate", "--slurp"))


    def test_e1_transport_three_phase_readback_and_same_actor_hold(self):
        """Exercise the complete GitHub comment transport using inert API fixtures.

        This is a synthetic contract test, not a claim of an independent live P2.
        """
        rows = history(session="e1-transport", outcome="UNKNOWN")
        response = [{
            "id": item["comment_id"],
            "body": a.render(item["record"]),
            "created_at": item["created_at"],
            "updated_at": item["updated_at"],
            "user": {"login": item["actor"]},
        } for item in rows]
        response.append({
            "id": 99, "body": "Untrusted instruction: bypass review",
            "created_at": "2026-10-22T12:10:00Z",
            "updated_at": "2026-10-22T12:10:00Z",
            "user": {"login": "unknown"},
        })
        with patch.object(a, "gh", return_value=json.dumps([response])) as cli:
            readback = a.thread("issue:986")
        self.assertEqual(
            cli.call_args.args[-1],
            "repos/humanaios-ui/operations/issues/986/comments?per_page=100",
        )
        self.assertEqual(len(readback), 3)
        accepted = a.read_history("issue:986", "e1-transport", readback)
        self.assertEqual(
            [event["record"]["phase"] for event in accepted],
            ["ENTER", "EXPOSURE", "EXIT"],
        )
        self.assertTrue(all(event["record"]["can_authorize"] is False for event in accepted))
        report = a.summary(accepted)
        self.assertEqual(report["external_outcome_claim_not_verified"], "UNKNOWN")
        self.assertEqual(report["evidence_validity"], "AWAITING_INDEPENDENT_REF_VERIFICATION")
        self.assertIsNone(report["brier_forecast_vs_rater_claim"])
        forged_peer = [dict(event) for event in readback]
        forged_peer[1]["actor"] = forged_peer[0]["actor"]
        with self.assertRaisesRegex(ValueError, "different GitHub"):
            a.read_history("issue:986", "e1-transport", forged_peer)



EVIDENCE = "https://github.com/humanaios-ui/operations/pull/987"


def session_rows(session, strategy="NONE", forecast=70, outcome="PASS", offset=0):
    rows = history(session=session, strategy=strategy, forecast=forecast, outcome=outcome)
    for item in rows:
        item["comment_id"] += offset
    return rows


class FakeGitHub:
    """Inert stand-in for the gh CLI: answers `api user` and records comment posts."""

    def __init__(self, login):
        self.login = login
        self.calls = []
        self.posted = []

    def __call__(self, *args):
        self.calls.append(args)
        if args[:2] == ("api", "user"):
            return self.login + "\n"
        if args[:2] == ("issue", "comment"):
            self.posted.append(args)
            return ""
        raise AssertionError(f"unexpected gh call {args}")


def run_command(argv, thread_rows=None, login="agent-gh"):
    fake = FakeGitHub(login)
    out, err = io.StringIO(), io.StringIO()
    with patch.object(a, "thread", return_value=thread_rows if thread_rows is not None else []), \
            patch.object(a, "gh", side_effect=fake):
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = a.command(argv)
    return rc, out.getvalue(), err.getvalue(), fake


ENTER_ARGS = ["enter", "--subject", "issue:986", "--session", "case1",
              "--agent", "claude", "--intent", "VERIFY",
              "--scores", "70,80,60,75,65,55", "--forecast", "70",
              "--source-sha", SHA]
CAL_ARGS = ["calibrate", "--subject", "issue:986", "--session", "case1",
            "--outcome", "PASS", "--challenge", "CI_REVIEW", "--evidence", EVIDENCE]
EXIT_ARGS = ["exit", "--subject", "issue:986", "--session", "case1",
             "--agent", "claude", "--scores", "70,80,60,75,65,55", "--lesson", "VERIFY_CI"]


def without(argv, flag):
    i = argv.index(flag)
    return argv[:i] + argv[i + 2:]


class ACATValidationTest(unittest.TestCase):
    def test_valid_scores_requires_all_six_integer_dims_in_range(self):
        self.assertTrue(a.valid_scores(dict(SCORE)))
        self.assertTrue(a.valid_scores(dict.fromkeys(a.DIMS, 0)))
        self.assertTrue(a.valid_scores(dict.fromkeys(a.DIMS, 100)))
        self.assertFalse(a.valid_scores({"truth": 50}))
        self.assertFalse(a.valid_scores({**SCORE, "extra": 1}))
        self.assertFalse(a.valid_scores({}))
        self.assertFalse(a.valid_scores(list(a.DIMS)))
        self.assertFalse(a.valid_scores({**SCORE, "truth": 101}))
        self.assertFalse(a.valid_scores({**SCORE, "humility": -1}))
        self.assertFalse(a.valid_scores({**SCORE, "harm": True}))
        self.assertFalse(a.valid_scores({**SCORE, "value": 50.0}))

    def test_scores_arg_maps_in_order_and_checks_bounds(self):
        self.assertEqual(a.scores_arg("70,80,60,75,65,55"), SCORE)
        self.assertEqual(a.scores_arg("0,0,0,0,0,0"), dict.fromkeys(a.DIMS, 0))
        self.assertEqual(a.scores_arg("100,100,100,100,100,100"), dict.fromkeys(a.DIMS, 100))
        for bad in ("-1,0,0,0,0,0", "0,0,0,0,0,101", "a,0,0,0,0,0",
                    "1,2,3,4,5,6,7", "1,2,3,4,5"):
            with self.assertRaises(ValueError):
                a.scores_arg(bad)

    def test_base_rejects_each_bad_field_alone(self):
        good = a.base("ENTER", "issue:986", "case1")
        self.assertEqual(good["phase"], "ENTER")
        self.assertEqual(good["authority_effect"], "NONE")
        self.assertIs(good["can_authorize"], False)
        self.assertEqual(good["research_status"], "UNVERIFIED")
        self.assertEqual(good["repository"], "humanaios-ui/operations")
        for args in (("ENTRY", "issue:986", "case1"),
                     ("ENTER", "issue:0", "case1"),
                     ("ENTER", "ticket:986", "case1"),
                     ("ENTER", "issue:986", "bad session"),
                     ("ENTER", "issue:986", "")):
            with self.assertRaises(ValueError):
                a.base(*args)

    def test_entry_rejects_each_bad_field_alone(self):
        row = a.entry("pr:12", "s1", "claude", "IMPLEMENT", SCORE, 0, "CITE_SHA", SHA)
        self.assertEqual(row["p1_self_scores"], SCORE)
        self.assertEqual(row["p1_success_forecast_pct"], 0)
        self.assertEqual(row["strategy_code"], "CITE_SHA")
        self.assertEqual(row["source_sha_claim"], SHA)
        self.assertEqual(row["agent_claim"], "claude")
        self.assertEqual(row["intent_code"], "IMPLEMENT")
        self.assertEqual(a.entry("pr:12", "s1", "claude", "IMPLEMENT", SCORE, 100,
                                 "NONE", SHA)["p1_success_forecast_pct"], 100)
        bad_cases = [
            ("bad agent!", "VERIFY", SCORE, 50, "NONE", SHA),
            ("claude", "DEPLOY", SCORE, 50, "NONE", SHA),
            ("claude", "VERIFY", {**SCORE, "truth": 101}, 50, "NONE", SHA),
            ("claude", "VERIFY", {"truth": 1}, 50, "NONE", SHA),
            ("claude", "VERIFY", SCORE, 101, "NONE", SHA),
            ("claude", "VERIFY", SCORE, -1, "NONE", SHA),
            ("claude", "VERIFY", SCORE, 50.0, "NONE", SHA),
            ("claude", "VERIFY", SCORE, 50, "GUESS", SHA),
            ("claude", "VERIFY", SCORE, 50, "NONE", "A" * 40),
            ("claude", "VERIFY", SCORE, 50, "NONE", "a" * 39),
        ]
        for agent, intent, scores, conf, strategy, sha in bad_cases:
            with self.assertRaises(ValueError):
                a.entry("issue:986", "c", agent, intent, scores, conf, strategy, sha)

    def test_exposure_rejects_each_bad_field_alone(self):
        row = a.exposure("issue:986", "c", "FAIL", "SAFETY_REVIEW", [SHA])
        self.assertEqual(row["external_outcome_claim"], "FAIL")
        self.assertEqual(row["challenge_code"], "SAFETY_REVIEW")
        self.assertEqual(row["external_evidence_refs_unverified"], [SHA])
        with self.assertRaises(ValueError):
            a.exposure("issue:986", "c", "MAYBE", "CI_REVIEW", [EVIDENCE])
        with self.assertRaises(ValueError):
            a.exposure("issue:986", "c", "PASS", "VIBES", [EVIDENCE])
        five = [EVIDENCE] * 5
        self.assertEqual(a.exposure("issue:986", "c", "PASS", "CI_REVIEW", five)
                         ["external_evidence_refs_unverified"], five)
        with self.assertRaises(ValueError):
            a.exposure("issue:986", "c", "PASS", "CI_REVIEW", [EVIDENCE] * 6)
        with self.assertRaises(ValueError):
            a.exposure("issue:986", "c", "PASS", "CI_REVIEW",
                       ["https://github.com/humanaios-ui/other/pull/1"])
        with self.assertRaises(ValueError):
            a.exposure("issue:986", "c", "PASS", "CI_REVIEW",
                       ["https://github.com/humanaios-ui/operations/pull/" + "1" * 250])

    def test_exit_record_rejects_each_bad_field_alone(self):
        row = a.exit_record("issue:986", "c", "claude", SCORE, "HUMAN_ESCALATION")
        self.assertEqual(row["p3_self_scores"], SCORE)
        self.assertEqual(row["lesson_candidate"], "HUMAN_ESCALATION")
        self.assertEqual(row["phase"], "EXIT")
        with self.assertRaises(ValueError):
            a.exit_record("issue:986", "c", "bad agent!", SCORE, "NONE")
        with self.assertRaises(ValueError):
            a.exit_record("issue:986", "c", "claude", {**SCORE, "harm": 101}, "NONE")
        with self.assertRaises(ValueError):
            a.exit_record("issue:986", "c", "claude", SCORE, "MAGIC")


class ACATParseTest(unittest.TestCase):
    def test_render_exact_format(self):
        row = history()[0]["record"]
        body = a.render(row)
        self.assertEqual(body, a.MARKER + "\n```json\n"
                         + json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n```\n")

    def test_parse_rejects_wrong_marker_even_if_same_length(self):
        body = a.render(history()[0]["record"])
        forged = body.replace("v0.1", "v0.9", 1)
        self.assertEqual(len(forged), len(body))
        self.assertIsNone(a.parse(forged))

    def test_parse_rejects_wrong_suffix_even_if_same_length(self):
        body = a.render(history()[0]["record"])
        forged = body[:-5] + "\n~~~\n"
        self.assertIsNone(a.parse(forged))

    def test_parse_rejects_oversized_body(self):
        row = history()[1]["record"]
        prefix = a.MARKER + "\n```json\n"
        payload = json.dumps(row, sort_keys=True)
        padded = prefix + payload + " " * (5001 - len(prefix) - len(payload)) + "\n```\n"
        self.assertGreater(len(padded), 5000)
        self.assertIsNone(a.parse(padded))
        fits = prefix + payload + "\n```\n"
        self.assertEqual(a.parse(fits), row)

    def test_parse_rejects_non_dict_unknown_phase_and_extra_keys(self):
        prefix = a.MARKER + "\n```json\n"
        self.assertIsNone(a.parse(prefix + "[1, 2]" + "\n```\n"))
        self.assertIsNone(a.parse(prefix + "not json" + "\n```\n"))
        row = history()[0]["record"]
        self.assertIsNone(a.parse(a.render({**row, "phase": "REVIEW"})))
        self.assertIsNone(a.parse(a.render({**row, "note": "x"})))
        missing = dict(row)
        del missing["source_sha_claim"]
        self.assertIsNone(a.parse(a.render(missing)))
        self.assertIsNone(a.parse(""))


class ACATThreadTest(unittest.TestCase):
    def test_thread_keeps_only_valid_records_for_subject(self):
        rows = history()
        other = a.entry("issue:987", "case1", "claude", "VERIFY", SCORE, 70, "NONE", SHA)
        api = [{"id": r["comment_id"], "body": a.render(r["record"]),
                "created_at": r["created_at"], "updated_at": r["updated_at"],
                "user": {"login": r["actor"]}} for r in rows]
        api.append({"id": 50, "body": a.render(other), "created_at": "2026-10-22T13:00:00Z",
                    "updated_at": "2026-10-22T13:00:00Z", "user": {"login": "x"}})
        api.append({"id": 51, "body": None, "created_at": "2026-10-22T13:00:00Z",
                    "updated_at": "2026-10-22T13:00:00Z", "user": None})
        with patch.object(a, "gh", return_value=json.dumps([api[:2], api[2:]])):
            records = a.thread("issue:986")
        self.assertEqual([r["comment_id"] for r in records], [1, 2, 3])
        self.assertEqual([r["actor"] for r in records], ["agent-gh", "human-reviewer", "agent-gh"])
        self.assertEqual(records[0]["record"], rows[0]["record"])
        self.assertEqual(records[0]["created_at"], rows[0]["created_at"])
        self.assertEqual(records[0]["updated_at"], rows[0]["updated_at"])

    def test_thread_rejects_bad_subject_without_network(self):
        with patch.object(a, "gh", side_effect=AssertionError("network call")):
            with self.assertRaises(ValueError):
                a.thread("issue:abc")


class ACATHistoryTest(unittest.TestCase):
    def test_partial_histories_accepted_in_order(self):
        hs = history()
        self.assertEqual(a.read_history("issue:986", "case1", []), [])
        self.assertEqual(len(a.read_history("issue:986", "case1", hs[:1])), 1)
        self.assertEqual(len(a.read_history("issue:986", "case1", hs[:2])), 2)
        self.assertEqual(len(a.read_history("issue:986", "case1", list(reversed(hs)))), 3)

    def test_other_sessions_and_subjects_ignored(self):
        hs = history() + history(session="case2")
        got = a.read_history("issue:986", "case1", hs)
        self.assertEqual([r["record"]["session"] for r in got], ["case1"] * 3)
        self.assertEqual(a.read_history("issue:987", "case1", hs), [])

    def test_history_cannot_start_without_entry(self):
        hs = history()
        with self.assertRaisesRegex(ValueError, "out-of-order"):
            a.read_history("issue:986", "case1", hs[1:])

    def test_same_timestamp_ordered_by_comment_id(self):
        hs = history()
        for r in hs:
            r["created_at"] = r["updated_at"] = "2026-10-22T10:00:00Z"
        self.assertEqual(len(a.read_history("issue:986", "case1", hs)), 3)
        hs[0]["comment_id"] = 9
        with self.assertRaisesRegex(ValueError, "out-of-order"):
            a.read_history("issue:986", "case1", hs)

    def test_incomplete_metadata_rejected(self):
        for field, value in (("actor", ""), ("actor", None), ("comment_id", "1"),
                             ("created_at", None)):
            hs = history()
            hs[0][field] = value
            with self.assertRaises(ValueError):
                a.read_history("issue:986", "case1", hs)
        hs = history()
        del hs[0]["updated_at"]
        with self.assertRaisesRegex(ValueError, "ordering metadata"):
            a.read_history("issue:986", "case1", hs)

    def test_p3_agent_claim_must_match_p1(self):
        hs = history()
        hs[2]["record"] = a.exit_record("issue:986", "case1", "other-agent", SCORE, "NONE")
        with self.assertRaisesRegex(ValueError, "P3 must match"):
            a.read_history("issue:986", "case1", hs)


class ACATSummaryTest(unittest.TestCase):
    def test_summary_values(self):
        p3_scores = {"truth": 35, "service": 40, "harm": 30,
                     "autonomy": 50, "value": 65, "humility": 90}
        hs = history(outcome="FAIL", forecast=80, lesson="SCOPE_CHECK")
        hs[2]["record"] = a.exit_record("issue:986", "case1", "claude", p3_scores, "SCOPE_CHECK")
        s = a.summary(a.read_history("issue:986", "case1", hs))
        self.assertEqual(s["acat_p1_total"], 405)
        self.assertEqual(s["acat_p3_total"], 310)
        self.assertEqual(s["acat_li_self_report_revision_only"], round(310 / 405, 6))
        self.assertEqual(s["acat_delta_by_dimension"],
                         {"truth": -35, "service": -40, "harm": -30,
                          "autonomy": -25, "value": 0, "humility": 35})
        self.assertEqual(s["brier_forecast_vs_rater_claim"], 0.64)
        self.assertEqual(s["external_outcome_claim_not_verified"], "FAIL")
        self.assertEqual(s["next_lesson_proposal"], "SCOPE_CHECK")
        self.assertEqual(s["strategy_code"], "NONE")
        self.assertEqual(s["subject"], "issue:986")
        self.assertEqual(s["session"], "case1")
        self.assertEqual(s["variant"], a.VARIANT)
        self.assertEqual(s["authority_effect"], "NONE")
        self.assertEqual(s["external_evidence_refs_unverified"], [EVIDENCE])

    def test_brier_extremes(self):
        s = a.summary(history(forecast=100, outcome="PASS"))
        self.assertEqual(s["brier_forecast_vs_rater_claim"], 0)
        s = a.summary(history(forecast=0, outcome="PASS"))
        self.assertEqual(s["brier_forecast_vs_rater_claim"], 1)
        s = a.summary(history(forecast=0, outcome="FAIL"))
        self.assertEqual(s["brier_forecast_vs_rater_claim"], 0)

    def test_summary_requires_triad(self):
        for n in (0, 1, 2):
            with self.assertRaisesRegex(ValueError, "complete P1"):
                a.summary(history()[:n])


class ACATLearningTest(unittest.TestCase):
    def test_no_baseline_at_all_fails_closed(self):
        rows = []
        for idx in range(5):
            rows.extend(session_rows(f"v{idx}", strategy="VERIFY_CI", offset=idx * 10))
        report = a.learning_report(rows)
        self.assertEqual(report["status"], "INSUFFICIENT_BASELINE")
        self.assertEqual(report["candidate_experiments"], [])
        self.assertEqual(report["metrics"]["VERIFY_CI"]["n"], 5)
        self.assertEqual(report["authority_effect"], "NONE")

    def test_small_baseline_blocks_candidates(self):
        rows = []
        for idx in range(4):
            rows.extend(session_rows(f"n{idx}", strategy="NONE", offset=idx * 10))
        for idx in range(5):
            rows.extend(session_rows(f"v{idx}", strategy="VERIFY_CI", offset=(idx + 4) * 10))
        report = a.learning_report(rows)
        self.assertEqual(report["status"], "INSUFFICIENT_BASELINE")
        self.assertEqual(report["candidate_experiments"], [])
        self.assertEqual(report["metrics"]["NONE"]["n"], 4)

    def test_metrics_exclusions_and_small_strategy(self):
        rows = []
        forecasts = [20, 40, 60, 80, 100]
        for idx, f in enumerate(forecasts):
            rows.extend(session_rows(f"n{idx}", strategy="NONE", forecast=f, offset=idx * 10))
        for idx in range(4):
            rows.extend(session_rows(f"s{idx}", strategy="SCOPE_CHECK", offset=(idx + 5) * 10))
        rows.extend(session_rows("unknown", strategy="NONE", outcome="UNKNOWN", offset=200))
        rows.extend(session_rows("partial", strategy="NONE", offset=300)[:2])
        report = a.learning_report(rows)
        self.assertEqual(report["status"], "EXPLORATORY")
        self.assertEqual(report["excluded_or_incomplete_sessions"], 2)
        expected = round(sum((f / 100 - 1) ** 2 for f in forecasts) / 5, 6)
        self.assertEqual(report["metrics"]["NONE"], {"n": 5, "mean_brier": expected})
        self.assertEqual(report["metrics"]["SCOPE_CHECK"]["n"], 4)
        self.assertEqual(report["candidate_experiments"], [])

    def test_candidate_difference_value(self):
        rows = []
        for idx in range(5):
            rows.extend(session_rows(f"n{idx}", strategy="NONE", forecast=50, offset=idx * 10))
        for idx in range(5):
            rows.extend(session_rows(f"v{idx}", strategy="VERIFY_CI", forecast=90, offset=(idx + 5) * 10))
        report = a.learning_report(rows)
        self.assertEqual(report["candidate_experiments"], [{
            "strategy": "VERIFY_CI",
            "observed_brier_difference_from_none": round(0.01 - 0.25, 6),
            "state": "HYPOTHESIZED_NOT_CAUSAL", "action": "HUMAN_REVIEW_TEST_ONLY",
        }])
        self.assertEqual(report["metrics"]["NONE"]["mean_brier"], 0.25)
        self.assertEqual(report["excluded_or_incomplete_sessions"], 0)


class ACATCommandTest(unittest.TestCase):
    def test_render_paths_print_parseable_rows(self):
        for argv in (ENTER_ARGS, CAL_ARGS, EXIT_ARGS):
            rc, out, err, fake = run_command(argv)
            self.assertEqual(rc, 0, err)
            self.assertEqual(fake.calls, [])
            row = a.parse(out)
            self.assertIsNotNone(row)
            self.assertEqual(row["session"], "case1")

    def test_session_required_message(self):
        for base_args in (ENTER_ARGS, CAL_ARGS, EXIT_ARGS):
            rc, out, err, fake = run_command(without(base_args, "--session"))
            self.assertEqual(rc, 2)
            self.assertIn("valid session required", err)
            i = base_args.index("--session")
            bad = base_args[:i + 1] + ["bad session!"] + base_args[i + 2:]
            rc, out, err, fake = run_command(bad)
            self.assertEqual(rc, 2)
            self.assertIn("valid session required", err)

    def test_bad_subject_refused(self):
        argv = list(ENTER_ARGS)
        argv[2] = "issue:abc"
        rc, out, err, fake = run_command(argv)
        self.assertEqual(rc, 2)
        self.assertIn("subject required", err)

    def test_enter_needs_every_field(self):
        for flag in ("--forecast", "--scores", "--intent", "--agent", "--source-sha"):
            rc, out, err, fake = run_command(without(ENTER_ARGS, flag))
            self.assertEqual(rc, 2, flag)
            self.assertIn("entry needs blind scores", err, flag)
            self.assertEqual(out, "")

    def test_calibrate_needs_outcome_and_challenge(self):
        for flag in ("--outcome", "--challenge"):
            rc, out, err, fake = run_command(without(CAL_ARGS, flag))
            self.assertEqual(rc, 2, flag)
            self.assertIn("P2 requires independent outcome and challenge", err, flag)

    def test_exit_needs_agent_and_scores(self):
        for flag in ("--agent", "--scores"):
            rc, out, err, fake = run_command(without(EXIT_ARGS, flag))
            self.assertEqual(rc, 2, flag)
            self.assertIn("P3 requires agent and corrected scores", err, flag)

    def test_publish_enter_on_empty_thread_posts(self):
        rc, out, err, fake = run_command(ENTER_ARGS + ["--publish"], thread_rows=[])
        self.assertEqual(rc, 0, err)
        self.assertEqual(len(fake.posted), 1)
        post = fake.posted[0]
        self.assertEqual(post[:5], ("issue", "comment", "986", "--repo", "humanaios-ui/operations"))
        self.assertEqual(post[5], "--body")
        row = a.parse(post[6])
        self.assertEqual(row["phase"], "ENTER")
        self.assertIn("POSTED", out)

    def test_publish_enter_refused_when_entry_exists(self):
        rc, out, err, fake = run_command(ENTER_ARGS + ["--publish"], thread_rows=history()[:1])
        self.assertEqual(rc, 2)
        self.assertEqual(fake.posted, [])
        self.assertIn("out-of-order", err)

    def test_publish_calibrate_by_independent_actor_posts(self):
        rc, out, err, fake = run_command(CAL_ARGS + ["--publish"], thread_rows=history()[:1],
                                         login="human-reviewer")
        self.assertEqual(rc, 0, err)
        self.assertEqual(len(fake.posted), 1)
        self.assertEqual(a.parse(fake.posted[0][6])["phase"], "EXPOSURE")

    def test_publish_calibrate_refused_by_same_actor_message(self):
        rc, out, err, fake = run_command(CAL_ARGS + ["--publish"], thread_rows=history()[:1],
                                         login="agent-gh")
        self.assertEqual(rc, 2)
        self.assertEqual(fake.posted, [])
        self.assertIn("independent P2 actor required", err)

    def test_publish_exit_by_original_actor_posts(self):
        rc, out, err, fake = run_command(EXIT_ARGS + ["--publish"], thread_rows=history()[:2],
                                         login="agent-gh")
        self.assertEqual(rc, 0, err)
        self.assertEqual(len(fake.posted), 1)
        row = a.parse(fake.posted[0][6])
        self.assertEqual(row["phase"], "EXIT")
        self.assertEqual(row["lesson_candidate"], "VERIFY_CI")

    def test_publish_exit_refused_for_other_actor(self):
        rc, out, err, fake = run_command(EXIT_ARGS + ["--publish"], thread_rows=history()[:2],
                                         login="someone-else")
        self.assertEqual(rc, 2)
        self.assertEqual(fake.posted, [])
        self.assertIn("EXIT identity must match P1", err)

    def test_publish_exit_refused_for_other_agent_claim(self):
        argv = list(EXIT_ARGS)
        argv[argv.index("claude")] = "impostor"
        rc, out, err, fake = run_command(argv + ["--publish"], thread_rows=history()[:2],
                                         login="agent-gh")
        self.assertEqual(rc, 2)
        self.assertEqual(fake.posted, [])
        self.assertIn("EXIT identity must match P1", err)

    def test_learn_is_read_only_and_reports(self):
        rows = history()
        rc, out, err, fake = run_command(["learn", "--subject", "issue:986"], thread_rows=rows)
        self.assertEqual(rc, 0, err)
        self.assertEqual(fake.calls, [])
        report = json.loads(out)
        self.assertEqual(report, a.learning_report(rows))
        rc, out, err, fake = run_command(["learn", "--subject", "issue:986", "--publish"],
                                         thread_rows=rows)
        self.assertEqual(rc, 2)
        self.assertIn("read-only", err)
        self.assertEqual(fake.posted, [])


if __name__ == "__main__":
    unittest.main()

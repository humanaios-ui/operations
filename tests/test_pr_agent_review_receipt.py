"""Offline checks for tools/pr_agent_review_receipt.py (no GitHub calls)."""

import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("receipt", ROOT / "tools" / "pr_agent_review_receipt.py")
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)

FULL_LOG = "2026-12-01T10:01:10.1234567Z Tokens: 5120, total tokens under limit: 32000, returning full diff.\n"


def _case(**over):
    case = copy.deepcopy(R.smoke_case())
    case.update(over)
    return case


def _receipt(case):
    return R.receipt_from_comment(case["receipt_comment"]["body"])


def _with_receipt(**fields):
    """A case whose comment and artifact both carry a changed receipt."""
    case = _case()
    rec = dict(_receipt(case), **fields)
    case["receipt_comment"]["body"] = R.render_comment(rec)
    case["artifact_receipt"] = copy.deepcopy(rec)
    return case


class VerdictTests(unittest.TestCase):
    def test_valid_receipt_verifies(self):
        out = R.evaluate(**_case())
        self.assertEqual(out["verdict"], "VERIFIED", out["reasons"])
        self.assertEqual(out["diff_coverage"], "FULL")
        self.assertEqual(out["authority_effect"], "NONE")

    def test_push_after_review_voids_it(self):
        out = R.evaluate(**_case(pr={"number": 7, "head": {"sha": "b" * 40}, "base": {"ref": "main"}}))
        self.assertTrue(any("head moved since" in r for r in out["reasons"]))

    def test_push_and_push_back_after_review_voids_it(self):
        out = R.evaluate(**_case(pushes_since_receipt=2))
        self.assertIn("a push reached the PR after the review started", out["reasons"])

    def test_push_while_review_ran(self):
        out = R.evaluate(**_with_receipt(pushes_during_review=1, head_unchanged_during_review=False))
        self.assertIn("a push reached the PR while the review ran", out["reasons"])

    def test_retarget_voids_it(self):
        out = R.evaluate(**_case(pr={"number": 7, "head": {"sha": "a" * 40}, "base": {"ref": "release"}}))
        self.assertIn("PR now targets another base branch than the one reviewed", out["reasons"])

    def test_retarget_during_review_voids_it(self):
        out = R.evaluate(**_with_receipt(comparison_unchanged_during_review=False))
        self.assertIn("the PR's base branch or merge base changed while the review ran", out["reasons"])

    def test_build_receipt_flags_comparison_change(self):
        rec = _receipt(_case())
        args = dict(repo="r", pr=1, head_before="a", head_after="a", pushes_during_review=0,
                    review_comment=None, run_id=1, run_attempt=1, workflow_ref="w",
                    trigger_comment_id=1, requested_by="u", model="m", model_version="v",
                    deployment="d", max_model_tokens=1)
        same = R.build_receipt(base_ref_before="main", base_ref="main",
                               merge_base_before="c", merge_base="c", **args)
        moved = R.build_receipt(base_ref_before="main", base_ref="release",
                                merge_base_before="c", merge_base="c", **args)
        new_mb = R.build_receipt(base_ref_before="main", base_ref="main",
                                 merge_base_before="c", merge_base="d", **args)
        unknown = R.build_receipt(base_ref_before="main", base_ref="main",
                                  merge_base_before=None, merge_base=None, **args)
        self.assertTrue(same["comparison_unchanged_during_review"])
        self.assertTrue(rec["comparison_unchanged_during_review"])
        for r in (moved, new_mb, unknown):
            self.assertFalse(r["comparison_unchanged_during_review"])

    def test_dropped_files_mean_partial_coverage(self):
        for line in ("Filtered out [ignore] files for pull request:",
                     "Filtered out files with invalid extensions: ['a.png']",
                     "Cannot reconstruct GitHub patch for big.json: content read failed"):
            self.assertEqual(R.diff_coverage(FULL_LOG + line + "\n"), "PARTIAL", line)

    def test_merge_base_change_voids_it(self):
        out = R.evaluate(**_case(current_merge_base="d" * 40))
        self.assertIn("merge base changed since the review, so the diff may differ", out["reasons"])

    def test_pruned_diff_not_verified(self):
        log = FULL_LOG + "Tokens: 40000, total tokens over limit: 32000, pruning diff.\n"
        out = R.evaluate(**_case(job_log=log))
        self.assertEqual(out["diff_coverage"], "PARTIAL")
        self.assertEqual(out["verdict"], "NOT_VERIFIED")

    def test_missing_or_unclear_log_not_verified(self):
        for log in (None, "", "some other output\n"):
            out = R.evaluate(**_case(job_log=log))
            self.assertEqual(out["diff_coverage"], "UNKNOWN")
            self.assertEqual(out["verdict"], "NOT_VERIFIED")

    def test_full_diff_line_must_be_a_whole_log_line(self):
        planted = "2026-12-01T10:01:10Z PR title: x Tokens: 1, total tokens under limit: 2, returning full diff.\n"
        self.assertEqual(R.diff_coverage(planted), "UNKNOWN")

    def test_other_workflow_cannot_vouch(self):
        case = _case()
        case["run"]["path"] = ".github/workflows/something-else.yml"
        self.assertIn("run is not " + R.WORKFLOW_PATH, R.evaluate(**case)["reasons"])

    def test_pull_request_event_or_branch_copy_rejected(self):
        case = _case()
        case["run"].update(event="pull_request", head_branch="feature")
        reasons = R.evaluate(**case)["reasons"]
        self.assertIn("run was not started by a PR comment", reasons)
        self.assertIn("run did not use the workflow file on main", reasons)

    def test_comment_must_match_run_artifact(self):
        case = _case()
        case["artifact_receipt"]["head_sha"] = "e" * 40
        self.assertIn("receipt comment differs from the run's own artifact", R.evaluate(**case)["reasons"])

    def test_missing_artifact(self):
        self.assertEqual(R.evaluate(**_case(artifact_receipt=None))["verdict"], "NOT_VERIFIED")

    def test_comments_outside_run_window(self):
        case = _case()
        case["receipt_comment"]["created_at"] = "2026-12-02T00:00:00Z"
        case["review_comment"]["created_at"] = "2026-11-30T00:00:00Z"
        reasons = R.evaluate(**case)["reasons"]
        self.assertIn("receipt comment was not posted while the run was going", reasons)
        self.assertIn("review comment was not posted while the run was going", reasons)

    def test_failed_run_and_human_poster_rejected(self):
        case = _case()
        case["run"]["conclusion"] = "failure"
        case["receipt_comment"]["user"] = {"login": "someone"}
        reasons = R.evaluate(**case)["reasons"]
        self.assertIn("run did not succeed", reasons)
        self.assertIn("receipt comment was not posted by github-actions[bot]", reasons)

    def test_no_receipt(self):
        out = R.evaluate(**_case(receipt_comment=None))
        self.assertEqual(out["reasons"], ["no PR-Agent review receipt on this PR"])


class HelperTests(unittest.TestCase):
    def test_pick_review_comment_newest_after_start(self):
        def c(cid, at, login="github-actions[bot]"):
            return {"id": cid, "created_at": at, "user": {"login": login}, "body": "## PR Reviewer Guide"}
        got = R.pick_review_comment(
            [c(1, "2026-12-01T09:00:00Z"), c(2, "2026-12-01T10:05:00Z"), c(3, "2026-12-01T10:06:00Z", "someone")],
            R._ts("2026-12-01T10:00:00Z"))
        self.assertEqual(got["id"], 2)

    def test_round_trip_comment(self):
        case = _case()
        self.assertEqual(_receipt(case), case["artifact_receipt"])

    def test_smoke_test_and_input_flags(self):
        self.assertEqual(R.main(["--smoke-test"]), 0)
        self.assertEqual(R.main(["smoke-test"]), 0)
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump(R.smoke_case(), fh)
        self.assertEqual(R.main(["--input", fh.name]), 0)
        Path(fh.name).unlink()


class WorkflowWiringTests(unittest.TestCase):
    text = (ROOT / ".github" / "workflows" / "pr-agent-review.yml").read_text()

    def test_receipt_steps_present_and_gated(self):
        self.assertIn("python3 tools/pr_agent_review_receipt.py write", self.text)
        self.assertIn("name: pr-agent-review-receipt", self.text)
        self.assertIn('pr_reviewer.persistent_comment: "false"', self.text)
        self.assertEqual(self.text.count("if: steps.gate.outputs.ok == 'true'"), 4)

    def test_only_plain_review_starts_the_model(self):
        self.assertIn('if [[ "$trimmed" != "/review" ]]; then', self.text)
        self.assertIn("COMMENT_BODY: ${{ github.event.comment.body }}", self.text)

    def test_job_name_matches_tool(self):
        self.assertIn(f"  {R.REVIEW_JOB}:\n", self.text)

    def test_checkout_is_default_branch_without_credentials(self):
        self.assertIn("ref: ${{ github.event.repository.default_branch }}", self.text)
        self.assertIn("persist-credentials: false", self.text)


if __name__ == "__main__":
    unittest.main()

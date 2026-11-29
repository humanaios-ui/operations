"""Offline checks for tools/pr_agent_review_receipt.py (no GitHub calls)."""

import copy
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("receipt", ROOT / "tools" / "pr_agent_review_receipt.py")
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)

REPO = "humanaios-ui/operations"
HEAD = "a" * 40


def _review(cid=11, at="2026-12-01T10:02:00Z", login="github-actions[bot]"):
    return {"id": cid, "created_at": at, "user": {"login": login},
            "body": "## PR Reviewer Guide 🔍\n..."}


def _receipt(**over):
    rec = R.build_receipt(
        repo=REPO, pr=7, head_before=HEAD, head_after=HEAD, review_comment=_review(),
        run_id=99, run_attempt=1, workflow_ref=f"{REPO}/{R.WORKFLOW_PATH}@refs/heads/main",
        trigger_comment_id=5, requested_by="humanaios-ui", model="gpt-5.4",
        model_version="2026-03-05", deployment="pr-review", max_model_tokens=32000, chars=4000)
    rec.update(over)
    return rec


def _case(receipt=None, **over):
    receipt = receipt or _receipt()
    case = {
        "repo": REPO,
        "pr": {"number": 7, "head": {"sha": HEAD}},
        "default_branch": "main",
        "receipt_comment": {"user": {"login": "github-actions[bot]"},
                            "created_at": "2026-12-01T10:02:30Z",
                            "body": R.render_comment(receipt)},
        "run": {"id": 99, "path": R.WORKFLOW_PATH, "event": "issue_comment",
                "head_branch": "main", "conclusion": "success",
                "repository": {"full_name": REPO},
                "run_started_at": "2026-12-01T10:00:00Z",
                "updated_at": "2026-12-01T10:03:00Z"},
        "artifact_receipt": copy.deepcopy(receipt),
        "review_comment": _review(),
    }
    case.update(over)
    return case


class ReceiptTests(unittest.TestCase):
    def test_valid_receipt_verifies(self):
        out = R.evaluate(**_case())
        self.assertEqual(out["verdict"], "VERIFIED", out["reasons"])
        self.assertEqual(out["authority_effect"], "NONE")

    def test_push_after_review_voids_it(self):
        c = _case()
        c["pr"] = {"number": 7, "head": {"sha": "b" * 40}}
        out = R.evaluate(**c)
        self.assertEqual(out["verdict"], "NOT_VERIFIED")
        self.assertTrue(any("head moved since" in r for r in out["reasons"]))

    def test_head_moved_during_review(self):
        rec = _receipt(head_sha_at_start="c" * 40, head_unchanged_during_review=False)
        out = R.evaluate(**_case(rec))
        self.assertIn("PR head moved while the review ran", out["reasons"])

    def test_other_workflow_cannot_vouch(self):
        c = _case()
        c["run"] = dict(c["run"], path=".github/workflows/something-else.yml")
        self.assertIn("run is not " + R.WORKFLOW_PATH, R.evaluate(**c)["reasons"])

    def test_pull_request_event_or_branch_copy_rejected(self):
        c = _case()
        c["run"] = dict(c["run"], event="pull_request", head_branch="feature")
        reasons = R.evaluate(**c)["reasons"]
        self.assertIn("run was not started by a PR comment", reasons)
        self.assertIn("run did not use the workflow file on main", reasons)

    def test_comment_must_match_run_artifact(self):
        c = _case()
        c["artifact_receipt"] = dict(c["artifact_receipt"], head_sha="d" * 40)
        self.assertIn("receipt comment differs from the run's own artifact", R.evaluate(**c)["reasons"])

    def test_missing_artifact(self):
        c = _case(artifact_receipt=None)
        self.assertEqual(R.evaluate(**c)["verdict"], "NOT_VERIFIED")

    def test_comments_outside_run_window(self):
        c = _case()
        c["receipt_comment"] = dict(c["receipt_comment"], created_at="2026-12-02T00:00:00Z")
        c["review_comment"] = _review(at="2026-11-30T00:00:00Z")
        reasons = R.evaluate(**c)["reasons"]
        self.assertIn("receipt comment was not posted while the run was going", reasons)
        self.assertIn("review comment was not posted while the run was going", reasons)

    def test_large_diff_not_verified(self):
        rec = _receipt(patch_chars=R.PATCH_CHAR_BUDGET + 1, diff_fit_budget=False)
        out = R.evaluate(**_case(rec))
        self.assertTrue(any("input budget" in r for r in out["reasons"]))

    def test_failed_run_and_human_poster_rejected(self):
        c = _case()
        c["run"] = dict(c["run"], conclusion="failure")
        c["receipt_comment"] = dict(c["receipt_comment"], user={"login": "someone"})
        reasons = R.evaluate(**c)["reasons"]
        self.assertIn("run did not succeed", reasons)
        self.assertIn("receipt comment was not posted by github-actions[bot]", reasons)

    def test_no_receipt(self):
        out = R.evaluate(**_case(receipt_comment=None))
        self.assertEqual(out["reasons"], ["no PR-Agent review receipt on this PR"])

    def test_patch_chars_counts_missing_patch_as_over_budget(self):
        self.assertEqual(R.patch_chars([{"patch": "abc", "changes": 1}]), 3)
        self.assertGreater(R.patch_chars([{"changes": 5}]), R.PATCH_CHAR_BUDGET)
        self.assertEqual(R.patch_chars([{"changes": 0}]), 0)  # rename only

    def test_pick_review_comment_newest_after_start(self):
        old = _review(cid=1, at="2026-12-01T09:00:00Z")
        new = _review(cid=2, at="2026-12-01T10:05:00Z")
        human = _review(cid=3, at="2026-12-01T10:06:00Z", login="someone")
        got = R.pick_review_comment([old, new, human], R._ts("2026-12-01T10:00:00Z"))
        self.assertEqual(got["id"], 2)

    def test_round_trip_comment(self):
        rec = _receipt()
        self.assertEqual(R.receipt_from_comment(R.render_comment(rec)), rec)


class WorkflowWiringTests(unittest.TestCase):
    text = (ROOT / ".github" / "workflows" / "pr-agent-review.yml").read_text()

    def test_receipt_steps_present_and_gated(self):
        self.assertIn("python3 tools/pr_agent_review_receipt.py write", self.text)
        self.assertIn("name: pr-agent-review-receipt", self.text)
        self.assertIn('pr_reviewer.persistent_comment: "false"', self.text)
        self.assertEqual(self.text.count("if: steps.gate.outputs.ok == 'true'"), 4)

    def test_checkout_is_default_branch_without_credentials(self):
        self.assertIn("ref: ${{ github.event.repository.default_branch }}", self.text)
        self.assertIn("persist-credentials: false", self.text)


if __name__ == "__main__":
    unittest.main()

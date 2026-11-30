"""Offline checks for tools/pr_agent_review_receipt.py (no GitHub calls)."""

import contextlib
import copy
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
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
        self.assertIn("a push or retarget reached the PR after the review started", out["reasons"])

    def test_unreadable_history_fails_closed(self):
        out = R.evaluate(**_case(pushes_since_receipt=None))
        self.assertIn("could not read the PR's full push and retarget history since the review started",
                      out["reasons"])

    def test_push_while_review_ran(self):
        out = R.evaluate(**_with_receipt(pushes_during_review=1, head_unchanged_during_review=False))
        self.assertIn("a push or retarget reached the PR while the review ran, or its history was unreadable",
                      out["reasons"])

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
                     "Cannot reconstruct GitHub patch for big.json: content read failed",
                     "Failed to extend patch for file: tools/x.py"):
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


class HistoryTests(unittest.TestCase):
    """_changes_since with GitHub replaced by recorded answers."""

    def _run(self, runs_pages, timeline, total=None):
        calls = []

        def fake_request(method, path, body=None, token=None):
            calls.append(path)
            page = int(path.rsplit("page=", 1)[1])
            got = runs_pages[page - 1] if page <= len(runs_pages) else []
            return {"total_count": total if total is not None else sum(map(len, runs_pages)),
                    "workflow_runs": got}

        orig_req, orig_paged = R._request, R._paged
        R._request = fake_request
        R._paged = lambda path, token=None, key=None: timeline
        try:
            return R._changes_since("o/r", 7, "feat", "A", "2026-12-01T10:00:00Z", "t"), calls
        finally:
            R._request, R._paged = orig_req, orig_paged

    def test_push_and_push_back_counts(self):
        runs = [[{"head_sha": "B", "pull_requests": [{"number": 7}]},
                 {"head_sha": "A", "pull_requests": [{"number": 7}]}]]
        n, calls = self._run(runs, [])
        self.assertEqual(n, 1)
        self.assertIn("branch=feat", calls[0])

    def test_retarget_and_return_counts(self):
        tl = [{"event": "base_ref_changed", "created_at": "2026-12-01T10:01:00Z"},
              {"event": "base_ref_changed", "created_at": "2026-12-01T10:02:00Z"},
              {"event": "base_ref_changed", "created_at": "2026-11-30T10:00:00Z"}]
        n, _ = self._run([[]], tl)
        self.assertEqual(n, 2)

    def test_force_push_counts(self):
        tl = [{"event": "head_ref_force_pushed", "created_at": "2026-12-01T10:01:00Z"}]
        self.assertEqual(self._run([[]], tl)[0], 1)

    def test_truncated_run_list_returns_none(self):
        page = [{"head_sha": "A", "pull_requests": [{"number": 7}]}] * 100
        n, _ = self._run([page], [], total=250)
        self.assertIsNone(n)

    def _raising(self, where):
        def boom(*a, **k):
            raise R.urllib.error.HTTPError("u", 403, "rate limit", {}, None)
        orig_req, orig_paged = R._request, R._paged
        if where == "runs":
            R._request = boom
            R._paged = lambda path, token=None, key=None: []
        else:
            R._request = lambda m, path, body=None, token=None: {"total_count": 0, "workflow_runs": []}
            R._paged = boom
        try:
            return R._changes_since("o/r", 7, "feat", "A", "2026-12-01T10:00:00Z", "t")
        finally:
            R._request, R._paged = orig_req, orig_paged

    def test_run_list_http_error_returns_none(self):
        self.assertIsNone(self._raising("runs"))

    def test_timeline_http_error_returns_none(self):
        self.assertIsNone(self._raising("timeline"))

    def _verify(self, changes):
        """Run cmd_verify on the smoke case with GitHub stubbed; `changes` is
        what the push/retarget history returns from the run's start."""
        seen = {}
        case = R.smoke_case()
        repo = case["repo"]
        rec = R.receipt_from_comment(case["receipt_comment"]["body"])
        answers = {
            f"/repos/{repo}/pulls/7": dict(case["pr"], head={"sha": case["pr"]["head"]["sha"], "ref": "feat"}),
            f"/repos/{repo}": {"default_branch": "main"},
            f"/repos/{repo}/actions/runs/{rec['run_id']}": case["run"],
            f"/repos/{repo}/issues/comments/{rec['review_comment_id']}": case["review_comment"],
        }
        saved = {k: getattr(R, k) for k in ("_token", "_request", "_paged", "_download_artifact_receipt",
                                             "_review_job_log", "_merge_base", "_changes_since")}
        R._token = lambda: "t"
        R._request = lambda m, path, body=None, token=None: answers[path]
        R._paged = lambda path, token=None, key=None: [case["receipt_comment"]]
        R._download_artifact_receipt = lambda *a: case["artifact_receipt"]
        R._review_job_log = lambda *a: case["job_log"]
        R._merge_base = lambda *a: case["current_merge_base"]

        def fake_changes(repo_, pr, head_ref, head_sha, since, token):
            seen["since"] = since
            return changes
        R._changes_since = fake_changes
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                code = R.cmd_verify(repo, 7)
        finally:
            for k, v in saved.items():
                setattr(R, k, v)
        self.assertEqual(seen["since"], case["run"]["run_started_at"])
        return code, json.loads(out.getvalue())

    def test_verify_passes_with_no_changes_since_run_start(self):
        code, verdict = self._verify(0)
        self.assertEqual((code, verdict["verdict"]), (0, "VERIFIED"), verdict["reasons"])

    def test_verify_rejects_push_and_push_back_after_write_check(self):
        # A -> B -> A between write's own check and the receipt post: the head
        # is A again, but runs on B exist after the run's start.
        code, verdict = self._verify(1)
        self.assertEqual(code, 1)
        self.assertIn("a push or retarget reached the PR after the review started", verdict["reasons"])

    def test_verify_fails_closed_on_unreadable_history(self):
        code, verdict = self._verify(None)
        self.assertEqual(code, 1)
        self.assertIn("could not read the PR's full push and retarget history since the review started",
                      verdict["reasons"])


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

    def test_start_time_is_githubs_not_the_runners(self):
        self.assertIn('actions/runs/${RUN_ID}" --jq .run_started_at', self.text)
        self.assertIn('echo "started=${started}"', self.text)
        self.assertNotIn('started=$(date', self.text)

    def test_job_name_matches_tool(self):
        self.assertIn(f"  {R.REVIEW_JOB}:\n", self.text)

    def test_checkout_is_this_runs_commit_without_credentials(self):
        self.assertIn("ref: ${{ github.sha }}", self.text)
        self.assertNotIn("ref: ${{ github.event.repository.default_branch }}", self.text)
        self.assertIn("persist-credentials: false", self.text)


FAKE_GH = """#!/usr/bin/env bash
# Stand-in for gh: run counts fail with a rate-limit error until the
# marker file exists; the rate_limit endpoint says the reset is now.
if [[ "$2" == rate_limit ]]; then date -u +%s; exit 0; fi
if [[ "$MODE" == fail || ! -f "$STATE" ]]; then
  touch "$STATE"; echo "API rate limit exceeded for installation (HTTP 403)" >&2; exit 1
fi
echo 7
"""


@unittest.skipUnless(shutil.which("bash"), "needs bash")
class RunCountTests(unittest.TestCase):
    """The gate's count() shell function, run with a stand-in gh."""

    def _run(self, mode):
        text = (ROOT / ".github" / "workflows" / "pr-agent-review.yml").read_text()
        body = re.search(r"( {10}count\(\) \{.*?\n {10}\})", text, re.S).group(1)
        with tempfile.TemporaryDirectory() as d:
            gh = Path(d) / "gh"
            gh.write_text(FAKE_GH)
            gh.chmod(0o755)
            script = "set -euo pipefail\nsince=2026-11-01\n" + body + "\nx=\"$(count o/r success)\"; echo \"got=$x\"\n"
            env = dict(os.environ, PATH=f"{d}:{os.environ['PATH']}", STATE=str(Path(d) / "s"), MODE=mode)
            return subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True, timeout=60)

    def test_waits_for_reset_and_retries_once(self):
        out = self._run("once")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("got=7", out.stdout)
        self.assertIn("API rate limit exceeded", out.stderr)
        self.assertIn("then trying once more", out.stderr)

    def test_still_failing_stops_before_the_model(self):
        out = self._run("fail")
        self.assertNotEqual(out.returncode, 0)
        self.assertNotIn("got=", out.stdout)
        self.assertIn("Not calling the model", out.stderr)
        self.assertEqual(out.stderr.count("Run count lookup failed for o/r (success), try"), 2)

    def test_job_timeout_covers_the_wait(self):
        text = (ROOT / ".github" / "workflows" / "pr-agent-review.yml").read_text()
        self.assertIn("timeout-minutes: 25", text)
        self.assertIn("(( wait > 600 ))", text)


if __name__ == "__main__":
    unittest.main()

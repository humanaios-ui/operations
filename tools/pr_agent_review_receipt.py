#!/usr/bin/env python3
"""Receipts that prove which run wrote a PR-Agent (GPT on Azure) review.

Why: PR-Agent posts as `github-actions[bot]`, the same name every workflow in
this repo posts as. A comment alone cannot show that the GPT reviewer wrote
it, which version of the PR it read, or whether it read the whole diff.
Q-PR-AGENT-REVIEWER-01 records this as the open risk that keeps its review
advisory (item 2: no).

Commands:

  write   Run inside .github/workflows/pr-agent-review.yml, after the review.
          Writes receipt.json (uploaded by the workflow as an artifact of the
          same run) and posts the same JSON as a PR comment.

  verify  Run by anyone with read access:
              python3 tools/pr_agent_review_receipt.py verify --pr 1234
          Checks the newest receipt on the PR against GitHub itself:
            - the run that wrote it is this workflow file, started by a PR
              comment, from the default branch, and succeeded;
            - the run's own artifact holds the same receipt (another workflow
              cannot upload an artifact into this run);
            - the receipt and the review comment were posted while that run
              was going;
            - no push reached the PR while the review ran, and none since
              (a push voids the receipt, like an admit line);
            - the PR compared against the same base branch and merge base
              from the start of the review until now (a retarget changes the
              diff without moving the head);
            - PR-Agent's own log in that run says it sent the whole diff
              ("returning full diff") and did not prune it or drop any file
              (ignore list, extension filter, unreadable or unextendable patch).
          Prints a JSON verdict. Exit 0 = VERIFIED, 1 = NOT_VERIFIED.

  --smoke-test        Offline self-check of the verdict logic (no GitHub calls).
  --input CASE.json   Offline: evaluate one recorded case (the keyword
                      arguments of evaluate()) and print the verdict.

Builder v1.7 compliant.

AUTHORITY_EFFECT: NONE. A VERIFIED receipt is evidence only. Whether it fills
the different-agent review line is Night's ruling (Q-PR-AGENT-REVIEWER-01,
item 2), not this tool's.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timedelta

TOOL_NAME = "pr_agent_review_receipt"
TOOL_VERSION = "1.3.1"
TOOL_CATEGORY = "validation_tool"
SCHEMA = "humanaios.pr-agent-review-receipt.v2"
MARKER = "<!-- pr-agent-review-receipt -->"
WORKFLOW_PATH = ".github/workflows/pr-agent-review.yml"
REVIEW_JOB = "pr_agent_review"
ARTIFACT_NAME = "pr-agent-review-receipt"
BOT_LOGIN = "github-actions[bot]"
REVIEW_HEADER = "PR Reviewer Guide"
# PR-Agent 0.50.0 (pr_agent/algo/pr_processing.py) logs one of these at INFO
# when it builds the review prompt. Only the first means the whole diff went
# to the model. The match is anchored to a whole log line.
FULL_DIFF_LINE = re.compile(
    r"^(?:\S+Z )?Tokens: \d+, total tokens under limit: \d+, returning full diff\.$", re.M)
# Any of these in the review job's log means some of the change did not reach
# the model: the diff was pruned or repacked, files were dropped by PR-Agent's
# ignore list or by extension, or a file's patch could not be rebuilt.
# (pr_agent/algo/pr_processing.py and git_providers/github_provider.py, 0.50.0)
PARTIAL_MARKERS = (
    "pruning diff",
    "repacking",
    "Filtered out [ignore] files",
    "Filtered out files with invalid extensions",
    "Cannot reconstruct GitHub patch",
    "Failed to extend patch for file",
)
# Comments can land a little after GitHub stamps the run's last update.
WINDOW_SLACK = timedelta(minutes=2)

API = "https://api.github.com"


# ----------------------------------------------------------------- GitHub I/O

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # noqa: D401
        return None


def _token() -> str:
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if tok:
        return tok
    out = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=False)
    if out.returncode == 0 and out.stdout.strip():
        return out.stdout.strip()
    sys.exit("No GitHub token: set GH_TOKEN or sign in with gh.")


def _request(method: str, path: str, body: dict | None = None, token: str | None = None):
    url = path if path.startswith("http") else f"{API}{path}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("Authorization", f"Bearer {token or _token()}")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode() or "null")


def _paged(path: str, token: str | None = None, key: str | None = None) -> list:
    items, page = [], 1
    sep = "&" if "?" in path else "?"
    while True:
        batch = _request("GET", f"{path}{sep}per_page=100&page={page}", token=token)
        if key:
            batch = batch.get(key, [])
        items.extend(batch)
        if len(batch) < 100:
            return items
        page += 1


def _get_redirected(path: str, token: str) -> bytes:
    """GET a GitHub endpoint that answers with a redirect to signed storage;
    follow the redirect without sending the token there."""
    req = urllib.request.Request(f"{API}{path}")
    req.add_header("Authorization", f"Bearer {token}")
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(req, timeout=30) as resp:
            return resp.read()
    except urllib.error.HTTPError as err:
        if err.code not in (301, 302, 303, 307, 308):
            raise
        with urllib.request.urlopen(err.headers["Location"], timeout=60) as resp:
            return resp.read()


def _download_artifact_receipt(repo: str, run_id: int, token: str) -> dict | None:
    arts = _paged(f"/repos/{repo}/actions/runs/{run_id}/artifacts", token=token, key="artifacts")
    arts = [a for a in arts if a.get("name") == ARTIFACT_NAME and not a.get("expired")]
    if not arts:
        return None
    blob = _get_redirected(f"/repos/{repo}/actions/artifacts/{arts[0]['id']}/zip", token)
    with zipfile.ZipFile(io.BytesIO(blob)) as zf:
        return json.loads(zf.read("receipt.json").decode())


def _review_job_log(repo: str, run_id: int, token: str) -> str | None:
    jobs = _paged(f"/repos/{repo}/actions/runs/{run_id}/jobs", token=token, key="jobs")
    jobs = [j for j in jobs if j.get("name") == REVIEW_JOB]
    if not jobs:
        return None
    try:
        return _get_redirected(f"/repos/{repo}/actions/jobs/{jobs[0]['id']}/logs", token).decode(
            "utf-8", "replace")
    except urllib.error.HTTPError:
        return None


def _merge_base(repo: str, base_ref: str, head_sha: str, token: str) -> str | None:
    ref = urllib.parse.quote(base_ref, safe="")
    try:
        cmp = _request("GET", f"/repos/{repo}/compare/{ref}...{head_sha}", token=token)
    except urllib.error.HTTPError:
        return None
    return (cmp.get("merge_base_commit") or {}).get("sha")


def _changes_since(repo: str, pr: int, head_ref: str, head_sha: str, since: str,
                   token: str) -> int | None:
    """Pushes and retargets of the PR since `since`, or None when the history
    could not be read in full (callers treat None as a change: fail closed).
    A failed history request (HTTP error, timeout, bad JSON) also gives None,
    so verify still prints its verdict and write still posts its receipt."""
    try:
        return _read_changes(repo, pr, head_ref, head_sha, since, token)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, TypeError):
        return None


def _read_changes(repo: str, pr: int, head_ref: str, head_sha: str, since: str,
                  token: str) -> int | None:
    """The reads behind _changes_since; may raise on a failed request.

    Counted: pull_request workflow runs on this PR's branch for any other head
    (this repo runs many pull_request workflows, so a push leaves runs behind),
    plus the timeline's head_ref_force_pushed and base_ref_changed events."""
    q = urllib.parse.quote(f">={since}", safe="")
    branch = urllib.parse.quote(head_ref, safe="")
    path = f"/repos/{repo}/actions/runs?event=pull_request&branch={branch}&created={q}"
    runs, page = [], 1
    while True:
        batch = _request("GET", f"{path}&per_page=100&page={page}", token=token)
        got = batch.get("workflow_runs", [])
        runs.extend(got)
        if len(runs) >= batch.get("total_count", 0) or not got:
            break
        page += 1
    if len(runs) < batch.get("total_count", 0):
        return None  # GitHub stopped paging before the end
    other_heads = {
        r["head_sha"] for r in runs
        if r.get("head_sha") != head_sha
        and any(p.get("number") == pr for p in r.get("pull_requests") or [])
    }
    timeline = _paged(f"/repos/{repo}/issues/{pr}/timeline", token=token)
    moved = [e for e in timeline
             if e.get("event") in ("head_ref_force_pushed", "base_ref_changed")
             and e.get("created_at") and _ts(e["created_at"]) >= _ts(since)]
    return len(other_heads) + len(moved)


# --------------------------------------------------------------- pure logic

def _ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def diff_coverage(job_log: str | None) -> str:
    """FULL only when PR-Agent's own log says it sent the whole diff and
    nothing in the log says it pruned, repacked or dropped any file."""
    if not job_log:
        return "UNKNOWN"
    if any(m in job_log for m in PARTIAL_MARKERS):
        return "PARTIAL"
    return "FULL" if FULL_DIFF_LINE.search(job_log) else "UNKNOWN"


def pick_review_comment(comments: list[dict], not_before: datetime) -> dict | None:
    """Newest PR-Agent review comment by the bot, posted at or after the run's
    start."""
    hits = [
        c for c in comments
        if (c.get("user") or {}).get("login") == BOT_LOGIN
        and REVIEW_HEADER in (c.get("body") or "")
        and _ts(c["created_at"]) >= not_before
    ]
    return max(hits, key=lambda c: c["created_at"]) if hits else None


def build_receipt(*, repo: str, pr: int, head_before: str, head_after: str,
                  pushes_during_review: int | None, base_ref_before: str, base_ref: str,
                  merge_base_before: str | None, merge_base: str | None,
                  review_comment: dict | None, run_id: int, run_attempt: int,
                  workflow_ref: str, trigger_comment_id: int, requested_by: str,
                  model: str, model_version: str, deployment: str,
                  max_model_tokens: int) -> dict:
    return {
        "schema": SCHEMA,
        "repository": repo,
        "pr": pr,
        "head_sha": head_after,
        "head_sha_at_start": head_before,
        "pushes_during_review": pushes_during_review,
        "head_unchanged_during_review": head_before == head_after and pushes_during_review == 0,
        "comparison_history_complete": pushes_during_review is not None,
        "base_ref": base_ref,
        "merge_base_sha": merge_base,
        "comparison_unchanged_during_review": (
            base_ref_before == base_ref and merge_base is not None and merge_base_before == merge_base),
        "review_comment_id": review_comment["id"] if review_comment else None,
        "review_comment_created_at": review_comment["created_at"] if review_comment else None,
        "run_id": run_id,
        "run_attempt": run_attempt,
        "workflow_ref": workflow_ref,
        "trigger_comment_id": trigger_comment_id,
        "requested_by": requested_by,
        "reviewer": "PR-Agent 0.50.0",
        "model": model,
        "model_version": model_version,
        "azure_deployment": deployment,
        "max_model_tokens": max_model_tokens,
        "diff_coverage": "checked by verify from this run's PR-Agent log",
        "authority_effect": "NONE",
    }


def receipt_from_comment(body: str) -> dict | None:
    if MARKER not in body:
        return None
    start = body.find("```json")
    end = body.find("```", start + 7)
    if start < 0 or end < 0:
        return None
    try:
        return json.loads(body[start + 7:end])
    except json.JSONDecodeError:
        return None


def evaluate(*, repo: str, pr: dict, default_branch: str, receipt_comment: dict | None,
             run: dict | None, artifact_receipt: dict | None,
             review_comment: dict | None, job_log: str | None,
             current_merge_base: str | None, pushes_since_receipt: int | None) -> dict:
    """Return {"verdict": "VERIFIED"|"NOT_VERIFIED", "reasons": [...], ...}.
    Every check runs so the reasons list is complete."""
    reasons: list[str] = []
    receipt = receipt_from_comment(receipt_comment["body"]) if receipt_comment else None
    current_head = pr["head"]["sha"]

    if receipt is None:
        reasons.append("no PR-Agent review receipt on this PR")
        return {"verdict": "NOT_VERIFIED", "reasons": reasons, "pr": pr["number"],
                "current_head": current_head}

    if (receipt_comment.get("user") or {}).get("login") != BOT_LOGIN:
        reasons.append("receipt comment was not posted by github-actions[bot]")
    if receipt.get("schema") != SCHEMA:
        reasons.append("receipt schema is not " + SCHEMA)
    if receipt.get("repository") != repo or receipt.get("pr") != pr["number"]:
        reasons.append("receipt names another repository or PR")
    if receipt.get("head_sha") != current_head:
        reasons.append("PR head moved since the review (receipt %s, now %s)"
                       % (str(receipt.get("head_sha"))[:12], current_head[:12]))
    if pushes_since_receipt is None:
        reasons.append("could not read the PR's full push and retarget history since the review started")
    elif pushes_since_receipt:
        reasons.append("a push or retarget reached the PR after the review started")
    if not receipt.get("head_unchanged_during_review"):
        reasons.append("a push or retarget reached the PR while the review ran, or its history was unreadable")
    if not receipt.get("comparison_unchanged_during_review"):
        reasons.append("the PR's base branch or merge base changed while the review ran")
    if receipt.get("base_ref") != (pr.get("base") or {}).get("ref"):
        reasons.append("PR now targets another base branch than the one reviewed")
    if not receipt.get("merge_base_sha") or receipt.get("merge_base_sha") != current_merge_base:
        reasons.append("merge base changed since the review, so the diff may differ")

    coverage = diff_coverage(job_log)
    if coverage == "PARTIAL":
        reasons.append("PR-Agent's log shows it pruned the diff; the model saw only part of it")
    elif coverage == "UNKNOWN":
        reasons.append("PR-Agent's log does not show that it sent the whole diff")

    if run is None:
        reasons.append("the run named in the receipt was not found")
    else:
        if run.get("path") != WORKFLOW_PATH:
            reasons.append("run is not " + WORKFLOW_PATH)
        if run.get("event") != "issue_comment":
            reasons.append("run was not started by a PR comment")
        if run.get("head_branch") != default_branch:
            reasons.append("run did not use the workflow file on " + default_branch)
        if (run.get("repository") or {}).get("full_name") != repo:
            reasons.append("run belongs to another repository")
        if run.get("conclusion") != "success":
            reasons.append("run did not succeed")
        if run.get("id") != receipt.get("run_id"):
            reasons.append("run id does not match the receipt")
        start = run.get("run_started_at") or run.get("created_at")
        end = run.get("updated_at")
        if start and end:
            lo, hi = _ts(start), _ts(end) + WINDOW_SLACK
            if not (lo <= _ts(receipt_comment["created_at"]) <= hi):
                reasons.append("receipt comment was not posted while the run was going")
            if review_comment and not (lo <= _ts(review_comment["created_at"]) <= hi):
                reasons.append("review comment was not posted while the run was going")

    if artifact_receipt is None:
        reasons.append("the run has no receipt artifact (expired, or not written)")
    elif artifact_receipt != receipt:
        reasons.append("receipt comment differs from the run's own artifact")

    if review_comment is None:
        reasons.append("the review comment named in the receipt was not found")
    else:
        if (review_comment.get("user") or {}).get("login") != BOT_LOGIN:
            reasons.append("review comment was not posted by github-actions[bot]")
        if REVIEW_HEADER not in (review_comment.get("body") or ""):
            reasons.append("review comment is not a PR-Agent review")
        if review_comment.get("id") != receipt.get("review_comment_id"):
            reasons.append("review comment id does not match the receipt")

    return {
        "verdict": "VERIFIED" if not reasons else "NOT_VERIFIED",
        "reasons": reasons,
        "pr": pr["number"],
        "current_head": current_head,
        "receipt_head": receipt.get("head_sha"),
        "diff_coverage": coverage,
        "run_id": receipt.get("run_id"),
        "model": receipt.get("model"),
        "model_version": receipt.get("model_version"),
        "review_comment_id": receipt.get("review_comment_id"),
        "authority_effect": "NONE",
    }


def render_comment(receipt: dict) -> str:
    same = "yes" if receipt["head_unchanged_during_review"] else "NO"
    found = "yes" if receipt["review_comment_id"] else "NO"
    return "\n".join([
        MARKER,
        "### PR-Agent review receipt",
        "",
        f"- Reviewed PR version: `{receipt['head_sha']}` against `{receipt['base_ref']}`",
        f"- Model: `{receipt['model']}` (version {receipt['model_version']}) on Azure deployment `{receipt['azure_deployment']}`",
        f"- Review comment found: {found}; no push while it ran: {same}",
        f"- Check it, including whether the model saw the whole diff: `python3 tools/pr_agent_review_receipt.py verify --pr {receipt['pr']}`",
        "",
        "A later push voids this receipt. Evidence only: whether a PR-Agent review counts as the different-agent review is Night's ruling (Q-PR-AGENT-REVIEWER-01, item 2).",
        "",
        "```json",
        json.dumps(receipt, indent=2, sort_keys=True),
        "```",
    ])


# --------------------------------------------------------------- commands

def cmd_write() -> int:
    env = os.environ
    repo, pr = env["REPO"], int(env["PR_NUMBER"])
    token = _token()
    started = env["RUN_STARTED_AT"]
    pr_now = _request("GET", f"/repos/{repo}/pulls/{pr}", token=token)
    head_after = pr_now["head"]["sha"]
    comments = _paged(f"/repos/{repo}/issues/{pr}/comments?since={started}", token=token)
    receipt = build_receipt(
        repo=repo, pr=pr, head_before=env["HEAD_BEFORE"], head_after=head_after,
        pushes_during_review=_changes_since(repo, pr, pr_now["head"]["ref"], env["HEAD_BEFORE"],
                                            started, token),
        base_ref_before=env["BASE_REF_BEFORE"], base_ref=pr_now["base"]["ref"],
        merge_base_before=env.get("MERGE_BASE_BEFORE") or None,
        merge_base=_merge_base(repo, pr_now["base"]["ref"], head_after, token),
        review_comment=pick_review_comment(comments, _ts(started)),
        run_id=int(env["RUN_ID"]), run_attempt=int(env["RUN_ATTEMPT"]),
        workflow_ref=env["WORKFLOW_REF"],
        trigger_comment_id=int(env["TRIGGER_COMMENT_ID"]),
        requested_by=env["REQUESTED_BY"],
        model=env["MODEL"], model_version=env["MODEL_VERSION"],
        deployment=env["DEPLOYMENT"], max_model_tokens=int(env["MAX_MODEL_TOKENS"]),
    )
    with open("receipt.json", "w") as fh:
        json.dump(receipt, fh, indent=2, sort_keys=True)
    _request("POST", f"/repos/{repo}/issues/{pr}/comments", {"body": render_comment(receipt)}, token=token)
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0


def cmd_verify(repo: str, pr_number: int) -> int:
    token = _token()
    pr = _request("GET", f"/repos/{repo}/pulls/{pr_number}", token=token)
    default_branch = _request("GET", f"/repos/{repo}", token=token)["default_branch"]
    comments = _paged(f"/repos/{repo}/issues/{pr_number}/comments", token=token)
    receipts = [c for c in comments if MARKER in (c.get("body") or "")
                and (c.get("user") or {}).get("login") == BOT_LOGIN]
    receipt_comment = max(receipts, key=lambda c: c["created_at"]) if receipts else None
    receipt = receipt_from_comment(receipt_comment["body"]) if receipt_comment else None
    run = artifact = review = job_log = None
    pushes_since = 0
    if receipt and isinstance(receipt.get("run_id"), int):
        try:
            run = _request("GET", f"/repos/{repo}/actions/runs/{receipt['run_id']}", token=token)
        except urllib.error.HTTPError:
            run = None
        if run is not None:
            artifact = _download_artifact_receipt(repo, receipt["run_id"], token)
            job_log = _review_job_log(repo, receipt["run_id"], token)
        # From the run's start, so no gap is left between the push check in
        # `write` and the moment the receipt was posted.
        since = (run or {}).get("run_started_at") or receipt_comment["created_at"]
        pushes_since = _changes_since(repo, pr_number, pr["head"]["ref"], pr["head"]["sha"],
                                      since, token)
    if receipt and isinstance(receipt.get("review_comment_id"), int):
        try:
            review = _request("GET", f"/repos/{repo}/issues/comments/{receipt['review_comment_id']}", token=token)
        except urllib.error.HTTPError:
            review = None
    verdict = evaluate(
        repo=repo, pr=pr, default_branch=default_branch, receipt_comment=receipt_comment,
        run=run, artifact_receipt=artifact, review_comment=review, job_log=job_log,
        current_merge_base=_merge_base(repo, pr["base"]["ref"], pr["head"]["sha"], token),
        pushes_since_receipt=pushes_since)
    print(json.dumps(verdict, indent=2))
    return 0 if verdict["verdict"] == "VERIFIED" else 1


def smoke_case() -> dict:
    """A recorded case that should verify; used by --smoke-test and tests."""
    repo, head, base = "example/repo", "a" * 40, "c" * 40
    review = {"id": 11, "created_at": "2026-12-01T10:02:00Z",
              "user": {"login": BOT_LOGIN}, "body": "## " + REVIEW_HEADER}
    rec = build_receipt(repo=repo, pr=7, head_before=head, head_after=head,
                        pushes_during_review=0, base_ref_before="main", base_ref="main",
                        merge_base_before=base, merge_base=base,
                        review_comment=review, run_id=99, run_attempt=1,
                        workflow_ref=f"{repo}/{WORKFLOW_PATH}@refs/heads/main",
                        trigger_comment_id=5, requested_by="owner", model="gpt-5.4",
                        model_version="2026-03-05", deployment="pr-review",
                        max_model_tokens=32000)
    return dict(
        repo=repo, pr={"number": 7, "head": {"sha": head}, "base": {"ref": "main"}},
        default_branch="main",
        receipt_comment={"user": {"login": BOT_LOGIN}, "created_at": "2026-12-01T10:02:30Z",
                         "body": render_comment(rec)},
        run={"id": 99, "path": WORKFLOW_PATH, "event": "issue_comment", "head_branch": "main",
             "conclusion": "success", "repository": {"full_name": repo},
             "run_started_at": "2026-12-01T10:00:00Z", "updated_at": "2026-12-01T10:03:00Z"},
        artifact_receipt=dict(rec), review_comment=review,
        job_log="2026-12-01T10:01:10.1234567Z Tokens: 5120, total tokens under limit: 32000, returning full diff.\n",
        current_merge_base=base, pushes_since_receipt=0)


def run_smoke_test() -> int:
    """Offline: a good receipt verifies; after a push, or with a pruned diff, it does not."""
    case = smoke_case()
    good = evaluate(**case)["verdict"] == "VERIFIED"
    pushed = evaluate(**dict(case, pushes_since_receipt=1))["verdict"] == "NOT_VERIFIED"
    pruned = evaluate(**dict(case, job_log="Tokens: 40000, total tokens over limit: 32000, pruning diff."))
    ok = good and pushed and pruned["verdict"] == "NOT_VERIFIED"
    print(f"{TOOL_NAME} {TOOL_VERSION} smoke test: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--smoke-test", action="store_true", help="offline self-check, then exit")
    ap.add_argument("--input", help="offline: evaluate the case in this JSON file and print the verdict")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("write", help="inside the workflow only")
    sub.add_parser("smoke-test", help="same as --smoke-test")
    v = sub.add_parser("verify")
    v.add_argument("--pr", type=int, required=True)
    v.add_argument("--repo", default="humanaios-ui/operations")
    args = ap.parse_args(argv)
    if args.smoke_test or args.cmd == "smoke-test":
        return run_smoke_test()
    if args.input:
        with open(args.input, encoding="utf-8") as fh:
            verdict = evaluate(**json.load(fh))
        print(json.dumps(verdict, indent=2))
        return 0 if verdict["verdict"] == "VERIFIED" else 1
    if args.cmd == "write":
        return cmd_write()
    if args.cmd == "verify":
        return cmd_verify(args.repo, args.pr)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())

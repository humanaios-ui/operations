#!/usr/bin/env python3
"""Receipts that prove which run wrote a PR-Agent (GPT on Azure) review.

Why: PR-Agent posts as `github-actions[bot]`, the same name every workflow in
this repo posts as. A comment alone cannot show that the GPT reviewer wrote
it, or which version of the PR it read. Q-PR-AGENT-REVIEWER-01 records this
as the open risk that keeps its review advisory (item 2: no).

Two commands:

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
            - the PR head has not moved since the review (a push voids it,
              like an admit line);
            - the diff fit the model's input budget (else the model saw part
              of the change).
          Prints a JSON verdict. Exit 0 = VERIFIED, 1 = NOT_VERIFIED.

  smoke-test  Offline self-check of the verdict logic (no GitHub calls).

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
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timedelta, timezone

TOOL_NAME = "pr_agent_review_receipt"
TOOL_VERSION = "1.0.0"
TOOL_CATEGORY = "validation_tool"
SCHEMA = "humanaios.pr-agent-review-receipt.v1"
MARKER = "<!-- pr-agent-review-receipt -->"
WORKFLOW_PATH = ".github/workflows/pr-agent-review.yml"
ARTIFACT_NAME = "pr-agent-review-receipt"
BOT_LOGIN = "github-actions[bot]"
REVIEW_HEADER = "PR Reviewer Guide"
# Model input cap is 32,000 tokens (config.max_model_tokens). PR-Agent's own
# prompt takes some of it. About 4 characters a token: 100,000 characters of
# patch is about 25,000 tokens. Above this the review may have seen only part
# of the change. Approximate by design; the receipt records the raw number.
PATCH_CHAR_BUDGET = 100_000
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


def _paged(path: str, token: str | None = None) -> list:
    items, page = [], 1
    sep = "&" if "?" in path else "?"
    while True:
        batch = _request("GET", f"{path}{sep}per_page=100&page={page}", token=token)
        if isinstance(batch, dict):  # e.g. {"artifacts": [...]}
            return batch
        items.extend(batch)
        if len(batch) < 100:
            return items
        page += 1


def _download_artifact_receipt(repo: str, run_id: int, token: str) -> dict | None:
    listing = _request("GET", f"/repos/{repo}/actions/runs/{run_id}/artifacts?per_page=100", token=token)
    arts = [a for a in listing.get("artifacts", []) if a.get("name") == ARTIFACT_NAME and not a.get("expired")]
    if not arts:
        return None
    # GitHub answers with a redirect to signed storage; follow it without the token.
    req = urllib.request.Request(arts[0]["archive_download_url"])
    req.add_header("Authorization", f"Bearer {token}")
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(req, timeout=30) as resp:
            blob = resp.read()
    except urllib.error.HTTPError as err:
        if err.code not in (301, 302, 303, 307, 308):
            raise
        with urllib.request.urlopen(err.headers["Location"], timeout=60) as resp:
            blob = resp.read()
    with zipfile.ZipFile(io.BytesIO(blob)) as zf:
        return json.loads(zf.read("receipt.json").decode())


# --------------------------------------------------------------- pure logic

def _ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def patch_chars(files: list[dict]) -> int:
    """Characters of diff PR-Agent would read. A file with no patch (binary or
    too large for the API) counts as over budget, because the model saw none
    of it."""
    total = 0
    for f in files:
        patch = f.get("patch")
        if patch is None and (f.get("changes") or 0) > 0:
            return PATCH_CHAR_BUDGET + 1
        total += len(patch or "")
    return total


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
                  review_comment: dict | None, run_id: int, run_attempt: int,
                  workflow_ref: str, trigger_comment_id: int, requested_by: str,
                  model: str, model_version: str, deployment: str,
                  max_model_tokens: int, chars: int) -> dict:
    return {
        "schema": SCHEMA,
        "repository": repo,
        "pr": pr,
        "head_sha": head_after,
        "head_sha_at_start": head_before,
        "head_unchanged_during_review": head_before == head_after,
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
        "patch_chars": chars,
        "patch_char_budget": PATCH_CHAR_BUDGET,
        "diff_fit_budget": chars <= PATCH_CHAR_BUDGET,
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
             review_comment: dict | None) -> dict:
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
    if not receipt.get("head_unchanged_during_review"):
        reasons.append("PR head moved while the review ran")
    if not receipt.get("diff_fit_budget"):
        reasons.append("diff was larger than the model's input budget; the review may have seen only part of it")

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
        "run_id": receipt.get("run_id"),
        "model": receipt.get("model"),
        "model_version": receipt.get("model_version"),
        "review_comment_id": receipt.get("review_comment_id"),
        "authority_effect": "NONE",
    }


def render_comment(receipt: dict) -> str:
    fit = "yes" if receipt["diff_fit_budget"] else "NO (the model may have seen only part of the change)"
    same = "yes" if receipt["head_unchanged_during_review"] else "NO"
    found = "yes" if receipt["review_comment_id"] else "NO"
    return "\n".join([
        MARKER,
        "### PR-Agent review receipt",
        "",
        f"- Reviewed PR version: `{receipt['head_sha']}`",
        f"- Model: `{receipt['model']}` (version {receipt['model_version']}) on Azure deployment `{receipt['azure_deployment']}`",
        f"- Review comment found: {found}; PR unchanged while it ran: {same}; whole diff fit the input limit: {fit}",
        f"- Check it: `python3 tools/pr_agent_review_receipt.py verify --pr {receipt['pr']}`",
        "",
        "A later push voids this receipt. Evidence only: whether a PR-Agent review counts as the different-agent review is Night's ruling (Q-PR-AGENT-REVIEWER-01, item 2).",
        "",
        "```json",
        json.dumps(receipt, indent=2, sort_keys=True),
        "```",
    ])


# --------------------------------------------------------------- commands

def cmd_write(_args) -> int:
    env = os.environ
    repo, pr = env["REPO"], int(env["PR_NUMBER"])
    token = _token()
    started = _ts(env["RUN_STARTED_AT"])
    pr_now = _request("GET", f"/repos/{repo}/pulls/{pr}", token=token)
    files = _paged(f"/repos/{repo}/pulls/{pr}/files", token=token)
    comments = _paged(f"/repos/{repo}/issues/{pr}/comments?since={env['RUN_STARTED_AT']}", token=token)
    receipt = build_receipt(
        repo=repo, pr=pr,
        head_before=env["HEAD_BEFORE"], head_after=pr_now["head"]["sha"],
        review_comment=pick_review_comment(comments, started),
        run_id=int(env["RUN_ID"]), run_attempt=int(env["RUN_ATTEMPT"]),
        workflow_ref=env["WORKFLOW_REF"],
        trigger_comment_id=int(env["TRIGGER_COMMENT_ID"]),
        requested_by=env["REQUESTED_BY"],
        model=env["MODEL"], model_version=env["MODEL_VERSION"],
        deployment=env["DEPLOYMENT"], max_model_tokens=int(env["MAX_MODEL_TOKENS"]),
        chars=patch_chars(files),
    )
    with open("receipt.json", "w") as fh:
        json.dump(receipt, fh, indent=2, sort_keys=True)
    _request("POST", f"/repos/{repo}/issues/{pr}/comments", {"body": render_comment(receipt)}, token=token)
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0


def cmd_verify(args) -> int:
    token = _token()
    repo, pr_number = args.repo, args.pr
    pr = _request("GET", f"/repos/{repo}/pulls/{pr_number}", token=token)
    default_branch = _request("GET", f"/repos/{repo}", token=token)["default_branch"]
    comments = _paged(f"/repos/{repo}/issues/{pr_number}/comments", token=token)
    receipts = [c for c in comments if MARKER in (c.get("body") or "")
                and (c.get("user") or {}).get("login") == BOT_LOGIN]
    receipt_comment = max(receipts, key=lambda c: c["created_at"]) if receipts else None
    receipt = receipt_from_comment(receipt_comment["body"]) if receipt_comment else None
    run = artifact = review = None
    if receipt and isinstance(receipt.get("run_id"), int):
        try:
            run = _request("GET", f"/repos/{repo}/actions/runs/{receipt['run_id']}", token=token)
        except urllib.error.HTTPError:
            run = None
        if run is not None:
            artifact = _download_artifact_receipt(repo, receipt["run_id"], token)
    if receipt and isinstance(receipt.get("review_comment_id"), int):
        try:
            review = _request("GET", f"/repos/{repo}/issues/comments/{receipt['review_comment_id']}", token=token)
        except urllib.error.HTTPError:
            review = None
    verdict = evaluate(repo=repo, pr=pr, default_branch=default_branch,
                       receipt_comment=receipt_comment, run=run,
                       artifact_receipt=artifact, review_comment=review)
    print(json.dumps(verdict, indent=2))
    return 0 if verdict["verdict"] == "VERIFIED" else 1


def run_smoke_test() -> int:
    """Offline: a good receipt verifies; the same receipt after a push does not."""
    repo, head = "example/repo", "a" * 40
    review = {"id": 11, "created_at": "2026-12-01T10:02:00Z",
              "user": {"login": BOT_LOGIN}, "body": "## " + REVIEW_HEADER}
    rec = build_receipt(repo=repo, pr=7, head_before=head, head_after=head,
                        review_comment=review, run_id=99, run_attempt=1,
                        workflow_ref=f"{repo}/{WORKFLOW_PATH}@refs/heads/main",
                        trigger_comment_id=5, requested_by="owner", model="gpt-5.4",
                        model_version="2026-03-05", deployment="pr-review",
                        max_model_tokens=32000, chars=4000)
    case = dict(
        repo=repo, pr={"number": 7, "head": {"sha": head}}, default_branch="main",
        receipt_comment={"user": {"login": BOT_LOGIN}, "created_at": "2026-12-01T10:02:30Z",
                         "body": render_comment(rec)},
        run={"id": 99, "path": WORKFLOW_PATH, "event": "issue_comment", "head_branch": "main",
             "conclusion": "success", "repository": {"full_name": repo},
             "run_started_at": "2026-12-01T10:00:00Z", "updated_at": "2026-12-01T10:03:00Z"},
        artifact_receipt=dict(rec), review_comment=review)
    good = evaluate(**case)["verdict"] == "VERIFIED"
    case["pr"] = {"number": 7, "head": {"sha": "b" * 40}}
    voided = evaluate(**case)["verdict"] == "NOT_VERIFIED"
    ok = good and voided
    print(f"{TOOL_NAME} {TOOL_VERSION} smoke test: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("write", help="inside the workflow only")
    sub.add_parser("smoke-test", help="offline self-check")
    v = sub.add_parser("verify")
    v.add_argument("--pr", type=int, required=True)
    v.add_argument("--repo", default="humanaios-ui/operations")
    args = ap.parse_args(argv)
    if args.cmd == "smoke-test":
        return run_smoke_test()
    return cmd_write(args) if args.cmd == "write" else cmd_verify(args)


if __name__ == "__main__":
    sys.exit(main())

"""HUMAN-AGENT-AWARENESS-E0: read-only collector for T1, T2 and E inputs.

Reads closed pull requests from GitHub with the `gh` CLI (REST, read-only)
and writes three JSON files that score.py takes as --input:

  t1.json  Night's 'expect:' lines and whether each change held 14 days
  t2.json  each agent PR's smag_p and whether Night merged it without push-back
  e.json   the PR list for the efficiency windows (add cost_rows by hand)

It writes nothing to GitHub. It costs about 3 API calls per PR, plus one per
100 PRs listed, so check the API budget before a large pull (`gh api rate_limit`).
Nothing here runs on its own; an agent runs it by hand after the pack merges.

authority_effect: NONE.

Usage (from the repository root):
  python3 experiments/human_agent_awareness_e0/collect.py \
      --repo humanaios-ui/operations --since 2026-11-02 --window-start 2026-11-30T00:00:00Z \
      --out-dir /tmp/haa
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

NIGHT_LOGIN = "humanaios-ui"
HOLD_DAYS = 14
BASELINE_DAYS = 28  # same as score.WINDOW_DAYS
MAX_PRS = 400
AGENT_WORDS = ("claude", "grok", "chatgpt", "gpt", "codex", "copilot", "gemini", "cursor", "devin")
BUILDER_RE = re.compile(r"\*\*Builder:\*\*\s*(?P<who>[^·\n]+)", re.I)
FOLLOWUP_WORDS = re.compile(r"\b(revert(?:s|ed)?|fix(?:es|ed)?|hotfix|follow-?up)\b", re.I)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import HTML_COMMENT_RE, parse_expect, parse_smag_p, parse_time  # noqa: E402


def builder_is_agent(body: object) -> bool:
    """True only when the PR body names an AI agent as Builder. Unknown is False."""
    if not isinstance(body, str):
        return False
    m = BUILDER_RE.search(HTML_COMMENT_RE.sub("", body))
    if not m:
        return False
    who = m.group("who").lower()
    return any(re.search(rf"\b{w}\b", who) for w in AGENT_WORDS)


def names_pr(text: object, number: int, repo: str = "") -> bool:
    """'#N', or 'owner/repo#N' for this repo only; not '#N0', 'abc#N' or another repo's #N."""
    if not isinstance(text, str):
        return False
    for m in re.finditer(rf"(?:^|[^\w#/])(?P<ref>[\w.-]+/[\w.-]+)?#{number}\b", text):
        if m.group("ref") is None or m.group("ref").lower() == repo.lower():
            return True
    return False


def names_as_followup(other: dict, number: int, repo: str = "") -> bool:
    """True when the title, or one line of the body, names #N together with a
    fix or revert word. HTML comments (template guidance) are removed first."""
    lines = [other.get("title") or ""] + HTML_COMMENT_RE.sub("", other.get("body") or "").splitlines()
    return any(names_pr(line, number, repo) and FOLLOWUP_WORDS.search(line) for line in lines)


def held(pr: dict, later: list[dict], now: datetime, repo: str = "") -> bool | None:
    """False if a merged PR within 14 days names this one with a fix or revert word.
    None until the 14 days have passed, either way, so early reads are not
    biased toward failures."""
    merged_at = parse_time(pr.get("merged_at"))
    if merged_at is None:
        return None
    end = merged_at + timedelta(days=HOLD_DAYS)
    if now < end:
        return None
    for other in later:
        t = parse_time(other.get("merged_at"))
        if t is None or other["number"] == pr["number"] or not (merged_at < t <= end):
            continue
        if names_as_followup(other, pr["number"], repo):
            return False
        if pr.get("title") and (other.get("title") or "") == f'Revert "{pr["title"]}"':
            return False
    return True


def outcome_ok(pr: dict, reviews: list[dict]) -> int:
    # A dismissed push-back still counts: GitHub shows it as DISMISSED, and
    # agents share Night's login, so a dismissal is no proof Night withdrew it.
    pushed_back = any(r.get("state") in ("CHANGES_REQUESTED", "DISMISSED")
                      and (r.get("user") or {}).get("login") == NIGHT_LOGIN for r in reviews)
    return int(bool(pr.get("merged_at")) and not pushed_back)


def first_expect(comments: list[dict], merged_at: str | None) -> dict | None:
    m = parse_time(merged_at)
    for c in sorted(comments, key=lambda c: c.get("created_at") or ""):
        if (c.get("user") or {}).get("login") != NIGHT_LOGIN:
            continue
        parsed = parse_expect(c.get("body"))
        t = parse_time(c.get("created_at"))
        edited = parse_time(c.get("updated_at"))
        if edited and m and edited > m:
            continue  # changed after the merge: the guess is no longer fixed before the outcome
        if parsed and t and m and t < m:
            return {"expect_line": parsed[0], "sure": parsed[1], "expect_at": c["created_at"],
                    "expect_url": c.get("html_url")}
    return None


def findings(pr: dict, review_comments: list[dict]) -> int:
    author = (pr.get("user") or {}).get("login")
    return sum(1 for c in review_comments if (c.get("user") or {}).get("login") != author)


def build(prs: list[dict], extra: dict, window_start: str, now: datetime,
          truncated: bool = False, repo: str = "", since: str | None = None) -> tuple[dict, dict, dict]:
    t1, t2, e = [], [], []
    merged = [p for p in prs if p.get("merged_at")]
    for pr in prs:
        n = pr["number"]
        info = extra.get(n, {})
        h = held(pr, merged, now, repo) if pr.get("merged_at") else None
        ok = outcome_ok(pr, info.get("reviews", []))
        agent = builder_is_agent(pr.get("body"))
        exp = first_expect(info.get("comments", []), pr.get("merged_at"))
        if exp:
            t1.append({"pr": n, **exp, "merged_at": pr.get("merged_at"), "held": h})
        t2.append({"pr": n, "builder_is_agent": agent, "smag_p": parse_smag_p(pr.get("body")),
                   "outcome_ok": ok, "created_at": pr.get("created_at"), "closed_at": pr.get("closed_at")})
        e.append({"pr": n, "builder_is_agent": agent, "merged": bool(pr.get("merged_at")),
                  "created_at": pr.get("created_at"),
                  "merged_at": pr.get("merged_at"), "closed_at": pr.get("closed_at"), "held": h,
                  "outcome_ok": ok, "findings": findings(pr, info.get("review_comments", []))})
    meta = {"window_start": window_start, "collected_at": now.isoformat(), "truncated": truncated, "since": since}
    return ({**meta, "items": t1}, {**meta, "items": t2}, {**meta, "prs": e, "cost_rows": []})


def gh_json(path: str) -> list | dict:
    out = subprocess.run(["gh", "api", "-H", "Accept: application/vnd.github+json", path],
                         check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def gh_pages(path: str) -> list:
    out, page = [], 1
    while True:
        batch = gh_json(f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}")
        out.extend(batch)
        if len(batch) < 100:
            return out
        page += 1


def fetch(repo: str, since: datetime) -> tuple[list[dict], dict, bool]:
    prs, page = [], 1
    while True:
        batch = gh_json(f"repos/{repo}/pulls?state=closed&sort=updated&direction=desc&per_page=100&page={page}")
        if not batch:
            break
        for p in batch:
            if parse_time(p.get("closed_at")) and parse_time(p["closed_at"]) >= since:
                prs.append(p)
        last = parse_time(batch[-1].get("updated_at"))
        if last is None or last < since or len(prs) > MAX_PRS:
            break  # one past the cap is enough to know the pull was cut short
        page += 1
    truncated = len(prs) > MAX_PRS  # only when qualifying PRs really were left out
    prs = prs[:MAX_PRS]
    extra = {}
    for p in prs:
        n = p["number"]
        extra[n] = {"reviews": gh_pages(f"repos/{repo}/pulls/{n}/reviews"),
                    "review_comments": gh_pages(f"repos/{repo}/pulls/{n}/comments"),
                    "comments": gh_pages(f"repos/{repo}/issues/{n}/comments")}
    return prs, extra, truncated


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--since", required=True, help="first closed date to read (baseline start)")
    ap.add_argument("--window-start", required=True, help="the pack's merge time on main")
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args(argv)
    since = parse_time(args.since)
    start = parse_time(args.window_start)
    if since is None or start is None:
        ap.error("bad date")
    if since > start - timedelta(days=BASELINE_DAYS):
        ap.error(f"--since must be on or before {BASELINE_DAYS} days before --window-start, so the baseline is complete")
    prs, extra, truncated = fetch(args.repo, since)
    if truncated:
        print(f"warning: stopped at {MAX_PRS} PRs; the oldest are missing. Use a later --since.", file=sys.stderr)
    t1, t2, e = build(prs, extra, args.window_start, datetime.now(timezone.utc), truncated, args.repo, since.isoformat())
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, doc in (("t1.json", t1), ("t2.json", t2), ("e.json", e)):
        (out / name).write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"prs": len(prs), "t1_items": len(t1["items"]), "truncated": truncated, "out_dir": str(out)}))
    return 3 if truncated else 0


if __name__ == "__main__":
    sys.exit(main())

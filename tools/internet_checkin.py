#!/usr/bin/env python3
"""Generate the HumanAIOS internet check-in draft.

Stdlib only. Verifies every claim against its source file, enforces publication
guardrails, and optionally adds a live GitHub pulse. Exits non-zero (writing
nothing) if a guardrail fails.
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

REPOS = ["operations", "lasting-light-ai", "acat-x", "research", "humanaios"]
ORG = "humanaios-ui"

FORBIDDEN = [
    (r"hawkins", "internal-only Hawkins Map reference"),
    (r"\b\d{2}-\d{7}\b", "EIN-shaped number"),
    (r"\(\d{3}\)\s*\d{3}[- ]?\d{4}", "phone number"),
    (r"[\w.+-]+@[\w-]+\.[\w.]+", "email address"),
    (r"supabase\.co", "Supabase identifier"),
    (r"\b(certified|proven)\b", "overclaim"),
    (r"(sk|ghp|github_pat)_[A-Za-z0-9_]{10,}", "credential-shaped token"),
]


def verify_claims(facts, root):
    ok, dropped = [], []
    for c in facts["claims"]:
        src = root / c["source"]
        if src.is_file() and c["must_contain"].lower() in src.read_text(errors="ignore").lower():
            ok.append(c)
        else:
            dropped.append(c["id"])
    return ok, dropped


def gh_get(path, token):
    req = urllib.request.Request(
        f"https://api.github.com/{path}",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def live_pulse(token):
    rows, red = [], []
    for repo in REPOS:
        try:
            info = gh_get(f"repos/{ORG}/{repo}", token)
            runs = gh_get(f"repos/{ORG}/{repo}/actions/runs?per_page=10&status=completed", token)["workflow_runs"]
            fails = sum(1 for r in runs if r["conclusion"] == "failure")
            rows.append(f"| {repo} | {info['pushed_at'][:10]} | {info['open_issues_count']} | {fails}/{len(runs)} |")
            if runs and fails * 2 > len(runs):
                red.append(repo)
        except Exception as e:  # report honestly instead of hiding the gap
            rows.append(f"| {repo} | unavailable ({type(e).__name__}) | - | - |")
            red.append(repo)
    return rows, red


def head_sha(root):
    try:
        return subprocess.check_output(["git", "-C", str(root), "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


def render(facts, claims, dropped, pulse, root):
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    if pulse is None:
        status = "UNKNOWN - live pulse not collected"
    elif pulse[1]:
        status = "ATTENTION - elevated CI failures or unreachable: " + ", ".join(pulse[1])
    else:
        status = "GREEN - recent CI runs healthy across tracked repositories"
    if dropped:
        status += f" | claims withheld pending source review: {', '.join(dropped)}"

    out = [
        "# HumanAIOS check-in",
        "",
        f"**Status:** {status}",
        "",
        facts["identity"],
        "",
        f"**{facts['trl_statement']}**",
        "",
        "## Where we sit",
        *[f"- {i}" for i in facts["industries"]],
        "",
        "## Constructive utility we can offer (evidence-backed)",
        *[f"- **{c['id']}** - {c['text']} _(source: {c['source']})_" for c in claims],
        "",
        "## How to engage",
        *[f"- {o}" for o in facts["offers"]],
        "",
        *[f"- {u}" for u in facts["contact_pointers"]],
    ]
    if pulse is not None:
        out += ["", "## Live pulse", "", "| Repo | Last push | Open issues | Recent CI failures |", "|---|---|---|---|", *pulse[0]]
    out += ["", "---", f"Source commit `{head_sha(root)}` | generated {now} | DRAFT - pending human ratification"]
    return "\n".join(out) + "\n"


def check_guardrails(text):
    body = text.replace("Not a regulatory-grade assessment system", "")
    problems = []
    for pat, why in FORBIDDEN:
        if re.search(pat, body, re.I):
            problems.append(why)
    if re.search(r"regulatory-grade", body, re.I):
        problems.append("regulatory-grade claim outside disclaimer")
    if "TRL 2-3" not in text:
        problems.append("missing TRL statement")
    if re.search(r"Learning Index[^.]*\d\.\d+", text) and "under clean, unanchored conditions (v5.3+)" not in text:
        problems.append("Learning Index without required qualifier")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--facts", default="checkin/facts.json")
    ap.add_argument("--out", default="checkin/LATEST.md")
    ap.add_argument("--live", action="store_true")
    a = ap.parse_args()
    root = Path(a.repo_root)
    facts = json.loads((root / a.facts).read_text())
    claims, dropped = verify_claims(facts, root)
    pulse = None
    if a.live:
        token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if not token:
            sys.exit("--live requires GH_TOKEN")
        pulse = live_pulse(token)
    text = render(facts, claims, dropped, pulse, root)
    problems = check_guardrails(text)
    if problems:
        sys.exit("guardrail failure, nothing written: " + "; ".join(sorted(set(problems))))
    (root / a.out).write_text(text)
    print(f"wrote {a.out} ({len(claims)} claims verified, {len(dropped)} withheld)")


if __name__ == "__main__":
    main()

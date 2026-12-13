#!/usr/bin/env python3
"""intent_os_reconcile — after a decided candidate merges, record the ratification the merge was.
Builder v1.7 compliant · governance_tool
HumanAIOS · S-091826-01 (under Z2's ruling of 2026-09-18: the merge is the ratification —
z1-inbox/2026-09-18/Z2_RULING_MERGE_IS_RATIFICATION.md)

A tap on the Intent-OS board lands a choice in the ruling's own candidate block, on a branch, in a
pull request that changes that one file (tools/decision_relay.py 0.5.0, `status: DECIDED`). The
relay signs nothing. Z2 reviews and merges the pull request, and that merge IS the Z2 act: whoever
merged it, and the day they did, are the signature's `by` and `at`. What the merge cannot do is write
the three derived files a ratification needs — the day's ruling file, the index entry, the rendered
index — because two branches that both wrote them could not both merge. This tool writes them, on
main, after the fact, from what the tree and GitHub already say:

  for every candidate that is `awaiting_z2` in z1-inbox/INDEX.yaml whose file carries a Ruling
  section with a relay block (status DECIDED, or PENDING from relay 0.4.x):
    1. the block hashes to its `block_hash` and the rest of the file to its `body_hash` — else UNVERIFIED
    2. the last commit that touched the file (git log -1 -- path) belongs to a merged pull request
       into main (GET /repos/{repo}/commits/{sha}/pulls) — else NO-PR (a direct push is d7's
       question, not a ratification)
    3. the person who merged it maps to a declared ratifier (RECONCILE_RATIFIERS, default
       `humanaios-ui=Night`) — else NOT-RATIFIER
    4. sha256(candidate | by=<ratifier> | at=<merge date> | decision=ACCEPT) over the merged bytes —
       the construction `.z1-control/ratify.py --verify` recomputes — is appended to
       z1-inbox/<merge date>/Z2_RULINGS_<merge date>.md (created, and indexed under records:, if
       absent), the candidate is marked `ratified` in INDEX.yaml with that hash, and Z1_INBOX_INDEX.md
       is regenerated with .z1-control/render.py's renderer. The candidate file is NOT touched: the
       bytes Z2 merged are the bytes that are signed.

1.1.0 — EVERY CANDIDATE, NOT ONLY BOARD RULINGS (Z2, 2026-11-25)
-----------------------------------------------------------------
Z2 on 2026-11-25: "the whole point of the merge is to ratify ... I want it changed now"
(z1-inbox/2026-11-25/Z2_RULING_MERGE_RATIFIES_ALL_CANDIDATES.md). Until 1.1.0 this tool signed only
candidates carrying a board relay block, so a Z1 candidate filed by its own pull request stayed
`awaiting_z2` after Z2 merged it. From 1.1.0 an `awaiting_z2` candidate with no relay block is also
signed when:
    a. the last commit that touched its file belongs to a pull request merged into main on or after
       RECONCILE_MERGE_FROM (default 2026-09-18, the day Z2 ruled the merge is the ratification), and
    b. the merger maps to a declared ratifier (same check as above; a bot, CI or agent login does not).
Z2 on 2026-11-25 asked for candidates filed before that day to be covered too ("Cover those before
Nov 25 too"), so the floor is the 2026-09-18 ruling, not the day of the extension.
Same signature (`at` = the merge date), same ruling file, same index write, candidate file untouched.
An open board question (a Ruling section still `status: OPEN`) is not a plain candidate: the
merge that filed it chose none of its options, so it waits for its tap. A plain candidate that
cannot be signed (merged before the floor, merged by a non-ratifier, never merged through a pull
request), and every open board question, is LEFT-OPEN: listed for a person to read, never written, and not a
refusal, so it does not turn the job red on every run.

1.2.0 — A MERGE DOES NOT RATIFY A CANDIDATE WITH OPEN CHECKLIST ITEMS (Z2 asked for it, 2026-11-28)
--------------------------------------------------------------------------------------------------
Night, 2026-11-28, after the merge of PR #1387 signed Q-DOCREVIEW-01 while its nine `- [ ]` items under
`## Z2 Review Checklist` were still unticked, and the regenerated index stopped listing them: "Mitigate
this ... to reduce the likelihood of me merging a PR prematurely". From 1.2.0 a plain candidate (no relay
block) with at least one unticked checklist item is LEFT-OPEN, never signed, and the reason names every
unticked item. It stays `awaiting_z2`, so the index keeps listing its questions. To settle one: tick the
box in the candidate (the answer is Z2's, recorded in the candidate's own pull request), or move the
question out of the checklist into its own candidate. A board ruling decided by a tap is unaffected: the
tap answers the one question its Ruling section asks. Records already signed are never rewritten
(append-only); z1-inbox/2026-11-28/Q-REOPEN-MERGE-RATIFIED-ITEMS-01.md puts the ones affected back in front of Z2.

`--guard --base <sha>` is the pull-request half, run by .github/workflows/z2_ratification_gate.yml before
anything merges: ERROR (exit 1) when a pull request turns a plain candidate `ratified` in INDEX.yaml while
items are unticked; WARNING (exit 0, with an annotation naming each item) when it files or edits an
`awaiting_z2` candidate that has them, so the person about to merge is told the merge will not ratify it.

Idempotent: a second run finds nothing awaiting. A ruling file that already records the candidate
under a different hash is a refusal, never an overwrite. The index shapes are imported from
tools/decision_relay.py so the job writes on main exactly what the relay would have written on a
branch. Reviews are recorded, not required, here: with one member the author merges their own pull
request (d7's bypass, written into the ruling section as such); with more than one, the repository's
required review is the rule and this tool records who approved.

Exit codes: 0 = nothing to reconcile, or everything reconcilable was written · 1 = --check found
candidates to reconcile (nothing written) · 2 = at least one UNVERIFIED / NO-PR / NOT-RATIFIER
(the others are still written under --apply).

Usage:
  python3 tools/intent_os_reconcile_v1_0.py --check            # the plan; exit 1 if something is waiting
  python3 tools/intent_os_reconcile_v1_0.py --apply            # write ruling file, INDEX, rendered index
  python3 tools/intent_os_reconcile_v1_0.py --json ...
  python3 tools/intent_os_reconcile_v1_0.py --guard --base <sha>   # pull-request check; exit 1 on a ratify with open items
  python3 tools/intent_os_reconcile_v1_0.py --self-test

Env: GITHUB_TOKEN (to read the merged pull request; without it every decided candidate is NO-PR)
     GITHUB_REPO=humanaios-ui/operations · RECONCILE_RATIFIERS="humanaios-ui=Night[,login=Name…]"
Deps: PyYAML, git on PATH; tools/decision_relay.py and .z1-control/ beside it. Network only for the
pull-request lookup.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

TOOL_NAME = "intent_os_reconcile"
TOOL_VERSION = "1.2.0"
TOOL_CATEGORY = "governance_tool"
TOOL_SESSION = "S-091826-01"
TOOL_ZONE = 1  # 1=execute, 2=ratify, 3=night — records a Z2 act already made (the merge); makes none

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RELAY = os.path.join("tools", "decision_relay.py")
REPO = os.environ.get("GITHUB_REPO", "humanaios-ui/operations")
ACCEPTED_BLOCK_STATUS = ("DECIDED", "PENDING")
MERGE_BLOCK_STATUS = "MERGE"  # 1.1.0: no relay block; the candidate's own pull request was the ruling


def merge_from() -> str:
    """First merge date that ratifies a plain candidate: the 2026-09-18 merge-is-ratification ruling (Z2, 2026-11-25)."""
    v = os.environ.get("RECONCILE_MERGE_FROM", "2026-09-18").strip()
    return v if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) else "2026-09-18"  # PENDING: relay 0.4.x, before the merge was the ratification


def load_relay(root: str):
    """The relay's pure text operations (Ruling section, signature, index splices, renderer)."""
    spec = importlib.util.spec_from_file_location("decision_relay", os.path.join(root, RELAY))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.ROOT = root
    return mod


def load_render(root: str):
    """The index renderer; its `open_questions` is the one definition of an unticked Z2 Review Checklist item."""
    spec = importlib.util.spec_from_file_location("z1_render", os.path.join(root, ".z1-control", "render.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def open_checklist_items(root: str, rel: str, render=None) -> list:
    """Unticked `- [ ]` items under the candidate's '## Z2 Review Checklist', in file order ([] if none or unreadable)."""
    render = render or load_render(root)
    return render.open_questions(rel, lambda r: open(os.path.join(root, r), encoding="utf-8").read())


def _short(item: str, n: int = 140) -> str:
    item = " ".join(str(item).split())
    return item if len(item) <= n else item[: n - 1] + "…"


def ratifier_map() -> dict:
    """GitHub login → declared ratifier name. Never taken from a candidate or a request."""
    raw = os.environ.get("RECONCILE_RATIFIERS", "humanaios-ui=Night")
    out = {}
    for part in raw.split(","):
        login, _, name = part.strip().partition("=")
        if login and name:
            out[login.strip().lower()] = name.strip()
    return out


_GH_CACHE: dict = {}


def gh_get(path: str, token: str):
    """GET with a per-run cache: many candidates share a commit or a pull request (1.1.0 reads every
    awaiting candidate, so repeated lookups would spend the repository's API budget for nothing)."""
    if path in _GH_CACHE:
        return _GH_CACHE[path]
    _GH_CACHE[path] = _gh_get(path, token)
    return _GH_CACHE[path]


def _gh_get(path: str, token: str):
    req = urllib.request.Request(f"https://api.github.com{path}", headers={
        "Authorization": f"token {token}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode())


def last_commit(root: str, rel: str) -> str | None:
    r = subprocess.run(["git", "log", "-1", "--format=%H", "--", rel], cwd=root, capture_output=True, text=True)
    sha = r.stdout.strip()
    return sha if r.returncode == 0 and re.fullmatch(r"[0-9a-f]{40}", sha) else None


def github_lookup(root: str, rel: str) -> dict:
    """The merged pull request behind the file's last commit on this checkout, or {"error": …}.
    Returns number, html_url, merged_by, merged_at (ISO), author, approvers."""
    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        return {"error": "GITHUB_TOKEN not set — the merged pull request cannot be read"}
    sha = last_commit(root, rel)
    if not sha:
        return {"error": "no commit touches this file on the checkout (git log -1)"}
    try:
        prs = gh_get(f"/repos/{REPO}/commits/{sha}/pulls", token)
        merged = [p for p in prs if p.get("merged_at") and (p.get("base") or {}).get("ref") == "main"]
        if not merged:
            return {"error": f"commit {sha[:12]} belongs to no pull request merged into main", "sha": sha}
        pr = gh_get(f"/repos/{REPO}/pulls/{merged[0]['number']}", token)  # the list omits merged_by
        approvers = []
        try:
            for rv in gh_get(f"/repos/{REPO}/pulls/{pr['number']}/reviews", token):
                if rv.get("state") == "APPROVED" and (rv.get("user") or {}).get("login"):
                    approvers.append(rv["user"]["login"])
        except (urllib.error.URLError, KeyError, ValueError):
            pass  # reviews are recorded when readable, never required here
        return {"number": pr["number"], "html_url": pr.get("html_url", ""), "sha": sha,
                "merged_by": ((pr.get("merged_by") or {}).get("login") or ""), "merged_at": pr.get("merged_at") or "",
                "author": ((pr.get("user") or {}).get("login") or ""), "approvers": sorted(set(approvers))}
    except urllib.error.HTTPError as e:
        return {"error": f"GitHub answered HTTP {e.code} reading the pull request for {sha[:12]}", "sha": sha}
    except (urllib.error.URLError, KeyError, ValueError) as e:
        return {"error": f"could not read the pull request for {sha[:12]}: {e}", "sha": sha}


def plan(root: str, lookup=github_lookup) -> dict:
    """Every awaiting candidate that carries a relay block, classified. Reads only."""
    relay = load_relay(root)
    sys.path.insert(0, os.path.join(root, ".z1-control"))
    import yaml  # noqa: E402
    import validate as v  # noqa: E402
    idx_text = open(os.path.join(root, relay.INDEX), encoding="utf-8").read()
    index = yaml.load(idx_text, Loader=v.StrictLoader)
    ratifiers = set(str(r) for r in (index.get("ratifiers") or []))
    logins = ratifier_map()
    since = merge_from()
    render = load_render(root)
    rows = []
    left_open = []
    for c in index.get("candidates") or []:
        if c.get("status") != "awaiting_z2":
            continue
        qid, rel = str(c.get("q_id")), str(c.get("path"))
        full = os.path.join(root, rel)
        if not os.path.isfile(full):
            continue
        text = open(full, encoding="utf-8").read()
        f = relay.ruling_fields(text)
        merge_path = not f or not f.get("block") or f.get("status") not in ACCEPTED_BLOCK_STATUS
        if merge_path and f and f.get("status"):
            # an open board question (Ruling section, status OPEN): a merge cannot pick one of its options
            left_open.append({"q_id": qid, "path": rel, "outcome": "LEFT-OPEN",
                              "why": f"open board question (Ruling status {f.get('status')}); a merge does not choose an option, a tap does"})
            continue
        if merge_path:
            # 1.2.0: a merge files the candidate; it does not answer a checklist that is still unticked
            items = open_checklist_items(root, rel, render)
            if items:
                left_open.append({"q_id": qid, "path": rel, "outcome": "LEFT-OPEN", "open_items": items,
                                  "why": f"{len(items)} unticked item(s) in its '## Z2 Review Checklist' — the merge filed the candidate, it did not decide these; tick them in the candidate or move them to their own candidate"})
                continue
            # 1.1.0: a candidate with no relay block; its own pull request's merge is the ruling
            row = {"q_id": qid, "path": rel, "block_status": MERGE_BLOCK_STATUS, "choice": "ACCEPT", "block_hash": None,
                   "question": str(c.get("title") or ""), "id": ""}
        else:
            row = {"q_id": qid, "path": rel, "block_status": f["status"], "choice": f.get("choice"), "block_hash": f.get("block_hash")}
            m = re.search(r"^  question: (.*)$", f["block"], re.M)
            row["question"] = m.group(1) if m else ""
            m = re.search(r"^RULING (\S+)", f["block"])
            row["id"] = m.group(1) if m else ""
            m = re.search(r"^  choice: (.*)$", f["block"], re.M)
            if relay.sha(f["block"].encode()) != f.get("block_hash") or relay.body_hash(text) != f.get("body_hash") \
                    or not m or m.group(1) != f.get("choice"):
                row.update(outcome="UNVERIFIED", why="the Ruling section does not hash to what the relay landed — edited after the tap")
                rows.append(row)
                continue
        pr = lookup(root, rel)
        if merge_path:
            why = None
            if pr.get("error"):
                why = pr["error"]
            elif str(pr.get("merged_at", ""))[:10] < since:
                why = f"pull request #{pr.get('number')} merged {str(pr.get('merged_at', ''))[:10]}, before the {since} floor"
            elif not logins.get(str(pr.get("merged_by", "")).lower()) or logins.get(str(pr.get("merged_by", "")).lower()) not in ratifiers:
                why = f"pull request #{pr.get('number')} merged by '{pr.get('merged_by')}', who is not a declared ratifier"
            if why:
                left_open.append({"q_id": qid, "path": rel, "outcome": "LEFT-OPEN", "why": why})
                continue
        if pr.get("error"):
            row.update(outcome="NO-PR", why=pr["error"])
            rows.append(row)
            continue
        by = logins.get(str(pr.get("merged_by", "")).lower())
        if not by or by not in ratifiers:
            row.update(outcome="NOT-RATIFIER", why=f"merged by '{pr.get('merged_by')}', who is not mapped to a declared ratifier {sorted(ratifiers)}", pr=pr)
            rows.append(row)
            continue
        at = str(pr.get("merged_at", ""))[:10]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", at):
            row.update(outcome="NO-PR", why=f"pull request #{pr.get('number')} carries no merge date", pr=pr)
            rows.append(row)
            continue
        digest = relay.signature(open(full, "rb").read(), by, at)
        row.update(outcome="RECONCILE", by=by, at=at, signature=digest, ruling=f"z1-inbox/{at}/Z2_RULINGS_{at}.md", pr=pr,
                   override=(not pr.get("approvers")) or (pr.get("approvers") == [pr.get("author")]))
        rows.append(row)
    todo = [r for r in rows if r["outcome"] == "RECONCILE"]
    refused = [r for r in rows if r["outcome"] != "RECONCILE"]
    return {"tool": TOOL_NAME, "version": TOOL_VERSION, "rows": rows, "left_open": left_open, "merge_from": since,
            "outcome": "REFUSED" if refused else ("RECONCILE" if todo else "NOTHING"),
            "counts": {"reconcile": len(todo), "refused": len(refused)}}


def ruling_section(relay, row: dict) -> str:
    pr = row["pr"]
    who = (f"single-member override — the author reviewed and merged their own pull request (d7's bypass, recorded as such)"
           if row["override"] else f"approved by {', '.join(pr['approvers'])}, merged by {pr['merged_by']}")
    merged = row.get("block_status") == MERGE_BLOCK_STATUS
    decision = ("ACCEPT (ratified) · candidate filed and merged by its own pull request"
                if merged else f"ACCEPT (ratified) · board ruling {row['id']}: `{row['choice']}`")
    landed = (f"no board relay block; the merge of its own pull request is the ruling (Z2, 2026-11-25, "
              f"z1-inbox/2026-11-25/Z2_RULING_MERGE_RATIFIES_ALL_CANDIDATES.md)"
              if merged else f"tools/decision_relay.py (`{row['block_status']}` block, hash `{str(row['block_hash'])[:16]}…`)")
    return (f"\n## {row['q_id']} — ACCEPT\n\nHash: `{row['signature']}`\n\n"
            f"- **Decision:** {decision}\n"
            f"- **By:** {row['by']}\n- **At:** {row['at']}\n- **Candidate:** `{row['path']}`\n"
            f"- **Ratified by merge:** pull request #{pr['number']} ({pr['html_url']}) merged by {pr['merged_by']} at {pr['merged_at']}; {who}\n"
            f"- **Landed by:** {landed}; recorded by {TOOL_NAME} v{TOOL_VERSION} on main at commit {pr.get('sha', '')[:12]}\n"
            f"- **Signature:** `sha256(candidate | by={row['by']} | at={row['at']} | decision=ACCEPT)`, computed over the candidate's bytes as merged — the merge is the ratification (Z2, 2026-09-18).\n")


def apply(root: str, p: dict) -> list:
    """Write the three derived files for every RECONCILE row. Returns the paths written."""
    relay = load_relay(root)
    written = []
    idx = open(os.path.join(root, relay.INDEX), encoding="utf-8").read()
    for row in sorted((r for r in p["rows"] if r["outcome"] == "RECONCILE"), key=lambda r: (r["at"], r["q_id"])):
        rel = row["ruling"]
        full = os.path.join(root, rel)
        ruling = open(full, encoding="utf-8").read() if os.path.exists(full) else (
            f"# Z2 Rulings — {row['at']}\n\nSignatures issued by the Z2 serial gate. Each hash is\n"
            f"`sha256(candidate | by=<ratifier> | at=<date> | decision=<D>)` over the\n"
            f"candidate block's bytes at the moment of decision, so editing a ratified\ncandidate afterwards breaks `ratify.py --verify`.\n")
        if f"## {row['q_id']} — ACCEPT" in ruling:
            if f"`{row['signature']}`" not in ruling:
                row.update(outcome="REFUSED", why=f"{rel} already records {row['q_id']} under a different hash; nothing written for it")
                continue
        else:
            ruling += ruling_section(relay, row)
        if f'path: "{rel}"' not in idx and f"path: {rel}\n" not in idx:
            idx = relay.index_add_record(idx, rel, f"Z2 rulings {row['at']} — signatures issued by .z1-control/ratify.py and tools/{TOOL_NAME}_v1_0.py",
                                         "Z2 output. Cited as z2_ruling by the candidates it signs; the reconcile job records each merge of a decided candidate here.")
        idx = relay.index_mark_ratified(idx, row["q_id"], row["by"], row["at"], rel, row["signature"])
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, "w", encoding="utf-8").write(ruling)
        written.append(rel)
    if written:
        open(os.path.join(root, relay.INDEX), "w", encoding="utf-8").write(idx)
        written.append(relay.INDEX)
        rendered = relay.rendered_index(idx, lambda rel: open(os.path.join(root, rel), encoding="utf-8").read() if os.path.exists(os.path.join(root, rel)) else "")
        open(os.path.join(root, relay.RENDERED), "w", encoding="utf-8").write(rendered)
        written.append(relay.RENDERED)
    p["written"] = sorted(set(written))
    p["counts"]["refused"] = len([r for r in p["rows"] if r["outcome"] != "RECONCILE"])
    return p["written"]


def table(p: dict) -> str:
    lines = [f"{TOOL_NAME} v{TOOL_VERSION} — {p['outcome']}"]
    for r in p["rows"]:
        tail = (f"→ {r['by']} at {r['at']} · #{r['pr']['number']} · {r['signature'][:16]}…" + (" · single-member override" if r.get("override") else "")
                if r["outcome"] == "RECONCILE" else f"— {r.get('why', '')}")
        lines.append(f"  {r['outcome']:<13} {r['q_id']:<26} {str(r.get('id') or ''):<5} {str(r.get('choice') or ''):<24} {tail}")
    for r in p.get("left_open") or []:
        lines.append(f"  {'LEFT-OPEN':<13} {r['q_id']:<26} — {r['why']}")
        for it in r.get("open_items") or []:
            lines.append(f"  {'':<13} {'':<26}   - [ ] {_short(it)}")
    if p.get("written"):
        lines.append("  written: " + ", ".join(p["written"]))
    return "\n".join(lines)


# ---------------------------------------------------------------- pull-request guard (1.2.0)
def _git_show(root: str, ref: str, rel: str) -> str | None:
    r = subprocess.run(["git", "show", f"{ref}:{rel}"], cwd=root, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def pr_guard(root: str, base: str) -> dict:
    """What this pull request does to candidates whose Z2 Review Checklist still has unticked items. Reads only.

    errors:   a plain candidate (no relay block) that is `ratified` in INDEX.yaml here and was not on `base`,
              with unticked items. Nothing but Z2's own decision may do that: tick the boxes or move the questions.
    warnings: an `awaiting_z2` candidate this pull request adds or edits that carries unticked items. Not a defect:
              the merge files it. Said out loud because since 2026-11-25 a merge reads as ratification, and from
              1.2.0 it is not one while items are open.
    """
    relay = load_relay(root)
    render = load_render(root)
    sys.path.insert(0, os.path.join(root, ".z1-control"))
    import yaml  # noqa: E402
    import validate as v  # noqa: E402
    head_idx = yaml.load(open(os.path.join(root, relay.INDEX), encoding="utf-8").read(), Loader=v.StrictLoader) or {}
    base_text = _git_show(root, base, relay.INDEX)
    base_idx = (yaml.load(base_text, Loader=v.StrictLoader) if base_text else None) or {}
    base_status = {str(c.get("q_id")): c.get("status") for c in base_idx.get("candidates") or []}
    d = subprocess.run(["git", "diff", "--name-only", base, "HEAD"], cwd=root, capture_output=True, text=True)
    changed = set(d.stdout.split()) if d.returncode == 0 else set()
    errors, warnings = [], []
    for c in head_idx.get("candidates") or []:
        qid, rel, status = str(c.get("q_id")), str(c.get("path")), c.get("status")
        full = os.path.join(root, rel)
        if not os.path.isfile(full):
            continue
        f = relay.ruling_fields(open(full, encoding="utf-8").read())
        if f and f.get("status"):
            continue  # a board question: the tap is the answer to its one checklist line
        items = open_checklist_items(root, rel, render)
        if not items:
            continue
        if status == "ratified" and base_status.get(qid) != "ratified":
            errors.append({"q_id": qid, "path": rel, "open_items": items})
        elif status == "awaiting_z2" and (rel in changed or base_status.get(qid) != "awaiting_z2"):
            warnings.append({"q_id": qid, "path": rel, "open_items": items})
    return {"tool": TOOL_NAME, "version": TOOL_VERSION, "base": base, "errors": errors, "warnings": warnings}


def guard_report(g: dict) -> str:
    out = []
    for e in g["errors"]:
        out.append(f"::error file={e['path']}::{e['q_id']} would be RATIFIED by this pull request with {len(e['open_items'])} unticked Z2 Review Checklist item(s). Tick each one (Z2's decision, in the candidate) or move it to its own candidate:")
        out += [f"::error file={e['path']}::  - [ ] {_short(i, 200)}" for i in e["open_items"]]
    for w in g["warnings"]:
        out.append(f"::warning file={w['path']}::{w['q_id']} has {len(w['open_items'])} unticked Z2 Review Checklist item(s). Merging files it; it does NOT ratify it (reconcile {TOOL_VERSION} leaves it open) and the index keeps listing these:")
        out += [f"::warning file={w['path']}::  - [ ] {_short(i, 200)}" for i in w["open_items"]]
    if not out:
        out.append("open-checklist guard: no candidate here is ratified, filed or edited with unticked Z2 Review Checklist items")
    return "\n".join(out)


def guard_summary(g: dict) -> str:
    """Markdown for $GITHUB_STEP_SUMMARY."""
    lines = ["## Open-checklist guard", ""]
    if not g["errors"] and not g["warnings"]:
        return "\n".join(lines + ["Nothing here is ratified, filed or edited with unticked Z2 Review Checklist items."])
    for title, rows in (("❌ Would be ratified with open items — blocked", g["errors"]), ("⚠️ Filed with open items — merging will NOT ratify these", g["warnings"])):
        if rows:
            lines += [f"### {title}", ""]
            for r in rows:
                lines += [f"**{r['q_id']}** — `{r['path']}` ({len(r['open_items'])} open)", ""]
                lines += [f"- [ ] {_short(i, 300)}" for i in r["open_items"]] + [""]
    return "\n".join(lines)


# ---------------------------------------------------------------- self-test
def selftest() -> int:
    ok = True
    td = tempfile.mkdtemp(prefix="reconcile_selftest_")
    try:
        shutil.copytree(os.path.join(ROOT, ".z1-control"), os.path.join(td, ".z1-control"))
        os.makedirs(os.path.join(td, "tools"))
        shutil.copy(os.path.join(ROOT, RELAY), os.path.join(td, RELAY))
        os.makedirs(os.path.join(td, "z1-inbox", "2026-09-14"))
        subprocess.run(["git", "init", "-q"], cwd=td, check=True)
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "root"], cwd=td, check=True)
        open(os.path.join(td, "z1-inbox", "INDEX.yaml"), "w").write(
            "version: 1\ngenerated: '2026-09-16'\ndecision_window_days: 2\ncounts:\n  candidates: 3\n  records: 0\nratifiers:\n- Night\ncandidates:\n"
            "- q_id: Q-BOARD-RULING-06\n  title: Board ruling d6\n  path: z1-inbox/2026-09-14/Q-BOARD-RULING-06.md\n  submitted: '2026-09-14'\n  status: awaiting_z2\n  falsifier_waiver: question\n"
            "- q_id: Q-BOARD-RULING-07\n  title: Board ruling d7\n  path: z1-inbox/2026-09-14/Q-BOARD-RULING-07.md\n  submitted: '2026-09-14'\n  status: awaiting_z2\n  falsifier_waiver: question\n"
            "- q_id: Q-BOARD-RULING-08\n  title: Board ruling d8\n  path: z1-inbox/2026-09-14/Q-BOARD-RULING-08.md\n  submitted: '2026-09-14'\n  status: awaiting_z2\n  falsifier_waiver: question\n"
            "records: []\nexcluded: []\n")
        relay = load_relay(td)
        for n, q in ((6, "batch source?"), (7, "direct pushes?"), (8, "open question")):
            open(os.path.join(td, "z1-inbox", "2026-09-14", f"Q-BOARD-RULING-{n:02d}.md"), "w").write(
                f"# Ruling request Q-BOARD-RULING-{n:02d}\n\n## Question\n\n{q}\n\n## Ruling\n\nchoice:\nby:\nat:\nstatus: OPEN\n\n## Z2 Review Checklist\n\n- [ ] {q}\n")
        def decide(n, q, choice, status="DECIDED"):
            rel = f"z1-inbox/2026-09-14/Q-BOARD-RULING-{n:02d}.md"
            text = open(os.path.join(td, rel)).read()
            block = relay.ruling_block({"id": f"d{n}", "tagline": "Night", "project": "HumanAIOS", "q": q, "choice": choice, "ts": "2026-09-18T01:00:00Z"})
            if status != "DECIDED":
                block = block.replace("status: DECIDED", f"status: {status}")
            open(os.path.join(td, rel), "w").write(relay.write_choice(text, choice, "Night", "2026-09-18T01:00:00Z", status, block, relay.sha(block.encode()), relay.body_hash(text)))
            return rel
        c6 = decide(6, "batch source?", "own postings")
        c7 = decide(7, "direct pushes?", "bypass + IC", status="PENDING")  # a 0.4.x block: accepted
        render_ok = subprocess.run([sys.executable, os.path.join(td, ".z1-control", "render.py")], cwd=td, capture_output=True, text=True).returncode == 0
        subprocess.run(["git", "add", "-A"], cwd=td, check=True)
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "decided"], cwd=td, check=True)
        PR = {"number": 401, "html_url": "https://example.test/pull/401", "sha": "abc", "merged_by": "humanaios-ui", "merged_at": "2026-09-18T02:30:00Z", "author": "humanaios-ui", "approvers": []}
        def lookup(root, rel):
            if rel.endswith("-06.md"):
                return PR
            if rel.endswith("-07.md"):
                return {**PR, "number": 402, "merged_by": "humanaios-ui", "approvers": ["reviewer2"], "author": "someone"}
            return {"error": "no pull request"}
        # --check: two to reconcile (d6 DECIDED, d7 PENDING), the open d8 has no block and is not listed
        p = plan(td, lookup)
        ok &= p["outcome"] == "RECONCILE" and [r["q_id"] for r in p["rows"]] == ["Q-BOARD-RULING-06", "Q-BOARD-RULING-07"] and p["counts"] == {"reconcile": 2, "refused": 0}
        ok &= p["rows"][0]["override"] is True and p["rows"][1]["override"] is False and p["rows"][0]["by"] == "Night" and p["rows"][0]["at"] == "2026-09-18"
        ok &= p["rows"][0]["signature"] == relay.signature(open(os.path.join(td, c6), "rb").read(), "Night", "2026-09-18")
        print("plan: DECIDED and PENDING blocks behind merged PRs → RECONCILE; open question not listed; override flagged when no second reviewer →", ok)
        before = {rel: open(os.path.join(td, rel)).read() for rel in (c6, c7)}
        # --apply: one ruling file for the day, two sections, one records: entry; candidates untouched; the z2 gate's own tools agree
        written = apply(td, p)
        ruling = open(os.path.join(td, "z1-inbox", "2026-09-18", "Z2_RULINGS_2026-09-18.md")).read()
        idx = open(os.path.join(td, "z1-inbox", "INDEX.yaml")).read()
        ok &= sorted(written) == sorted(["z1-inbox/2026-09-18/Z2_RULINGS_2026-09-18.md", "z1-inbox/INDEX.yaml", "Z1_INBOX_INDEX.md"])
        ok &= ruling.count("— ACCEPT") == 2 and "single-member override" in ruling and "approved by reviewer2" in ruling and "#401" in ruling
        ok &= idx.count("status: ratified") == 2 and idx.count("status: awaiting_z2") == 1 and idx.count("Z2_RULINGS_2026-09-18.md") == 3 and "records: 1" in idx
        ok &= all(open(os.path.join(td, rel)).read() == before[rel] for rel in before)
        print("apply: ruling file + INDEX + rendered index written, candidates untouched, one records entry for two signatures →", ok)
        gate = {}
        for name, args in (("validate", ["validate.py"]), ("render --check", ["render.py", "--check"]), ("ratify --verify", ["ratify.py", "--verify"])):
            r = subprocess.run([sys.executable, os.path.join(td, ".z1-control", args[0])] + args[1:], cwd=td, capture_output=True, text=True)
            gate[name] = r.returncode
            if r.returncode != 0:
                print(f"  {name} said:\n" + (r.stdout + r.stderr)[-800:])
        ok &= all(v == 0 for v in gate.values()) and render_ok
        print("the z2 gate's own tools on the reconciled tree: validate.py, render.py --check, ratify.py --verify →", gate)
        # idempotent: nothing awaiting on a second run, nothing written
        p2 = plan(td, lookup)
        ok &= p2["outcome"] == "NOTHING" and p2["rows"] == [] and apply(td, p2) == []
        print("second run → NOTHING, nothing written →", p2["outcome"])
        # refusals: a tampered block, a merger who is not a ratifier, no pull request — nothing written for any of them
        c8 = decide(8, "open question", "yes")
        t = open(os.path.join(td, c8)).read().replace("  choice: yes", "  choice: no")
        open(os.path.join(td, c8), "w").write(t)
        p3 = plan(td, lookup)
        ok &= p3["outcome"] == "REFUSED" and p3["rows"][0]["outcome"] == "UNVERIFIED"
        open(os.path.join(td, c8), "w").write(t.replace("  choice: no", "  choice: yes"))
        p4 = plan(td, lambda root, rel: {**PR, "merged_by": "stranger"})
        ok &= p4["rows"][0]["outcome"] == "NOT-RATIFIER" and "stranger" in p4["rows"][0]["why"]
        p5 = plan(td, lookup)
        ok &= p5["rows"][0]["outcome"] == "NO-PR"
        snapshot = {rel: open(os.path.join(td, rel)).read() for rel in ("z1-inbox/INDEX.yaml", "Z1_INBOX_INDEX.md", "z1-inbox/2026-09-18/Z2_RULINGS_2026-09-18.md")}
        for pp in (p3, p4, p5):
            apply(td, pp)
        ok &= all(open(os.path.join(td, rel)).read() == snapshot[rel] for rel in snapshot)
        print("refusals: tampered block → UNVERIFIED · merged by a stranger → NOT-RATIFIER · no pull request → NO-PR; nothing written →", ok)
        # a ruling file that already records the candidate under another hash is refused, never overwritten
        open(os.path.join(td, c8), "w").write(t.replace("  choice: no", "  choice: yes"))
        rf = os.path.join(td, "z1-inbox", "2026-09-18", "Z2_RULINGS_2026-09-18.md")
        open(rf, "a").write("\n## Q-BOARD-RULING-08 — ACCEPT\n\nHash: `0000`\n")
        p6 = plan(td, lambda root, rel: PR)
        ok &= p6["outcome"] == "RECONCILE"
        apply(td, p6)
        ok &= p6["rows"][0]["outcome"] == "REFUSED" and "different hash" in p6["rows"][0]["why"] and "status: awaiting_z2" in open(os.path.join(td, "z1-inbox", "INDEX.yaml")).read()
        print("a ruling file that already carries the candidate under another hash → REFUSED, index untouched →", ok)
        # 1.1.0: a candidate with no relay block merged by a ratifier on/after the floor (default 2026-09-18) → RECONCILE;
        # merged before the floor, or by a bot, or with no pull request → LEFT-OPEN (listed, not refused, nothing written)
        os.makedirs(os.path.join(td, "z1-inbox", "2026-11-25"), exist_ok=True)
        mrel = "z1-inbox/2026-11-25/Q-PLAIN-CANDIDATE-01.md"
        open(os.path.join(td, mrel), "w").write("# Q-PLAIN-CANDIDATE-01\n\n## Falsifier\n\nIf it fails.\n")
        it = re.sub(r"(?m)^records:", "- q_id: Q-PLAIN-CANDIDATE-01\n  title: Plain Z1 candidate\n  path: z1-inbox/2026-11-25/Q-PLAIN-CANDIDATE-01.md\n  submitted: '2026-11-25'\n  status: awaiting_z2\nrecords:", open(os.path.join(td, "z1-inbox", "INDEX.yaml")).read(), count=1)
        it = re.sub(r"candidates: \d+", lambda m: f"candidates: {int(m.group(0).split()[1]) + 1}", it, count=1)
        open(os.path.join(td, "z1-inbox", "INDEX.yaml"), "w").write(it)
        subprocess.run([sys.executable, os.path.join(td, ".z1-control", "render.py")], cwd=td, capture_output=True, text=True)
        MPR = {**PR, "number": 1317, "merged_at": "2026-11-25T22:54:25Z"}
        def only(p, q):
            return [r for r in p["rows"] if r["q_id"] == q]
        pm = plan(td, lambda root, rel: MPR if rel == mrel else {"error": "x"})
        rm = only(pm, "Q-PLAIN-CANDIDATE-01")
        ok &= len(rm) == 1 and rm[0]["outcome"] == "RECONCILE" and rm[0]["by"] == "Night" and rm[0]["at"] == "2026-11-25" \
            and rm[0]["block_status"] == "MERGE" and rm[0]["signature"] == relay.signature(open(os.path.join(td, mrel), "rb").read(), "Night", "2026-11-25")
        def left(p, q):
            return [r for r in p.get("left_open") or [] if r["q_id"] == q]
        old = plan(td, lambda root, rel: {**MPR, "merged_at": "2026-10-02T10:00:00Z"} if rel == mrel else {"error": "x"})
        ok &= len(only(old, "Q-PLAIN-CANDIDATE-01")) == 1 and only(old, "Q-PLAIN-CANDIDATE-01")[0]["at"] == "2026-10-02"  # pre-Nov-25 merge, after the floor → signed
        pre = plan(td, lambda root, rel: {**MPR, "merged_at": "2026-09-17T10:00:00Z"} if rel == mrel else {"error": "x"})
        ok &= only(pre, "Q-PLAIN-CANDIDATE-01") == [] and len(left(pre, "Q-PLAIN-CANDIDATE-01")) == 1 and "before the 2026-09-18 floor" in left(pre, "Q-PLAIN-CANDIDATE-01")[0]["why"]
        bot = plan(td, lambda root, rel: {**MPR, "merged_by": "github-actions[bot]"} if rel == mrel else {"error": "x"})
        ok &= only(bot, "Q-PLAIN-CANDIDATE-01") == [] and "not a declared ratifier" in left(bot, "Q-PLAIN-CANDIDATE-01")[0]["why"]
        nopr = plan(td, lambda root, rel: {"error": "no pull request"})
        ok &= only(nopr, "Q-PLAIN-CANDIDATE-01") == [] and len(left(nopr, "Q-PLAIN-CANDIDATE-01")) == 1
        qrel = "z1-inbox/2026-11-25/Q-PLAIN-CANDIDATE-01.md"
        saved = open(os.path.join(td, qrel)).read()
        open(os.path.join(td, qrel), "w").write(saved + "\n## Ruling\n\nchoice:\nby:\nat:\nstatus: OPEN\n")
        oq = plan(td, lambda root, rel: MPR if rel == mrel else {"error": "x"})
        ok &= only(oq, "Q-PLAIN-CANDIDATE-01") == [] and "open board question" in left(oq, "Q-PLAIN-CANDIDATE-01")[0]["why"]
        open(os.path.join(td, qrel), "w").write(saved)
        os.environ["RECONCILE_MERGE_FROM"] = "2026-11-26"
        ok &= only(plan(td, lambda root, rel: MPR if rel == mrel else {"error": "x"}), "Q-PLAIN-CANDIDATE-01") == []
        del os.environ["RECONCILE_MERGE_FROM"]
        mbefore = open(os.path.join(td, mrel)).read()
        pm2 = {**pm, "rows": [r for r in pm["rows"] if r["q_id"] == "Q-PLAIN-CANDIDATE-01"]}
        apply(td, pm2)
        mruling = open(os.path.join(td, "z1-inbox", "2026-11-25", "Z2_RULINGS_2026-11-25.md")).read()
        ok &= "Q-PLAIN-CANDIDATE-01 — ACCEPT" in mruling and "own pull request" in mruling and open(os.path.join(td, mrel)).read() == mbefore
        ok &= re.search(r"Q-PLAIN-CANDIDATE-01\n(?:  .*\n)*?  status: ratified", open(os.path.join(td, "z1-inbox", "INDEX.yaml")).read()) is not None
        print("1.1.0 merge path: plain candidate merged by a ratifier on/after the floor → signed at its merge date; before the floor, bot merger, no PR or open board question → LEFT-OPEN, not refused →", ok)
        # the ratifier map is env-driven and case-insensitive on the login; a bad entry is ignored
        os.environ["RECONCILE_RATIFIERS"] = "HumanAIOS-UI=Night, broken, x=Y"
        ok &= ratifier_map() == {"humanaios-ui": "Night", "x": "Y"}
        del os.environ["RECONCILE_RATIFIERS"]
        print("ratifier map: login lower-cased, malformed entries dropped →", ok)
        # 1.2.0: a plain candidate with an unticked Z2 Review Checklist item is LEFT-OPEN, each item named; ticked → signed
        crel = "z1-inbox/2026-11-25/Q-PLAIN-CHECKLIST-01.md"
        ctext = ("# Q-PLAIN-CHECKLIST-01\n\n## Falsifier\n\nIf it fails.\n\n## Z2 Review Checklist\n\n"
                 "- [ ] **Decision A** — pick one of the two\n      options, wrapped onto a second line.\n- [x] Decision B — already answered\n- [ ] Decision C\n\n## Summary\n\n- [ ] not a question\n")
        open(os.path.join(td, crel), "w").write(ctext)
        ci = re.sub(r"(?m)^records:", "- q_id: Q-PLAIN-CHECKLIST-01\n  title: Plain candidate with a checklist\n  path: " + crel + "\n  submitted: '2026-11-25'\n  status: awaiting_z2\nrecords:", open(os.path.join(td, "z1-inbox", "INDEX.yaml")).read(), count=1)
        open(os.path.join(td, "z1-inbox", "INDEX.yaml"), "w").write(ci)
        cpr = lambda root, rel: MPR if rel == crel else {"error": "x"}
        pc = plan(td, cpr)
        lc = left(pc, "Q-PLAIN-CHECKLIST-01")
        ok &= only(pc, "Q-PLAIN-CHECKLIST-01") == [] and len(lc) == 1 and len(lc[0]["open_items"]) == 2 \
            and lc[0]["open_items"][0].startswith("**Decision A**") and "wrapped onto a second line" in lc[0]["open_items"][0] and lc[0]["open_items"][1] == "Decision C" \
            and "Decision C" in table(pc) and "unticked" in lc[0]["why"]
        before_c = {rel: open(os.path.join(td, rel)).read() for rel in ("z1-inbox/INDEX.yaml", "Z1_INBOX_INDEX.md")}
        apply(td, pc)
        ok &= all(open(os.path.join(td, rel)).read() == before_c[rel] for rel in before_c)  # LEFT-OPEN writes nothing
        open(os.path.join(td, crel), "w").write(ctext.replace("- [ ] **Decision A**", "- [x] **Decision A**").replace("- [ ] Decision C", "- [X] Decision C"))
        pt = plan(td, cpr)
        ok &= len(only(pt, "Q-PLAIN-CHECKLIST-01")) == 1 and only(pt, "Q-PLAIN-CHECKLIST-01")[0]["outcome"] == "RECONCILE" and left(pt, "Q-PLAIN-CHECKLIST-01") == []
        print("1.2.0 checklist: unticked item(s) → LEFT-OPEN naming each, nothing written; all ticked → signed on merge →", ok)
        # 1.2.0 pull-request guard: a ratify with open items is an ERROR, a filing with open items a WARNING, a board tap is exempt
        gd = tempfile.mkdtemp(prefix="reconcile_guard_selftest_")
        try:
            shutil.copytree(os.path.join(ROOT, ".z1-control"), os.path.join(gd, ".z1-control"))
            os.makedirs(os.path.join(gd, "tools"))
            shutil.copy(os.path.join(ROOT, RELAY), os.path.join(gd, RELAY))
            os.makedirs(os.path.join(gd, "z1-inbox", "2026-11-28"))
            def put(rel, text):
                open(os.path.join(gd, rel), "w").write(text)
            def git(*a):
                subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t"] + list(a), cwd=gd, check=True, capture_output=True)
            def index(rows):
                return ("version: 1\ngenerated: '2026-11-28'\ndecision_window_days: 2\ncounts:\n  candidates: %d\n  records: 0\nratifiers:\n- Night\ncandidates:\n" % len(rows)
                        + "".join(f"- q_id: {q}\n  title: t\n  path: z1-inbox/2026-11-28/{q}.md\n  submitted: '2026-11-28'\n  status: {st}\n" + (
                            "  ratified_by: Night\n  ratified_at: '2026-11-28'\n  z2_ruling: z1-inbox/2026-11-28/R.md\n  z2_hash: aa\n" if st == "ratified" else "") for q, st in rows)
                        + "records: []\nexcluded: []\n")
            git("init", "-q")
            for q in ("Q-G-OPEN", "Q-G-TICKED", "Q-G-TAP"):
                put(f"z1-inbox/2026-11-28/{q}.md", f"# {q}\n\n## Falsifier\n\nx\n\n## Z2 Review Checklist\n\n- [{'x' if q == 'Q-G-TICKED' else ' '}] the question\n")
            put("z1-inbox/2026-11-28/Q-G-TAP.md", open(os.path.join(td, "z1-inbox", "2026-09-14", "Q-BOARD-RULING-06.md")).read())  # a decided board block, checklist line unticked
            put("z1-inbox/INDEX.yaml", index([("Q-G-OPEN", "awaiting_z2"), ("Q-G-TICKED", "awaiting_z2"), ("Q-G-TAP", "awaiting_z2")]))
            git("add", "-A"); git("commit", "-q", "-m", "base")
            base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=gd, capture_output=True, text=True).stdout.strip()
            g0 = pr_guard(gd, base)
            ok &= g0["errors"] == [] and g0["warnings"] == []  # nothing changed since base
            put("z1-inbox/2026-11-28/Q-G-OPEN.md", open(os.path.join(gd, "z1-inbox/2026-11-28/Q-G-OPEN.md")).read() + "\nedited\n")
            git("add", "-A"); git("commit", "-q", "-m", "edit open")
            g1 = pr_guard(gd, base)
            ok &= g1["errors"] == [] and [w["q_id"] for w in g1["warnings"]] == ["Q-G-OPEN"] and g1["warnings"][0]["open_items"] == ["the question"] \
                and "does NOT ratify" in guard_report(g1) and "the question" in guard_summary(g1)
            put("z1-inbox/INDEX.yaml", index([("Q-G-OPEN", "ratified"), ("Q-G-TICKED", "ratified"), ("Q-G-TAP", "ratified")]))
            git("add", "-A"); git("commit", "-q", "-m", "ratify all")
            g2 = pr_guard(gd, base)
            ok &= [e["q_id"] for e in g2["errors"]] == ["Q-G-OPEN"] and g2["errors"][0]["open_items"] == ["the question"] \
                and "::error file=z1-inbox/2026-11-28/Q-G-OPEN.md::Q-G-OPEN would be RATIFIED" in guard_report(g2)
            ok &= subprocess.run([sys.executable, os.path.abspath(__file__), "--guard", "--base", base, "--root", gd], capture_output=True, text=True).returncode == 1
            git("checkout", "-q", base, "--", "z1-inbox/INDEX.yaml")
            ok &= subprocess.run([sys.executable, os.path.abspath(__file__), "--guard", "--base", base, "--root", gd], capture_output=True, text=True).returncode == 0
        finally:
            shutil.rmtree(gd, ignore_errors=True)
        print("1.2.0 guard: ratify with open items → ERROR naming them (exit 1); filing/editing with open items → WARNING; ticked and tapped → clean →", ok)
    finally:
        shutil.rmtree(td, ignore_errors=True)
    print("SELF-TEST", "PASS" if ok else "FAIL")
    return 0 if ok else 2


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--check", action="store_true", help="plan only; exit 1 if something is waiting to be reconciled")
    g.add_argument("--apply", action="store_true", help="write the ruling file, INDEX.yaml and Z1_INBOX_INDEX.md")
    g.add_argument("--guard", action="store_true", help="pull-request check against --base: exit 1 if it would ratify a candidate with unticked Z2 Review Checklist items")
    g.add_argument("--self-test", "--smoke-test", dest="self_test", action="store_true")
    ap.add_argument("--base", default="", help="with --guard: the commit the pull request branches from")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--root", default=ROOT, help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.self_test:
        return selftest()
    if a.guard:
        if not a.base:
            print("--guard needs --base <sha>", file=sys.stderr)
            return 2
        gr = pr_guard(a.root, a.base)
        print(json.dumps(gr, indent=1) if a.json else guard_report(gr))
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary:
            open(summary, "a", encoding="utf-8").write(guard_summary(gr) + "\n")
        return 1 if gr["errors"] else 0
    p = plan(a.root)
    if a.apply:
        apply(a.root, p)
    print(json.dumps(p, indent=1) if a.json else table(p))
    if p["counts"]["refused"]:
        return 2
    if a.check and p["counts"]["reconcile"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

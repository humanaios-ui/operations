#!/usr/bin/env python3
"""observatory_dashboard_v1_0.py - deterministic Repository Systems Observatory (E0).

Turns one observation snapshot (JSON) into: a landscape SVG dashboard, a Markdown
report and a machine-readable evidence manifest bound to the OBSERVED source SHA.
Stdlib only. Read-only: `collect` only reads (gh api / local files); `run` writes only
into the directories you name. Authority effect: NONE - a visualization is not authority.

  collect  --out obs.json [--repo-root .]            read-only gather via gh + local files
  build    --input obs.json --out-dir DIR            full deterministic regeneration
  run      --input obs.json --event ev.json --snapshot-dir docs/observatory
           --out-dir build/observatory [--publish]   event pipeline (see run_pipeline)

Existing mechanisms deliberately reused (no new event system/db): GitHub Actions events,
exact-head check runs, tools/system_graph_render_v1_0.py provenance style, the
on-track-reflex-observe.yml concurrency pattern. See docs/observatory/OBSERVATORY_REPORT.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from xml.sax.saxutils import escape as _xml_escape

TOOL_NAME = "observatory_dashboard"
TOOL_VERSION = "1.0.0"
TOOL_CATEGORY = "reporting_tool"
TOOL_SESSION = "observatory-e0"
TOOL_ZONE = 1
SCHEMA = "humanaios-observatory-manifest/v1"
SNAPSHOT_FILES = ("operations-observatory.svg", "OBSERVATORY_REPORT.md", "observatory-manifest.json")
OWN_OUTPUT_PREFIX = "docs/observatory/"
PLACEHOLDER = "@@GENERATED_AT@@"
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
MAX_AGE_HOURS = 168
STATUSES = ("GREEN", "AMBER", "RED", "GRAY", "BLUE")
STATUS_LABEL = {"GREEN": "VERIFIED (in scope)", "AMBER": "PARTIAL / AWAITING", "RED": "FAILURE / BLOCKER",
                "GRAY": "UNKNOWN / NOT RUN", "BLUE": "INFORMATIONAL / PROPOSED"}
STATUS_COLOR = {"GREEN": "#1a7f37", "AMBER": "#b35900", "RED": "#c62828", "GRAY": "#57606a", "BLUE": "#0b5cad"}
ALLOWED_OBS_KEYS = {"schema", "source_repo", "observed_sha", "observed_at", "head_sha_at_observation", "ci",
                    "issues_open", "prs_open", "prs_draft", "prs_merged_total", "review_threads", "authorization",
                    "components", "edges", "findings_ids", "experiments_dirs", "workflow_files", "test_files",
                    "recent_prs", "local_tests", "outcomes", "doc_dependency_notes", "workload"}
SECRET_RE = re.compile(r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY)")

# event -> source keys it can invalidate (the "hook table"); claims declare which keys they read
HOOKS = [
    ("new commit on default branch", "push", ["source_revision", "ci", "resources", "findings", "authorization"]),
    ("changed PR head", "pull_request:synchronize", ["prs", "ci", "review_threads"]),
    ("CI completion / failure", "workflow_run:completed", ["ci"]),
    ("review finding / thread change", "pull_request_review|pull_request_review_comment", ["review_threads"]),
    ("resolved / changed issue", "issues", ["issues"]),
    ("changed authorization", "push touching GOVERNANCE/CODEOWNERS/AUTHORITY_*", ["authorization"]),
    ("resource availability change", "push touching resource paths", ["resources"]),
    ("experiment result", "push touching experiments/ or REGISTERED.md", ["findings", "experiments"]),
    ("human outcome observation", "human-entered outcome record", ["human_outcomes"]),
]
EVENT_SOURCES = {
    "push": ["source_revision", "ci", "resources", "findings", "authorization", "experiments"],
    "pull_request": ["prs", "ci", "review_threads"],
    "workflow_run": ["ci"],
    "check_run": ["ci"],
    "issues": ["issues"],
    "pull_request_review": ["review_threads"],
    "pull_request_review_comment": ["review_threads"],
    "pull_request_review_thread": ["review_threads"],
    "workflow_dispatch": ["source_revision", "ci", "resources", "findings", "authorization", "experiments",
                          "prs", "review_threads", "issues", "human_outcomes"],
    "schedule": ["source_revision", "ci", "resources", "findings", "authorization", "experiments",
                 "prs", "review_threads", "issues", "human_outcomes"],
}
# path-sensitive refinements for push events
PATH_SOURCES = [("GOVERNANCE", "authorization"), ("CODEOWNERS", "authorization"), ("AUTHORITY_", "authorization"),
                ("experiments/", "experiments"), ("REGISTERED.md", "findings"),
                ("humanaios-funding-pipeline/resource-miner/", "resources"), ("tools/", "resources")]


# ------------------------------------------------------------------ helpers
def esc(s) -> str:
    """Escape for XML text/attributes and drop characters illegal in XML 1.0."""
    s = "" if s is None else str(s)
    s = re.sub(r"[^\u0009\u000A\u000D\u0020-\uD7FF\uE000-\uFFFD]", "", s)
    return _xml_escape(s, {'"': "&quot;", "'": "&apos;"})


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def parse_ts(s):
    if not isinstance(s, str) or not re.search(r"(Z|[+-]\d\d:\d\d)$", s):
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def wrap(text, width):
    words, lines, cur = str(text).split(), [], ""
    for w in words:
        while len(w) > width:
            if cur:
                lines.append(cur)
                cur = ""
            lines.append(w[:width])
            w = w[width:]
        if len(cur) + len(w) + (1 if cur else 0) > width:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w) if cur else w
    if cur:
        lines.append(cur)
    return lines or [""]


# ------------------------------------------------------------------ observation sanitising (public-safe boundary)
def sanitize_observation(raw):
    """Keep only whitelisted keys. Returns (clean, dropped_key_count). Restricted content never enters outputs."""
    if not isinstance(raw, dict):
        raise ValueError("observation must be an object")
    clean = {k: v for k, v in raw.items() if k in ALLOWED_OBS_KEYS}
    return clean, len(raw) - len(clean)


# ------------------------------------------------------------------ freshness
def compute_freshness(obs, generated_at):
    sha, head = obs.get("observed_sha"), obs.get("head_sha_at_observation")
    t_obs, t_gen = parse_ts(obs.get("observed_at")), parse_ts(generated_at)
    if not (isinstance(sha, str) and SHA_RE.match(sha)):
        return "UNKNOWN", "observed source SHA missing or malformed"
    if t_obs is None or t_gen is None:
        return "UNKNOWN", "observation or generation timestamp missing/invalid"
    if not (isinstance(head, str) and SHA_RE.match(head)):
        return "UNKNOWN", "default-branch head at observation unknown"
    if head != sha:
        return "STALE", "observed SHA %s is behind default-branch head %s" % (sha[:12], head[:12])
    age_h = (t_gen - t_obs).total_seconds() / 3600
    if age_h > MAX_AGE_HOURS:
        return "STALE", "observation older than the %d h limit" % MAX_AGE_HOURS
    return "FRESH", "observed SHA equals default-branch head; observation within the %d h limit" % MAX_AGE_HOURS


# ------------------------------------------------------------------ claims
def _claim(cid, section, statement, status, obs, *, inputs, depends=(), classification="OBSERVED",
           verification="NOT_INDEPENDENTLY_VERIFIED", uncertainty="", ref=None, stale=False, hold=None):
    repo = obs.get("source_repo") or "UNKNOWN"
    return {"id": cid, "section": section, "statement": statement, "status": status,
            "source_repo": repo, "ref": ref or "%s@%s" % (repo, (obs.get("observed_sha") or "UNKNOWN")),
            "revision": obs.get("observed_sha") or "UNKNOWN", "observed_at": obs.get("observed_at") or "UNKNOWN",
            "classification": classification, "verification": verification, "depends_on": list(depends),
            "uncertainty": uncertainty, "inputs": list(inputs), "stale": bool(stale), "hold_reason": hold}


def _count_claim(cid, section, label, key, obs, ref, unit):
    v = obs.get(key)
    if isinstance(v, list):  # several sources reporting different counts: keep contradiction, claim nothing
        vals = sorted({x for x in v if is_int(x)})
        if len(vals) > 1:
            return _claim(cid, section, "%s: CONFLICTING counts %s from different sources" % (label, vals), "AMBER", obs,
                          inputs=[ref[1]], ref=ref[0], uncertainty="Sources disagree; no count asserted.",
                          hold="conflicting evidence")
        v = vals[0] if vals else None
    if v is None:
        return _claim(cid, section, "%s: UNKNOWN (not measured)" % label, "GRAY", obs, inputs=[ref[1]], ref=ref[0],
                      uncertainty="Missing is not zero.")
    if not is_int(v):
        return _claim(cid, section, "%s: malformed source value" % label, "GRAY", obs, inputs=[ref[1]], ref=ref[0],
                      uncertainty="Source value not a non-negative integer.", hold="malformed source content")
    return _claim(cid, section, "%s: %d %s" % (label, v, unit), "BLUE", obs, inputs=[ref[1]], ref=ref[0],
                  classification="OBSERVED_GITHUB_API", uncertainty="Point-in-time count; not a velocity or health measure.")


def ci_summary(obs):
    """Exact-head CI view. Check runs whose head_sha != observed SHA are excluded and counted as stale."""
    ci = obs.get("ci")
    sha = obs.get("observed_sha")
    if not isinstance(ci, dict) or not isinstance(ci.get("check_runs"), list):
        return None
    c = {"success": 0, "failure": 0, "skipped": 0, "pending": 0, "other": 0, "stale_runs": 0, "failing": []}
    for r in ci["check_runs"]:
        if not isinstance(r, dict):
            c["other"] += 1
            continue
        if r.get("head_sha") != sha:
            c["stale_runs"] += 1
            continue
        if r.get("status") != "completed":
            c["pending"] += 1
        elif r.get("conclusion") == "success":
            c["success"] += 1
        elif r.get("conclusion") == "skipped":
            c["skipped"] += 1
        elif r.get("conclusion") in ("failure", "cancelled", "timed_out", "action_required", "startup_failure"):
            c["failure"] += 1
            c["failing"].append(str(r.get("name"))[:60])
        else:
            c["other"] += 1
    c["failing"] = sorted(set(c["failing"]))
    c["total_exact_head"] = c["success"] + c["failure"] + c["skipped"] + c["pending"] + c["other"]
    cs = ci.get("combined_status")
    c["combined_state"] = cs.get("state") if isinstance(cs, dict) and cs.get("head_sha") == sha else None
    return c


COMPONENTS = ("INTENT-OS", "Resource Miner", "Resource Brokerage", "Session Graph", "Truth Maintenance",
              "Signal Router", "On-Track Reflex", "Witness", "SCVC", "ACAT", "Resource utility")
LABELS = ("native implementation", "synthetic demonstration", "proposed integration", "operational verification")


def build_claims(obs, freshness):
    fstat, freason = freshness
    stale_all = fstat == "STALE"
    cl = []
    A = cl.append
    sha = obs.get("observed_sha")
    sha_ok = isinstance(sha, str) and bool(SHA_RE.match(sha))
    A(_claim("REV", "A", "Observed source revision %s (default branch head at observation: %s)" % (
        sha[:12] if sha_ok else "UNKNOWN", (obs.get("head_sha_at_observation") or "UNKNOWN")[:12]),
        "BLUE" if sha_ok else "GRAY", obs, inputs=["source_revision"], classification="OBSERVED_GIT",
        uncertainty="Output commit differs from observed SHA by design (no self-reference).",
        hold=None if sha_ok else "malformed source SHA"))
    # ---- CI at exact head
    c = ci_summary(obs)
    if c is None:
        A(_claim("CI_HEAD", "E", "Hosted CI at exact observed head: UNKNOWN (no check-run data)", "GRAY", obs,
                 inputs=["ci"], depends=["REV"], uncertainty="Missing is not green.",
                 hold="missing or malformed CI input" if "ci" in obs else None))
    else:
        if c["failure"]:
            st, txt = "RED", "%d check run(s) FAILED at exact head" % c["failure"]
        elif c["pending"] or c["other"] or c["total_exact_head"] == 0:
            st = "AMBER" if c["total_exact_head"] else "GRAY"
            txt = "CI incomplete at exact head" if c["total_exact_head"] else "no check run matches the observed SHA (UNKNOWN)"
        else:
            st, txt = "GREEN", "all %d exact-head check runs completed without failure" % c["total_exact_head"]
        if c["stale_runs"]:
            txt += "; %d check run(s) for a different head EXCLUDED as STALE" % c["stale_runs"]
            if st == "GREEN":
                st = "AMBER"
        stale = stale_all
        if stale_all and st in ("GREEN", "AMBER"):
            st = "GRAY"
            txt += "; observed SHA is stale, CI claim not current"
        A(_claim("CI_HEAD", "E", "Hosted CI at exact head: " + txt + " (ok %d, skipped %d, failed %d, pending %d)" % (
            c["success"], c["skipped"], c["failure"], c["pending"]), st, obs, inputs=["ci"], depends=["REV"],
            classification="OBSERVED_GITHUB_CHECK_RUNS", verification="HOSTED_CI_OBSERVED_NOT_INDEPENDENT",
            uncertainty="Hosted CI pass is not release acceptance; skipped runs are not passes.", stale=stale))
        if c["combined_state"] == "success" and c["failure"]:
            A(_claim("CI_CONTRADICTION", "E", "CONTRADICTION preserved: combined commit status = success while %d check run(s) "
                     "failed at the same head" % c["failure"], "AMBER", obs, inputs=["ci"], depends=["CI_HEAD"],
                     classification="CONFLICTING_EVIDENCE", uncertainty="Neither source overrides the other; failure kept.",
                     hold="conflicting evidence"))
    # ---- counts
    A(_count_claim("PRS_OPEN", "E", "Open pull requests", "prs_open", obs, ("%s PRs (GraphQL)" % obs.get("source_repo"), "prs"), "(incl. drafts)"))
    A(_count_claim("ISSUES_OPEN", "E", "Open issues", "issues_open", obs, ("%s issues" % obs.get("source_repo"), "issues"), ""))
    A(_count_claim("PRS_MERGED", "C", "Merged PRs (all time)", "prs_merged_total", obs, ("%s PRs" % obs.get("source_repo"), "prs"), ""))
    rt = obs.get("review_threads")
    if not isinstance(rt, dict) or not is_int(rt.get("unresolved")):
        A(_claim("THREADS", "H", "Unresolved review threads on open PRs: UNKNOWN", "GRAY", obs, inputs=["review_threads"],
                 uncertainty="Missing is not zero.", hold="malformed source content" if rt is not None else None))
    else:
        u = rt["unresolved"]
        scanned, total = rt.get("prs_scanned"), obs.get("prs_open")
        partial = not is_int(scanned) or not is_int(total) or scanned < total
        A(_claim("THREADS", "H", "Unresolved review threads on open PRs: %s%d (across %s PR(s))%s" % (
            ">= " if partial else "", u,
            len(rt.get("prs_with_unresolved") or []) if isinstance(rt.get("prs_with_unresolved"), list) else "UNKNOWN",
            "; PARTIAL SCAN: %s of %s open PRs read" % (scanned if is_int(scanned) else "UNKNOWN", total if is_int(total) else "UNKNOWN") if partial else ""),
            "AMBER" if u else "BLUE", obs, inputs=["review_threads"], classification="OBSERVED_GITHUB_GRAPHQL",
            uncertainty="First 100 open PRs / 100 threads each; outdated threads counted separately by source.",
            stale=stale_all))
    # ---- authorization
    au = obs.get("authorization")
    revoked = au.get("revoked") if isinstance(au, dict) else None
    if isinstance(revoked, list) and revoked:
        A(_claim("AUTH", "A", "Authorization REVOKED: %s. No authority conferred; dependent readiness claims held." % ", ".join(
            str(x)[:60] for x in revoked), "RED", obs, inputs=["authorization"], classification="HUMAN_DECLARED",
            hold="revoked authorization"))
    elif isinstance(au, dict) and isinstance(revoked, list):
        A(_claim("AUTH", "A", "Authority effect of this dashboard: NONE. No authorization is granted by it; none observed as revoked.",
                 "BLUE", obs, inputs=["authorization"], uncertainty="Operator authorizations are recorded in GOVERNANCE.md / "
                 "AUTHORITY_ASSIGNMENTS.yaml, not re-derived here."))
    else:
        A(_claim("AUTH", "A", "Authorization state: UNKNOWN", "GRAY", obs, inputs=["authorization"], uncertainty="Missing is not granted."))
    # ---- components (methods)
    comps = obs.get("components")
    comps = comps if isinstance(comps, list) else []
    by_name = {x.get("name"): x for x in comps if isinstance(x, dict)}
    for name in COMPONENTS:
        x = by_name.get(name)
        cid = "COMP_" + re.sub(r"[^A-Z0-9]+", "_", name.upper()).strip("_")
        if not isinstance(x, dict) or x.get("label") not in LABELS:
            A(_claim(cid, "G", "%s: UNKNOWN (no component record)" % name, "GRAY", obs, inputs=["resources"], depends=["REV"],
                     uncertainty="Absence of record is not absence of capability.", hold="missing component record"))
            continue
        present = x.get("present") is True
        st = "BLUE" if present else "GRAY"
        A(_claim(cid, "G", "%s: %s%s" % (name, x["label"].upper(), "" if present else " - evidence path NOT FOUND at SHA"), st, obs,
                 inputs=["resources"], depends=["REV"], classification="OBSERVED_REPO_FILE",
                 ref="%s:%s@%s" % (obs.get("source_repo"), x.get("path", "UNKNOWN"), sha),
                 uncertainty=str(x.get("note", ""))[:200] or "Presence of code is not evidence of operation.",
                 stale=stale_all))
    # ---- findings / experiments / tests / workload
    f = obs.get("findings_ids")
    A(_claim("FINDINGS", "F", ("Registered finding/hypothesis IDs mentioned in REGISTERED.md: %d distinct (not independently verified)" % len(f))
             if isinstance(f, list) else "Registered findings: UNKNOWN", "BLUE" if isinstance(f, list) else "GRAY", obs,
             inputs=["findings"], classification="OBSERVED_REPO_FILE", ref="%s:REGISTERED.md@%s" % (obs.get("source_repo"), sha),
             uncertainty="ID mentions are not a count of verified findings; no effect sizes ingested."))
    e = obs.get("experiments_dirs")
    A(_claim("EXPERIMENTS", "F", ("Experiment directories under experiments/: %d (results not ingested)" % e) if is_int(e)
             else "Experiments: UNKNOWN", "BLUE" if is_int(e) else "GRAY", obs, inputs=["experiments"],
             classification="OBSERVED_REPO_FILE", uncertainty="Directory count is not a measured result."))
    lt = obs.get("local_tests")
    A(_claim("TESTS_LOCAL", "F", "Locally tested (repository suite): " + ("UNKNOWN / not run by this generator" if not isinstance(lt, dict)
             else "%s (%s)" % (lt.get("result", "UNKNOWN"), str(lt.get("scope", ""))[:80])),
             "GRAY" if not isinstance(lt, dict) else ("GREEN" if lt.get("result") == "PASS" else "AMBER"), obs,
             inputs=["local_tests"], verification="LOCAL_RUN" if isinstance(lt, dict) else "NOT_RUN"))
    w = obs.get("workload")
    A(_claim("WORKLOAD", "I", "Agent capability / human workload measurement: " + ("UNKNOWN (none ingested)" if not isinstance(w, dict)
             else str(w.get("summary", "UNKNOWN"))[:120]), "GRAY" if not isinstance(w, dict) else "BLUE", obs,
             inputs=["human_outcomes"], uncertainty="Human usefulness is not measured yet."))
    # ---- truth ladder: no rung may be GREEN unless the rung below is GREEN
    oc = obs.get("outcomes") if isinstance(obs.get("outcomes"), dict) else {}
    ladder = [("L_IMPLEMENTED", "Implemented (code present at SHA)", None), ("L_LOCAL", "Locally tested", "TESTS_LOCAL"),
              ("L_HOSTED", "Hosted CI tested (exact head)", "CI_HEAD"), ("L_INDEP", "Independently verified", None),
              ("L_HUMAN", "Human accepted", None), ("L_DEPLOY", "Authorized for deployment", None),
              ("L_BENEFIT", "Actual human benefit", None), ("L_NET", "Net resource benefit", None)]
    keys = {"L_INDEP": "independently_verified", "L_HUMAN": "human_accepted", "L_DEPLOY": "authorized_for_deployment",
            "L_BENEFIT": "human_benefit", "L_NET": "net_resource_benefit"}
    prev_green = True
    prev_id = None
    cmap = {x["id"]: x for x in cl}
    for cid, label, src in ladder:
        if cid == "L_IMPLEMENTED":
            ok = any(cmap.get("COMP_" + k, {}).get("status") == "BLUE" for k in ("INTENT_OS", "RESOURCE_MINER"))
            st = "GREEN" if ok else "GRAY"
            txt = label + (": present (merged code; operation not asserted)" if ok else ": UNKNOWN")
            ver = "FILE_PRESENCE"
            inputs, dep = ["resources"], ["REV"]
        elif src:
            st = cmap[src]["status"]
            txt = label + ": " + {"GREEN": "yes", "AMBER": "partial", "RED": "FAILED", "GRAY": "UNKNOWN", "BLUE": "n/a"}[st]
            ver, inputs, dep = "DERIVED", cmap[src]["inputs"], [src]
        else:
            val = oc.get(keys[cid])
            st = "GREEN" if val == "VERIFIED" else ("RED" if val == "REVOKED" else "GRAY")
            txt = label + ": " + ("recorded VERIFIED by human-entered record" if val == "VERIFIED" else
                                  "REVOKED" if val == "REVOKED" else "UNKNOWN (no evidence ingested)")
            ver, inputs, dep = ("HUMAN_RECORD" if val else "NOT_RUN"), ["human_outcomes"], []
            if cid == "L_DEPLOY" and cmap["AUTH"]["status"] == "RED":
                st, txt = "RED", label + ": REVOKED authorization observed"
        hold = None
        if st == "GREEN" and not prev_green:
            st, hold = "AMBER", "unsupported: lower rung not demonstrated"
            txt += " - CLAIMED but lower rung not green; NOT promoted"
        A(_claim(cid, "K", txt, st, obs, inputs=inputs, depends=dep + ([prev_id] if prev_id else []), classification="TRUTH_LADDER",
                 verification=ver, uncertainty="Merged PR != verified outcome; passing test != acceptance; visualization != authority.",
                 hold=hold))
        cmap[cid] = cl[-1]
        prev_green = prev_green and st == "GREEN" if cid != "L_IMPLEMENTED" else st == "GREEN"
        prev_id = cid
    return cl


def apply_dependency_holds(claims):
    """A claim whose dependency is absent or on HOLD cannot stand on its own."""
    by = {c["id"]: c for c in claims}
    for _ in range(len(claims)):
        changed = False
        for c in claims:
            if c["hold_reason"]:
                continue
            for d in c["depends_on"]:
                if d not in by or by[d]["hold_reason"]:
                    c["hold_reason"] = "dependency %s missing or on HOLD" % d
                    if c["status"] == "GREEN":
                        c["status"] = "GRAY"
                    changed = True
                    break
        if not changed:
            break
    for c in claims:
        c["input_hash"] = sha256(canon(c["inputs"]) + canon(c["statement"]) + c["status"] + canon(c["depends_on"]))
    return claims


def decide(claims, prev_manifest, affected=None):
    """RECOMPUTE / VALIDATED_REUSE / HOLD per claim. Reuse only if the claim's inputs, status, and dependencies are
    byte-identical to a previous non-held claim and (when known) the claim was not named affected by the event."""
    prev = {}
    if isinstance(prev_manifest, dict):
        prev = {c.get("id"): c for c in prev_manifest.get("claims", []) if isinstance(c, dict)}
    for c in claims:
        p = prev.get(c["id"])
        if c["hold_reason"]:
            c["decision"] = "HOLD"
        elif p and p.get("input_hash") == c["input_hash"] and not p.get("hold_reason") and not p.get("stale") \
                and (affected is None or c["id"] not in affected):
            c["decision"] = "VALIDATED_REUSE"
        else:
            c["decision"] = "RECOMPUTE"
    return claims


# ------------------------------------------------------------------ sections
SECTIONS = {"A": "Identity & observation", "B": "Executive summary", "C": "Development progression",
            "D": "Architecture & dependency map", "E": "Repo & CI status", "F": "Measured progress & results",
            "G": "Existing resources vs missing", "H": "Open findings & priorities", "I": "Human vs agent work",
            "J": "Critical path", "K": "Evidence limits & disposition", "L": "Recommendation"}


def section_decisions(claims):
    out = {}
    for s in SECTIONS:
        ds = [c["decision"] for c in claims if c["section"] == s]
        out[s] = "HOLD" if "HOLD" in ds else "RECOMPUTE" if ("RECOMPUTE" in ds or not ds) else "VALIDATED_REUSE"
    out["B"] = out["J"] = out["L"] = "RECOMPUTE"  # derived summaries are always cheap to recompute
    out["D"] = "HOLD" if any(c["decision"] == "HOLD" for c in claims if c["id"].startswith("COMP_")) else out["D"]
    return out


def disposition(claims):
    by = {c["id"]: c for c in claims}
    if any(c["status"] == "RED" for c in claims):
        return "NOT RELEASE-READY: observed failure or revoked authorization", "RED"
    if any(c["hold_reason"] for c in claims):
        return "HOLD: unsupported or conflicting evidence present", "AMBER"
    if by.get("L_HOSTED", {}).get("status") != "GREEN":
        return "UNVERIFIED: hosted CI at exact head not demonstrated", "AMBER"
    return "VERIFIED ONLY WITHIN SCOPE (hosted CI); human acceptance, deployment and benefit remain separate", "AMBER"


def recommendation(claims):
    by = {c["id"]: c for c in claims}
    steps = []
    if by["CI_HEAD"]["status"] == "RED":
        steps.append("Triage the failing exact-head check runs (see claim CI_HEAD) and decide whether each is a release blocker.")
    if by["THREADS"]["status"] == "AMBER":
        steps.append("Resolve or explicitly defer the unresolved review threads.")
    if any(c["hold_reason"] for c in claims):
        steps.append("Resolve HOLD claims (conflicting/missing/malformed evidence) before relying on them.")
    steps.append("Obtain independent verification and a human outcome observation before any benefit claim.")
    return steps


# ------------------------------------------------------------------ SVG
class Svg:
    def __init__(self):
        self.o = []

    def add(self, s):
        self.o.append(s)

    def text(self, x, y, s, size=14, weight="normal", fill="#1f2328", anchor="start"):
        self.add('<text x="%s" y="%s" font-size="%s" font-weight="%s" fill="%s" text-anchor="%s">%s</text>' % (
            x, y, size, weight, fill, anchor, esc(s)))

    def rect(self, x, y, w, h, fill="#ffffff", stroke="#d0d7de", sw=1, rx=6, dash=None):
        self.add('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" stroke="%s" stroke-width="%s"%s/>' % (
            x, y, w, h, rx, fill, stroke, sw, ' stroke-dasharray="%s"' % dash if dash else ""))

    def icon(self, x, y, st, s=14):
        """Shape + glyph per status so colour is never the only channel."""
        col = STATUS_COLOR[st]
        if st == "GREEN":
            self.add('<circle cx="%s" cy="%s" r="%s" fill="%s"/><path d="M%s %s l%s %s l%s -%s" stroke="#fff" stroke-width="2" fill="none"/>' % (
                x + s / 2, y + s / 2, s / 2, col, x + s * .25, y + s * .5, s * .2, s * .2, s * .35, s * .4))
        elif st == "AMBER":
            self.add('<path d="M%s %s l%s %s h-%s z" fill="%s"/><rect x="%s" y="%s" width="2" height="%s" fill="#fff"/>' % (
                x + s / 2, y, s / 2, s, s, col, x + s / 2 - 1, y + s * .35, s * .35))
        elif st == "RED":
            self.add('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/><path d="M%s %s l%s %s m0 -%s l-%s %s" stroke="#fff" stroke-width="2"/>' % (
                x, y, s, s, col, x + 3, y + 3, s - 6, s - 6, s - 6, s - 6, s - 6))
        elif st == "GRAY":
            self.add('<path d="M%s %s l%s %s l-%s %s l-%s -%s z" fill="none" stroke="%s" stroke-width="2"/><text x="%s" y="%s" font-size="%s" fill="%s" text-anchor="middle">?</text>' % (
                x + s / 2, y, s / 2, s / 2, s / 2, s / 2, s / 2, s / 2, col, x + s / 2, y + s * .8, s * .8, col))
        else:
            self.add('<rect x="%s" y="%s" width="%s" height="%s" rx="4" fill="none" stroke="%s" stroke-width="2"/><text x="%s" y="%s" font-size="%s" font-weight="bold" fill="%s" text-anchor="middle">i</text>' % (
                x, y, s, s, col, x + s / 2, y + s * .82, s * .8, col))

    def panel(self, x, y, w, key, title, items, status_hint=None, width_chars=None):
        """items: list of (status|None, text). Returns height."""
        wc = width_chars or int((w - 44) / 7.4)
        h = 40
        rows = []
        for st, t in items:
            ls = wrap(t, wc)
            rows.append((st, ls))
            h += 19 * len(ls) + 5
        h += 8
        self.rect(x, y, w, h)
        self.add('<rect x="%s" y="%s" width="36" height="28" rx="6" fill="#0b2a4a"/>' % (x, y))
        self.text(x + 18, y + 20, key, 16, "bold", "#ffffff", "middle")
        self.text(x + 46, y + 20, title, 16, "bold")
        cy = y + 46
        for st, ls in rows:
            if st:
                self.icon(x + 10, cy - 12, st)
            for i, l in enumerate(ls):
                self.text(x + 30, cy, l, 14)
                cy += 19
            cy += 5
        return h


def _short_claim(c):
    return (c["status"], "[%s] %s" % (c["id"], c["statement"]))


def render_svg(obs, claims, secdec, freshness, generated_at, drops):
    fstat, freason = freshness
    by = {c["id"]: c for c in claims}
    W = 1600
    s = Svg()
    body = Svg()
    disp, dcol = disposition(claims)
    # ---- header (A)
    sha = obs.get("observed_sha") or "UNKNOWN"
    body.add('<rect x="0" y="0" width="%d" height="118" fill="#0b2a4a"/>' % W)
    body.text(30, 40, "HumanAIOS Operations - Systems Observatory E0", 28, "bold", "#ffffff")
    body.text(30, 68, "Evidence-grounded projection of the ACTUAL repository state. Authority effect: NONE. Visualization is not authority.", 15, "normal", "#d6e4f5")
    body.text(30, 92, "A  Repo %s | observed SHA %s | observed %s | generated %s" % (obs.get("source_repo"), sha[:12], obs.get("observed_at"), generated_at), 15, "bold", "#ffffff")
    body.text(30, 111, "Freshness: %s - %s" % (fstat, freason), 14, "bold", "#ffe08a" if fstat != "FRESH" else "#b7f0c4")
    # freshness badge shape+text
    fst = {"FRESH": "GREEN", "STALE": "AMBER", "UNKNOWN": "GRAY"}[fstat]
    body.rect(W - 330, 18, 300, 54, "#ffffff", "#ffffff")
    body.icon(W - 318, 33, fst, 22)
    body.text(W - 288, 41, "SNAPSHOT " + fstat, 18, "bold", STATUS_COLOR[fst])
    body.text(W - 288, 62, "see status badge for freshness limits", 12, "normal", "#57606a")
    y = 134
    # ---- B indicators
    c = ci_summary(obs)
    inds = [
        ("Exact-head CI", by["CI_HEAD"]["status"], ("%d failed / %d ok / %d skipped" % (c["failure"], c["success"], c["skipped"])) if c else "UNKNOWN"),
        ("Unresolved review threads", by["THREADS"]["status"], by["THREADS"]["statement"].split(": ", 1)[1].split(" (")[0] + (" (partial)" if "PARTIAL" in by["THREADS"]["statement"] else "")),
        ("Open PRs / issues", "BLUE", "%s PRs / %s issues" % (obs.get("prs_open", "UNKNOWN") if is_int(obs.get("prs_open")) else "UNKNOWN",
                                                           obs.get("issues_open", "UNKNOWN") if is_int(obs.get("issues_open")) else "UNKNOWN")),
        ("Verified outcomes (rungs 4-8)", "GRAY" if all(by[k]["status"] == "GRAY" for k in ("L_INDEP", "L_HUMAN", "L_DEPLOY", "L_BENEFIT", "L_NET")) else "AMBER",
         "%d of 5 demonstrated" % sum(by[k]["status"] == "GREEN" for k in ("L_INDEP", "L_HUMAN", "L_DEPLOY", "L_BENEFIT", "L_NET"))),
        ("Claims on HOLD / stale", "AMBER" if any(x["decision"] == "HOLD" or x["stale"] for x in claims) else "BLUE",
         "%d HOLD / %d stale of %d" % (sum(x["decision"] == "HOLD" for x in claims), sum(x["stale"] for x in claims), len(claims))),
        ("Disposition", dcol, disp.split(":")[0]),
    ]
    cw = (W - 60 - 5 * 14) / 6
    body.text(30, y + 14, "B  Executive summary - indicators carry a text label, shape and counts (no invented percentages)", 16, "bold")
    y += 26
    for i, (t, st, v) in enumerate(inds):
        x = 30 + i * (cw + 14)
        body.rect(x, y, cw, 92, "#ffffff", STATUS_COLOR[st], 2)
        body.icon(x + 10, y + 10, st, 16)
        body.text(x + 34, y + 23, t, 13, "bold")
        for k, l in enumerate(wrap(v, 30)[:2]):
            body.text(x + 12, y + 50 + 19 * k, l, 15, "bold", STATUS_COLOR[st])
        body.text(x + 12, y + 86, STATUS_LABEL[st], 11, "normal", "#57606a")
    y += 110
    # ---- D graph
    gh = 330
    body.rect(30, y, W - 60, gh)
    body.add('<rect x="30" y="%d" width="36" height="28" rx="6" fill="#0b2a4a"/>' % y)
    body.text(48, y + 20, "D", 16, "bold", "#ffffff", "middle")
    body.text(76, y + 20, "Architecture & dependency map - evidence chain, component graph (solid = observed in repo, dashed = proposed / not found)", 16, "bold")
    stages = [("Intention", "COMP_INTENT_OS"), ("Requirements", "ISSUES_OPEN"), ("Resources", "COMP_RESOURCE_MINER"),
              ("Tasks", "PRS_OPEN"), ("Implementation", "PRS_MERGED"), ("Tests", "CI_HEAD"), ("Findings", "FINDINGS"),
              ("Outcomes", "L_BENEFIT")]
    sw = (W - 60 - 40 - 7 * 26) / 8
    for i, (nm, cid) in enumerate(stages):
        x = 50 + i * (sw + 26)
        cc = by[cid]
        body.rect(x, y + 40, sw, 58, "#f6f8fa", STATUS_COLOR[cc["status"]], 2)
        body.icon(x + 6, y + 46, cc["status"], 13)
        body.text(x + 25, y + 58, nm, 14, "bold")
        brief = stage_brief(cid, cc, c, obs)
        body.text(x + 6, y + 80, brief[:int(sw / 6.6)], 12)
        if i < 7:
            body.add('<path d="M%s %s h20 m-6 -5 l6 5 l-6 5" stroke="#57606a" stroke-width="2" fill="none"/>' % (x + sw + 3, y + 69))
    # component graph
    names = ["INTENT-OS", "Resource Miner", "Resource Brokerage", "Resource utility", "On-Track Reflex", "ACAT",
             "Session Graph", "Witness", "SCVC", "Truth Maintenance", "Signal Router"]
    pos = {n: (50 + (i % 6) * 175, 150 + (i // 6) * 90) for i, n in enumerate(names)}
    cmap = {x.get("name"): x for x in obs.get("components", []) if isinstance(x, dict)}
    NW, NH = 165, 58
    for e in (obs.get("edges") if isinstance(obs.get("edges"), list) else []):
        if not isinstance(e, dict) or e.get("from") not in pos or e.get("to") not in pos:
            continue
        (x1, y1), (x2, y2) = pos[e["from"]], pos[e["to"]]
        observed = e.get("observed") is True and e.get("evidence_present") is True
        body.add('<path d="M%s %s L%s %s" stroke="%s" stroke-width="2.5"%s/>' % (
            x1 + NW / 2, y + y1 + NH / 2, x2 + NW / 2, y + y2 + NH / 2, "#1f2328" if observed else "#0b5cad",
            "" if observed else ' stroke-dasharray="7 5"'))
    for nm, (x, yy) in pos.items():
        cc = by.get("COMP_" + re.sub(r"[^A-Z0-9]+", "_", nm.upper()).strip("_"))
        st = cc["status"] if cc else "GRAY"
        lab = (cmap.get(nm) or {}).get("label", "UNKNOWN")
        body.rect(x, y + yy, NW, NH, "#ffffff", STATUS_COLOR[st], 2, dash=None if st != "GRAY" else "5 3")
        body.icon(x + 6, y + yy + 6, st, 13)
        body.text(x + 25, y + yy + 18, nm, 14, "bold")
        body.text(x + 8, y + yy + 36, lab, 12)
        body.text(x + 8, y + yy + 52, "present" if (cmap.get(nm) or {}).get("present") else "path NOT FOUND", 11, "normal", "#57606a")
    # loop on the right
    lx = 1110
    body.rect(lx, y + 120, 430, 190, "#f6f8fa", "#d0d7de", 1)
    body.text(lx + 12, y + 140, "Loop (a process, not a claim of operation)", 14, "bold")
    loop = ["Observe", "Identify gap", "Match resource", "Perform work", "Verify outcome", "Update evidence", "Reconsider next action"]
    for i, t in enumerate(loop):
        cx, cyy = lx + 12 + (i % 4) * 104, y + 158 + (i // 4) * 62
        body.rect(cx, cyy, 98, 40, "#ffffff", "#0b5cad", 1.5)
        for k, l in enumerate(wrap("%d %s" % (i + 1, t), 13)[:2]):
            body.text(cx + 5, cyy + 16 + 15 * k, l, 12)
        if i not in (3, 6):
            body.add('<path d="M%s %s h6 m-3 -3 l3 3 l-3 3" stroke="#0b5cad" stroke-width="1.5" fill="none"/>' % (cx + 99, cyy + 20))
    body.text(lx + 12, y + 290, "7 returns to 1; update only claims whose inputs changed.", 12)
    # legend
    body.add('<path d="M50 %d h40" stroke="#1f2328" stroke-width="2.5"/>' % (y + 322))
    body.text(96, y + 326, "observed (evidence file present)", 12)
    body.add('<path d="M330 %d h40" stroke="#0b5cad" stroke-width="2.5" stroke-dasharray="7 5"/>' % (y + 322))
    body.text(376, y + 326, "proposed / unverified relationship", 12)
    y += gh + 18
    # ---- three-column masonry panels
    colw = (W - 60 - 40) / 3
    cols = [30, 30 + colw + 20, 30 + 2 * (colw + 20)]
    cy = [y, y, y]

    def place(i, key, title, items):
        h = body.panel(cols[i], cy[i], colw, key, title, items)
        cy[i] += h + 16

    rp = obs.get("recent_prs") if isinstance(obs.get("recent_prs"), list) else []
    items = [_short_claim(by["PRS_MERGED"]), (None, "Most recently updated PRs (not a completion list):")]
    for r in rp[:6]:
        if isinstance(r, dict):
            items.append(("BLUE", "PR #%s [%s] %s" % (esc_plain(r.get("number")), esc_plain(r.get("state")), esc_plain(r.get("title"))[:80])))
    items.append((None, "Merged != verified outcome. Progress is shown as dated records only; no percentages."))
    place(0, "C", "Development / research progression", items)
    items = [_short_claim(by["CI_HEAD"])]
    if "CI_CONTRADICTION" in by:
        items.append(_short_claim(by["CI_CONTRADICTION"]))
    if c and c["failing"]:
        items.append(("RED", "Failing at exact head: " + "; ".join(c["failing"])))
    if c and c["stale_runs"]:
        items.append(("GRAY", "%d run(s) bound to another head: STALE, excluded" % c["stale_runs"]))
    items += [_short_claim(by["PRS_OPEN"]), _short_claim(by["ISSUES_OPEN"])]
    place(1, "E", "Repo & CI status", items)
    place(2, "F", "Measured progress & experimental results",
          [_short_claim(by[k]) for k in ("FINDINGS", "EXPERIMENTS", "TESTS_LOCAL")] +
          [("GRAY", "Experimental effect sizes / outcomes: UNKNOWN - none ingested by E0.")])
    miss = [c2 for c2 in claims if c2["id"].startswith("COMP_")]
    place(0, "G", "Existing resources vs missing requirements",
          [(c2["status"], c2["statement"]) for c2 in miss] + [("GRAY", "Missing: independent verification, human outcome measurement, workload data.")])
    hp = [("AMBER" if x["status"] == "AMBER" else x["status"], "[%s] %s" % (x["id"], x["statement"])) for x in claims
          if x["status"] in ("RED", "AMBER") and x["section"] in ("E", "H")]
    place(1, "H", "Open findings & corrective priorities", hp or [("BLUE", "No RED/AMBER findings in observed inputs.")])
    place(2, "I", "Human-required vs agent-actionable",
          [("BLUE", "HUMAN: decide on release blockers; independent verification; human acceptance; deployment authorization; README/public boundary review; enabling the update workflow."),
           ("BLUE", "AGENT (read-only): triage failing checks, summarise threads, regenerate this dashboard in dry-run, propose fixes as PRs."),
           ("GRAY", "Human workload hours: UNKNOWN.")])
    steps = recommendation(claims)
    place(0, "J", "Critical path to next verified outcome",
          [(None, "%d. %s" % (i + 1, t)) for i, t in enumerate(steps)])
    ladder = [(by[k]["status"], by[k]["statement"]) for k in ("L_IMPLEMENTED", "L_LOCAL", "L_HOSTED", "L_INDEP", "L_HUMAN", "L_DEPLOY", "L_BENEFIT", "L_NET")]
    place(1, "K", "Evidence limits & overall disposition", [(dcol, "DISPOSITION: " + disp)] + ladder)
    place(2, "L", "Primary recommendation",
          [(None, steps[0]), (None, "Authority effect NONE: this recommendation does not approve, merge or deploy anything."),
           (None, "Proposed README snippet is in the report only; README untouched; public/private boundary review required.")])
    y = max(cy)
    # ---- hook table
    body.text(30, y + 14, "Hook table - stale-claim events -> affected claims (reuses GitHub Actions events; nothing monitored by this graphic)", 16, "bold")
    y += 24
    rows = []
    for ev, trig, srcs in HOOKS:
        aff = ", ".join(sorted(x["id"] for x in claims if set(x["inputs"]) & set(srcs)))
        rows.append((ev, trig, wrap(aff, 98)[:3]))
    th = 26 + sum(16 * len(r[2]) + 6 for r in rows)
    body.rect(30, y, W - 60, th, "#ffffff")
    body.text(40, y + 18, "Event", 13, "bold")
    body.text(330, y + 18, "Source trigger", 13, "bold")
    body.text(760, y + 18, "Affected claims (recompute candidates; dependents added transitively)", 13, "bold")
    yy = y + 38
    for ev, trig, ls in rows:
        body.text(40, yy, ev, 13)
        body.text(330, yy, trig[:62], 12)
        for l in ls:
            body.text(760, yy, l, 12)
            yy += 16
        yy += 6
    y += th + 24
    # ---- recompute/reuse/hold row
    body.text(30, y + 14, "Per-section decision this run: " + "  ".join("%s=%s" % (k, v) for k, v in secdec.items()), 13, "bold")
    body.text(30, y + 36, "Update mechanism: DISABLED by default (workflow gated by OBSERVATORY_ENABLED; schedule and publish need explicit human authorization). "
              "Last valid snapshot is preserved on failure; see observatory-status.svg.", 13)
    body.text(30, y + 56, "Candidate README graphic only - public/private boundary review required. Restricted evidence keys dropped: %d." % drops, 13)
    H = y + 76
    s.add('<?xml version="1.0" encoding="UTF-8"?>')
    desc = ("Systems analysis of %s at SHA %s observed %s, generated %s. Freshness %s: %s. Disposition: %s. "
            "Authority effect NONE. Indicators: %s. Full text in OBSERVATORY_REPORT.md." % (
                obs.get("source_repo"), sha, obs.get("observed_at"), generated_at, fstat, freason, disp,
                "; ".join("%s %s %s" % (a, STATUS_LABEL[b], v) for a, b, v in inds)))
    s.add('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="100%%" preserveAspectRatio="xMidYMin meet" '
          'role="img" aria-labelledby="t d" font-family="DejaVu Sans, Arial, Helvetica, sans-serif">' % (W, H))
    s.add("<title id=\"t\">HumanAIOS Operations Systems Observatory E0 - %s</title>" % esc(sha[:12]))
    s.add('<desc id="d">%s</desc>' % esc(desc))
    s.add('<rect width="%d" height="%d" fill="#f6f8fa"/>' % (W, H))
    s.o.extend(body.o)
    s.add("</svg>")
    return "\n".join(s.o) + "\n"


def stage_brief(cid, cc, c, obs):
    if cid == "CI_HEAD":
        return ("%d failed @ exact head" % c["failure"]) if c and c["failure"] else cc["status"]
    if cid == "PRS_MERGED":
        return "%s merged PRs" % obs.get("prs_merged_total", "UNKNOWN") if is_int(obs.get("prs_merged_total")) else "UNKNOWN"
    if cid == "ISSUES_OPEN":
        return "%s open issues" % obs.get("issues_open", "UNKNOWN") if is_int(obs.get("issues_open")) else "UNKNOWN"
    if cid == "PRS_OPEN":
        return "%s open PRs" % obs.get("prs_open", "UNKNOWN") if is_int(obs.get("prs_open")) else "UNKNOWN"
    if cid == "FINDINGS":
        return "%d IDs (unverified)" % len(obs["findings_ids"]) if isinstance(obs.get("findings_ids"), list) else "UNKNOWN"
    if cid == "L_BENEFIT":
        return "UNKNOWN (not measured)"
    return cc["statement"].split(": ", 1)[-1].split(" - ")[0].lower()


def esc_plain(v):
    return re.sub(r"[\r\n\t]+", " ", "" if v is None else str(v))


# ------------------------------------------------------------------ report + manifest
def render_report(obs, claims, secdec, freshness, generated_at, drops, measures):
    fstat, freason = freshness
    disp, _ = disposition(claims)
    by = {c["id"]: c for c in claims}
    L = []
    A = L.append
    A("# HumanAIOS Operations - Systems Observatory E0 report")
    A("")
    A("> Authority effect: **NONE**. Visualization is not authority. Candidate README graphic only; README is untouched.")
    A("")
    A("## A. Identity and snapshot")
    A("")
    A("- Source repository: `%s`" % esc_plain(obs.get("source_repo")))
    A("- Observed source revision: `%s`" % esc_plain(obs.get("observed_sha")))
    A("- Observation timestamp: `%s`" % esc_plain(obs.get("observed_at")))
    A("- Generation timestamp: `%s`" % generated_at)
    A("- Freshness: **%s** - %s" % (fstat, freason))
    A("- Disposition: **%s**" % disp)
    A("")
    A("## Claims (evidence map)")
    A("")
    A("Status: GREEN verified-in-scope, AMBER partial/awaiting, RED failure/blocker, GRAY unknown/not run, BLUE informational. Decision: RECOMPUTE / VALIDATED_REUSE / HOLD.")
    A("")
    A("| ID | Sec | Status | Decision | Claim | Ref | Revision | Observed | Class | Verification | Depends on | Uncertainty |")
    A("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for c in claims:
        cell = lambda v: esc_plain(v).replace("|", "\\|")
        A("| %s | %s | %s%s | %s%s | %s | `%s` | `%s` | %s | %s | %s | %s | %s |" % (
            c["id"], c["section"], c["status"], " (STALE)" if c["stale"] else "", c["decision"],
            " - " + cell(c["hold_reason"]) if c["hold_reason"] else "", cell(c["statement"]), cell(c["ref"]),
            c["revision"][:12], c["observed_at"], c["classification"], c["verification"], ", ".join(c["depends_on"]) or "-",
            cell(c["uncertainty"]) or "-"))
    A("")
    A("## Truth ladder (never promoted silently)")
    A("")
    for k in ("L_IMPLEMENTED", "L_LOCAL", "L_HOSTED", "L_INDEP", "L_HUMAN", "L_DEPLOY", "L_BENEFIT", "L_NET"):
        A("- %s: %s" % (by[k]["status"], esc_plain(by[k]["statement"])))
    A("")
    A("## Hook table (stale-claim events)")
    A("")
    A("| Event | Source trigger | Affected claims |")
    A("|---|---|---|")
    for ev, trig, srcs in HOOKS:
        A("| %s | %s | %s |" % (ev, trig, ", ".join(sorted(x["id"] for x in claims if set(x["inputs"]) & set(srcs)))))
    A("")
    A("## Recompute / reuse / HOLD per section (this run)")
    A("")
    for k, v in secdec.items():
        A("- %s %s: %s" % (k, SECTIONS[k], v))
    A("")
    A("## Recommendation")
    A("")
    for i, t in enumerate(recommendation(claims)):
        A("%d. %s" % (i + 1, esc_plain(t)))
    A("")
    A("## Measurements (this run; UNKNOWN where unmeasured)")
    A("")
    for k, v in measures.items():
        A("- %s: %s" % (k, v))
    A("- Restricted observation keys dropped before output: %d" % drops)
    A("")
    return "\n".join(L) + "\n"


def default_measures(claims, obs):
    return {"source records inspected": "%s check runs, %s issues, %s PRs (counts)" % (
        len((obs.get("ci") or {}).get("check_runs", [])) if isinstance(obs.get("ci"), dict) and isinstance(obs["ci"].get("check_runs"), list) else "UNKNOWN",
        obs.get("issues_open", "UNKNOWN"), obs.get("prs_open", "UNKNOWN")),
        "claims": len(claims),
        "claims independently supported": "0 (no independent verification ingested)",
        "stale claims detected": sum(c["stale"] for c in claims),
        "contradictions preserved": sum(c["classification"] == "CONFLICTING_EVIDENCE" or c["hold_reason"] == "conflicting evidence" for c in claims),
        "HOLD claims": sum(c["decision"] == "HOLD" for c in claims),
        "human usefulness": "UNKNOWN (not measured yet)"}


def build_outputs(obs_raw, generated_at, prev_manifest=None, affected=None, measures=None):
    obs, drops = sanitize_observation(obs_raw)
    fresh = compute_freshness(obs, generated_at)
    claims = apply_dependency_holds(build_claims(obs, fresh))
    decide(claims, prev_manifest, affected)
    secdec = section_decisions(claims)
    ms = measures if measures is not None else default_measures(claims, obs)
    svg = render_svg(obs, claims, secdec, fresh, generated_at, drops)
    report = render_report(obs, claims, secdec, fresh, generated_at, drops, ms)
    input_hash = sha256(canon(obs))
    manifest = {"schema": SCHEMA, "tool_version": TOOL_VERSION, "authority_effect": "NONE",
                "source_repo": obs.get("source_repo"), "observed_sha": obs.get("observed_sha"),
                "observed_at": obs.get("observed_at"), "generated_at": generated_at,
                "freshness": {"status": fresh[0], "reason": fresh[1]}, "disposition": disposition(claims)[0],
                "input_hash": input_hash, "idempotency_key": sha256("%s:%s" % (obs.get("observed_sha"), input_hash)),
                "section_decisions": secdec, "restricted_keys_dropped": drops, "measurements": ms, "claims": claims}
    text = {"operations-observatory.svg": svg, "OBSERVATORY_REPORT.md": report}
    mtxt = json.dumps(manifest, indent=1, sort_keys=True) + "\n"
    text["observatory-manifest.json"] = mtxt
    # change-detection hash: generation time and input-identity fields are excluded so a no-op refresh stays a no-op
    core = {k: v for k, v in manifest.items() if k not in ("generated_at", "input_hash", "idempotency_key", "content_hash",
                                                           "section_decisions", "measurements")}
    core["claims"] = [{k: v for k, v in c.items() if k != "decision"} for c in manifest["claims"]]
    svg_h = re.sub(r"<text[^>]*>Per-section decision[^<]*</text>", "", text["operations-observatory.svg"])
    rep_h = re.sub(r"## Recompute / reuse / HOLD per section.*?(?=\n## )", "", text["OBSERVATORY_REPORT.md"], flags=re.S)
    rep_h = re.sub(r"\| (\S+) \| (\w) \| (\w+)( \(STALE\))? \| (RECOMPUTE|VALIDATED_REUSE|HOLD)", r"| \1 | \2 | \3\4 |", rep_h)
    rep_h = rep_h.split("## Measurements")[0]
    content_hash = sha256(svg_h.replace(generated_at, PLACEHOLDER) + rep_h.replace(generated_at, PLACEHOLDER) + canon(core))
    manifest["content_hash"] = content_hash
    text["observatory-manifest.json"] = json.dumps(manifest, indent=1, sort_keys=True) + "\n"
    return text, manifest


# ------------------------------------------------------------------ validation (step d)
REQUIRED_CLAIM_FIELDS = ("id", "section", "statement", "status", "source_repo", "ref", "revision", "observed_at",
                         "classification", "verification", "depends_on", "uncertainty", "decision")


def validate_outputs(text, manifest):
    """Return list of problems; empty means publishable inside the public-safe boundary."""
    import xml.dom.minidom as md
    p = []
    if not (isinstance(manifest.get("observed_sha"), str) and SHA_RE.match(manifest["observed_sha"])):
        p.append("observed_sha missing or malformed")
    for c in manifest.get("claims", []):
        for f in REQUIRED_CLAIM_FIELDS:
            if f not in c:
                p.append("claim %s lacks %s" % (c.get("id"), f))
        if c.get("status") not in STATUSES:
            p.append("claim %s bad status" % c.get("id"))
        if c.get("status") == "GREEN" and (c.get("stale") or c.get("hold_reason")):
            p.append("claim %s GREEN while stale/held" % c.get("id"))
    by = {c["id"]: c for c in manifest.get("claims", [])}
    greens = [k for k in ("L_IMPLEMENTED", "L_LOCAL", "L_HOSTED", "L_INDEP", "L_HUMAN", "L_DEPLOY", "L_BENEFIT", "L_NET")
              if by.get(k, {}).get("status") == "GREEN"]
    order = ["L_LOCAL", "L_HOSTED", "L_INDEP", "L_HUMAN", "L_DEPLOY", "L_BENEFIT", "L_NET"]
    seen_gap = False
    for k in order:
        if by.get(k, {}).get("status") != "GREEN":
            seen_gap = True
        elif seen_gap:
            p.append("truth ladder promoted past non-green rung at %s" % k)
    if manifest.get("freshness", {}).get("status") == "STALE" and by.get("CI_HEAD", {}).get("status") == "GREEN":
        p.append("stale snapshot shows green CI")
    svg = text["operations-observatory.svg"]
    try:
        md.parseString(svg.encode("utf-8"))
    except Exception as e:  # noqa: BLE001
        p.append("SVG not well-formed: %s" % e)
    else:
        ok_tags = {"svg", "title", "desc", "rect", "text", "path", "circle"}
        stack = [md.parseString(svg.encode("utf-8")).documentElement]
        while stack:
            el = stack.pop()
            if el.nodeName not in ok_tags:
                p.append("unsafe SVG element <%s>" % el.nodeName)
            for i in range(el.attributes.length):
                a = el.attributes.item(i)
                if a.name.lower().startswith("on") or "href" in a.name.lower() or a.name.lower() in ("src", "style") \
                        or re.search(r"javascript:|https?://|url\(", a.value, re.I) and a.name != "xmlns":
                    p.append("unsafe SVG attribute %s" % a.name)
            stack.extend(c for c in el.childNodes if c.nodeType == c.ELEMENT_NODE)
    for f, t in text.items():
        if SECRET_RE.search(t):
            p.append("secret-like token in %s" % f)
    return p


# ------------------------------------------------------------------ event pipeline
def classify_event(ev):
    """(a) identify changed source. Returns (kind, detail). kind: OK / IGNORE / HOLD."""
    if not isinstance(ev, dict) or not isinstance(ev.get("name"), str) or ev["name"] not in EVENT_SOURCES:
        return "HOLD", "malformed or unknown event payload"
    if "sha" in ev and ev["sha"] is not None and not (isinstance(ev["sha"], str) and SHA_RE.match(ev["sha"])):
        return "HOLD", "malformed event sha"
    paths = ev.get("paths")
    if paths is not None and not (isinstance(paths, list) and all(isinstance(x, str) for x in paths)):
        return "HOLD", "malformed event paths"
    actor = ev.get("actor") or ""
    if ev["name"] == "push" and paths and all(x.startswith(OWN_OUTPUT_PREFIX) for x in paths):
        return "IGNORE", "own-output path event"
    if ev["name"] in ("push", "workflow_run") and isinstance(actor, str) and actor.endswith("[bot]") and \
            ev.get("is_own_output") is True:
        return "IGNORE", "own bot output"
    if isinstance(ev.get("message"), str) and "[skip ci]" in ev["message"] and ev["name"] == "push":
        return "IGNORE", "[skip ci] marker"
    srcs = list(EVENT_SOURCES[ev["name"]])
    if ev["name"] == "push" and paths:
        refined = {"source_revision", "ci"}
        for x in paths:
            for pre, key in PATH_SOURCES:
                if x.startswith(pre) or x == pre:
                    refined.add(key)
        srcs = sorted(refined)
    return "OK", srcs


def affected_claims(claims, sources):
    seed = {c["id"] for c in claims if set(c["inputs"]) & set(sources)}
    out = set(seed)
    changed = True
    while changed:
        changed = False
        for c in claims:
            if c["id"] not in out and set(c["depends_on"]) & out:
                out.add(c["id"])
                changed = True
    return out


def read_snapshot(dirpath):
    try:
        with open(os.path.join(dirpath, "observatory-manifest.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def run_pipeline(obs_raw, event, snapshot_dir, out_dir, generated_at, publish=False):
    """Steps a-f. Never modifies snapshot_dir unless publish=True AND validation passed AND content changed."""
    t0 = time.perf_counter()
    kind, detail = classify_event(event)
    res = {"event": event.get("name") if isinstance(event, dict) else None, "published": False}
    if kind == "HOLD":
        res.update(action="HOLD_MALFORMED_EVENT", reason=detail)
        return res
    if kind == "IGNORE":
        res.update(action="IGNORED_OWN_OUTPUT", reason=detail)
        return res
    prev = read_snapshot(snapshot_dir)
    try:
        obs, _ = sanitize_observation(obs_raw)
        ikey = sha256("%s:%s" % (obs.get("observed_sha"), sha256(canon(obs))))
        if prev and prev.get("idempotency_key") == ikey and prev.get("freshness", {}).get("status") == "FRESH" \
                and compute_freshness(obs, generated_at)[0] == "FRESH":
            res.update(action="NOOP_DUPLICATE", reason="idempotency key (source SHA + input hash) already processed")
            return res
        # untouched claims may be reused only if the previous snapshot exists; affected ones are recomputed
        pre_text, pre_manifest = build_outputs(obs_raw, generated_at, None)
        aff = affected_claims(pre_manifest["claims"], detail)
        text, manifest = build_outputs(obs_raw, generated_at, prev, aff)
        problems = validate_outputs(text, manifest)
        if problems:
            res.update(action="FAILED_PRESERVED", reason="validation failed", failure_class="VALIDATION", problems=problems[:10])
            return res
        res.update(sources=detail, affected_claims=sorted(aff),
                   decisions={c["id"]: c["decision"] for c in manifest["claims"]})
        if prev and prev.get("content_hash") == manifest["content_hash"]:
            res.update(action="NOOP_UNCHANGED", reason="content hash (generation time excluded) unchanged; no commit")
            return res
        os.makedirs(out_dir, exist_ok=True)
        targets = [out_dir] + ([snapshot_dir] if publish else [])
        for d in targets:
            os.makedirs(d, exist_ok=True)
            for f in SNAPSHOT_FILES:
                tmp = os.path.join(d, f + ".tmp")
                with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(text[f])
                os.replace(tmp, os.path.join(d, f))
        res.update(action="PUBLISHED" if publish else "DRY_RUN_WRITTEN", published=bool(publish),
                   elapsed_s=round(time.perf_counter() - t0, 4))
        return res
    except Exception as e:  # noqa: BLE001 - failure must preserve last valid snapshot
        res.update(action="FAILED_PRESERVED", reason="%s" % type(e).__name__, failure_class="GENERATOR")
        return res


# ------------------------------------------------------------------ collect (read-only)
def _gh(*args):
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def collect(repo, root, out_path):
    sha = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    head = _gh("api", "repos/%s/commits/main" % repo, "-q", ".sha").strip()
    runs = [json.loads(l) for l in _gh("api", "repos/%s/commits/%s/check-runs" % (repo, sha), "--paginate", "-q",
                                       ".check_runs[]|{name,status,conclusion,head_sha}").splitlines() if l.strip()]
    st = json.loads(_gh("api", "repos/%s/commits/%s/status" % (repo, sha)))
    owner, name = repo.split("/")
    q = ("query{repository(owner:\"%s\",name:\"%s\"){issues(states:OPEN){totalCount} pullRequests(states:OPEN){totalCount} "
         "merged:pullRequests(states:MERGED){totalCount} open:pullRequests(states:OPEN,first:100){nodes{number isDraft "
         "reviewThreads(first:100){nodes{isResolved isOutdated}}}} recent:pullRequests(first:6,orderBy:{field:UPDATED_AT,direction:DESC})"
         "{nodes{number title state isDraft}}}}" % (owner, name))
    r = json.loads(_gh("api", "graphql", "-f", "query=" + q))["data"]["repository"]
    unresolved, prs = 0, []
    for n in r["open"]["nodes"]:
        u = sum(1 for t in n["reviewThreads"]["nodes"] if not t["isResolved"])
        unresolved += u
        if u:
            prs.append(n["number"])
    ex = lambda p: os.path.exists(os.path.join(root, p))
    wf = sorted(os.listdir(os.path.join(root, ".github/workflows")))
    comps = [
        ("INTENT-OS", "native implementation", "tools/intent_graph_v1_0.py", "Graph/board tooling present; runtime operation not verified here."),
        ("Resource Miner", "native implementation", "humanaios-funding-pipeline/resource-miner/resource_miner/miner.py", "Scan workflow failed on observed head (see CI)."),
        ("Resource Brokerage", "synthetic demonstration", "humanaios-funding-pipeline/resource-miner/resource_miner/broker.py", "FLTA IBI replay is synthetic (flta-ibi-broker-replay.yml)."),
        ("Session Graph", "native implementation", "tools/state_continuity_verification_v0_1.py", "Structural adapter only; does not authenticate."),
        ("Truth Maintenance", "proposed integration", "TRUTH_MAINTENANCE_NOT_FOUND", "No component by this name found. claim_state_machine.py is adjacent; not asserted equivalent."),
        ("Signal Router", "proposed integration", "SIGNAL_ROUTER_NOT_FOUND", "Only a docs mention (docs/AI_CONTEXT_API_PATH_A.md, #640); no code found."),
        ("On-Track Reflex", "native implementation", ".github/workflows/on-track-reflex-observe.yml", "Advisory observer; operational verification not assessed here."),
        ("Witness", "native implementation", "tools/witness_framework.py", "Contract in WITNESS_SERVICE_CONTRACT.md."),
        ("SCVC", "native implementation", ".github/workflows/scvc-milestone-witness.yml", "docs/RUNNING.md (2026-11-26) says its timer is switched off; current state UNKNOWN."),
        ("ACAT", "native implementation", "agent_coordination/acat_loop.py", "Self-report revision is not demonstrated improvement."),
        ("Resource utility", "native implementation", "humanaios-funding-pipeline/resource-miner/resource_miner/resource_utility.py", "Measured human workload/benefit: UNKNOWN."),
    ]
    components = [{"name": n, "label": l, "path": p, "present": ex(p), "note": note} for n, l, p, note in comps]
    E = [("INTENT-OS", "Resource Miner", "humanaios-funding-pipeline/resource-miner/tests/test_intent_os_project_observatory_bridge.py"),
         ("Resource Miner", "Resource Brokerage", ".github/workflows/flta-ibi-broker-replay.yml"),
         ("Resource Miner", "On-Track Reflex", ".github/workflows/on-track-reflex-observe.yml"),
         ("Witness", "Session Graph", "tools/state_continuity_verification_v0_1.py"),
         ("SCVC", "Witness", ".github/workflows/scvc-milestone-witness.yml"),
         ("ACAT", "On-Track Reflex", None), ("Signal Router", "Session Graph", None), ("Truth Maintenance", "Witness", None),
         ("Resource Brokerage", "Resource utility", None)]
    edges = [{"from": a, "to": b, "evidence_path": p, "observed": p is not None, "evidence_present": bool(p and ex(p))} for a, b, p in E]
    reg = open(os.path.join(root, "REGISTERED.md"), encoding="utf-8").read()
    obs = {"schema": "humanaios-observatory-observation/v1", "source_repo": repo, "observed_sha": sha, "observed_at": now_iso(),
           "head_sha_at_observation": head, "ci": {"check_runs": runs, "combined_status": {"state": st["state"], "head_sha": st["sha"]}},
           "issues_open": r["issues"]["totalCount"], "prs_open": r["pullRequests"]["totalCount"],
           "prs_merged_total": r["merged"]["totalCount"],
           "review_threads": {"unresolved": unresolved, "prs_with_unresolved": prs, "prs_scanned": len(r["open"]["nodes"])},
           "authorization": {"revoked": []}, "components": components, "edges": edges,
           "findings_ids": sorted(set(re.findall(r"\b(?:F|H|IC)-\d+\b", reg))),
           "experiments_dirs": len([d for d in os.listdir(os.path.join(root, "experiments")) if os.path.isdir(os.path.join(root, "experiments", d))]),
           "workflow_files": len(wf), "recent_prs": r["recent"]["nodes"]}
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(obs, f, indent=1, sort_keys=True)
        f.write("\n")
    return obs


# ------------------------------------------------------------------ CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect")
    c.add_argument("--repo", default="humanaios-ui/operations")
    c.add_argument("--repo-root", default=".")
    c.add_argument("--out", required=True)
    b = sub.add_parser("build")
    b.add_argument("--input", required=True)
    b.add_argument("--out-dir", required=True)
    b.add_argument("--generated-at", default=None)
    r = sub.add_parser("run")
    r.add_argument("--input", required=True)
    r.add_argument("--event", required=True)
    r.add_argument("--snapshot-dir", default="docs/observatory")
    r.add_argument("--out-dir", default="build/observatory")
    r.add_argument("--generated-at", default=None)
    r.add_argument("--publish", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "collect":
        collect(a.repo, a.repo_root, a.out)
        return 0
    with open(a.input, encoding="utf-8") as f:
        obs = json.load(f)
    gen = a.generated_at or now_iso()
    if a.cmd == "build":
        t0 = time.perf_counter()
        text, manifest = build_outputs(obs, gen)
        probs = validate_outputs(text, manifest)
        if probs:
            print("VALIDATION FAILED:", probs, file=sys.stderr)
            return 2
        os.makedirs(a.out_dir, exist_ok=True)
        for fn in SNAPSHOT_FILES:
            with open(os.path.join(a.out_dir, fn), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text[fn])
        print(json.dumps({"action": "BUILT", "elapsed_s": round(time.perf_counter() - t0, 4)}))
        return 0
    try:
        with open(a.event, encoding="utf-8") as f:
            ev = json.load(f)
    except (OSError, ValueError):
        ev = None
    res = run_pipeline(obs, ev, a.snapshot_dir, a.out_dir, gen, a.publish)
    print(json.dumps(res, sort_keys=True))
    return 3 if res["action"].startswith("FAILED") else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Document review state — record a review, and report which documents a STATE puts in the queue.

Q-STATE-CLOSURE-01: a state, not a clock, closes the work. Clocks may measure;
they do not create an obligation. This tool used to derive `review_due` from a
per-status interval and report documents as late once the calendar passed
that date — an obligation created by the calendar rather than by anything
happening to the document (TEMPORAL_CONTROL_AUDIT.md, document-control
finding). That machinery is retired: no `review_due`, no `review_policy`, no
`review_baseline`, no `review_interval_days`, no interval arithmetic.

A controlled document needs review when one of these STATES holds:

  NEVER_REVIEWED        no `last_reviewed` is recorded.
  CHANGED_SINCE_REVIEW  the canonical file's sha256 differs from the
                        `reviewed_sha256` recorded with the review. Computable
                        only for `canonical_repo: "operations"` with the file
                        present in this checkout.
  UNHASHED              reviewed, but the review recorded no `reviewed_sha256`,
                        so there is no baseline to compare against. Absence of
                        a baseline is itself a state; one `--record` clears it.

Reported as information, not as review obligations:

  DRIFT_UNKNOWN reviewed with a hash, but the file lives in another repo
                (or is absent here), so drift is not checkable from this
                checkout. No obligation is invented for it.
  UNOWNED       no `owner`.

The one date that can order the queue is an externally imposed
`regulatory_deadline` with a named `regulatory_basis` (the REGULATORY_EXTERNAL
class in TEMPORAL_DISSOLUTION_POLICY.md). Those sort first.

  --record   a review HAPPENED: stamps last_reviewed, reviewed_by and, when the
             file is in this checkout, reviewed_sha256 of the file as it stands
             at the moment --record runs.
  --queue    the review state of every document, bucketed.
  --pull     the documents a state puts in the queue, ordered: regulatory
             deadline first, then CHANGED_SINCE_REVIEW, then NEVER_REVIEWED,
             then doc_id. No dates, no lateness figures. Prints; writes nothing.
  --check    CI mode: refuses the retired calendar fields and malformed review
             records (exit 1 otherwise). Derives no date.

Usage:
  python3 .doc-control/review.py --queue
  python3 .doc-control/review.py --record HAIOS-GOV-001 --by Night
  python3 .doc-control/review.py --pull --limit 10
  python3 .doc-control/review.py --check
  python3 .doc-control/review.py --smoke-test

Deps: PyYAML. No network. Writes document-registry.yaml only under --record.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import os
import re
import sys
from typing import Callable, Optional

try:
    import yaml
except ImportError:  # pragma: no cover - CI installs it
    print("::error::PyYAML not installed (pip install pyyaml)")
    sys.exit(2)

TOOL_NAME = "doc_review_scheduler"
TOOL_VERSION = "1.0.0"
TOOL_CATEGORY = "governance_tool"
TOOL_ZONE = 1

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strict_yaml  # noqa: E402  (same directory; keeps one strict loader, not three)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "document-registry.yaml")
RULING = "Q-STATE-CLOSURE-01"

# This checkout. A file canonical to a sibling repo cannot be hashed from here.
THIS_REPO = "operations"
# A document that is obsolete on purpose is not reviewed.
NO_REVIEW = {"superseded", "retired"}

# Calendar fields retired by Q-STATE-CLOSURE-01. Their presence fails --check:
# leaving one in place would let a later edit revive a date-driven obligation.
RETIRED_TOP_FIELDS = ("review_policy", "review_baseline")
RETIRED_DOC_FIELDS = ("review_due", "review_interval_days")

NEVER_REVIEWED = "NEVER_REVIEWED"
CHANGED_SINCE_REVIEW = "CHANGED_SINCE_REVIEW"
CURRENT = "CURRENT"
UNHASHED = "UNHASHED"
DRIFT_UNKNOWN = "DRIFT_UNKNOWN"
# Queue order after the regulatory deadline: a reviewed file that changed is
# ahead of one with no review, because the change is a known, specific event.
REASON_RANK = {CHANGED_SINCE_REVIEW: 0, NEVER_REVIEWED: 1, UNHASHED: 2, DRIFT_UNKNOWN: 3}

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def as_date(value: object) -> datetime.date | None:
    if isinstance(value, datetime.date):
        return value
    if isinstance(value, str):
        try:
            return datetime.date.fromisoformat(value.strip())
        except ValueError:
            return None
    return None


def local_path(doc: dict, root: str = ROOT) -> str | None:
    """The canonical file inside this checkout, or None when it cannot be resolved here.

    The registry is hand-edited, so the path is untrusted: an absolute or `../`
    path is refused rather than hashed, the same containment validate.py rule 6
    applies.
    """
    if doc.get("canonical_repo") != THIS_REPO:
        return None
    path = doc.get("canonical_path")
    if not isinstance(path, str) or not path or os.path.isabs(path) or "\\" in path:
        return None
    real_root = os.path.realpath(root)
    full = os.path.realpath(os.path.join(root, path))
    if not full.startswith(real_root + os.sep) or not os.path.isfile(full):
        return None
    return full


def file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sibling_path(doc: dict, root: str = ROOT) -> str | None:
    """The canonical file in a sibling checkout (`<root>/../<repo>/<path>`), or None.

    Same layout scripts/drift_monitor.py resolves. Contained to that sibling
    checkout: an absolute or `../` path is refused.
    """
    repo, path = doc.get("canonical_repo"), doc.get("canonical_path")
    if not isinstance(repo, str) or not re.fullmatch(r"[A-Za-z0-9._-]+", repo) or repo in (".", ".."):
        return None
    if not isinstance(path, str) or not path or os.path.isabs(path) or "\\" in path:
        return None
    base = os.path.realpath(os.path.join(os.path.dirname(os.path.realpath(root)), repo))
    full = os.path.realpath(os.path.join(base, path))
    if not full.startswith(base + os.sep) or not os.path.isfile(full):
        return None
    return full


def local_sha256(doc: dict, root: str = ROOT) -> str | None:
    """sha256 of the canonical file as it stands, or None when not checkable here."""
    path = local_path(doc, root)
    return file_sha256(path) if path else None


def review_state(doc: dict, current_hash: Optional[str]) -> str:
    """The document's review state, from its record and the file's current hash.

    `current_hash` is passed in, not read here, so this stays a pure function.
    """
    if not doc.get("last_reviewed"):
        return NEVER_REVIEWED
    recorded = doc.get("reviewed_sha256")
    if not recorded:
        return UNHASHED
    if current_hash is None:
        return DRIFT_UNKNOWN
    return CURRENT if str(recorded) == current_hash else CHANGED_SINCE_REVIEW


def load() -> dict:
    """Parse the registry strictly: a duplicate key must not silently win."""
    if not os.path.exists(REGISTRY):
        print(f"::error::missing {os.path.relpath(REGISTRY, ROOT)}")
        sys.exit(1)
    try:
        return strict_yaml.load_registry(REGISTRY)
    except yaml.YAMLError as exc:
        print(f"::error::document-registry.yaml does not parse: "
              f"{str(exc).splitlines()[-1].strip()}")
        sys.exit(1)


def triage(reg: dict, today: datetime.date,
           hash_of: Callable[[dict], Optional[str]] = local_sha256) -> dict:
    """Classify every document by review STATE.

    Pure apart from `hash_of`, which reads the current file hash and is
    injectable so tests (and callers) control it. `today` is used only for the
    `generated` stamp — a measurement, not an input to any classification.
    """
    rows = []
    for d in reg.get("documents") or []:
        status = d.get("status")
        if status in NO_REVIEW:
            continue
        state = review_state(d, hash_of(d) if d.get("reviewed_sha256") else None)
        deadline = as_date(d.get("regulatory_deadline"))
        last = as_date(d.get("last_reviewed"))
        rows.append({
            "doc_id": d.get("doc_id"),
            "title": d.get("title"),
            "area": d.get("area"),
            "repo": d.get("canonical_repo"),
            "path": d.get("canonical_path"),
            "status": status,
            "owner": d.get("owner"),
            "last_reviewed": last.isoformat() if last else None,
            "reviewed_by": d.get("reviewed_by"),
            "state": state,
            "regulatory_deadline": deadline.isoformat() if deadline else None,
            "regulatory_basis": d.get("regulatory_basis"),
        })

    def queued(r: dict) -> bool:
        # A state puts a document in the queue. An externally imposed deadline
        # keeps it there until a review is on record against an unchanged file.
        if r["state"] in (CHANGED_SINCE_REVIEW, NEVER_REVIEWED, UNHASHED):
            return True
        return bool(r["regulatory_deadline"]) and r["state"] != CURRENT

    needs = [{**r, "reason": r["state"]} for r in rows if queued(r)]
    needs.sort(key=lambda r: (
        r["regulatory_deadline"] is None,
        r["regulatory_deadline"] or "",
        REASON_RANK.get(r["reason"], 9),
        str(r["doc_id"]),
    ))
    return {
        "generated": today.isoformat(),
        "total": len(rows),
        "needs_review": needs,
        "changed_since_review": [r for r in rows if r["state"] == CHANGED_SINCE_REVIEW],
        "never_reviewed": [r for r in rows if r["state"] == NEVER_REVIEWED],
        "unhashed": [r for r in rows if r["state"] == UNHASHED],
        "drift_unknown": [r for r in rows if r["state"] == DRIFT_UNKNOWN],
        "current": [r for r in rows if r["state"] == CURRENT],
        "unowned": [r for r in rows if not r["owner"]],
        "rows": rows,
    }


def pull_order(reg: dict, today: datetime.date,
               hash_of: Callable[[dict], Optional[str]] = local_sha256) -> list[dict]:
    """The queue in pull order: regulatory deadline, CHANGED_SINCE_REVIEW, NEVER_REVIEWED, UNHASHED, doc_id."""
    return triage(reg, today, hash_of)["needs_review"]


def cmd_queue(reg: dict, today: datetime.date) -> int:
    t = triage(reg, today)
    print(f"Document review state — {t['generated']}")
    print(f"  {t['total']} documents under review control · {len(t['needs_review'])} need review "
          f"({len(t['changed_since_review'])} changed since review, "
          f"{len(t['never_reviewed'])} with no recorded review, "
          f"{len(t['unhashed'])} reviewed with no baseline hash)")
    print(f"  {len(t['current'])} reviewed and unchanged · "
          f"{len(t['drift_unknown'])} drift not checkable here · "
          f"{len(t['unowned'])} unowned")
    sections = (
        ("Changed since review", t["changed_since_review"]),
        ("No recorded review", t["never_reviewed"]),
        ("Reviewed, no baseline hash", t["unhashed"]),
        ("Reviewed, drift not checkable from this checkout", t["drift_unknown"]),
    )
    for heading, rows in sections:
        if not rows:
            continue
        print(f"\n{heading} — {len(rows)}:")
        for r in sorted(rows, key=lambda x: str(x["doc_id"])):
            owner = r["owner"] or "UNOWNED"
            print(f"    {r['doc_id']:<16} {owner:<10} {r['status']:<9} "
                  f"{r['repo']}/{r['path']}")
    print("\nRecord a review with:\n"
          "  python3 .doc-control/review.py --record <DOC_ID> --by <reviewer> "
          "[--sha256 <hash> for a repo not checked out beside this one]")
    return 0


def cmd_pull(reg: dict, today: datetime.date, limit: int) -> int:
    """Show the next N documents to review, in queue order. No dates, no end date."""
    rows = pull_order(reg, today)
    if not rows:
        print("No document is in a state that needs review — the queue is empty.")
        return 0
    regulated = [r for r in rows if r["regulatory_deadline"]]
    print(f"Review queue — {len(rows)} document(s) in a state that needs review.")
    print("Order: externally imposed regulatory deadline, then changed since review, "
          "then no recorded review, then no baseline hash, then doc_id. Work the head when there is capacity.")
    if regulated:
        print(f"\n{len(regulated)} carry an externally imposed deadline and sort first.")
    print(f"\nNext {min(limit, len(rows))}:\n")
    print("| # | doc_id | reason | owner | status | canonical path | regulatory deadline |")
    print("|---|---|---|---|---|---|---|")
    for i, r in enumerate(rows[:limit], 1):
        print(f"| {i} | {r['doc_id']} | {r['reason']} | {r['owner'] or '—'} | "
              f"{r['status']} | `{r['repo']}/{r['path']}` | "
              f"{r['regulatory_deadline'] or '—'} |")
    if len(rows) > limit:
        print(f"\n…and {len(rows) - limit} behind them. Raise --limit to see more; "
              f"the order does not change.")
    print("\nClear the head with:\n"
          "  python3 .doc-control/review.py --record <DOC_ID> --by <reviewer> "
          "[--sha256 <hash> for a repo not checked out beside this one]")
    return 0


def check_errors(reg: dict, today: datetime.date) -> list[str]:
    """Every --check violation, as messages. Derives no date."""
    errors = []
    for field in RETIRED_TOP_FIELDS:
        if field in reg:
            errors.append(f"registry carries `{field}:` — retired by {RULING}: review is "
                          f"triggered by state (no recorded review, or the file changed "
                          f"since its recorded review), not by a calendar interval")
    for d in reg.get("documents") or []:
        did = d.get("doc_id", "<missing>")
        for field in RETIRED_DOC_FIELDS:
            if field in d:
                errors.append(f"{did}: carries `{field}` — retired by {RULING}; a calendar "
                              f"field does not decide when a document needs review")
        # A date is only real when something outside this system imposes it.
        rd_raw = d.get("regulatory_deadline")
        if rd_raw:
            if as_date(rd_raw) is None:
                errors.append(f"{did}: regulatory_deadline '{rd_raw}' is not an ISO date")
            if not d.get("regulatory_basis"):
                errors.append(
                    f"{did}: regulatory_deadline without regulatory_basis — name the "
                    f"statute, contract or commitment that imposes it. A deadline with "
                    f"no external source is not a deadline.")
        elif d.get("regulatory_basis"):
            errors.append(f"{did}: regulatory_basis without regulatory_deadline")

        last_raw = d.get("last_reviewed")
        if not last_raw:
            for field in ("reviewed_by", "reviewed_sha256"):
                if d.get(field):
                    errors.append(f"{did}: {field} without last_reviewed")
            continue
        seen = as_date(last_raw)
        if seen is None:
            errors.append(f"{did}: last_reviewed '{last_raw}' is not an ISO date")
        elif seen > today:
            # --record refuses a future date; a direct registry edit does not go
            # through --record.
            errors.append(f"{did}: last_reviewed {seen.isoformat()} is in the future — "
                          f"a review cannot have happened yet")
        if not d.get("reviewed_by"):
            errors.append(f"{did}: last_reviewed without reviewed_by — a review is somebody's act")
        sha = d.get("reviewed_sha256")
        if sha is not None and not (isinstance(sha, str) and SHA256_RE.match(sha)):
            errors.append(f"{did}: reviewed_sha256 {sha!r} is not a lowercase hex sha256 "
                          f"(64 characters)")
    return errors


def cmd_check(reg: dict, today: datetime.date | None = None) -> int:
    errors = check_errors(reg, today or datetime.date.today())
    for e in errors:
        print(f"::error::{e}")
    if errors:
        print(f"\n{len(errors)} review-record violation(s).")
        return 1
    print("review records: OK — no calendar fields; every recorded review names its "
          "reviewer, is not future-dated, and carries a well-formed hash where it has one.")
    return 0


def _upsert(src: str, key: str, scalar: str) -> str:
    """Replace or append `key` in a document block; `scalar` is already YAML-serialized."""
    line = f"    {key}: {scalar}\n"
    pattern = rf"^    {re.escape(key)}:.*\n"
    if re.search(pattern, src, re.MULTILINE):
        return re.sub(pattern, lambda _: line, src, count=1, flags=re.MULTILINE)
    if src and not src.endswith("\n"):
        src += "\n"
    # Append after the last field line, ahead of any trailing blank or comment
    # lines: those belong to whatever follows the block.
    tail = re.search(r"(?:^[ \t]*(?:#[^\n]*)?\n)*\Z", src, re.MULTILINE)
    cut = tail.start() if tail else len(src)
    return src[:cut] + line + src[cut:]


def cmd_record(reg: dict, doc_id: str, by: str, on: datetime.date,
               registry_path: str = REGISTRY, root: str = ROOT,
               sha256: Optional[str] = None) -> int:
    """Stamp a review, editing the registry in place.

    Rewrites only the affected lines via a targeted text edit: the registry
    carries comments and inline-flow blocks that a yaml.dump round-trip destroys.
    """
    docs = reg.get("documents") or []
    doc = next((d for d in docs if d.get("doc_id") == doc_id), None)
    if doc is None:
        print(f"::error::{doc_id} is not in the registry")
        return 1
    if doc.get("status") in NO_REVIEW:
        print(f"::error::{doc_id} is {doc.get('status')} — not under review control")
        return 1
    last_seen = as_date(doc.get("last_reviewed"))
    if last_seen and on < last_seen:
        print(f"::error::{doc_id}: review date {on.isoformat()} precedes the recorded "
              f"last_reviewed {last_seen.isoformat()}")
        return 1
    # This command asserts a review HAPPENED. A future date would let the queue
    # be cleared by recording a review nobody has done yet.
    if on > datetime.date.today():
        print(f"::error::{doc_id}: review date {on.isoformat()} is in the future — "
              f"--record asserts a review that has already happened")
        return 1
    # `--by` is written into the registry. Serialize it as YAML rather than
    # interpolating it into a quoted scalar, where a quote or newline could
    # terminate the string and inject further fields into the document.
    by_scalar = yaml.safe_dump(by, default_flow_style=True, width=10**6).strip()
    if by_scalar.endswith("..."):
        by_scalar = by_scalar[:-3].strip()
    if "\n" in by_scalar or not by_scalar:
        print("::error::--by value cannot be represented as a single-line YAML scalar")
        return 1

    # Every recorded review pins what was reviewed. A review with no hash would
    # be UNHASHED, which re-queues it at once, so --record refuses to write one.
    if sha256 is not None and not SHA256_RE.match(str(sha256)):
        print(f"::error::--sha256 must be 64 lowercase hex characters")
        return 1
    if doc.get("canonical_repo") == THIS_REPO:
        sha = local_sha256(doc, root)
        if sha is None:
            print(f"::error::{doc_id}: canonical file `{doc.get('canonical_path')}` does not "
                  f"resolve in this checkout — cannot pin what was reviewed")
            return 1
        if sha256 is not None and sha256 != sha:
            print(f"::error::{doc_id}: --sha256 does not match the file in this checkout")
            return 1
    else:
        sibling = sibling_path(doc, root)
        sha = file_sha256(sibling) if sibling else sha256
        if sibling and sha256 is not None and sha256 != sha:
            print(f"::error::{doc_id}: --sha256 does not match the sibling checkout's file")
            return 1
        if sha is None:
            print(f"::error::{doc_id}: canonical in {doc.get('canonical_repo')}, which is not "
                  f"checked out beside this repo. Check it out at ../{doc.get('canonical_repo')} "
                  f"or pass --sha256 with the hash of the file you reviewed.")
            return 1

    text = open(registry_path, encoding="utf-8").read()
    # The block ends at the next document or at the next column-0 line (a
    # top-level key or comment), so the last document's fields are not appended
    # past the end of the `documents:` list.
    block = re.search(rf"(^  - doc_id: {re.escape(doc_id)}\n)(.*?)(?=^  - doc_id: |^\S|\Z)",
                      text, re.MULTILINE | re.DOTALL)
    if not block:
        print(f"::error::{doc_id}: could not locate its block in {registry_path}")
        return 1
    head, body = block.group(1), block.group(2)

    body = _upsert(body, "last_reviewed", f'"{on.isoformat()}"')
    body = _upsert(body, "reviewed_by", by_scalar)
    body = _upsert(body, "reviewed_sha256", f'"{sha}"')

    with open(registry_path, "w", encoding="utf-8") as fh:
        fh.write(text[:block.start()] + head + body + text[block.end():])
    pinned = f"; reviewed_sha256 {sha[:12]}…"
    print(f"{doc_id}: reviewed {on.isoformat()} by {by}{pinned}.")
    print("The hash pins the file as it stands now. Commit document-registry.yaml. "
          "Approval remains a separate owner act.")
    return 0


def run_smoke_test() -> int:
    import contextlib
    import io
    import tempfile

    today = datetime.date(2026, 11, 29)
    h_old, h_new = "a" * 64, "b" * 64
    files = {"A.md": h_old, "B.md": h_old}

    def fake_hash(doc: dict) -> Optional[str]:
        if doc.get("canonical_repo") != THIS_REPO:
            return None
        return files.get(doc.get("canonical_path"))

    reg = {"documents": [
        # No review on record.
        {"doc_id": "HAIOS-A-001", "status": "review", "owner": "Night",
         "canonical_repo": "operations", "canonical_path": "A.md"},
        # Reviewed against the file as it stands.
        {"doc_id": "HAIOS-B-001", "status": "approved", "owner": "Night",
         "canonical_repo": "operations", "canonical_path": "B.md",
         "last_reviewed": "2026-09-01", "reviewed_by": "Night", "reviewed_sha256": h_old},
        # Reviewed, no hash recorded.
        {"doc_id": "HAIOS-C-001", "status": "review",
         "canonical_repo": "operations", "canonical_path": "A.md",
         "last_reviewed": "2026-09-13", "reviewed_by": "Claude (Z1)"},
        # Reviewed with a hash, in a sibling repo: not checkable here.
        {"doc_id": "HAIOS-D-001", "status": "review", "owner": "Night",
         "canonical_repo": "lasting-light-ai", "canonical_path": "x.html",
         "last_reviewed": "2026-09-13", "reviewed_by": "Night", "reviewed_sha256": h_old},
        # Retired: out of review control.
        {"doc_id": "HAIOS-E-001", "status": "retired", "owner": "Night",
         "canonical_repo": "operations", "canonical_path": "A.md"},
    ]}

    t = triage(reg, today, fake_hash)
    assert t["total"] == 4, t["total"]
    states = {r["doc_id"]: r["state"] for r in t["rows"]}
    assert states == {"HAIOS-A-001": NEVER_REVIEWED, "HAIOS-B-001": CURRENT,
                      "HAIOS-C-001": UNHASHED, "HAIOS-D-001": DRIFT_UNKNOWN}, states
    # An unchanged reviewed file is not in the queue, nor is one whose drift
    # cannot be checked here. A review with no baseline hash is queued after
    # the unreviewed one.
    assert [(r["doc_id"], r["reason"]) for r in t["needs_review"]] == \
        [("HAIOS-A-001", NEVER_REVIEWED), ("HAIOS-C-001", UNHASHED)], t["needs_review"]
    assert len(t["unhashed"]) == 1 and len(t["drift_unknown"]) == 1
    assert [r["doc_id"] for r in t["unowned"]] == ["HAIOS-C-001"], t["unowned"]
    assert t["generated"] == "2026-11-29"
    # The queue carries no lateness figure of any kind.
    for r in t["needs_review"]:
        assert not any(k in r for k in ("review_due", "days_overdue", "staleness")), r

    # The file changes after its review: the state, not a date, queues it.
    files["B.md"] = h_new
    t2 = triage(reg, today, fake_hash)
    assert {r["doc_id"]: r["state"] for r in t2["rows"]}["HAIOS-B-001"] == CHANGED_SINCE_REVIEW
    order = [(r["doc_id"], r["reason"]) for r in t2["needs_review"]]
    assert order == [("HAIOS-B-001", CHANGED_SINCE_REVIEW), ("HAIOS-A-001", NEVER_REVIEWED),
                     ("HAIOS-C-001", UNHASHED)], order
    files["B.md"] = h_old

    # Elapsed time alone moves nothing: the same registry triaged years later
    # classifies identically.
    later = triage(reg, datetime.date(2031, 1, 1), fake_hash)
    assert [r["state"] for r in later["rows"]] == [r["state"] for r in t["rows"]]

    # An externally imposed deadline sorts first, and holds a doc in the queue
    # until it is reviewed against an unchanged file.
    regulated = {"documents": reg["documents"][:3] + [
        {"doc_id": "HAIOS-Z-001", "status": "review", "owner": "Night",
         "canonical_repo": "operations", "canonical_path": "A.md",
         "last_reviewed": "2026-09-13", "reviewed_by": "Night",
         "regulatory_deadline": "2027-08-02", "regulatory_basis": "EU AI Act Art. 113"}]}
    files["B.md"] = h_new
    rows = pull_order(regulated, today, fake_hash)
    files["B.md"] = h_old
    assert [r["doc_id"] for r in rows] == ["HAIOS-Z-001", "HAIOS-B-001", "HAIOS-A-001",
                                           "HAIOS-C-001"], rows

    def quiet(fn, *args, **kw) -> int:
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*args, **kw)

    def check(registry: dict) -> int:
        return quiet(cmd_check, registry, today)

    assert check(reg) == 0
    # The retired calendar fields fail the gate, wherever they appear.
    assert check({**reg, "review_policy": {"review": 90}}) == 1
    assert check({**reg, "review_baseline": {}}) == 1
    assert check({"documents": [{**reg["documents"][0], "review_due": "2026-08-01"}]}) == 1
    assert check({"documents": [{**reg["documents"][0], "review_interval_days": 90}]}) == 1
    msg = io.StringIO()
    with contextlib.redirect_stdout(msg):
        cmd_check({"documents": [{**reg["documents"][0], "review_due": "2026-08-01"}]}, today)
    assert RULING in msg.getvalue(), msg.getvalue()
    # A review cannot have happened tomorrow, however the date got there.
    tomorrow = (today + datetime.timedelta(days=1)).isoformat()
    assert check({"documents": [{**reg["documents"][1], "last_reviewed": tomorrow}]}) == 1
    # A review is somebody's act.
    anon = {k: v for k, v in reg["documents"][1].items() if k != "reviewed_by"}
    assert check({"documents": [anon]}) == 1
    # A hash with no review date is not a review.
    assert check({"documents": [{**reg["documents"][0], "reviewed_sha256": h_old}]}) == 1
    # A malformed hash is refused.
    for bad in ("abc", "A" * 64, 123, "g" * 64):
        assert check({"documents": [{**reg["documents"][1], "reviewed_sha256": bad}]}) == 1, bad
    assert check({"documents": [{**reg["documents"][1], "last_reviewed": "soon"}]}) == 1
    # A deadline with no external source is refused, and the reverse.
    assert check({"documents": [{**reg["documents"][0], "regulatory_deadline": "2027-01-01"}]}) == 1
    assert check({"documents": [{**reg["documents"][0], "regulatory_basis": "a feeling"}]}) == 1
    assert check({"documents": [{**reg["documents"][0], "regulatory_deadline": "nope",
                                 "regulatory_basis": "x"}]}) == 1

    # A reviewer name must be serialized, not interpolated.
    injected = 'Night"\n    status: approved\n    x: "'
    scalar = yaml.safe_dump(injected, default_flow_style=True, width=10**6).strip()
    assert "\n" not in scalar, scalar
    assert yaml.safe_load(f"reviewed_by: {scalar}")["reviewed_by"] == injected

    # --record end to end against a throwaway checkout: it pins the file, keeps
    # the comments, and a later edit to the file flips the state.
    with tempfile.TemporaryDirectory() as outer:
        td = os.path.join(outer, "operations")
        os.makedirs(td)
        doc_path = os.path.join(td, "DOC.md")
        with open(doc_path, "w", encoding="utf-8") as fh:
            fh.write("# doc\n")
        reg_path = os.path.join(td, "document-registry.yaml")
        with open(reg_path, "w", encoding="utf-8") as fh:
            fh.write("# header comment\n"
                     "documents:\n"
                     "  - doc_id: HAIOS-R-001\n"
                     "    title: \"r\"\n"
                     "    canonical_repo: \"operations\"\n"
                     "    canonical_path: \"DOC.md\"\n"
                     "    status: review\n"
                     "  # comment between blocks, kept in place\n"
                     "  - doc_id: HAIOS-R-002\n"
                     "    title: \"elsewhere\"\n"
                     "    canonical_repo: \"lasting-light-ai\"\n"
                     "    canonical_path: \"x.html\"\n"
                     "    status: review\n"
                     "\n"
                     "# top-level comment after the list\n"
                     "known_accuracy_issues: []\n")
        loaded = strict_yaml.load_registry(reg_path)
        on = datetime.date.today()
        assert quiet(cmd_record, loaded, "HAIOS-R-001", "Night", on,
                     registry_path=reg_path, root=td) == 0
        # The last document in the list: its fields must stay inside the list.
        # In a sibling repo that is not checked out: refused without a hash,
        # refused with a malformed one, accepted with an explicit --sha256.
        assert quiet(cmd_record, strict_yaml.load_registry(reg_path), "HAIOS-R-002", "Night",
                     on, registry_path=reg_path, root=td) == 1
        assert quiet(cmd_record, strict_yaml.load_registry(reg_path), "HAIOS-R-002", "Night",
                     on, registry_path=reg_path, root=td, sha256="xyz") == 1
        assert quiet(cmd_record, strict_yaml.load_registry(reg_path), "HAIOS-R-002", "Night",
                     on, registry_path=reg_path, root=td, sha256=h_old) == 0
        raw = open(reg_path, encoding="utf-8").read()
        assert "# header comment" in raw and "# comment between blocks" in raw, raw
        assert re.search(r'reviewed_sha256: "[0-9a-f]{64}"\n  # comment between', raw), raw
        assert raw.rstrip().endswith("known_accuracy_issues: []"), raw
        after = strict_yaml.load_registry(reg_path)
        r1, r2 = after["documents"]
        assert r1["reviewed_sha256"] == file_sha256(doc_path), r1
        assert r1["last_reviewed"] == on.isoformat() and r1["reviewed_by"] == "Night", r1
        assert r2["reviewed_sha256"] == h_old and r2["reviewed_by"] == "Night", r2
        # With the sibling checkout present, the file there is hashed and a
        # disagreeing --sha256 is refused.
        sib = os.path.join(outer, "lasting-light-ai")
        os.makedirs(sib)
        with open(os.path.join(sib, "x.html"), "w", encoding="utf-8") as fh:
            fh.write("<p>x</p>\n")
        assert sibling_path(r2, td) == os.path.realpath(os.path.join(sib, "x.html"))
        assert quiet(cmd_record, after, "HAIOS-R-002", "Night", on,
                     registry_path=reg_path, root=td, sha256=h_new) == 1
        assert quiet(cmd_record, after, "HAIOS-R-002", "Night", on,
                     registry_path=reg_path, root=td) == 0
        r2b = strict_yaml.load_registry(reg_path)["documents"][1]
        assert r2b["reviewed_sha256"] == file_sha256(os.path.join(sib, "x.html")), r2b
        assert sibling_path({"canonical_repo": "..", "canonical_path": "x"}, td) is None
        after = strict_yaml.load_registry(reg_path)
        r1, r2 = after["documents"]
        assert after["known_accuracy_issues"] == [], after
        assert quiet(cmd_check, after, on) == 0
        hasher = lambda d: local_sha256(d, td)  # noqa: E731
        assert review_state(r1, hasher(r1)) == CURRENT
        with open(doc_path, "a", encoding="utf-8") as fh:
            fh.write("an edit after the review\n")
        assert review_state(r1, hasher(r1)) == CHANGED_SINCE_REVIEW
        assert [r["doc_id"] for r in triage(after, on, hasher)["needs_review"]] == ["HAIOS-R-001"]
        # A path that escapes the checkout is not hashed.
        assert local_sha256({"canonical_repo": "operations",
                             "canonical_path": "../etc/passwd"}, td) is None
        # --record refuses a future date and a file that is not here.
        future = datetime.date.today() + datetime.timedelta(days=1)
        assert quiet(cmd_record, after, "HAIOS-R-001", "Night", future,
                     registry_path=reg_path, root=td) == 1
        os.remove(doc_path)
        assert quiet(cmd_record, after, "HAIOS-R-001", "Night", on,
                     registry_path=reg_path, root=td) == 1

    print("smoke-test OK — classifies NEVER_REVIEWED, CURRENT, UNHASHED (queued) and DRIFT_UNKNOWN; "
          "a file changed after its review becomes CHANGED_SINCE_REVIEW and an unchanged "
          "one does not; elapsed time alone changes no state; queue order is regulatory "
          "deadline, changed, no review, doc_id; --check refuses review_due, "
          "review_interval_days, review_policy and review_baseline, a future-dated, "
          "anonymous or date-less review and a malformed hash; --record pins the file "
          "hash (here, in a sibling checkout, or by --sha256), keeps comments, and refuses a future "
          "date, a file it cannot pin, or a hash that disagrees with the file.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Document review state (state-triggered, no calendar)")
    ap.add_argument("--queue", action="store_true", help="show the review state of every document")
    ap.add_argument("--check", action="store_true",
                    help="CI: refuse calendar fields and malformed review records")
    ap.add_argument("--pull", action="store_true",
                    help="show the next documents to review, in queue order")
    ap.add_argument("--record", metavar="DOC_ID", help="record that a review happened")
    ap.add_argument("--by", metavar="NAME", help="who reviewed it (required with --record)")
    ap.add_argument("--on", metavar="YYYY-MM-DD", help="review date (default: today)")
    ap.add_argument("--sha256", metavar="HEX",
                    help="--record: sha256 of the reviewed file, for a document whose repo "
                         "is not checked out beside this one")
    ap.add_argument("--limit", type=int, default=10,
                    help="--pull: how many queue entries to show (default 10)")
    ap.add_argument("--smoke-test", action="store_true", help="self-test and exit")
    args = ap.parse_args()

    if args.smoke_test:
        return run_smoke_test()

    today = datetime.date.today()
    if args.on and as_date(args.on) is None:
        print(f"::error::--on '{args.on}' is not an ISO date")
        return 1
    if args.limit < 1:
        print(f"::error::--limit must be at least 1; got {args.limit}")
        return 1

    reg = load()
    if args.record:
        if not args.by:
            print("::error::--record requires --by (a review is somebody's act)")
            return 1
        return cmd_record(reg, args.record, args.by, as_date(args.on) or today,
                          sha256=args.sha256)
    if args.check:
        return cmd_check(reg)
    if args.pull:
        return cmd_pull(reg, today, args.limit)
    return cmd_queue(reg, today)


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""observatory_status_v1_0.py - independent freshness indicator for the Observatory snapshot.

Deliberately imports nothing from observatory_dashboard_v1_0 so it still works when the
generator is broken. It only READS the last valid snapshot manifest and WRITES a small
status JSON + SVG badge. It never touches the snapshot files. Authority effect: NONE.

  python3 tools/observatory_status_v1_0.py --snapshot-dir docs/observatory --out-dir docs/observatory \
      [--head-sha <latest non-own-output default-branch SHA>] [--failure-class GENERATOR|VALIDATION|COLLECTION] \
      [--checked-at 2026-12-06T00:00:00Z]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from xml.sax.saxutils import escape

TOOL_NAME = "observatory_status"
TOOL_VERSION = "1.0.0"
TOOL_CATEGORY = "reporting_tool"
TOOL_SESSION = "observatory-e0"
TOOL_ZONE = 1

SHA_RE = re.compile(r"^[0-9a-f]{40}$")
CLASSES = ("NONE", "GENERATOR", "VALIDATION", "COLLECTION", "UNKNOWN")


def _clean(s):
    return escape(re.sub(r"[^\u0020-\uD7FF]", "", str(s)), {'"': "&quot;"})


def compute(manifest, head_sha, failure_class, checked_at):
    ok = isinstance(manifest, dict) and isinstance(manifest.get("observed_sha"), str) and SHA_RE.match(manifest["observed_sha"])
    last_sha = manifest["observed_sha"] if ok else "UNKNOWN"
    last_time = str(manifest.get("generated_at", "UNKNOWN")) if ok else "UNKNOWN"
    if failure_class not in CLASSES:
        failure_class = "UNKNOWN"
    if not ok:
        state, reason = "UNKNOWN", "no valid last snapshot manifest"
    elif failure_class != "NONE":
        state, reason = "STALE", "latest regeneration failed (%s); last valid snapshot preserved" % failure_class
    elif not (isinstance(head_sha, str) and SHA_RE.match(head_sha)):
        state, reason = "UNKNOWN", "current default-branch head not supplied; freshness cannot be judged"
    elif head_sha != last_sha:
        state, reason = "STALE", "snapshot source %s is behind head %s" % (last_sha[:12], head_sha[:12])
    else:
        state, reason = "FRESH", "snapshot source equals supplied head"
    return {"schema": "humanaios-observatory-status/v1", "state": state, "reason": reason, "failure_class": failure_class,
            "last_valid_source_sha": last_sha, "last_valid_snapshot_time": last_time,
            "head_sha_checked": head_sha if isinstance(head_sha, str) and SHA_RE.match(head_sha) else "UNKNOWN",
            "checked_at": checked_at, "authority_effect": "NONE"}


def badge(st):
    col = {"FRESH": "#1a7f37", "STALE": "#b35900", "UNKNOWN": "#57606a"}[st["state"]]
    shape = {"FRESH": '<circle cx="20" cy="28" r="9" fill="%s"/><path d="M15 28 l4 4 l7 -8" stroke="#fff" stroke-width="2.5" fill="none"/>' % col,
             "STALE": '<path d="M20 18 l11 20 h-22 z" fill="%s"/><rect x="19" y="24" width="2.5" height="8" fill="#fff"/><rect x="19" y="34" width="2.5" height="2.5" fill="#fff"/>' % col,
             "UNKNOWN": '<path d="M20 17 l11 11 l-11 11 l-11 -11 z" fill="none" stroke="%s" stroke-width="2.5"/><text x="20" y="33" font-size="14" text-anchor="middle" fill="%s">?</text>' % (col, col)}[st["state"]]
    lines = ["OBSERVATORY SNAPSHOT: %s" % st["state"], st["reason"][:90],
             "last valid source %s | at %s | failure class %s" % (st["last_valid_source_sha"][:12], st["last_valid_snapshot_time"], st["failure_class"])]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 76" width="100%%" role="img" '
            'aria-labelledby="t d" font-family="DejaVu Sans, Arial, sans-serif"><title id="t">Observatory snapshot status: %s</title>'
            '<desc id="d">%s</desc><rect x="1" y="1" width="718" height="74" rx="8" fill="#fff" stroke="%s" stroke-width="2"/>%s'
            '<text x="44" y="26" font-size="16" font-weight="bold" fill="%s">%s</text><text x="44" y="46" font-size="12.5" fill="#1f2328">%s</text>'
            '<text x="44" y="64" font-size="12.5" fill="#1f2328">%s</text></svg>\n') % (
        st["state"], _clean(" ".join(lines)), col, shape, col, _clean(lines[0]), _clean(lines[1]), _clean(lines[2]))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot-dir", default="docs/observatory")
    ap.add_argument("--out-dir", default="docs/observatory")
    ap.add_argument("--head-sha", default=None)
    ap.add_argument("--failure-class", default="NONE")
    ap.add_argument("--checked-at", default=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    a = ap.parse_args(argv)
    try:
        with open(os.path.join(a.snapshot_dir, "observatory-manifest.json"), encoding="utf-8") as f:
            manifest = json.load(f)
    except (OSError, ValueError):
        manifest = None
    st = compute(manifest, a.head_sha, a.failure_class, a.checked_at)
    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, "observatory-status.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(st, f, indent=1, sort_keys=True)
        f.write("\n")
    with open(os.path.join(a.out_dir, "observatory-status.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(badge(st))
    print(json.dumps(st, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())

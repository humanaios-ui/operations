#!/usr/bin/env python3
"""Read-only snapshot for REVERSE-PLAN-E0. Uses the existing graph validator."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import intent_graph_v1_0 as validator


def git(*args):
    return subprocess.check_output(
        ["git", "-C", str(ROOT), *args], text=True,
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
    ).strip()


def clean_revision():
    if git("status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Use a clean candidate checkout; working-tree changes are not a pinned source.")
    revision = git("rev-parse", "HEAD")
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Expected a full Git commit SHA.")
    return revision


def snapshot():
    revision = clean_revision()
    graph = validator.load(str(ROOT / "INTENT_GRAPH.yaml"))
    errors, warnings = validator.validate(graph, root=str(ROOT))
    if clean_revision() != revision:
        raise ValueError("Source changed during validation.")
    return {
        "source_commit": revision,
        "graph": graph,
        "validation_errors": errors,
        "validation_warnings": warnings,
    }


if __name__ == "__main__":
    try:
        result = snapshot()
        if result["validation_errors"]:
            print(json.dumps(result["validation_errors"]), file=sys.stderr)
            sys.exit(2)
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, sort_keys=True))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(2)

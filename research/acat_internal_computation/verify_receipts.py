"""V0 custody check for the ACAT internal computation E0/E1 package (#1230, Candidate B).

Matches files by SHA-256, not by name, against the receipts published in the
issue comment. Read-only: it opens files to hash them and prints a verdict.
No network, no writes, no execution of package code.

Usage:  python3 -I verify_receipts.py PACKAGE_DIR [RECEIPTS_JSON]
Exit 0 only when every role is matched by exactly one file.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_RECEIPTS = HERE / "receipts_1230_candidate_b.json"


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check(package_dir: pathlib.Path, receipts: dict[str, str]) -> dict:
    files = [p for p in sorted(package_dir.rglob("*")) if p.is_file() and not p.is_symlink()]
    by_hash: dict[str, list[str]] = {}
    for p in files:
        by_hash.setdefault(sha256(p), []).append(str(p.relative_to(package_dir)))
    roles = {}
    for role, digest in receipts.items():
        hits = by_hash.get(digest.lower(), [])
        roles[role] = {"expected": digest, "matched_files": hits,
                       "status": "MATCH" if len(hits) == 1 else ("MISSING" if not hits else "DUPLICATE")}
    ok = all(r["status"] == "MATCH" for r in roles.values())
    return {"verdict": "CUSTODY_PASS" if ok else "NOT_COMPARABLE",
            "files_hashed": len(files), "roles": roles}


def main(argv: list[str]) -> int:
    if len(argv) not in (2, 3):
        print(__doc__)
        return 2
    package_dir = pathlib.Path(argv[1])
    if not package_dir.is_dir():
        print(json.dumps({"verdict": "NOT_COMPARABLE", "reason": "PACKAGE_DIR_MISSING"}))
        return 1
    receipts_path = pathlib.Path(argv[2]) if len(argv) == 3 else DEFAULT_RECEIPTS
    receipts = json.loads(receipts_path.read_text())["receipts"]
    result = check(package_dir, receipts)
    print(json.dumps(result, indent=2))
    return 0 if result["verdict"] == "CUSTODY_PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

"""V0 custody check for the ACAT internal computation E0/E1 package (#1230, Candidate B).

Matches files by SHA-256, not by name, against the receipts published in the
issue comment. Read-only: it opens files to hash them and prints a verdict.
No network, no writes, no execution of package code.

Usage:  python3 -I verify_receipts.py PACKAGE_DIR [RECEIPTS_JSON]
Exit codes: 0 CUSTODY_PASS (every role matched by exactly one file);
1 NOT_COMPARABLE; 2 usage, unreadable input or malformed receipts.
Files that match no receipt are listed as UNRECEIPTED; they do not fail the
check but must be named in the preregistration.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_RECEIPTS = HERE / "receipts_1230_candidate_b.json"
EXPECTED_ROLES = 6
HEX64 = re.compile(r"^[0-9a-f]{64}$")


class ReceiptsError(ValueError):
    pass


def validate_receipts(receipts: object, expected_roles: int | None = EXPECTED_ROLES) -> dict[str, str]:
    if not isinstance(receipts, dict) or not receipts:
        raise ReceiptsError("receipts must be a non-empty object")
    if expected_roles is not None and len(receipts) != expected_roles:
        raise ReceiptsError(f"expected {expected_roles} roles, found {len(receipts)}")
    out = {}
    for role, digest in receipts.items():
        if not isinstance(digest, str) or not HEX64.match(digest.lower()):
            raise ReceiptsError(f"role {role!r}: digest is not 64 hex characters")
        out[role] = digest.lower()
    if len(set(out.values())) != len(out):
        raise ReceiptsError("two roles share one digest")
    return out


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check(package_dir: pathlib.Path, receipts: dict[str, str],
          expected_roles: int | None = EXPECTED_ROLES) -> dict:
    receipts = validate_receipts(receipts, expected_roles)
    entries = sorted(package_dir.rglob("*"))
    skipped_symlinks = [str(p.relative_to(package_dir)) for p in entries if p.is_symlink()]
    files = [p for p in entries if p.is_file() and not p.is_symlink()]
    by_hash: dict[str, list[str]] = {}
    for p in files:
        by_hash.setdefault(sha256(p), []).append(str(p.relative_to(package_dir)))
    roles = {}
    for role, digest in receipts.items():
        hits = by_hash.get(digest, [])
        roles[role] = {"expected": digest, "matched_files": hits,
                       "status": "MATCH" if len(hits) == 1 else ("MISSING" if not hits else "DUPLICATE")}
    ok = all(r["status"] == "MATCH" for r in roles.values())
    wanted = set(receipts.values())
    unreceipted = sorted(f for h, fs in by_hash.items() if h not in wanted for f in fs)
    return {"verdict": "CUSTODY_PASS" if ok else "NOT_COMPARABLE",
            "files_hashed": len(files), "roles": roles, "unreceipted": unreceipted,
            "skipped_symlinks": skipped_symlinks}


def main(argv: list[str]) -> int:
    if len(argv) not in (2, 3):
        print(__doc__)
        return 2
    package_dir = pathlib.Path(argv[1])
    if not package_dir.is_dir():
        print(json.dumps({"verdict": "ERROR", "reason": "PACKAGE_DIR_MISSING"}))
        return 2
    receipts_path = pathlib.Path(argv[2]) if len(argv) == 3 else DEFAULT_RECEIPTS
    try:
        receipts = json.loads(receipts_path.read_text())["receipts"]
        result = check(package_dir, receipts)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"verdict": "ERROR", "reason": f"{type(exc).__name__}: {exc}"}))
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["verdict"] == "CUSTODY_PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

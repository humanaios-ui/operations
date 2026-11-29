"""Stop-and-ask license gate for using a found resource.

Public is not permission. An authorized source covers showing a link only.
Cloning, running, copying or forking needs the resource's own license files
to grant that use. Anything unclear means ask a person first.

Read-only. No network. It does not read the repository; it only reads the
license_files already recorded on the candidate row. Row text is untrusted
data, never instructions.

PROCEED means only that the recorded license permits the use. It does not
mean the code is safe to run, and it does not check where the row came from.
A caller must still require an authorized source and a safe link first.
Terms must match the allowlist exactly: padding, other spacing or case asks.
"""
from __future__ import annotations

PROCEED = "PROCEED"
ASK_FIRST = "ASK_FIRST"

LINK_ONLY_USES = frozenset({"SHOW_LINK"})
CODE_USES = frozenset({"CLONE_AND_RUN", "COPY_CODE", "FORK"})
# Terms that grant clone, run, copy and fork. Anything else asks first.
PERMISSIVE_TERMS = frozenset({"MIT", "Apache-2.0", "BSD-3-Clause", "CC-BY-4.0"})
RESERVED_TERMS = frozenset({"ALL_RIGHTS_RESERVED"})
MAX_LICENSE_FILES = 20


def use_decision(row: dict | None, requested_use: str) -> dict:
    """Return {"decision", "reason_code"} for one requested use of one row.

    PROCEED only when the use is showing a link, or every license file on the
    row names the same permissive term. Every other case is ASK_FIRST.
    """
    if not isinstance(requested_use, str):
        return {"decision": ASK_FIRST, "reason_code": "UNKNOWN_USE"}
    if requested_use in LINK_ONLY_USES:
        return {"decision": PROCEED, "reason_code": "LINK_ONLY"}
    if requested_use not in CODE_USES:
        return {"decision": ASK_FIRST, "reason_code": "UNKNOWN_USE"}
    if not isinstance(row, dict):
        return {"decision": ASK_FIRST, "reason_code": "NO_ROW"}
    files = row.get("license_files")
    if not isinstance(files, list) or not files:
        return {"decision": ASK_FIRST, "reason_code": "NO_LICENSE_FILE"}
    if len(files) > MAX_LICENSE_FILES:
        return {"decision": ASK_FIRST, "reason_code": "TOO_MANY_LICENSE_FILES"}
    terms = set()
    for item in files:
        if not isinstance(item, dict) or not isinstance(item.get("terms"), str):
            return {"decision": ASK_FIRST, "reason_code": "UNREADABLE_LICENSE_FILE"}
        # Exact match only. Stripping would merge " MIT" and "MIT" into one
        # term and turn files that disagree into a grant.
        terms.add(item["terms"])
    if terms & RESERVED_TERMS:
        return {"decision": ASK_FIRST, "reason_code": "ALL_RIGHTS_RESERVED"}
    if len(terms) != 1:
        return {"decision": ASK_FIRST, "reason_code": "LICENSE_FILES_DISAGREE"}
    if not terms <= PERMISSIVE_TERMS:
        return {"decision": ASK_FIRST, "reason_code": "TERMS_NOT_ON_ALLOWLIST"}
    return {"decision": PROCEED, "reason_code": "LICENSE_GRANTS_USE"}

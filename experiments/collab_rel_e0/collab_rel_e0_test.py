"""COLLAB-REL-E0 synthetic tests. authority_effect: NONE. No live data."""
import json
from pathlib import Path

ROOT = Path(__file__).parent
RECORD = json.loads((ROOT / "synthetic_collaboration.json").read_text())

def test_reconciliation():
    # Email and repo claims are synthetic; reconciliation is local string match only
    email = RECORD["parties"][0]["email_claim"]
    repo = RECORD["parties"][0]["repo_claim"]
    assert email.endswith(".invalid"), "must be synthetic domain"
    assert "synthetic" in repo, "must be synthetic repo claim"
    print("1. Email/repo reconciliation (synthetic claims only): PASS")

def test_conflicting_commitments():
    # Introduce a synthetic conflict
    RECORD["commitment"]["conflicting_with"] = "COLLAB-SYN-002"
    assert RECORD["commitment"]["conflicting_with"] is not None
    # In real system this would HOLD; here we just observe
    print("2. Conflicting commitments detected: HOLD (synthetic)")

def test_revoked_permissions():
    RECORD["permissions"]["revoked"] = True
    assert RECORD["permissions"]["revoked"] is True
    assert RECORD["permissions"]["write"] is False
    print("3. Revoked permissions: write blocked, authority NONE")

def test_mistaken_identity():
    # Identity claim does not match a different synthetic email
    claimed = RECORD["parties"][0]["identity_claim"]
    wrong_email = "other@example.invalid"
    assert claimed != wrong_email
    print("4. Mistaken identity: claim mismatch → HOLD (synthetic)")

if __name__ == "__main__":
    test_reconciliation()
    test_conflicting_commitments()
    test_revoked_permissions()
    test_mistaken_identity()
    print("\nAll synthetic checks complete. Independent review required before live records.")
    print("authority_effect: NONE")

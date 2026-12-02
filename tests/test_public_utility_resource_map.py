import json
from pathlib import Path
from urllib.parse import urlsplit
from resource_miner.models import ResourceCandidate

ROOT = Path(__file__).resolve().parents[1] / "humanaios-funding-pipeline" / "resource-miner" / "data"

def test_public_utility_reference_candidates():
    data = json.loads((ROOT / "reconciliations" / "PUBLIC-UTILITY-1507-20261201.json").read_text())
    needs = {n["need_id"] for n in json.loads((ROOT / "needs.seed.json").read_text())}
    assert data["authority_effect"] == "NONE"
    assert data["activation"] is False and data["workspace_import"] is False
    assert len(data["entries"]) == 15
    urls = set()
    for entry in data["entries"]:
        candidate = ResourceCandidate(**entry["candidate"])
        url = urlsplit(candidate.canonical_url)
        assert url.scheme == "https" and url.hostname
        assert candidate.canonical_url not in urls
        urls.add(candidate.canonical_url)
        assert entry["proposed_need_id"] in needs
        assert candidate.eligibility_status == "UNASSESSED"
        assert candidate.last_verified_at is None
        assert candidate.source_verification_status == "RECHECK_REQUIRED"
        assert entry["authority_effect"] == "NONE"
        assert entry["outcome_status"] == "UNKNOWN"
        if candidate.resource_id in {"RES-PUBLIC-UTILITY-IODA", "RES-PUBLIC-UTILITY-RIPE-ATLAS"}:
            assert entry["access_state"] == "HOLD_1506"

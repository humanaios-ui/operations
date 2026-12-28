"""Test-only interchange validation for the five adapters and IBI fixture."""
import copy
import json
from pathlib import Path
from jsonschema import Draft202012Validator
from resource_miner.demand_adapters import (
    adapt_github_issue, adapt_grants_gov, adapt_sam_procurement,
    adapt_federal_challenge, adapt_compliance_demand,
)
from adapter import adapt_ibi

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "humanaios-funding-pipeline/resource-miner/schemas/demand-profile.v1.schema.json").read_text())
Draft202012Validator.check_schema(SCHEMA)
validator = Draft202012Validator(SCHEMA)
AT = "2026-12-05T00:00:00Z"
URL = "https://example.test/fixture"
profiles = [
    adapt_github_issue({"number":1,"title":"Fixture"},repository="example/repo",observed_at=AT)[1],
    adapt_grants_gov({"data":{"id":1,"opportunityTitle":"Fixture"}},observed_at=AT)[1],
    adapt_sam_procurement({"noticeId":"1","title":"Fixture","description":"Provide service"},observed_at=AT,source_url=URL)[1],
    adapt_federal_challenge({"challenge_id":"1","title":"Fixture","objective":"Prototype","deliverables":["Prototype"]},observed_at=AT,source_url=URL)[1],
    adapt_compliance_demand({"id":"1","requirements":[{"operator":"MUST","statement":"Log evidence"}]},observed_at=AT,source_url=URL)[1],
    adapt_ibi({"subject":"SYN-A","environment":"SYNTHETIC_ONLY","consent":"SYNTHETIC_OPT_IN","needs":[{"code":"G01","state":"CONFIRMED_SYNTHETIC","mode":"REQUIRED"}]})[1],
]
for p in profiles:
    validator.validate(p.to_dict())
sample = profiles[0].to_dict()
for field, value in [("semantic_class","PROHIBITION"),("mode","PROHIBITED"),
                     ("required_affordances",[]),("evidence",[{}])]:
    bad = copy.deepcopy(sample)
    bad["requirements"][0][field] = value
    if validator.is_valid(bad):
        raise AssertionError("schema accepted invalid " + field)
bad = copy.deepcopy(sample); bad["evidence"] = [{}]
assert not validator.is_valid(bad)
print("Schema validation: 6 valid profiles, 5 invalid specimens rejected")

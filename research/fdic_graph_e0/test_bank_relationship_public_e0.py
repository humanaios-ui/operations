"""Read-only test for public FDIC-graph E0 claims. Stdlib only."""
import json
from pathlib import Path

g = json.loads((Path(__file__).parent / "bank_relationship_public_e0.json").read_text(encoding="utf-8"))
nodes = {n["id"] for n in g["nodes"]}
edges = g["edges"]
assert g["authority_effect"] == "NONE"
assert g["privacy"] == "PUBLIC_ONLY"
assert g["status"] == "RESEARCH_NOT_ADMITTED"
assert len(nodes) == len(g["nodes"])
assert len(edges) == 7
for e in edges:
    assert e["from"] in nodes and e["to"] in nodes
    assert e["source"].startswith("https://")
    assert e["standing"] in {"FIRST_PARTY_PUBLIC_RESOURCE", "PUBLIC_PROGRAM_STATEMENT",
                              "PROVIDER_DISCLOSURE_NOT_ACCOUNT_VERIFIED", "NEEDS_CURRENT_DATED_READBACK"}
    assert e["predicate"] not in {"OWNS", "INSURES_ACCOUNT", "HOLDS_CUSTOMER_FUNDS", "GUARANTEES_FINTECH_FAILURE"}
assert len(g["negative_fixtures"]) == 6
assert all(f["expected"] == "REJECT_UNSUPPORTED" for f in g["negative_fixtures"])
assert len(g["lessons"]) == 6
assert len(set(l["id"] for l in g["lessons"])) == 6
assert all("customer" in x.lower() or "deposit" in x.lower() or "coverage" in x.lower() or "relay" in x.lower()
           for x in g["unknowns"][:4])
print("FDIC_GRAPH_E0_STRUCTURAL_TESTS_PASS: seven non-authorizing edges; six negative fixtures; six lessons")

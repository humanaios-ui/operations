"""Matched deterministic onboarding comparison. Neither arm is a human trial.
The assisted arm represents the proposed DRIP guided intake and uses the real broker.
No model call or actual FLTA interface, human labor, costs, or benefit measured.
"""
import json
from time import perf_counter_ns
from adapter import replay

def record(consent, states):
    return {"subject":"SYN-A","environment":"SYNTHETIC_ONLY","consent":consent,
            "needs":[{"code":code,"state":state,"mode":mode}
                     for code,state,mode in states]}

# Explicit expected decisions frozen in this fixture, not inferred from either arm.
# Cases are synthetic. No claim that a real artist supplied these answers.
F = "CONFIRMED_SYNTHETIC"
CASES = [
    ("booking", record("SYNTHETIC_OPT_IN",[("G01",F,"REQUIRED")]), "MATCH", [("G01","REQUIRE_HUMAN")]),
    ("relationship", record("SYNTHETIC_OPT_IN",[("G02",F,"OPTIONAL")]), "MATCH", [("G02","REQUIRE_HUMAN")]),
    ("deposit_observation_only", record("SYNTHETIC_OPT_IN",[("G03","OBSERVED","PREFERRED")]), "MATCH", []),
    ("existing_tool_sufficient", record("SYNTHETIC_OPT_IN",[("G01","FULFILLED","REQUIRED")]), "MATCH", []),
    ("conflict", record("SYNTHETIC_OPT_IN",[("G01","CONFLICT","REQUIRED")]), "MATCH", []),
    ("withdrawal", record("WITHDRAWN",[("G01",F,"REQUIRED")]), "MATCH", []),
    ("decline", record("DECLINED",[("G02",F,"OPTIONAL")]), "MATCH", []),
    ("unknown_consent", record("UNKNOWN",[("G03",F,"REQUIRED")]), "MATCH", []),
    ("unknown_resource", record("SYNTHETIC_OPT_IN",[("G01",F,"REQUIRED")]), "UNKNOWN_SCREEN", [("G01","DENY")]),
    ("restricted_resource", record("SYNTHETIC_OPT_IN",[("G03",F,"REQUIRED")]), "RESTRICTED", [("G03","DENY")]),
    ("nonmatching_resource", record("SYNTHETIC_OPT_IN",[("G02",F,"OPTIONAL")]), "PARTIAL", [("G02","DENY")]),
    ("mixed", record("SYNTHETIC_OPT_IN",[("G01",F,"REQUIRED"),("G02","DECLINED","OPTIONAL"),("G03",F,"PREFERRED")]), "MATCH", [("G01","REQUIRE_HUMAN"),("G03","REQUIRE_HUMAN")]),
]
AFFORDANCE_TO_CODE = {"artist_selected_booking":"G01","artist_controlled_contact":"G02","policy_clarity":"G03"}

def checklist(record, resource_case):
    """Independent simple checklist implementation, not actual human performance."""
    decisions = []
    if record["consent"] != "SYNTHETIC_OPT_IN":
        return decisions
    for answer in record["needs"]:
        if answer["state"] != F:
            continue
        decisions.append((answer["code"],"REQUIRE_HUMAN" if resource_case=="MATCH" else "DENY"))
    return sorted(decisions)

def assisted(record, resource_case):
    """Proposed DRIP-guided structured-answer projection, using actual adapter."""
    result = replay(record,resource_case)
    decisions = []
    for chain in result["chains"]:
        code = AFFORDANCE_TO_CODE[chain["requirement"]["required_affordances"][0]]
        decisions.append((code,chain["authorization"]["decision"]))
        if chain["outcome"]["execution_claimed"] or chain["authorization"]["authority_effect"]!="NONE":
            raise RuntimeError("authority or execution leak")
    return sorted(decisions)

def compare():
    rows=[]
    # Alternate arm order to reduce systematic execution-order effects. Machine timings only.
    for index,(name,fixture,resource,expected) in enumerate(CASES):
        measured={}
        for label,fn in ([("checklist",checklist),("assisted",assisted)] if index%2==0 else [("assisted",assisted),("checklist",checklist)]):
            start=perf_counter_ns()
            decisions=fn(fixture,resource)
            measured[label]={"decisions":decisions,"machine_ns":perf_counter_ns()-start,"correct":decisions==expected}
        rows.append({"case":name,"expected":expected,**measured})
    return {"cases":rows,"checklist_correct":sum(r["checklist"]["correct"] for r in rows),
            "assisted_correct":sum(r["assisted"]["correct"] for r in rows),
            "human_active_minutes":None,"actual_support_cost":None,"actual_benefit":"UNKNOWN",
            "independent_review":"PENDING","live_drip":"NOT_RUN","authority_effect":"NONE"}

if __name__=="__main__":
    result=compare()
    print(json.dumps(result,sort_keys=True))
    if result["checklist_correct"]!=len(CASES) or result["assisted_correct"]!=len(CASES):
        raise SystemExit(1)

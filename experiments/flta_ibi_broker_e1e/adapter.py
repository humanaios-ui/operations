"""Offline E1e adapter experiment against the recovered #714 contracts only.
No live intake, I/O, execution, eligibility, consent authentication or workload claim.
"""
from resource_miner.broker import (
    build_opportunity, screen_resource, assess_suitability,
    authorize_broker_action, record_broker_outcome,
)
from resource_miner.demand import (
    build_demand_profile, make_demand_requirement, compile_broker_requirements,
)
from resource_miner.models import EvidenceRef, ResourceCandidate

OBSERVED = "2026-12-05T00:00:00Z"  # synthetic fixture clock, not real interview time
SOURCE = "https://github.com/humanaios-ui/operations/issues/1519#issuecomment-7447151119"
FLTA_INPUT = "https://github.com/humanaios-ui/findlocaltattooartists/blob/75a7bc07d53bf80dc2610f302f249019daedaa16/research/ibi/gap-map.mjs"
CATALOG = {
    "G01": ("Flexible booking and consultation", "artist_selected_booking", "booking guidance"),
    "G02": ("Direct artist relationship", "artist_controlled_contact", "contact continuity guidance"),
    "G03": ("Deposit and cancellation policy", "policy_clarity", "policy guidance without money movement"),
}
MODES = {"REQUIRED", "OPTIONAL", "PREFERRED"}
STATES = {"OBSERVED", "CONFIRMED_SYNTHETIC", "DECLINED", "FULFILLED", "CONFLICT", "WITHDRAWN"}
SYNTHETIC_SUBJECTS = {"SYN-A", "SYN-B"}

def adapt_ibi(record):
    # Deliberately restricted schema: no personal fields, free text or real business IDs.
    if type(record) is not dict or set(record) != {"subject", "environment", "consent", "needs"}:
        raise ValueError("unallowlisted input shape")
    if record["environment"] != "SYNTHETIC_ONLY" or record["subject"] not in SYNTHETIC_SUBJECTS:
        raise ValueError("only fixed fictional subjects")
    if record["consent"] not in {"SYNTHETIC_OPT_IN", "UNKNOWN", "DECLINED", "WITHDRAWN"}:
        raise ValueError("invalid fixture consent")
    rows = record["needs"]
    if type(rows) is not list or not 1 <= len(rows) <= len(CATALOG):
        raise ValueError("invalid needs")
    seen = set()
    for row in rows:
        if type(row) is not dict or set(row) != {"code", "state", "mode"}:
            raise ValueError("invalid need shape")
        if row["code"] not in CATALOG or row["code"] in seen or row["state"] not in STATES or row["mode"] not in MODES:
            raise ValueError("unknown, duplicate or invalid need")
        seen.add(row["code"])
    ev = [EvidenceRef(url=SOURCE, kind="synthetic_fixture", observed_at=OBSERVED,
                      claim="Fictional onboarding scenario; not an artist statement or real authorization."),
          EvidenceRef(url=FLTA_INPUT, kind="research_precedent", observed_at=OBSERVED,
                      claim="G01–G03 candidate categories; no actual demand inferred.")]
    subject = record["subject"]
    opportunity = build_opportunity(title="Synthetic IBI onboarding " + subject,
        source_kind="FLTA_IBI_SYNTHETIC", source_url=SOURCE, sponsor=subject, evidence=ev)
    requirements = []
    for row in sorted(rows, key=lambda x: x["code"]):
        label, affordance, _ = CATALOG[row["code"]]
        confirmed = record["consent"] == "SYNTHETIC_OPT_IN" and row["state"] == "CONFIRMED_SYNTHETIC"
        requirements.append(make_demand_requirement(
            label=label, mode=row["mode"] if confirmed else "CONDITIONAL",
            semantic_class="CAPABILITY" if confirmed else "CONSTRAINT",
            statement="Fictional " + label + "; " + row["state"],
            evidence=ev, required_affordances=[affordance] if confirmed else [],
            allowed_resource_types=["human_expert", "open_source_tool", "external_service"] if confirmed else [],
            condition="" if confirmed else "Hold until individually confirmed and opted in",
            brokerable=confirmed, source_locator=FLTA_INPUT))
    for label, mode, semantic, statement in [
        ("Beneficiary eligibility", "REQUIRED", "ELIGIBILITY", "Actual beneficiary eligibility remains unknown"),
        ("No external mutation", "PROHIBITED", "PROHIBITION", "No purchases, enrollment, payment or contact transfer"),
        ("Artist autonomy", "REQUIRED", "CONSTRAINT", "Preserve artist choice, withdrawal, rights and existing tools"),
    ]:
        requirements.append(make_demand_requirement(label=label, mode=mode, semantic_class=semantic,
            statement=statement, evidence=ev, brokerable=False, source_locator=SOURCE))
    profile = build_demand_profile(opportunity=opportunity, source_kind="FLTA_IBI_SYNTHETIC",
        source_identity=subject, source_url=SOURCE, objective="Compare existing workflow and optional shared resources",
        requirements=requirements, evidence=ev, constraints=["No live data or execution"],
        eligibility_predicates=["UNKNOWN"], prohibitions=["No external mutation"],
        source_metadata={"synthetic_only": True, "fixture_consent": record["consent"],
                         "real_consent": "UNKNOWN", "workload_minutes": None,
                         "actual_benefit": "UNKNOWN", "work_authorized": False})
    broker = compile_broker_requirements(profile=profile, opportunity=opportunity)
    return opportunity, profile, broker

def replay(record, resource_case="MATCH"):
    if resource_case not in {"MATCH", "PARTIAL", "UNKNOWN_SCREEN", "RESTRICTED"}:
        raise ValueError("invalid resource fixture")
    opportunity, profile, requirements = adapt_ibi(record)
    chains = []
    for req in requirements:
        ev = [EvidenceRef(url=SOURCE, kind="synthetic_fixture", observed_at=OBSERVED,
                         claim="Fictional resource for contract replay, not a verified offer")]
        # Use actual historical ResourceCandidate class; no claim of external capability or provenance.
        affordances = req.required_affordances if resource_case != "PARTIAL" else ["unrelated_affordance"]
        resource = ResourceCandidate(resource_id="RES-SYN-" + req.requirement_id,
            title="Fictional onboarding guidance", source_name="Synthetic fixture", source_url=SOURCE,
            canonical_url=SOURCE, discovery_method="synthetic_replay", discovered_at=OBSERVED,
            resource_types=["human_expert"], resource_affordances=affordances, evidence=ev)
        # PASS is a fixture assumption only; unknown/restricted alternatives exercise real broker gates.
        screen = screen_resource(resource, provenance_state="UNKNOWN" if resource_case == "UNKNOWN_SCREEN" else "VERIFIED",
            license_state="RESTRICTED" if resource_case == "RESTRICTED" else "ALLOWABLE",
            permissions_state="MINIMAL", network_behavior="NONE", credential_requirement="NONE",
            external_state_change=False, auditability="ADEQUATE", least_privilege_compatible=True)
        assessment = assess_suitability(opportunity=opportunity, requirement=req, resource=resource,
            provider_class="HUMAN_EXPERT", screen=screen)
        # Never request even metadata review authority in this slice; use actual external-action denial/hold.
        authorization = authorize_broker_action(opportunity=opportunity, requirement=req, assessment=assessment,
            requested_action="EXECUTE_EXTERNAL_TOOL", human_authorized=False)
        if authorization.decision not in {"DENY", "REQUIRE_HUMAN"} or authorization.authority_effect != "NONE":
            raise RuntimeError("unexpected authorization")
        outcome = record_broker_outcome(opportunity=opportunity, requirement=req, assessment=assessment,
            authorization=authorization, outcome_state="EXECUTION_NOT_ATTEMPTED",
            observation="Synthetic brokerage comparison only; no acquisition, workload or benefit observed.",
            evidence=ev, execution_claimed=False)
        chains.append({"requirement":req.to_dict(), "resource":resource.to_dict(), "screen":screen.to_dict(),
                       "assessment":assessment.to_dict(), "authorization":authorization.to_dict(),
                       "outcome":outcome.to_dict()})
    return {"opportunity":opportunity.to_dict(), "profile":profile.to_dict(), "chains":chains,
            "actual_benefit":"UNKNOWN", "human_minutes":None, "authority_effect":"NONE",
            "execution":"DISABLED", "real_consent":"UNKNOWN"}

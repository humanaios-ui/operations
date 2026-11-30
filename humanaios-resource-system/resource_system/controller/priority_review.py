"""Top-three INTENT-OS priority projection over existing queue scores.

This is a read-only projection, not a scoring engine, eligibility decision,
Witness attestation, authorization, or execution mechanism.
"""
from __future__ import annotations

import re
from resource_system.contracts import validate

MAX_CASES = 100
TOP_LIMIT = 3
CASE_FIELDS = {
    "case_id", "title", "pursuit", "priority_score", "human_priority", "source_attached",
    "source_review_state", "portfolio_evidence_count", "case_plan_state",
    "geographic_eligibility",
}
PURSUIT = {"ACTIVE", "ON_HOLD", "ARCHIVED"}
HUMAN_PRIORITY = {"NONE", "PRIORITIZE", "DEPRIORITIZE"}
SOURCE_REVIEW = {
    "UNVERIFIED", "HUMAN_REPORTED_VERIFIED", "RECHECK_REQUIRED",
    "SOURCE_UNAVAILABLE", "CONFLICTING", "NOT_RELEVANT",
}
CASE_PLAN = {"NOT_BUILT", "BUILT", "IN_PROGRESS", "COMPLETE"}
GEOGRAPHY = {
    "UNKNOWN", "HUMAN_CONFIRMED_ELIGIBLE",
    "HUMAN_CONFIRMED_INELIGIBLE", "NOT_APPLICABLE",
}
CASE_ID = re.compile(r"[A-Za-z0-9_-]{1,100}")

QUESTION = {
    "SOURCE_NOT_ATTACHED": "Attach the authoritative source and confirm that it is the intended opportunity.",
    "SOURCE_REVIEW_REQUIRED": "Check the official source for current status, requirements, dates, location and terms.",
    "SOURCE_UNAVAILABLE": "Find an authoritative source or record why this opportunity cannot be verified.",
    "SOURCE_NOT_RELEVANT": "Replace the unrelated source or explain why this resource should be held.",
    "SOURCE_CONFLICT": "Resolve the conflicting source observations before pursuing this case.",
    "PORTFOLIO_EVIDENCE_NOT_LINKED": "Link the master-profile or portfolio evidence that supports the material requirements.",
    "CASE_PLAN_NOT_BUILT": "Build the case work plan, evidence map, gap questions and results record.",
    "GEOGRAPHIC_ELIGIBILITY_UNKNOWN": "Confirm whether the provider accepts the applicant's state of residence.",
    "GEOGRAPHICALLY_INELIGIBLE": "Record the source that establishes the location restriction; do not pursue unless the human identifies a valid alternative.",
    "EXTERNAL_WITNESS_CHALLENGE_NOT_RUN": "Ask the independent Witness to challenge the source and evidence mapping after reviewing the disclosure and granting per-request consent.",
}


def _validate_case(case: object) -> dict:
    if not isinstance(case, dict) or set(case) != CASE_FIELDS:
        raise ValueError("Unexpected priority case fields")
    case_id = case["case_id"]
    title = case["title"]
    if not isinstance(case_id, str) or not CASE_ID.fullmatch(case_id):
        raise ValueError("Invalid case ID")
    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 180:
        raise ValueError("Invalid case title")
    if any(ord(ch) < 32 for ch in title):
        raise ValueError("Control characters are not allowed in case titles")
    if not isinstance(case["pursuit"], str) or case["pursuit"] not in PURSUIT:
        raise ValueError("Invalid pursuit state")
    score = case["priority_score"]
    if score is not None and (type(score) is not int or not 0 <= score <= 60):
        raise ValueError("Priority score must be an existing integer score from 0 to 60")
    if not isinstance(case["human_priority"], str) or case["human_priority"] not in HUMAN_PRIORITY:
        raise ValueError("Invalid explicit human priority")
    if type(case["source_attached"]) is not bool:
        raise ValueError("source_attached must be boolean")
    if not isinstance(case["source_review_state"], str) or case["source_review_state"] not in SOURCE_REVIEW:
        raise ValueError("Invalid source review state")
    if not case["source_attached"] and case["source_review_state"] != "UNVERIFIED":
        raise ValueError("A source cannot be reviewed when no source is attached")
    count = case["portfolio_evidence_count"]
    if type(count) is not int or not 0 <= count <= 50:
        raise ValueError("Portfolio evidence count must be an integer from 0 to 50")
    if not isinstance(case["case_plan_state"], str) or case["case_plan_state"] not in CASE_PLAN:
        raise ValueError("Invalid case plan state")
    if not isinstance(case["geographic_eligibility"], str) or case["geographic_eligibility"] not in GEOGRAPHY:
        raise ValueError("Invalid geographic eligibility state")
    return dict(case)


def _review_item(case: dict, rank: int) -> dict:
    gaps = []
    if not case["source_attached"]:
        gaps.append("SOURCE_NOT_ATTACHED")
    elif case["source_review_state"] == "SOURCE_UNAVAILABLE":
        gaps.append("SOURCE_UNAVAILABLE")
    elif case["source_review_state"] == "CONFLICTING":
        gaps.append("SOURCE_CONFLICT")
    elif case["source_review_state"] == "NOT_RELEVANT":
        gaps.append("SOURCE_NOT_RELEVANT")
    elif case["source_review_state"] != "HUMAN_REPORTED_VERIFIED":
        gaps.append("SOURCE_REVIEW_REQUIRED")

    if case["portfolio_evidence_count"] == 0:
        gaps.append("PORTFOLIO_EVIDENCE_NOT_LINKED")
    if case["case_plan_state"] == "NOT_BUILT":
        gaps.append("CASE_PLAN_NOT_BUILT")
    if case["geographic_eligibility"] == "UNKNOWN":
        gaps.append("GEOGRAPHIC_ELIGIBILITY_UNKNOWN")
    elif case["geographic_eligibility"] == "HUMAN_CONFIRMED_INELIGIBLE":
        gaps.append("GEOGRAPHICALLY_INELIGIBLE")

    # This projection never calls the external Witness. It only prepares the
    # next challenge and keeps that state explicit.
    gaps.append("EXTERNAL_WITNESS_CHALLENGE_NOT_RUN")
    material_gaps = [gap for gap in gaps if gap != "EXTERNAL_WITNESS_CHALLENGE_NOT_RUN"]
    source_standing = (
        "HUMAN_REPORTED_NOT_INDEPENDENT"
        if case["source_review_state"] == "HUMAN_REPORTED_VERIFIED"
        else "NOT_INDEPENDENTLY_VERIFIED"
    )
    if case["source_review_state"] == "SOURCE_UNAVAILABLE":
        source_standing = "SOURCE_UNAVAILABLE"
    elif case["source_review_state"] == "CONFLICTING":
        source_standing = "SOURCE_CONFLICT"
    elif case["source_review_state"] == "NOT_RELEVANT":
        source_standing = "SOURCE_NOT_RELEVANT"
    elif case["source_review_state"] == "RECHECK_REQUIRED":
        source_standing = "SOURCE_RECHECK_REQUIRED"

    return {
        "case_id": case["case_id"],
        "title": case["title"].strip(),
        "rank": rank,
        "priority_score": case["priority_score"],
        "priority_score_state": "PROVISIONAL_EXISTING_SCORE",
        "human_priority": case["human_priority"],
        "pursuit": case["pursuit"],
        "source_attached": case["source_attached"],
        "source_review_state": case["source_review_state"],
        "source_verification_standing": source_standing,
        "portfolio_evidence_count": case["portfolio_evidence_count"],
        "case_plan_state": case["case_plan_state"],
        "geographic_eligibility": case["geographic_eligibility"],
        "review_state": "NEEDS_PREPARATION" if material_gaps else "READY_FOR_EXTERNAL_WITNESS_CHALLENGE",
        "gaps": gaps,
        "questions": [QUESTION[gap] for gap in gaps],
        "witness_preflight": "LOCAL_DETERMINISTIC_ONLY",
        "external_witness_state": "NOT_CALLED",
        "eligibility": "NOT_ASSESSED",
        "authority_effect": "NONE",
        "execution": "DISABLED",
    }


def project_priority_review(cases: object) -> dict:
    """Select the three highest existing active priority scores and expose gaps.

    Scores are consumed, never calculated or changed here. Ties are stable by
    case ID. Held, archived, unranked and zero-score cases are not pushed to
    Overview; they remain in the Work Queue / full Priority Review.
    """
    if not isinstance(cases, list) or len(cases) > MAX_CASES:
        raise ValueError("Priority review accepts at most 100 cases")
    normalized = [_validate_case(case) for case in cases]
    ids = [case["case_id"].casefold() for case in normalized]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate case ID")

    ranked = [
        case for case in normalized
        if case["pursuit"] == "ACTIVE"
        and case["priority_score"] is not None
        and case["priority_score"] > 0
    ]
    preference_order = {"PRIORITIZE": 0, "NONE": 1, "DEPRIORITIZE": 2}
    ranked.sort(key=lambda case: (-case["priority_score"],
                                  preference_order[case["human_priority"]],
                                  case["title"].casefold(),
                                  case["case_id"].casefold()))
    selected = ranked[:TOP_LIMIT]
    items = [_review_item(case, index + 1) for index, case in enumerate(selected)]

    result = {
        "schema_version": "1.0",
        "case_count": len(normalized),
        "ranked_active_count": len(ranked),
        "selected_count": len(items),
        "not_selected_count": max(0, len(ranked) - len(items)),
        "excluded_count": len(normalized) - len(ranked),
        "items": items,
        "ranking_basis": "EXISTING_SCORE_THEN_EXPLICIT_HUMAN_PREFERENCE_NO_NEW_SCORING",
        "witness_preflight": "LOCAL_DETERMINISTIC_ONLY",
        "external_witness_state": "NOT_CALLED",
        "profile_content_read": False,
        "portfolio_content_read": False,
        "eligibility": "NOT_ASSESSED",
        "authority_effect": "NONE",
        "execution": "DISABLED",
    }
    validate("priority_review", result)
    return result

[executed on device: Carlys-MacBook-Air.local (d52c53f6-e605-49f3-a35f-793f0a709e9b)]
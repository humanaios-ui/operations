"""Thin, read-only INTENT-OS objective projection over existing Resource Miner candidates.

Candidate text is untrusted data, not instructions or authorization.
This module makes no network requests, does not assess eligibility and has no writes.
"""
from __future__ import annotations

from datetime import date
import hashlib
import ipaddress
import json
import re
from urllib.parse import urlsplit

from .compute_demand import PROVIDERS, classify_provider, is_compute_objective, observation_time
from .models import HELD_SOURCE_STATUSES
from .source_risk import promotional_claim_flags
from .query_quality import (
    blocked_resource_types, fuse_rankings, has_exact_anchors, query_terms,
)

MAX_OBJECTIVE = 500
MAX_ROWS = 500
PUBLIC_SOURCES = {"HumanAIOS Funding Pipeline", "DEV Community"}
# These source states are holds, NOT proof the program is closed or the applicant is ineligible.
# Extends the shared set from models (which carries SOURCE_CONFLICT) instead of
# shadowing it, so a conflicting source can never surface as an actionable lead.
HELD_SOURCE_STATUSES = HELD_SOURCE_STATUSES | {"UNVERIFIED_RECHECK"}


def _words(value: str) -> set[str]:
    return query_terms(value)


def _public_https(value: object) -> str | None:
    if not isinstance(value, str) or len(value) > 2000:
        return None
    try:
        parsed = urlsplit(value)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            return None
        host = parsed.hostname.lower().rstrip(".")
        # Reject literal IP targets, including public IPs (official source links
        # should be hostnames). No DNS fetch is performed by this projection.
        try:
            ipaddress.ip_address(host)
            return None
        except ValueError:
            pass
        if (
            "." not in host
            or host == "localhost"
            or host.endswith((
                ".localhost", ".local", ".internal", ".lan", ".home",
                ".test", ".invalid", ".nip.io", ".sslip.io",
                ".localtest.me", ".lvh.me",
            ))
            or re.fullmatch(r"[0-9.]+", host)
            or host.startswith("0x")
            or parsed.port not in (None, 443)
        ):
            return None
    except ValueError:
        return None
    return value


def _is_expired(row: dict) -> bool:
    if row.get("route") == "ARCHIVE" or row.get("status") == "CLOSED_OR_STALE":
        return True
    # Explicit observed source failures require recheck; they do not prove closure.
    # This only applies when an upstream row carries the verified status field.
    if row.get("source_verification_status") in HELD_SOURCE_STATUSES:
        return True
    deadline = row.get("deadline")
    if isinstance(deadline, str):
        try:
            return date.fromisoformat(deadline) < date.today()
        except ValueError:
            return False
    return False



def _verification_state(row: dict) -> tuple[str, str]:
    """Conservative source-review view; never asserts verified availability."""
    source = row.get("source_verification_status")
    if source == "SOURCE_CONFLICT":
        return "CONFLICTING", "SOURCE_CONFLICT"
    if source in {"SOURCE_UNAVAILABLE", "LINK_FAILED_404"}:
        return "UNAVAILABLE", source
    if source in {"ROLE_NOT_LISTED", "RECHECK_REQUIRED"}:
        return "UNKNOWN", source

    # A declared validity end is a negative freshness boundary, not proof
    # that any source or applicant was ever independently verified.
    valid_until = row.get("source_evidence_valid_until")
    if isinstance(valid_until, str):
        try:
            if date.fromisoformat(valid_until) < date.today():
                return "STALE", "EVIDENCE_EXPIRED"
        except ValueError:
            pass
    deadline = row.get("deadline")
    if isinstance(deadline, str):
        try:
            if date.fromisoformat(deadline) < date.today():
                return "STALE", "DEADLINE_PASSED"
        except ValueError:
            pass
    if row.get("route") == "ARCHIVE" or row.get("status") == "CLOSED_OR_STALE":
        return "STALE", "ARCHIVED_OR_STALE_CANDIDATE"
    return "UNKNOWN", "CURRENT_SOURCE_NOT_INDEPENDENTLY_VERIFIED"


def evaluate_objective(objective: str, rows: list[dict], *, source_mode: str,
                       source_status: str, source_warning: str = "",
                       device_profile: dict | None = None, observed_now: str | None = None,
                       provider_id: str | None = None, source_error: str | None = None,
                       compatible_only: bool = False,
                       compensation_filter: str | None = None) -> dict:
    """Rank candidate discovery observations against a human objective.

    There is no eligibility determination, ranking authorization, or application.
    Results are not a live confirmation that a program remains open.
    """
    if not isinstance(objective, str) or not 3 <= len(objective.strip()) <= MAX_OBJECTIVE:
        raise ValueError("Describe what you need in 3 to 500 characters.")
    if source_mode not in {"live", "snapshot"}:
        raise ValueError("source_mode must be live or snapshot.")
    if not isinstance(rows, list):
        raise ValueError("Candidate data is unavailable.")
    objective = " ".join(objective.split())
    wanted = _words(objective)
    if not wanted:
        raise ValueError("Please add a specific goal, such as grants, training, or compute credits.")

    compute_only = (is_compute_objective(objective) or provider_id is not None
                    or compatible_only or compensation_filter is not None)
    if device_profile is not None and not isinstance(device_profile, dict):
        raise ValueError("device_profile must be an object.")
    now = observation_time(observed_now) if compute_only else None
    source_unavailable = compute_only and (bool(source_error) or source_status == "SOURCE_UNAVAILABLE")
    if source_unavailable:
        source_status = "SOURCE_UNAVAILABLE"
        rows = []

    matches = []
    verification_cases = []
    omitted = 0
    unexamined_count = max(0, len(rows) - MAX_ROWS)
    allowed_sources = PROVIDERS if compute_only else PUBLIC_SOURCES
    for row in rows[:MAX_ROWS]:
        if not isinstance(row, dict) or row.get("source_name") not in allowed_sources:
            omitted += 1
            continue
        # Preserve a negative source correction through the user-facing search.
        # A proposed official recheck cannot self-release a held lead.
        held = row.get("source_verification_status") in HELD_SOURCE_STATUSES
        url = _public_https(row.get("primary_source_url") or row.get("canonical_url") or row.get("source_url"))
        if not url:
            omitted += 1
            continue
        compute_fields = {}
        if compute_only:
            compute_fields = classify_provider(row, url, device_profile or {}, now)
            if (compute_fields is None
                    or (provider_id is not None and row.get("resource_id") != provider_id)
                    or (compatible_only and (
                        compute_fields["source_verification"] == "REVERIFICATION_REQUIRED"
                        or compute_fields["hardware_fit"] not in {
                            "MEETS_RECOMMENDED_SPECS", "MEETS_HOST_PREREQUISITES",
                        }
                    ))
                    or (compensation_filter is not None and (
                        compute_fields["compensation_kind"] != compensation_filter
                        or compute_fields["source_verification"] == "REVERIFICATION_REQUIRED"
                    ))):
                omitted += 1
                continue
        title = str(row.get("title") or "")[:180]
        desc = str(row.get("description") or "")[:550]
        tags = row.get("tags") if isinstance(row.get("tags"), list) else []
        types = row.get("resource_types") if isinstance(row.get("resource_types"), list) else []
        affordances = row.get("resource_affordances") if isinstance(row.get("resource_affordances"), list) else []
        needs = row.get("need_matches") if isinstance(row.get("need_matches"), list) else []
        terms = " ".join(str(v)[:80] for v in [*tags[:30], *types[:15], *affordances[:15]])
        labels = " ".join(
            str(n.get("label") or "")[:80] for n in needs[:10] if isinstance(n, dict)
        )
        # Only explicit negative mechanism constraints filter candidate types.
        if blocked_resource_types(objective) & {
            str(value).casefold() for value in types
        }:
            omitted += 1
            continue
        # Never approximate a structured ID from loose semantic tokens.
        candidate_id = str(row.get("resource_id") or "")[:100]
        if not has_exact_anchors(objective, " ".join(
            (candidate_id, title, desc, terms, labels)
        )):
            continue
        title_hits = wanted & _words(title)
        taxonomy_hits = wanted & _words(" ".join((terms, labels)))
        other_hits = wanted & _words(" ".join((candidate_id, desc, terms, labels)))
        hits = title_hits | other_hits
        if not hits and not compute_only:
            continue
        verification_state, reason_code = _verification_state(row)
        # A held lead that matches the objective stays visible as a
        # review-only case with a bounded reason code, never as an
        # actionable discovery row.
        if (held or _is_expired(row)
                or (verification_state == "STALE" and not compute_fields)):
            # Keep a bounded reason code in the public response, never raw
            # source notes, evidence text, or application authority.
            verification_cases.append({
                "resource_id": candidate_id,
                "verification_state": verification_state,
                "reason_code": reason_code,
                "action": "Review the authoritative source before pursuing.",
            })
            omitted += 1
            continue
        if compute_fields.get("source_verification") == "REVERIFICATION_REQUIRED":
            verification_state, reason_code = "STALE", "EVIDENCE_EXPIRED"
        score = 3 * len(title_hits) + len(other_hits)
        matches.append({
            **compute_fields,
            "resource_id": candidate_id,
            "title": title,
            "description": desc[:280],
            "review_flags": promotional_claim_flags(" ".join((title, desc))),
            "review_flags_kind": "TEXT_PATTERN_MATCH_NOT_FRAUD_DETERMINATION",
            "source_name": row["source_name"],
            "source_url": url,
            "observed_at": str(row.get("discovered_at") or "")[:50],
            "last_verified_at": str(row.get("last_verified_at") or "")[:50] or None,
            "deadline": row.get("deadline") if isinstance(row.get("deadline"), str) else None,
            "route": row.get("route") if row.get("route") in {"VERIFY_NOW", "WATCH"} else "WATCH",
            "matched_terms": sorted(hits),
            "relevance_score": score,
            "_taxonomy_hit_count": len(taxonomy_hits),
            "eligibility_assessed": False,
            "verification_state": verification_state,
            "verification_reason_code": reason_code,
            "action": "Review official source and verify current rules before pursuing.",
        })
    # One visible result per resource identity, independent of repeated feeds.
    # Use the first eligible observation rather than merging unverified claims.
    unique_matches: dict[str, dict] = {}
    for match in matches:
        unique_matches.setdefault(match["resource_id"], match)
    duplicate_count = len(matches) - len(unique_matches)
    # The same identity cannot remain an actionable discovery row if a
    # separate snapshot row for that identity has an explicit source hold.
    held_ids = {r["resource_id"] for r in verification_cases if r["resource_id"]}
    matches = fuse_rankings(
        [r for r in unique_matches.values() if r["resource_id"] not in held_ids]
    )
    verification_cases = list({
        r["resource_id"]: r for r in verification_cases
    }.values())
    verification_cases.sort(key=lambda r: (r["resource_id"], r["reason_code"]))
    shown = matches  # Bounded by MAX_ROWS; browser reveals ten at a time.
    receipt_input = json.dumps({
        "objective": objective, "mode": source_mode, "status": source_status,
        "candidates": shown, "verification_cases": verification_cases,
        "unexamined_count": unexamined_count,
        **({"device_profile": device_profile, "provider_id": provider_id,
            "compatible_only": compatible_only, "compensation_filter": compensation_filter}
           if compute_only else {}),
    }, sort_keys=True, separators=(",", ":"))
    return {
        "objective": objective,
        "status": ("PARTIAL_CANDIDATES_FOR_HUMAN_REVIEW" if shown else "PARTIAL_SEARCH_NO_MATCH") if unexamined_count else ("CANDIDATES_FOR_HUMAN_REVIEW" if shown else "NO_SUPPORTED_MATCH"),
        "source_mode": source_mode,
        **({"work_availability": "UNKNOWN"} if source_unavailable else {}),
        "source_status": source_status,
        "source_warning": (source_warning + (" Search incomplete: " + str(unexamined_count) + " source row(s) were not examined." if unexamined_count else "")).strip(),
        "candidates": shown,
        "verification_cases": verification_cases,
        "verification_case_count": len(verification_cases),
        "matched_count": len(matches),
        "shown_count": len(shown),
        "excluded_count": omitted,
        "duplicate_resource_ids_excluded": duplicate_count,
        "unexamined_count": unexamined_count,
        "eligibility": "NOT_ASSESSED",
        "verification": "Discovery only. Links, deadlines, applicant eligibility and availability must be checked with the official source.",
        "authority": "NONE",
        "execution": "DISABLED",
        "receipt_sha256": hashlib.sha256(receipt_input.encode("utf-8")).hexdigest(),
        "receipt_kind": "UNSIGNED_INPUT_AND_SELECTION_DIGEST_NOT_AN_ATTESTATION",
        "ranking_strategy": "LEXICAL_PLUS_DECLARED_TAXONOMY_RRF_K60_V1",
        "retrieval_scope": "COLLECTED_PUBLIC_CANDIDATES_ONLY_NOT_OPEN_WEB_SEARCH",
        "language_support": "BOUNDED_ENGLISH_SPANISH_TERMS_NOT_GENERAL_TRANSLATION",
        "source_diversity": {
            "visible_sources": len({row["source_name"] for row in shown}),
            "visible_source_urls": len({row["source_url"] for row in shown}),
        },
    }

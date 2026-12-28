from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .models import EvidenceRef, ResourceCandidate

MONEY_RE = re.compile(r"\$\s*([0-9][0-9,]*(?:\.\d{1,2})?)\s*([kKmM])?\b")
DATE_RE = re.compile(
    r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+"
    r"(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d{2})\b",
    re.I,
)
TRACKING_QUERY_KEYS = {"tracking", "gclid", "dclid", "fbclid", "msclkid", "mc_cid", "mc_eid"}

SOURCE_CATEGORY_TYPE_ALIASES: dict[str, str] = {
    "contest": "competition",
    "research_grant": "grant",
    "compute_credit": "compute_credit",
    "free_infra": "free_infrastructure",
    "free_api": "api_access",
    "paid_work": "paid_work",
    "publishing": "dissemination_access",
    "fellowship": "fellowship",
    "privacy_tool": "privacy_tool",
    "open_source_tool": "open_source_tool",
    "external_service": "external_service",
}

TYPE_AFFORDANCES: dict[str, tuple[str, ...]] = {
    "competition": ("competition_access",),
    "bounty": ("bounty_income",),
    "grant": ("project_funding",),
    "fellowship": ("self_labor_support", "research_access"),
    "scholarship": ("education_funding",),
    "rebate": ("cost_recovery",),
    "financing": ("borrowed_capital",),
    "compute_credit": ("compute_capacity",),
    "free_infrastructure": ("infrastructure_capacity",),
    "api_access": ("api_capacity",),
    "hardware_access": ("hardware_access",),
    "paid_work": ("earned_income",),
    "procurement": ("contract_revenue",),
    "training": ("skill_development",),
    "research_access": ("research_access",),
    "dissemination_access": ("dissemination_access",),
    # Privacy-tool capabilities must be supported by candidate evidence below;
    # the broad type alone cannot establish a specific control.
    "privacy_tool": (),
    # Resource type is not proof of a license, capability, or permission.
    "open_source_tool": (),
    "external_service": (),
}

PRIVACY_AFFORDANCE_RULES: dict[str, tuple[str, ...]] = {
    "data_minimization": (
        "data minimization",
        "data minimisation",
        "minimize data",
        "minimise data",
        "data removal",
    ),
    "redaction": ("redaction", "redact", "pii masking", "mask pii"),
    "identifier_compartmentalization": (
        "compartmentalization",
        "compartmentalisation",
        "identifier alias",
        "email alias",
        "account separation",
    ),
    "profile_visibility_control": (
        "profile visibility",
        "visibility control",
        "audience control",
        "private profile",
    ),
    "local_processing": (
        "local processing",
        "on-device",
        "on device",
        "client-side",
        "client side",
        "runs locally",
        "offline processing",
    ),
}

TYPE_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("competition", ("challenge", "contest", "hackathon", "competition", "prize")),
    ("bounty", ("bounty", "bug bounty")),
    ("grant", ("grant", "funding opportunity", "award")),
    ("fellowship", ("fellowship",)),
    ("scholarship", ("scholarship", "tuition")),
    ("rebate", ("rebate", "incentive", "tax credit")),
    ("financing", ("loan", "line of credit", "capital access", "financing")),
    ("compute_credit", ("cloud credit", "compute credit", "gpu credit", "api credit")),
    ("free_infrastructure", ("free infrastructure", "free infra", "free tier", "hosting credit", "database credit")),
    ("api_access", ("free api", "api access", "model api", "api tier")),
    ("hardware_access", ("hardware access", "hardware discount", "equipment access", "robotics access")),
    ("paid_work", ("paid work", "consulting", "paid study", "paid project")),
    ("procurement", ("rfp", "request for proposal", "procurement", "contract opportunity", "solicitation")),
    ("training", ("training", "certification", "credential")),
    ("research_access", ("dataset", "research access", "lab access", "model access")),
    ("dissemination_access", ("publishing", "publication support", "publication access")),
    ("privacy_tool", ("privacy tool", "privacy control", "redaction tool")),
]


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _is_tracking_key(key: str) -> bool:
    lowered = key.lower()
    return lowered.startswith("utm_") or lowered in TRACKING_QUERY_KEYS


def canonicalize_url(url: str) -> str:
    """Normalize transport noise without collapsing semantic query identity."""
    parts = urlsplit(url.strip())
    scheme = (parts.scheme or "https").lower()
    netloc = parts.netloc.lower()
    path = parts.path.rstrip("/") or "/"
    query_pairs = [
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if not _is_tracking_key(key)
    ]
    query = urlencode(sorted(query_pairs), doseq=True)
    return urlunsplit((scheme, netloc, path, query, ""))


def stable_resource_id(url: str) -> str:
    return "RES-" + hashlib.sha256(canonicalize_url(url).encode("utf-8")).hexdigest()[:16].upper()


def cash_mentions(text: str) -> list[float]:
    values: list[float] = []
    for amount, suffix in MONEY_RE.findall(text or ""):
        value = float(amount.replace(",", ""))
        if suffix.lower() == "k":
            value *= 1_000
        elif suffix.lower() == "m":
            value *= 1_000_000
        if value not in values:
            values.append(value)
    return values


def extract_dates(text: str) -> list[str]:
    out: list[str] = []
    for month, day, year in DATE_RE.findall(text or ""):
        try:
            parsed = datetime.strptime(f"{month} {day} {year}", "%B %d %Y").date().isoformat()
        except ValueError:
            continue
        if parsed not in out:
            out.append(parsed)
    return out


def extract_deadline(text: str) -> str | None:
    """Extract an explicit date near deadline/closing language without treating later announcement dates as deadlines."""
    if not text:
        return None
    deadline_words = re.compile(r"\b(deadline|due|ends?|closes?|apply by|submit by|submissions? due|entry period ends)\b", re.I)
    candidates: list[tuple[int, str]] = []
    for match in DATE_RE.finditer(text):
        start = max(0, match.start() - 100)
        end = min(len(text), match.end() + 100)
        window = text[start:end]
        if not deadline_words.search(window):
            continue
        month, day, year = match.group(1), match.group(2), match.group(3)
        try:
            parsed = datetime.strptime(f"{month} {day} {year}", "%B %d %Y").date().isoformat()
        except ValueError:
            continue
        local_dates_start = match.start() - start
        distances = [abs(m.start() - local_dates_start) for m in deadline_words.finditer(window)]
        distance = min(distances) if distances else 9999
        candidates.append((distance, parsed))
    if not candidates:
        return None
    candidates.sort(key=lambda x: (x[0], x[1]))
    return candidates[0][1]


def _taxonomy_text(value: str) -> str:
    return re.sub(r"[_-]+", " ", value.lower()).strip()


def _source_category_key(value: str) -> str:
    return re.sub(r"[\s-]+", "_", value.lower()).strip("_")


def classify_types(
    text: str,
    tags: list[str] | None = None,
    source_category: str | None = None,
) -> list[str]:
    haystack = " ".join(
        [text or "", *(_taxonomy_text(str(tag)) for tag in (tags or []))]
    ).lower()
    explicit = (
        SOURCE_CATEGORY_TYPE_ALIASES.get(_source_category_key(source_category))
        if source_category
        else None
    )
    # A canonical source category names the resource mechanism and is
    # authoritative. Descriptive text may mention training, grants, compute,
    # or other downstream benefits without changing what the resource *is*.
    if explicit:
        return [explicit]

    out = [kind for kind, needles in TYPE_RULES if any(n in haystack for n in needles)]
    return out or ["general_resource"]


def classify_affordances(
    resource_types: list[str],
    evidence_text: str = "",
) -> list[str]:
    affordances: set[str] = set()
    for resource_type in resource_types:
        affordances.update(TYPE_AFFORDANCES.get(resource_type, ()))
    if "privacy_tool" in resource_types:
        evidence = evidence_text.casefold()
        for affordance, phrases in PRIVACY_AFFORDANCE_RULES.items():
            if any(phrase in evidence for phrase in phrases):
                affordances.add(affordance)
    return sorted(affordances)


def normalize_generic(
    *,
    title: str,
    url: str,
    source_name: str,
    discovery_method: str,
    description: str = "",
    sponsor: str = "",
    published_at: str | None = None,
    tags: list[str] | None = None,
    body_text: str = "",
    primary_source_url: str | None = None,
    observed_at: str | None = None,
    raw: dict[str, Any] | None = None,
    source_category: str | None = None,
    mine_id: str = "",
    mine_name: str = "",
    mine_url: str | None = None,
    opportunity_identity: str = "",
    opportunity_id: str = "",
    opportunity_token: str = "",
    opportunity_kind: str = "",
    opportunity_source_kind: str = "",
) -> ResourceCandidate:
    observed_at = observed_at or utcnow_iso()
    canonical = canonicalize_url(url)
    combined = "\n".join([title, description, body_text])
    deadline = extract_deadline(combined)
    resource_types = classify_types(combined, tags, source_category)
    return ResourceCandidate(
        resource_id=stable_resource_id(canonical),
        title=title.strip(),
        source_name=source_name,
        source_url=url,
        canonical_url=canonical,
        discovery_method=discovery_method,
        discovered_at=observed_at,
        description=description.strip(),
        sponsor=sponsor.strip(),
        published_at=published_at,
        deadline=deadline,
        resource_types=resource_types,
        resource_affordances=classify_affordances(resource_types, combined),
        tags=sorted({str(x).lower() for x in (tags or []) if str(x).strip()}),
        value_text="; ".join(m.group(0) for m in MONEY_RE.finditer(combined)),
        cash_mentions_usd=cash_mentions(combined),
        primary_source_url=primary_source_url,
        evidence=[EvidenceRef(url=url, kind="discovery", observed_at=observed_at, claim="Resource candidate discovered")],
        mine_id=mine_id.strip(),
        mine_name=mine_name.strip(),
        mine_url=mine_url,
        opportunity_identity=opportunity_identity.strip(),
        opportunity_id=opportunity_id.strip(),
        opportunity_token=opportunity_token.strip(),
        opportunity_kind=opportunity_kind.strip(),
        opportunity_source_kind=opportunity_source_kind.strip(),
        raw=raw or {},
    )

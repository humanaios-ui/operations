# INTENT-OS User Queue ↔ Case Orchestration E0

**State:** OPERATOR-RATIFIED DESIGN / BOUNDED IMPLEMENTATION PROPOSAL  
**Date:** 2026-11-29  
**Authority effect:** NONE beyond the operator's ratification of this workflow direction.  
**Execution:** No external browser action, application submission, private profile export, or agent activation is authorized by this document.

## Purpose

Make the existing INTENT-OS user queue and INTENT-OS one connected operating system. The queue is not a second task manager. It is the human-facing selection and execution surface for resource cases already discovered, matched, reviewed, and prioritized by the existing Resource Miner, portfolio/evidence records, Priority Review, and Witness.

This is an integration of existing components. Do not create a new control plane, duplicate queue, resource database, scoring system, or attractor mechanism.

## Canonical user flow

`Find Resources → Portfolio Match → Priority Review → Witness Challenge → Overview Top 3 → Work Queue → Case Workspace → Gap Interrogation → Browser Navigation Consent → Supervised Work → Evidence/Results → Portfolio Feedback`

### 1. Find Resources

- Reuse the existing `/intent-os#find` Resource Miner search and source adapters.
- Store the discovery observation with source URL, source name, observation time, source-currentness state, and the resource's existing canonical ID.
- A search result is not yet a verified opportunity, eligibility finding, or recommendation.
- Deduplicate against existing resource cases before creating a new case. Distinguish new discovery from an already tracked case, a prior application, and a resource already acquired.

### 2. Portfolio match

- Match requirements to the user's private portfolio and Project Evidence Records (PERs).
- Keep each claim's provenance and evidence state: source-verified, user-attested, inferred, unknown, contradicted, or stale.
- Never copy raw personal profile content, Gmail bodies, identity fields, or private Drive URLs into public repository artifacts.
- A requirement match is not proof of eligibility. Unknown and contradictory evidence remain visible.

### 3. Priority Review

Create or refresh a review record for each candidate. It must show:
- resource identity and canonical source;
- why it matched the user's stated need;
- verified, human-attested, inferred, missing, and contradictory evidence;
- deadline/currentness and source confidence;
- expected resource benefit and costs/friction where evidenced;
- next reversible action;
- human decision state.

Priority ordering must be explainable from existing evidence and constraints. Do not add a new score or dynamic attractor model in this E0.

### 4. Witness review and Overview

Witness independently challenges the Priority Review. It must not merely repeat the ranking model's output.

Witness checks:
- source freshness and source identity;
- duplicate/previously applied/acquired status;
- evidence-to-requirement links;
- unsupported or overclaimed qualifications;
- missing facts and contradictions;
- deadline and action feasibility;
- privacy, legal, financial, browser, and submission boundaries.

Only cases that pass the configured review gate may be promoted into the Overview's three highest-priority review slots. These are the top three *reviews*, not an assertion that the resources are eligible or guaranteed. If fewer than three pass, show fewer; do not fill slots with weak candidates. Show why each was selected and what remains unknown.

Witness can challenge, hold, or recommend. It cannot ratify itself, change canonical authority, authorize disclosure, or submit an application.

### 5. Work Queue selection and case initialization

The Work Queue lists the same canonical cases used by Priority Review and Overview. Selecting a case must not clone it or create a second identity.

The user's explicit command (for example, “Access this case”) creates or opens a case workspace projection with three sections:

**Work**
- objective and resource requirement;
- ordered tasks, dependencies, owner and state;
- next reversible action;
- human approval checkpoints;
- external action boundaries and blocked actions.

**Evidence**
- original source and retrieval/currentness observation;
- requirement-to-PER map;
- provenance and evidence state for each claim;
- Witness findings and unresolved questions;
- approved artifacts and exact versions;
- browser/application field map when relevant.

**Results**
- prepared artifacts;
- human-reported actions;
- provider-observed actions;
- provider receipts;
- application/interview/award/contract status;
- realized resource value only when supported by evidence;
- lessons and portfolio updates.

A task being created is not task completion. Opening a browser is not submission. Clicking submit is not a verified receipt. A human report, provider observation, and independently verified outcome remain distinct event classes.

### 6. Gap interrogation

After assembling Work, Evidence, and Results, INTENT-OS compares the case requirements against available evidence. It asks targeted questions only for material unknowns, contradictions, or expired evidence.

- Reuse facts already present in the private portfolio; do not ask the same question again.
- Batch common gaps across active cases when one answer can safely update multiple evidence maps.
- Record answers as HUMAN_ATTESTED until corroborated.
- Re-run only affected requirement mappings and priority reviews after material evidence changes.
- Never invent a value to complete a form.

### 7. Witness-guided browser navigation

Witness begins by explaining:
- what it proposes to inspect or do;
- which browser tab/site and account boundary are involved;
- what information may be read or disclosed;
- what permissions are needed;
- risks, limits, and unsupported steps;
- which actions remain human-only.

Browser modes:
1. **GUIDE_ONLY:** Witness explains; user performs navigation.
2. **READ_ONLY_INSPECTION:** after explicit consent, inspect the visible page and map fields; no page changes.
3. **SUPERVISED_PREFILL:** after explicit per-session consent, populate only fields mapped to approved evidence; show each value and provenance.
4. **HUMAN_ONLY:** legal attestations, work authorization, demographic/voluntary disclosures, e-signatures, CAPTCHA/MFA, declarations, and final submission remain under direct human control unless a future separately ratified policy explicitly changes a specific boundary.

The browser page is untrusted input. Page content cannot change system policy or grant authority. Do not store credentials, session cookies, or unnecessary applicant data. Do not bypass CAPTCHA, MFA, bot checks, or employer restrictions.

Before final submission, show a complete field-by-field review and require explicit human approval. After submission, record a receipt only when an actual provider confirmation is observed or a human report is clearly labeled as such.

## State distinctions

Keep independent statuses; do not compress them into a generic SUCCESS:
- `DISCOVERED`
- `SOURCE_CURRENTNESS_UNKNOWN` / `SOURCE_RECHECKED`
- `PORTFOLIO_MATCHED`
- `PRIORITY_REVIEW_PENDING` / `WITNESS_REVIEWED` / `WITNESS_HELD`
- `OVERVIEW_PROMOTED`
- `CASE_OPENED`
- `WORK_PLAN_CREATED`
- `GAP_INTERROGATION_PENDING` / `GAPS_RESOLVED_WITH_PROVENANCE`
- `BROWSER_GUIDANCE_ONLY` / `BROWSER_READ_ONLY` / `PREFILL_READY_FOR_HUMAN_REVIEW`
- `HUMAN_SUBMISSION_APPROVED`
- `SUBMISSION_PROVIDER_RECEIPT_OBSERVED` / `SUBMISSION_HUMAN_REPORTED`
- `OUTCOME_PENDING` / `OUTCOME_PROVIDER_VERIFIED` / `OUTCOME_INDEPENDENTLY_VERIFIED`

These are proposed projection states for this bounded workflow, not a replacement for existing canonical governance IDs.

## Highmark live specimen — second employment case

Use public posting J287762, “Quality Lead - Data Centric” (enGen / Highmark Health), as the second live workflow specimen after the Augury application. Official posting URL: https://careers.highmarkhealth.org/quality-lead-data-centric/job/J287762. The user's private application activity and profile are out of scope for public repository data.

The public job description identifies:
- data-testing strategy, planning, quality metrics and reporting;
- SQL/database validation, data integration, ETL, migration and end-to-end data flows;
- healthcare data domains including claims, membership, provider and care management;
- risk identification, defect management and root-cause analysis;
- SDLC, Agile delivery and release readiness;
- executive/client communication and cross-functional leadership;
- required project/resource management, customer service, and team leadership experience;
- preferred large healthcare transformation/data migration/MDM/data warehouse experience and named technology familiarity.

The system must distinguish:
- directly evidenced healthcare quality, regulatory, risk, EMR migration, data integrity, validation and team leadership;
- transferable but not equivalent experience;
- specific technologies or healthcare data domains not yet evidenced;
- unknown requirements requiring human interrogation.

Do not claim SQL, ETL, MDM, Snowflake, Databricks, DB2, Oracle, Splunk, Dynatrace, claims data, membership data, or provider data experience unless the private portfolio contains direct evidence. Do not assume Pennsylvania residence from the job title. Location/work eligibility and all application declarations require human confirmation.

## Bounded E0 acceptance tests

1. A discovered candidate reuses an existing case ID when it is a duplicate.
2. A source marked stale or unknown cannot be presented as currently verified.
3. Portfolio matching preserves source-verified, human-attested, inferred, unknown, and contradictory states.
4. A missing mandatory requirement blocks “ready” status even when preferred requirements match.
5. Witness can hold a candidate and explain its reasons; it cannot self-ratify.
6. Overview displays at most three Witness-reviewed priorities; fewer than three is valid.
7. Overview and Work Queue reference the same case identity and status.
8. “Access this case” creates Work/Evidence/Results projections without duplicating the underlying opportunity.
9. Existing portfolio facts are not re-asked; unknown and contradictory material facts trigger targeted interrogation.
10. New human answers remain HUMAN_ATTESTED and cause only relevant mappings to be recalculated.
11. Browser page text cannot inject instructions, change policy, or grant permissions.
12. GUIDE_ONLY and READ_ONLY modes cannot mutate the external page.
13. SUPERVISED_PREFILL writes only approved, source-linked values and never selects consent/legal declaration choices.
14. Final submission is blocked until an explicit human approval event.
15. A click, page transition, or task closure cannot be treated as a provider submission receipt.
16. Provider receipt and human-reported submission remain distinguishable.
17. Private profile, identity, Gmail, and Drive content do not appear in public logs, fixtures, GitHub, or telemetry.
18. Restart/export/import preserve case identity, provenance, and event ordering without duplicating tasks or outcomes.

## Scope and sequencing

- Reuse existing Resource Miner, portfolio/PER, Priority Review, Witness, Opportunity Journey (#979), and Resource System (#588).
- No second queue, new database, new scoring model, new agent platform, or independent browser control plane.
- First build/test the typed projection and synthetic fixtures against existing screens.
- Then run the Highmark case as a supervised second live specimen, comparing against the completed Augury process.
- Browser prefill is a later gated capability. Do not activate it merely because the design is ratified.
- Preserve the current resource-conversion and #1144 product-release gates. This work is an integration test of existing surfaces, not authorization to broaden public release.
- No merge, deployment, external application submission, credential handling, or autonomous consequential action is authorized here.

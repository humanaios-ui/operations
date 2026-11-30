# INTENT-OS user queue → priority → case lifecycle E0

**Status:** Z1 implementation proposal; local deterministic projection only.  
**Parent work:** Resource System #588; Opportunity Journey #979; application workflow #1135; Witness dialogue #1216.  
**Live specimen:** selected privately by the operator; private application data is not part of this repository record.

## Ratified operating sequence

1. **Find resources.** Resource Miner discovers source-linked opportunities.
2. **Match the portfolio.** INTENT-OS compares the resource requirements with approved profile/portfolio evidence. Missing or conflicting evidence stays explicit.
3. **Priority review.** Reuse the existing priority score. This projection does not add a scoring system or alter scores.
4. **Witness preflight.** Apply deterministic completeness checks. This is not an external model call or independent attestation.
5. **Overview.** Surface the three highest active, positively ranked review cases. The cards show gaps and next questions; they are not approvals or eligibility findings.
6. **Work Queue.** The human may open any case. A case plan creates tasks in the existing Work section.
7. **Evidence.** Attach source and portfolio evidence links, record source-review standing, and interrogate missing or contradictory requirements.
8. **Browser navigation.** Witness explains the requested access level, disclosure, risks and limits. Navigation mode is a request, not an execution grant.
9. **Results.** Record preparation, clicks, submissions, confirmations, acceptance, payment and realized benefit as distinct evidence-backed observations.

## Projection contract

`project_priority_review` consumes the score already produced by the existing priority review. It sorts active cases by that score, then by an explicit human PRIORITIZE / NONE / DEPRIORITIZE preference only when scores tie, then by stable title and case-ID tie-breaks. It selects at most three. It does not infer fit, eligibility, availability, or authority.

A case may be pushed to Overview while still needing work. The output names the gaps:
- authoritative source missing or not reviewed;
- source unavailable or conflicting;
- portfolio evidence not linked;
- case plan not built;
- geographic eligibility unknown or contradicted;
- independent Witness challenge not yet run.

A human-reported source check remains human-reported. It is not promoted to independent verification. The external Witness state remains `NOT_CALLED` until a separately consented review is actually performed.

## Case workspace

The existing Work / Evidence / Results tabs remain the only case workspace:
- **Work:** generated case checklist, task status, navigation request, approvals still required.
- **Evidence:** source references, portfolio evidence links, interrogation responses, uncertainty and conflicts.
- **Results:** separate records for preparation, submission, confirmation, acceptance, payment and benefit.

The case plan is a checklist, not an execution engine. Browser field population, file upload, legal declarations and final submission remain separate capabilities with explicit human approval.

## Privacy and authority

- No user names, email, personal profile contents, resume, cover letter, account data, application answers or private evidence are stored in this public repository change.
- The projection receives only bounded case metadata and evidence counts. It does not read the private portfolio.
- No database, cloud sync, background agent, browser navigation, form filling, submission, provider outreach or external Witness call is introduced.
- The current local E0.3 browser workspace remains browser-local and unencrypted. Export a backup before switching devices; do not put credentials or token-bearing URLs in it.
- All outputs retain `eligibility=NOT_ASSESSED`, `authority_effect=NONE`, and `execution=DISABLED`.

## Acceptance criteria

- Exactly the top three eligible active cases are selected from the existing scores.
- Held, archived, zero-score and unranked cases are not pushed to Overview.
- Stable tie-breaking produces repeatable output.
- Source, portfolio, case-plan and geographic gaps remain visible.
- Human-reported source checks are never called independent.
- External Witness remains uncalled without a separate consented action.
- The projection cannot submit, authorize, write to the portfolio or change a case's pursuit state.

[executed on device: Carlys-MacBook-Air.local (d52c53f6-e605-49f3-a35f-793f0a709e9b)]
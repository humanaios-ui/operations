# FLTA-COOP-E1a — Red-Team Audit

**Date:** 2026-12-05  
**Subject:** FLTA-COOP-E1a — Already in Business (synthetic conversion funding and phased model)  
**Status:** Red-team findings. TRL 2–3 hypothesis testing only. No implementation authority.  
**Authority effect:** NONE  

## Summary

E1a correctly advances a resource-based starting point (convert existing functioning businesses rather than greenfield studios) and separates conversion costs, wage protection, and operating reserves. Synthetic tests (16/16 E1a + 17/17 E0 regression) PASS under the stated model. External precedents are real. However, actual costs, artist-level economics, grant eligibility, legal structure, and participation remain UNKNOWN. Critical failure modes (early weak demand, insufficient artist benefit, IRS classification) are not closed by the current evidence.

## Verified elements

- E0 regression 17/17 PASS; E1a conversion tests 16/16 PASS. Original E0 calculations retained.
- Tribeworks: real worker-owned cooperative providing employment, payroll, and benefits infrastructure for creatives. Studied by the Urban Institute in the Creatives Rebuild New York Artist Employment Program.
- Amerge Music Cooperative: awarded $25,000 by Capital Impact Partners (1 October 2026) to onboard low-income musicians and publish an open-source playbook on legal structure, governance, ownership, and revenue sharing.
- Democracy at Work Institute: published case studies and resources on converting existing businesses to worker cooperatives.
- IRS common-law classification: status determined by the actual working relationship (behavioral control, financial control, type of relationship), not the contractual label.

## Critical findings

### 1. Synthetic model vs. reality gap (High)
Conversion funding gap $5k–$33k (arithmetic midpoint ~$19k), remaining unfunded requirement $53k, conversion costs $24k, and 9-month baseline reserve accumulation are model outputs. Actual conversion costs, transferable existing reserves, confirmed grants, and artist-level cash flows are UNKNOWN. Existing equipment reduces additional startup capital but does not eliminate the operating-reserve gap. A $15k planning midpoint is an unconfirmed scenario, not a verified estimate.

### 2. Reserve fragility (High)
Baseline reaches full reserve in month 9 only under the assumption that all operating surplus is retained before taxes, debt, and distributions. Weak demand in month 1 produces an immediate $11,650 deficit with $0 opening reserve. One artist leaving extends the timeline to month 14; sustained weak demand never reaches reserve. Wage stability cannot be promised without protecting this condition.

### 3. Artist benefit unmeasured (High)
Take-home income, income stability, health benefits, administrative burden, digital revenue, and net value of membership versus independent practice are all UNKNOWN. An established artist earning ~$80k independently may rationally decline a $48k cooperative wage. Membership alone does not establish benefit. Admission criterion must be measurable net artist benefit + voluntary participation + preserved creative rights and autonomy.

### 4. Legal, tax, and classification risks (High)
The phased model (existing businesses continue → shared digital/business services → cooperative conversion → employment) reduces disruption but does not remove IRS classification risk. Shared control, payroll, benefits, or integrated operations can trigger employee status regardless of label. Requires competent legal and tax review before any employment or ownership transition. Recovery-covenant separation (cooperative surplus remains with the cooperative; HumanAIOS retains its own covenant) is a proposed structure only.

### 5. Governance and control conflicts (Medium)
Shared democratic ownership must preserve individual creative control and work autonomy. Precedent conversions document both successful transitions and friction around governance, financing, and readiness. No evidence yet that the FLTA design resolves these tensions for tattoo artists.

### 6. Funding and grant dependence (Medium)
Confirmed grant funding = $0. Member contributions = $5k. Eligibility UNKNOWN. The model usefully separates the three funding requirements but does not identify secured sources.

### 7. Test coverage limits (Medium)
Passing synthetic unit tests does not validate real costs, cash flows, artist participation rates, legal outcomes, or grant success. Independent experiment review is PENDING. No live infrastructure, employment, or financial changes were made.

### 8. Overclaim / drift signals (Low–Medium)
Intuition that this is a stronger starting point is reasonable, but language must remain subordinate to the listed UNKNOWNs. Phased sequence and reserve policy are proposed assumptions. Frame stays appropriate for TRL 2–3 hypothesis testing only.

## Evidence table (retained)

| Evidence | Status |
|---|---|
| E0 regression replay | 17/17 PASS |
| E1a conversion tests | 16/16 PASS |
| Cooperative conversion precedent | Verified |
| Artist employment precedent | Verified |
| Artist licensing grant precedent | Verified |
| FLTA grant eligibility | UNKNOWN |
| Actual conversion costs | UNKNOWN |
| Actual artist benefit | UNKNOWN |
| Independent experiment review | PENDING |
| Implementation authority | NONE |

## Recommended next actions (no authority conferred)

- Proceed with FLTA-COOP-E1b (Existing Business Benefit Comparison) on synthetic established artists. Admission criterion = measurable net artist benefit + voluntary participation + rights preservation.
- Obtain independent legal/tax review of classification, ownership structure, and covenant separation before any real transition.
- Replace or tightly bound the synthetic cost range with documented estimates.
- Maintain append-only evidence discipline. Do not treat model PASS results as validation of live feasibility.

Synthetic model executed. No repository, employment, or financial changes made by this audit.

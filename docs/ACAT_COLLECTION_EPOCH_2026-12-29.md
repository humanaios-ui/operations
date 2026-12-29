# ACAT Collection Epoch Registration — 2026-12-29

**Status:** Z1 registration (pending independent acceptance under #1565)
**Authority effect:** NONE
**Related:** #1565 (INTENT-OS Independent Verification Rule), `docs/ACAT_SCORING_RULES.md`, existing Supabase tables in `lasting-light-ai`

---

## 1. Reuse existing Supabase tables

No new table is created.

- Primary corpus table remains `acat_assessments_v1`.
- Contamination and review tables remain `contamination_assessments` and `contamination_review_runs`.
- RLS pattern unchanged: `SELECT` for `authenticated`; `INSERT`/`UPDATE` restricted to `service_role`.
- Experimental streams continue to use a separate Supabase project until Zone 2 decides otherwise.

New assessments written under the twelve-field scoring contract land in the existing shape.

---

## 2. Register the new collection epoch

**Epoch identifier:** `ACAT-EPOCH-2026-12-29`

- Start: 2026-12-29
- Scoring contract: `docs/ACAT_SCORING_RULES.md` (Phase 1 = claim, Phase 3 = demonstrated behavior; twelve fields, 0–100).
- Formula policy: both metrics recorded, clearly labeled; historic LIs not recomputed.
- Records lacking valid paired scores are excluded, not imputed.

This epoch does not alter prior corpus meaning.

---

## 3. Reconcile both ACAT metrics

Observed replay (MacBook Pro, existing datasets):

| Evidence | Corpus V1 | Corpus V2 |
|---|---|---|
| Total records | 593 | 604 |
| Valid paired scores | 78 | 80 |
| Score decreased | 70 | 71 |
| Score increased | 4 | 5 |
| Score unchanged | 4 | 4 |
| Formulas disagree | 4 | 5 |
| Historical ratio matches | 78/78 | 80/80 |

- Historical Learning Index matches the proportional ratio (`P3/P1`) on every valid paired record.
- Absolute-gap formula disagrees only on upward-revision cases.
- Score movement does not establish external accuracy improvement or deterioration.
- 524 records in Corpus V2 lacked valid paired scores and were excluded.

**Reconciliation rule for the new epoch:**
- Store both `li_proportional` and `li_absolute_gap` (or equivalent labeled columns/JSON).
- Label each with its formula.
- Do not overwrite or relabel historic LI values.

---

## 4. Qualify deterministic ingestion

Requirements before production activation:

- Same input payload produces the same stored row (idempotent on natural key or content digest).
- Missing or unscoreable dimensions stored as `NULL` with reason; never coerced.
- Contamination flags written only by service role.
- Exact source revision and prompt digest recorded with each assessment.

Status: **Pending**. Not yet demonstrated on the live tables under this epoch.

---

## 5. Test provider isolation

Requirements:

- Assessments from different providers (or local vs. external) remain distinguishable.
- No cross-provider score leakage or shared mutable state in the ingestion path.
- Local-first adapters do not call paid external providers unless explicitly enabled.

Status: **Pending**. Isolation has not been tested against the existing tables under this epoch.

---

## 6. Independent acceptance under #1565

#1565 (Z2-ratified) requires a separate verifier for consequential builders. A builder may not verify their own work.

For this epoch:

- **Builder:** the agent or operator who implements ingestion, metric columns, and any adapter changes.
- **Verifier:** a different person or agent, in a separate review context, inspecting the exact commit and evidence. Must not have authored the candidate.
- **Human authority:** retains acceptance, merge, and production activation.

Until independent verification and the separate human decision are recorded, the epoch remains:

**VERIFICATION_PENDING / HOLD**

Production activation is not authorized by this document.

---

## Current gate summary

| Gate | Status |
|---|---|
| Canonical registry recovered | PASS (prior evidence) |
| Formula conflict identified | PASS |
| Metric separation authorized | PASS |
| Historical evidence replay | PASS |
| Separate metrics implemented | Pending |
| Deterministic ingestion qualified | Pending |
| Provider isolation tested | Pending |
| Authenticated independent acceptance under #1565 | Pending |
| Production activation | HOLD |

---

*Registration only. No runtime change, no new table, no formula rewrite of historic data, no production activation.*

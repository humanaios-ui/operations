# COLLAB-REL-E0 — Evidence-bound collaboration management

**authority_effect: NONE**  
**execution: DISABLED**  
**Status: synthetic offline preparation only. Independent review required before any live records.**

## Scope
Bounded experiment under Resource System #588 (Activity Graph), Complementarity #826, and INTENT-OS #1143.

- Review precedent contribution requirements (Concord specimen #1529 / upstream issue; open-source norms: license, CLA/DCO if present, issue/PR intake).
- Reuse existing Activity Graph concept and private workspace isolation pattern (no new production service).
- One synthetic collaboration record.
- Tests: email/repository reconciliation, conflicting commitments, revoked permissions, mistaken identity.
- No live connections, no real identities, no external writes.

## Corrective implementation
`collab_rel_e0.py` provides explicit, deterministic HOLD paths:

- Reconciliation rejects any non-`.invalid` email or non-synthetic repository claim.
- Conflicting commitments produce HOLD.
- Absent or revoked write permission produces HOLD (authority remains NONE).
- Identity mismatch produces HOLD.

The original `collab_rel_e0_test.py` remains as a simpler mutation-based fixture. Prefer the module for review.

## Precedent notes
- Concord MCP (historical specimen in #1529): contribution via issue; do not duplicate. Upstream rules must be re-checked at current head before any real contribution.
- Existing HumanAIOS PER schema (`project_evidence_record.schema.json`) used as structural precedent for evidence-bound records. Activity Graph from #588: source/action/artifact links, distinct human/AI activity, check-ins, outcomes. Click ≠ completion.
- Private workspace: synthetic only; no real PII, emails, or credentials.

## Run
```sh
python3 experiments/collab_rel_e0/collab_rel_e0.py
```

Independent review required before any connection to live records.

---
name: internet-checkin
description: Produce HumanAIOS's public "check-in" to the wider internet - current system status plus the specific, evidence-backed areas where HumanAIOS offers constructive utility. Use when asked for a status check-in, public posture statement, industry positioning, or the daily check-in refresh.
summary: Generate a sourced, guardrailed, human-ratified status message from ratified facts and live repo pulse.
---

# Internet Check-in

Metaphor: the internet is one business and a large meeting room. Check-in = "here is who we are, how we are, and where we can help." It is a *proposal*; a human ratifies before anything is published (Zone 1 drafts, Zone 2 reviews, Zone 3 publishes).

## Industry positioning (deduced from the framework)

| Group | Why we belong | Evidence |
|---|---|---|
| AI assurance, evaluation and testing | ACAT measures the gap between what an AI says about its behavior and what it does | SEED.md s3, acat-x, lasting-light-ai |
| AI governance and risk management | Zone 1/2/3 authority, append-only registry, admission ledger, drift monitors | GOVERNANCE.md, REGISTERED.md, ADMISSION_LEDGER.jsonl |
| Open research / open-science infrastructure | Frozen-at-publication papers, CC0 datasets, corrections appended not edited | research repo |
| AI-human work orchestration (pre-launch) | Workers complete tasks delegated by AI agents | humanaios repo |
| Social impact: recovery funding, Indigenous-led | 100% of profits fund recovery programs; Cherokee Nation citizen-founded | humanaios repo description |

## Novel, gold-standard concepts to lead with (each must trace to a source)

1. **Self-assessment gap as the unit of measurement.** No claims about consciousness or intent needed.
2. **Blind -> perturb -> corrected protocol with Learning Index.** Anchoring found, named, mitigated in v5.3.
3. **Humility Gap and RLHF Inflation Gradient.** Cross-provider findings.
4. **Harm Independence Metric.** Tests whether a safety layer is load-bearing or decorative.
5. **Performative humility (F29) and metacognitive paradox (F23).** Sophistication is not safety.
6. **Intent mutation at the interpretation step.** Corrupted intent passes every downstream rail.
7. **Human-ratified agent governance.** Admission is per exact head commit; a later push voids it.
8. **Append-only immune memory + corrections culture.**
9. **Honest TRL framing.** TRL 2-3, not regulatory-grade, not a consciousness detector.

## Procedure

1. Run `python3 tools/internet_checkin.py --repo-root . --out checkin/LATEST.md` (add `--live` for GitHub pulse; needs `GH_TOKEN`).
2. The generator refuses to emit if a guardrail fails. Do not bypass; fix the facts file or the source.
3. Confirm the status line matches reality. If the pulse shows red, say so; never soften.
4. Hand to the human for ratification. Do not post externally on your own.

## Guardrails (enforced in `tools/internet_checkin.py`, data in `checkin/facts.json`)

- Every claim cites a source file and a `must_contain` string re-verified each run; drifted claims are dropped and flagged.
- Any Learning Index figure carries "under clean, unanchored conditions (v5.3+)".
- Never published: Hawkins Map references (internal-only), EIN, phone, personal email, credentials, Supabase project identifiers.
- Blocked overclaims: "regulatory-grade" (outside the TRL disclaimer), "certified", "proven". TRL 2-3 line is mandatory.
- Failing checks are listed with the same prominence as strengths.
- Provenance footer: commit SHA, timestamp, "DRAFT - pending human ratification".

## Path to an immediate-response system

- Stage 1 (now): daily scheduled draft -> PR -> human merge.
- Stage 2: `workflow_dispatch` / issue label `checkin-request` regenerates on demand.
- Stage 3: event triggers (new REGISTERED.md entry, corpus release, drift alert) regenerate within minutes and open a PR.
- Stage 4: numbers-only refreshes may auto-merge under a pre-ratified template; new claims or positioning always need a human.

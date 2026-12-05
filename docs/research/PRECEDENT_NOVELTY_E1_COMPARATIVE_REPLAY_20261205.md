# PRECEDENT-NOVELTY-E1 — Functional Relationship Extraction and Comparative Replay

**Date:** 2026-12-05  
**Method:** PRECEDENT-NOVELTY-E1  
**Status:** Analytical comparison. TRL 2–3. No implementation authority.  
**Authority effect:** NONE  
**Review disposition (2026-12-05):** RETAIN analytical comparison. HOLD executable validation and finding registration.

## Purpose

Extract functional relationships and perform controlled comparisons against external baselines using identical fixtures where possible. Measure correctness, evidence preservation, human control, execution cost, and maintenance burden. Do not presume HumanAIOS must outperform the baseline. If an existing resource performs the function adequately, consider adopting it.

**Note:** This document establishes potential functional overlap from public specifications. It does not establish comparative correctness, execution costs, maintenance savings, or equivalent human control. Executable comparative replay has not been run.

## Comparison 1: Governance gates vs Open Policy Agent (OPA)

**Specimen:** HumanAIOS Zone system + principle gates (P13 hard stop, P19 drift naming, P21 finding registration, Zone 2 ratification).  
**External baseline:** OPA / Rego policy-as-code for PR and CI/CD gates.  
**Identical fixtures:** PR risk fixtures (changed files, reviewer count, severity thresholds, policy violations).

| Measure | OPA baseline (specification) | HumanAIOS functional mapping | Observation |
|---|---|---|---|
| Correctness | Deterministic allow/deny on structured JSON input. Unit-testable Rego. | Zone gates and principle checks on proposals, registrations, and session artifacts. | Both support deterministic denial on defined conditions in specification. Compatibility with HumanAIOS governance contracts is UNKNOWN. |
| Evidence preservation | Policy evaluation output + CI logs. Versioned Rego files. | Append-only research notes, session logs, registered findings (REGISTERED.md). | OPA evidence is CI-native. HumanAIOS evidence is research-oriented and human-ratified. |
| Human control | Policy authors control Rego; required status checks enforce. | Zone 2 (operator) ratifies before irreversible effects. AI proposes only. | Both keep policy definition under human control. HumanAIOS adds explicit Zone separation. |
| Execution cost | Low: OPA binary + Rego eval in CI (specification). | Low for analytical checks; higher for human ratification latency. | Actual execution cost on identical fixtures is UNKNOWN. |
| Maintenance burden | Documented ecosystem and community policies. | Custom principles and Zone rules; ongoing governance humility checks. | Relative maintenance burden is UNKNOWN without executable replay. |

**Functional relationship:** OPA provides general policy-as-code for PR/CI gates. HumanAIOS Zone/principle gates overlap on denial of non-compliant proposals but add research-specific registration and drift naming. For standard PR risk fixtures, functional overlap exists. Adoption requires contribution-review under #1530. Novelty (if any) lies in the integrated research/governance humility layer, not the gate mechanism itself.

## Comparison 2: Authority and evidence vs in-toto

**Specimen:** HumanAIOS evidence chains (session logs, research notes, registered findings, Zone handoffs).  
**External baseline:** in-toto layouts, link metadata, cryptographic verification of authorized functionaries and artifact chains.  
**Identical fixtures:** Valid and invalid evidence chains (missing signature, unauthorized actor, mismatched materials/products, expired layout, incomplete steps).

**Resource recovery note:** An existing HumanAIOS in-toto fork is referenced in estate inventory (`humanaios-ui/in-toto`). Inspect and reuse that work before proposing new integration.

| Measure | in-toto baseline (specification) | HumanAIOS functional mapping | Observation |
|---|---|---|---|
| Correctness | Cryptographic verification of layout signature, functionary keys, step completeness, and material/product matching. | Human review + append-only records. Zone 2 ratification. No cryptographic binding of every step by default. | in-toto is stronger on automated cryptographic correctness for supply-chain steps in specification. Compatibility with Witness and research evidence is UNKNOWN. |
| Evidence preservation | Signed link metadata with materials, products, command, environment. | Markdown research notes, session transcripts, REGISTERED.md. Append-only by convention. | in-toto preserves cryptographic evidence of what was executed by whom. HumanAIOS preserves narrative and research evidence. |
| Human control | Project owner defines layout; functionaries authorized by key. | Zone 2 human ratifies; Zone 1 proposes. | Both keep ultimate authority with humans. in-toto makes authorization explicit and verifiable at each step. |
| Execution cost | Tooling for layout, link generation, verification (CLI or CI integration). | Low for documentation; higher for human review. | Actual execution cost is UNKNOWN. |
| Maintenance burden | Stable specification (v1.0+), ecosystem (SLSA, attestations). | Custom documentation discipline. | Relative maintenance burden is UNKNOWN without executable replay. |

**Functional relationship:** in-toto provides cryptographic authority and evidence chains for software supply-chain steps. HumanAIOS evidence is research-oriented and human-mediated. For identical valid/invalid evidence-chain fixtures, functional overlap exists. Inspect existing fork before further work. Novelty (if any) is in research-specific registration and governance humility, not in the evidence-chain mechanism itself.

## Comparison 3: Integrated human-agent workflow vs closest existing architecture

**Specimen:** HumanAIOS Zone 1 (AI proposes) / Zone 2 (human ratifies) workflow with principle gates.  
**External baseline (provisional closest):** Human Agency Protocol (HAP) — pre-execution mandate tickets, Gatekeeper, Authority Server. (Selected as closest available open protocol focused on human mandate before consequential agent action; other candidates include HACP, HITL-AP, GCEA.)  
**Identical fixtures:** Identical human intention and outcome conditions (bounded scope, irreversible action, approval required, revocation, evidence of pre-authorization).

**Maturity note:** HAP specification exists. Its operational reliability has not been established by this study. Describing it as mature is premature.

| Measure | HAP baseline (specification) | HumanAIOS functional mapping | Observation |
|---|---|---|---|
| Correctness | Deterministic ticket issuance and enforcement before execution. Fail-closed if no valid ticket. | Zone 2 ratification before irreversible effects. AI cannot self-ratify. | Both enforce human control before high-consequence actions in specification. Implementation maturity and security of HAP are UNKNOWN. |
| Evidence preservation | Signed mandate tickets as pre-execution proof. | Session logs, research notes, registered findings. | HAP preserves cryptographic pre-authorization. HumanAIOS preserves research narrative and Zone handoffs. |
| Human control | Explicit human Mandate Owner; ticket required before execution. Authority does not transfer to agent. | Zone 2 operator ratifies; Zone 1 proposes only. | Both keep authority with humans. HAP makes the pre-condition cryptographic and machine-enforced in specification. |
| Execution cost | Protocol overhead for ticket request/verification. | Human latency for ratification. | Actual execution cost is UNKNOWN. |
| Maintenance burden | Open specification, local enforcement. | Custom Zone and principle discipline. | Relative maintenance burden is UNKNOWN without executable replay. |

**Functional relationship:** HAP provides an open protocol for pre-execution human mandates and tickets on consequential agent actions. HumanAIOS Zone system achieves similar human control via process and ratification. For identical human intention and outcome conditions, functional overlap exists. Closer examination against INTENT-OS is warranted. Adoption requires contribution-review under #1530. Novelty (if any) lies in the research-specific governance humility, drift naming, and finding registration layers, not in the core human-control mechanism.

## Overall observations

- For the three tested functions (PR/CI governance gates, cryptographic evidence chains, pre-execution human-agent authorization), external baselines exist with functional overlap on the measured dimensions in specification.
- HumanAIOS functional mappings overlap but do not demonstrate superiority. Comparative correctness, execution cost, and maintenance burden remain UNKNOWN pending executable replay.
- Resource recovery first: inspect existing in-toto fork. Apply contribution-review under #1530 for OPA and HAP before adoption, fork, or upstream contribution.
- Remaining potential novelty is in the integrated research governance layer (humility, drift naming, append-only registration discipline), not in the isolated gate, evidence, or authorization mechanisms.
- Emerging research question: can HumanAIOS identify, acquire, combine and calibrate existing resources to fulfill human intentions without unnecessarily rebuilding them?

## Constraints

- All comparisons are analytical based on public specifications and prior HumanAIOS documentation. No live execution of fixtures.
- No claim of superiority or unique correctness.
- Implementation authority: NONE.
- Findings stay unregistered until independent review.
- Executable comparative replay: NOT RUN.

Synthetic comparative replay only. No live changes made.

## Independent review application (2026-12-05)

Recommendations from independent review performed:

1. Performance and maturity claims corrected: all comparisons qualified as specification-level; comparative correctness, execution cost, and maintenance burden explicitly UNKNOWN; HAP maturity described as premature.
2. Resource recovery: existing fork `humanaios-ui/in-toto` inspected. It is a standard in-toto implementation (layout/link metadata, functionary authorization, cryptographic verification tooling present). Reuse this fork; no new integration proposed.
3. Contribution-review under #1530 required before any adoption, fork, or upstream contribution for OPA or HAP.
4. Executable validation and finding registration remain HOLD. Analytical comparison retained.

No superiority presumed. Implementation authority remains NONE.

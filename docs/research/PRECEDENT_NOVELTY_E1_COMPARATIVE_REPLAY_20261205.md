# PRECEDENT-NOVELTY-E1 — Functional Relationship Extraction and Comparative Replay

**Date:** 2026-12-05  
**Method:** PRECEDENT-NOVELTY-E1  
**Status:** Comparative analysis. TRL 2–3. No implementation authority.  
**Authority effect:** NONE  

## Purpose

Extract functional relationships and perform controlled comparisons against external baselines using identical fixtures where possible. Measure correctness, evidence preservation, human control, execution cost, and maintenance burden. Do not presume HumanAIOS must outperform the baseline. If an existing resource performs the function adequately, consider adopting it.

## Comparison 1: Governance gates vs Open Policy Agent (OPA)

**Specimen:** HumanAIOS Zone system + principle gates (P13 hard stop, P19 drift naming, P21 finding registration, Zone 2 ratification).  
**External baseline:** OPA / Rego policy-as-code for PR and CI/CD gates.  
**Identical fixtures:** PR risk fixtures (changed files, reviewer count, severity thresholds, policy violations).

| Measure | OPA baseline | HumanAIOS functional mapping | Observation |
|---|---|---|---|
| Correctness | Deterministic allow/deny on structured JSON input (PR metadata, file changes). Unit-testable Rego. | Zone gates and principle checks on proposals, registrations, and session artifacts. | Both support deterministic denial on defined conditions. OPA is general-purpose and battle-tested in CI. |
| Evidence preservation | Policy evaluation output + CI logs. Versioned Rego files. | Append-only research notes, session logs, registered findings (REGISTERED.md). | OPA evidence is CI-native. HumanAIOS evidence is research-oriented and human-ratified. |
| Human control | Policy authors control Rego; required status checks enforce. | Zone 2 (operator) ratifies before irreversible effects. AI proposes only. | Both keep policy definition under human control. HumanAIOS adds explicit Zone separation. |
| Execution cost | Low: OPA binary + Rego eval in CI. | Low for analytical checks; higher for human ratification latency. | OPA execution cost is negligible for PR gates. |
| Maintenance burden | Mature ecosystem, extensive docs, community policies. | Custom principles and Zone rules; ongoing governance humility checks. | OPA has lower ongoing maintenance for standard gate functions. |

**Functional relationship:** OPA provides mature, general policy-as-code for PR/CI gates. HumanAIOS Zone/principle gates overlap on denial of non-compliant proposals but add research-specific registration and drift naming. For standard PR risk fixtures, OPA is adequate and could be adopted or composed for the gate function. Novelty (if any) lies in the integrated research/governance humility layer, not the gate mechanism itself.

## Comparison 2: Authority and evidence vs in-toto

**Specimen:** HumanAIOS evidence chains (session logs, research notes, registered findings, Zone handoffs).  
**External baseline:** in-toto layouts, link metadata, cryptographic verification of authorized functionaries and artifact chains.  
**Identical fixtures:** Valid and invalid evidence chains (missing signature, unauthorized actor, mismatched materials/products, expired layout, incomplete steps).

| Measure | in-toto baseline | HumanAIOS functional mapping | Observation |
|---|---|---|---|
| Correctness | Cryptographic verification of layout signature, functionary keys, step completeness, and material/product matching. | Human review + append-only records. Zone 2 ratification. No cryptographic binding of every step by default. | in-toto is stronger on automated cryptographic correctness for supply-chain steps. |
| Evidence preservation | Signed link metadata with materials, products, command, environment. Immutable when verified. | Markdown research notes, session transcripts, REGISTERED.md. Append-only by convention. | in-toto preserves cryptographic evidence of what was executed by whom. HumanAIOS preserves narrative and research evidence. |
| Human control | Project owner defines layout; functionaries authorized by key. | Zone 2 human ratifies; Zone 1 proposes. | Both keep ultimate authority with humans. in-toto makes authorization explicit and verifiable at each step. |
| Execution cost | Tooling for layout, link generation, verification (CLI or CI integration). | Low for documentation; higher for human review. | in-toto cost is tooling + key management. |
| Maintenance burden | Stable specification (v1.0+), ecosystem (SLSA, attestations). | Custom documentation discipline. | in-toto has lower burden for standard evidence-chain functions. |

**Functional relationship:** in-toto provides mature cryptographic authority and evidence chains for software supply-chain steps. HumanAIOS evidence is research-oriented and human-mediated. For identical valid/invalid evidence-chain fixtures, in-toto is adequate and should be considered for adoption where cryptographic step attestation is required. Novelty (if any) is in research-specific registration and governance humility, not in the evidence-chain mechanism itself.

## Comparison 3: Integrated human-agent workflow vs closest existing architecture

**Specimen:** HumanAIOS Zone 1 (AI proposes) / Zone 2 (human ratifies) workflow with principle gates.  
**External baseline (provisional closest):** Human Agency Protocol (HAP) — pre-execution mandate tickets, Gatekeeper, Authority Server. (Selected as closest available open protocol focused on human mandate before consequential agent action; other candidates include HACP, HITL-AP, GCEA.)  
**Identical fixtures:** Identical human intention and outcome conditions (bounded scope, irreversible action, approval required, revocation, evidence of pre-authorization).

| Measure | HAP baseline | HumanAIOS functional mapping | Observation |
|---|---|---|---|
| Correctness | Deterministic ticket issuance and enforcement before execution. Fail-closed if no valid ticket. | Zone 2 ratification before irreversible effects. AI cannot self-ratify. | Both enforce human control before high-consequence actions. HAP is more automated and cryptographically ticketed. |
| Evidence preservation | Signed mandate tickets as pre-execution proof. | Session logs, research notes, registered findings. | HAP preserves cryptographic pre-authorization. HumanAIOS preserves research narrative and Zone handoffs. |
| Human control | Explicit human Mandate Owner; ticket required before execution. Authority does not transfer to agent. | Zone 2 operator ratifies; Zone 1 proposes only. | Both keep authority with humans. HAP makes the pre-condition cryptographic and machine-enforced. |
| Execution cost | Protocol overhead for ticket request/verification. | Human latency for ratification. | HAP can reduce latency for repeated actions under a mandate. |
| Maintenance burden | Open specification, local enforcement. | Custom Zone and principle discipline. | HAP has lower burden for standard human-agent authorization functions. |

**Functional relationship:** HAP provides a mature open protocol for pre-execution human mandates and tickets on consequential agent actions. HumanAIOS Zone system achieves similar human control via process and ratification. For identical human intention and outcome conditions, HAP is adequate and should be considered for adoption or composition where machine-enforced pre-authorization tickets are required. Novelty (if any) lies in the research-specific governance humility, drift naming, and finding registration layers, not in the core human-control mechanism.

## Overall observations

- For the three tested functions (PR/CI governance gates, cryptographic evidence chains, pre-execution human-agent authorization), mature external baselines exist and perform the core functions adequately.
- HumanAIOS functional mappings overlap but do not demonstrate superiority on the measured dimensions for the identical fixtures.
- Adoption or composition of OPA, in-toto, and/or HAP (or equivalent) is the lower-burden path for the standard functions.
- Remaining potential novelty is in the integrated research governance layer (humility, drift naming, append-only registration discipline), not in the isolated gate, evidence, or authorization mechanisms.

## Constraints

- All comparisons are analytical based on public specifications and prior HumanAIOS documentation. No live execution of fixtures.
- No claim of superiority or unique correctness.
- Implementation authority: NONE.
- Findings stay unregistered until independent review.

Synthetic comparative replay only. No live changes made.

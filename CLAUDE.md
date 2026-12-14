# CLAUDE.md — HumanAIOS Authority & Governance Reference

> **Agent entry/exit pilot (Z1, not ratified):** For issue/PR handoffs see [AGENTS.md](AGENTS.md) and [docs/AGENT_COORDINATION_REFLEX_PILOT.md](docs/AGENT_COORDINATION_REFLEX_PILOT.md). This is an advisory pointer only; it changes no Z2/Z3 authority or the requirements below.

- **Location:** `operations/CLAUDE.md` (canonical source)
- **Updated:** 2026-12-10
- **Purpose:** Unified authority map for all 31 HumanAIOS repositories
- **Audience:** Z1 (Claude, proposers), Z2 (Night, ratifier), Z3 (executors), CI/CD gates

---

## High-Level Authority Structure

```
┌─────────────────────────────────────────────────────────────┐
│ ADMIRAL: Carly R. Anderson (Night)                          │
│ Role: Z2 Serial Gate, Final Authority, Governance Arbiter   │
│ Contact: carly.r.anderson@gmail.com                         │
└──────────────────────┬──────────────────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
   ┌────v────┐    ┌───v────┐   ┌────v─────┐
   │ Z1      │    │ Z2     │   │ Z3       │
   │Proposer │    │Ratifier│   │Executor  │
   └─────────┘    └────────┘   └──────────┘
   (Claude)       (Night)     (Per-repo)
```

---

## Authority Roles

### **Admiral (Z2 Serial Gate)**

**Name:** Carly R. Anderson (Night)  
**Title:** Founder, Z2 Ratifier, Serial Gate Authority  
**Canonical Email:** carly.r.anderson@gmail.com  
**Authorized Z2 Identities (dual-authority, ratified Q-Z2-DUAL-AUTHORITY-GOVERNANCE-01):**
- `carly.r.anderson@gmail.com` — canonical Z2 personal identity
- `aioshuman@gmail.com` — authorized business identity (HumanAIOS/getempirica.com project)

**Both emails authorized for Z2 ratification signatures, stop-hook validation, governance decisions.**  
**Availability:** Standard business hours + on-call for emergencies  
**Decision timing:** a candidate stays open until a decision lands; a state, not a clock, closes the work (Q-STATE-CLOSURE-01). Age is measured and shown in the Z2 queue issue, and closes or escalates nothing. Z1 states urgency in the candidate block.

**Responsibilities:**
- Accept/edit/reject all Z1 candidate blocks
- Sign ratification hashes for proposals, molts, constants, gate changes
- Enforce anti-cascade rules (K=3, freeze after 2 reverts)
- Re-read contested decisions
- Delegate Z3 executor assignments (per ZONE_REGISTRY.md)
- Escalate unresolved ICs to Admiral-only judgment (herself)

**Authority:**
- All tiers (Tier 0, 1, 2 decisions)
- Molt ratification (pinned prediction + measurement_gate + falsifier)
- Constant changes (via molt)
- Zone assignment changes
- CI/CD gate adjustments

**Cannot do (by design):**
- Execute ratified changes (Z3 does that)
- Propose new work (Z1 does that)
- Override falsifier doctrine
- Change Z2 decision retroactively (only emit new RATIFY event with new hash)

---

### **Z1: Proposers**

**Primary:** Claude (AI agent)  
**Secondary:** Empirica practice teams (empirica-autonomy, etc.)  
**Authority:** Read, analyze, propose changes to REGISTERED.md

**Rights:**
- Propose candidate blocks (F/IC/H/MOLT candidates)
- Propose hypothesis, experiments, and methodologies
- Flag blockers and gaps in Priority Queue
- Request Z2 re-read of contested decisions
- Create working documents in z1-inbox/ (proposal staging)

**Caps by zone (active repos per ZONE_REGISTRY.md):**
- Full cap: humanaios, humanaios-internal, acat-inspect, acat-x, acat-dashboard, acat-observatory, empirica-practice-mesh
- Limited cap: lasting-light-ai (RQ1/RQ2/RQ3 only), docs (content only), findlocaltattooartists (content only), research (publishing infrastructure only; datasets/ and corrections/ append-only; no release without per-release Z2 record)
- Read-only: none
- Planned repos (per PLANNED_REPOS.md): See separate file for roadmap status

**Escalation path:** Z2 (Night) → Admiral (Night) when Z1 contests a rejection

**Output:** Candidate blocks → REGISTERED.md (awaiting Z2 hash)

---

### **Z3: Executors**

**Role:** Land ratified changes, run experiments, emit VERDICT events  
**Assignment:** Per-repo (see ZONE_REGISTRY.md; many TBD pending Night's delegation)

**Rights (once ratified):**
- Execute a human-authorized merge only after the required Z2 hash, applicable Coordinator admission, CI and review gates pass. For consequential work covered by #1565, also require a separate exact-head verifier PASS with no unresolved material findings and a recorded human merge decision. Neither the hash nor CI alone grants merge authority.
- Deploy to main or production per zone role
- Run PRS/Agent/adversarial tests
- Emit VERDICT/CYCLE/MEASURE events
- Emit receipts for B.6 reconciliation
- Report GAUGE/STALE/DRIFT callouts back to Priority Queue

**Machine Z3 Authority (ratified Q-Z2-DUAL-AUTHORITY-GOVERNANCE-01):**
- Authorization: INTENT-OS capability signature (not git commit metadata)
- Current: `noreply@anthropic.com` (Claude machine identity) authorized pending INTENT-OS Phase 1 binding
- Future: Dynamic capability lookup via `/api/z2-authorized-machine-identities` enables onboarding independent Z3 executors
- Stop hook: Queries INTENT-OS for authorized machine identities (Phase 1 integration in progress)
- Enforcement: The Z2 hash and valid capability are required by the stated merge gate; they do not establish satisfaction of other applicable gates, including #1565 independent verification and the separate human merge decision.

**Constraints:**
- Cannot execute without Z2 hash (CI enforces)
- Cannot execute without valid Z2 identity or INTENT-OS capability (stop-hook enforces)
- Cannot bypass falsifier doctrine
- Cannot run beyond caps (agent caps in behavior_spec.json)
- Cannot overstate completion (IC-031 receipt reconciliation mitigation)

**Escalation path:** Z2 (Night) → Admiral (Night) if encountering Z2 assumption violation

**Output:** VERDICT events, Brier scores, receipts (claim vs. tree)

---

## INTENT-OS Independent Verification Rule

**Status:** Z2-ratified by [issue #1565](https://github.com/humanaios-ui/operations/issues/1565). Applies to INTENT-OS and shared components that materially affect its behavior.

> **Every consequential builder must have a separate, independently assigned verifier. A builder may not verify or certify their own consequential work.**

### What counts as consequential

This rule applies when work can change product behavior, code, schemas, data handling, source/evidence claims, security or privacy, permissions, workflows or automation, external integrations, user-facing recommendations, resource actions, or release/deployment readiness. Purely cosmetic or typo-only edits may use ordinary self-checks, but must not be represented as independently verified.

### Required roles

1. **Builder:** implements the bounded task and records the exact source revision, diff, commands, outputs, test results, failures, and limitations.
2. **Verifier:** a different person or agent in a fresh, separate review context. The verifier did not author the candidate or its corrective patch. They independently inspect the exact candidate commit and evidence, challenge claims, select or reproduce relevant tests and negative cases, and record findings.
3. **Human authority:** retains acceptance, ratification, merge, release, deployment, and external-action decisions. Verification is evidence; it is not permission.

### Independence and evidence requirements

- Name the builder and verifier before consequential work begins.
- A different GitHub account or model name alone does not establish independence. Record reviewer identity, session/process separation, prior exposure, conflicts, and limits.
- Bind the review to the exact commit and relevant artifact digests. Any later change invalidates the affected review and requires re-verification.
- Preserve counterexamples, dissent, failures, unknowns, and unresolved findings.
- CI provides useful independent execution evidence, but a green check is not a substitute for a separate verifier.
- The current [CODEOWNERS](.github/CODEOWNERS) self-review placeholder does not satisfy this requirement.
- The verifier may recommend a disposition but cannot admit work, ratify its own review, authorize external actions, or merge.

### Fail-closed gate

A verifier disposition satisfies this gate only when it is an explicit **PASS** for the exact current commit and relevant artifact digests, with no unresolved material findings. FAIL, HOLD, UNKNOWN, incomplete evidence, mismatched head/digest, or stale review keeps the work at `VERIFICATION_PENDING` / `HOLD`. A later push or corrective patch invalidates the affected review and requires a fresh verifier PASS.

Do not accept, merge, release, deploy, or use the work to justify an external/resource action until that PASS and the separate human decision are recorded. Any external/resource action still requires its own explicit human authorization; verifier PASS is not permission. CI green status and local smoke tests do not clear HOLD.

Reuse the separate builder/verifier work-queue **design** specified in [#1550](https://github.com/humanaios-ui/operations/issues/1550). Verify queue activation from current Coordinator state; do not assume the proposed queues are already running. Do not create another queue, service, database, or authority plane. This rule does not bypass Repository Coordinator admission, existing single-writer controls, Z2 ratification, or per-action human authorization.

See [the PR workflow guide](.claude/PR_WORKFLOW_GUIDE.md) for the required exact-head handoff. Green CI alone is not merge readiness.

Launch anchor: [INTENT-OS product-first plan #1143](https://github.com/humanaios-ui/operations/issues/1143).

## Decision Routing

### **Routine Decisions (Z1 → Z2)**

**Process:**
1. Z1 reads REGISTERED.md (IC-030: live-fetch, pin SHA)
2. Z1 creates candidate block in z1-inbox/<date>/
3. Z1 includes falsifier (required by falsifier_lint.yml)
4. Z1 submits to Z2 via REGISTERED.md entry
5. Z2 reads candidate (the Z2 queue issue lists open candidates, oldest first)
6. Z2 signs: `sha256(candidate | by=Night | at=timestamp | decision=ACCEPT|EDIT|REJECT)`
7. If ACCEPT: record the ratification. Before merge, satisfy all applicable admission, CI and review requirements and record the separate human merge decision. For consequential work covered by #1565, require a separate exact-head verifier PASS with no unresolved material findings; otherwise HOLD. Z3 executes only the separately authorized action. CI does not confer merge or execution authority.
8. If EDIT: Z2 proposes changes; Z1 revises; goto step 5
9. If REJECT: Z2 documents reason; Z1 may re-propose

### **Contested Decisions (Z2 → Admiral)**

**Trigger:** Z1 contests a Z2 rejection (a state). Elapsed time is not a trigger (Q-STATE-CLOSURE-01).

**Process:**
1. Z1 requests re-read: "Z2 decision contested" callout
2. Z2 (= Admiral) re-reads candidate + Z1 contest + context
3. Admiral signs new RATIFY event: `sha256(candidate | by=Night | at=timestamp | decision=ACCEPT|EDIT|REJECT | contest_response=<reason>)`
4. New decision stands (even if overturns prior)

### **Molt Decisions (Tier 1/2)**

**Z2 ratifies molts:**
1. Code proposes MOLT_CANDIDATE (read → signal → predict → falsifier)
2. Z2 reads prediction, measurement_gate (incl. min_resolved_observations), revert rule, falsifier
3. Z2 signs: `sha256(molt_candidate | by=Night | at=timestamp | molt_id=<version>)`
4. Code applies ratified molt
5. Code measures when a `closes_on` predicate holds (MOLT_STATE.md § Measurement closure); a close below threshold is INCONCLUSIVE
6. Code keeps (prediction held) or reverts (falsifier tripped)
7. If revert: F/IC candidate filed; anti-cascade freeze rules apply

**Anti-cascade rules (enforced in molt_cycle.py):**
1. One open molt per constant; no new candidate while the prior molt on that constant is unclosed
2. No candidate generated from events inside its own observation set (no self-reference)
3. At most K=3 molts open system-wide
4. Constant reverted twice in a row → frozen (Z2 Tier-2 ruling to reopen)
5. Molt candidates ranked by Priority Queue score (no bypassing)

---

## Governance Files & CI/CD Integration

### **Files That Require Z2 Signature**

| File | Authority | Change Trigger | Enforcement |
|:-----|:----------|:---|:---|
| REGISTERED.md | Z2 sole write | Any proposal/ratification | CI: no write without Z2 hash |
| PRIORITY_QUEUE.md | Z2 ratifies scores | Impact ±1+, status change, scope | CI: falsifier_lint + registry_consistency |
| ZONE_REGISTRY.md | Z2 ratifies active repos | Repo add/remove/count change | CI: registry_consistency gate (planned Phase 3) |
| PLANNED_REPOS.md | Z2 ratifies roadmap | Planned repo add/status change | CI: registry_consistency gate (planned Phase 3) |
| CLAUDE.md | Z2 ratifies authority and review gates | Authority, escalation, or independent-verification rule change | Z2 decision/ratification record; CODEOWNERS is currently a self-review placeholder, not independent review |
| MOLT_STATE.md | Z2 ratifies molts | Molt candidate → ratified | CI: anti-cascade lint |
| NF_LEDGER.jsonl | Code (append-only) | Measurement closure (a `closes_on` predicate holds) | CI: hash-chain validation |
| system_graph.json | Z2 (via blueprint) | Node/edge change | CI: consistency + regeneration lint |
| constants/*.json | Z2 (via molt) | Molt applied | CI: molt_id + prior version tracking |

### **CI/CD Gates**

**z2_ratification_gate.yml:**
- Falsifier present on hypotheses? YES → proceed; NO → block
- Z2 hash on RATIFY event? YES → proceed; NO → block
- Merkle root consistency? YES → proceed; NO → block
- Anti-cascade rules 1–5 enforced? YES → proceed; NO → block

**CODEOWNERS:**
```yaml
# Example root CODEOWNERS excerpt only (non-active when `.github/CODEOWNERS` is present)
/document-registry.yaml                    @humanaios-ui/doc-control
/CONTROLLED_DOCUMENTS.md                    @humanaios-ui/doc-control
/.doc-control/                             @humanaios-ui/doc-control
/.github/workflows/document-control.yml    @humanaios-ui/doc-control
/GOVERNANCE.md                             @humanaios-ui/governance
/PRINCIPLES_SEED_V1_0.md                   @humanaios-ui/governance
/SEED.md                                   @humanaios-ui/governance
/REGISTERED.md                             @humanaios-ui/research
*.md                                       @humanaios-ui/doc-control
```

### **Commit Discipline (P19 Principles)**

**Scope:** Authored commits only. Merge commits (git merge) exempt.

**Authored Commit Cap:** K ≤ 13 files per authored commit
- Rationale: Reviewability. Small, focused changes.
- Exception: Constants/schema/manifest bulk updates (ratified via molt) may exceed K with Z2 signature. Otherwise no override.

**Merge Commits (git merge, rebase-merge, squash-merge):** Exempt
- Rationale: Merge commits are structural; not authored work.
- No file count cap applies.
- Advisory flag on P19 is informational only (✓ pass, no merge block).

**Enforcement:**
- Workflow identifies merge vs. authored via git-log ancestry
- Reports both types; marks merged exempt; flags authored overage
- Breaches flagged in CI (advisory only; does not block merge)

---

## Session Rituals (§A / §B)

### **§A: Session Open**

**Mandatory before any work:**
1. `git fetch && git rev-parse HEAD` — pin SHA
2. Read `REGISTERED.md` at that SHA (IC-030: live-fetch, pin)
3. Read `PRIORITY_QUEUE.md` (or queue patch in z1-inbox/*)
4. Read `ZONE_REGISTRY.md` at that SHA (pin active repo list)
   - Verify section heading count matches active repo rows
   - Confirm your repo is registered if this is active work
   - Check PLANNED_REPOS.md for roadmap context (separate file tracks aspirational repos)
5. Verify each file's sha256 against manifest
6. State position · destination · probability

**Example:**
```
Position: REGISTERED.md pinned at abc123def456.
Destination: Implement Q-IC030-REPIN-01 (re-pin REGISTERED.md) and Q-GOVERNANCE-02 (create PRIORITY_QUEUE.md).
Probability: 85% Phase 0 complete by 2026-09-15 if Z2 ratification obtained.
```

### **§B: Session Close**

**B.0: Empirical Verification Block**
- Code ran? If no, close refused.
- Prereg hash verified in REGISTERED.md? If no, close refused.

**B.6: Receipt Reconciliation**
- Walk claim vs. tree (every statement in transcript)
- Generate receipt (claim → matched ledger entry)
- Report RECEIPT-GAP (claim not in tree) → Priority Queue
- Z2 confirms or flags discrepancy

**Findings Scan**
- Harvest F/IC/H candidates from events, molt ledger, RECEIPT-GAP callouts
- Emit candidate blocks → REGISTERED.md
- Z2 ratifies or contests

**Handoff Block**
- Write z1-inbox/<date>/HANDOFF.md
- Include pinned SHA, findings, receipt walk-back, next blockers
- Z2 signs handoff (ratifies findings and next priority)

---

## Callout Mandatory Triggers

When these occur, emit callout immediately:

| Callout | Trigger | Route | Z2 Response |
|:--------|:--------|:------|:-----------|
| **GAP** | Blocked row in Priority Queue without unblock action | Q | Accept/edit/reject unblock |
| **STALE** | Constant unchanged >half-life (set per constant) | Q + MOLT | Re-read constant or retire |
| **RECEIPT-GAP** | Claim in transcript not found in tree | Q + FS | Verify or file IC-CAND |
| **GAUGE** | Z3 reports Z2 assumption violated in field | Q + OM | Re-evaluate context |
| **AMBIGUITY** | Two Z2 decisions conflict on same topic | FS | Clarify or amend prior |
| **VOID** | Experiment runs but all outcomes null/unevaluable | FS | Falsify or retire claim |
| **DRIFT** | Behavior dial changed; reply score vs dial | Q | Adjust dial or update dials |
| **DISPUTED** | Z1 or Z3 contests Z2 decision | Z2 + FS | Re-read and re-sign |
| **MOLT** | Molt candidate proposed | Z2 | Ratify, edit, or reject |
| **REVERT** | Molt falsifier tripped; constant reverted | FS + Q | File F/IC candidate; rank in Q |

---

## Framework Reference

**Primary:** See [`FRAMEWORK_MAPPING.md`](./FRAMEWORK_MAPPING.md) for unified mental model mapping 5 Modern AI Engineering Concepts (Graph, Loop, Context, Harness, Prompt Engineering) to HumanAIOS Z-roles, governance files, and CI/CD gates. All proposers, ratifiers, and executors should reference this mapping when designing or evaluating work across the 31-repo ecosystem.

**Boot Process:** See [`BOOT_PROCESS_MAP.md`](./BOOT_PROCESS_MAP.md) for an explicit mapping of REGISTERED.md's position in the session boot chain — the SESSION_RITUALS.md §A ordered, halt-on-failure fetch sequence — onto standard computer boot-chain stages (Secure Boot integrity check, bootloader, kernel image, device enumeration, init ordering, permission model, login prompt, runtime tuning, shutdown/sync, journal). Read this alongside FRAMEWORK_MAPPING.md when reasoning about session-open/close ordering, halt conditions (IC-029/IC-030), or why REGISTERED.md is append-only and live-fetched rather than cached.

**Concept → Code (Layer 3):** See [`FIVE_RINGS_MAPPING.md`](./FIVE_RINGS_MAPPING.md) for Miyamoto Musashi's *Book of Five Rings* mapped, book by book, onto executable operations — every teaching lands on a named primitive in `five_rings.py`, a shell command, or a CI gate (Earth → capability assignment and the nine-principle gate; Water → stances, the single strike, parries; Fire → initiative, the ford gate, collapse, strategy rotation; Wind → the anti-pattern audit; Void → the explicit unknown, falsifiable claims, persist-or-void). Read after FRAMEWORK_MAPPING.md (Layer 1) and BOOT_PROCESS_MAP.md (Layer 2); `python3 five_rings.py --smoke-test` is the standing check that every row stays runnable.

**Authorization & Evidence (Layer 4):** See [`AUTHORIZATION_EVIDENCE_MAPPING.md`](./AUTHORIZATION_EVIDENCE_MAPPING.md) for the final layer of the concept-to-code stack: a set of authorization-and-evidence assurance questions (is the system authorized to operate; does this actor have sufficient evidence and authority for this action now; is it inside a safe envelope; is it sufficiently assured; can it detect unauthorized paths, skipped approvals, and protocol divergence; does it render ACT/ABSTAIN/ESCALATE/ACQUIRE-EVIDENCE/REDUCE-SCOPE/MAKE-REVERSIBLE/SANDBOX/ROLL-BACK) mapped one-for-one onto existing gates, ledgers, and findings (F-62, F-63, F-64, `H-CAND-GOVERNANCE-CAPTURE-SURFACE-01`), with the one genuine gap — the eight-way decision taxonomy — closed by `authorization_evidence.py`. Read after FIVE_RINGS_MAPPING.md (Layer 3); `python3 authorization_evidence.py --smoke-test` is the standing check.

**Programs (Layer 5):** See [`PROGRAM_GRAPH_MAPPING.md`](./PROGRAM_GRAPH_MAPPING.md) for the layer connecting `INTENT_GRAPH.yaml`'s Objective nodes to in-flight, cross-repo work and its resource cost: a proposed `type: program` node (Objective → realized-by-Program → constituent issues/PRs, each Program tagged with a `RESOURCE_UNITS.yaml`-vector cost rollup, never collapsed across units per the ratified `P-NON-COMMENSURABLE` principle) that composes with the Attention Router (issue #640) as a third routing axis and with `PRIORITY_QUEUE.md`'s existing `density = benefit / cost` formula, applied one level up from individual work orders to whole initiatives. Read after AUTHORIZATION_EVIDENCE_MAPPING.md (Layer 4); `python3 program_graph.py --smoke-test` is the standing check.

**Core Concept conformance model (Layer 0):** See [`CORE_CONCEPT_MAPPING.md`](./CORE_CONCEPT_MAPPING.md) for a non-authoritative runnable model of the doctrine shape shared by Layers 1–5. `humanaios_core.py` models Z1 proposal, claimed Z2 ratification values, Z3 transition records, anti-cascade rules, callout routes, §A/§B rituals, and claim-vs-tree reconciliation. Its ratification hash is unkeyed and does not authenticate the caller; its execute operation writes a synthetic ledger row and performs no external action. `AUTHORITY_EFFECT` is `NONE`. The HCM bytecode in PR #812 is the machine-encoding layer (ratified 2026-10-12 as Q-HCM-CORE-MACHINE-01; see `docs/design/HUMANAIOS_CORE_MACHINE_V0_1.md` and `tools/humanaios_core_machine_v0_1.py` once #812 lands), and `HCM_TRANSLATION_FIXTURE` maps this model onto its instruction phases without substituting for HCM's externally authenticated exact-head authority evidence. `python3 humanaios_core.py --smoke-test` is the standing check and `test_humanaios_core_tier1.py` is protected baseline coverage. Ratified by Z2 on 2026-10-12 (Q-CORE-CONCEPT-MAPPING-01, ACCEPT; hash in REGISTERED.md).

---

## Appended Events

```
2026-10-31 — Z2 (Night) ratified Q-ZONE-Z011-RESEARCH-CAP-01 | Z-011 research moves from READ-ONLY to LIMITED cap (publishing infrastructure only; datasets/ and corrections/ append-only; no release without per-release Z2 record) | ACCEPT conditional on candidate §2.2 P1–P3; the release pipeline stays disabled until they hold | Ratification Hash a33a0e63d9f7a3709ba96e2cea0e69a143bf9103732840a26cfd8b6d4d6a2b57 (record in z1-inbox/2026-10-31/Z2_RULINGS_2026-10-31.md) | Filed by Z1 on direct Z2 instruction, this session; bound by Z2's merge
2026-10-12 — Q-HCM-CORE-MACHINE-01 re-pinned to PR #812 head c49eabe1 (merge of main carrying Layer 0, plus two protected tests binding HCM_TRANSLATION_FIXTURE to HCM's exact non-halting opcode path and asserting the non-authority boundary on both surfaces; no implementation, schema or receipt-contract file changed) | New RATIFY event, original record untouched | Re-pin Hash c0b9cc3566c61d8b54721474c8621302bb4d386f563dd9793a351be99603c77c (record in REGISTERED.md) | Same authentication condition as the original record
2026-10-12 — Z2 (Night) ratified Q-HCM-CORE-MACHINE-01 | HumanAIOS Core Machine v0.1 (issue #810, PR #812: deterministic bytecode compiler, integrity-checking decoder, pure replay VM, schema, design spec, verified-receipt consumption contract; HAIOS-TOOL-223) accepted as the machine-encoding layer of the Operations contract, with the preserved authority boundary (authority_effect NONE, can_authorize/can_execute/merge_authority/authenticated false, trust anchors external to the VM) as a ratified invariant | Ratified at PR #812 head 7fc8211 (published exact head caca0eac + merge of main) | Ratification Hash cb622b71c8a4b8e9b06d97b0b9e6bc1a588a423fe016349277192dbaabc6bd7f (full record in REGISTERED.md) | Authenticated APPROVED review on the exact head, admission record and merge of #812 remain separate Z2 acts | Record filed by Z1 on direct Z2 instruction, this session; the hash pins content, not identity — the record is bound by Z2's merge of PR #815 under a Z2 identity (governance convention and precedent, not a mechanical control: z2_ratification_gate's commit-author check is advisory and the active CODEOWNERS assigns every path to the authoring account) or superseded by a controlled-path ruling if Z2 runs .z1-control/ratify.py, which the validator does enforce
2026-10-12 — Z2 (Night) ratified Q-CORE-CONCEPT-MAPPING-01 | CORE_CONCEPT_MAPPING.md + humanaios_core.py + test_humanaios_core_tier1.py accepted as Layer 0 of the concept-to-code stack, non-authoritative (AUTHORITY_EFFECT NONE; HCM in PR #812 stays the machine-encoding candidate and is not ratified by this decision) | Ratified at PR #811 head cab7712c | Ratification Hash 424abe058f7708cdd5764345fe3adce8bc55525b927da9fca4c74d7df16d78b2 (full record in REGISTERED.md) | Direct Z2 instruction, this session
2026-10-11 — Q-CORE-CONCEPT-MAPPING-01 revised as a non-authoritative Layer 0 conformance fixture: authority effect NONE; unkeyed claimed-identity hash distinguished from authentication; modeled execution distinguished from external action; protected baseline coverage added; explicit translation to proposed HCM v0.1 phases; remains Z1-proposed and unratified
2026-10-02 — Z1 proposed Q-PROGRAM-GRAPH-MAPPING-01 (PROGRAM_GRAPH_MAPPING.md + program_graph.py: Programs as the graph layer connecting INTENT_GRAPH.yaml Objectives to cross-repo work and RESOURCE_UNITS.yaml cost, Layer 5 of the concept-to-code stack); awaiting Z2 RATIFY signature
2026-10-02 — Z2 (Night) finalized all four specifications with real digests | All status fields made consistent | Layer 1–4 concept-to-code stack complete | Ratification manifest updated | See digest records below | Governance integrity verified

**Specification Digest Record (Ratified):**
- Q-HCM-CORE-MACHINE-01: docs/design/HUMANAIOS_CORE_MACHINE_V0_1.md | sha256: 32f98d9d380a0c9bfb7f0f364080e94197c2e447b00baab4f186186a1a7b0ccb | Machine-encoding layer: HumanAIOS Core Machine v0.1 bytecode, decoder and replay VM (tools/humanaios_core_machine_v0_1.py sha256 ee537d72e98b2e78e6c95a30947695db2df04821eb36fbc88b08152f3c5b31cd; schemas/humanaios_core_machine_v0_1.schema.json sha256 d0976b10bf9477c06697a83ec08ccc1f2db8573fc0a53f119f5310e79b4b6e13; ratified at PR #812 head 7fc8211, re-pinned to head c49eabe1 where the design doc is sha256 1f92be767c95fc347ec4466b1237fd2d6cfe830ec7bb8aa0a92592f74761275c and the implementation and schema digests are unchanged) | Ratified 2026-10-12
- Q-CORE-CONCEPT-MAPPING-01: CORE_CONCEPT_MAPPING.md | sha256: f82f9e36ff9ddfa7de02d9df06245b71e6f21f48e29a716557c0b42995e51e91 | Layer 0: Non-authoritative governance conformance model → HCM translation (humanaios_core.py sha256 bac1615c64a78a2515caaf67b12201ce760cd3007ccbe6b5bf6456c7903a7fd7 at ratified head cab7712c; later Z2-instructed follow-ups on that file are post-ratification) | Ratified 2026-10-12
- Q-FRAMEWORK-MAPPING-01: FRAMEWORK_MAPPING.md | sha256: 3102473cbca79ae108d86fb296f6d73d4c6740b768bb3ecb088d90f0cec099fa | Layer 1: Unified mental model (Graph, Loop, Context, Harness, Prompt) → Z-roles | Ratified 2026-10-02
- Q-BOOT-PROCESS-MAP-01: BOOT_PROCESS_MAP.md | sha256: 0aa8b59d21956a7d9388e3924ac8468a8b06fff7a1b9e844de63e39bfaabb5c0 | Layer 2: Session boot chain → standard computer boot stages | Ratified 2026-10-02
- Q-FIVE-RINGS-MAPPING-01: FIVE_RINGS_MAPPING.md | sha256: de285b6de56f4ea817554df2647c3f3f0666d370ec64d39e630f9d36eb4ab396 | Layer 3: Book of Five Rings → executable operations | Ratified 2026-10-02
- Q-AUTHORIZATION-EVIDENCE-MAPPING-01: AUTHORIZATION_EVIDENCE_MAPPING.md | sha256: f84359917edfde483c3b49e59b7f9bd1047b69e9ce9dd35a205eda59559456ae | Layer 4: Authorization & evidence assurance → decision taxonomy | Ratified 2026-10-02

2026-09-28 — Z2 (Night) ratified Q-AUTHORIZATION-EVIDENCE-MAPPING-01 | AUTHORIZATION_EVIDENCE_MAPPING.md + authorization_evidence.py accepted | Layer 4 of the concept-to-code stack | Ratification Hash d44b986feb44aab056480650886575f98f011db35689a10b8be86f1f7e0fa23a (full record in REGISTERED.md) | Direct Z2 instruction, this session
2026-09-27 — Z1 proposed Q-AUTHORIZATION-EVIDENCE-MAPPING-01 (AUTHORIZATION_EVIDENCE_MAPPING.md + authorization_evidence.py: authorization & evidence assurance questions → executable checks, Layer 4 of the concept-to-code stack); ratified 2026-09-28 (see line above)
2026-09-25 — Z1 proposed Q-FIVE-RINGS-MAPPING-01 (FIVE_RINGS_MAPPING.md + five_rings.py: Book of Five Rings → executable machine operations, Layer 3 of the concept-to-code stack); ratified 2026-10-02
2026-09-19 19:00 UTC — Z2 (Night) ratified Q-INTENT-OS-WITNESS-LEDGER-01 | Witness ledger architecture approved | Human-machine decision attribution ledger | Phase 1–3 roadmap ratified | Enables scalable Z3 executor onboarding
2026-09-19 18:55 UTC — Z2 (Night) ratified Q-Z2-DUAL-AUTHORITY-GOVERNANCE-01 | Dual-authority Z2 model formalized | Both carly.r.anderson@gmail.com & aioshuman@gmail.com authorized | Machine authority via INTENT-OS capability | Stop hook to query INTENT-OS (Phase 1)
2026-09-14 — Z1 proposed Q-BOOT-PROCESS-MAP-01 (BOOT_PROCESS_MAP.md: REGISTERED.md's position in the session boot chain, mapped onto standard boot-chain stages); ratified 2026-10-02
2026-09-14 — Z1 implemented Option B (separate PLANNED_REPOS.md for roadmap repos, updated ZONE_REGISTRY.md & CLAUDE.md)
2026-09-10 22:13 UTC — Z1 proposed Q-FRAMEWORK-MAPPING-01 (FRAMEWORK_MAPPING.md: 5 AI engineering concepts → Z-roles)
2026-09-10 22:17 UTC — PR #264 merged (FRAMEWORK_MAPPING.md content); ratified 2026-10-02
2026-09-09 18:49 CST — Z2 (Night) ratified ORGANIZATION_BLUEPRINT_v1.md | ZONE_REGISTRY.md & CLAUDE.md ratified | Phase 0 READY
2026-09-09 — Z1 created ZONE_REGISTRY.md & CLAUDE.md from blueprint authority map spec
```

---

## How to Use This Document

**For proposers (Z1):** Read "Z1: Proposers" section. Know your cap. File candidate blocks. Wait for Z2 signature.

**For ratifier (Z2/Night):** Read "Admiral" + "Decision Routing" sections. Work the Z2 queue issue oldest first. Document all decisions as RATIFY events.

**For executors (Z3):** Read "Z3: Executors" and the independent verification rule. Merge only with the required Z2 hash, all applicable gates, and a separate human merge decision; for #1565-covered consequential work, require a separate exact-head PASS with no unresolved material findings. Emit VERDICT/CYCLE events. Send receipts.

**For CI/CD:** Apply the configured CODEOWNERS and CI rules. Run falsifier_lint, z2_hash_verify, registry_consistency, molt_anti_cascade gates. CODEOWNERS coverage is not evidence that human review occurred; passing CI is execution evidence only, not independent verification or human merge authorization.

**Per-repo CLAUDE.md files** should link to this document as authoritative and state repo-specific constraints (zone, proposer cap, executor assignment, escalation).

See **Framework Reference** section above for foundational material on CORE_CONCEPT_MAPPING.md, FRAMEWORK_MAPPING.md, BOOT_PROCESS_MAP.md, FIVE_RINGS_MAPPING.md, AUTHORIZATION_EVIDENCE_MAPPING.md, and PROGRAM_GRAPH_MAPPING.md — the concept-to-code stack, Layer 0 (the kernel) and Layers 1–5.

**PR Workflow & Quality Gates:** See [`.claude/PR_WORKFLOW_GUIDE.md`](./.claude/PR_WORKFLOW_GUIDE.md) for Z1's (Claude's) PR handling process. Covers task tracking, upfront scope documentation, local CI validation, and formal handoff to Z2. Uses automated verification script (`scripts/verify_pr_readiness.sh`) for manifest, document, and code quality checks before push. Essential reference for PRs with multiple findings or review feedback.


# HumanAIOS Operations - Systems Observatory E0 report

> Authority effect: **NONE**. Visualization is not authority. Candidate README graphic only; README is untouched.

## A. Identity and snapshot

- Source repository: `humanaios-ui/operations`
- Observed source revision: `cb46954c7b43fe91227552ffb536ccfdcd5a45f4`
- Observation timestamp: `2026-12-06T22:00:54Z`
- Generation timestamp: `2026-12-06T22:00:54Z`
- Freshness: **FRESH** - observed SHA equals default-branch head; observation within the 168 h limit
- Disposition: **NOT RELEASE-READY: observed failure or revoked authorization**

## Claims (evidence map)

Status: GREEN verified-in-scope, AMBER partial/awaiting, RED failure/blocker, GRAY unknown/not run, BLUE informational. Decision: RECOMPUTE / VALIDATED_REUSE / HOLD.

| ID | Sec | Status | Decision | Claim | Ref | Revision | Observed | Class | Verification | Depends on | Uncertainty |
|---|---|---|---|---|---|---|---|---|---|---|---|
| REV | A | BLUE | RECOMPUTE | Observed source revision cb46954c7b43 (default branch head at observation: cb46954c7b43) | `humanaios-ui/operations@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_GIT | NOT_INDEPENDENTLY_VERIFIED | - | Output commit differs from observed SHA by design (no self-reference). |
| CI_HEAD | E | RED | RECOMPUTE | Hosted CI at exact head: 2 check run(s) FAILED at exact head (ok 31, skipped 266, failed 2, pending 0) | `humanaios-ui/operations@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_GITHUB_CHECK_RUNS | HOSTED_CI_OBSERVED_NOT_INDEPENDENT | REV | Hosted CI pass is not release acceptance; skipped runs are not passes. |
| CI_CONTRADICTION | E | AMBER | HOLD - conflicting evidence | CONTRADICTION preserved: combined commit status = success while 2 check run(s) failed at the same head | `humanaios-ui/operations@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | CONFLICTING_EVIDENCE | NOT_INDEPENDENTLY_VERIFIED | CI_HEAD | Neither source overrides the other; failure kept. |
| PRS_OPEN | E | BLUE | RECOMPUTE | Open pull requests: 131 (incl. drafts) | `humanaios-ui/operations PRs (GraphQL)` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_GITHUB_API | NOT_INDEPENDENTLY_VERIFIED | - | Point-in-time count; not a velocity or health measure. |
| ISSUES_OPEN | E | BLUE | RECOMPUTE | Open issues: 206  | `humanaios-ui/operations issues` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_GITHUB_API | NOT_INDEPENDENTLY_VERIFIED | - | Point-in-time count; not a velocity or health measure. |
| PRS_MERGED | C | BLUE | RECOMPUTE | Merged PRs (all time): 872  | `humanaios-ui/operations PRs` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_GITHUB_API | NOT_INDEPENDENTLY_VERIFIED | - | Point-in-time count; not a velocity or health measure. |
| THREADS | H | AMBER | RECOMPUTE | Unresolved review threads on open PRs: >= 316 (across 63 PR(s)); PARTIAL SCAN: 100 of 131 open PRs read | `humanaios-ui/operations@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_GITHUB_GRAPHQL | NOT_INDEPENDENTLY_VERIFIED | - | First 100 open PRs / 100 threads each; outdated threads counted separately by source. |
| AUTH | A | BLUE | RECOMPUTE | Authority effect of this dashboard: NONE. No authorization is granted by it; none observed as revoked. | `humanaios-ui/operations@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED | NOT_INDEPENDENTLY_VERIFIED | - | Operator authorizations are recorded in GOVERNANCE.md / AUTHORITY_ASSIGNMENTS.yaml, not re-derived here. |
| COMP_INTENT_OS | G | BLUE | RECOMPUTE | INTENT-OS: NATIVE IMPLEMENTATION | `humanaios-ui/operations:tools/intent_graph_v1_0.py@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_REPO_FILE | NOT_INDEPENDENTLY_VERIFIED | REV | Graph/board tooling present; runtime operation not verified here. |
| COMP_RESOURCE_MINER | G | BLUE | RECOMPUTE | Resource Miner: NATIVE IMPLEMENTATION | `humanaios-ui/operations:humanaios-funding-pipeline/resource-miner/resource_miner/miner.py@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_REPO_FILE | NOT_INDEPENDENTLY_VERIFIED | REV | Scan workflow failed on observed head (see CI). |
| COMP_RESOURCE_BROKERAGE | G | BLUE | RECOMPUTE | Resource Brokerage: SYNTHETIC DEMONSTRATION | `humanaios-ui/operations:humanaios-funding-pipeline/resource-miner/resource_miner/broker.py@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_REPO_FILE | NOT_INDEPENDENTLY_VERIFIED | REV | FLTA IBI replay is synthetic (flta-ibi-broker-replay.yml). |
| COMP_SESSION_GRAPH | G | BLUE | RECOMPUTE | Session Graph: NATIVE IMPLEMENTATION | `humanaios-ui/operations:tools/state_continuity_verification_v0_1.py@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_REPO_FILE | NOT_INDEPENDENTLY_VERIFIED | REV | Structural adapter only; does not authenticate. |
| COMP_TRUTH_MAINTENANCE | G | GRAY | RECOMPUTE | Truth Maintenance: PROPOSED INTEGRATION - evidence path NOT FOUND at SHA | `humanaios-ui/operations:TRUTH_MAINTENANCE_NOT_FOUND@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_REPO_FILE | NOT_INDEPENDENTLY_VERIFIED | REV | No component by this name found. claim_state_machine.py is adjacent; not asserted equivalent. |
| COMP_SIGNAL_ROUTER | G | GRAY | RECOMPUTE | Signal Router: PROPOSED INTEGRATION - evidence path NOT FOUND at SHA | `humanaios-ui/operations:SIGNAL_ROUTER_NOT_FOUND@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_REPO_FILE | NOT_INDEPENDENTLY_VERIFIED | REV | Only a docs mention (docs/AI_CONTEXT_API_PATH_A.md, #640); no code found. |
| COMP_ON_TRACK_REFLEX | G | BLUE | RECOMPUTE | On-Track Reflex: NATIVE IMPLEMENTATION | `humanaios-ui/operations:.github/workflows/on-track-reflex-observe.yml@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_REPO_FILE | NOT_INDEPENDENTLY_VERIFIED | REV | Advisory observer; operational verification not assessed here. |
| COMP_WITNESS | G | BLUE | RECOMPUTE | Witness: NATIVE IMPLEMENTATION | `humanaios-ui/operations:tools/witness_framework.py@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_REPO_FILE | NOT_INDEPENDENTLY_VERIFIED | REV | Contract in WITNESS_SERVICE_CONTRACT.md. |
| COMP_SCVC | G | BLUE | RECOMPUTE | SCVC: NATIVE IMPLEMENTATION | `humanaios-ui/operations:.github/workflows/scvc-milestone-witness.yml@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_REPO_FILE | NOT_INDEPENDENTLY_VERIFIED | REV | docs/RUNNING.md (2026-11-26) says its timer is switched off; current state UNKNOWN. |
| COMP_ACAT | G | BLUE | RECOMPUTE | ACAT: NATIVE IMPLEMENTATION | `humanaios-ui/operations:agent_coordination/acat_loop.py@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_REPO_FILE | NOT_INDEPENDENTLY_VERIFIED | REV | Self-report revision is not demonstrated improvement. |
| COMP_RESOURCE_UTILITY | G | BLUE | RECOMPUTE | Resource utility: NATIVE IMPLEMENTATION | `humanaios-ui/operations:humanaios-funding-pipeline/resource-miner/resource_miner/resource_utility.py@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_REPO_FILE | NOT_INDEPENDENTLY_VERIFIED | REV | Measured human workload/benefit: UNKNOWN. |
| FINDINGS | F | BLUE | RECOMPUTE | Registered finding/hypothesis IDs mentioned in REGISTERED.md: 102 distinct (not independently verified) | `humanaios-ui/operations:REGISTERED.md@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_REPO_FILE | NOT_INDEPENDENTLY_VERIFIED | - | ID mentions are not a count of verified findings; no effect sizes ingested. |
| EXPERIMENTS | F | BLUE | RECOMPUTE | Experiment directories under experiments/: 28 (results not ingested) | `humanaios-ui/operations@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED_REPO_FILE | NOT_INDEPENDENTLY_VERIFIED | - | Directory count is not a measured result. |
| TESTS_LOCAL | F | GRAY | RECOMPUTE | Locally tested (repository suite): UNKNOWN / not run by this generator | `humanaios-ui/operations@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED | NOT_RUN | - | - |
| WORKLOAD | I | GRAY | RECOMPUTE | Agent capability / human workload measurement: UNKNOWN (none ingested) | `humanaios-ui/operations@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | OBSERVED | NOT_INDEPENDENTLY_VERIFIED | - | Human usefulness is not measured yet. |
| L_IMPLEMENTED | K | GREEN | RECOMPUTE | Implemented (code present at SHA): present (merged code; operation not asserted) | `humanaios-ui/operations@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | TRUTH_LADDER | FILE_PRESENCE | REV | Merged PR != verified outcome; passing test != acceptance; visualization != authority. |
| L_LOCAL | K | GRAY | RECOMPUTE | Locally tested: UNKNOWN | `humanaios-ui/operations@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | TRUTH_LADDER | DERIVED | TESTS_LOCAL, L_IMPLEMENTED | Merged PR != verified outcome; passing test != acceptance; visualization != authority. |
| L_HOSTED | K | RED | RECOMPUTE | Hosted CI tested (exact head): FAILED | `humanaios-ui/operations@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | TRUTH_LADDER | DERIVED | CI_HEAD, L_LOCAL | Merged PR != verified outcome; passing test != acceptance; visualization != authority. |
| L_INDEP | K | GRAY | RECOMPUTE | Independently verified: UNKNOWN (no evidence ingested) | `humanaios-ui/operations@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | TRUTH_LADDER | NOT_RUN | L_HOSTED | Merged PR != verified outcome; passing test != acceptance; visualization != authority. |
| L_HUMAN | K | GRAY | RECOMPUTE | Human accepted: UNKNOWN (no evidence ingested) | `humanaios-ui/operations@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | TRUTH_LADDER | NOT_RUN | L_INDEP | Merged PR != verified outcome; passing test != acceptance; visualization != authority. |
| L_DEPLOY | K | GRAY | RECOMPUTE | Authorized for deployment: UNKNOWN (no evidence ingested) | `humanaios-ui/operations@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | TRUTH_LADDER | NOT_RUN | L_HUMAN | Merged PR != verified outcome; passing test != acceptance; visualization != authority. |
| L_BENEFIT | K | GRAY | RECOMPUTE | Actual human benefit: UNKNOWN (no evidence ingested) | `humanaios-ui/operations@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | TRUTH_LADDER | NOT_RUN | L_DEPLOY | Merged PR != verified outcome; passing test != acceptance; visualization != authority. |
| L_NET | K | GRAY | RECOMPUTE | Net resource benefit: UNKNOWN (no evidence ingested) | `humanaios-ui/operations@cb46954c7b43fe91227552ffb536ccfdcd5a45f4` | `cb46954c7b43` | 2026-12-06T22:00:54Z | TRUTH_LADDER | NOT_RUN | L_BENEFIT | Merged PR != verified outcome; passing test != acceptance; visualization != authority. |

## Truth ladder (never promoted silently)

- GREEN: Implemented (code present at SHA): present (merged code; operation not asserted)
- GRAY: Locally tested: UNKNOWN
- RED: Hosted CI tested (exact head): FAILED
- GRAY: Independently verified: UNKNOWN (no evidence ingested)
- GRAY: Human accepted: UNKNOWN (no evidence ingested)
- GRAY: Authorized for deployment: UNKNOWN (no evidence ingested)
- GRAY: Actual human benefit: UNKNOWN (no evidence ingested)
- GRAY: Net resource benefit: UNKNOWN (no evidence ingested)

## Hook table (stale-claim events)

| Event | Source trigger | Affected claims |
|---|---|---|
| new commit on default branch | push | AUTH, CI_CONTRADICTION, CI_HEAD, COMP_ACAT, COMP_INTENT_OS, COMP_ON_TRACK_REFLEX, COMP_RESOURCE_BROKERAGE, COMP_RESOURCE_MINER, COMP_RESOURCE_UTILITY, COMP_SCVC, COMP_SESSION_GRAPH, COMP_SIGNAL_ROUTER, COMP_TRUTH_MAINTENANCE, COMP_WITNESS, FINDINGS, L_HOSTED, L_IMPLEMENTED, REV |
| changed PR head | pull_request:synchronize | CI_CONTRADICTION, CI_HEAD, L_HOSTED, PRS_MERGED, PRS_OPEN, THREADS |
| CI completion / failure | workflow_run:completed | CI_CONTRADICTION, CI_HEAD, L_HOSTED |
| review finding / thread change | pull_request_review|pull_request_review_comment | THREADS |
| resolved / changed issue | issues | ISSUES_OPEN |
| changed authorization | push touching GOVERNANCE/CODEOWNERS/AUTHORITY_* | AUTH |
| resource availability change | push touching resource paths | COMP_ACAT, COMP_INTENT_OS, COMP_ON_TRACK_REFLEX, COMP_RESOURCE_BROKERAGE, COMP_RESOURCE_MINER, COMP_RESOURCE_UTILITY, COMP_SCVC, COMP_SESSION_GRAPH, COMP_SIGNAL_ROUTER, COMP_TRUTH_MAINTENANCE, COMP_WITNESS, L_IMPLEMENTED |
| experiment result | push touching experiments/ or REGISTERED.md | EXPERIMENTS, FINDINGS |
| human outcome observation | human-entered outcome record | L_BENEFIT, L_DEPLOY, L_HUMAN, L_INDEP, L_NET, WORKLOAD |

## Recompute / reuse / HOLD per section (this run)

- A Identity & observation: RECOMPUTE
- B Executive summary: RECOMPUTE
- C Development progression: RECOMPUTE
- D Architecture & dependency map: RECOMPUTE
- E Repo & CI status: HOLD
- F Measured progress & results: RECOMPUTE
- G Existing resources vs missing: RECOMPUTE
- H Open findings & priorities: RECOMPUTE
- I Human vs agent work: RECOMPUTE
- J Critical path: RECOMPUTE
- K Evidence limits & disposition: RECOMPUTE
- L Recommendation: RECOMPUTE

## Recommendation

1. Triage the failing exact-head check runs (see claim CI_HEAD) and decide whether each is a release blocker.
2. Resolve or explicitly defer the unresolved review threads.
3. Resolve HOLD claims (conflicting/missing/malformed evidence) before relying on them.
4. Obtain independent verification and a human outcome observation before any benefit claim.

## Measurements (this run; UNKNOWN where unmeasured)

- source records inspected: 299 check runs, 206 issues, 131 PRs (counts)
- claims: 31
- claims independently supported: 0 (no independent verification ingested)
- stale claims detected: 0
- contradictions preserved: 1
- HOLD claims: 1
- human usefulness: UNKNOWN (not measured yet)
- Restricted observation keys dropped before output: 0


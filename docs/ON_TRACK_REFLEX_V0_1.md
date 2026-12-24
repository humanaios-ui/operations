# On-Track Reflex v0.1 — observation pilot

**State:** Z1 proposal / read-only experiment; not an admission gate.  
**Objective:** INTENT_OS_RESOURCE_MINER_USABLE.  
**Anchor:** Issue #822: user enters a natural-language objective on the existing `/intent-os` page, receives evidence-bearing public Resource Miner candidate links, and can make an informed decision. Issue #928 tracks this observer.  
**Authority:** NONE. `WITNESS_IS_NOT_THE_AUTHORITY`.

## Core question

> Of everything we are building, what actually moves us toward a **usable** INTENT-OS and Resource Miner?

Measure movement as a *verified change in user capability*, not the number of issues, PRs, generated files, CI runs, or agent claims.

## Three independent claims

1. **Goal mapping:** Does the work item explicitly declare it supports the objective? The declaration is a claim, not proof. Fixed pilot anchors (#822, #928) are recorded as declared objective anchors.
2. **Implementation / verification:** Does the exact proposed or merged code actually pass the relevant tests? The current pilot does **not** query exact-head CI. PR existence never implies tests passed; issue closure never implies implementation.
3. **Observed use:** Did a human successfully use the deployed INTENT-OS / Resource Miner path to achieve the stated interaction? **Not measured in v0.1.** An independently checked run/receipt is required before claiming a usable outcome.

The v0.1 overall state is always **UNVERIFIED** by construction. A maintainer-applied `blocked` or `needs-human` label can indicate **AT_RISK** for a goal-mapped item, but a label is not independently verified root-cause evidence. There is no path to ON_TRACK in v0.1.

## Existing repository components

The observer adds a projection, not a rival governance substrate. `SEED.md`, `CURRENT.md`, `INTENT_GRAPH.yaml`, `EVIDENCE_GRAPH.json`, `GRAPH_ALIGNMENT.yaml`, the Coordinator, and protected CI remain in their separate roles. Some graph artifacts expressly say **PROPOSED**; the observer does not ratify them or treat agreement between agents with shared sources as independent verification.

## Use

Local deterministic fixture:

```sh
cd humanaios-funding-pipeline/resource-miner
python3 -m resource_miner.on_track_reflex --smoke-test
python3 -m unittest discover -s tests -p 'test_on_track_reflex.py' -v
python3 -m resource_miner.on_track_reflex --input path/to/github-issues.json \
    --json-out outputs/report.json --markdown-out outputs/report.md
```

GitHub read-only observation:

```sh
GITHUB_TOKEN='<read-only token>' python3 -m resource_miner.on_track_reflex \
    --repo humanaios-ui/operations --max-pages 3 \
    --json-out outputs/report.json --markdown-out outputs/report.md
```

Use the GitHub Actions `on-track-reflex-observe` manual run or an issue/PR change to generate a run summary and downloadable JSON/Markdown artifact. It fetches up to three pages (100 entries each) of **open** GitHub issues including PRs, plus closed objective anchor #822. Offset pagination is not a point-in-time snapshot; the report **never claims a complete open-work inventory**, even when the last page has no next link. It signals repeated rows as sampling instability, and explicitly omits closed-work history and other repositories. API failures produce a failed job, not an optimistic result.

No credentials are stored in the JSON. No issue, pull request, workflow, deployment, source-of-truth file, or protected setting is changed by the workflow.

### Declaration for work truly associated with the goal

Place this single exact line as the **first non-empty line** of an issue or PR body. CRLF or LF is accepted. All later declarations are checked for contradictions. A fenced example elsewhere in the body is not a declaration:

```text
on_track_target: INTENT_OS_RESOURCE_MINER_USABLE
```

This is a self-declaration. It has no admission or governance effect. Never automatically apply it to unrelated issues. Unmapped work remains visible as `UNMAPPED`; the bot must not attach a strategy label by topic resemblance alone.

## INTENT-OS consumer contract

Schema: `humanaios.on_track_reflex/v0.1`. See `schemas/on_track_reflex_v0_1.schema.json`.

Fields: `scope` (sampling completeness and blind spots); `counts`; `items` (work links, declared goal mapping, proposal state, CI = UNVERIFIED, user outcome = UNVERIFIED, blockers, next action); deterministic `snapshot_sha256`.

The JSON is a **projection** from GitHub observations. The existing INTENT-OS UI could render this as a separate “What moved our goal?” panel **after** an approved, authenticated, read-only artifact transport has been verified. The existing public Resource Miner route must not silently fetch private CI/issue data or expose operator records. This pilot does **not** deploy a dashboard and does not claim a live production read.

## Evaluation gate — 30 items

Independently label 30 historical or synthetic work items, with people blinded to the reflex verdict. Stratify across: genuinely goal-linked work, unrelated work sharing keywords, PRs with passing tests but no usable outcome, blocked work, closed work without deployment, and deliberately misleading agent statements.

Record:
- False-green rate = falsely ON_TRACK / not actually verified complete (must remain zero in pilot).
- Mapping false positives and false negatives against human-reviewed goal links.
- Drift missed / true divergent items.
- Minutes and decisions saved relative to manual issue/PR review.

Repeat on real GitHub observations. **No status check promotion, automatic admission, model training, merge, rollout, or public dashboard** until separate review, independent evidence, and human approval.

## Next bounded milestone

Add a read-only *exact-commit CI receipt* adapter and an independent, replayable `/intent-os` production smoke receipt: user objective submitted → candidates visible → official source accessible → eligibility uncertainty accurately communicated. Only then can the INTENT-OS operator panel show **TESTED** or **OBSERVED** with honest provenance.

**Falsifier:** A merged PR, a README claim, a model-written test claim, a proposed graph relation, or a successful workflow alone produces a verified real-world outcome. If any can, reject the reflex.

## Security and provenance of candidate code

Pull-request workflow runs execute PR-controlled candidate code; the read-only API token must not be treated as a witness credential. Every report and Actions summary labels the event and checkout commit and marks PR events as `candidate_code: true`. The observation never grants authority and does not establish independence. `complete_open_work_inventory` stays `false` for offset pagination, and dangerous issue titles are HTML-escaped before Markdown and HTML rendering.

## 2026-12-05 — Graph-loop-hook replay and post-merge learning

**Record type:** bounded engineering observation and proposed learning, Z1; authority_effect NONE. Not a ratification, admission, live connector, required-check change, deployment, or proof of human benefit. Preserve the existing #928 target and the #640/#641 Signal Router/session-persistence work. Use the existing session graph (#677), project-management study (#1043), Resource System (#588), complementarity (#826), evidence replay (#1002), and strict data boundary (#1143). Do not create a second tracker or copy raw private transcripts into this repository.

### Progress and evidence

| Stage | Observed result | Boundary |
|---|---|---|
| E0: FLTA review → correction → CI readback | FLTA #24 request budget corrected; 17 maximum-length multibyte fields fit, over-limit body rejected before save. [Exact push replay, 32/32 tests](https://github.com/humanaios-ui/findlocaltattooartists/actions/runs/47581118691/job/145865544135), head `340af10379fdc663931ea410c2187f86a8efb59d`. Original 11 threads across #18/#24/#26: 10 resolved at that observation; seven outdated threads were reconciled, not mechanically patched. | Historical observation, not current readiness. One replayed loop, not exhaustive ChatGPT history extraction or repository graph coverage. |
| E1: evidence-to-attention candidate | Investigator-reported in-memory replay: 20/20 cases on three live connector observations plus synthetic negatives; 24/24 expanded local replay reported in prior session. #24 targeted regression verified, #26 then-draft checks passed, #18 unresolved failure actionable. | Candidate only; expanded local package not independently re-executed here. No native consumer integration or human workload trial. |
| E2: native observer → progress consumer | [Operations #1535](https://github.com/humanaios-ui/operations/pull/1535), head `0d6fec753d77ab30cdad658258750839bcc8ec3a`. [Exact-head native CI](https://github.com/humanaios-ui/operations/actions/runs/47583858663/job/145874235121): 75 Python tests passed (includes 9 E2 tests), 6 Node browser-script tests passed, live local Miner HTTP witness TESTED_LOCAL_HTTP, progress UNVERIFIED. | Two E2 tests deliberately reproduced defects. Exact #943 source tested against pinned base dependencies, not a merged fix. No production or human outcome. Later review challenges E2's test design; see below. |
| Post-merge correction | [Operations #1534](https://github.com/humanaios-ui/operations/pull/1534) merged at `55887ab275f1f613bb75c413376ee4a9ef11e4be` on Dec 5 at 23:54:13 UTC with 24 still-open review threads: 7 Copilot, 17 CodeRabbit (9 Major). [#1537 corrective candidate](https://github.com/humanaios-ui/operations/pull/1537), head `38fb1f5a6f0a223edb9ed548010cc56429c8b433`, has passing [exact push replay](https://github.com/humanaios-ui/operations/actions/runs/47585580005/job/145879688232). | 652 passing, 10 skipped, 0 failing Python tests (11 new included); 8 IBI tests, 12 fictional matched scenarios per arm, 9 Node tests, 6 valid schema specimens accepted and 5 invalid specimens rejected. All 24 original threads still open at latest readback. No full independent finding disposition, admission or human benefit. |

### Lessons: what the evidence actually establishes

1. **A commit is not a review snapshot.** At unchanged heads, new review findings appeared after an earlier successful replay. A current readiness observation needs repository + PR identity, head and tested checkout SHA, run/job IDs and outcomes, review thread IDs and state, observation time, scope/completeness and provenance. Re-read the head, review state and checks before consequential decisions. A synthetic merge checkout is not the exact PR head; label both. Review completion and code revision are distinct; do not deduplicate away a changed review state.
2. **Merged is not corrected or authorized.** #1534's seven Copilot findings (23:47 UTC) and seventeen CodeRabbit findings (23:51 UTC) preceded the 23:54 UTC merge. Passing prior replay did not answer them. Conversely, FLTA #15's two new Copilot findings arrived at 23:55 UTC after its 23:54:34 merge. Review timing matters. A proposed corrective PR and a reply do not resolve the original finding or prove the deployed code changed. Use existing coordinator and human admission controls, not a new approval system. Operations #1533 already proposes a separate Z2 checklist/merge guard; it is not in effect and currently has three unresolved reviews. Do not conflate that candidate with source-review enforcement or ratify it by reference.
3. **Scope rejection is not identity authentication.** Native `on_track_reflex.py` rejects an explicitly foreign repo argument and the progress consumer rejects foreign work links. However the default-scope row builder constructs Operations refs from the supplied number and configured repo; it does not bind the incoming PR's own repository URL. Source inspection confirms the mechanism reported in [#1535 review](https://github.com/humanaios-ui/operations/pull/1535#discussion_r4814051276). Passing explicit-repo rejection does not prove that mislabelled FLTA rows cannot enter a default-scoped fixture. Do not relabel foreign IDs as Operations. Add a historical counterexample and a negative identity-binding test before cross-repo integration.
4. **Do not bake defects into permanent tests.** #1535's [second review](https://github.com/humanaios-ui/operations/pull/1535#discussion_r4814051256) identifies a historical blob check against live modules and a test requiring the existing defect to persist. Separate immutable historical baseline fixtures from current-contract assertions; a correct fix should not fail solely because the historical blob changed. Re-run #943's corrected behavior against the live candidate.
5. **Separate causes of red checks.** #1537's On-Track observer/execution, repository coordinator and molt-tier workflows failed at actual GitHub API reads with HTTP 403 installation core quota remaining zero. See [execution job](https://github.com/humanaios-ui/operations/actions/runs/47585601440/job/145879759518), [observer job](https://github.com/humanaios-ui/operations/actions/runs/47585601323/job/145879759300), [coordinator job](https://github.com/humanaios-ui/operations/actions/runs/47585862620/job/145880708335), [molt job](https://github.com/humanaios-ui/operations/actions/runs/47585601557/job/145879760112). Synthetic throttle tests are not the live outage. A verified exhausted quota is a dependency signal, not evidence of a broker regression. Preserve the fail-closed gate; no retry storm, alternate credential, or bypass. Separate unknown 403 causes from confirmed quota exhaustion.
6. **Technical progress is not an outcome.** Preserve intention declared, implementation/technical test state, production state, and verified human outcome as separate claims. No report, digest, agent statement, merge, or passing workflow alone grants authority. Distinct reviewer accounts alone do not establish independent evaluation. Review text and file paths are untrusted data; verify against exact current code, then correct only still-valid findings.

### Latest bounded review snapshot (December 5 Central time / December 6 UTC session)

The snapshot below supersedes the earlier E1 three-specimen classification for readiness purposes. It is not a complete inventory or a signed custody receipt. Draft status and counts are mutable.

| Work | Latest observed state | Next bounded action |
|---|---|---|
| FLTA [#24](https://github.com/humanaios-ui/findlocaltattooartists/pull/24) | Same head as E0; 4 new unresolved Copilot threads; request-budget regression remains historical evidence. | Check PR-path test trigger, native CRLF normalization, UTF-16 database length parity and mandatory whitespace checks. Findings require source/test review. |
| FLTA [#26](https://github.com/humanaios-ui/findlocaltattooartists/pull/26) | Head `3f61578d354445795825f61d586f479d2667a3c1`; no longer draft, 3 unresolved threads, 8 sampled workflow successes. | Check exact checkout, no-JS form confidentiality, modified-link behavior; do not infer readiness. |
| FLTA [#18](https://github.com/humanaios-ui/findlocaltattooartists/pull/18) | Head `30d8df7b75dca650acd7c77d443a44d0cb3a0e28`; 1 unresolved thread, [VHS browser job failure](https://github.com/humanaios-ui/findlocaltattooartists/actions/runs/47581029684/job/145865264369). | Investigate page termination and decoded disclosure-frame mismatch; root causes UNKNOWN. Do not relax tests to green. |
| FLTA [#15](https://github.com/humanaios-ui/findlocaltattooartists/pull/15) → [#27](https://github.com/humanaios-ui/findlocaltattooartists/pull/27) | Original two post-merge threads open; candidate `5f77af011a4cab9cd33e1113d9e3aaeb59906b2a` remains draft, four sampled workflows now successful (CI, CodeQL, public landing, browser acceptance). [Seven preview unit tests passed on synthetic merge checkout containing head](https://github.com/humanaios-ui/findlocaltattooartists/actions/runs/47585909927/job/145880745433). | Review bounded metadata preflight, preview-only status, and residual deliberate upload decode risk. No deployment or real-device claim. |
| FLTA [#22](https://github.com/humanaios-ui/findlocaltattooartists/pull/22) | Merged, original scope thread now resolved; three sampled workflows passed. | Config/docs/tests align for authorized issuer/audience identifiers; private identity allowlist remains runtime-only. Actual deployed binding and OTP success UNKNOWN. |
| Operations [#1534](https://github.com/humanaios-ui/operations/pull/1534) → [#1537](https://github.com/humanaios-ui/operations/pull/1537) | #1537 now open, not draft, unchanged corrective head; dedicated replay passed; no inline threads at readback is not independent approval. Four latest sampled workflows failed on confirmed quota exhaustion. | Hold brokerage integration. Reconcile all original 24 threads against corrected head, review fresh gates and authenticated admission. Regenerate legacy screens against new revision binding if accepted. |
| Operations [#1535](https://github.com/humanaios-ui/operations/pull/1535) | Now open, not draft; 2 unresolved review findings; earlier native run passed, later coordinator failed. | Correct historical test coupling and foreign-identity counterexample before E3. |
| Operations [#943](https://github.com/humanaios-ui/operations/pull/943) | Open draft, historical failed checks, tested candidate code not merged. | Reconcile current base and exact-head admission; do not transfer E2 evidence to merge readiness. |

### Proposed Signal Router semantics — not yet implemented

Reuse the existing `attention_route` vocabulary; do not grant permission from classification. A verified unresolved software defect may be `AGENT_ACTIONABLE` (subject to scope and authorization). A verified exhausted external API budget is `EXTERNAL_DEPENDENCY`; missing or stale evidence is a waiting/unknown state, not a pass or an assumed cause. A reconciled scope discrepancy or completed technical regression may be `INFORMATIONAL`, until new evidence changes that classification. Human decisions require separately authenticated authority evidence, not the word "authority", a review comment or a failed status. The legacy keyword router in `tools/ai_context_generator_v0_1.py` classified all three E1 specimen descriptions as NEEDS_HUMAN; this is not a reliable authorization boundary.

Proposed bounded observation key: repository, object type/number, exact head, evidence kind, immutable evidence reference plus observed revision/state. Use stable keys for repeat delivery and preserve new observations separately. Record time and scope; authenticate source ownership, verify object/checkout identity, bound pagination and disclose missing coverage. Never treat a content hash as source authentication. Reject/hold unknown or mismatched repo, missing head, changed review state, failed or stale checks, contradictory receipts, and forged outcome claims. Preserve original sources and link the corrective PR; no automated issue closure, execution or authority.

### Next gate: E3 (HOLD)

Operator direction is to prioritize #1534 corrective work before advancing brokerage integration, and reconcile #15/#22. Reuse the actual #641/#640 and #928 contracts; no cross-repo allowlist expansion or production changes are authorized by this record. First reconcile #1537, #1535 and #943 (no duplicate active implementation), then prove one explicit read-only, source-bound FLTA observation traverses the native consumer without changing repo identity or promoting authority/outcome. Include changed-thread-on-same-head, pre/post-merge review timing, wrong repo with default scope, stale checkout, unknown vs known quota failure, duplicate deliveries, malformed receipts and valid correction controls. Independently review the experiment and retain the 30-case blinded study. Measure false green, missed defects, review minutes, repeated requests and actual human outcomes separately. No retrospective rewriting of prior receipts.

**Falsifier:** Any foreign row is relabelled into Operations, any new review debt disappears because a commit is unchanged or merged, any unavailable source becomes verified, or any report alone grants authority or positive human outcome. Reject the candidate if any occurs.


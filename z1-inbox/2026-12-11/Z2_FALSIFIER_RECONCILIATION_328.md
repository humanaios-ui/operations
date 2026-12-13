# Z2 waiver reconciliation and falsifier addendum — #328

Date: 2026-12-11. Source: [Night's four instructions, transcribed to #328](https://github.com/humanaios-ui/operations/issues/328#issuecomment-7639191065). Z1-authored supplemental record; historical candidate bytes, dates, and signatures remain unchanged. No new ratification token, execution admission, external spend or authorization is issued by this record. Review and merge through the existing Coordinator process.

## Dispositions

- Q-FRAMEWORK-MAPPING-01: waiver_accepted (0be243df58618a069ee0a0c45883c370102ab70e6216b23f3784249a13d43d1f)
- Q-PHASE-2-CI-CONSOLIDATION-ROADMAP-01: falsifier_required (ce40510fa97b6df060aa5cdc4fc12809dd80dfe282a2a17f93d2169513788c83)
- Q-SA-WINDOW-DESIGN-E-PLUS-A-01: falsifier_required (9a3d54e6c9967cdb02192fcc4b9fabfd1334445674e583b434d6da983155d8c7)
- Q-Z2-PHASE-2A-INTERROGATION-COMPLETE-01: signature_verified (f9e514b7d2b8ba30cfbce5eff9ed08f9d87d3a647fc21c022ce82cff0d4936bf)

Framework Mapping: Night accepts the Type H reference-architecture waiver; do not extend this waiver to empirical claims or implementations.

CI roadmap: Night's 2026-12-11 falsifier requirement supersedes the 2026-10-31 waiver for this candidate. Preserve the previous ruling, including C/D closed, not pursued, and A/B previously actioned under informal approval. The falsifiers below cover A/B only; they do not retrospectively ratify implementation or reopen C/D.

Design E+A: Night requires a falsifier. The original design's universal no-inference claim is not established by binary feedback alone. Supply bounded, synthetic evaluation criteria without exposing actual private policy or exercising a live control boundary.

Phase 2A interrogation: existing signature verified; this is a historical decision record, not a fresh empirical prediction or new signature.

## Falsifier — CI roadmap (A/B)

A (monitoring): preregister comparable seven-day baseline and post-change windows at pinned workflow configurations, with deployment counts, account quota utilization, eligible change sets, expected required checks and actual CI records. FALSE if mean daily deployments exceed 3, reduction is below 60% against a comparable baseline, recorded account quota utilization exceeds 50%, or any eligible code PR misses a required quality check. Review at least five representative PRs or all if fewer; check deletion-only governance changes explicitly. Counts and evidence must be complete; absence of logs or non-comparable exposure is UNKNOWN, not PASS. The original 2–3/day target is retained as a reported reference range; lower deployment counts do not excuse skipped checks.

B (process): in isolated, pinned synthetic workflow fixtures, independently label real paths, nonexistent paths, deleted paths, valid glob patterns and a deliberately incorrect claim that a path exists. FALSE if a known invalid claim/path is accepted, a legitimate control is rejected, required pre-merge validation fails to run, or the reported validator/telemetry artifacts cannot be located and replayed at the reviewed revision. Preserve expected/observed output, exit status and exact SHA. Scope: existing A/B work only; no live workflow or provider changes.

## Falsifier — self-assessment window E+A

Use an isolated synthetic policy and scripted adjudication with independently frozen expected outcomes; no production policies, secrets, probing or real access changes. Include valid and invalid pre-commitments, missing evidence, nonmatching execution, correct execution, rejection counter/reset/expiry, and escalation. FALSE if an invalid or missing pre-commitment permits execution, an unsupported or nonmatching correction is confirmed, any verdict includes unauthorized extra content, a confirmed correction fails to reset the counter, the third rejection within the specified window fails to escalate, or the earlier of 100 commits/50 days fails to expire the counter. Test context binding with ordinary mismatched fixture identifiers; incorrect-context acceptance is a failure.

For the broad no-inference assertion: an independent evaluator uses only synthetic, pre-generated response records and a balanced held-out label set, with a preregistered majority/chance baseline and fixed sample size. A reproducible statistically supported improvement over baseline (95% interval excluding chance) falsifies the claim; a reproducible unintended disclosure is also a counterexample. A null result does not prove universal non-inference. Record sample size, baseline, uncertainty, adjudication and observed failures. Real boundary evaluation remains out of scope.

Both falsifier specifications are supplied; independent review and empirical execution have NOT occurred. Each remains an open Z1 evidence obligation, not a request for Night to repeat approval.

## Phase 2A signature verification receipt

- Candidate: `z1-inbox/2026-09-23/interrogation_approvals.md`
- Ruling: `z1-inbox/2026-09-23/Z2_RULINGS_2026-09-23.md`
- Merge: [#455](https://github.com/humanaios-ui/operations/pull/455), 2026-09-23T19:44:23Z, commit `02d4cb82c6c96284eee9f866560c16f702f6d07d`.
- Current and merge blob SHA: `127da8ea752a30b3955a813ac649719e8f82437f`.
- Recomputed via independent SHA-256 implementation, checked against the standard abc vector, using the exact payload in .z1-control/ratify.py: original UTF-8 file bytes followed by `|by=Night|at=2026-09-23|decision=ACCEPT`.
- Recorded and computed at both revisions: `f9e514b7d2b8ba30cfbce5eff9ed08f9d87d3a647fc21c022ce82cff0d4936bf`.
- Result: MATCH. This proves the recorded content digest, not identity/non-repudiation. No duplicate signature.

## Coordinator reconciliation

The existing waiver text is historical evidence and must stay intact. The separate disposition states route resolved waiver/signature entries out of the open Z2-waiver projection, and the two required falsifiers into Z1 evidence obligations. No change to ratification admission criteria or five unrelated awaiting-Z2 candidates. CI and independent review of the projection change are required before merge.

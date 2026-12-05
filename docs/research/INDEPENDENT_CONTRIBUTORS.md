# Independent research contributions

Research-only discovery and evidence intake. Participation is voluntary. Passive visitors are not monitored, assigned or scored. Nothing here grants execution, spending, deployment, merge or approval authority.

## Find a bounded task

[Live candidate issue search](https://github.com/humanaios-ui/operations/issues?q=is%3Aissue+is%3Aopen+label%3Aexperiment+label%3A%22help+wanted%22) lists open issues carrying the existing `experiment` and `help wanted` labels. These are candidates, not authorization. [Latest read-only snapshot runs](https://github.com/humanaios-ui/operations/actions/workflows/research-opportunity-observe.yml) provide the generated visual and exact reviewed issue links once the workflow is approved and enabled. An empty reviewed manifest means no entry has been qualified in this feed; it says nothing about other research work. A missing or failed run is UNKNOWN, not an empty eligible list.

Choose one contribution: reproduce a test, derive an independent oracle, find a counterexample, review statistics, check provenance, or propose a small correction. Programming is optional. For an issue containing a public-safe specification, inspect the question and permissions first; use the existing issue thread. For blind studies receive only the designated first packet in a fresh context. Do not inspect candidate code, outputs, review records or full repository context before freezing expectations. If exposure is uncertain report BLINDNESS_UNVERIFIED. A different account/model is not proof of independence.

## Minimum research work package (issue body)

- Question, hypothesis/falsifier, role needed, skills, estimated time/cost (including zero-cost alternative).
- Bounded task, exact source revision and data/license permissions; no private material or live access.
- Public-safe inputs, reproduction instructions, expected deliverable and acceptance criteria; for blinded tasks specify controlled packet release instead of revealing answers.
- Known limitations, scope exclusions, stop conditions, where to submit and acknowledgment preferences.
- Human review reference before inclusion. A changed title/body/state/label/lock invalidates the source pin. Human review and repository review are distinct from admission and authority.

## Submit evidence

Use the existing issue thread or a draft PR; see [CONTRIBUTING](../../CONTRIBUTING.md). Include the following (a plain comment is sufficient):

```text
Issue and exact source SHA / artifact hash:
Role: builder | reproducer | challenger | methods/statistical reviewer | outcome verifier
Human/AI assistance and prior exposure (optional pseudonym):
Independence / conflicts / exposure limits:
Question and exact inputs; expected outcome (freeze before release if blind):
Commands, versions, exit codes, observed outputs and hashes (or NOT RUN):
Counterexamples and disagreements:
Limitations / UNKNOWN / unsupported claims:
Observed function vs actual human benefit:
Time spent (optional), reusable learning, acknowledgment preference (optional):
Authority effect: NONE
```

No secrets, personal data, private messages, or material you lack permission to submit. Repository license: [Apache 2.0](../../LICENSE); do not assume third-party data/code is covered by it. Review [Code of Conduct](../../CODE_OF_CONDUCT.md). Report sensitive security findings through an appropriate private channel; do not post exploit details or private data. A contributor may stop at any point. No promise of payment, employment, publication, authorship or credential; discuss attribution with consent.

## Maintainer eligibility and feed

`reviewed-opportunities.json` is an initially empty projection of human-reviewed issue pins. It is not a new authority registry or a claim that any issue is approved. Only after operator review of the full public-safe work package and explicit eligibility decision, retain the existing candidate labels, compute the issue's digest (`node tools/research_opportunity_observe.js --pin NUMBER`), obtain an exact review-comment URL binding that digest, and submit a manifest change through normal review. Record the declared reviewer GitHub login as `reviewed_by`, the reviewed digest as `sha256`, and the exact review comment URL as `review_ref`; missing fields invalidate the manifest. The v3 pin includes number, immutable issue ID, repository URL, title, body, state, locked flag, sorted labels and the provider's updated_at revision. Pin only after the source timestamp has settled for two seconds against the GitHub HTTP Date header. Closing/reopening or editing/restoring changes the revision and invalidates the pin even when content matches. Comments and other updates may conservatively invalidate pins. Re-review the full scope and digest after changes; record the review in a separate issue or PR so it does not change the target issue. The guarantee depends on GitHub revision/time semantics; no proof of every provider transition is claimed. The observer validates pin shape and open/unlocked candidate state; a declared reviewer login and review URL are not identity authentication, proof of review, or release authority. Human review of the trusted manifest remains required. The trusted reviewed default-branch manifest is its input. Remove a pin when withdrawn. No auto-labeling or auto-qualification.

Local synthetic self-test: `node tools/research_opportunity_observe.js --self-test` (no network). Separate regression suite: `node --test tools/tests/test_research_opportunity_observe.js`. Read-only snapshot: `node tools/research_opportunity_observe.js --render` (fetches exact reviewed issues; writes local output files only). The proposed issue-event/manual workflow generates an SVG, index and receipt as run artifacts, not a direct write to the default branch. GitHub README cannot embed the continuously refreshed private/run artifact as a stable live image; the README graphic is a navigation entry, live search and latest artifact links are the actual data paths. Inspect the most recent relevant snapshot job and receipt timestamp, source SHA and issue state; unrelated event runs may deliberately skip the snapshot job and have no artifact. Never reuse a stale successful snapshot as current. The observer is default-off even after merge. Only an explicit operator decision setting repository variable RESEARCH_OPPORTUNITY_FEED_ENABLED to true enables its job. A disabled, failed, cancelled, missing or expired run does not establish current eligibility. When enabled, a read-only routing job filters issue and issue-comment events against reviewed issue numbers before the snapshot job joins its concurrency group. PR comments are skipped; unpinned issue events cannot enter the snapshot group or replace its artifacts. New arrivals do not cancel active snapshot jobs; GitHub may coalesce pending relevant jobs, each of which reads the whole manifest at its pinned checkout. Manual and manifest push refreshes remain available. The routing job itself can still consume Actions minutes for unpinned issue events, and event delivery or source availability can fail. Deletion/transfer payload semantics and live concurrency have not been reproduced. The snapshot is not a live authorization check.

## Blind studies

Ask the operator for only the designated first packet. Do not inspect earlier reviews, implementation, receipts or expected outcomes until an accepted freeze and controlled release. The contributor entry does not disclose study-specific conclusions or release evidence.

## Measure useful contribution

Report reproduced findings, independent counterexamples, accepted corrections, contributor effort and learning (optional), operator review time, verified outcomes and unresolved disagreements. Count distinct contributors only with appropriate evidence and consent; no visitor tracking or popularity metric as proof of benefit. Reproduction is not validation, validation is not authorization, and successful execution is not verified human benefit.

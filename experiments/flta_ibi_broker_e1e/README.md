# FLTA-COOP-E1e / IBI brokerage adapter

Authority effect NONE. Synthetic research only. Not a live adapter or a replacement brokerage. Links #1519, #588, #711, #713, #1002 and FLTA PR #24.

## Repository reconciliation blocker
Observed Operations main d540f0c8b2776e56c72c1eff3d2b0bb61d08664d: Resource Miner README and __init__ version 0.1.8; demand.py blob 30a0298ca4843b91cf8fbe95c8afa6e90bcbbf4f lacks DMD contract; broker.py, demand_adapters.py and demand-profile schema return 404 at this pin. Earlier PRs #712 and #714 are marked merged, and their historical implementation is retrievable at #714 head 2e76381095c79ea693d656dbc26cdfb6c84bb946 (broker.py e1fec6b8b5a0c0010f17b9805e5465a31ccf94dc; demand.py 69d0d3fb512ccab61867b9d2eb8988465d081735). Cause of divergence UNKNOWN. Do not restore historical files wholesale or silently downgrade current code. Investigate ancestry and reconcile with steward, exact current model/schema/test compatibility and independent review before live admission.

## Experiment
Reuse actual historical classes/functions via explicit isolated checkout and PYTHONPATH, no copied implementation or stubs. Adapter accepts only fixed fictional subject IDs and three bounded need codes derived from FLTA E1 G01–G03 (75a7bc07d53bf80dc2610f302f249019daedaa16). Synthetic opted-in confirmed need -> BOP/DMD/DMR/BRQ; otherwise preserve conditional nonbrokerable record; eligibility, constraints and prohibition never become resource demand. Build actual ResourceCandidate, CRS, BSA, BAU, BOT using fictional resource assumptions; no authorized actions, actual eligibility, consent or benefit. Public observations are not confirmation. Never take real artist/client information. No money, external activity, account, onboarding enrollment, installation or worker conversion. No new dependencies. Use existing broker outcome receipt semantics (execution not attempted). Source references identify research context, not proof of fictional claims. Fixture status is not authentication.

Onboarding measurement: actual human minutes (research/corrections, review, setup, support, exit), costs and outcomes remain UNKNOWN; machine test duration is not labor. Next: reconcile main and independent review, then compare manual versus DRIP-assisted matched synthetic tasks; actual artist onboarding only after existing privacy/security/consent gates and voluntary authorization. No changes to FLTA PR24 or MVP. 

## Reconciliation candidate (2026-12-05)
Compare API reports #714 historical head vs main as diverged (2881 ahead, 162 behind; merge base 4551cf06093c6fc6286dfaad33420335bdf4974a). Reported merge SHA 5ba5d4f21c8a4c7502d12b1f9730a5399004e244 also diverges. Cause and whether exclusion was intentional remain unknown. Current main unchanged; do not merge without independent review and applicable admission. Restore narrow brokerage files, five demand adapters, schema and their original tests on the existing research branch; append only the historical semantic section of demand.py to current analytics, preserve exact current models.py. No CPK/service-surface restoration, version bump or historical branch merge. Other missing contracts may remain. This supersedes the historical-only import procedure above for the candidate replay. Historical broker is not a complete authorization system; no live ingestion, execution or generic broker promotion is authorized. Historical known semantics are reused, not independently security-certified.

Matched onboarding comparison: comparison.py runs 12 fixed fictional cases against a deterministic checklist baseline and broker-assisted structured-answer projection representing the proposed DRIP intake. Explicit expected decisions in same source, not independent review. Alternating order; machine timings are not comparable human labor. No live DRIP model or browser, no human participants, no actual interview, setup, support, correction, export or cost observation. Actual workload, benefit, costs UNKNOWN. Human paired study remains necessary. No changes to FLTA PR24.

### Optional Mac Docker review (#989)

From this experiment directory, run one synthetic restricted-resource case through
the existing broker and a locally cached model. Use the local Docker context with
the Ollama image and model already present. Supply the actual models directory.

```sh
PYTHONPATH=../../humanaios-funding-pipeline/resource-miner python3 local_review.py --models ~/.ollama/models
```

The disposable container gets a read-only model mount and no network interface
beyond loopback. The receipt records prompt and response hashes, comparison and
cleanup. A mismatch or runner error exits nonzero. A match establishes only that
the model copied the recorded decision for this one fixture. Human admission,
artist consent and real-world eligibility require independent evidence.

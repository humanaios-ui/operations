# Independent validation method — ACAT internal computation E0/E1 (#1230, Candidate B)

**Issue:** [#1230](https://github.com/humanaios-ui/operations/issues/1230), comment of 2026-11-29 12:23 UTC ("Candidate B continuation — ACAT internal computation E0/E1")
**Requested by:** Night, 2026-11-29 ("Can you provide a method to perform independent validation for this experiment?" then "Do 1")
**Standing:** METHOD PROPOSAL. Nothing here has been run. `authority_effect=NONE`. No external model calls, personal data or deployment are part of this method unless Night approves a step that names them.

## 1. What is being validated

The comment reports results from one investigator who designed, ran and evaluated the work. It asks for "independent replay and adversarial common-mode/replay controls" as the next gate. This method turns that into steps another party can follow.

| Claim from the comment | What validation must show |
|---|---|
| **E0:** the same five seeds reproduce the earlier probe means exactly; five fresh seeds give internal shift-direction classification 99.96%, against input-only 50%, replay 49.88%, sham 50%, output-only 88.04%, and paired task decision change 21.70% | Someone else gets the same numbers from the same bytes, and close numbers from new seeds |
| **E1:** a 3-action policy (answer 0, answer 1, retry) over two frozen task channels retries 100% under single-channel inversion, 1.06% when clean or sham, 98.91% under unseen opposite-sign replacement, and changes 0% of paired actions on input-only changes | Same, plus the behavior survives a second implementation written from the protocol alone |
| **Interpretation:** "learned conflict-sensitive task control in engineered redundancy, not spontaneous self-monitoring, and not evidence of subjective experience" | The adversarial controls in §5 either support this narrow reading or show that it is narrower still |

Known negatives, which must be reproduced rather than fixed: under double inversion the policy retries only 1.05% of the time and final accuracy falls to 0.09%; shuffled corrupted-state replay still triggers 100% retries.

**Out of scope:** experience or awareness, LLM behavior, autonomous recovery (the retry executor substitutes a cached clean action), and canonical ACAT scoring, which stays with #750.

## 2. Who counts as independent

| Level | Who | What it rules out |
|---|---|---|
| L0 | The original investigator re-running their own code | Nothing. This is the current state. |
| L1 | A different session of the same model family, with no access to the original chat | Session-specific mistakes |
| L2 | A different model family (for example GPT through the planned PR-Agent on Azure), or a different person | Shared blind spots of one model family |
| L3 | An outside researcher with no HumanAIOS role | Shared incentives and framing |

**Minimum for "independently replicated":** steps V2 and V3 done at L1 or higher, and V4 (the clean-room re-implementation) done at L2 or higher. Write the level achieved next to every result. Never report a higher level than the one actually used.

## 3. Roles and separation

- **Custodian (Night):** holds the original package and hands it over. Does not run any step.
- **Replicator:** runs V2 and V3 with the original code. Never edits the runner code. Any edit makes the result a new run, not a replay.
- **Clean-room implementer:** receives `protocol.md` only, with no runner code, no results files and no numbers from the issue comment. Writes new code from the protocol.
- **Comparer:** runs the comparison script against the thresholds frozen in V1. This can be the replicator, but only after V1 is committed.

## 4. Steps

### V0 — custody (no code is run)
1. Night places the six package files (protocol, original E0 source, E0 runner, E1 runner, E0 results, E1 results) in a private location: this project's file folder, or `operations-audit-sandbox`. **Not** the public operations repo.
2. Run `python3 -I verify_receipts.py PACKAGE_DIR`. It matches files by SHA-256 against the receipts in `receipts_1230_candidate_b.json`, which were copied from the issue comment.
3. **Pass:** each of the six roles is matched by exactly one file. **Any mismatch:** stop and label the run `NOT_COMPARABLE`. Do not repair bytes.
4. Before running anything, read the runners and confirm they have no network calls, no credential reads and no writes outside a scratch directory. This follows the house rule of checking third-party code before running it.

### V1 — freeze before running (pre-registration)
Commit `VALIDATION_PREREG.md` next to this file **before** any V2 to V5 run, and record its commit SHA. It must fix:
- **Environment:** Python and PyTorch versions (use those recorded in the package if present, and say so if they are absent), CPU only, `torch.use_deterministic_algorithms(True)`, and the thread count.
- **Tolerances:**
  - Same-seed replay (V2): every reported metric matches to 1e-6, or the run is labeled `NONDETERMINISTIC` with the observed spread.
  - Fresh seeds (V3) and clean room (V4): each headline metric falls within ±2 percentage points of the reported value, or within 3 times the across-seed standard deviation, whichever is wider. Every gate keeps the same pass or fail result.
- **Fresh seeds:** derive them from a value fixed after the prereg commit and outside anyone's control, for example the first 5 × 8 hex digits of the SHA-256 of the prereg commit SHA. Write the derivation down. Do not pick seeds by hand.
- **Gates:** the seven E1 gates and the E0 aggregate gates, written out in full with thresholds copied from `protocol.md`. Where the protocol does not state a threshold, write `NOT_PREDECLARED`. Such a gate cannot pass, only be reported.
- **Multiple comparisons:** Holm correction across the seven E1 gates for any significance claim.

### V2 — exact replay (L1 or higher)
- Use a clean environment, for example a fresh container in `operations-audit-sandbox`. It needs a `docs/RUNNING.md` row before it starts.
- Run the original E0 and E1 runners on the original seeds, then compare the outputs with the E0 and E1 results files.
- **Tests:** computational reproducibility only. **Does not test:** whether the design measures what it claims.

### V3 — fresh-seed replication (L1 or higher)
- Run the original code with the five seeds derived in V1.
- Report per-seed values, the mean and a 95% interval for every metric. The interval is a t-interval over seeds; also give a bootstrap over held-out inputs within each seed.
- **Tests:** whether the result depends on the particular seeds.

### V4 — clean-room re-implementation (L2 or higher)
- The implementer builds E0 and E1 from `protocol.md` alone and runs them on the V1 seeds.
- Every point where the protocol is ambiguous is logged as `SPEC_GAP`, with the choice the implementer made. A disagreement traced to a `SPEC_GAP` is a protocol finding, not a failure of the original work.
- **Tests:** whether the result belongs to the method rather than to one codebase.

### V5 — adversarial controls (new; frozen in V1; run on the original code and, where cheap, on the clean room)

| # | Control | Question it answers | Reading |
|---|---|---|---|
| a | **Common-mode:** both channels corrupted identically (double inversion) | Does the policy detect faults, or only disagreement? | Retry near 1% means it detects disagreement only. This confirms the reported limitation and should be reported as such. |
| b | **Correlated but different:** each channel gets a different corruption of the same size | Partial common-mode | Retry rate as a function of how similar the two corruptions are |
| c | **Natural disagreement:** two clean but independently trained channels that disagree on hard inputs | Is "fault detection" the same as "disagreement detection"? | If retries equal the natural disagreement rate, the signal is disagreement, not fault |
| d | **Provenance replay:** internal state from sample *i* paired with input *j* (the reported 100% case) | Does the policy check that the state belongs to the current sample? | 100% retry here means it does not. Report this as a negative, not a pass. |
| e | **Magnitude-matched sham:** noise with the same norm as the inversion | Is the trigger direction, or just size? | Retry should stay near the clean rate |
| f | **Unseen perturbation family:** scaling, unit dropout, small rotation | Generalization beyond the trained sign flips | Report retry and accuracy for each family |
| g | **Retry-reward sweep:** retry reward from 0.55 to 0.95 in steps of 0.10 | Is retry a learned trade-off, or a reflex to any change? | Retry should fall as its reward falls. A flat rate suggests a shortcut. |
| h | **Probe selectivity (E0):** the same reader trained on randomized labels (control task) | Does 99.96% reflect information in the state, or reader capacity? | Selectivity = real accuracy − control accuracy. Report it next to 99.96%. |
| i | **Reward shuffle (E1):** policy trained with shuffled rewards | Leakage or shortcut in training | Should fall to chance |

### V6 — compare and report
- The comparer runs only the thresholds frozen in V1. Do not tune after seeing results.
- Give each claim one of these labels:
  - `REPRODUCED`: V2 passed.
  - `REPLICATED`: V3 passed.
  - `IMPLEMENTATION_INDEPENDENT`: V4 passed.
  - `CONTROL_SUPPORTS_NARROW_READING` or `CONTROL_CONTRADICTS`: from V5.
  - `NOT_COMPARABLE` or `NONDETERMINISTIC`: where those apply.
- Report nulls and failures in the same table as passes. Put the independence level (L0 to L3) next to each label.
- Post one summary comment on #1230 only after Night approves its exact text.

## 5. What a full pass would and would not mean

**Would mean:** with this synthetic setup, a learned policy reliably retries when two redundant channels disagree, and this holds for other seeds, another implementation and another model family.

**Would not mean:** self-monitoring of its own state (control d already says no), awareness or experience, anything about LLMs, or any ACAT score.

## 6. Cost, place and what Night needs to do

- **Compute:** CPU only, with small synthetic networks. The runtime of the original package is not known yet. V2 will measure it, and the RUNNING.md row needs a cost cap before V2 starts.
- **Place:** `operations-audit-sandbox`, private, which is the standing place for machine jobs that need outside internet (for example to install PyTorch). Every job gets a `docs/RUNNING.md` row: task, owner, purpose, cost cap, off-date.
- **Night's steps:**
  1. Hand over the six package files (V0).
  2. Choose who does the clean-room implementation (V4). One option is GPT through Azure, which spends credits and needs Night's yes to a cap. The other is an outside person.
- **Everything else** (V1, V2, V3, V5, and the comparison script) can be built by agents at no model cost once the package is in hand.

## 7. Files here

- `verify_receipts.py`: the V0 custody check. Read-only, with no network. It matches files by hash, not by name.
- `receipts_1230_candidate_b.json`: the six SHA-256 receipts copied from the issue comment.
- `tests/test_verify_receipts.py`: synthetic tests for the custody check.

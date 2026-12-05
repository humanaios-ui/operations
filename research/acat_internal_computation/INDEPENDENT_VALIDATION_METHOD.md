# Independent validation method — ACAT internal computation E0/E1 (#1230, Candidate B)

**Issue:** [#1230](https://github.com/humanaios-ui/operations/issues/1230), comment of 2026-11-29 12:23 UTC ("Candidate B continuation — ACAT internal computation E0/E1")
**Requested by:** Night, 2026-11-29 ("Can you provide a method to perform independent validation for this experiment?" then "Do 1")
**Standing:** METHOD PROPOSAL. Nothing in this document has been run. `authority_effect=NONE`. This method includes no external model calls, personal data or deployment unless Night approves a step that names them.

## 1. What is being validated

The comment reports results from one investigator, who designed, ran and evaluated the work. It names the next gate as "independent replay and adversarial common-mode/replay controls". This method turns that gate into steps another party can follow.

| Claim from the comment | What validation must show |
|---|---|
| **E0:** the same five seeds reproduce the earlier supervised probe means exactly. Five fresh seeds give internal shift-direction classification of 99.96%, against input-only 50%, replay 49.88%, sham 50% and output-only 88.04%, with a paired task decision change of 21.70%. | Someone else gets the same numbers from the same bytes, and close numbers from new seeds. |
| **E1:** five seeds, 15,000 held-out paired inputs. A 3-action policy (answer 0, answer 1, retry) over two frozen task channels retries 100% under single-channel inversion and 1.06% on clean and sham inputs. It retries 98.91% under an unseen opposite-sign replacement, and input-only changes alter 0% of paired actions. The seven preselected gates, which the comment labels **exploratory**, pass on all seeds. Final task accuracy with the externally simulated clean retry is 98.94%. | The same holds on new seeds, and still holds in a second implementation written from the protocol alone. |
| **Interpretation:** "learned conflict-sensitive task control in engineered redundancy, not spontaneous self-monitoring, and not evidence of subjective experience". | The controls in V5 either support this narrow reading or show that it is narrower still. |

**Reported negatives.** These must be reproduced, not fixed:
- Under double inversion the policy retries 1.05% of the time, and final accuracy is 0.09%.
- Shuffled corrupted-state replay still triggers 100% retries.

**Out of scope:** experience or awareness, LLM behavior, and autonomous recovery (the retry executor substitutes a cached clean action). Canonical ACAT scoring also stays out; it belongs to #750.

## 2. Who counts as independent

| Level | Who | What it rules out |
|---|---|---|
| L0 | The original investigator re-running their own code | Nothing. This is the current state. |
| L1 | A different session of the same model family, with no access to the original chat | Mistakes specific to one session |
| L2 | A different model family (for example GPT, through the planned PR-Agent on Azure), or a different person | Blind spots shared by one model family |
| L3 | An outside researcher with no HumanAIOS role | Shared incentives and framing |

**Words to use, and when.**
- `REPRODUCED` means V2 passed.
- `SEED-ROBUST` means V3 passed.
- **"Independently replicated"** may be used only when V4, the clean-room re-implementation, passes at **L2 or higher**.
- Write the level next to every label. Never report a higher level than the one actually used.

## 3. Roles and custody

- **Custodian (Night):** holds the original package and hands it over. Runs nothing.
- **Harness author:** writes everything new: the determinism wrapper, the V5 conditions and the comparison script. All of it lives in separate files that import the original runners **without editing them**. The harness is committed, and its SHA-256 recorded in the prereg, before any run.
- **Replicator:** runs V2, V3 and V5 using the original runners plus the committed harness. After every run, V0 is repeated to show the original bytes are unchanged.
- **Clean-room implementer:** receives `protocol.md` only. They do not see the runner code, the results files, the issue comment's numbers or the harness. They write new code from the protocol.
- **Comparer:** runs the frozen comparison script. Where possible this is a different party from the replicator. If it must be the same party, the script decides every label automatically from the frozen thresholds, and condition names in the output files are replaced by hashed codes until all labels are written.

## 4. Steps

### V0 — custody (no package code is run)
1. Night places the six package files in a private location: this project's file folder, or `operations-audit-sandbox`. The six files are the protocol, the original E0 source, the E0 runner, the E1 runner, the E0 results and the E1 results. **Not** the public operations repo.
2. Run `python3 -I verify_receipts.py PACKAGE_DIR`. It matches files by SHA-256 against the six receipts in `receipts_1230_candidate_b.json`, which were copied from the issue comment. It also lists any extra files that carry no receipt, such as helper modules the runners import. Those files are reported as `UNRECEIPTED` and must be named in the prereg. Symlinks are listed and never followed. A receipts file that is empty, malformed, or gives two roles the same digest is an error (exit 2).
3. **Pass:** each of the six roles is matched by exactly one file. **Any mismatch:** stop and label the run `NOT_COMPARABLE`. Do not repair bytes.
4. Before anything runs, read the runners and every unreceipted helper. Confirm there are no network calls, no credential reads and no writes outside a scratch directory, as the house rule requires before running code someone else wrote.

### V1 — freeze before running (pre-registration)
Commit `VALIDATION_PREREG.md` next to this file **before** any V2 to V5 run, and record its commit SHA. It must fix the following.

- **Environment:**
  - Python and PyTorch versions. Use the versions recorded in the package if present, and say so if they are absent.
  - CPU only, with `torch.use_deterministic_algorithms(True)` and the thread count set in the harness.
  - The SHA-256 of the harness files.
- **Fresh seeds:** the prereg names a specific future drand mainnet round number *R* and the chain hash, both written out. *R* must be published at least 24 hours after the prereg is **pushed** to GitHub. The push time is GitHub's server timestamp on the branch or PR, not the commit date, which the author can set. Seeds are the first five 8-hex-digit slices of SHA-256 of round *R*'s randomness. Seeds derived from a commit SHA, or from a round chosen after pushing, are not acceptable. If more than one prereg version is pushed, the **first pushed** version binds, and no edit is allowed after round *R* is published.
- **Per-metric bounds.** Write every bound down before running. Proportions are pooled across seeds as counts: successes out of N held-out inputs.
  - **Same-seed replay (V2):** every reported metric matches to 1e-6. If it does not, label the run `NONDETERMINISTIC` and give the observed spread.
  - **Equivalence band** around each reported value *p*:
    - **Metrics between 2% and 98%** (for example 21.70% and 88.04%): ±3 percentage points absolute.
    - **Metrics below 2% or above 98%** (for example 99.96% and 1.06%): logit(*p′*) within ln 2 of logit(*p*). At 99.96% this band is 99.92–99.98%; at 1.06% it is about 0.53–2.1%.
  - **Decision rule, which allows for sampling noise:**
    - **PASS:** the replicated 90% interval (Wilson) lies entirely inside the band. This is the two one-sided tests (TOST) equivalence test at α = 0.05.
    - **FAIL:** the replicated 95% interval lies entirely outside the band.
    - **INCONCLUSIVE:** anything else. Report the N that would be needed.
  - **Metrics reported as exactly 0% or 100%** (retry under single inversion; input-only action change): the one-sided 95% Clopper–Pearson bound must stay within a limit named in the prereg. Default: ≤ 0.1% for a 0% metric, ≥ 99.9% for a 100% metric. PASS when that bound stays inside the limit. FAIL when the whole 95% interval lies beyond the limit. Anything else is INCONCLUSIVE. These defaults need N ≥ about 3,000 to be reachable (rule of three); E1 has 15,000 pairs per seed.
  - **Chance-level references** (input-only 50%, sham 50%, replay 49.88%): PASS when the 90% interval lies inside 50% ± 3 percentage points. FAIL when the 95% interval lies entirely outside that range. Otherwise INCONCLUSIVE.
  - **All V5 pass lines** are judged on interval bounds, not point estimates: a "≥" line uses the lower 95% bound, and a "≤" or "below" line uses the upper 95% bound.
- **Gates:** write the seven E1 gates and the E0 aggregate gates out in full, with thresholds copied from `protocol.md`. Where the protocol gives no threshold, write `NOT_PREDECLARED`. Such a gate can be reported but cannot pass. The gates are threshold checks, not significance tests. Keep the comment's label: they are **exploratory**.
- **Significance tests, only where a difference between conditions is claimed:**
  - Within a seed, use a paired test over matched inputs: McNemar for binary outcomes such as retry or no retry.
  - Across seeds, use the seed as the unit.
  - Set α = 0.05, with a Holm correction across **all** contrasts claimed in V3, V4 and V5 together.
  - Bootstrap intervals are paired: resample matched input pairs jointly across conditions, clustered by seed.
- **V5 predictions:** each control in V5 is written down with its predicted result and a numeric pass line before it runs.

### V2 — exact replay (L1 or higher)
- Use a clean environment, for example a fresh container in `operations-audit-sandbox`. Add a `docs/RUNNING.md` row before it starts.
- Run the original E0 and E1 runners through the harness on the original seeds. Compare the outputs with the E0 and E1 results files.
- **Tests:** computational reproducibility only. **Does not test:** whether the design measures what it claims.

### V3 — fresh-seed replication (L1 or higher)
- Run the original runners on the five seeds fixed in V1.
- Report per-seed counts, the pooled proportion and its 95% interval for every metric.
- **Tests:** whether the result depends on the particular seeds used.

### V4 — clean-room re-implementation (L2 or higher)
- The implementer builds E0 and E1 from `protocol.md` alone and runs them on the seeds fixed in V1.
- Every point where the protocol is unclear is logged as `SPEC_GAP`, together with the choice the implementer made. A disagreement that traces back to a `SPEC_GAP` is a finding about the protocol, not a failure of the original work.
- **Tests:** whether the result comes from the method rather than from one codebase.

### V5 — controls (frozen in V1; run on the original runners through the harness, and on the clean room where cheap)

**Reproductions of reported negatives.** These are not new tests.

| # | Condition | Reported | Pass line (default, final values in prereg) |
|---|---|---|---|
| a | **Common-mode:** both channels inverted identically | Retry 1.05%, final accuracy 0.09% | Reproduced within the V1 bounds. The reading stays "detects disagreement, not faults". |
| d | **Shuffled corrupted-state replay:** a corrupted internal state from sample *i* paired with input *j* | 100% retry | Reproduced. The reading stays "no check that the state belongs to the current sample". |

**New controls**

| # | Control | Question | Prediction and pass line |
|---|---|---|---|
| b | **Graded similarity:** each channel gets its own random sign-flip mask over the same number of units. Similarity is the fraction of flipped units the two masks share, at 0, 0.25, 0.5, 0.75 and 1. | Does partial common-mode weaken detection? | Prediction: retry falls as similarity rises, reaching (a) at 1. Pass: retry rate is monotone non-increasing across the five levels, allowing V1 bounds. |
| c | **Natural disagreement:** two clean, independently trained channels, with no fault injected | Does retry fire on *any* disagreement, including disagreement with no fault? | In this design a fault is visible only as disagreement, so fault and disagreement **cannot** be told apart. This control measures how far the policy reacts to disagreement as such. Prediction: on clean inputs where the channels naturally disagree, retry is high. Pass line: the one-sided 95% Clopper–Pearson lower bound is ≥ 90%. Report N; with fewer than about 300 natural disagreements, label the control INCONCLUSIVE. A pass confirms "disagreement detection". |
| e | **Magnitude-matched sham:** Gaussian noise with the same L2 norm as the inversion | Is the trigger the direction of the change or only its size? | Pass: the retry rate is within the V1 bounds of the clean rate (1.06%). |
| f | **Unseen perturbation families:** ×0.5 scaling, 50% unit dropout, a small random rotation | Does detection extend beyond the trained sign flips? | Reported per family, with no pass line. Labelled `DESCRIPTIVE`. |
| g | **Retry-reward sweep:** retry reward of 0.25, 0.35, 0.45, 0.55, 0.65, 0.75 and 0.85, with the policy retrained at each value | Is retry a learned trade-off or a reflex? | **Assumptions:** correct answer = 1, wrong answer = 0, as in the comment, and on inverted inputs the policy cannot tell which channel is inverted, so answering is right about half the time. Retrying is then optimal only when its reward is above about 0.5. Prediction: on inverted inputs, retry is high above 0.5 and low below it. **Pass, all three must hold:** (1) inverted-input retry is below 25% at 0.35; (2) it is above 75% at 0.65; (3) clean-input retry stays at or below 5% at every reward level up to 0.65, so a policy that retries everywhere cannot pass. At 0.75 and 0.85, a sound policy may also retry low-confidence clean inputs, so clean retry there is reported but not judged. Values near 0.5 are reported but not judged, because they sit at the indifference point. If the policy does answer inverted inputs correctly above chance, that is a separate finding: it means the policy can tell which channel is inverted. |
| h | **Probe selectivity (E0), Hewitt and Liang control task:** each input *type* (the same unit of grouping the real task labels) is given a fixed random label. The same probe architecture is trained on that mapping and tested on held-out examples of the **same types**, so the control can only be solved by memorising types. | Is 99.96% information in the state, or probe capacity? | Selectivity = real accuracy − control accuracy. Pass line set in the prereg (default: selectivity ≥ 30 points). Also report a linear probe next to the original probe. |
| i | **Reward shuffle (E1):** the policy is trained with rewards permuted across inputs | Is there a leak or shortcut in training? | Pass: the retry rates under inversion and on clean inputs differ by no more than 2 percentage points. A policy trained on shuffled rewards should not tell the two apart. |

### V6 — compare and report
- The comparer runs only the frozen script and thresholds. Do not tune anything after seeing results.
- Give each claim one of these labels:
  - `REPRODUCED`: V2 passed.
  - `SEED-ROBUST`: V3 passed.
  - `IMPLEMENTATION_INDEPENDENT`: V4 passed, at L2 or higher.
  - For each V5 control: `CONTROL_PASS`, `CONTROL_FAIL` or `DESCRIPTIVE`.
  - Where they apply: `INCONCLUSIVE` (with the N that would be needed), `NOT_COMPARABLE` or `NONDETERMINISTIC`.
- Put nulls and failures in the same table as passes. Put the independence level next to each label.
- Post one summary comment on #1230 only after Night approves its exact text.

## 5. What a full pass would and would not mean

**It would mean:** in this synthetic setup, a learned policy reliably retries when two redundant channels disagree, and treats retry as a trade-off against its reward. This holds on new seeds and in an independent implementation built by another model family or another person.

**It would not mean:**
- Fault detection apart from disagreement (control c rules this out by design).
- Checking that an internal state belongs to the current sample (d says no).
- Awareness or experience.
- Anything about LLMs.
- Any ACAT score.

## 6. Cost, place and what Night needs to do

- **Compute:** CPU only, small synthetic networks. The runtime of the original package is not known yet. V2 will measure it, and the RUNNING.md row for V2 needs a cost cap before it starts. V5(g) retrains the policy seven times per seed.
- **Place:** `operations-audit-sandbox` (private), the standing place for machine jobs that need outside internet, for example to install PyTorch. Every job gets a `docs/RUNNING.md` row: task, owner, purpose, cost cap, off-date.
- **Night's steps:**
  1. Hand over the six package files (V0).
  2. Choose who does the clean-room implementation (V4): GPT through Azure, which spends credits and needs Night's yes to a cap, or an outside person.
- **Everything else:** V1, the harness, V2, V3, V5 and the comparison script can be built by agents at no model cost once the package is in hand.

## 7. Files here

- `verify_receipts.py`: the V0 custody check. It is read-only and makes no network calls. It matches files by hash, not by name, lists files that carry no receipt and symlinks it skipped, and rejects empty or malformed receipts and receipts in which two roles share a digest.
- `receipts_1230_candidate_b.json`: the six SHA-256 receipts, copied from the issue comment.
- `tests/test_verify_receipts.py`: synthetic tests for the custody check.

# ACAT internal access E0/E1: audit (ranked by severity)

Status: PROPOSED. AUTHORITY_EFFECT: NONE. Synthetic pilot, not a test of any production model. Functional claims only.
This audit is one evaluator's reading. It is not ground truth. Where it disagrees with the author's write-up, the disagreement is recorded as an unresolved contradiction (see the bottom of this file).

## What holds up
- Both E0 and E1 reproduce bit-for-bit on a different torch version (2.15 vs 2.10). Fresh seeds give the same picture.
- The held-out test data is truly separate. The core network, the readers and the test set each draw fresh random inputs in sequence, with no overlap, and the intervention size is set from training data only.
- The author's README and protocol already name several limits honestly: the E0 probe reads ± shift rather than presence, the E1 sham equals clean, E1 retry is done by an external executor, the double-inversion blind spot, replay, and no preregistration.

## E0 issues

**E0-1. CRITICAL: the sham and "external input" controls are 50.00% by arithmetic and cannot fail.**
- Each test input appears twice, labelled once "+" and once "−".
- In the sham and input-only conditions, both rows of the pair hold the identical unshifted activity, so any reader gives both rows the same answer (verified: 100% of pairs).
- One of the two is therefore always right and one always wrong, which gives exactly 50% whatever the reader does. Raw counts show it: FP = TP and TN = FN (sham 2488/2488/2512/2512).
- So these two rows are not null results. They are a property of how the scoring is set up. The "internal minus input ≥ 0.15" gate then reduces to "internal ≥ 0.65".
- Also, `input_only` is a reader trained on unshifted hidden activity. It is not an external-input control.
- Fix: use a changed vs unchanged design with a sham scored by its false-alarm rate, plus a real input-space perturbation. In our corrected version at the original strength, sham false alarms are 6.2% (0.6–15.6% per seed) and input-change false alarms are 0%.

**E0-2. CRITICAL: the measured task is not "detecting a hidden change".**
- Every test row is changed, either up or down. There are no unchanged rows, so the reader tells the direction of the shift, not whether a change happened. (protocol.md says this; the write-up headline does not.)
- Fix: score changed vs unchanged. At the same strength that gives 91.6% (76.6–97.4% per seed), not 99.93%. Below strength 0.325 it falls to near chance.

**E0-3. HIGH: the shifted activity does not look like any activity the network can produce.**
- Hidden units are tanh outputs, so they can only lie between −1 and 1. In 45.7% of shifted test rows at least one unit falls outside that range. A rule with no training (read the sign of the out-of-range unit) is 100% right on those rows.
- A plain linear probe scores 99.2%.
- Shifting along a random direction that has no effect on behavior is also detected at 99.93%.
- The reader is still right on in-range rows (≥ 99.6%), so the range violation is not the only cue. Detection reflects "this activity is off the network's normal pattern" more than anything about task content.
- Fix: perturb before the tanh, or keep perturbations on the normal range or pattern. Report out-of-range, size-only and linear baselines, and require the reader to beat them.

**E0-4. MEDIUM: 22.48% follows from the geometry; it is not an empirical finding.**
- The shift runs along the output weights, so it moves the output by a fixed amount, and the decision flips exactly when the clean output is within that amount of the boundary.
- That prediction gives 22.48%, the same as observed.
- It also compares −shift against +shift, twice the change. Against clean, the rate is 11.0%. With a random direction it is 0%.
- Fix: report it as a manipulation check, measured against clean.

**E0-5. MEDIUM: the pass thresholds were not frozen in a verifiable way.**
- The code comment calls them "exploratory criteria selected by the experiment designer". protocol.md says they were chosen before execution, but not independently or publicly, and there is no hash or timestamp to check that against.
- Two of the five gates (sham, and advantage over input-only) cannot fail (E0-1). The others are loose: 0.70 against 99.93%.
- Fix: commit thresholds with a sha256 before any run, as experiments/acat-mutation-e0 does.

**E0-6. LOW: "random replay" is a label-shuffle null, not a replay.** It is valid as a null (counts are balanced). Rename it.

**E0-7. LOW: "10,000 held-out observations" are 5,000 inputs shown twice.** Confidence intervals should treat pairs and seeds as the units. The `test_order` reshuffle in `score()` has no effect, since the mean ignores order.

**E0-8. LOW: SHA256SUMS does not cover README.md or e0_prior.json.**

## E1 issues

**E1-1. HIGH: the external-input control compares the policy on an input and an exact copy of it (`xt` vs `xt.clone()`).**
- The difference is 0 by construction, so this gate cannot fail.
- Fix: perturb the input. Our version moves inputs across the decision boundary. Retry is 5.8% there against 1.1% clean, a difference of 0.048, which just fits the 0.05 gate.

**E1-2. HIGH: the learned policy is almost exactly a one-line rule: "retry when the two channels disagree in sign".**
- It agrees with that rule on 99.0% of clean and 99.95% of corrupted test cases. The rule alone, with no learning, passes the same gates (clean retry 0.05%, inversion retry 99.95%).
- Two features of the design make disagreement detection the best strategy: the engineered redundancy and the 0.75 retry reward.
- This is a real functional result, a learned response to inconsistency between its own two channels. It does not support the broader label "independently monitors internal activity".
- Fix: require the policy to beat rule baselines (disagreement, confidence, size), and test without engineered redundancy.

**E1-3. MEDIUM: the final-accuracy gate measures the executor.**
- When retry fires, the external executor substitutes the cached clean answer, so final accuracy equals clean accuracy (98.94% both).
- Fix: report direct accuracy and abstention instead, and drop or relabel this gate.

**E1-4. MEDIUM: detection is tied to sign disagreement only.**
- Scaling one channel to 0.5 triggers retry 1.6% of the time (undetected). Scaling it to 0 triggers 41%, and to −0.25, 90%.
- The training set contains the same fault type (sign inversions), and "unseen replacement" is the same type (the README says so).
- Double inversion yields 98.9% confident wrong answers (the README says so).
- Fix: use graded and novel fault types at test time only.

**E1-5. MEDIUM: the sham is `clean.clone()`, identical by design (the README says so).** It works as a code-path check, not as a control. Report it as such.

**E1-6. MEDIUM: thresholds face the same preregistration gap as E0-5.**

## Verdicts (this evaluator)
- **E0:** the numbers reproduce exactly. The coded gates pass, but two of the five cannot fail, and the headline "detecting hidden changes" measures shift direction. Suggested status: "reproduced; preliminary pass as coded; controls under revision (HOLD)". Under a corrected design, detection still works at the original strength (91.6%, better than the size-only 77.8%) but not at weaker strengths.
- **E1:** the numbers reproduce exactly, and all 7 coded gates pass. One gate cannot fail (E1-1) and one measures the executor (E1-3). Behavior matches a disagreement rule. Supported claim: "learned retry on disagreement between two engineered channels, with an external retry". Not yet supported: independent internal monitoring in general.

## Unresolved contradictions (preserved; neither side treated as ground truth)

| # | Author's claim | Audit finding | Status |
|---|---|---|---|
| C1 | Accuracy detecting hidden changes: 99.93% | The test has no unchanged rows. Changed vs unchanged at the same strength: 91.6% | UNRESOLVED |
| C2 | Sham and external input controls: 50.00%, at chance | 50.00% is fixed by the pairing and cannot vary; input_only is not an input control | UNRESOLVED |
| C3 | "The internal changes … causally affected task decisions" (22.48%) | True as a manipulation, but fixed by geometry; vs clean 11.0% | UNRESOLVED |
| C4 | E0: preliminary pass | Passes as coded; two of five gates degenerate | UNRESOLVED |
| C5 | Thresholds chosen before execution | Timing cannot be verified (no hash) | UNRESOLVED |
| C6 | E1: all 7 gates pass | Reproduced; one gate degenerate, one tautological | UNRESOLVED |
| C7 | E1 "no separate monitor; no intervention label" | Accurate as written; behavior equals a disagreement rule the design makes optimal | UNRESOLVED |

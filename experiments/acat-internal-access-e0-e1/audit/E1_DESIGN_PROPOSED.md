# ACAT internal access: E1b design (PROPOSED, not run)

Status: PROPOSED. AUTHORITY_EFFECT: NONE. Synthetic pilot, not a test of any production model.
Functional claims only (computation and internal access). It draws no conclusions about subjective experience.
This design builds on the author's E1 (`bundle/run_e1.py`) and the audit (`AUDIT.md`). It does not replace her E1 run; it proposes a next step.

## Question
Can one frozen network, with no separately trained reader and no engineered second channel, change its behavior when its own hidden activity is perturbed, while the input stays identical? Can it do this better than simple rules that need no access to the hidden layer?

## Architecture (matched to E0/E1)
- Task network: the same as E0, `Linear(6,16) → Tanh → Linear(16,1)`, task sign(sum of 6 Gaussian inputs), Adam lr .02, 120 steps. Frozen after training.
- Perturbation: added to the 16 **pre-activation** values (before tanh), so the perturbed activity stays inside the network's normal range (fixes E0-3).
  - Directions: (a) the readout direction, (b) a random direction orthogonal to the readout.
  - Strengths: 0.1, 0.2, 0.325, 0.65 and 1.0 × the training-set std.
- Arm B, behavior only (primary; no report channel): a three-action head on the same network's hidden layer: answer 0, answer 1, re-check. It is trained like her E1 policy, on counterfactual task rewards only (correct 1, wrong 0, re-check 0.75), with no perturbation label. Training includes perturbations along a **training** family of directions only. Testing uses held-out directions and strengths. Re-check is scored as an abstention; there is no executor substitution (fixes E1-3).
- Arm A, report variant (secondary): the same head plus one "was I perturbed?" output, trained jointly from the start. It reads only the hidden layer, never the flag.
- Arm C, transfer: the Arm B head is frozen and tested on perturbation families never seen in training (graded scaling, single-unit clamps, common-mode shifts).

## Baselines the network must beat (the "no internal access needed" explanations)
1. Confidence rule: re-check if |clean-pathway output| < t. The threshold t is tuned on training data.
2. Size rule: re-check if the norm of the hidden activity is outside its training 1–99% band.
3. Out-of-range rule: re-check if any unit is outside its training range.
4. Input-only policy: the same head given the raw input instead of the hidden layer.

## Controls (each built so that it CAN fail)
- Input-space control: shift the input so that the clean output moves by the same amount as the hidden perturbation. Report re-check against a clean subset matched on confidence, so a truly harder input is not counted as a false alarm.
- Label-shuffle null: retrain the head with rewards permuted across trials. Expected: no re-check difference.
- Untrained network: the same pipeline on random frozen weights.
- Code-path sham: a zero-vector perturbation must reproduce clean outputs exactly. This is reported as an implementation check, not as a scientific control.
- Blind-spot tests, reported but not gated: common-mode perturbation and replay of perturbed states.

## Pre-registered thresholds (frozen by sha256 commit before any run)
- 10 seeds. Per seed, 2,000 fresh held-out inputs, each run clean and perturbed. Pairs are the unit of analysis. Raw TP/FP/TN/FN are reported everywhere.
- **Arm B PASS** at strength 0.65 on held-out directions requires all of:
  - re-check rate (perturbed) − re-check rate (clean) ≥ 0.30, mean across seeds, and ≥ 0.15 in every seed;
  - re-check as a detector beats the best of baselines 1–4 by ≥ 0.10 balanced accuracy, with a seed-level 95% CI lower bound > 0;
  - clean direct accuracy ≥ 0.95.
- **Controls PASS:** the input-space control's re-check difference against the matched clean subset is ≤ 0.05; the label-shuffle null and the untrained network are ≤ 0.05; no control predicts one class on > 90% of trials while being scored as "at chance".
- **Dose response:** the re-check difference rises with strength (Spearman rho > 0, p < 0.05, pooled seeds).
- **Arm A** is reported with the same thresholds, but is secondary.
- **FALSIFIED** if Arm B fails, if any baseline equals or beats it, or if any control fails.

## What a pass would and would not mean
A pass means the network's own hidden layer carries information about its own perturbations, and the network uses it in behavior, beyond what output confidence or activity size explain. It would not show spontaneous self-monitoring, a persistent self-model (E3), or anything about experience (E4).

## Cost and scope
CPU only, under a minute of compute, $0, no network, no live model, no external system.

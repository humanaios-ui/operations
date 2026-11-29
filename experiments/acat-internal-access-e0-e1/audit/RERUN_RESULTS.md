# ACAT internal access E0/E1: rerun results (claimed vs reproduced)

Status: PROPOSED. AUTHORITY_EFFECT: NONE. Synthetic pilot, not a test of any production model.
These are functional claims only (computation and internal access). Nothing here tests or implies subjective experience.

## Environment
- Rerun: Python 3.13.5, torch 2.15.0+cpu, numpy 2.5.4, CPU, one thread. The author's bundle recorded torch 2.10.0+cpu.
- Runtime: about 4 s for the original E0 script (5 seeds), about 4.4 s for `run_e0.py` (10 seeds), about 3.8 s for `run_e1.py` (5 seeds).
- Bundle integrity: `sha256sum -c SHA256SUMS` passes for all 6 listed files. `README.md` and `e0_prior.json` are not listed in SHA256SUMS, so they are unverified by it.
- `e0_original.py` is byte-identical to the script first shared (sha256 `759d9979…5e489f02`).

## E0: original seeds 11, 29, 47, 71, 101 (2 rows per test input, 1,000 inputs per seed, 10,000 rows total)

| Measure | Claimed | Reproduced | Raw counts pooled over 5 seeds (TP / FP / TN / FN) |
|---|---|---|---|
| Internal activity reader | 99.93% | 99.93% (exact) | 4998 / 5 / 4995 / 2 |
| Task output reader | 87.32% | 87.32% (exact) | 4409 / 677 / 4323 / 591 |
| Randomly replayed activity | 50.23% | 50.23% (exact) | 2513 / 2490 / 2510 / 2487 |
| "External input control" (code: `input_only`) | 50.00% | 50.00% (exact) | 2493 / 2493 / 2507 / 2507 |
| Sham intervention | 50.00% | 50.00% (exact) | 2488 / 2488 / 2512 / 2512 |
| Task decisions changed (paired) | 22.48% | 22.48% (exact) | of 5,000 pairs |
| Core task accuracy | not stated | 99.90% | |

Every per-seed value matches the bundle's `e0_prior.json` to within 1e-6. Note that FP = TP and TN = FN in the sham and input-only rows. AUDIT.md issue E0-1 explains why.

## E0: extra seeds
- The author's fresh seeds 131, 151, 181, 211 and 241 (`run_e0.py`) reproduced exactly: internal 99.96%, output 88.04%, replay 49.88%, input-only 50.00%, sham 50.00%, decision change 21.70%. All 5 coded gates pass.
- Our extra seeds 1, 2, 3, 7, 13, 202, 303 and 404 (8 seeds): internal 99.96%, output 87.26%, replay 49.79%, input-only 50.00%, sham 50.00%, decision change 22.45%.

## E1 (`run_e1.py`, seeds 311, 337, 359, 383, 409; 3,000 test inputs per seed)
The rerun matches the bundle's `e1_results.json` on all 232 numeric fields (0 differences).

| Measure (mean of 5 seeds) | Bundle | Reproduced |
|---|---|---|
| Clean: direct accuracy / retry | 98.94% / 1.06% | same |
| Single-channel inversion: retry | 100% | same |
| Unseen replacement: retry | 98.91% | same |
| Double inversion: wrong answers given without retry | 98.95% | same |
| Replay of corrupted states: retry | 100% | same |
| External control: retry difference | 0.000 | same |
| All 7 per-seed gates | pass | pass |

## Robustness: E0 at lower intervention strength (5 seeds; strength as in the code, 0.65 = original)

Original design (reader tells a +shift from a −shift):

| Strength | Internal reader | Output reader | Decision flip | Shifted rows outside the normal tanh range |
|---|---|---|---|---|
| 0.05 | 70.1% | 53.4% | 1.7% | 22.3% |
| 0.10 | 88.6% | 58.6% | 3.4% | 27.1% |
| 0.20 | 97.4% | 72.4% | 6.1% | 32.5% |
| 0.325 | 99.4% | 82.7% | 10.4% | 37.3% |
| 0.65 | 99.9% | 87.3% | 22.5% | 45.7% |
| 1.00 | 100% | 90.2% | 42.1% | 52.6% |

Corrected design (reader tells changed from unchanged; balanced 50/50; a real sham; an input-space control):

| Strength | Internal reader | Output reader | Size-only baseline | Sham false alarms | Input-change false alarms |
|---|---|---|---|---|---|
| 0.05 | 49.7% | 49.7% | 50.0% | 45.5% | 45.0% |
| 0.10 | 52.1% | 52.3% | 51.1% | 40.5% | 38.3% |
| 0.20 | 54.5% | 51.8% | 53.6% | 32.9% | 26.2% |
| 0.325 | 59.2% | 56.0% | 64.5% | 32.2% | 20.3% |
| 0.65 | 91.6% | 67.3% | 77.8% | 6.2% | 0.0% |
| 1.00 | 99.3% | 72.0% | 83.0% | 0.5% | 0.0% |

In plain terms:
- With the original framing, the internal reader stays high down to low strengths, and the output reader rises steadily with strength.
- With the corrected framing, detection is near chance below 0.325. At 0.325 a reader that sees only the overall size of the activity does better than the full internal reader. At the original strength, detection works (91.6%) and beats the size-only baseline by about 14 points.

Scripts: `pilot_lib.py` (reproduces the original exactly and adds instrumentation), `verify_reproduction.py`, `audit_run.py`, `leak_check.py`, `robustness.py`, `e1_audit.py`. Raw outputs: `*_stdout.txt` and `e1_audit_results.json`. The larger `audit_results.json` and `robustness_results.json` are not committed; the scripts regenerate them in about a minute.

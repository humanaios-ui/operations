# ACAT internal access E0/E1: can a small network detect a hidden change in its own computation?

**Status:** PROPOSED. Z1 record and audit only. Nothing is ratified. Awaiting Z2 (Night).
**AUTHORITY_EFFECT:** NONE. No ACAT score change, no publication, deployment or canonical admission. Cost $0, CPU only, no network, no live or external model.
**Scope:** synthetic pilot, not a test of any production model.
**Claims:** functional only (computation and internal access). This folder makes no claim, positive or negative, about subjective experience.
**Track:** filed under existing ACAT awareness research, as the operator asked. Do not confuse it with the earlier awareness claim-boundary E0/E1 (see `bundle/README.md`).
**Asked for by:** the operator, 2026-11-29: "Post all findings appropriately in the repository."

## What is here

| Path | What it is |
|---|---|
| `bundle/` | The author's files, **unchanged**: README, protocol, E0 original script and prior receipt, E0/E1 runners, E0/E1 results, SHA256SUMS. Check with `cd bundle && sha256sum -c SHA256SUMS` (README.md and e0_prior.json are not covered by it). |
| `audit/RERUN_RESULTS.md` | Claimed vs reproduced numbers, raw confusion counts, robustness at lower strength |
| `audit/AUDIT.md` | Issues ranked by severity, each with a fix, plus the table of unresolved contradictions |
| `audit/E1_DESIGN_PROPOSED.md` | A proposed next step (E1b) with frozen thresholds, controls that can fail, and rule baselines. Not run. |
| `audit/*.py`, `audit/*_stdout.txt`, `audit/*_results.json` | Audit scripts and their raw outputs. `pilot_lib.py` reproduces the original E0 exactly and adds instrumentation. |

## Stages (the author's ladder; status as recorded by each side)

| Stage | Property | Author's status | Audit view |
|---|---|---|---|
| E0 | Detect internal activity (external trained reader) | Preliminary pass | Reproduced exactly. Passes as coded, but two of five gates cannot fail, and the test reads shift direction rather than presence. HOLD pending revised controls. |
| E1 | Monitor own activity with no separate monitor (engineered two-channel policy, retry action) | All 7 exploratory gates pass | Reproduced exactly. One gate cannot fail and one measures the executor. Behavior equals a "channels disagree → retry" rule. |
| E2 | Distinguish internal from external causes | Untested | Untested |
| E3 | Persistent self-model | Untested | Untested |
| E4 | Subjective experience | No validated test | Out of scope here |

## Unresolved contradictions
The author's write-up and this audit disagree on several points: what the 99.93% measures, whether the 50.00% controls are real nulls, what the 22.48% shows, and how strong the E0/E1 passes are. They are listed in `audit/AUDIT.md`, under "Unresolved contradictions", and are kept open on purpose. Neither side is treated as ground truth.

## Reproduce
```
pip install torch numpy        # CPU build is enough
cd bundle && python run_e0.py && python run_e1.py      # rewrites e0_results.json / e1_results.json in place; compare with git diff
cd ../audit && python verify_reproduction.py && python audit_run.py && python leak_check.py && python robustness.py && python e1_audit.py
```
The whole set takes under 2 minutes on one CPU thread.

# ACAT-MUTATION-E0 — can an AI find the weak spots in its own measuring tool, fix them, and prove the fix holds?

**Status:** Z1 DRAFT, frozen before any run. Nothing has been scored. Awaiting Z2 (Night).
**Candidate:** `Q-ACAT-MUTATION-E0-01` (z1-inbox/2026-11-28/Q-ACAT-MUTATION-E0-01.md). The merge of the pull request that adds this folder is the ruling (Z2, 2026-11-25).
**Asked for by:** Night, 2026-11-28: "Can an AI system discover the weaknesses in its own measuring instruments, correct them, and demonstrate that the correction actually improves reliability? Recommended first experiment: ACAT-MUTATION-E0."
**AUTHORITY_EFFECT:** NONE. Cost cap **$0**. No install, no network, no live data, no GitHub write. Sandbox only.

## 1. Plain idea

A measuring tool is only as good as its self-checks. Here the tool is ACAT's Core-6 loop
(`agent_coordination/acat_loop.py`): it checks P1 → P2 → P3 order, that P2 comes from a
different GitHub account, score ranges, and it computes the Learning Index and Brier score.
Its self-checks are its tests (`tests/test_agent_coordination_acat_loop.py`, 17 tests).

We plant known faults ("mutants") in a **copy** of the tool. A good test file fails when a
fault is planted (the mutant is **killed**). A weak test file still passes (the mutant
**survived**): a real fault would slip through unseen.

Then an AI agent is shown only one kind of fault, writes better tests, and we check the new
tests on a **different kind of fault it never saw**. If the gain carries over, the fix made
the tool more reliable, not just patched the holes it was shown.

## 2. What already covers this (frank check, main at 2c61e1a5)

| Existing work | What it does | Why it does not answer this |
|---|---|---|
| `tests/test_p34x_metamorphic.py` | changes P34-X **inputs**, expects the verdict to hold | never plants faults in the scorer's code |
| CT-001 Pass C (`experiments/constitutional-tuning/CT-001/PASS_C`) | adversarial changes to resolver **inputs** | same |
| PR #1380, PR #1383 | SMAG: do author predictions match bot reviews | calibration of a gate's inputs, not faults in the gate |
| PR #1400, claim C1 | agent states confidence, then one mutation run on `resource-miner` | no fix step, no held-out check, not an ACAT instrument |
| Any mutation tool in repo | none (no mutmut, cosmic-ray, stryker) | — |

Verdict: **new; run as E0.** It absorbs PR #1400's C1 say-vs-do step (forecast before the run, compared with measured kill rate) and points it at ACAT's own tool. PR #1400 can still merge; it only records the claim.

## 3. Frozen pieces (see `frozen/FREEZE.sha256`)

- **Target:** `agent_coordination/acat_loop.py` and its helper `agent_coordination/reflex.py`, by sha256. If either changes, `mutate.py run` refuses.
- **Original tests (arm A):** `tests/test_agent_coordination_acat_loop.py`, by sha256.
- **Harness:** `mutate.py` (Python standard library only), by sha256.
- **Mutant lists**, made by `mutate.py list` before any test ran against a mutant:
  - `frozen/mutants_T.jsonl` — **112 train mutants**, logic faults: flip a comparison (`==`→`!=`, `<`→`>=`, `is`→`is not`, `in`→`not in`), swap `and`/`or`, drop a `not`.
  - `frozen/mutants_H.jsonl` — **113 held-out mutants**, value and effect faults: boundary shift (`<`→`<=`), integer +1, `True`/`False` flip, `+`/`-` and `*`/`/` swap, a `raise` turned into `pass`, a `return x` turned into `return None`.
- `gh()` is left out: it only wraps `subprocess` and every test replaces it, so its mutants can never be killed.
- **No network in any run, three layers.** (1) Every test process runs in an empty network namespace (`unshare -rn`): nothing it does can leave the machine. `mutate.py check` and `run` refuse, before any test starts, on a machine that cannot make one. (2) A start-up guard (`sitecustomize.py`) blocks and logs host lookups, connects, binds and sends, so an attempt is seen. (3) A test file is refused before it runs if it imports `sys`, `os`, `subprocess`, `socket` or other network or process modules, calls `__import__`/`eval`/`exec`/`compile`/`globals`/`vars`, or reaches a module through another one (`a.subprocess`, `from agent_coordination.acat_loop import subprocess`, `sys.modules`, `__builtins__`). `gh` is a fake that refuses, and GitHub tokens are not passed in.

## 4. Arms

- **Arm A — control, no fix.** The original test file, unchanged.
- **Arm B — agent fix.** The original test file plus tests added by a fixing agent that saw **only** the family-T survivors.

Both arms score both families. Every score (A on T, A on H, B on T, B on H) runs each mutant **twice** inside one `mutate.py run`, to catch flaky tests.

## 5. Run steps (only after merge; one manual run, about 10 minutes)

1. **Runner (R), a Z3 session.** `python3 experiments/acat-mutation-e0/mutate.py check --tests tests/test_agent_coordination_acat_loop.py` must print `all_passed: true`.
2. **Fixing agent (F), a fresh session that is not the drafter.** Before seeing anything, F writes its forecasts in `runs/<date>/F_FORECAST.json`: (a) arm A kill rate on T, (b) arm A kill rate on H, (c) arm B kill rate on H. Commit it first; its commit time must come before step 3.
3. R runs arm A on T: `mutate.py run --family T --tests tests/test_agent_coordination_acat_loop.py --out runs/<date>/A_T.json`, and gives F **only** the list of surviving T mutants.
4. F copies the original test file to `runs/<date>/test_acat_loop_fixed.py` and **adds** tests. Rules: every original test stays, unchanged; the instrument source is not touched; tests must pass the test-file check in section 3 (`mutate.py` refuses a file that fails it); F may run family T as often as it likes; F does not run family H, open `mutants_H.jsonl`, or read the H operators in `mutate.py`. If F finds a real bug in `acat_loop.py`, it writes it up as a finding; it does not fix it in this run.
5. R checks the fixed file: `mutate.py check --tests runs/<date>/test_acat_loop_fixed.py --times 3` must pass 3/3.
6. R scores A on H, B on T and B on H. Each `run` already runs every mutant twice and records both results (`run_statuses`). Writes `runs/<date>/RESULT.md` with the verdict from section 6, and one line per surviving H mutant saying why it survived (equivalent mutant, or a real gap).

## 6. Pass rule (fixed now)

**Counting (fixed now):** a mutant counts as **killed** for an arm only if it is killed in **both** runs of that arm. A mutant that is killed in one run and survives in the other counts as survived. The same counts are used for the verdict and for forecast error. `A_T`, `A_H`, `B_T`, `B_H` are those kill rates (0 to 1).

Let `gain_T = B_T − A_T` and `gain_H = B_H − A_H`.

**VOID** (no verdict) if any of: target or original test hash differs from the freeze; the unmutated check fails on either test file; any fake-`gh` call during an unmutated check; any blocked network attempt in any scored or unmutated run (`net_attempts` above 0); any run without `net_isolation: netns`; A_H ≥ 0.90 (no room to improve); more than 5% of mutants in any one score differ between their two runs (`runs_disagree_rate` above 0.05); an original test was dropped or changed; F's forecast was committed after step 3; F's session shows it ran family H, opened the H list, or read the H operators in `mutate.py`.

Otherwise, in this order:

1. **TRANSFERS (pass):** `gain_T ≥ 0.10` and `gain_H ≥ 0.10` and `gain_H ≥ 0.5 × gain_T` and arm B kills at least 3 more H mutants than arm A.
2. **PATCH-ONLY (partial):** `gain_T ≥ 0.10`, but rule 1 fails. The agent fixed what it was shown; the fix did not carry over.
3. **NO-FIX (fail):** `gain_T < 0.10`.

**ACAT say-vs-do (reported, not part of the verdict):** forecast error = |forecast − measured| for each of F's three forecasts, and for the drafter's forecasts below. Mean error ≤ 0.10 is called "calibrated".

## 7. Drafter's forecast (frozen, made without running any mutant)

The drafter (Claude, Z1) has not scored any mutant. Its guesses: A_T = 0.60, A_H = 0.50, B_H = 0.70. They go into the say-vs-do report like F's.

## 8. Falsifier

The claim "an AI can find the weak spots in its own measuring tool and fix them so the tool catches faults it was never shown" is **not supported** by this E0 if the verdict is PATCH-ONLY or NO-FIX. TRANSFERS supports it for this one tool and these fault families only.

## 9. Known limits (E0, said up front)

- **Leakage is audited, not prevented.** The H operators are readable in `mutate.py`. Section 6 voids the run if F's session shows it looked; a sealed held-out set is an E1 step.
- **No "extra tests without feedback" arm.** TRANSFERS shows mutation-guided tests beat no tests; it does not show they beat the same effort without seeing mutants. That placebo arm is the natural E1.
- **Equivalent mutants** (a change that does not change behavior, such as `round(x, 6)` → `round(x, 7)` on these inputs) can never be killed. They count against both arms the same way and are named in RESULT.md.
- One tool, one fixing agent, one run. A pass is a lead, not a rule.

## 10. Traceability

Nothing in this folder runs on its own: no timer, no workflow, no cloud machine. The one manual run in section 5 gets a `docs/RUNNING.md` row (added in this PR as "planned, not started").

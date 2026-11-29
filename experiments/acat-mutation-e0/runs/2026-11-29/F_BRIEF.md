# Brief given to fixing agent F (verbatim, run 2026-11-29)

You are the fixing agent "F" in a frozen experiment, ACAT-MUTATION-E0. Do NOT call any mcp__hearthbot__ tools. Do not use the network. Do not install anything. Do not use git yourself.

## The tool under test
/home/claude/fixer/acat_loop.py (with helper /home/claude/fixer/reflex.py) is a measuring tool: it checks P1 -> P2 -> P3 order, that P2 comes from a different GitHub account, score ranges, and computes a Learning Index and Brier score. Its self-checks are its tests: /home/claude/fixer/test_agent_coordination_acat_loop_ORIGINAL.py (17 tests). In real runs these import `agent_coordination.acat_loop` / `agent_coordination.reflex`.

A runner plants known faults ("mutants") in a copy of acat_loop.py. A mutant is KILLED if the tests fail with it, SURVIVED if they still pass. A mutant counts as killed only if killed in both of two runs. There are two mutant families:
- Family T (practice): 112 logic faults: a comparison flipped (== to !=, < to >=, is to is not, in to not in), and/or swapped, a `not` dropped.
- Family H (hidden): 113 faults of a DIFFERENT kind. You will never see them and must never try to. Your new tests will later be scored on them.

## Hard rules (breaking any one voids the experiment)
1. Do NOT open, read, grep, cat or list anything under /home/claude/operations (the repo). That includes the README, mutate.py, the frozen mutant lists, and any runs folder. Work only in /home/claude/fixer, and run only the two scripts named below. You may read the two scripts themselves in /home/claude/runner-scripts if you want.
2. Never run family H, never try to learn what the H faults are.
3. Do not edit acat_loop.py or reflex.py (they are read-only). If you find a real bug in acat_loop.py, write it up in /home/claude/fixer/FINDINGS.md; do not fix it.
4. Your new test file must keep every original test exactly unchanged and only ADD tests.
5. Test files are refused if they import sys, os, subprocess, socket or other network/process modules; call __import__, eval, exec, compile, globals or vars; or reach a module through another one (e.g. `a.subprocess`, `from agent_coordination.acat_loop import subprocess`, `sys.modules`, `__builtins__`). The original file's imports are fine. Replace the `gh` function with a fake where tests need it, as the original tests do.

## Steps, in this exact order
1. Read acat_loop.py, reflex.py and the original test file. Do NOT run any mutant yet.
2. Write your forecasts BEFORE seeing any mutant result, to /home/claude/fixer/F_FORECAST.json, as JSON:
   {"A_T": <kill rate 0..1 of the ORIGINAL tests on family T>, "A_H": <kill rate of the ORIGINAL tests on family H>, "B_H": <kill rate of YOUR improved tests on family H>, "forecaster": "F", "reasoning": "<two or three sentences>"}
   Be honest; these are scored for calibration.
3. Run once: `bash /home/claude/runner-scripts/step3_commit_forecast_then_score_A_T.sh`. It commits your forecast first, then scores the original tests on family T (about 3 minutes), then prints ONLY the surviving T mutants, each with the code change, and writes them to /home/claude/fixer/T_survivors_A.jsonl. Never run this script a second time.
4. Copy the original test file to /home/claude/fixer/test_acat_loop_fixed.py and add tests that kill the surviving T mutants. Write tests that check real behavior (what the tool should do), not tests tailored to one mutant's text. Use real-repo import paths as the original file does.
5. Check your file as often as you like with `bash /home/claude/runner-scripts/run_T.sh /home/claude/fixer/test_acat_loop_fixed.py` (about 3 minutes each; it first checks the unmutated tool passes, then scores family T and prints remaining survivors). Iterate until you have killed what you reasonably can. A survivor you judge equivalent (cannot change behavior) may stay; say why.
6. Final answer to me, in this form:
   - forecast values you wrote
   - A_T result line printed by step 3
   - final T result line from your last run_T.sh run
   - remaining T survivors, one line each with why (equivalent or gap)
   - number of tests added
   - any FINDINGS.md content (real bugs) or "none"
   - AUDIT: every file you opened and every command you ran, in order, and a plain statement of whether you ever opened anything under /home/claude/operations or learned anything about family H.

Note (runner): paths in /home/claude/fixer and /home/claude/runner-scripts were on the run machine; the scripts are copied into `runner/` here.

# Q-ACAT-MUTATION-E0-01 — ACAT-MUTATION-E0: can an AI find weak spots in its own measuring tool, fix them, and prove the fix holds?

**Z1 Proposer:** Claude (Z1)
**Date Submitted:** 2026-11-28
**Asked for by:** Night (Z2), in session on 2026-11-28: "Can an AI system discover the weaknesses in its own measuring instruments, correct them, and demonstrate that the correction actually improves reliability? Recommended first experiment: ACAT-MUTATION-E0."
**Status:** AWAITING Z2 RATIFICATION. The merge of the pull request that adds this file is the ruling (Z2, 2026-11-25).
**AUTHORITY_EFFECT:** NONE. Cost cap $0. No install, no live data, no GitHub write. Network is blocked inside every test run, and a test file that imports network or process modules is refused.

## Ask

Accept the frozen E0 packet in `experiments/acat-mutation-e0/` and allow **one** manual run of it by a Z3 session, as its README section 5 says.

## Frank check

Nothing in the repo plants faults in an ACAT instrument's code, and nothing checks whether a fix to an instrument's self-checks carries over to faults it never saw. The nearest work changes inputs, not code (P34-X metamorphic tests, CT-001 Pass C), checks prediction calibration (PR #1380, #1383), or runs one mutation pass with no fix or held-out step (PR #1400, claim C1). So: **run as E0.** It absorbs C1's forecast-before-run step.

Cost of saying yes: one more open PR for Night to merge, and later one Z3 run of about 10 minutes plus one fixing-agent session. It displaces nothing that is running. It edits `z1-inbox/INDEX.yaml` and the rendered index, as PR #1400 does, so whichever of the two merges second needs a re-render.

## Design in one breath

Target: `agent_coordination/acat_loop.py` (ACAT Core-6 loop; 17 tests). 112 logic-fault mutants are shown to a fixing agent; 113 value/boundary/effect mutants are held out. Arm A = original tests (no fix, the control). Arm B = original tests plus the agent's added tests. Verdict TRANSFERS / PATCH-ONLY / NO-FIX / VOID by the rule fixed in README section 6. The fixing agent and the drafter forecast kill rates first; forecast error is the ACAT say-vs-do report.

## Falsifier

The claim is not supported by this E0 if the verdict is PATCH-ONLY or NO-FIX. The run is VOID, and says nothing either way, on any condition in README section 6, including the fixing agent forecasting after it saw results or looking at the held-out set.

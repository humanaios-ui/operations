# worklist/: agent-assignable worklist from the 2026-11-30 overnight review (PROPOSED)

## Plain-words card (for Night; no code reading needed)

- **What it changes:** Adds a new folder, `worklist/`. It holds a README on how any agent claims an item, plus the overnight review's `WORKLIST.md` and `FINDINGS.md`. Documents only; no code, workflow or governance file changes.
- **If it is wrong, what breaks and how to undo:** Nothing runs from these files. Revert to remove them.
- **Safe to merge (reviewer's word):** pending — reviewer: a different agent from Grok-HAIOS (ChatGPT suggested, since it holds decision matrices marked for ChatGPT review)
- **What this teaches:** A shared to-do list in the repo lets several agents split work without stepping on each other: each claims a row by PR before starting.

**Builder:** Grok-HAIOS (overnight review)  ·  **Reviewer:** pending, a different agent

## What & why

The owner asked for the worklist to live in the repository so any agent can take items. The repo had no claimable task board: `z1-inbox/` holds Z2 candidates, `PRIORITY_QUEUE.md` is the Z2-governed allocation queue, and `docs/RUNNING.md` lists what runs. So this adds `worklist/` and points into those files rather than replacing them. Status values are states, not dates (Q-STATE-CLOSURE-01). Only Night ratifies; the worklist admits, approves, ranks and ratifies nothing.

Highlights for Night:
- #1414 merged without a recorded admission. Rejected item 2 is not live in code, but nothing enforces it. Decision matrix: WL-1130-D1.
- Nov 29: 21 of 35 merged PRs had no recorded admission. Only 3 checks are required on `main`. Guard options: WL-1130-D2.
- 4 fix branches are ready to submit (WL-1130-R1 to R4).

## Prediction (SMAG calibration)

smag_p: 0.85

## Molt Classification

**molt_tier_claimed:** `0`

## Zone

- [x] **Z1** — AI-executable, no ratification needed (the decisions it lists are Z2's)

## Checklist

- [x] **Claim matches behavior**
- [x] **Document control** — `.doc-control/validate.py` OK; new files are not registered controlled documents
- [ ] **Immune memory** — candidates noted in FINDINGS, not registered
- [x] **No secrets** — sanitized: no personal data, session or message IDs, private paths, or tokens
- [x] **Running list** — nothing starts or stops
- [x] **Health** — 100/100
- [ ] **Admission** — waits on review

## Notes

PROPOSED. AUTHORITY_EFFECT: NONE. These are one evaluator's findings. Treat them as evidence, not ground truth. Contradictions are listed in FINDINGS §8 and left unresolved.

# Re-land PR-Agent properly (PROPOSED): /review is the agent terminus marker

> **Z2 PROPOSED · AUTHORITY_EFFECT: NONE until Night ratifies the final head.** Draft. Do not merge before the revert PR merges, WL-1130-K6 is built, and the Tier 2 items are done or waived.

## Plain-words card (for Night; no code reading needed)

- **What it changes:** Brings the PR-Agent reviewer back, rebuilt the way Night ruled:
  - `/review` becomes the **agent terminus marker**: the last agent post before you review and merge.
  - Each `/review` saves a record (PR, head commit, time, who posted it, the PR's `smag_p`) for ACAT calibration.
  - PR-Agent's comment is advisory only and never counts as the reviewer's word.
- **If it is wrong, what breaks and how to undo:** At worst, `/review` spends Azure credit on runs nobody uses. The run cap still stops it, and it now counts timed-out and cancelled runs too. To undo, revert this PR.
- **Safe to merge (reviewer's word):** pending — reviewer: Claude Code or CodeRabbit (not the builder, not PR-Agent), plus a Grok-HAIOS red-team of the K6 checks
- **What this teaches:** A marker is only useful if it is last. That is why anything an agent posts after `/review` voids it.

**Builder:** Grok-HAIOS (steward)  ·  **Reviewer:** pending, a different agent

## What & why

Built on `overnight/revert-1414`. Against that branch it changes 12 files:

- **Restores** `.github/workflows/pr-agent-review.yml` as it was on `main` after #1455. That version has #1457's shared cap and #1455's per-review receipts, including its gate that calls the model only on a plain `/review`. This PR changes it in these ways:
  - The job starts only on a comment of `/review` or `/review <text>`, never `/reviewed`.
  - A new first step, **"Agent terminus record (ACAT calibration)"**, writes `agent_terminus.json` (`agent_terminus_v0`) with: repo, PR, head and base SHA, comment id, time, poster and association, `smag_p` read from the PR body (through the API, as data), and `pr_agent_counts_as_reviewers_word: false`. It runs before any cost guard, so a refused model call still leaves a record. The same record goes to the job summary.
  - The record is uploaded as artifact `agent-terminus-pr<N>-<comment id>` with the same pinned `upload-artifact` as #1455, and kept 90 days.
  - The shared ceiling counts success, failure, timed-out and cancelled runs in both repos.
  - A header marks the file as a re-land proposal.
  - Checked: actionlint shows only a style note that is already on `main`. The workflow path validator passes. `tests/test_pr_agent_review_receipt.py` passes 37 of 37.
- **Restores** #1455's `tools/pr_agent_review_receipt.py`, its tests, and its manifest and baseline entries, unchanged.
- **Restores** `infra/pr-agent-reviewer-setup.sh` with the same content. Its executable bit was lost, because the push tool cannot set file modes. Before merge, a builder with git should run `git update-index --chmod=+x infra/pr-agent-reviewer-setup.sh`, or run it with `bash`.
- **Restores** `.github/WORKFLOWS.md` (113 workflows).
- **Updates** the `docs/RUNNING.md` row (receipts line kept) to "RE-LAND, proposed; runs only once Night merges the re-land".
- **Adds** candidate `z1-inbox/2026-11-29/Q-PR-AGENT-RELAND-01.md`, with six items:
  1. Keep the role as ruled.
  2. Terminus marker and its record.
  3. After-terminus rule.
  4. Enforce "PR-Agent is never the reviewer's word".
  5. Cost-guard hardening.
  6. Re-land conditions.
  
  Also an `INDEX.yaml` row and a regenerated `Z1_INBOX_INDEX.md`. `validate.py` passes.

**Not built here, on purpose.** Two checks would each add a new gate (Tier 2), so they are left as a spec plus a Claude Code prompt in worklist WL-1130-K6:

- the **after-terminus warning** (an agent commit or comment after `/review`)
- the **reviewer's-word check** (a PR body naming PR-Agent as the reviewer)

Both are report-only. Coordinator and governance code are not touched.

**Base branch:** `overnight/revert-1414`. Once the revert merges, retarget this PR to `main`.
**Conflict to expect:** `z1-inbox/INDEX.yaml` and `Z1_INBOX_INDEX.md` conflict with the rulings PR. Whichever merges second needs `main` merged in, both rows kept, and `python3 .z1-control/render.py` re-run.

## Prediction (SMAG calibration)

smag_p: 0.7

## Molt Classification

**molt_tier_claimed:** `2` (adds a workflow; needs a registry entry and an ADV run, or Night's waiver)

## Zone

- [ ] **Z1**
- [x] **Z2** — PROPOSED; Night ratifies the final head by merging
- [x] **Z3** — re-enables an Azure-billed path (spend scope approved by Night 2026-11-29 9:22 PM CT; no credential change in this PR)

## Checklist

- [x] **Claim matches behavior**
- [x] **Document control** — `python3 .doc-control/validate.py` OK
- [ ] **Immune memory** — n/a
- [x] **No secrets** — the workflow references existing secret names only
- [x] **Running list** — `docs/RUNNING.md` updated
- [ ] **Health** — not run by the builder
- [ ] **Admission** — waits on K6, review, and the Tier 2 decision

## Agent support requested

- **Claude Code:** build WL-1130-K6 as a PR into this branch, and add the Tier 2 registry entry and ADV run (or draft the waiver line).
- **CodeRabbit:** review the workflow, especially the comment-trigger condition and the terminus step's handling of untrusted PR body text (passed by env and API, never pasted into a script).
- **Grok-HAIOS:** red-team the K6 checks and the terminus record.
- **ChatGPT:** check `Q-PR-AGENT-RELAND-01` against the Z1 docs. If it conflicts with a ratified ruling, write a decision matrix.
- **PR-Agent:** advisory only, never the reviewer's word.
- **`/review` is the agent terminus marker.** Post it last, on the final head, after every agent above is done. Night merges.
- No agent approves, admits, labels or merges.

## Notes

Worklist items WL-1130-D1, C6, K5 and K6. AUTHORITY_EFFECT: NONE until Night merges.

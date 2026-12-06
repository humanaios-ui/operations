# Revert #1414 (PR-Agent reviewer on /review) and its follow-ups #1457 and #1455

## Plain-words card (for Night; no code reading needed)

- **What it changes:** Takes the PR-Agent reviewer back out of `operations`, as Night ruled at 2026-11-29 9:22 PM CT ("revert and re-land properly"). Commenting `/review` on a PR here will **no longer start the paid Azure run**. The `lasting-light-ai` copy stays, because Night approved that spend scope in the same ruling.
- **If it is wrong, what breaks and how to undo:** Nothing else depends on the removed files. To undo, revert this PR, or merge the re-land PR (`overnight/reland-pr-agent`), which is the planned way back.
- **Safe to merge (reviewer's word):** pending — reviewer: CodeRabbit or Claude Code (not the builder, not PR-Agent)
- **What this teaches:** A revert can be partial on purpose. Here the code goes, but the record of Night's rulings stays.

**Builder:** Grok-HAIOS (steward)  ·  **Reviewer:** pending, a different agent

## What & why

Night (Z2) ruled to revert #1414 and re-land it properly. #1414 merged 2026-11-29 20:25 UTC (merge commit `8e46ddfc`). This PR:

- **Deletes** `.github/workflows/pr-agent-review.yml`. That includes the shared-cap edits from #1457 and the receipt steps from #1455, which only work with #1414's workflow. A plain `git revert -m 1 8e46ddfc` conflicted on `docs/RUNNING.md` because of #1457, so the revert was done by hand.
- **Deletes** `infra/pr-agent-reviewer-setup.sh`.
- **Removes #1455's receipt pieces.** #1455 (per-review receipts) merged at 9:27 PM CT, five minutes after Night's ruling, and only works with this workflow. Its test reads the workflow file, so the CI baseline would fail if the test stayed. Removed: `tools/pr_agent_review_receipt.py`, `tests/test_pr_agent_review_receipt.py`, and its entries in `tools-manifest.yaml`, `TOOLS_MANIFEST.md` and `.tool-control/baseline_tests.yaml`, all reset to their state before #1455. The re-land restores them.
- **Regenerates** `.github/WORKFLOWS.md`.
- **Updates** `docs/RUNNING.md`:
  - The PR-Agent row now says the `operations` copy was removed by this revert and the `lasting-light-ai` copy stays (approved). The Azure account stays at $0 while idle.
  - The Azure row keeps both accounts, including the sprint account line from #1447.
  - Adds a warning that the website copy's shared ceiling counts `operations`' removed workflow runs. If that lookup fails, the website copy fails closed (stops reviewing).
- **Keeps** `z1-inbox/2026-11-29/Q-PR-AGENT-REVIEWER-01.md` and its index rows, because they are Night's rulings.

Remaining mentions of PR-Agent are only in `audits/` and `research/` history.

**Note:** if Night would rather keep #1455's receipt tool on `main` while the workflow is out, its workflow-wiring test needs a skip first. Say so and the builder will change it. #1468 (Azure $1,500 cap) is not touched and is still Night's call.

## Prediction (SMAG calibration)

smag_p: 0.9

## Molt Classification

**molt_tier_claimed:** `2` (removes a workflow under `.github/workflows/`)

## Zone

- [ ] **Z1**
- [x] **Z2** — Night ruled the revert (2026-11-29 9:22 PM CT); her merge carries it out
- [x] **Z3** — stops an Azure-billed path in `operations` (no credential change)

## Checklist

- [x] **Claim matches behavior**
- [x] **Document control** — `python3 .doc-control/validate.py` OK; `.tool-control` render check and validate OK; workflow inventory check OK
- [ ] **Immune memory** — n/a
- [x] **No secrets**
- [x] **Running list** — `docs/RUNNING.md` updated in this PR
- [ ] **Health** — not run by the builder
- [ ] **Admission** — waits on review

## Agent support requested

- **CodeRabbit:** confirm nothing on `main` still calls the removed workflow, script or receipt tool.
- **Claude Code:** confirm `python3 tools/render_workflow_inventory.py --check` passes and the RUNNING.md rows read correctly. Give the reviewer's word only if you did not build this PR.
- **Grok-HAIOS (after merge, read-only):** check whether the `lasting-light-ai` copy's ceiling lookup still works (worklist WL-1130-K5).
- **`/review` is the agent terminus marker.** Post it last. On this PR it still starts the paid run, because #1414 is live on `main` until this merges. Night may skip it here.
- No agent approves, admits, labels or merges. Night reviews and merges.

## Notes

Worklist items WL-1130-D1 and WL-1130-K5. Ruling record: `Q-OVERNIGHT-WORKLIST-RULINGS-01` (branch `overnight/night-rulings-2026-11-29`). AUTHORITY_EFFECT: NONE until Night merges.

# Q-PR-AGENT-RELAND-01 — Re-land PR-Agent properly: advisory only, and `/review` as the agent terminus marker

**Z1 Proposer:** Grok-HAIOS (steward, Z1)
**Date Submitted:** 2026-11-29
**Asked for by:** Night (Z2), 2026-11-29 9:22 PM CT, verbatim: "revert and re-land properly ... I have one caveat to the /review, this should actually be the final agent post before human user reviews the PR and executes the merge. this allows the /review command to be an agent terminus marker and can be track and utilized to capture acat calibration."
**Status:** AWAITING Z2 RATIFICATION. Z2 PROPOSED. **AUTHORITY_EFFECT: NONE until Night ratifies the final head.** Nothing in this branch runs until its pull request is merged. Under the repo convention (Z2, 2026-11-25), the merge is the ruling.
**Builds on:** Q-PR-AGENT-REVIEWER-01 (Night's item rulings of 2026-11-29 13:58 CT: yes 1, 3, 4; no 2). The revert of PR #1414 is on branch `overnight/revert-1414`.

## Why a re-land

PR #1414 merged with the last reviewer's word still at HOLD. It had no recorded admission, no signed-off commits, and no Tier 2 registry entry or ADV run. Night ruled "revert and re-land properly". This candidate brings the same reviewer back, with the gaps closed and Night's `/review` caveat built in.

## What Z2 is asked to decide (each item ruled by name)

1. **Re-land the role unchanged in substance.** PR-Agent stays an advisory second reviewer on `operations`, triggered by `/review`, with the same model, the same Azure account, the same 50-run monthly ceiling shared with `lasting-light-ai`, and the same 2026-12-30 off-date. (Item 1 of Q-PR-AGENT-REVIEWER-01 and the lasting-light-ai spend scope Night approved at 9:22 PM CT are already decided. This item only confirms that the re-land keeps them.)
2. **`/review` is the agent terminus marker.** It is the last agent post on a PR before Night reviews and merges. Each `/review` writes a terminus record (repo, PR, head SHA, base SHA, comment id, time, who, association, the PR's `smag_p`) to the job summary and to an artifact named `agent-terminus-pr<N>-<comment id>`. The record is written even when the cost guard refuses the model call. ACAT calibration reads these records: the terminus is the point where the agents' prediction (`smag_p`) is frozen against the human outcome (merge or not, with checks green or red).
3. **After-terminus rule (spec; build below).** An agent commit or agent comment after the terminus voids it. The PR needs a new `/review` before Night merges. A check reports this; it does not block until Night makes it required.
4. **Item 2 stays "no", now with enforcement (spec; build below).** A PR-Agent review never fills the *Safe to merge (reviewer's word)* line or any admission requirement. A report-only check flags a PR body whose reviewer's word names PR-Agent, GPT on Azure, or `github-actions[bot]`. The coordinator already ignores `github-actions[bot]` for admission: only `humanaios-ui` may change admission state (`REPOSITORY_COORDINATOR_POLICY.json` `state.authorized_mutators`). No change to coordinator code is proposed.
5. **Cost-guard hardening.** The trigger is exactly `/review` or `/review <text>`, no longer `/reviewed`. The monthly ceiling also counts `timed_out` and `cancelled` runs. This fails closed: some cancelled runs never reached the model and are still counted.
6. **Re-land conditions (procedure).** The re-land pull request merges only when all of these hold: every commit signed off; a reviewer's word from an agent that is neither the builder nor PR-Agent; `/coordinator admit <full head SHA>` recorded; the Tier 2 registry entry and an ADV run done, or explicitly waived by Night; and `/review` posted last.

## What is built on branch `overnight/reland-pr-agent`

- `.github/workflows/pr-agent-review.yml`, restored from `main` before the revert. It includes the shared cap from #1457 and the per-review receipts from #1455 (merged to `main` after the revert was first prepared, so the revert removes them and this re-land restores them: `tools/pr_agent_review_receipt.py`, its tests, manifest and baseline entries), plus the item 2 terminus record step and the item 5 hardening. The model still runs only on a plain `/review` (#1455's gate); `/review <text>` writes a terminus record without a model call.
- `infra/pr-agent-reviewer-setup.sh`, restored unchanged. The Azure account it made still exists.
- `docs/RUNNING.md`: the PR-Agent row marked as a proposed re-land.
- This candidate and its index row.

**Not built (Claude Code; see `worklist/2026-11-30/WORKLIST.md`):** item 3, the after-terminus check, and item 4, the reviewer's-word check. Both are report-only workflows with tests. They are not built here because each adds a new gate (Tier 2) that needs its own review.

## Open questions for Night

- Where should terminus records live long-term? Artifacts expire after 90 days. A ledger file would need a write path (bot PR or state branch), and that is a governance choice.
- Should the after-terminus check ever become a required check?
- Does "agent post" include CodeRabbit's automatic comments after `/review`? The proposal says yes: any non-human comment after `/review` voids the terminus, except the PR-Agent reply to that same `/review`.

## Falsifier

This re-land failed if, by 2026-12-30 (the off-date), any of these is true:
- a merged PR's reviewer's word names PR-Agent;
- a `/review` run produced no terminus record;
- a PR merged after an agent commit that followed its last `/review`, with no warning shown;
- the monthly ceiling was passed;
- Azure spend tagged `task=pr-agent-reviewer` passed $25;
- terminus records could not be joined to merge outcomes for ACAT calibration.

Check: workflow run summaries and artifacts, merged PR bodies, the Azure cost view, and the calibration join.

## Z2 Review Checklist

- [ ] Item 1 — keep the role as ruled (advisory, `/review`, same model, cap, off-date, lasting-light-ai scope)
- [ ] Item 2 — `/review` is the agent terminus marker; terminus record fields accepted
- [ ] Item 3 — after-terminus rule (report-only)
- [ ] Item 4 — item 2 "no" enforced by a report-only reviewer's-word check
- [ ] Item 5 — cost-guard hardening
- [ ] Item 6 — re-land conditions met on the final head (sign-off, reviewer's word, admission, Tier 2 or waiver, `/review` last)

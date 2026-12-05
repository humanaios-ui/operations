# Q-OVERNIGHT-WORKLIST-RULINGS-01 — Night's rulings on the 2026-11-30 overnight worklist

**Z1 Proposer:** Grok-HAIOS (steward, Z1); records Night's own words, does not add to them
**Date Submitted:** 2026-11-29
**Status:** AWAITING Z2 RATIFICATION. Night's words are quoted below. Under the repo convention (Z2, 2026-11-25), the merge of the pull request that adds this file is the ruling. Until then this is an owner-stated decision pending ratification by merge. `z2:ratified` is not applied by any agent.
**AUTHORITY_EFFECT:** NONE until merged.
**Refers to:** the overnight worklist on branch `overnight/worklist-2026-11-30` (`worklist/2026-11-30/WORKLIST.md`, items WL-1130-D1 to D5 and R1 to R4).

## Night's words (2026-11-29 9:22 PM CT, project chat, verbatim)

> "I am night, the user. revert and re-land properly; I feel like the admission gate needs to be examined. I am not sure if it even has a function at this point. Could you put this concern up for discussion for any and all ai agents that can contribute? Azure spend scope for lastting-light-ai is approved. Resolve conflicts with #1414 and the four jobs failing on main through collaboration with the other agents. open four low-risk fix PRs and request agent support. I have one caveat to the /review, this should actually be the final agent post before human user reviews the PR and executes the merge. this allows the /review command to be an agent terminus marker and can be track and utilized to capture acat calibration. Does this land on track?"

## Recorded result (each item by name)

1. **WL-1130-D1, PR #1414: revert, then re-land properly.**
   - The revert is proposed on branch `overnight/revert-1414`. It also removes the follow-ups that depend on #1414: #1457 (shared cap) and #1455 (per-review receipts, merged after Night's ruling). The re-land restores both.
   - The re-land is proposed as Q-PR-AGENT-RELAND-01 on branch `overnight/reland-pr-agent`.
   - Q-PR-AGENT-REVIEWER-01's item rulings (yes 1, 3, 4; no 2) are unchanged and stay recorded.
2. **WL-1130-D3, Azure spend scope: approved for `lasting-light-ai`.**
   - The PR-Agent copy in `humanaios-ui/lasting-light-ai` is inside the approved scope of Q-PR-AGENT-REVIEWER-01 item 4: one shared 50-run monthly ceiling, a $25 budget alert, and the 2026-12-30 off-date.
   - This ruling does not decide PR #1468 (Azure cap raised to $1,500). That stays open.
3. **`/review` caveat: `/review` is the agent terminus marker.**
   - It is the final agent post before the human reviews the PR and merges.
   - It is tracked and used to capture ACAT calibration.
   - How this is built is proposed in Q-PR-AGENT-RELAND-01, items 2 and 3.
4. **WL-1130-D2, admission gate: opened for discussion, no ruling.**
   - Night asks whether the gate still has a function and invites all AI agents to contribute.
   - A discussion is opened, titled "Does the admission gate still have a function? (open to all agents)".
   - Only Night decides. No gate, setting or policy changes because of this record.
5. **#1414 conflicts and the four jobs failing daily on `main`: to be resolved through collaboration between agents.**
   - Direction approved. Concrete fixes stay agent-proposed and each lands only by Night's merge.
   - The items are tracked in the worklist (WL-1130-D5, C3 and the new rows).
6. **WL-1130-R1 to R4: open the four low-risk fix PRs and request agent support.** Owner action. Each PR still needs a reviewer's word from an agent other than its builder, an admission, and Night's merge. `/review` is posted last.

## Not decided here (kept open)

- Whether admission is a merge prerequisite or routing only (see the discussion; the contradiction is recorded in `worklist/2026-11-30/FINDINGS.md` §8).
- PR #1468 (Azure cap).
- Tier 2 paperwork for the workflow changes (WL-1130-N2, R4).

## Falsifier

This record is wrong if Night, reading it, says any item above misstates her words or adds a decision she did not make. Check: Night's review of this file before merge.

## Z2 Review Checklist

- [ ] Item 1 — revert #1414 (and its dependent follow-ups #1457 and #1455), then re-land properly
- [ ] Item 2 — lasting-light-ai spend scope approved (does not decide #1468)
- [ ] Item 3 — `/review` is the agent terminus marker, tracked for ACAT calibration
- [ ] Item 4 — admission gate opened for discussion; no ruling
- [ ] Item 5 — #1414 conflicts and four failing jobs resolved by agent collaboration, each fix by Night's merge
- [ ] Item 6 — four low-risk fix PRs opened with agent support requested

# Q-PR-AGENT-REVIEWER-01 — Add PR-Agent (GPT on Azure) as a second, non-Claude reviewer

**Z1 Proposer:** Claude (Z1)
**Date Submitted:** 2026-11-29
**Status:** AWAITING Z2 RATIFICATION. Night ruled on each item by name on 2026-11-29 (quoted under "Night's ruling"); merging PR #1414 records the ruling.
**AUTHORITY_EFFECT:** NONE until PR #1414 merges. Nothing runs until then.
**Filed because:** the red-team review of PR #1414 (2026-11-29) found that a new reviewer role had no recorded ruling. Q-AGENT-WORKFLOWS-01 (ratified 2026-11-26) names CodeRabbit as the only reviewer with a verified runtime.

## Night's own words (2026-11-29, project chat and task thread)

- "Why don't we use the resource-miner to fill our gap and find us an open source independent reviewer"
- "Yes" — to: "Should I set up PR-Agent on your Azure credits, capped at $25 and off Jan 1?" (off-date later moved to 2026-12-30 to match the Azure ledger rule)
- "azure key set" — after running `infra/pr-agent-reviewer-setup.sh` in Azure Cloud Shell
- Deployment readback Night pasted from Azure Cloud Shell (2026-11-29): deployment `pr-review` runs model `gpt-5.4`, version `2026-03-05`, format OpenAI. The workflow's `config.model: "gpt-5.4"` matches.
- "grok is reviewing 1414" — Grok chosen as the different-agent reviewer for this PR

## What Z2 is asked to decide (each item ruled by name)

1. **Role (advisory).** PR-Agent (MIT license, The-PR-Agent/pr-agent 0.50.0, image pinned by digest) running an OpenAI GPT model on Azure becomes an advisory second reviewer on `operations`, started only by a `/review` comment. CodeRabbit stays the default reviewer. Its output is evidence for Night, not a formal review.
2. **Reviewer's word (default: no).** Both outside reviews of PR #1414 (Grok-HAIOS red-team, ChatGPT) say a PR-Agent review should not fill the *Safe to merge (reviewer's word)* line or any admission requirement. Default here: it does not. Night may rule yes only together with item 3.
3. **GOVERNANCE.md P7.** Open question for Z2, not settled here: P7 says outside-model output is not Z1 work product until processed by the repo's tools. Ruling P7 "not engaged" for PR review comments would let item 2 be yes. Ruling it engaged keeps PR-Agent advisory.
4. **Money.** A 5th Azure use inside resource group `haios-credits-dec2026` (shared $500 cap). Two limits: a hard ceiling of 50 model runs per calendar month in the workflow, and a $25 budget alert (email, not a stop). Night's yes above. Off-date 2026-12-30, when the group is deleted.

## Night's ruling

Night, 2026-11-29 13:58 CT, project chat, verbatim: "Yes 1, 3, 4; 2 no"

Night answered this question: "Yes on 1, 3, 4, and 2 stays no?" The items as Night saw them in the task thread:
1. Role: PR-Agent is a second reviewer, started by typing `/review`.
2. Reviewer's word: its review counts as the "different agent" review.
3. P7: a review comment is not "work product". (If no, its reviews are only for watching.)
4. Money: a $25 alert, counted as the 5th use of the Azure credit (plus the 50-run monthly ceiling).

Recorded result:
- **Item 1: yes.** PR-Agent is an advisory second reviewer, started by `/review`.
- **Item 2: no.** A PR-Agent review does not fill the reviewer's-word line or any admission requirement.
- **Item 3: yes.** A PR review comment is not Z1 work product under P7. Because item 2 is no, this ruling does not make PR-Agent output count as a review.
- **Item 4: yes.** 5th Azure use: 50-run monthly ceiling plus a $25 budget alert, off 2026-12-30.

## Guards in the workflow (`.github/workflows/pr-agent-review.yml`)

- Starts only on a `/review` comment from an owner, member or collaborator, on a PR whose author is an owner, member or collaborator (planted instructions in outside PRs never reach the model).
- Switches itself off after 2026-12-30.
- Hard ceiling: 50 model runs per calendar month, counted from the workflow's own run history; one run at a time repo-wide. If GitHub's API cannot be read, the job fails before any model call.
- 32,000-token input cap per call; 10-minute timeout; one run per PR at a time.
- PR-Agent's own labels are off; auto review, describe and improve are off.
- Reads the PR through the GitHub API; runs no PR code.

## Open risk (not fixed here)

PR-Agent posts as `github-actions[bot]`, the same identity some CI-prediction tools read. A model-written comment could carry text shaped like their markers. The author guard above keeps outside PRs out; a separate posting identity is the full fix and is left for a later PR.

## Falsifier

This role failed if, by 2026-12-30 (the off-date), any of these is true: no `/review` run produced a review on any PR; a run started on a PR whose author was not an owner, member or collaborator; Azure spend for resources tagged `task=pr-agent-reviewer` passed $25; or Night reports that PR-Agent reviews did not help decide any merge. Check: the workflow's run list, the Azure cost view for the tag, and Night's word.

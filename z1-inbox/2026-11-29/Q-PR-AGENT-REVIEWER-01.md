# Q-PR-AGENT-REVIEWER-01 — Add PR-Agent (GPT on Azure) as a second, non-Claude reviewer

**Z1 Proposer:** Claude (Z1)
**Date Submitted:** 2026-11-29
**Status:** AWAITING Z2 RATIFICATION. Night rules on each item below by name, in words; the answers are quoted under "Night's ruling" before PR #1414 merges. The merge then records them.
**AUTHORITY_EFFECT:** NONE until PR #1414 merges. Nothing runs until then.
**Filed because:** the red-team review of PR #1414 (2026-11-29) found that a new reviewer role had no recorded ruling. Q-AGENT-WORKFLOWS-01 (ratified 2026-11-26) names CodeRabbit as the only reviewer with a verified runtime.

## Night's own words (2026-11-29, project chat and task thread)

- "Why don't we use the resource-miner to fill our gap and find us an open source independent reviewer"
- "Yes" — to: "Should I set up PR-Agent on your Azure credits, capped at $25 and off Jan 1?" (off-date later moved to 2026-12-30 to match the Azure ledger rule)
- "azure key set" — after running `infra/pr-agent-reviewer-setup.sh` in Azure Cloud Shell
- "grok is reviewing 1414" — Grok chosen as the different-agent reviewer for this PR

## What Z2 is asked to decide (each item ruled by name)

1. **Role.** PR-Agent (MIT license, The-PR-Agent/pr-agent 0.50.0, image pinned by digest) running an OpenAI GPT model on Azure becomes a second reviewer on `operations`, started only by a `/review` comment. CodeRabbit stays the default reviewer. PR-Agent is used when CodeRabbit is rate-limited or a non-Claude second opinion is wanted.
2. **Reviewer's word.** A PR-Agent review counts as the "different agent" review in the PR card's *Safe to merge (reviewer's word)* line, because it is a different model family from the builder (Claude). It is a signal for Night, not a ratification.
3. **GOVERNANCE.md P7.** Question for Z2, not settled here: P7 says outside-model output is not Z1 work product until processed by the repo's tools. Is a PR review comment work product under P7? If yes, PR-Agent reviews stay observation-only and item 2 falls. If no, item 2 stands.
4. **Money.** A 5th Azure use inside resource group `haios-credits-dec2026` (shared $500 cap), with its own $25 budget alert (email, not a hard stop). Night's yes above. Off-date 2026-12-30, when the group is deleted.

## Night's ruling

Pending. Each item gets Night's own words here before merge.

## Guards in the workflow (`.github/workflows/pr-agent-review.yml`)

- Starts only on a `/review` comment from an owner, member or collaborator, on a PR whose author is an owner, member or collaborator (planted instructions in outside PRs never reach the model).
- Switches itself off after 2026-12-30.
- 32,000-token input cap per call; 10-minute timeout; one run per PR at a time.
- PR-Agent's own labels are off; auto review, describe and improve are off.
- Reads the PR through the GitHub API; runs no PR code.

## Open risk (not fixed here)

PR-Agent posts as `github-actions[bot]`, the same identity some CI-prediction tools read. A model-written comment could carry text shaped like their markers. The author guard above keeps outside PRs out; a separate posting identity is the full fix and is left for a later PR.

## Falsifier

This role failed if, by 2026-12-30 (the off-date), any of these is true: no `/review` run produced a review on any PR; a run started on a PR whose author was not an owner, member or collaborator; Azure spend for resources tagged `task=pr-agent-reviewer` passed $25; or Night reports that PR-Agent reviews did not help decide any merge. Check: the workflow's run list, the Azure cost view for the tag, and Night's word.

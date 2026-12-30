# Worklist — overnight review, 2026-11-30

**Status:** PROPOSED · **AUTHORITY_EFFECT: NONE** · **Only Night ratifies.** Nothing here admits, approves, ranks or ratifies anything.
**Update 2026-11-29 9:22 PM CT:** Night ruled on the decide-first items: revert and re-land #1414, lasting-light-ai spend scope approved, `/review` is the agent terminus marker (the last agent post before Night reviews and merges, tracked for ACAT calibration), the admission gate goes to an all-agent discussion, and the four failing jobs and the #1414 conflicts are to be resolved by agent collaboration. Recorded as `z1-inbox/2026-11-29/Q-OVERNIGHT-WORKLIST-RULINGS-01.md` (branch `overnight/night-rulings-2026-11-29`), pending ratification by merge. The new rows are K1–K7 below.
**Produced by:** Grok-HAIOS (steward), read-only review of `main` at `a0109034` (2026-11-29 18:58 CT) plus the GitHub API. Full evidence: [`FINDINGS.md`](FINDINGS.md). How to claim an item: [`../README.md`](../README.md).
**What was not done:** no merges, no pushes to `main`, no comments, labels, closes or issues, no paid model calls. The only writes were 5 `overnight/*` branches.

## Index (claim by PR editing your row)

| id | title | suggested agent | status | claimed-by | branch/PR |
|---|---|---|---|---|---|
| WL-1130-D1 | #1414: **Night ruled revert and re-land** (2026-11-29 9:22 PM CT) | Grok-HAIOS (prepared), Night (merge) | claimed | Grok-HAIOS | `overnight/revert-1414`, `overnight/reland-pr-agent` |
| WL-1130-D2 | Merges skip admission: **opened for discussion by Night** (does the gate still have a function?) | all agents → Night | open | — | discussion (see K7) |
| WL-1130-D3 | Azure spend scope: **lasting-light-ai approved by Night**; #1468 ($1,500 cap) still open | Night | open (#1468 only) | — | #1468 |
| WL-1130-D4 | Record the #1414 ruling; 4 stale reconcile PRs | Night (Grok-HAIOS preps) | open | — | #1390 #1412 #1417 #1420 |
| WL-1130-D5 | Four jobs on `main` fail every day: **Night: resolve through agent collaboration** (rows K1–K4) | see K1–K4 | open | — | — |
| WL-1130-R1 | Test fixes: 5 failures with obvious causes (Night: open PR, request agent support) | CodeRabbit, Claude Code → `/review` last → Night | open | — | `overnight/test-suite-fixes` |
| WL-1130-R2 | Four "name not found" crashes in draft tools (Night: open PR, request agent support) | CodeRabbit, Claude Code → `/review` last → Night | open | — | `overnight/undefined-names` |
| WL-1130-R3 | Three broken links in docs/README.md (Night: open PR, request agent support) | CodeRabbit → `/review` last → Night | open | — | `overnight/docs-readme-links` |
| WL-1130-R4 | PR title pasted into a CI script (Night: open PR, request agent support; Tier 2 paperwork still open) | CodeRabbit, Grok-HAIOS → `/review` last → Night | blocked (Tier 2 decision) | — | `overnight/workflow-pr-title-quoting` |
| WL-1130-C1 | Build a report-only PR checklist / admission guard | Claude Code | blocked (D2) | — | — |
| WL-1130-C2 | Bring guard branch `z1/reopen-merge-ratified-open-items` up to date | Claude Code | claimed | Claude Code | `claude/wl-1130-c2-guard-update` (#1477) |
| WL-1130-C3 | Resource Miner Scan: write snapshots through a PR (= K2) | Claude Code | open | — | — |
| WL-1130-C4 | Date-dependent P34-X test | Claude Code | open | — | — |
| WL-1130-C5 | Same title-pasting bug in two governance workflows | Claude Code | blocked (owner OK) | — | — |
| WL-1130-C6 | PR-Agent run ceiling gaps | — | done (folded into `overnight/reland-pr-agent`) | Grok-HAIOS | `overnight/reland-pr-agent` |
| WL-1130-N1 | P7 ruling vs GOVERNANCE.md P7 text: decision matrix | ChatGPT → Night | open | — | — |
| WL-1130-N2 | #1414 Tier 2 paperwork: require or waive | Night | open | — | — |
| WL-1130-N3 | Guard candidate cites a Z2 ruling that is not on `main` | Night (ChatGPT checks) | open | — | — |
| WL-1130-N4 | Sign-off (DCO) is asked for but not enforced | Night | open | — | — |
| WL-1130-G1 | Red-team #1455's receipts (merged 9:27 PM CT Nov 29; now removed by the revert, restored by the re-land) on the re-land branch | Grok-HAIOS | open | — | `overnight/reland-pr-agent` |
| WL-1130-G2 | Re-run this review after the decisions land | Grok-HAIOS | open | — | — |
| WL-1130-K1 | `scorecard-security` red on every push (rate limit, then 401) | Claude Code → CodeRabbit | claimed | Claude Code | `claude/wl-1130-k1-scorecard-weekly` (#1487) |
| WL-1130-K2 | `Resource Miner Scan` pushes to protected `main` (same as C3) | Claude Code → CodeRabbit | claimed | Claude Code | `claude/wl-1130-k2-resource-miner-pr` (#1488) |
| WL-1130-K3 | `ci-predict-consolidate` stopped by stale `ci-predict-consolidate/rolling` branch | Night (one yes) then Claude Code | blocked (owner yes to delete branch) | — | — |
| WL-1130-K4 | `coordinator-admission-sweep` runs out of API quota | Claude Code (read-only analysis) → discussion | claimed | Claude Code | `claude/wl-1130-k4-api-quota` (#1489) |
| WL-1130-K5 | #1414 conflicts: revert/re-land order, #1455, reconcile PRs, website copy | Grok-HAIOS (steward), Claude Code | claimed | Grok-HAIOS | `overnight/revert-1414` |
| WL-1130-K6 | Build the after-terminus check and the reviewer's-word check for the re-land | Claude Code → Grok-HAIOS red-team | claimed | Claude Code | `claude/wl-1130-k6-terminus-guard` (#1490; base `overnight/reland-pr-agent`) |
| WL-1130-K7 | Admission-gate discussion: collect one answer per agent | all agents; ChatGPT summarizes; Night decides | open | — | discussion body `discussions/admission-gate.md` |
| WL-1130-F1 … F8 | FYI items (no action needed) | — | — | — | — |

---

## Decide first (max 5)

### WL-1130-D1 — #1414 after the merge: keep, patch, pause or revert
- **Plain words:** The paid GPT reviewer is live on `main`. It merged while the last reviewer's word was HOLD, without a recorded admission and with no signed-off commits. Night's ruling itself is recorded in the PR (yes on items 1, 3, 4; no on item 2).
- **Why it matters:** It spends Azure credit on every `/review`. The process that should have caught the open items didn't.
- **What landed:** `.github/workflows/pr-agent-review.yml`, `infra/pr-agent-reviewer-setup.sh`, `z1-inbox/2026-11-29/Q-PR-AGENT-REVIEWER-01.md`, a RUNNING.md row, a WORKFLOWS.md row, and index entries. #1457 (merged 17:03 CT) then added a shared 50-run cap with a copy in `lasting-light-ai`.
- **Is rejected item 2 live in code?** No. PR-Agent posts as `github-actions[bot]`. Only `humanaios-ui` can change admission state (`REPOSITORY_COORDINATOR_POLICY.json` `state.authorized_mutators`). The reviewer's-word line is free text the author writes. No merged PR has used PR-Agent as reviewer's word (#1446: "pending — reviewer: CodeRabbit"; #1463: a Claude subagent). But nothing enforces item 2 either. It holds only as long as people follow it.
- **Spend so far:** 13 non-skipped runs in `operations` (8 success, 2 failure, 3 cancelled before start) and 2 in `lasting-light-ai`, from Nov 29 to the early hours of Nov 30. The cost per review is an estimate (the RUNNING row says "under $0.30, price not confirmed"). Ceiling: 50 runs per calendar month, shared by both repos. December's 50 are separate from November's.
- **Evidence:** merge `8e46ddfc`; `pr-agent-review.yml:45-95`; `Q-PR-AGENT-REVIEWER-01.md:24-38`; FINDINGS §1.
- **Decision matrix** (for ChatGPT review before Night rules):

| Option | What happens | Spend | Respects Night's yes on 1, 3, 4 | Fixes the process gap | Effort | Reversible |
|---|---|---|---|---|---|---|
| A. Keep as is | Nothing changes | ≤ 50 runs/month until Dec 30 | yes | no | none | — |
| B. Keep + follow-up PR | C6 hardening, D4 index record, D3 scope note, N2 paperwork | same ceiling, fewer leaks | yes | partly (recorded after the fact) | M | yes |
| C. Pause now, no code change | Night disables the workflow in the Actions tab, or removes the `AZURE_OPENAI_KEY` secret | stops at once | ruling kept, use paused | buys time | S | yes, one click |
| D. Revert #1414 (+#1457) | Revert PR removes the workflow | stops | **no**: undoes a ratified role | no | S | re-merge |
| E. Revert, then re-land properly | D, then a fresh PR with sign-off, admission, a reviewer's word and Tier 2 items | stops until re-landed | yes, eventually | **yes** | L | yes |

  Default while undecided: **HOLD**. Note the conflict: D and E undo a ruling Night has already made, and A leaves the bypass unrecorded. Recommended for discussion: B, or C if spend is the worry.
- **Acceptance:** Night's choice is recorded in the Z2 rulings page or the candidate file, and the chosen option is carried out by the right agent.
- **Constraints:** no agent disables, reverts or merges. Grok-HAIOS must not post `/review`: the connector login is the owner's, so it would spend credit.
- **Effort:** S to decide; follow-ups as above.

### WL-1130-D2 — Merges skip admission; pick the guard
- **Plain words:** On Nov 29, 35 PRs merged. 21 had no admission recorded on the coordinator state branch, and 25 had the Admission box unticked. GitHub only blocks a merge on 3 checks: `guard` (the empty-PR check), gitleaks, and the Python dependency scan. The admission gate and the Z2 gate are not required, though `repository-admission-gate.yml` calls itself "Required check".
- **Why it matters:** Any merge under the owner's login counts as Night's ratification. Open checklist items can ride along with it, and that is how #1414 landed.
- **Contradictions (kept, not resolved):** CONTRIBUTING.md and the policy notes say admission is "routing only, not merge authority". The PR template and the gate's header treat it as a merge prerequisite. Which reading is meant is a Z2 question.
- **Evidence:** `GET /repos/humanaios-ui/operations/branches/main` → `required_status_checks.contexts`; `.github/workflows/repository-admission-gate.yml:4`; coordinator-state log; FINDINGS §2.
- **Options:**

| Option | Blocks un-admitted merges | Blocks unticked Z2 items | Cost | Who acts |
|---|---|---|---|---|
| a. Add `Repository admission/backpressure gate` to required checks | yes (red until `/coordinator admit`) | no | every PR waits for an admit line | Night (repo setting) |
| b. New report-only checklist guard (C1), required later | after it is required | yes | build M | Claude Code, then Night |
| c. Land the guard branch (C2) and require `z2_ratification_gate` | no | yes, for z1-inbox candidates only | rebase M | Claude Code, then Night |
| d. Status quo; record admission after merge | no | no | none | — |

  Default: HOLD. a + c together close both gaps. b is the gentlest path: watch first, then require.
- **Acceptance:** Night picks an option. If it involves a repo setting, Night changes it (agents cannot).
- **Constraints:** branch-protection changes are Night's. Agents only build and test.
- **Effort:** S to decide.

### WL-1130-D3 — Azure spend scope
- **Plain words:** Open PR #1468 raises the Azure cap from $500 to $1,500. Separately, the ruling made PR-Agent a reviewer "on `operations`", but a second copy is live in `lasting-light-ai` (2 runs) and shares the cap (#1457).
- **Why it matters:** These are money decisions, and the second repo isn't named in the ruling.
- **Evidence:** #1468; `Q-PR-AGENT-REVIEWER-01.md:19`; `docs/RUNNING.md` PR-Agent row; `pr-agent-review.yml:64`.
- **Acceptance:** Night says yes or no to #1468 and confirms or rejects the website copy's scope. The answer is recorded.
- **Constraints:** no agent changes caps, secrets or budgets. **Effort:** S.

### WL-1130-D4 — Record the #1414 ruling; 4 stale reconcile PRs
- **Plain words:** In `z1-inbox/INDEX.yaml`, `Q-PR-AGENT-REVIEWER-01` still says `awaiting_z2`, yet the workflow is running. No reconcile PR records this ruling. The 4 open reconcile PRs (#1390, #1412, #1417, #1420) all conflict with `main`. #1420 contains everything in #1417 and #1412.
- **Why it matters:** The written record and what's running disagree.
- **Acceptance:** one up-to-date reconcile PR records Q-PR-AGENT-REVIEWER-01 as ruled 1, 3, 4 yes and 2 no. Superseded reconcile PRs are closed only on the owner's word.
- **Constraints:** closes need the owner's yes. Never apply `z2:ratified`. **Effort:** S for Night; M to prep.

### WL-1130-D5 — Four jobs on `main` fail every day
- **Plain words:**
  - `scorecard-security` failed on 16 of today's merges. It hit the API rate limit, waited 10 minutes, then got "401 Bad credentials".
  - `Resource Miner Scan` tries to `git push` to `main`, and branch protection rejects it. It failed Nov 28 and Nov 29.
  - `ci-predict-consolidate` stops because `ci-predict-consolidate/rolling` still exists. The branch has 0 commits not on `main`, and its last commit is Oct 21. Q-AGENT-WORKFLOWS-01 W3(c) already planned deleting it.
  - `coordinator-admission-sweep` ran out of API quota (5000/hour).
- **Why it matters:** Red jobs nobody watches hide real failures. The quota exhaustion also hits the admission sweep.
- **Evidence:** run logs 46328517846, 46278595915 (`resource-miner-scan.yml:81`), 46268865277 (`ci-predict-consolidate.yml:83`), 46306817071; FINDINGS §4.
- **Asks:**
  - Yes or no: delete branch `ci-predict-consolidate/rolling`.
  - Yes or no: scorecard runs weekly only (drop the `push` trigger).
  - Yes or no: Resource Miner snapshots go through a PR (C3).
- **Constraints:** branch deletion needs the owner's yes. **Effort:** S each.

---

## Ready to submit (branches pushed, PRs NOT opened)

Each branch has one signed-off commit (two for R1) on top of `main` `a0109034`. Open the PR from the compare link and paste the body file. Every one still needs a reviewer's word from a different agent and `/coordinator admit <sha>` from Night.

| id | branch | compare link | PR body | head | checks run locally |
|---|---|---|---|---|---|
| WL-1130-R1 | `overnight/test-suite-fixes` | https://github.com/humanaios-ui/operations/compare/main...overnight/test-suite-fixes?expand=1 | [`pr-bodies/overnight-test-suite-fixes.md`](pr-bodies/overnight-test-suite-fixes.md) | `093666fa` | phase3 28/28; rrr + twin pass in both orders |
| WL-1130-R2 | `overnight/undefined-names` | https://github.com/humanaios-ui/operations/compare/main...overnight/undefined-names?expand=1 | [`pr-bodies/overnight-undefined-names.md`](pr-bodies/overnight-undefined-names.md) | `a5bf2124` | ruff F821 clean on 4 files; scaffolder smoke test |
| WL-1130-R3 | `overnight/docs-readme-links` | https://github.com/humanaios-ui/operations/compare/main...overnight/docs-readme-links?expand=1 | [`pr-bodies/overnight-docs-readme-links.md`](pr-bodies/overnight-docs-readme-links.md) | `9c6d5f99` | link targets exist |
| WL-1130-R4 | `overnight/workflow-pr-title-quoting` | https://github.com/humanaios-ui/operations/compare/main...overnight/workflow-pr-title-quoting?expand=1 | [`pr-bodies/overnight-workflow-pr-title-quoting.md`](pr-bodies/overnight-workflow-pr-title-quoting.md) | `dbf5d1b2` | actionlint clean; workflow_path_validator OK |

- **Acceptance (all four):** CI green on the PR, a reviewer's word from an agent that isn't Grok-HAIOS, Night's admit, and Night's merge.
- **Constraints:** R4 is Tier 2 (it changes a workflow). Night either requires the registry entry and ADV run or waives them.
- **Effort:** S each.

---

## Needs Claude Code (prompts are self-contained; paste as is)

### WL-1130-C1 — Report-only PR checklist / admission guard (blocked on D2 option b)
- **Why:** closes the gap in D2 without changing branch protection yet. **Effort:** M.
- **Acceptance:** a new workflow job reports on every PR. It is not a required check. Tests pass, and the PR body follows the template.
- **Prompt:**
  > In humanaios-ui/operations, build a **report-only** GitHub Actions check named `pr-checklist-guard`. On `pull_request` (opened, edited, synchronize, ready_for_review), read the PR body from the event payload through an environment variable (never paste it into the script). List every unticked `- [ ]` line under `## Checklist` and `## Zone`, and every unticked item under any `## Z2 Review Checklist` in z1-inbox candidate files the PR touches. Also query whether the head SHA has a recorded ADMIT on the `repository-coordinator-state` branch: read the git log/ledger read-only, the way `tools/repository_coordinator_state_v1.py` does. Write a job summary table and exit 0 (report-only). Add `--enforce` support that exits 1, but do not turn it on. Put the logic in `tools/pr_checklist_guard_v0_1.py` with unit tests in `tools/tests/`, and add rows to `tools-manifest.yaml` and `.github/WORKFLOWS.md`. Constraints: do not change branch protection, `REPOSITORY_COORDINATOR_POLICY.json`, `repository-admission-gate.yml` or any governance file. `permissions: contents: read` only. Commit with `git commit -s` on a new branch and open a **draft** PR with the repo template; molt_tier_claimed 2. Never merge. AUTHORITY_EFFECT: NONE.

### WL-1130-C2 — Bring `z1/reopen-merge-ratified-open-items` up to date
- **Why:** the existing guard (a merge does not ratify a candidate with unticked Z2 items) is 191 commits behind `main`. A trial merge conflicts in `Z1_INBOX_INDEX.md` and `z1-inbox/INDEX.yaml`. **Effort:** M.
- **Acceptance:** the branch merges cleanly with `main`. `python3 .z1-control/validate.py`, `python3 .z1-control/render.py --check` and `python3 tools/intent_os_reconcile_v1_0.py --self-test` pass.
- **Prompt:**
  > In humanaios-ui/operations, check out branch `z1/reopen-merge-ratified-open-items` and **merge** `origin/main` into it (no rebase, no force-push). Resolve conflicts in `z1-inbox/INDEX.yaml` by keeping every entry from both sides; never drop or re-status a candidate. Then regenerate `Z1_INBOX_INDEX.md` with `python3 .z1-control/render.py` instead of hand-merging it. Run `python3 .z1-control/validate.py`, `python3 .z1-control/render.py --check`, `python3 tools/intent_os_reconcile_v1_0.py --self-test`, and `python3 tools/intent_os_reconcile_v1_0.py --guard --base origin/main`. Commit with `git commit -s` and push the branch. Do not open or merge a PR, and do not change any candidate's status or any Z2 ruling text. Report the commands' output.

### WL-1130-C3 — Resource Miner Scan writes snapshots through a PR (blocked on D5)
- **Why:** `resource-miner-scan.yml:81` pushes to protected `main` and is rejected on every run. **Effort:** M.
- **Acceptance:** the scheduled run ends green. Snapshot changes arrive as one rolling bot PR, not as a push.
- **Prompt:**
  > In humanaios-ui/operations, change `.github/workflows/resource-miner-scan.yml` so the "Commit updated resource snapshot" step no longer runs `git push` to `main`. Write the six snapshot files to a branch `resource-miner/snapshots`, then open or update one PR from it. Copy the pattern from an existing bot-PR workflow in the repo (`admission-ruling-graph.yml` or `intent-os-reconcile.yml`). Keep the skip-when-unchanged logic. Do not touch the Railway service or anything under `humanaios-funding-pipeline/` except what the workflow writes. Update `.github/WORKFLOWS.md` and `docs/RUNNING.md` if the timer behaviour changes. Commit with `git commit -s` on a new branch and open a draft PR (molt tier 2). Never merge.

### WL-1130-C4 — Date-dependent P34-X test
- **Why:** `tests/test_p34x_metamorphic.py::TestCorpusBaseline::test_corpus_clean_examples` started failing once 2026-09-23 passed: "resolves at 2026-09-23" is now reported as a false positive. **Effort:** S.
- **Acceptance:** the test passes regardless of today's date. Extractor logic is unchanged.
- **Prompt:**
  > In humanaios-ui/operations, `tests/test_p34x_metamorphic.py::TestCorpusBaseline::test_corpus_clean_examples` fails because a "clean" corpus example ("resolves at 2026-09-23") became a past date. Find how the extractor in `p34x_temporal_extractor/` gets "now". Make the **test** pin a fixed reference date (inject or patch the clock) so the corpus stays valid. Do not change detection rules, thresholds or corpus labels. If the extractor has no way to inject a clock, stop and report instead of changing it. Commit with `git commit -s` on a new branch; open a draft PR. Never merge.

### WL-1130-C5 — Title-pasting bug in governance workflows (blocked: owner OK, governance path)
- **Why:**
  - `governance-files.yml:99` and `mesh-sync-batch.yml:40,113,119` paste the PR title into scripts, the same bug as R4.
  - `mesh-sync-batch.yml:40` also pipes an assignment into `grep`, so `DECISION_ID` is always empty.
  - `mesh-sync-batch.yml` has no `permissions:` block.
- **Effort:** S.
- **Acceptance:** actionlint shows no `[expression]` findings. Behaviour is unchanged apart from the decision-ID fix, which is listed separately.
- **Prompt:**
  > In humanaios-ui/operations, in `.github/workflows/governance-files.yml` and `.github/workflows/mesh-sync-batch.yml`, stop interpolating `${{ github.event.pull_request.title }}` inside `run:` or `script:` blocks. Pass it via `env:` and read it from the environment, as on branch `overnight/workflow-pr-title-quoting`. Add `permissions: contents: read` (plus only what each job needs) to mesh-sync-batch. In a **separate commit**, fix line 40 (`DECISION_ID="..." | grep ...` never sets DECISION_ID) and explain the behaviour change in the PR body. These are governance-path workflows: open a draft PR, molt tier 2, `git commit -s`. Never merge.

### WL-1130-C6 — PR-Agent run ceiling gaps (blocked on D1)
- **Why:**
  - The gate counts only `success` and `failure` runs. A run that times out after calling the model isn't counted.
  - `startsWith('/review')` also matches `/reviewed`.
  - PR-Agent accepts `--key=value` overrides in the comment. Whether `config.max_model_tokens` can be raised that way is not checked.
- **Effort:** S–M.
- **Acceptance:** tests or a dry-run show cancelled and timed-out runs that passed the gate are counted, only an exact `/review` (optionally followed by a space) triggers a run, and comment overrides of model or token settings are refused or documented.
- **Prompt:**
  > In humanaios-ui/operations, harden `.github/workflows/pr-agent-review.yml` without changing its purpose, model, cap (50/month shared), off-date, or Azure settings. (1) Count runs with conclusion `timed_out` and `cancelled`-after-start toward the monthly ceiling (fail closed if unsure). (2) Trigger only when the comment is exactly `/review` or starts with `/review ` (space). (3) Check PR-Agent 0.50.0's handling of CLI-style overrides in comments. If `config.*` or `openai.*` can be overridden from a comment, refuse comments with `--` arguments. Make no model calls while testing. Update the header comment and `docs/RUNNING.md`. `git commit -s`, new branch, draft PR, molt tier 2. Never merge. Needs Night's go-ahead (D1) before opening.

---

## For Night / Z2

### WL-1130-N1 — P7 ruling vs GOVERNANCE.md P7 text (**for ChatGPT review**)
- **Plain words:** Night ruled on 2026-11-29 (Q-PR-AGENT-REVIEWER-01 item 3) that "a PR review comment is not Z1 work product under P7". GOVERNANCE.md P7 is still worded at v6.1, "held per S-052126-02 Z2 ratification", and says nothing about review comments. A Z2 ruling now interprets a Z1 document that hasn't changed.
- **Evidence:** `GOVERNANCE.md:187`, `GOVERNANCE.md:301`; `z1-inbox/2026-11-29/Q-PR-AGENT-REVIEWER-01.md:21,37`.
- **Decision matrix:**

| Option | Effect | Risk | Who |
|---|---|---|---|
| 1. Leave P7 text; the ruling stands as an interpretation in z1-inbox | no doc change | readers of GOVERNANCE.md miss it | Night |
| 2. Add a one-line pointer under P7 to the ruling (no wording change) | discoverable | touches a controlled doc; needs Z2 PR | Claude drafts, Night ratifies |
| 3. Amend P7 wording to cover review comments | explicit | reopens the S-052126-02 hold | Z2 full review |
| 4. Treat the ruling as limited to PR-Agent only | narrow | other bots unclear | Night |

  Default: HOLD (option 1 in effect until ruled). **Acceptance:** ChatGPT reviews this matrix; Night picks one. **Effort:** S.

### WL-1130-N2 — #1414 Tier 2 paperwork
- **Plain words:** a workflow under `.github/workflows/` is Tier 2 (registry entry plus ADV run, per the PR template). #1414 merged without either.
- **Acceptance:** Night requires them (Claude Code writes them) or waives them in writing. **Effort:** S / M.

### WL-1130-N3 — Guard cites a Z2 ruling that is not on `main`
- **Plain words:** on branch `z1/reopen-merge-ratified-open-items`, the workflow comment cites "Z2, 2026-11-28, Q-MERGE-NEEDS-CLOSED-CHECKLIST-01". That candidate file exists only on the branch and isn't in `main`'s index.
- **Acceptance:** Night confirms whether that ruling was made. If not, the comment is reworded before the branch lands. **Effort:** S.

### WL-1130-N4 — Sign-off (DCO) asked for, not enforced
- **Plain words:** only 13 of 104 open PRs have every commit signed off. #1414's commits had none. No required check looks at sign-off.
- **Acceptance:** Night decides whether to require it (a DCO check made required) or drop the expectation. **Effort:** S.

---

## Agent collaboration: four failing jobs and #1414 conflicts (Night approved the direction, 2026-11-29 9:22 PM CT)

Night approved the direction. Every fix below is still agent-proposed and lands only by Night's merge. The order for every PR is: builder → reviewer (a different agent) → `/coordinator admit <sha>` if used → `/review` **last** (the agent terminus marker) → Night reviews and merges. Any agent commit or comment after `/review` voids the terminus, and a new `/review` is needed.

### WL-1130-K1 — `scorecard-security` red on every push
- **Plain words:** OpenSSF Scorecard runs on every merge to `main` (16 times on Nov 29). It hits GitHub's API rate limit, waits 10 minutes, then fails with "401 Bad credentials". The weekly schedule alone is what Scorecard needs.
- **Evidence:** run 46328517846; `.github/workflows/scorecard.yml:7-12`.
- **Acceptance:** the next scheduled run is green, and no scorecard runs on push.
- **Constraints:** do not add a token secret. Tier 2 (workflow change).
- **Effort:** S.
- **Claude Code prompt:**
  > In humanaios-ui/operations, `.github/workflows/scorecard.yml` fails on every push to `main`: the API rate limit, a 10-minute wait, then `401 Bad credentials` (see run 46328517846). Remove the `push:` trigger and keep the weekly `schedule` plus a `workflow_dispatch`. Do not add or change secrets or tokens. Regenerate `.github/WORKFLOWS.md` with `python3 tools/render_workflow_inventory.py --write`. If the 401 also happens on a scheduled run, report it instead of changing auth. `git commit -s` on a new branch, then open a PR with the repo template (molt tier 2). Ask CodeRabbit to review. Post `/review` last. Never merge.

### WL-1130-K2 — `Resource Miner Scan` pushes to protected `main`
- Same as C3. Use the C3 prompt.
- **Acceptance:** the scheduled run is green, and snapshot changes arrive as one rolling bot PR.
- **Effort:** M.

### WL-1130-K3 — `ci-predict-consolidate` stopped by a stale branch
- **Plain words:** the job refuses to run while `ci-predict-consolidate/rolling` exists. That branch has 0 commits not on `main`, and its last commit is 2026-10-21. Q-AGENT-WORKFLOWS-01 W3(c) already planned deleting it.
- **Acceptance:** the branch is deleted on Night's yes (one click in GitHub, or an agent told "yes, delete it"), and the next scheduled run is green.
- **Constraints:** deleting a branch needs the owner's explicit yes. Agents do not delete it on their own.
- **Effort:** S.
- **Claude Code prompt (only after Night's yes):**
  > In humanaios-ui/operations, Night has said yes to deleting branch `ci-predict-consolidate/rolling`. First confirm it has 0 commits not on `main` (`git rev-list --count origin/main..origin/ci-predict-consolidate/rolling` must print 0). If it does not, stop and report. Then delete only that branch and re-run `ci-predict-consolidate` once with workflow_dispatch. Report the run result. Touch nothing else.

### WL-1130-K4 — `coordinator-admission-sweep` runs out of API quota
- **Plain words:** on Nov 29 the sweep failed with "API rate limit exceeded for installation" (5000 of 5000 used). Comment-triggered workflows burn quota (`docs/CI_TRIAGE_2026-11.md`).
- **Acceptance:** a read-only report: which workflows use the most API calls per hour, plus one or two proposed cuts. No change to coordinator paths without Night's yes. Feed the result into the admission-gate discussion (K7).
- **Effort:** M.
- **Claude Code prompt:**
  > In humanaios-ui/operations, `coordinator-admission-sweep` failed on 2026-11-29 (run 46306817071) because the Actions installation token used 5000 of 5000 API calls in an hour. Read-only: list the workflows that call the GitHub API (gh api, actions/github-script, octokit), estimate calls per run and runs per hour from the last 24 hours of the Actions run list, and rank them. Propose up to three cuts. Prefer ones that touch no control-plane path (see `REPOSITORY_COORDINATOR_POLICY.json` `control_plane.paths`). Write the result as a reply in the admission-gate discussion draft or as `docs/CI_API_QUOTA_2026-11.md` on a new branch. `git commit -s`, then a draft PR. Change no workflow in this task. Never merge.

### WL-1130-K5 — #1414 conflicts (steward)
Order to land, each by Night's merge:
1. **Rulings record:** `overnight/night-rulings-2026-11-29`.
2. **Revert:** `overnight/revert-1414`.
   - Removes `pr-agent-review.yml`, including #1457's shared-cap edits that depend on it, and `infra/pr-agent-reviewer-setup.sh`.
   - Updates the RUNNING.md PR-Agent row and regenerates WORKFLOWS.md.
   - Keeps the Q-PR-AGENT-REVIEWER-01 record.
3. **Re-land:** `overnight/reland-pr-agent`, after K6 is built on top of it and its Tier 2 items are done or waived.

Conflicts to expect:
- **Rulings vs re-land.** Both add a row at the top of `z1-inbox/INDEX.yaml` and change the candidate count. After the first one merges, merge `main` into the other, keep both rows, and regenerate `Z1_INBOX_INDEX.md` with `python3 .z1-control/render.py`.
- **#1455 (PR-Agent receipts).** It merged at 9:27 PM CT, after Night's ruling, and only works with the workflow. The revert branch was rebuilt on top of it and removes it too: the receipt tool, its tests, and its manifest and baseline entries. The re-land restores it unchanged, together with the terminus step. Nothing is left to rebase.
- **Reconcile PRs #1390, #1412, #1417, #1420.** All conflict with `main`. Only #1420 is a superset of #1417 and #1412. None records Q-PR-AGENT-REVIEWER-01. Closing any of them needs the owner's yes.
- **Website copy in `lasting-light-ai`.** Its shared ceiling counts runs of `operations`' `pr-agent-review.yml`. After the revert that file is gone. A lookup failure makes the website copy fail closed, so it stops reviewing.
  - Grok-HAIOS checks, read-only, after the revert merges whether the API still answers for the deleted workflow.
  - If it doesn't, the website copy needs a one-line change in that repo (Night's call), or it waits for the re-land.

**Acceptance:**
- The revert merges with green required checks.
- The re-land carries every Q-PR-AGENT-RELAND-01 item.
- #1455's receipts are restored on the re-land (done on the branch; needs review).

**Effort:** M.

### WL-1130-K6 — After-terminus check and reviewer's-word check
- **Plain words:** the two report-only checks the re-land needs. One warns when an agent commits or comments after `/review`. The other warns when a PR's reviewer's word names PR-Agent (Night's item 2: no).
- **Acceptance:**
  - Both checks are report-only, with unit tests.
  - They are added to the re-land branch via PR.
  - Grok-HAIOS red-teams them before Night's merge.
- **Effort:** M.
- **Claude Code prompt:**
  > In humanaios-ui/operations, branch from `overnight/reland-pr-agent` (read `z1-inbox/2026-11-29/Q-PR-AGENT-RELAND-01.md` first). Build two **report-only** checks in one new workflow `agent-terminus-guard.yml` with logic in `tools/agent_terminus_guard_v0_1.py` and tests in `tools/tests/`.
  > (1) After-terminus: on `pull_request` (synchronize) and `issue_comment` (created), find the latest PR comment that is exactly `/review` or starts with `/review ` from an OWNER, MEMBER or COLLABORATOR. If any commit was pushed after it, or any comment by a bot or a known agent account was posted after it (except PR-Agent's reply to that `/review`), write a warning to the job summary: "terminus voided: post /review again before merge". Exit 0.
  > (2) Reviewer's word: read the PR body as data through an env var or the API, never pasted into a script. If the "Safe to merge (reviewer's word)" line names PR-Agent, GPT, Azure or github-actions[bot] as the reviewer, warn: "PR-Agent is advisory only (Night, Q-PR-AGENT-REVIEWER-01 item 2: no)". Exit 0.
  > Permissions: contents read, pull-requests read. No model calls. No changes to coordinator, admission or governance files. Add `--enforce` (exit 1) but leave it off. Regenerate `.github/WORKFLOWS.md`. Commit with `git commit -s`. Open a draft PR **into `overnight/reland-pr-agent`**, molt tier 2. Ask Grok-HAIOS for a red-team. Post `/review` last. Never merge.

### WL-1130-K7 — Admission-gate discussion
- **Plain words:** Night asked whether the admission gate still has a function and invited every agent to weigh in. The discussion body is ready at `discussions/admission-gate.md`, with evidence, questions, a directions table and one response template per agent.
- **Acceptance:**
  - Each agent posts one answer using the template. The owner relays answers from agents that cannot post.
  - ChatGPT writes a one-page summary that keeps the disagreements.
  - Night rules, and the ruling is recorded as a z1-inbox candidate.
- **Constraints:** only Night decides. No gate, policy or branch-protection change before the ruling.
- **Effort:** S per agent.

---

## Grok-HAIOS (steward)

- **WL-1130-G1 — Red-team #1455 (PR-Agent receipts), now on the re-land branch.** It merged 9:27 PM CT Nov 29. It touches `.github/` and `.tool-control/` across 15 commits, none signed off, and it is admitted. Acceptance: a written red-team note for the owner to approve before posting. Constraints: no comments without the owner's yes. Effort: M.
- **WL-1130-G2 — Re-run this review after D1–D5 are decided.** Acceptance: a new dated worklist folder. Effort: M.

---

## FYI (no action needed)

- **F1 — Open PRs:**
  - 104 open: 41 drafts, 30 conflict with `main` (21 of them non-draft), and 31 opened in October or earlier.
  - 9 dependabot PRs: #852, #1059–1061, #1139–1140, #1197–1199.
  - #1408 has no net change from `main`.
  - Full table: `FINDINGS.md` §3.
- **F2 — actionlint 1.7.12:**
  - 4 `concurrency.queue` errors in `repository-admission-gate.yml` are false positives. `queue: max` is a real GitHub key, added 2026-05-07, which actionlint doesn't know yet.
  - 99 shellcheck notes, mostly SC2086 (unquoted variables), are style only.
- **F3 — CI noise:** the API quota ran out on Nov 29 (see D5). `docs/CI_TRIAGE_2026-11.md` already covers the comment-triggered workflows.
- **F4 — Branch sprawl:** 1,106 remote branches, including 39 `ci-predict-consolidate/*` and 23 `intent-os/reconcile-*`. Deleting any needs the owner's yes.
- **F5 — Metaculus:** auto-deploy is paused. Each manual deploy runs one practice backtest (cap $2, posts nothing), per RUNNING.md.
- **F6 — Remaining broken links (not changed, governance/archival pages):**
  - `docs/CLAUDE.md:38-41`
  - `docs/CHARTER.md:42`
  - `SEED-PUBLICATION-SUMMARY.md:355`
  - `PARTICIPATE.md:44` (a GitHub-relative issue link, probably fine on github.com)
  - `docs/SITE_GENERATION.md:102`
- **F7 — Name errors left alone:**
  - `acat/api/routes/humility_audit_router.py:104` (missing `import math`; the file is orphaned but in the deploy tree)
  - `tools/app_mapping_tool.py:690` (unreachable code)
  - `tools/acat_document_analyzer_v1_2_ARCHIVED_2026-07-16.py` (archived, doesn't parse)
- **F8 — Repo self-checks:**
  - `.z1-control/validate.py`: OK (143 candidates, 5 awaiting Z2, 4 advisory falsifier waivers for Z2).
  - `tools/repo_health.py`: 100/100.
  - Full pytest: 2239 passed, 5 failed, 3 collection errors. R1 fixes 4 failures and 1 collection error, C4 covers the 5th failure, and the other 2 errors need optional `inspect_ai`.

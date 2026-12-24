# What uses the GitHub API quota (2026-11-29)

**Status:** PROPOSED · read-only analysis · AUTHORITY_EFFECT: NONE · Only Night ratifies.

**In plain words**
1. The repository's robots share one budget of 5,000 GitHub requests per hour. On 29 Nov the budget ran out at 20:30 UTC, so the scheduled admission sweep failed on its second request.
2. One robot, `repository-coordinator`, spends about 315 requests every time anyone pushes to any open PR, because it re-reads every open PR in full. It ran about 19 times in that hour, roughly 6,000 requests on its own (estimate).
3. The fix that saves the most is inside a control-plane file, so it needs Night's ratification. Two smaller fixes (one change in how agents work, one change to the sweep) touch no control-plane file.

## Facts read from GitHub (not estimates)

- Failed run 46306817071 (`coordinator-admission-sweep`, schedule): started 2026-11-29T20:29:54Z. It failed at 20:30:02 on `GET git/commits/...` with `403 API rate limit exceeded for installation`, `x-ratelimit-limit: 5000`, `x-ratelimit-remaining: 0`, reset 20:48:48Z. So the exhausted window began about 19:48:48Z (41 minutes).
- At least one `repository-coordinator` run in the same window failed with the same rate-limit error, so the coordinator was hitting the limit too.
- `repository-coordinator` ran 232 times on 29 Nov (all events).
- Open PRs at the time of this read: 114 (64 ready, 50 draft; 9 by dependabot, which the policy marks as maintenance). That leaves 55 ready non-maintenance PRs and 50 non-maintenance drafts. State branch: 4 admitted PRs, 5 admitted issues.
- Coordinator runs in the 41-minute window, by branch: `pr-agent-independent-reviewer` 5, `claude/azure-study-runs` 5, `main` (push) 3, `admission-graph/refresh-*` 3 (actor github-actions[bot]), `claude/z2-page-no-due-dates` 2, `claude/running-acat-r-twin-live` 1.

## Ranked table: hour 19:29:54–20:29:54 UTC (the hour before the failure)

Runs counted exclude `skipped` runs. "Est." means estimated from reading the workflow code, not measured.

| # | Workflow | Trigger in that hour | Est. calls/run | Runs in hour | Est. calls/hour | Control-plane | How estimated |
|---|---|---|---|---|---|---|---|
| 1 | repository-coordinator | pull_request (16), push to main (3) | ~315 | 19 | **~6,000** | **yes** | 3 tree/commit + 2 PR-list pages + ~3 state/policy reads; then per ready non-maintenance PR: `pulls.get` + files + reviews + comments (55 × 4 = 220); per draft: files (50); ~7 closing-ref issues; ~25 "PR #n" refs; 2 for comment upsert |
| 2 | repository-admission-gate | pull_request_target (20), pull_request_review (4), issue_comment `/coordinator` (4) | ~20 (~10 for comments) | 28 | ~520 | **yes** | reconcile job: 1 `gh api` per admitted PR (4); gate job: branch + ~2 state reads + 2 PR-list pages + files/reviews for target + files for 4 admitted + ~1 issue + receipt comment. Already de-fanned on 2026-10-21 |
| 3 | coordinator-admission-sweep | schedule (every 6 h) | ~180 | 1 | ~180 when it runs (~30/h averaged) | no | 6 setup reads + per ready non-maintenance PR: get + files + reviews (55 × 3) + ~7 refs + dispatch. It is the victim, not the cause |
| 4 | molt-tier-check | pull_request | ~5 | 17 | ~85 | no | files list + comment list ×2 + create/update comment |
| 5 | on-track-reflex-observe | pull_request / issues | ~4 | 21 | ~85 | no | up to 3 pages of open issues (`--max-pages 3`) + 1 anchor issue |
| 6 | ci-predict-pin | pull_request | ~5 | 14 | ~70 | no | 2 contents reads + 1 commit + comment |
| 7 | ci-predict-resolve | check_suite completed | ~5 | 11 | ~55 | no | comments list + check-runs + comment |
| 8 | security-gates (gitleaks) | pull_request / push | ~2 | 17 | ~35 | no | gitleaks-action lists PR commits |
| 9 | intent-os-refresh, intent-os-reconcile, admission-ruling-graph, receipt reconciliation | push to main | ~1–3 REST each | 10 | ~20 | no | mostly `gh pr`/`gh issue` commands, which use GraphQL (a separate budget) |
| — | PR challenge dialogue router, copilot-base-guard, PR-Agent review | issue_comment / pull_request_target | 0 | all skipped | 0 | no | job `if:` filters skipped every run in that hour |

**Estimated total for the hour: ~7,000 requests against a 5,000 budget. The coordinator is about 85% of it.**

Workflows started by events (each push or comment can start them again): rows 1, 2, 4–8 start on `pull_request`/`pull_request_target`/`check_suite`. Row 2 also starts on `issue_comment` and `pull_request_review`, and it posts a receipt comment. The coordinator upserts one comment per run (an edit, which does not restart it).

Control-plane paths (from `REPOSITORY_COORDINATOR_POLICY.json` `control_plane.paths`) include `.github/workflows/repository-coordinator.yml` and `.github/workflows/repository-admission-gate.yml`. `coordinator-admission-sweep.yml` is **not** a control-plane path.

## Proposed cuts (max 3)

**Cut 1. Scope the coordinator's per-PR fan-out (control-plane, so Night decides).**
In `repository-coordinator.yml`, fetch files, reviews and comments only for the PR that triggered the run, plus admitted PRs. Use the PR-list payload for everyone else. This is the same fix the admission gate received on 2026-10-21 after the same 403 (runs 39693376011 and others, cited in that file's comments). A smaller alternative is to skip the snapshot on draft-only `synchronize` events.
*Expected saving (estimate):* ~315 → ~30 calls per run, about 5,000 calls per hour at 29-Nov volume. That alone brings the hour under budget. *Cost:* the advisory index loses full file and review detail for non-target PRs, and the coordinator's own tests would need updating. It touches a control-plane path, so the PR needs admission and ratification.

**Cut 2. Batch agent pushes to open PRs (process only, no file touched).**
Two branches took 10 of the 18 coordinator runs in the 41-minute window, at 5 pushes each. Every push to a ready or draft PR costs about 355 calls across rows 1, 2 and 4–8. If agents commit locally and push once per work unit, or keep a branch unpushed until it is ready for a PR, those calls go away.
*Expected saving (estimate):* ~355 calls per avoided push. Going from 5 pushes to 1 on those two branches saves about 2,800 calls in that window. *Cost:* CI feedback arrives later in the session.

**Cut 3. Make the sweep check the budget before it spends any (not control-plane).**
In `coordinator-admission-sweep.yml`, call `GET /rate_limit` first. That call does not count against the budget. If fewer than ~400 requests remain, skip the run with a notice, or wait until the reset time and retry once. Optionally, move the cron away from peak agent hours.
*Expected saving:* none on the quota. It stops the 6-hourly sweep from failing on someone else's spending, and it keeps its own ~180 calls out of an already exhausted window.

## Limits of this estimate

- Calls per run are read from code, not measured. GitHub does not report per-workflow API use. Pagination, retries (`withBackoff`), cancelled runs (`cancel-in-progress`) and runs that died at the limit all move the real numbers.
- The open-PR count (114) was read on 2026-11-30, not at 19:30 on 29 Nov. The coordinator estimate scales almost linearly with ready and draft PR counts.
- The Actions runs listing caps at 1,000 results per query. The hour was queried separately (328 runs). The full-day counts above it are partial.
- `gh pr`/`gh issue` commands use GraphQL, which has its own budget, so they are counted as about 0 REST calls here.
- Three coordinator runs on `admission-graph/refresh-*` branches show actor github-actions[bot], although `admission-ruling-graph.yml` states that PRs opened with the repository token start no PR workflows. Why they ran is not confirmed. If they come from that workflow, each main push adds about 355 more calls.
- The quota is shared with anything else using this repository's installation token. Nothing outside the listed workflows was examined.

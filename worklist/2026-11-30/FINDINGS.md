# Findings — overnight review, 2026-11-30

**Status:** PROPOSED · **AUTHORITY_EFFECT: NONE** · **Only Night ratifies.** These are one evaluator's findings (Grok-HAIOS). Treat them as evidence to check, not as ground truth. Contradictions are recorded, not resolved. Unknowns default to HOLD.
**Snapshot:** `main` at `a0109034` (Merge #1472, 2026-11-29 18:58 CT). The GitHub API was read between 20:57 and 22:00 CT. Times are Central (CT) unless marked UTC.
**Method:**
- Fresh clone.
- `.z1-control/validate.py` and `tools/repo_health.py`.
- Full `pytest` over `tests/`, `tools/tests/` and root `test_*.py`.
- `ruff` (syntax and undefined names only).
- `actionlint` 1.7.12 with shellcheck.
- A relative-link check over 404 Markdown files.
- A local trial merge of every open PR head (`git merge-tree`).
- The public REST API for branch protection, PR lists and workflow runs; the GitHub connector (read-only) for failed-job logs.
- No model calls, no spending, no GitHub writes except 5 `overnight/*` branches.

---

## 1. PR #1414 after merge (PR-Agent reviewer)

**State at merge (2026-11-29 14:25 CT, merge `8e46ddfc`):**
- Z2 box ticked. Night's ruling is recorded verbatim in the candidate file: "Yes 1, 3, 4; 2 no", 13:58 CT.
- Admission box unticked, and no ADMIT for #1414 on the `repository-coordinator-state` branch.
- The last posted reviewer's word was the steward's HOLD re-review.
- 0 of the commits were signed off.

**What landed (7 files, +243/−7):**
- `.github/workflows/pr-agent-review.yml` (new; `issue_comment` trigger)
- `infra/pr-agent-reviewer-setup.sh` (new; run by Night in Azure Cloud Shell)
- `z1-inbox/2026-11-29/Q-PR-AGENT-REVIEWER-01.md`, `z1-inbox/INDEX.yaml`, `Z1_INBOX_INDEX.md`
- `docs/RUNNING.md` row, `.github/WORKFLOWS.md` row

**After #1414:**
- #1457 (merged 17:03 CT, admitted) made the 50-run monthly ceiling shared with a copy in `humanaios-ui/lasting-light-ai` (`pr-agent-review.yml:64`, `:86-88`), and made lookups fail closed.
- #1455 (open, admitted) adds run receipts.
- #1468 (open) raises the Azure cap to $1,500.

**Is rejected item 2 ("PR-Agent counts as reviewer's word") live in code?** Not found in code.
- PR-Agent posts as `github-actions[bot]`.
- Admission state can only be changed by `humanaios-ui` (`REPOSITORY_COORDINATOR_POLICY.json` → `state.authorized_mutators`). Evaluation admission needs "an APPROVED review by an authorized actor" (policy notes).
- The reviewer's-word line is free text in the PR body.
- Merged PRs checked after #1414 used CodeRabbit-pending (#1446) or a Claude subagent (#1463), not PR-Agent.
- Gap: no check stops someone from writing "reviewer: PR-Agent". Item 2 is enforced by practice only.

**Ceiling logic (`pr-agent-review.yml:59-95`):**
- Counts runs with `status=success` and `status=failure` in both repos since the 1st of the month (UTC).
- Not counted: `timed_out`, or runs cancelled after the model call. The 10-minute timeout bounds the leak.
- `startsWith(comment, '/review')` also matches `/reviewed`, `/review-foo`.
- PR-Agent accepts CLI-style overrides in comments. Whether `config.max_model_tokens` can be raised that way was not checked (no model calls made).
- Concurrency is one run at a time per repo.

**Observed runs (Actions API):**
- `operations`: 87 runs. 74 skipped (comment events that did not match), 8 success, 2 failure, 3 cancelled.
- The 3 cancelled runs were pending runs replaced in the concurrency queue, so most likely no model call.
- `lasting-light-ai`: 2 runs.
- So 10 to 12 model runs had counted toward the ceiling by about 21:00 CT on Nov 29.

**Spend exposure:**
- Bounded by 50 counted runs per calendar month, shared across both repos (November and December are separate months), the 32k input-token cap per call, and the Dec 30 off-date.
- Cost per review is unverified. RUNNING.md says "estimate under $0.30 a review, price not confirmed".
- The $25 Azure budget is an email alert, not a stop.

**Identity risk:**
- The owner's login (`humanaios-ui`) is also the login of agent connectors. Any agent that posts `/review` through a connector passes the OWNER check and spends credit.
- Agents should be told not to post `/review`.

**Index record:**
- `z1-inbox/INDEX.yaml:13` still shows `status: awaiting_z2` for Q-PR-AGENT-REVIEWER-01.
- The candidate file says "merging PR #1414 records the ruling", but no open `intent-os/reconcile-*` PR mentions it.

**Options:** decision matrix in WORKLIST WL-1130-D1.

## 2. Merges with unticked items / no admission

**Required checks on `main`** (public `branches/main` endpoint): `guard` (No-op PR guard: fails only if the PR changes 0 files), `Secret scanning (gitleaks)`, `Python dependency vulnerability scan`.
- Rulesets: deletion, non-fast-forward, Copilot review settings.
- Not required: `Repository admission/backpressure gate`, `z2_ratification_gate`, molt or document-control gates.
- `.github/workflows/repository-admission-gate.yml:4` describes itself as "Required check".

**Nov 29 (CT) merges, 35 PRs** (from the 100 most recently updated closed PRs, so this may undercount):
- 25 had the template's Admission box unticked, 1 ticked, 9 without the box.
- 21 have no ADMIT or ACK on the coordinator state branch since Nov 15: #1166, #1400, #1406, #1410, #1414, #1415, #1416, #1421, #1428, #1432, #1436, #1437, #1441, #1446, #1447, #1451, #1456, #1458, #1462 (bot), #1469, #1472.
- Admitted and merged: #1393, #1401, #1422, #1430, #1431, #1442, #1449, #1457, #1459, #1463, #1465, plus 3 earlier admits.

**Contradiction (kept):**
- CONTRIBUTING.md:35 says admission "is routing only: it is not code approval and not merge authority". `REPOSITORY_COORDINATOR_POLICY.json` notes say the same.
- The PR template says "The admission gate itself is red until that line is pasted". The steward's operating rule is not to treat a merge as ready while Z2 checklist items are unticked.
- Whether admission is a merge prerequisite is therefore a Z2 question, not something to settle by reading.

**Existing guard work, branch `z1/reopen-merge-ratified-open-items`:**
- `tools/intent_os_reconcile_v1_0.py` 1.2.0 holds back the signature of a candidate whose `## Z2 Review Checklist` has unticked items.
- `z2_ratification_gate.yml` gains a self-test and an "Open-checklist guard" step. It errors only when a PR flips a candidate to `ratified` with items open.
- Scope: z1-inbox candidates only. It does not cover the PR-body Admission box or a missing ADMIT.
- It sits in `z2_ratification_gate`, which is not a required check.
- The branch is 191 commits behind `main`. A trial merge conflicts in `Z1_INBOX_INDEX.md` and `z1-inbox/INDEX.yaml`.
- The workflow comment cites "Z2, 2026-11-28, Q-MERGE-NEEDS-CLOSED-CHECKLIST-01", but that candidate exists only on the branch (WL-1130-N3).

**What would block it:** see WL-1130-D2 options a–d. Only a required status check, or Night's own discipline, can stop a merge. A non-required workflow only reports.

## 3. Open-PR triage snapshot (104 open)

**Totals:**
- 41 drafts.
- 30 conflict with `main` (21 non-draft). The non-draft conflicts are #1420, #1417, #1412, #1395, #1392, #1390, #1306, #1212, #1198, #1197, #1195, #1083, #1066, #1061, #1059, #1035, #1006, #905, #900, #819, #763.
- 31 opened in October or earlier.

**By author:** owner login 87, dependabot 9, github-actions 5, an outside contributor 2, Copilot 1.

**Housekeeping:**
- Reconcile PRs #1390, #1412, #1417 and #1420 all conflict. #1420's set of Q-ids contains #1417's and #1412's.
- No reconcile PR records Q-PR-AGENT-REVIEWER-01.
- 13 of 104 PRs have every commit signed off.
- 27 PRs touch `.github/` (Tier 2 by template).

**Reading the table below:**
- `behind main` = commits on `main` not in the PR.
- `conflicts` = local `git merge-tree` trial merge.
- `Admission box` = the template checkbox state in the PR body (`-` = no box).

| PR | draft | author | opened | behind main | conflicts | files | signed-off commits | Admission box | title |
|---|---|---|---|---|---|---|---|---|---|
| #1474 | yes | humanaios-ui | 2026-11-30 | 0 | no | 9 | 0/20 | - | INTENT-OS E0: project top-three priority reviews with evidence gaps |
| #1473 | yes | github-actions[bot] | 2026-11-30 | 0 | no | 1 | 0/1 | - | admission-graph/refresh-a01090340fc4: refresh the admission graph page |
| #1468 | no | humanaios-ui | 2026-11-30 | 0 | no | 3 | 0/4 | UNTICKED | Azure cap is $1,500: running list and button text |
| #1455 | no | humanaios-ui | 2026-11-29 | 0 | no | 7 | 0/15 | UNTICKED | PR-Agent reviewer: receipt proving which run, PR version and model wrote each re |
| #1443 | no | humanaios-ui | 2026-11-29 | 38 | no | 12 | 0/25 | UNTICKED | Claude/terrifying knowledge graph sk2sp2 |
| #1420 | no | github-actions[bot] | 2026-11-29 | 170 | yes | 3 | 0/1 | - | intent-os: reconcile ratifications |
| #1417 | no | github-actions[bot] | 2026-11-29 | 177 | yes | 3 | 0/1 | - | intent-os: reconcile ratifications |
| #1412 | no | github-actions[bot] | 2026-11-29 | 189 | yes | 3 | 0/1 | - | intent-os: reconcile ratifications |
| #1408 | no | humanaios-ui | 2026-11-28 | 191 | no | 0 | 0/1 | - | Block RWF-E4.1 pending admission and private evidence storage |
| #1405 | no | humanaios-ui | 2026-11-28 | 38 | no | 2 | 0/6 | UNTICKED | registered: IC-068 candidate — public is not permission (license slip) |
| #1404 | no | humanaios-ui | 2026-11-28 | 170 | no | 2 | 0/4 | UNTICKED | PRGC: report-only Autonomy and Power scorer (rule v0.1, sections 5-6) |
| #1403 | no | humanaios-ui | 2026-11-28 | 186 | no | 1 | 0/4 | UNTICKED | PRGC P3: scoring rule v0.1 for truth, harm, humility, autonomy, power |
| #1395 | no | humanaios-ui | 2026-11-28 | 196 | yes | 2 | 1/1 | - | z1: index Q-TEMPORAL-DISSOLUTION-01 (intent-graph W6) |
| #1392 | no | humanaios-ui | 2026-11-28 | 170 | yes | 9 | 0/3 | - | Harden and condense the intent graph |
| #1390 | no | github-actions[bot] | 2026-11-28 | 196 | yes | 3 | 0/1 | - | intent-os: reconcile ratifications |
| #1386 | no | humanaios-ui | 2026-11-28 | 186 | no | 1 | 0/5 | - | RUNNING.md: add Meridian corpus build job |
| #1383 | no | humanaios-ui | 2026-11-28 | 204 | no | 3 | 0/4 | - | SMAG: stop counting red admission checks against an author's prediction |
| #1380 | no | humanaios-ui | 2026-11-28 | 199 | no | 9 | 0/6 | - | [Z1] BOT-REVIEW-CALIBRATION-E0: past bot reviews vs SMAG predictions (read-only) |
| #1333 | no | humanaios-ui | 2026-11-26 | 242 | no | 3 | 0/4 | - | [Z1] #1329 Witness Context Integrity E0 — media, event and interpretation |
| #1330 | no | humanaios-ui | 2026-11-26 | 44 | no | 10 | 0/11 | - | [Z1] #1329 HAIOS-VIDEO-E0: reproducible scientific communication pilot |
| #1316 | yes | humanaios-ui | 2026-11-25 | 330 | no | 22 | 0/1 | - | [Z1 DRAFT] Preserve public-interest investigation E0 baseline and prevent resear |
| #1311 | yes | humanaios-ui | 2026-11-23 | 332 | no | 7 | 0/7 | - | [Z1 DRAFT] GPCS-001 ChatGPT historical contribution review packet (sanitized E0) |
| #1310 | no | humanaios-ui | 2026-11-23 | 311 | no | 9 | 0/15 | UNTICKED | Z1 proposal: KG v0.2 link completion (authority_effect NONE) |
| #1308 | no | humanaios-ui | 2026-11-22 | 332 | no | 26 | 3/8 | UNTICKED | Port #827 pilot experiment files onto current main |
| #1307 | yes | humanaios-ui | 2026-11-22 | 332 | no | 9 | 0/12 | - | [Z1 DRAFT] ACAT E0 four-role synthetic receipt and negative-control gate |
| #1306 | no | humanaios-ui | 2026-11-22 | 324 | yes | 8 | 0/5 | UNTICKED | Z1: propose Q-WITNESS-FORM-01 and Q-WITNESS-X-ACCOUNT-01 + synthetic Witness dem |
| #1303 | no | humanaios-ui | 2026-11-20 | 311 | no | 1 | 0/3 | - | z1-inbox: options for Q-ADMISSION-GRAPH-TIER2-01 (ruling step 1 of 2) |
| #1292 | no | humanaios-ui | 2026-11-20 | 614 | no | 1 | 0/1 | - | [Z1] Freeze Daily Top 10 / AEO-GEO SSOT prompt (AUTHORITY_EFFECT=NONE) |
| #1284 | yes | humanaios-ui | 2026-11-20 | 396 | no | 7 | 0/7 | UNTICKED | [Z1 DRAFT] Research: synthetic digital evolution H×T×E experiment and falsified  |
| #1281 | yes | humanaios-ui | 2026-11-20 | 400 | yes | 3 | 0/3 | - | [Z1 DRAFT] Buffer Sent + Insights E0 audit — sanitized observations and review g |
| #1278 | yes | humanaios-ui | 2026-11-20 | 328 | no | 4 | 0/12 | - | [Z1 DRAFT] Apart AI Collusion article + evidence-gated multi-agent GitHub-to-Buf |
| #1276 | yes | humanaios-ui | 2026-11-20 | 311 | no | 4 | 0/4 | - | swarm trusted host v2.1: socket cleanup after a good bind, no unlink on unknown  |
| #1271 | yes | humanaios-ui | 2026-11-19 | 439 | no | 3 | 0/4 | - | [Z1 DRAFT] E0.3 Witness bridge: relay per-request consent to MCP |
| #1270 | no | humanaios-ui | 2026-11-19 | 1427 | no | 41 | 0/116 | - | [Z1 DRAFT] Witness E2 evidence follow-up: consent gate, status guards, reversibl |
| #1258 | no | humanaios-ui | 2026-11-18 | 520 | no | 6 | 0/11 | - | [Z1 DRAFT] INTENT-OS Resource-to-Capability Graph E1 — local read-only extension |
| #1257 | no | humanaios-ui | 2026-11-18 | 520 | no | 10 | 0/10 | UNTICKED | [Z1 DRAFT] Dual-Service E0.1 corrective offline harness — independent review (#7 |
| #1239 | no | humanaios-ui | 2026-11-16 | 530 | no | 3 | 0/7 | - | [Draft E0] Offline news observations from GDELT + Miniflux fixtures (#1238) |
| #1235 | no | humanaios-ui | 2026-11-15 | 520 | no | 4 | 0/6 | - | fix(INTENT-OS): fail closed when Observatory companion JS is missing |
| #1216 | yes | humanaios-ui | 2026-11-13 | 604 | no | 3 | 0/3 | - | [Z1 DRAFT] INTENT-OS Witness dialogue — consented local-only panel and private t |
| #1212 | no | humanaios-ui | 2026-11-13 | 625 | yes | 4 | 0/2 | - | tools: add governance_blocker_conflation_check (IC-033 pattern, advisory) |
| #1210 | no | humanaios-ui | 2026-11-13 | 625 | no | 10 | 1/15 | - | research(apart-phase3): draft loaded-phrase protocol + offline rubric harness |
| #1205 | no | humanaios-ui | 2026-11-12 | 628 | no | 2 | 0/2 | - | fix(scvc): port #814 witness path hardening (double-encoding, '#', repeated '?') |
| #1199 | no | dependabot[bot] | 2026-11-12 | 638 | no | 25 | 1/1 | - | build(deps): bump the major-actions group across 1 directory with 7 updates |
| #1198 | no | dependabot[bot] | 2026-11-12 | 638 | yes | 1 | 1/1 | - | build(deps): update setuptools requirement from <85.0.0,>=84.1.0 to >=84.2.1,<85 |
| #1197 | no | dependabot[bot] | 2026-11-12 | 638 | yes | 1 | 1/1 | - | build(deps): update supabase requirement from <3.0.0,>=2.33.0 to >=2.34.1,<3.0.0 |
| #1196 | yes | humanaios-ui | 2026-11-12 | 638 | yes | 6 | 1/1 | - | draft: register grok-haios as a Z1 research participant |
| #1195 | no | humanaios-ui | 2026-11-12 | 638 | yes | 2 | 0/5 | - | registered: file IC-066/IC-067 — merge-gate enforcement gap; agent attribution + |
| #1194 | no | humanaios-ui | 2026-11-12 | 638 | no | 7 | 1/7 | - | #1174 supporting work: red-team audit, break-even table, paper-only ledger gatew |
| #1191 | no | humanaios-ui | 2026-11-11 | 242 | no | 3 | 0/14 | - | Adapt Meta-SMAG tool to use GitHub REST API |
| #1188 | yes | humanaios-ui | 2026-11-11 | 638 | yes | 8 | 1/2 | - | draft: Z2 signature tooling and ratification ledger, split from #990 |
| #1187 | no | humanaios-ui | 2026-11-11 | 642 | no | 6 | 1/1 | - | feat: Terrifying Knowledge Graph prototype and findings, split from #990 |
| #1182 | no | humanaios-ui | 2026-11-11 | 665 | no | 1 | 1/1 | - | ci: weekly stale sweep that does not close human pull requests |
| #1181 | no | humanaios-ui | 2026-11-11 | 665 | no | 1 | 1/1 | - | ci: auto-label pull requests from title, author, and conflicts |
| #1180 | no | humanaios-ui | 2026-11-11 | 665 | no | 1 | 1/1 | - | ci: check draft titles, auto-merge, and the dirty-PR SLA |
| #1179 | no | humanaios-ui | 2026-11-11 | 665 | no | 1 | 1/1 | - | ci(smag): reuse one rolling consolidation pull request |
| #1177 | yes | humanaios-ui | 2026-11-11 | 638 | no | 3 | 0/8 | - | [Z1 DRAFT] INTENT-OS E0.3 ↔ Unit Zero v0.2 offline contract regressions |
| #1171 | yes | humanaios-ui | 2026-11-10 | 683 | no | 1 | 0/1 | - | Z1 proposal: AEO/GEO E0 runbook (HAIOS-MM-ACAT-002) — PROPOSED, AUTHORITY_EFFECT |
| #1170 | yes | humanaios-ui | 2026-11-10 | 671 | no | 1 | 0/1 | - | [Z1 Research] Witness Buffer P1-B1 — pin independently recomputed Gmail MIME has |
| #1167 | yes | humanaios-ui | 2026-11-09 | 24 | no | 12 | 0/17 | - | Add research hub: MCP router, shared graph proposals, read-only datasets |
| #1159 | no | humanaios-ui | 2026-11-09 | 805 | no | 507 | 13/68 | - | [Research] V0.3 shared-error calibration + semantic talk monitor (offline, revie |
| #1157 | yes | humanaios-ui | 2026-11-08 | 683 | yes | 6 | 0/9 | - | [Z1] Combined Gmail Need Graph + ACAT-R source-hold repairs — exact-head validat |
| #1155 | yes | humanaios-ui | 2026-11-07 | 683 | no | 5 | 0/7 | - | [Z1][INTENT-OS] Read-only opportunity progress sensor and Apart deadline gates ( |
| #1140 | no | dependabot[bot] | 2026-11-05 | 723 | no | 1 | 1/1 | - | build(deps): update bibtexparser requirement from <2,>=1.4 to >=2.1.0,<3 in /orc |
| #1139 | no | dependabot[bot] | 2026-11-05 | 723 | no | 1 | 1/1 | - | build(deps): bump python from 3.14-slim to 3.15-slim |
| #1137 | yes | humanaios-ui | 2026-11-05 | 725 | no | 3 | 0/3 | - | E0: propose public evidence discovery links for existing PERs (read-only) |
| #1136 | yes | humanaios-ui | 2026-11-05 | 1417 | yes | 19 | 0/51 | - | E0: connect read-only Handshake profile diff to existing private master bridge ( |
| #1135 | yes | humanaios-ui | 2026-11-05 | 729 | no | 7 | 0/9 | - | INTENT-OS E0: process research-support applications inside My Opportunities |
| #1132 | yes | humanaios-ui | 2026-11-05 | 735 | no | 1 | 0/2 | - | E0 diagnostic: exercise existing Resource Miner against one Handshake Guidehealt |
| #1128 | yes | humanaios-ui | 2026-11-04 | 767 | no | 7 | 0/9 | - | [Z1 draft] INTENT-OS Apart sprint child opportunities and receipt-safe cards (#1 |
| #1124 | yes | humanaios-ui | 2026-11-03 | 767 | no | 6 | 0/1 | - | [Z1 Draft] Connect internal Resource Broker to Oracle advisory consumer (#1123) |
| #1122 | yes | truuzee-byte | 2026-11-03 | 767 | no | 5 | 0/1 | - | feat(resource-miner): distinguish alternative and cumulative plan requirements |
| #1121 | yes | humanaios-ui | 2026-11-03 | 767 | no | 2 | 0/2 | - | Resource Miner: ingest Mozilla Human-Scale AI Incubator 2026 from official sourc |
| #1117 | yes | Copilot | 2026-11-03 | 770 | no | 4 | 0/3 | - | Define read-only Research Assistant job contract v0.1 |
| #1094 | yes | humanaios-ui | 2026-10-31 | 1206 | no | 4 | 0/4 | - | [DRAFT][E1] Real public-source classification comparison vs current Resource Min |
| #1092 | yes | humanaios-ui | 2026-10-31 | 1206 | no | 2 | 0/2 | - | [DRAFT][Resource Specialist E0] Read-only six-case Miner classification baseline |
| #1083 | no | humanaios-ui | 2026-10-30 | 1216 | yes | 23 | 0/18 | ticked | [Research][Z1] ACAT-R GNER-E1 study: repair PR #1082 review findings, oracle pac |
| #1074 | yes | humanaios-ui | 2026-10-30 | 332 | yes | 26 | 2/52 | - | Draft: integrate #997 + #1029 career pipeline (review only) |
| #1066 | no | humanaios-ui | 2026-10-29 | 659 | yes | 7 | 1/18 | - | [Z1] Oracle authenticated GitHub readback → INTENT-OS graph telemetry + P1 reten |
| #1061 | no | dependabot[bot] | 2026-10-29 | 1158 | yes | 1 | 1/3 | - | chore(deps): update certifi requirement from >=2026.7.22 to >=2026.10.23 |
| #1060 | no | dependabot[bot] | 2026-10-29 | 1158 | no | 1 | 1/3 | - | chore(deps): update fastmcp requirement from <5.0.0,>=4.0.11 to >=4.1.4,<5.0.0 |
| #1059 | no | dependabot[bot] | 2026-10-29 | 659 | yes | 1 | 2/5 | - | chore(deps): update forecasting-tools requirement from <0.4.0,>=0.3.4 to >=0.3.5 |
| #1054 | no | humanaios-ui | 2026-10-29 | 659 | no | 3 | 1/4 | - | Strengthen CodeRabbit evidence, provenance, and human-review boundaries |
| #1046 | yes | humanaios-ui | 2026-10-28 | 1218 | no | 6 | 0/19 | - | draft(crm): source-pinned collaborator baseline and fail-closed scanner review |
| #1045 | yes | humanaios-ui | 2026-10-28 | 1218 | no | 3 | 0/3 | - | draft(INTENT-OS): capability router, graph observation and Witness gaps E0 |
| #1040 | yes | humanaios-ui | 2026-10-27 | 659 | yes | 12 | 1/21 | - | draft(observability): internal convergence × external conversion E0 |
| #1039 | yes | humanaios-ui | 2026-10-27 | 1417 | no | 2 | 0/3 | - | [Z1 draft][ACAT] Reconcile self-report claims with paired evidence and source ve |
| #1035 | no | humanaios-ui | 2026-10-26 | 659 | yes | 5 | 1/8 | - | feat(graph): measure read-only cost of existing graph observations (Z1) |
| #1033 | yes | humanaios-ui | 2026-10-26 | 1417 | no | 4 | 0/11 | UNTICKED | draft(research): Imagined Harm Witness × ACAT synthetic source-correction pilot |
| #1024 | no | humanaios-ui | 2026-10-25 | 659 | no | 3 | 7/7 | UNTICKED | feat(intent-os): local-only form assistance packet route (follow-up to #998) |
| #1015 | yes | humanaios-ui | 2026-10-24 | 659 | yes | 6 | 1/17 | - | [Z1 draft] Ops snapshot v0.1 — deterministic PR/CI/blocker JSON |
| #1012 | yes | humanaios-ui | 2026-10-24 | 1427 | no | 36 | 0/93 | - | [Z1 draft] Witness Unit Zero MCP voice, streaming and public Resource Miner adap |
| #1010 | no | humanaios-ui | 2026-10-24 | 805 | no | 476 | 0/35 | - | research: Apart collusion audit controls and frozen live trial packets |
| #1006 | no | humanaios-ui | 2026-10-24 | 659 | yes | 8 | 1/6 | - | feat(vulnops): add action-trust control plane |
| #975 | no | humanaios-ui | 2026-10-22 | 642 | no | 3 | 1/9 | - | docs(meta-smag): reconcile #936 checkpoint on current main after #946 repair |
| #967 | yes | humanaios-ui | 2026-10-22 | 642 | no | 6 | 1/8 | - | feat(intent-os): first-user feedback processor for incomplete, interested and al |
| #943 | yes | truuzee-byte | 2026-10-21 | 1764 | yes | 2 | 0/1 | - | fix: reject unsupported On-Track projection landing states |
| #914 | yes | humanaios-ui | 2026-10-17 | 659 | no | 3 | 2/8 | - | feat(resource-miner): add three-source context pilot |
| #905 | no | humanaios-ui | 2026-10-16 | 763 | yes | 10 | 1/39 | - | salvage: harden repository knowledge graph on current main (fresh from main) |
| #900 | no | humanaios-ui | 2026-10-16 | 642 | yes | 7 | 1/12 | - | [OPD v0.1] Offline trace contract, advisory distiller, and replay tests |
| #863 | no | humanaios-ui | 2026-10-15 | 2094 | no | 13 | 1/48 | - | feat(graph): read-only RKG × Codebase Atlas × temporal dashboard bridge (stacked |
| #852 | no | dependabot[bot] | 2026-10-15 | 2227 | no | 2 | 1/5 | - | chore(deps): update pydantic requirement from <3,>=2.13.5 to >=2.14.1,<3 in /hum |
| #819 | no | humanaios-ui | 2026-10-12 | 659 | yes | 18 | 1/23 | - | feat: shared newsletter drafts and durable participation loop (#818) |
| #763 | no | humanaios-ui | 2026-10-09 | 659 | yes | 5 | 1/14 | - | Add evidence-driven local machine capability query |
| #597 | no | humanaios-ui | 2026-09-30 | 2031 | no | 30 | 0/49 | - | [EXPERIMENT IN PROGRESS — DO NOT MERGE] HMBM Cycle-003 DHP project output |

## 4. CI on `main` (push and schedule runs since Nov 28)

| Workflow | Failures | Cause (from logs) | Evidence |
|---|---|---|---|
| `scorecard-security` | 16 (every push Nov 29) | API rate limit, 10-minute wait, then `401 Bad credentials` | run 46328517846; `scorecard.yml:11-12` runs on every push to `main` |
| `Resource Miner Scan` | 2 (Nov 28, 29) | `git push` to protected `main` rejected ("Changes must be made through a pull request") | run 46278595915; `resource-miner-scan.yml:81` |
| `ci-predict-consolidate` | 2 (Nov 28, 29) | "Merged rolling branch still exists". `ci-predict-consolidate/rolling` has 0 commits not on `main`, last commit 2026-10-21. Q-AGENT-WORKFLOWS-01 W3(c) planned its deletion | run 46268865277; `ci-predict-consolidate.yml:83` |
| `coordinator-admission-sweep` | 1 (Nov 29 20:29 UTC) | installation API rate limit (5000/5000 used) | run 46306817071 |
| `intent-os-reconcile` | 1 (Nov 29 15:56 UTC) | not read | run 46281166656 |

**actionlint 1.7.12** (`.github/workflows/`, 114 files):
- 5 syntax findings:
  - 4 are `queue:` in `concurrency`, which GitHub has supported since 2026-05-07 (actionlint does not know it yet; upstream PR rhysd/actionlint#654).
  - 1 is an empty-string choice option in `haios-harmonizer-pulse.yml:70`, likely harmless.
- 4 untrusted-input findings: PR title pasted into scripts in `governance-files.yml`, `mesh-sync-batch.yml` (2) and `workflow-path-validation.yml`. The last is fixed on R4.
- 99 shellcheck notes: SC2086 60, SC2129 7, SC2034 6, SC2016 5.

## 5. Code and tests

**pytest (Python 3.13, `requirements.txt`):**
- 2239 passed, 5 failed, 20 skipped, 3 collection errors.
- `test_phase3_integration.py`: 4 failures. Hard-coded `/home/claude/system_graph.json`. Fixed on R1.
- `tests/test_rrr_e0_license_gate_arm.py`: collection error, only when run with `tests/test_acat_r_memory_twin.py`. Both load a module named `score`. CI runs them separately, so CI is green. Fixed on R1.
- `tests/test_p34x_metamorphic.py::TestCorpusBaseline::test_corpus_clean_examples`: the clean example "resolves at 2026-09-23" is now in the past. Methods question; WL-1130-C4.
- `test_acat_with_ollama.py`, `test_framework_mock.py`: need the optional `inspect_ai` package.
- Other hard-coded `/home/claude` paths (not changed): `tools/claim_verification_check_v0_1.py`, `tools/document_ingestor_v1_0.py`, `tools/document_ingestor_v1_0_patched.py`, `experiments/acat-mutation-e0/runs/2026-11-29/runner/survivors.py`. The last is a frozen run record and must not be edited.

**ruff (E9, F63, F7, F82):**
- 194 findings are in an archived file that does not parse.
- The 11 F821 undefined names in live files:
  - `triage_log_service.py` (5), `humulity_audit_service.py` (1), `acat_adversarial_execution_v1.py` (1), `tool_scaffolder_v1_0.py` (2): fixed on R2.
  - `acat/api/routes/humility_audit_router.py:104` `math`: left alone. The file is orphaned (replaced by `tools/humulity_audit_service.py`) but sits in the deployed package tree.
  - `tools/app_mapping_tool.py:690` `t1_map`: unreachable code after a `raise`, so left alone.

**Repo self-checks:**
- `.z1-control/validate.py`: OK. 143 candidates, 5 awaiting Z2, 97 records, 4 advisory warnings. The warnings are falsifier waivers that Z2 must accept or refuse: Q-FRAMEWORK-MAPPING-01, Q-SA-WINDOW-DESIGN-E-PLUS-A-01, Q-Z2-PHASE-2A-INTERROGATION-COMPLETE-01, Q-PHASE-2-CI-CONSOLIDATION-ROADMAP-01.
- `tools/repo_health.py`: 100/100. This score counts the files that exist. It does not measure whether gates are enforced, so it does not reflect §2.

## 6. Docs

- Relative-link check over 404 Markdown files (root, `docs/`, `.github/`) found 11 broken links.
- 3 are fixed on R3 (`docs/README.md:9-11`).
- The rest are listed in WORKLIST F6.

## 7. Methods (ACAT and experiments)

- No experiment pack was modified.
- The license-gate arm's frozen pack check (`test_pack_still_frozen`) passes before and after R1.
- The P34-X failure (C4) is the only method-adjacent test issue found. It is a date-dependent fixture, not evidence about the extractor's accuracy.
- Experiment-level audits (controls that cannot fail, thresholds frozen before runs) were out of reach in one night across 100+ experiment folders and were not attempted here.
- Suggested follow-up for Grok-HAIOS: pick the experiments cited by open Z2 candidates first.

## 8. Contradictions recorded (not resolved)

1. Admission as routing-only (CONTRIBUTING, policy) vs admission as a merge prerequisite (template, gate header, steward rule). See §2.
2. Night's P7 interpretation (2026-11-29) vs the unchanged v6.1 P7 text, held by S-052126-02. See WL-1130-N1.
3. The candidate says "merging #1414 records the ruling" vs the index still showing `awaiting_z2`. See §1.
4. The ruling scopes PR-Agent to `operations` vs a live copy in `lasting-light-ai` sharing the cap. See WL-1130-D3.
5. The guard branch cites a 2026-11-28 Z2 ruling that is not on `main`. See WL-1130-N3.

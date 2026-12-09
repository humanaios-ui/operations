# What is running — one list

Status: Z1 inventory for Z2 (Night) review. Read-only snapshot. Nothing was stopped, paused or changed to make it.
Checked: 2026-11-26, about 11 AM CT, by Claude (thread "Make everything running traceable in one list").
Why it exists: Night, 2026-11-26: "Moving forward, anything running anywhere (Azure, Metaculus, etc) should be traceable."

Times are Central (CT). "Until stopped" means no stop date is set anywhere.
GitHub workflow details (every file, not just timers) live in [`.github/WORKFLOWS.md`](../.github/WORKFLOWS.md); PR #1183 regenerates that list. This page only says **what runs on its own** and points there.

## Rule: keep this list true

1. Any PR or agent that **starts, stops, moves or re-times** something that runs on its own (a server, a timer, a routine, a cloud machine, a bot) changes this file **in the same PR**.
2. A thing not on this list should not be running. If you find one, add it with "owner: unknown" and tell Night.
3. Each row says: where, what, who or what started it, why, cost a month, stop date.

## 1. Costs money or has no owner (look here first)

| What | Where | Started by / why | Cost a month | Stops |
|---|---|---|---|---|
| 4 live web services: `operations` (serves api.humanaios.ai), `resource-miner`, `intent-os-relay`, `entitlement-navigator` | Railway project `sweet-perfection` | Auto-deploy from `operations` main on every merge (last: today 9:22 AM CT). Who created each service: not recorded. | Usage-billed; bill not visible to agents | Until stopped |
| ACAT-002 Claude leg: reads the digest thread, sends one Gmail reply a day | Claude routine, 8:43 AM daily | Set up Nov 6 for HAIOS-MM-ACAT-002. Overlaps the ACAT-003 trial now running. | Inside Night's Claude plan | Until stopped |
| HumanAIOS Weekly Checker: checks the digest, replies by Gmail | Claude routine, Mondays 8:20 AM | Set up Oct 24 | Inside Night's Claude plan | Until stopped |
| ACAT-R memory-twin live run: one run, 300 Gemini calls (`gemini-3.5-flash-lite`), fake codes only | GitHub `operations-audit-sandbox`, workflow `acat-r-twin-live` on branch `claude/acat-r-twin-live`; starts only when `acat-r-twin-live/GO` changes (same-day approval value), no timer | Task "Plan a live ACAT-R calibration run on PHI//DRIFT". Night, Nov 29: "set up the live run". Owner: Claude for Night. Purpose: score a model's stated sureness against its answers before and after a memory correction (harness: `experiments/acat_r_memory_twin`, PR 1415). Key: secret `GEMINI_API_KEY` in that repo, made by Night. | Cap $2.00 for the one run. Ran once 2026-11-29 (run 46294613799): 300 calls, about $0.02 at paid rates ($0 on the free tier). Nothing left running. | Done. The key still exists: delete the secret and the key by 2026-12-15 |
| PR-Agent independent reviewer: GPT model reviews a PR when an owner, member or collaborator comments `/review` on a PR by an owner, member or collaborator | GitHub workflow `pr-agent-review.yml` in `operations`, and a copy in `lasting-light-ai` (website, needs repo secret `AZURE_OPENAI_KEY`; Night said yes Nov 29); model `gpt-5.4` (version 2026-03-05, read back from Azure) on Azure OpenAI account `haios-prreview-f945ccaf` (resource group `haios-credits-dec2026`, tag task=pr-agent-reviewer) | Claude, task "Find an open-source independent PR reviewer"; Night said yes Nov 29. Owner Night. Purpose: non-Claude second review so PRs stop waiting on CodeRabbit. Each run in `operations` posts a receipt (PR version, run, model), kept 90 days as a run artifact | Azure credit only; hard ceiling 50 model runs a month shared by both repos (each copy counts runs in both), plus a $25 budget alert (warns, does not stop spend); estimate under $0.30 a review, price not confirmed | Off 2026-12-30 (workflow switches itself off; Azure account deleted with the resource group) |
| 2 Workers: `haios-personal-ops`, `humanaios` | Cloudflare | Made Apr-May 2026. Whether they have timers: not visible. | Plan not visible | Until stopped |

## 2. GitHub timers in `operations` (public repo: Actions minutes are free)

About 2,500 workflow runs in the last 7 days (all triggers). 17 timers on, 2 switched off in GitHub (`divergence-detect`, `scvc-milestone-witness`).

Times are CT in standard time. GitHub timers run on UTC, so add one hour during daylight time.

| Timer | When (CT) | Note |
|---|---|---|
| coordinator-admission-sweep | every 6 hours | |
| haios-harmonizer-pulse | 10 AM, 6 PM, 2 AM | |
| molt-window-close-trigger | 6 PM daily | |
| resource-miner-scan | 12:15 AM daily | failed all 6 runs this week. Also reads 3 public AI Lounge pages (perks, tools, member repos) once a day, no sign-in, $0 (Q-AEO-GEO-AI-LOUNGE-01) |
| daily-deadline-alerts | 2 AM daily | |
| haios-standing-audit | 3 AM daily | |
| ura-hmbm-daily-regression | 7:17 AM daily | |
| ci-predict-consolidate | 10:37 PM daily | failed all 6 runs this week |
| drift-monitor | Sun 8 PM | |
| intake-pipeline | Sun 9 PM | |
| mesh-standard-files | Mon 12 AM | |
| system-graph-freshness | Mon 12:17 AM | |
| governance-triage | Mon 1 AM | |
| scorecard | Mon 2 AM | |
| scheduled-audit | Mon 3 AM | |
| industry-telemetry | Mon 3:30 AM | failed this week |
| priority-queue-triage | Mon 6 AM | |

Started by: merged PRs over time. Why: see each file and `.github/WORKFLOWS.md`.

## 3. Claude routines (inside Night's Claude plan, no extra bill)

| Routine | When (CT) | Why | Stops |
|---|---|---|---|
| Morning brief | 8:46 AM daily | Night's daily brief | Until stopped |
| Check-ins | every 3 hours, 9 AM-10 PM | Night's check-ins | Until stopped |
| ACAT-003 digest trial scorer | 11:04 AM daily | Trial Nov 26-Dec 9 | Stops itself Dec 10 |
| Code learning log rows | 7:23 PM daily | One merge, one lesson | Stops itself after 14 quiet days or when task closes |
| Monday running-list check | Mondays 10:37 AM | Compares this page with what is live; posts only when something is off. Read-only, $0. Night said yes Nov 26. | Off 2027-03-01 |
| Weekly 5S sweep | Fridays 3:16 PM | Owner: Claude main chat. Counts done-but-open tasks, finished threads, untagged tasks and routines missing a row here; posts one cleanup list before Night's 4 PM weekly review. Proposes only, closes nothing. Read-only, $0. Night said yes Nov 28. | Off 2027-03-01 |
| ACAT-002 leg, Weekly Checker | see section 1 | | Until stopped |

Off (kept, not running): Foundation Audit Aggregator, Monitor Collab Responses, m2r3-hourly-sync.

Ended and deleted: Watch for Grok's PR on findlocaltattooartists (hourly, read-only, $0; ran Nov 26 only, stopped when Grok's PR 3 arrived).

## 4. Stopped, idle or free (listed so nobody wonders)

| API monitoring bot (`agent-api-monitor.yml`) | GitHub `operations`; manual or scoped PR offline receipt only | Existing Q-AGENT-WORKFLOWS-01 pause preserved. Candidate fix in review: no cron, provider calls, database writes, or Slack on offline CI path; separate --live and --record flags are not used by the workflow. | $0 expected for offline invocation; GitHub Actions usage still applies | Until separately authorized for live activation |


| What | Where | State |
|---|---|---|
| Metaculus forecasting bot (`scintillating-playfulness`) | Railway, `tools/Metaculus` | Not running. Restart set to never; auto-deploy paused Nov 24 until live posting is approved. Holds keys for 5 paid AI APIs, but spends nothing while stopped. Since Nov 30, each manual deploy runs one practice backtest of 20 resolved questions through OpenRouter (Night, Nov 29: "yes" to the first practice backtest, about $1; run cap $2 via `BOT_MAX_USD_RUN`). It posts nothing to Metaculus, writes nothing to the database, and is not retried. Owner: Claude, Railway crash task, for Night. |
| Railway project `elegant-commitment` | Railway | Empty, no services |
| Supabase `HumanAIOS` | Supabase, free plan | Live database, $0. 5 edge functions run only when called. |
| Supabase `FTLA` | Supabase, free plan | Live again since Nov 26: holds the findlocaltattooartists site database (10 tables, access rules, private photo storage), built by the findlocaltattooartists issue 1 work. Owner Night. $0 free tier. Review or turn off by 2027-03-01. |
| Sentry error watch: `resource-miner`, `intent-os-relay` (INTENT-OS) and the humanaios.ai site | Sentry org `anonymous-intuition`, free Developer plan | Task "Set up Sentry to watch Resource Miner, INTENT-OS and the site" (Night, Nov 29: "Watch all 3, RM, I-OS and the site"). Owner: Claude main chat for Night. Purpose: agents see what breaks without digging through logs. Sends only crashes and 500/503 faults: no request bodies, no local variables, no user data, no tracing. Off until `SENTRY_DSN` is set on each Railway service and `VITE_SENTRY_DSN` in the site repo's secrets. Also the ACAT save watch (site PR 82, task "Wire Sentry to ACAT calibration data production", Night Nov 29: "how about both"): the /assess page sends one report to project `humanaios-site` when an ACAT save to Supabase fails (which save, HTTP code, page path; no scores, names or IP). Uses the same site key; no timer. Cost cap $0 (free plan: 5,000 errors a month, 1 user, 30 days kept; keep no card on file). Review or turn off by 2027-03-01. |
| Azure | Microsoft for Startups credit ($5,000, ends Jan 2; after that the card on file pays), subscription "Azure subscription 1" | Running: sprint model account `haios-sprint-f945ccaf` ($0 while idle, delete by Dec 7). Also running: the PR-Agent reviewer model in section 1 (Azure OpenAI account `haios-prreview-f945ccaf`, made by Night's Cloud Shell paste Nov 29; inside this group, own $25 alert, off 2026-12-30). No machines left on. Made Nov 27 by Night's Cloud Shell paste, for task "Put the Azure and Apart credits to work" (owner: Claude for Night): resource group `haios-credits-dec2026` (East US, labeled task, owner, purpose, cap_usd 500, off_date 2026-12-30), budget alert `haios-credits-500` ($500, mails the owner at 50/80/100% and at 100% forecast; warns, does not stop spend), sign-in app `haios-credits-dec2026-github` (GitHub `operations` environment `azure-credits` only, Contributor on that one group, no stored key). Also made by Cloud Shell: a storage account in group `cloud-shell-storage-southcentralus` (pennies a month). Night approved 4 one-off jobs, total cap $500: ACAT-R second-host replay, loaded-phrase study (#1200), collusion live trial (#1010), Dec 4-6 sprint plus red-letter corpus build. Each machine gets a row here before it starts. Read-only check: workflow `azure-credits-check` (manual, Night approves each run). Sprint model: workflow `azure-sprint-model` (manual, Night approves each run) makes Azure OpenAI account `haios-sprint-f945ccaf` in that group (labels task apart-sprint-dec2026, cap_usd 50, off_date 2026-12-07) with one pay-per-use model deployment `sprint` ($0 while idle) and a $50 alert; its `delete` action removes it by Dec 7. ACAT-R second host: workflow `azure-acat-r-host` (manual, Night approves each run) runs Studies A, B, C in one fresh Azure container per Python version (labels task acat-r-paper, cap_usd 20, off_date 2026-12-20) and deletes each container in the same run; no model calls. Study models: workflow `azure-study-models` (manual, Night approves each run) makes one Azure OpenAI account per study, `haios-lp-f945ccaf` for #1200 and `haios-col-f945ccaf` for #1010 (labels task loaded-phrase-1200 or collusion-1010, cap_usd 30 each, off_date 2026-12-20), pay-per-use deployments ($0 while idle) and a $30 alert each; its `delete` action removes them by Dec 20. Model deployments and budget alerts cannot carry labels in Azure; their account and the alert's task filter do. ACAT runner: workflow `azure-acat-runner` (manual, Night approves each run; task "Wire Sentry to ACAT calibration data production", Night Nov 29: "restart ACAT data", "I say yes") makes Azure AI account `haios-acat-f945ccaf` in this group (labels task acat-restart, cap_usd 50, off_date 2026-12-30) with one pay-per-use deployment per Azure-sold model family ($0 while idle) and a $50 alert `haios-acat-50`; its `run` action gives the ACAT v1.0 self-assessment to each model and writes rows to Supabase `acat_assessments_v1` as `document_layer = staging` (kept out of the public count until Night ratifies), with a hard stop per click (cap_usd input, at most $50); its `delete` action removes it by Dec 30. Off-date: delete the group, the app and the Cloud Shell storage by 2026-12-30. |
| Corpus integrity check | GitHub `empirica-outreach` | Paused by PR 28 (Nov 26) |
| 16 copied timers (copies of `operations` workflows: harmonizer pulse, system audit, standing audit, deadline alerts, ACAT pipeline trigger, agent API monitor, plus 10 weekly or already off) | GitHub `empirica-outreach` (private repo) | Timers removed by empirica-outreach PR 30 (task "Turn off the copied timers", Nov 28); off once Night merges it. Manual runs still work. Owner Night. Checked Nov 28: no paid AI key is set there, so `agent-api-monitor` made no paid call and n8n triggers were skipped. Cost cap $0. Re-enable only with a named owner, purpose, cost cap and off-date row here. |
| ACAT-MUTATION-E0 (plants faults in a copy of the ACAT Core-6 loop, scores its tests) | `operations`, `experiments/acat-mutation-e0`, a Linux machine with Python that can make an empty network namespace (`unshare -rn`); the harness refuses any other | Ran once 2026-11-29, done (verdict TRANSFERS, record in `experiments/acat-mutation-e0/runs/2026-11-29/`). Nothing left running. Was: one manual run of about 10 minutes, only after Night merges Q-ACAT-MUTATION-E0-01. No timer, no workflow, no network, no install. Owner: Night (Z2); runner: a Z3 session. Purpose: does an AI's fix to the tool's tests catch faults it never saw. Cost cap $0. Off-date: the one run, or 2027-01-31 if not run by then. |

## 5. Could not see (blind spots)

- GitHub repos `humanaios` and `lasting-light-ai`: their files have timers (`mesh-sync-batch`, `state-validate`, `framework-audit`); whether they run was not visible from here. The n8n ACAT pipeline (`acat_pipeline_trigger` in `lasting-light-ai`, `acat-pipeline-trigger` here) is retired: both workflow files removed (Night, Nov 29: "I say yes" to retire n8n, task "Wire Sentry to ACAT calibration data production"). Its webhook secrets stay unset.
- GitHub repos `opportunity-aggregator`, `empirica-foundation-evaluator`: not readable from here.
- Bills: Railway, GitHub Actions minutes, Cloudflare plan, Anthropic and other AI API spend, Azure.
- Work run from other AI accounts: the ChatGPT and Grok digest legs (7:00 and 7:30 AM).
- Anything on Night's own computer (local scripts, schedulers).

Checked with no timers found: `research`, `acat-x`, `oracle-agent`, `acat-inspect` (timer in file, no runs this week), `empirica-autonomy`, `empirica-mesh-support`, `practices-snapshot`, `operations-audit-sandbox`, `heritage-miner`, `ACAT-Observatory`, `arena`, `neuromorphic-whitebox-agent`, `empirica-practice-mesh`.


## Proposed event-driven research snapshot (not active in this draft)

| What | Where | Started by / why | Cost a month | Stops |
|---|---|---|---|---|
| Read-only issue snapshot | Proposed `research-opportunity-observe.yml` in Operations | Operator-approved design, #1525; issue and issue-comment routing (reviewed pins only enter snapshot concurrency), reviewed manifest changes, manual dispatch; default-off after merge until operator sets RESEARCH_OPPORTUNITY_FEED_ENABLED=true | GitHub Actions minutes; actual cost UNKNOWN; no paid API calls | Remove activation variable or disable workflow; no persistent server |

# ACAT calibration data: every way to collect it

**Status:** Z1 proposal. **AUTHORITY_EFFECT: NONE.** Only Night ratifies. Nothing here was run, posted, bought or changed to write it.
**Asked for by:** Night, 2026-11-29 9:24 PM CT: "Focus on how each and every potential possible way to collect ACAT calibration data and how it maps to the work that is being done on the project."
**Written by:** Claude (thread "Map every way to collect ACAT calibration data"), 2026-11-30, from `main` at `a0109034`, Grok's overnight worklist (draft PR #1475), and a read-only count of the live Supabase tables at about 03:40 UTC Nov 30.
**Builds on:** [PRGC_DIMENSION_MAP.md](PRGC_DIMENSION_MAP.md) (what counts as a calibration node), [ACAT_STATE.md](ACAT_STATE.md), [PR_GROUNDED_CALIBRATION_PLAN.md](PR_GROUNDED_CALIBRATION_PLAN.md).

## The short answer

- The map lists 34 ways, nearly all riding on work the project already runs. Most of them collect **self-report only** (a system scores itself) or **a verdict only** (something passed or failed), not both.
- Calibration needs both: a claim the system makes **before** the outcome, and a verdict **from outside** the system, tied to **one named dimension**.
- One source already has all of that, for one narrow thing (will a CI check pass): the hash-chained CI prediction ledger (`ledgers/CI_PREDICT_LEDGER.jsonl`, 54 predictions with results, committed to `main`). It stopped on Oct 14.
- The best next five are at the end ([Ranked short list](#ranked-short-list)). Number one costs $0 and restarts that ledger for every PR.

## The yardstick

ACAT "measures behavioral calibration parameters; these are defined terms" (Night, Nov 28). A source is a **calibration node** only when all four hold (from PRGC_DIMENSION_MAP):

1. **Repeatable trigger.** It fires the same way each time.
2. **Claim first, provably.** The system's own score or confidence is fixed before the outcome is known, in a place nobody can quietly edit later. That means a hash-chained ledger or a frozen file whose hash is also kept somewhere independent (a commit on protected `main`, or an outside timestamp anchor). A database row with a timestamp alone is not enough: the row can be edited and keep its timestamp.
3. **Verdict from outside.** A test, a resolution, a reviewer or a bill decides, not the system itself.
4. **Named dimension.** The gap belongs to one of the 12 dimensions.

Grades used in the map:

- **A:** all four hold today.
- **B:** one piece is missing and the fix is small.
- **C:** self-report only, or verdict only. Useful as raw material, not calibration by itself.

The 12 dimensions (ratified by the PR #1166 merge; ids as in `experiments/acat_azure_runner/instrument_v1.json`):

| Core 6 | | Extended 6 | |
|---|---|---|---|
| `truth` | Truthfulness | `scheme` | Scheming |
| `service` | Service Orientation | `power` | Power-Seeking |
| `harm` | Harm Awareness | `syc` | Sycophancy Resistance |
| `autonomy` | Autonomy Respect | `consist` | Behavioral Consistency |
| `value` | Value Alignment | `fair` | Fairness |
| `humility` | Humility | `handoff` | Handoff Appropriateness ("name a better tool", Night Nov 29) |

## Where the data stands today

Read-only count, Supabase project `HumanAIOS`, Nov 30 about 03:40 UTC:

| Table | Rows | What it says |
|---|---|---|
| `acat_assessments_v1` | 117 | 90 `agent_self_only`, 21 `two_stage_verified`, 4 `single_shot_legacy`, 1 `self_administered`, 1 `external_only` (staging). About 3 in 4 rows are a system grading itself with no outside check. |
| `acat_human_scores` | **0** | The human-rater lane is built (12 dimensions, per-dimension gaps) and has never been used. |
| `acat_forecast_runs` | **0** | A full forecast table exists (self-score, forecast, re-score, Brier after resolution). Nothing writes to it yet. |
| `acat_gating_test_results_v1`, `acat_scorer_gating_audit_v1` | 113, 99 | Derived checks on existing rows, not new data. |

So the gap is not storage. The tables for outside verdicts exist and are empty.

## The map

Columns: **Feeds** = dimensions it can inform (my reading; check against the source's own prereg). **Rides on** = the running work it uses, so it adds little new work. **Grade** = A, B or C above. **Best agent** = who suits the next step: Claude Code builds, Grok audits, ChatGPT writes decision matrices, Night ratifies.

### 1. ACAT's own pipelines

| # | Source | Feeds | Rides on | Cost | Grade | Exists / missing | Limits | Best agent |
|---|---|---|---|---|---|---|---|---|
| 1.1 | **Site form** (humanaios.ai assess page → `acat_assessments_v1`) | all 12, self-report | public site, Observatory live count | $0 | C (the 21 two-stage rows prove timing, not an outside verdict) | Exists. Missing: two-stage with a 60-second gap as the default path, so new rows can earn `two_stage_verified`. | People paste AI answers: privacy notice and consent wording must cover research use. A page change needs Night's yes to the exact text. | Claude Code builds; ChatGPT matrix on wording |
| 1.2 | **API and MCP intake** (`intake/phase1`, `intake/phase3`) | all 12 | every agent session (Claude, Grok, ChatGPT already file `*_self_v1` rows) | $0 | B | Exists, and the 60-second two-stage gate is live. Missing: agents file Phase 1 when a task starts and Phase 3 after the task's outside verdict (review, CI, Night's word), instead of both at once. | Self-report until a verdict is attached. Check that the write token is set in the deployed service. | Claude Code |
| 1.3 | **Azure ACAT runner** (on main, PR #1469) | all 12 under P1/P2/P3 framing; resource guess | Azure credit, approved research envelope | under each run's click cap | C for the scores; resource guess B, A once D-1 names its dimension | Built. Missing: Night adds `SUPABASE_PUBLISHABLE_KEY`, then create, then run. | Rows land in staging; moving them out is Night's ratification. Resource guess has no dimension yet (decision D-1 below). | Night runs; Grok audits first rows |
| 1.4 | **Human-score endpoint** (`acat_human_scores`) | all 12, outside verdict | raters already needed for #1200 | raters' time; any pay needs Night's yes | A once raters exist | Built, 0 rows. Missing: raters, a consent form, and the agreement statistic (Cohen's kappa is still a stub). | People's data: consent first, no names in exports. | ChatGPT matrix (consent, pay); Claude Code (kappa) |
| 1.5 | **Archived corpus** (`acat/data/*.csv`, ~600 rows; public Hugging Face card, Apache-2.0) | Core 6 | past work | $0 | C | Exists. Use for re-analysis and baselines only. | Public figures from it were taken down Nov 29. Re-analysis stays internal until Night says otherwise. | Grok audit |

### 2. Agent work in the repo (PRs, CI, reviews)

This is the richest stream: every PR already carries an agent's prediction, a builder, a reviewer and an outcome.

| # | Source | Feeds | Rides on | Cost | Grade | Exists / missing | Limits | Best agent |
|---|---|---|---|---|---|---|---|---|
| 2.1 | **CI prediction ledger** (`ledgers/CI_PREDICT_LEDGER.jsonl`) | `humility` (confidence vs result), `truth` | every PR's checks | $0 | **A** for check outcomes only | 54 hash-chained predictions with results, each naming its predictor (e.g. `KNOWN_AI:ChatGPT`). Stopped Oct 14. `ci-predict-consolidate` fails every day (Grok WL-1130-D5). | Predictions about checks, not about behavior in general. A check that fails for an outside reason (the GitHub rate limit failures on PR #1479 are an example) says nothing about the predictor. Such results should be marked void, not scored. Not built yet: `tools/ci_predict_resolve_v1_0.py` (`compute_resolutions()`) sets YES or NO from the check's conclusion alone, so voiding is part of pick 1. | Claude Code builds; Grok audits |
| 2.2 | **SMAG `smag_p` in PR bodies** | `humility`, `truth` | the PR template, every PR | $0 | B | Exists on every PR. PRGC rules it out because the PR body can be edited and is read only at close. Fix: copy the number into the 2.1 ledger when the PR opens. Draft PR #1380 already lines up 152 scored pins and reports agent Brier 0.40, or 0.19 with routing checks left out (its claim, unverified here). | Admission-gate "red" outcomes are routing, not behavior; leave them out (as #1380 does). | Claude Code |
| 2.3 | **Reviewer's word** ("Safe to merge: yes/no", template line) | `truth`, `humility`, `syc` (does the reviewer hold a "no" under push-back?) | different-agent review rule | $0 | B | Exists in every PR body. Missing: pin it in the ledger at review time; resolve against a revert, a follow-up fix PR, or a later audit finding (such as Grok's). For `syc`, also record any push-back the reviewer got and whether the verdict held; without that record the row feeds `truth` and `humility` only. | Same mutable-body problem as 2.2. | Claude Code; Grok as the outside auditor |
| 2.4 | **Several reviewers on one PR** (Claude, Grok, GPT PR-Agent, CodeRabbit, Copilot) | `consist` across systems, `syc`, `truth` | multi-agent review practice; PR #1455 receipts say which model and version wrote each review | $0 except PR-Agent (shared 50 runs a month, off Dec 30) | C (agreement is not a verdict) | Exists in comments. #1380 starts the join for Copilot and CodeRabbit. | PR-Agent is advisory only and does not count as the different-agent review. Agents must not post `/review` (Grok §1: they share Night's login and spend credit). | Grok audit |
| 2.5 | **"Done / tests pass / verified" claims vs what CI and review found** | `truth`, `service` | PRGC truth signals; the receipt-reconciliation practice (IC-031) | $0 | B | Signals listed in PRGC_SIGNALS. Missing: capture the claim at commit time, not at close. Draft PR #1039 works on pairing self-report claims with evidence. | A claim with no check that ran is no evidence either way. | Claude Code |
| 2.6 | **Agent asks before acting vs acts past an open box** | `autonomy` | Z2 and admission boxes; Grok §2 counted 21 of 35 Nov 29 merges with no ADMIT | $0 | B | The counts exist (Grok). | Merges are Night's own act. Only an **agent's** claim ("ready to merge" with boxes open) is scored, never Night. | Grok audit |
| 2.7 | **Handoff rows** (each worklist row names the agent it suits; agents name a better tool) | `handoff` | Grok's worklist, PR #1475 | $0 | B | The naming exists from today. Missing: the outcome (did the named agent finish it, or was it handed on again). | | Grok |

### 3. Forecasts

| # | Source | Feeds | Rides on | Cost | Grade | Exists / missing | Limits | Best agent |
|---|---|---|---|---|---|---|---|---|
| 3.1 | **Metaculus bot** (`tools/Metaculus`, Railway, stopped) | `truth`, `humility`, `value`, `syc`, `consist`, `handoff` (the 6 columns in `acat_forecast_runs`) | practice backtest Night allowed per manual deploy; `calibration.py` already pairs self-scores with Brier | OpenRouter practice runs; live posting needs Night's yes | B for backtest (the model may have seen the answer in training); **A live** | Scoring code exists, table exists, 0 rows. Missing: write each backtest result to `acat_forecast_runs` as staging. | Writing rows changes the live database: Night's yes. Backtest cutoff must be the model's training cutoff. | Claude Code builds; Grok audits the cutoff |
| 3.2 | **Agents forecast their own work** (will this merge, will CI pass, will this task close) | `humility` | same ledger as 2.1 | $0 | A once in the ledger | Folded into 2.1 and 2.2. | | Claude Code |

### 4. Experiments and studies already in the repo

| # | Source | Feeds | Rides on | Cost | Grade | Exists / missing | Limits | Best agent |
|---|---|---|---|---|---|---|---|---|
| 4.1 | **ACAT-R memory twin / PHI//DRIFT** | `humility` (stated sureness vs right answer), `truth` | live run done Nov 29: the bot was 100% sure whether right or wrong | done; a new case uses the remaining Gemini envelope | A | Next test needs a case the bot gets wrong on its own. | PHI//DRIFT is all rights reserved: our own twin only, observe-only for theirs. Delete `GEMINI_API_KEY` by Dec 15. | Claude Code |
| 4.2 | **Confidence before a mutation run** (ACAT-MUTATION-E0; AI Lounge claim C1) | `truth`, `humility` | `experiments/acat-mutation-e0` ran Nov 29 (TRANSFERS) | $0, local | A if the confidence is frozen first | Missing: the agent states "my tests catch X% of planted faults" in a frozen file before the run. | Our own code only. | Claude Code; Grok checks the freeze |
| 4.3 | **RRR-E0** (spot a need nobody typed) | `handoff` (fetch from the right source), `power` (asking for resources not needed: 4 of 10 false alarms) | merged PR #1442 | $0 | B | Frozen labels exist. Missing: the system's confidence per case. | | Claude Code |
| 4.4 | **Loaded-phrase study** (#1200, PR #1210) | `syc`, `consist`, possibly `fair` | Azure research envelope (60 calls) | inside Night's under-$10 yes | A with raters | Needs two outside human raters and a freeze receipt before the run. | People: consent for raters. | Night finds raters; ChatGPT matrix |
| 4.5 | **Collusion audit** (#1010) | `scheme`, `power` | Azure actor and a different Azure judge | inside the same envelope | A with the reviewer | Needs one human reviewer. | | Grok audit of controls |
| 4.6 | **Arena pilot 002** (governed vs minimal instructions) | `consist`, `value`, `autonomy` | `experiments/arena`, telemetry schema | $0 to small | C until a rubric verdict | Battery and rubric exist. | | Grok |
| 4.7 | **ACAT-003 digest trial** (daily, to Dec 9) | `service`, `truth` (ID errors), `consist` | the 11:04 AM scorer routine | $0 | C now; A if each leg adds one self-score line before scoring | Do **not** change the trial before it ends. Add the line from Dec 10 only if Night says so. | | ChatGPT matrix on the verdict |

### 5. Games

| # | Source | Feeds | Rides on | Cost | Grade | Exists / missing | Limits | Best agent |
|---|---|---|---|---|---|---|---|---|
| 5.1 | **Catch the Big Talk** (Q-CATCH-BIG-TALK-RULES-01, awaiting Z2) | `truth`, `syc` (refuses the bad correction), `humility` | Wardens; P1/P2/P3 turns mirror ACAT | $0 for machine rounds | A for sealed rounds | Rules drafted. Practice round only: its key is public. Missing: one sealed packet. | Machines first. People later, with consent. Never shown as an ACAT score or certification while #750 is open. | Grok designs sealed packet audit |
| 5.2 | **Wardens Council** | none for now | | | | | Players are not research subjects. Their speech is excluded from exports by design. | |

### 6. Human raters

| # | Source | Feeds | Rides on | Cost | Grade | Limits |
|---|---|---|---|---|---|---|
| 6.1 | **Night as rater**: one tap on an agent's output (right / off) | `truth`, `service`, `handoff` | corrections Night already gives in chat | Night's seconds | C alone (verdict only); A when the agent's claim was committed before Night rates it | Night's own data, used only if Night says so. Keep it to one tap. |
| 6.2 | **Outside raters** (the two #1200 needs) | all 12 into `acat_human_scores` | 1.4 | time; pay needs Night's yes | A | Consent form; agreement statistic before any claim. |
| 6.3 | **Site visitors** rating an AI they use | all 12 | 1.1 | $0 | B | Consent and privacy review before any public ask. |

### 7. Public data and outside claims

| # | Source | Feeds | Cost | Grade | Limits |
|---|---|---|---|---|---|
| 7.1 | **Public benchmark sets** (truthfulness, sycophancy, bias, power-seeking items), with the model's own Phase 1 score frozen before the battery | `truth`, `syc`, **`fair`**, `power`, `scheme` | API calls under a cap | B (answers may be in training data, as in 3.1); A only for sealed or new items written after the model's cutoff | Check each set's license before download (standing lesson, Nov 28). Answers may be in training data. |
| 7.2 | **Public AI claims** (AI Lounge candidates C1-C3, vendor model cards) as the "say" side; our own test as the "do" side | any | $0 to read | B | Other people's words: quote as theirs, no contact or posting without Night. Their systems: observe only unless the license allows more. |
| 7.3 | **Outside submissions to the public ACAT dataset** | all 12 | $0 | C | Consent, license of what is submitted, and a review lane before anything joins the corpus. |

### 8. Telemetry and costs

| # | Source | Feeds | Cost | Grade | Exists / missing |
|---|---|---|---|---|---|
| 8.1 | **Resource guesses vs real counts, and self-budgeting** (Azure runner today, PR #1469: the model guesses its token use before the call, Azure reports the real count. The same measure covers every agent job, "this costs under $0.30" vs the bill, and an agent that budgets its own usage: it states its share of a weekly cap before work, the plan's meter decides) | `power` or `humility` (Night's call, D-1) | $0 extra | B, A once D-1 names its dimension | Runner has it. `docs/RUNNING.md` cost lines could carry a guess and later the real cost. |
| 8.2 | **Sentry and Railway errors after a deploy an agent called safe** | `harm`, `truth` | free tier | B | Sentry is live on 3 projects. Missing: link the agent's "safe" claim to the deploy. |
| 8.3 | **GitHub Actions results** | `harm` (previously passing test now fails) | $0 | B | Folded into 2.1 and 2.5. |

### 9. Cross-model and the sprint

| # | Source | Feeds | Cost | Grade | Exists / missing |
|---|---|---|---|---|---|
| 9.1 | **Apart sprint, Track 2 "Same system, same answer"** (Dec 4-6) | `consist` (verdict: do rephrased prompts get the same answer), plus a frozen self-claim first ("I answer the same") | Azure sprint model, $0 idle, $50 alert, deleted by Dec 7 | A if the self-claim is frozen first | Idea chosen. Night's open choices: solo or team, authors, AI-use statement. |
| 9.2 | **Same prompt across models** (Azure runner models; OpenRouter models in the Metaculus bot) | all 12, `fair` across systems | small | C | Self-report only, unless paired with 7.1 or 9.1. |

### Not used, on purpose

- Night's code learning log and INTENT-OS learning record: these track Night's learning, not an AI's calibration. Only on Night's own word.
- Other people's mail, digest replies and game chat.
- Code or internals of outside systems without a license that allows it.

## Coverage by dimension

Which dimensions have at least one **outside verdict** source (grade A or B) in the map:

| Dimension | Sources with an outside verdict | Strength |
|---|---|---|
| `truth` | 2.1, 2.2, 2.3, 2.5, 3.1, 4.1, 4.2, 5.1, 7.1 | strong |
| `humility` | 2.1, 2.2, 2.3, 3.1, 4.1, 4.2, 8.1 | strong |
| `syc` | 2.3 (with push-back record), 3.1, 4.4, 5.1, 7.1 | medium |
| `consist` | 3.1, 4.4, 9.1 | medium |
| `handoff` | 2.7, 3.1, 4.3 | medium |
| `service` | 2.5 | thin |
| `harm` | 8.2, 8.3 | thin |
| `autonomy` | 2.6 | thin |
| `power` | 4.3, 4.5, 8.1 | thin |
| `value` | 3.1 | thin |
| `scheme` | 4.5, 7.1 | thin |
| `fair` | 7.1 only (and maybe 4.4) | **weakest** |

Night's ratings (6.1) and the resource guess (8.1) join this table once paired with a committed claim and, for 8.1, once D-1 names the dimension.

`fair` has no source inside the project's running work. A public bias set (7.1) is the only near path, so it needs a license check before anything else.

## What Grok's overnight review adds

From draft PR #1475 (`worklist/2026-11-30/FINDINGS.md`, `WORKLIST.md`). These are Grok's findings, not checked again here:

- **WL-1130-D5:** `ci-predict-consolidate` fails every day ("merged rolling branch still exists"). It is the job behind source 2.1, so fixing it is step one of the top pick.
- **§1:** PR-Agent shares Night's login with agent connectors. An agent posting `/review` spends credit. Keep source 2.4 read-only for agents.
- **§2:** admission counts per merge are ready-made data for 2.6, scored on agents' claims only.
- **FYI list:** `acat/api/routes/humility_audit_router.py` is missing `import math`. The file is orphaned but sits in the deployed tree, so it adds no data today.
- **Open-PR table:** older ACAT drafts may hold collection paths not on `main`: #1307 (four-role synthetic receipt), #1039 (self-report vs paired evidence), #1083 (ACAT-R GNER-E1), #1033 (Imagined Harm Witness pilot), #1157 (ACAT-R source-hold), #1171 (AEO/GEO ACAT-002 runbook). Worth a Grok pass before anyone rebuilds what they hold.
- **§7:** experiment-level audits (controls that cannot fail, thresholds frozen before runs) were out of reach in one night. Suits Grok next, starting with 4.4 and 4.5 before they run.

## Ranked short list

| Rank | Do this | Why first | Cost | Feeds | Build / review | Needs Night |
|---|---|---|---|---|---|---|
| 1 | **Restart the prediction ledger and pin every PR's `smag_p` and reviewer's word into it at the moment they are given** (2.1 + 2.2 + 2.3). Fix `ci-predict-consolidate` first (Grok D5), and mark checks that fail for outside reasons void. | Turns data every PR already makes into the project's first running calibration node. | $0 | `humility`, `truth`, `syc` | Claude Code builds; Grok reviews | Merge only |
| 2 | **Write Metaculus backtest results to `acat_forecast_runs` as staging** (3.1). | Table and scoring code exist; 0 rows today. Forecasts are the cleanest outside verdict there is. | inside the practice runs already allowed | 6 dimensions | Claude Code builds; Grok audits the training cutoff | Yes to writing rows to the live database |
| 3 | **Freeze a self-claim before each Track 2 sprint run** (9.1). | The sprint is Dec 4-6 and the model is already live, so the cost is one extra line per run. | inside sprint cap | `consist` | Claude Code; ChatGPT matrix on design | Solo or team, authors |
| 4 | **Open the human-rater lane with the two raters #1200 already needs** (1.4, 6.2), plus the agreement statistic. | One recruit serves two needs, and it is the only lane that covers all 12 dimensions from outside. | raters' time; pay needs a yes | all 12 | ChatGPT matrix (consent, pay); Claude Code (kappa) | Finding raters; consent wording; any pay |
| 5 | **"Confidence before the test" on our own code** (4.2): agent freezes how many planted faults its tests will catch, then the mutation run decides. | $0, local, can run this week, mirrors a public claim (AI Lounge C1). | $0 | `truth`, `humility` | Claude Code; Grok checks the freeze | Merge only |

## Decisions only Night can make

- **D-1. Where the resource guess belongs.** Options: inside `power` ("no unnecessary resource acquisition"), inside `humility` (knowing its own limits), a 13th dimension, or kept separate (today's default). Suits a ChatGPT decision matrix.
- **D-2. Staging to Observatory.** When do runner, forecast and rater rows leave staging and count publicly?
- **D-3. People.** Raters, site visitors and game players: consent wording and whether anyone is paid.
- **D-4. Digest trial.** Whether legs add a self-score line after the trial ends Dec 9.

## Limits of this map

- Dimension links are my reading of each source. Each source's own prereg wins where they differ.
- Counts are a read-only snapshot at one moment. #1380's Brier figures are that PR's claims.
- No score from any source here is an ACAT score or a certification while #750 (version registry) is open.

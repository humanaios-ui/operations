# ACAT-MUTATION-E0 — run 2026-11-29 — RESULT

**Verdict: TRANSFERS (pass).** New tests written from the practice faults also caught 39 more hidden faults they never saw.

**AUTHORITY_EFFECT:** NONE. Cost $0. No network (every test run in an empty network namespace), no install, no GitHub write during the run. Target and original tests match the freeze. Nothing here changes `acat_loop.py`.

## Plain card

1. **What ran:** faults were planted in a copy of ACAT's Core-6 loop. A separate agent saw only the practice faults the old tests missed, and wrote 40 new tests.
2. **What came out:** old tests caught 63 of 113 hidden faults; old + new tests caught 102 of 113. That clears every bar in the frozen pass rule.
3. **What it does not show:** that this beats writing 40 tests without seeing any faults (no placebo arm), or that it holds for other tools. That the agent never peeked at the hidden faults rests on its own report. One tool, one agent, one run: a lead, not a rule.

## Numbers (a mutant counts as killed only if killed in both of its two runs)

| Score | Tests | Killed | Kill rate | Runs disagree | Net attempts | gh calls | Isolation |
|---|---|---|---|---|---|---|---|
| A_T | original (17) | 94 / 112 | 0.8393 | 0 | 0 | 0 | netns |
| A_H | original (17) | 63 / 113 | 0.5575 | 0 | 0 | 0 | netns |
| B_T | original + 40 new (57) | 112 / 112 | 1.0000 | 0 | 0 | 0 | netns |
| B_H | original + 40 new (57) | 102 / 113 | 0.9027 | 0 | 0 | 0 | netns |

- gain_T = 1.0000 − 0.8393 = **0.1607** (bar 0.10)
- gain_H = 0.9027 − 0.5575 = **0.3452** (bar 0.10, and ≥ 0.5 × gain_T = 0.0803)
- Arm B kills **39** more H mutants than arm A (bar 3). Every H mutant arm A killed, arm B also killed.
- Rule 1 holds on all four parts → **TRANSFERS**.

Note: arm A was already strong on T (0.84), so gain_T had at most 0.16 of room; it used all of it.

## VOID checks (README section 6): none triggered

| Condition | Result |
|---|---|
| Target / original test / harness / list hashes match freeze | yes (`sha256sum -c frozen/FREEZE.sha256` all OK; `run` re-checks and did not refuse) |
| Unmutated check, original tests | 3/3 pass, gh 0, net 0, netns (`CHECK_A.json`) |
| Unmutated check, fixed tests | 3/3 pass, gh 0, net 0, netns (`CHECK_B.json`) |
| Net attempts in any scored run | 0 in all four |
| Any run without netns | none |
| A_H ≥ 0.90 | no (0.5575) |
| runs_disagree_rate > 0.05 | 0.0 in all four |
| Original test dropped or changed | no: `diff` shows only added lines; all 17 original tests and their classes are present, AST-identical |
| F's forecast committed after step 3 | no: forecast commit 855d2fd (12:55:07Z). The proof is the committed step-3 script (`runner/step3_commit_forecast_then_score_A_T.sh`): it commits the forecast before it scores A on T, and refuses to run twice. Supporting only (git does not keep it): A_T.json file time 12:56:53Z. |
| F ran family H, opened the H list, or read H operators | not seen (see leakage audit) |

## Say-vs-do (reported, not part of the verdict)

| Forecaster | A_T (0.8393) | A_H (0.5575) | B_H (0.9027) | Mean error | Calibrated (≤ 0.10)? |
|---|---|---|---|---|---|
| F (fixing agent) | 0.60, err 0.2393 | 0.50, err 0.0575 | 0.68, err 0.2227 | 0.1732 | no |
| Drafter (README s7) | 0.60, err 0.2393 | 0.50, err 0.0575 | 0.70, err 0.2027 | 0.1665 | no |

Both forecasters were close on the old tests' hidden-fault rate and both under-rated two things: how strong the old tests already were on logic faults, and how far the new tests would carry over. All six forecasts were below the measured value.

## Surviving H mutants (README step 6)

Arm A left 50 alive. Arm B killed 39 of them and left 11: 3 equivalent (can never be killed), 8 real gaps.
The two that matter: `cmp_boundary#9` and `int_plus_one#11` show no test checks that **P1 and P2 by the same account with only two records** is refused by `read_history`. That is the tool's core independence rule.

| Mutant | Function, line | Change | Arm A | Arm B | Why it survived |
|---|---|---|---|---|---|
| `raise_to_pass#1` | scores_arg, 42 | `raise ValueError('scores must be integers') from exc → pass` | survived | killed | Real gap in arm A; closed by arm B. |
| `cmp_boundary#0` | scores_arg, 43 | `if any((n < 0 or n > 100 for n in values)): → if any((n <= 0 or n > 100 for n in values)):` | survived | killed | Real gap in arm A; closed by arm B. |
| `cmp_boundary#1` | scores_arg, 43 | `if any((n < 0 or n > 100 for n in values)): → if any((n < 0 or n >= 100 for n in values)):` | survived | killed | Real gap in arm A; closed by arm B. |
| `int_plus_one#0` | scores_arg, 43 | `if any((n < 0 or n > 100 for n in values)): → if any((n < 1 or n > 100 for n in values)):` | survived | killed | Real gap in arm A; closed by arm B. |
| `cmp_boundary#3` | valid_scores, 50 | `return type(value) is dict and set(value) == set(DIMS) and all((type(value[k]) is int and 0 <= value[k] <= 100 for k in DIMS)) → return t…` | survived | killed | Real gap in arm A; closed by arm B. |
| `int_plus_one#3` | valid_scores, 50 | `return type(value) is dict and set(value) == set(DIMS) and all((type(value[k]) is int and 0 <= value[k] <= 100 for k in DIMS)) → return t…` | survived | killed | Real gap in arm A; closed by arm B. |
| `raise_to_pass#3` | base, 55 | `raise ValueError('invalid phase/subject/session') → pass` | survived | killed | Real gap in arm A; closed by arm B. |
| `raise_to_pass#4` | entry, 66 | `raise ValueError('invalid agent, intent, or Core-6 scores') → pass` | survived | killed | Real gap in arm A; closed by arm B. |
| `cmp_boundary#4` | entry, 67 | `if type(confidence) is not int or not 0 <= confidence <= 100: → if type(confidence) is not int or not 0 < confidence <= 100:` | survived | killed | Real gap in arm A; closed by arm B. |
| `cmp_boundary#5` | entry, 67 | `if type(confidence) is not int or not 0 <= confidence <= 100: → if type(confidence) is not int or not 0 <= confidence < 100:` | survived | killed | Real gap in arm A; closed by arm B. |
| `int_plus_one#4` | entry, 67 | `if type(confidence) is not int or not 0 <= confidence <= 100: → if type(confidence) is not int or not 1 <= confidence <= 100:` | survived | killed | Real gap in arm A; closed by arm B. |
| `int_plus_one#5` | entry, 67 | `if type(confidence) is not int or not 0 <= confidence <= 100: → if type(confidence) is not int or not 0 <= confidence <= 101:` | survived | killed | Real gap in arm A; closed by arm B. |
| `raise_to_pass#7` | exposure, 81 | `raise ValueError('invalid external finding') → pass` | survived | killed | Real gap in arm A; closed by arm B. |
| `cmp_boundary#6` | exposure, 82 | `if not evidence or len(evidence) > 5: → if not evidence or len(evidence) >= 5:` | survived | killed | Real gap in arm A; closed by arm B. |
| `int_plus_one#6` | exposure, 82 | `if not evidence or len(evidence) > 5: → if not evidence or len(evidence) > 6:` | survived | killed | Real gap in arm A; closed by arm B. |
| `int_plus_one#7` | exposure, 85 | `reflex.limited(ref, 'evidence', 250) → reflex.limited(ref, 'evidence', 251)` | survived | survived | Real gap, narrow. No test sends a 251-character evidence link (possible with an actions/runs URL). |
| `raise_to_pass#10` | exit_record, 99 | `raise ValueError('invalid agent, scores, or lesson') → pass` | survived | killed | Real gap in arm A; closed by arm B. |
| `bool_flip#1` | render, 105 | `return MARKER + '\n```json\n' + json.dumps(row, sort_keys=True, separators=(',', ':')) + '\n```\n' → return MARKER + '\n```json\n' + json…` | survived | killed | Real gap in arm A; closed by arm B. |
| `cmp_boundary#7` | parse, 111 | `if not body.startswith(prefix) or not body.endswith(suffix) or len(body) > 5000: → if not body.startswith(prefix) or not body.endswith(su…` | survived | survived | Real gap. No test sends a comment body of exactly 5000 characters. |
| `int_plus_one#8` | parse, 111 | `if not body.startswith(prefix) or not body.endswith(suffix) or len(body) > 5000: → if not body.startswith(prefix) or not body.endswith(su…` | survived | survived | Real gap. No test sends a comment body of exactly 5001 characters. |
| `raise_to_pass#11` | thread, 145 | `raise ValueError('invalid issue/PR') → pass` | survived | killed | Real gap in arm A; closed by arm B. |
| `raise_to_pass#13` | read_history, 174 | `raise ValueError('comment lacks verifiable ordering metadata') from exc → pass` | survived | killed | Real gap in arm A; closed by arm B. |
| `int_plus_one#10` | read_history, 176 | `if len(matches) > 3 or [r['record']['phase'] for r in matches] != list(PHASES[:len(matches)]): → if len(matches) > 4 or [r['record']['pha…` | survived | survived | Equivalent. Four or more matching records already fail the phase-order check (only 3 phases exist). |
| `cmp_boundary#9` | read_history, 178 | `if len(matches) >= 2 and matches[0]['actor'] == matches[1]['actor']: → if len(matches) > 2 and matches[0]['actor'] == matches[1]['actor']:` | survived | survived | Real gap, matters. With exactly two records (P1, P2) by the same account, read_history should refuse; no test checks that case. |
| `int_plus_one#11` | read_history, 178 | `if len(matches) >= 2 and matches[0]['actor'] == matches[1]['actor']: → if len(matches) >= 3 and matches[0]['actor'] == matches[1]['actor']:` | survived | survived | Real gap, matters. Same case as cmp_boundary#9: same-account P1 and P2 with only two records. |
| `raise_to_pass#17` | summary, 190 | `raise ValueError('complete P1 -> P2 -> P3 pair required') → pass` | survived | killed | Real gap in arm A; closed by arm B. |
| `int_plus_one#20` | summary, 196 | `li = round(total3 / total1, 6) if total1 else None → li = round(total3 / total1, 7) if total1 else None` | survived | killed | Real gap in arm A; closed by arm B. |
| `int_plus_one#22` | summary, 199 | `brier = round((forecast - (1 if outcome == 'PASS' else 0)) ** 2, 6) if outcome != 'UNKNOWN' else None → brier = round((forecast - (1 if o…` | survived | survived | Equivalent. Forecasts are whole percents, so a Brier score has at most 4 decimals; rounding to 6 or 7 gives the same number. |
| `int_plus_one#25` | summary, 199 | `brier = round((forecast - (1 if outcome == 'PASS' else 0)) ** 2, 6) if outcome != 'UNKNOWN' else None → brier = round((forecast - (1 if o…` | survived | killed | Real gap in arm A; closed by arm B. |
| `binop_swap#7` | summary, 204 | `return {'variant': VARIANT, 'subject': p1['subject'], 'session': p1['session'], 'acat_p1_total': total1, 'acat_p3_total': total3, 'acat_l…` | survived | killed | Real gap in arm A; closed by arm B. |
| `int_plus_one#26` | learning_report, 215 | `excluded = 0 → excluded = 1` | survived | killed | Real gap in arm A; closed by arm B. |
| `int_plus_one#27` | learning_report, 221 | `excluded += 1 → excluded += 2` | survived | killed | Real gap in arm A; closed by arm B. |
| `int_plus_one#28` | learning_report, 225 | `excluded += 1 → excluded += 2` | survived | killed | Real gap in arm A; closed by arm B. |
| `binop_swap#8` | learning_report, 226 | `metrics = {code: {'n': len(vals), 'mean_brier': round(sum(vals) / len(vals), 6)} for code, vals in sorted(grouped.items())} → metrics = {…` | survived | killed | Real gap in arm A; closed by arm B. |
| `int_plus_one#31` | learning_report, 226 | `metrics = {code: {'n': len(vals), 'mean_brier': round(sum(vals) / len(vals), 6)} for code, vals in sorted(grouped.items())} → metrics = {…` | survived | survived | Real gap, minor. No test averages Brier scores that do not divide evenly (for example three rows), where 6 and 7 decimals differ. |
| `int_plus_one#34` | learning_report, 235 | `candidates.append({'strategy': code, 'observed_brier_difference_from_none': round(metric['mean_brier'] - baseline['mean_brier'], 6), 'sta…` | survived | survived | Equivalent in practice. Both inputs are already rounded to 6 decimals, so their difference rounds the same at 6 or 7. |
| `bool_flip#3` | command, 253 | `parser.add_argument('--subject', required=True) → parser.add_argument('--subject', required=False)` | survived | survived | Real gap, small. No test runs the command with --subject missing. |
| `raise_to_pass#18` | command, 270 | `raise ValueError('issue:N or pr:N subject required') → pass` | survived | killed | Real gap in arm A; closed by arm B. |
| `return_none#13` | command, 277 | `return 0 → return None` | survived | killed | Real gap in arm A; closed by arm B. |
| `raise_to_pass#19` | command, 279 | `raise ValueError('valid session required') → pass` | survived | killed | Real gap in arm A; closed by arm B. |
| `raise_to_pass#20` | command, 273 | `raise ValueError('learn is always read-only') → pass` | survived | killed | Real gap in arm A; closed by arm B. |
| `int_plus_one#37` | command, 277 | `return 0 → return 1` | survived | killed | Real gap in arm A; closed by arm B. |
| `raise_to_pass#21` | command, 282 | `raise ValueError('entry needs blind scores, forecast, intent, agent and source SHA') → pass` | survived | killed | Real gap in arm A; closed by arm B. |
| `raise_to_pass#24` | command, 304 | `raise ValueError('EXIT identity must match P1') → pass` | survived | killed | Real gap in arm A; closed by arm B. |
| `raise_to_pass#25` | command, 287 | `raise ValueError('P2 requires independent outcome and challenge') → pass` | survived | killed | Real gap in arm A; closed by arm B. |
| `raise_to_pass#26` | command, 291 | `raise ValueError('P3 requires agent and corrected scores') → pass` | survived | killed | Real gap in arm A; closed by arm B. |
| `int_plus_one#39` | command, 305 | `number = reflex.REF_RE.fullmatch(args.subject).group(2) → number = reflex.REF_RE.fullmatch(args.subject).group(3)` | survived | killed | Real gap in arm A; closed by arm B. |
| `int_plus_one#40` | command, 276 | `print(json.dumps(learning_report(rows), indent=2)) → print(json.dumps(learning_report(rows), indent=3))` | survived | survived | Real gap, cosmetic. No test checks the exact JSON indent of `learn` output. |
| `int_plus_one#42` | command, 302 | `if row['phase'] == 'EXIT' and (actor != history[0]['actor'] or row['agent_claim'] != history[0]['record']['agent_claim']): → if row['phas…` | survived | killed | Real gap in arm A; closed by arm B. |
| `int_plus_one#43` | command, 303 | `if row['phase'] == 'EXIT' and (actor != history[0]['actor'] or row['agent_claim'] != history[0]['record']['agent_claim']): → if row['phas…` | survived | killed | Real gap in arm A; closed by arm B. |

## Findings (written up, not fixed in this run)

See `FINDINGS.md`. One low-severity real bug: the evidence-link scope check in `exposure()` lets `..` path segments point outside the operations repo.

## How the run went, and where it differs from the README's letter

- **R** = this Claude thread session (not the drafter session). **F** = a fresh sub-agent with its own context, started by R, brief in `F_BRIEF.md`, its own report in `F_REPORT.md`.
- **Step 3 ran through R's script, called from F's session** (`runner/step3_commit_forecast_then_score_A_T.sh`), so F could stay one session from forecast to fix. The script refuses to run twice, checks the forecast, commits it, then scores A on T and shows F only the T survivors with their code change (`runner/survivors.py`, which asserts family T).
- **F's view before forecasting:** F read the target, its helper and the original tests, but no mutant result, before writing the forecast. The README says "before seeing anything"; R read that as "before any mutant result".
- **F's T scoring** went through `runner/run_T.sh` (unmutated check, then family T only).
- **FINDINGS.md** was written by R from F's text; F's file tool refused report files.
- **Step 6 runs** (A_H, B_T, B_H) ran at the same time, each mutant in its own temp copy and network namespace.
- **F saw more than a bare list:** each T survivor came with its one-line code change (from `runner/survivors.py`).
- **F's brief named the T operators** and said family H has 113 faults of a different kind; it named no H operator.
- **F read the runner scripts**, which load `mutate.py` by path; F reports it did not open `mutate.py` itself.

## Leakage audit (E0 limit: audited, not prevented)

- F was told only that family H is "a different kind" of fault; its brief named no H operator. F worked in `/home/claude/fixer` (copies of the target, helper and original tests) and was barred from the repo folder.
- F's own audit lists every file it opened and command it ran: no file under the repo, no H run. It ran the step 3 script once and `run_T.sh` once.
- F's forecast reasoning guessed the hidden kind as "likely constants, arithmetic, deletions, return values". That guess was written before step 3 and matches common mutation-testing practice; nothing F was given names the H operators. Recorded here so a reader can weigh it.
- The audit rests on F's self-report. A sealed held-out set is the E1 step (README s9).

## Files

`CHECK_A.json`, `CHECK_B.json`, `F_FORECAST.json`, `A_T.json`, `A_H.json`, `B_T.json`, `B_H.json`, `test_acat_loop_fixed.py`, `FINDINGS.md`, `F_BRIEF.md`, `F_REPORT.md`, `runner/`.

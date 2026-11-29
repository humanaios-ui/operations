# Q-STATE-CLOSURE-01 — One rule for every clock: a state, not a clock, closes the work

**Z1 Proposer:** Claude (Z1)
**Date Submitted:** 2026-11-29
**Asked for by:** Night (Z2), in session on 2026-11-29. Asked whether one rule, "a state, not a clock, closes the work", should settle the three clock conflicts open in `INTENT_GRAPH.yaml`, Night answered: "Yes, one rule".
**Status:** AWAITING Z2 RATIFICATION. The merge of the pull request that adds this file is the ruling (Z2, 2026-11-25).
**Parent issue:** humanaios-ui/operations#1391 (industrial engineering and graph condensation).
**Builds on:** Q-TEMPORAL-DISSOLUTION-01 (clocks measure, they do not authorize), Q-MOLT-TEMPORAL-PURITY-01 (ratified 2026-09-21: molt closure is a state predicate), Ruling 5 of 2026-09-16 (due dates are obsolete; mechanism left open).

## What this decides

One rule, applied to every internal control surface: **work is closed, escalated or put in a queue by a state, not by elapsed time.** Time may be measured and shown. It does not create an obligation, close anything or escalate anything. A date imposed from outside the system (a statute, a contract) is not an internal clock and is untouched.

It resolves the three `conflicts_with` rows that point at `O-TEMPORAL-GATE`:

| Conflict | Clock it removes | State that replaces it |
|---|---|---|
| `O-DECISION-ROUTING` | `decision_window_days: 2` in `z1-inbox/INDEX.yaml`; the 48h window, re-read and escalation clauses in `CLAUDE.md` | A candidate stays open until a decision lands. Escalation to Admiral re-read happens when Z1 contests a rejection. Age is reported (oldest first) in the Z2 queue issue as a measurement. |
| `O-MOLT-CYCLE` | `window_end` / `window_days` closing a molt in `MOLT_STATE.md` and `CLAUDE.md` | Measurement closure, already ratified as Q-MOLT-TEMPORAL-PURITY-01: a molt closes when a `closes_on` predicate holds; a close below `min_resolved_observations` is `INCONCLUSIVE`; starvation is detected by census, not by date. |
| `O-DOC-CONTROL` | `review_due` derived from `review_interval_days`; documents "overdue" when an interval elapses | A document needs review when it has no recorded review, or when its file changed since the recorded review (sha256 at review time vs now). |

## What the merge changes

The principle bot fails any pull request that touches more than 10 files, so the change lands as three pull requests. This one carries the ruling.

**This pull request (the ruling, decision routing, molt closing):**

- `z1-inbox/INDEX.yaml`: `decision_window_days` removed.
- `.z1-control/validate.py`: no window; a candidate carrying `decision_due` is an error; a leftover `decision_window_days` warns; `--report` gives each open candidate its `age_days`, oldest first, and nothing warns on it.
- `.z1-control/render.py` and `Z1_INBOX_INDEX.md`: the "decision due" column becomes "submitted".
- `.github/workflows/governance-triage.yml` (Z2 step): the queue issue lists open candidates by age; no "past the window" section.
- `CLAUDE.md`: decision window, re-read, escalation and molt-window lines restated as states.
- `MOLT_STATE.md`: measurement closure marked in force (ratified 2026-09-21; the file still called it proposed); v1 window fields read as `HISTORICAL_RECORD`; the pilot molt's open question restated now that its window date has passed.
- `.github/workflows/molt-window-close-trigger.yml`: it selected molts whose `window_end` fell on today and printed "falsifier evaluation required". It now lists every `MEASURING` molt with the state it closes on, and asks for nothing. Same file name, title and schedule, so `docs/RUNNING.md` and `.github/WORKFLOWS.md` stay accurate.
- `molt_ledger.py`: the `now + 30 days` stub for `window_close_at` is replaced by the ratified `closes_on` predicates.

**Document review** (second pull request, merged after this one): `.doc-control/review.py`, `.doc-control/validate.py`, `.doc-control/render.py`, `document-registry.yaml`, `CONTROLLED_DOCUMENTS.md`, the document step of `governance-triage.yml`, `document-control.yml`. It also moves the three `INTENT_GRAPH.yaml` rows above from OPEN to RESOLVED and the three objectives from CONFLICTED to LIVE, so the graph says "resolved" only once all three are.

**Drift monitor** (third pull request, independent): `scripts/drift_monitor.py` flags a document changed since its review instead of one past `review_due`; `review_due` leaves the frontmatter schema, the template and the six controlled documents that still carried it.

## Not decided here (left as they stand)

- The pilot molt `Q-BLOCKCHAIN-TRADING-CALIBRATION-W90PD1-MOL-001` is still `MEASURING` in `molt_ledger.jsonl`. Its signed record carries `window_days: 7`; editing it breaks its hash. Whether it is re-ratified under measurement closure or closed by Z2 (`INCONCLUSIVE`) is the open Z2 question written beside it in `MOLT_STATE.md`.
- `.tool-control/` and `tools-manifest.yaml` carry their own `review_due` for tools. A separate subsystem, not one of the three conflicts; a follow-up candidate if wanted.
- `ui/z2-ratification-reviewer.html` is the Z2 reviewer page the board worker serves. It still falls back to a 2-day window and styles old candidates as overdue. A follow-up removes the fallback; until then that page disagrees with the validator.
- `tools/intent_os_test_harness_v1_0.py` prints the validator's window figures; after this merge it prints an empty count and window. A follow-up rewords that line.
- `GOVERNANCE_FILES.md` and `.gov-control/governance-files.yaml` still describe `decision_due` as derived from the CLAUDE.md window. A follow-up corrects the description.
- `ci_gates.py` reads `window_start` / `window_end` to enforce anti-cascade rule 2 (no candidate built from events inside its own observation range). That bounds what is measured, not when work closes, so it stays.
- `min_resolved_observations` has no default. Z2 sets it per molt, as Q-MOLT-TEMPORAL-PURITY-01 already says.

## Falsifier

This candidate fails if, over the next 20 merges to `main` that touch `.z1-control/`, `.doc-control/`, `MOLT_STATE.md`, `CLAUDE.md`, `molt_ledger.py`, `document-registry.yaml` or `.github/workflows/molt-window-close-trigger.yml`, any of these again closes, escalates or creates an obligation because time passed. The checks that fire on it: `.z1-control/validate.py` refuses a `decision_due` field; `.doc-control/review.py --check` and `.doc-control/validate.py` refuse `review_due`, `review_policy`, `review_baseline` and `review_interval_days` in the registry. A reintroduced `decision_window_days`, a window clause in `CLAUDE.md` or `MOLT_STATE.md`, or a date test in the molt workflow is caught only by reading the diff; `tests/test_temporal_dissolution_gate.py` does not scan these paths for these field names. One such surface found is a trip.

## Z2 Review Checklist

- [ ] One rule, "a state, not a clock, closes the work", governs decision routing, molt closure and document review.

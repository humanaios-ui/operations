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

This pull request (decision routing, molt text, this ruling, the graph):

- `z1-inbox/INDEX.yaml`: `decision_window_days` removed.
- `.z1-control/validate.py`: no window; a candidate carrying `decision_due` is an error; a leftover `decision_window_days` warns; `--report` gives each open candidate its `age_days`, oldest first, and nothing warns on it.
- `.z1-control/render.py` and `Z1_INBOX_INDEX.md`: the "decision due" column becomes "submitted".
- `.github/workflows/governance-triage.yml` (Z2 step): the queue issue lists open candidates by age; no "past the window" section.
- `CLAUDE.md`: decision window, re-read, escalation and molt-window lines restated as states.
- `MOLT_STATE.md`: measurement closure marked in force (it was ratified on 2026-09-21 and the file still called it proposed); v1 window fields read as `HISTORICAL_RECORD`.
- `INTENT_GRAPH.yaml` / `INTENT_GRAPH.md`: the three rows above move OPEN → RESOLVED; `O-DECISION-ROUTING`, `O-MOLT-CYCLE` and `O-DOC-CONTROL` move CONFLICTED → LIVE.

Companion pull requests, split only because the principle bot caps a pull request at 10 files:

- Document review: `.doc-control/review.py`, `.doc-control/validate.py`, `.doc-control/render.py`, `document-registry.yaml`, `CONTROLLED_DOCUMENTS.md`, the document step of `governance-triage.yml`, `document-control.yml`.
- Drift monitor: `scripts/drift_monitor.py` flags a document changed since its review instead of one past `review_due`; schema and template drop `review_due`.

## Not decided here (left as they stand)

- The pilot molt `Q-BLOCKCHAIN-TRADING-CALIBRATION-W90PD1-MOL-001` in `MOLT_STATE.md` carries `window_days: 7` inside a signed record. Editing it breaks its hash. Whether it is re-ratified under measurement closure or runs to closure under v1 stays the open Z2 question already written beside it.
- `.tool-control/` and `tools-manifest.yaml` carry their own `review_due` for tools. A separate subsystem, not one of the three conflicts; a follow-up candidate if wanted.
- `min_resolved_observations` has no default. Z2 sets it per molt, as Q-MOLT-TEMPORAL-PURITY-01 already says.
- Read-only snapshots that still mention the window (`ui/z2-ratification-reviewer.html`, the test harness's printed queue line) read missing fields with a fallback and are not changed here.

## Falsifier

This candidate fails if, over the next 20 merges to `main` that touch `.z1-control/`, `.doc-control/`, `MOLT_STATE.md`, `CLAUDE.md` or `document-registry.yaml`, any live control surface in decision routing, molt closure or document review again closes, escalates or creates an obligation because time passed. Checked at each such merge by `tests/test_temporal_dissolution_gate.py` (PR-diff scan), by `.z1-control/validate.py` (a `decision_due` field is an error) and by `.doc-control/review.py --check` (a `review_due` field is an error). One such surface found is a trip.

## Z2 Review Checklist

- [ ] One rule, "a state, not a clock, closes the work", governs decision routing, molt closure and document review.

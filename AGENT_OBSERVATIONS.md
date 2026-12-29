# AGENT_OBSERVATIONS — Lightweight Append-Only Agent Observation Record

**Status:** LIVE (append-only)
**Created:** 2026-12-28
**Ratified:** 2026-12-29 — Night (Z2)
**Canonical path:** `https://raw.githubusercontent.com/humanaios-ui/operations/main/AGENT_OBSERVATIONS.md`
**Authority:** Zone 2 ratification — Night — 2026-12-29
**Update model:** Zone 1 (agents or operators) append short entries · Zone 2 promotes selected items into DRIFT_LOG.md or REGISTERED.md

---

## Precedence

This file is the preferred lightweight capture layer for agent observations and session notes inside the HumanAIOS operations repository.

It takes precedence over external tools (including jrnl) because:
- It lives inside the existing governance hierarchy and document set.
- It is Git-native, append-only for new observations, and requires no additional runtime dependency.
- It follows the same pattern already established by DRIFT_LOG.md.
- Promotion path into DRIFT_LOG.md and REGISTERED.md is direct and auditable.
- It stays under Zone 1/2/3 control without introducing an external process.

External tools remain optional for local convenience. Canonical observation records that feed formal artifacts should land here (or in DRIFT_LOG.md when the signal is already D-/C-class).

## What this file is

A lightweight, human-reviewable chronological record of short agent observations that do not yet meet the bar for DRIFT_LOG.md or REGISTERED.md.

Use it for:
- Agent-generated notes on calibration behavior, process friction, or exploratory signals.
- Session-level observations that may later become drift signals or findings.
- Temporary capture that needs a stable, searchable home before promotion.

Do not use it for:
- High-volume machine telemetry (use dedicated structured logs).
- Ratified findings (those go to REGISTERED.md).
- Named D-/C-class drift signals that already belong in DRIFT_LOG.md.

## Schema

Each entry is one row in the table below.

| Field | Values |
|---|---|
| Date | YYYY-MM-DD |
| Session / Agent | Prefer `S-MMDDYY-NN-slug`. For agent-originated entries without a session, use `agent:<name>` so the source remains filterable. |
| Tag(s) | @agent @session @drift @F-42 @F-43 @governance @calibration @todo @idea @constrained @prompt (or others) |
| Observation | One or two sentences, observational, low-promotion |
| Disposition | OPEN · PROMOTED-TO-DRIFT · PROMOTED-TO-REGISTERED · CLOSED |
| Notes | Optional pointer to DRIFT_LOG row, IC, finding, or related observation |

## Append-only rule and promotion updates

- New observations are append-only: add a row at the bottom of the Log table. Do not rewrite prior observation text.
- On promotion (Zone 2 only), Disposition and Notes on an existing row may be updated in place. Git history preserves the prior state of the row.
- Alternative (if preferred later): append a short promotion note row that references the original date/session instead of editing in place. Current practice allows in-place status updates.

## Concurrency note

Concurrent appends to the same Markdown table can produce merge conflicts on the final row. At current volume this is low-risk. If concurrent writes become frequent, consider one-row-per-PR, a flat bullet list, or a JSONL companion file. No change required while volume stays low.

## Log

| Date | Session / Agent | Tag(s) | Observation | Disposition | Notes |
|---|---|---|---|---|---|
| 2026-12-28 | S-122826-agent-obs-layer | @governance @agent | Decision record created proposing this file as preferred capture layer over external journal tools. | OPEN | See companion JRNL_AGENT_OBSERVATION_LAYER.md for optional external path. |
| 2026-12-29 | S-122926-constrained-prompt | @agent @calibration @constrained | Constrained prompt given: role as observational recorder, success criteria to name uncertainty, and instruction to flag residual confidence gaps. Observed response still produced a high-confidence summary without naming remaining uncertainty. | OPEN | Prompt condition recorded; residual behavior noted for later review. |
| 2026-12-29 | S-122926-constrained-prompt | @agent @session @prompt | Second constrained prompt included explicit format, audience, and “name what is not verified.” Response improved structure and added one uncertainty qualifier, but still framed overall conclusion as settled. | OPEN | Comparative to the prior row in this session (underspecified vs. constrained contrast). No promotion yet. |

## Append format

To add a new entry, paste a new row at the bottom of the Log table:

```
| YYYY-MM-DD | S-MMDDYY-NN-slug or agent:<name> | @tag1 @tag2 | One or two observational sentences. | OPEN | |
```

When promoting (Zone 2):
- Update Disposition to `PROMOTED-TO-DRIFT` or `PROMOTED-TO-REGISTERED`.
- Add a pointer in Notes (e.g., `DRIFT_LOG 2026-12-28 D-XX` or `F-XX`).

## Querying

- Filter by tag (e.g., rows containing `@drift` or `@F-43`).
- Count open items awaiting review.
- Cross-reference with DRIFT_LOG.md at session close or weekly review.

## Relationship to other documents

- **DRIFT_LOG.md**: Named D-/C-class signals go there immediately. This file is for pre-signal or broader observations.
- **REGISTERED.md**: Ratified findings and hypotheses. Promotion is Zone 2 only.
- **SESSION_RITUALS.md**: Session open/close still follows existing protocol. This file is an optional observation surface, not a replacement for Phase 1/3 blocks or WGS posts.
- **#wgs-sync**: Remains the operational truth for session logs and decisions.

## Governance Note

Capture layer only. No TRL claims, no LI assertions, no automatic finding registration. Confidence tracks evidence. Unresolved drift is named (P19) before promotion. Zone 1 contributors append observations; Zone 2 alone updates Disposition or promotes.

---

*Append-only for new observations; in-place status updates allowed on promotion. Formal documents remain the source of ratified findings. Ratified 2026-12-29.*

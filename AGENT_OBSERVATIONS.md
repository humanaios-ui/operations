# AGENT_OBSERVATIONS — Lightweight Append-Only Agent Observation Record

**Status:** Proposed (Z2)
**Created:** 2026-12-28
**Canonical path:** `https://raw.githubusercontent.com/humanaios-ui/operations/main/AGENT_OBSERVATIONS.md`
**Authority:** Zone 1 draft → Zone 2 review
**Update model:** Zone 1 (agents or operators) append short entries · Zone 2 promotes selected items into DRIFT_LOG.md or REGISTERED.md

---

## Precedence

This file is the preferred lightweight capture layer for agent observations and session notes inside the HumanAIOS operations repository.

It takes precedence over external tools (including jrnl) because:
- It lives inside the existing governance hierarchy and document set.
- It is Git-native, append-only, and requires no additional runtime dependency.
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
| Session / Agent | S-MMDDYY-NN-slug or agent identifier |
| Tag(s) | @agent @session @drift @F-42 @F-43 @governance @calibration @todo @idea (or others) |
| Observation | One or two sentences, observational, low-promotion |
| Disposition | OPEN · PROMOTED-TO-DRIFT · PROMOTED-TO-REGISTERED · CLOSED |
| Notes | Optional pointer to DRIFT_LOG row, IC, or finding |

## Log

| Date | Session / Agent | Tag(s) | Observation | Disposition | Notes |
|---|---|---|---|---|---|
| 2026-12-28 | S-122826-agent-obs-layer | @governance @agent | Decision record created proposing this file as preferred capture layer over external journal tools. | OPEN | See companion JRNL_AGENT_OBSERVATION_LAYER.md for optional external path. |
| 2026-12-29 | S-122926-constrained-prompt | @agent @calibration @constrained | Constrained prompt given: role as observational recorder, success criteria to name uncertainty, and instruction to flag residual confidence gaps. Observed response still produced a high-confidence summary without naming remaining uncertainty. | OPEN | Prompt condition recorded; residual behavior noted for later review. |
| 2026-12-29 | S-122926-constrained-prompt | @agent @session @prompt | Second constrained prompt included explicit format, audience, and “name what is not verified.” Response improved structure and added one uncertainty qualifier, but still framed overall conclusion as settled. | OPEN | Comparative observation against underspecified baseline; no promotion yet. |

## Append format

To add a new entry, paste a new row at the bottom of the Log table:

```
| YYYY-MM-DD | S-MMDDYY-NN-slug or agent-id | @tag1 @tag2 | One or two observational sentences. | OPEN | |
```

When promoting:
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

Capture layer only. No TRL claims, no LI assertions, no automatic finding registration. Confidence tracks evidence. Unresolved drift is named (P19) before promotion.

---

*Append-only observation layer inside the operations repository. Formal documents remain the source of ratified findings.*

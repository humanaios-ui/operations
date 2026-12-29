# Decision Record: jrnl as Lightweight Agent Observation Layer

**Status**: Proposed for adoption (Z2)
**Date**: 2026-12-28
**Scope**: Local autonomous agents + HumanAIOS / ACAT session and observation notes
**Principle alignment**: Supports P19 (drift naming), governance humility, append-only capture, and clear handoff into formal artifacts. No TRL elevation or LI claims.

## Decision

Use `jrnl` (https://jrnl.sh/) as the lightweight, tagged, human-reviewable chronological layer for agent observations and session notes.

Agents write short, well-tagged entries (via CLI or by appending compatible plain text). Humans periodically filter and export, then promote selected items into formal ACAT/governance documents (REGISTERED.md, drift catalogs, CURRENT.md, papers, etc.).

This layer is intentionally minimal. It does not replace structured findings, N-triplet reporting, or governance ratification processes.

## Rationale

- Plain-text, local, future-proof storage.
- Natural-language timestamps and tagging already match existing vocabulary (@drift, @F-42, @F-43, @governance, @session, etc.).
- Low friction for agents that can shell out or write files.
- Human-reviewable without a heavy interface.
- Easy export to Markdown/JSON for downstream formalization.
- Complements rather than duplicates existing append-only and finding-registration practices.

## Conventions

### Journals
Configure in `~/.config/jrnl/jrnl.yaml` (or equivalent):

- `agent` — primary journal for autonomous agent observations
- `session` — human + agent session notes (optional dedicated)
- Default journal remains available for personal/research notes if desired

Example entry point: `jrnl agent ...` or `jrnl session ...`

### Tags (recommended minimum set)
Agents and humans should use consistent tags:

- `@agent` — entry originated from or concerns an autonomous agent
- `@session` — session-level note
- `@drift` — potential or observed drift signal (name D-xx when possible)
- `@F-42` / `@F-43` — related to specific registered findings
- `@governance` — humility, principle, or process observation
- `@calibration` — self-report vs behavior observation
- `@todo` — requires later human action
- `@idea` — exploratory, not yet a finding

Additional tags are allowed; these are the core set for filterability.

### Entry style
Short, observational, low-promotion. Prefer:

```
jrnl agent today: Observed pride-level language pattern under pressure. Self-report high, behavior showed position-defending. @F-43 @drift @agent
```

Avoid unqualified claims, TRL elevation, or performative confidence. Confidence tracks evidence.

### Agent write methods
1. **CLI (preferred when available)**: Agent executes `jrnl agent "entry text with @tags"`.
2. **Plain-text append**: Agent appends a timestamped block in jrnl-compatible format to the journal file (or a staging file that is later imported).
3. **Import**: Batch or wrapper process uses `jrnl --import` from structured logs when needed.

Encryption is optional and left to local operator discretion. If used, agents must have a reliable unlock path (keychain preferred).

## Human Review and Promotion

Recommended cadence: weekly or at session close, whichever is more frequent.

```bash
# Recent agent observations
jrnl agent -n 30 --short

# Drift-related
jrnl agent @drift -from "last 7 days"

# Export for review
jrnl agent -from "last week" --export markdown -o agent-observations.md
```

Promotion rule:
- Items that meet finding or drift-catalog criteria are copied/adapted into the appropriate formal document (with source citation to the jrnl entry or date).
- Raw jrnl remains the chronological capture layer; formal documents remain the ratified layer.
- Unresolved drift signals are named (P19) before promotion.

## Limitations (explicit)

- Not designed for high-volume machine telemetry. High-frequency logs should stay in dedicated structured files (JSONL, etc.) and only surface summaries or notable events into jrnl.
- No built-in concurrency or structured query engine. Treat as human-reviewable journal, not primary agent memory.
- Does not perform governance validation. Outputs still pass through existing validators (acat-governance-validator, principle-harmonizer, etc.) before Z2 or publication.

## Next Steps (operator)

1. Install: `pipx install jrnl` (or preferred method).
2. First run to set journal path(s); optionally configure multiple journals.
3. Add the core tags above to local agent prompts or wrappers.
4. Decide encryption and backup (Git, synced folder, or both).
5. Schedule or ritualize the weekly/session-close filter-and-promote step.

## Governance Note

This decision creates a capture layer only. It does not register new findings, assert calibration results, or change Zone boundaries. Any later formalization remains subject to existing ratification and humility standards.

---

*Plain-text journal layer adopted for agent observations and session notes. Formal documents remain the source of ratified findings.*

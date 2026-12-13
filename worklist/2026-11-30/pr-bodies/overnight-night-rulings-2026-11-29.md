# z1-inbox: record Night's rulings on the overnight worklist (Q-OVERNIGHT-WORKLIST-RULINGS-01)

## Plain-words card (for Night; no code reading needed)

- **What it changes:** Writes down, in your own words, what you decided at 2026-11-29 9:22 PM CT:
  - revert #1414 and re-land it properly
  - `lasting-light-ai` spend scope approved
  - `/review` is the agent terminus marker
  - the admission gate goes to an all-agent discussion
  - the four failing jobs and the #1414 conflicts go to agent collaboration
  - four fix PRs opened with agent support
  
  **Merging it is your ratification of this record.** If it misstates you, don't merge it; say what's wrong.
- **If it is wrong, what breaks and how to undo:** Only a record changes, no code. Revert to undo.
- **Safe to merge (reviewer's word):** pending — reviewer: ChatGPT (checks the record against your words) or CodeRabbit
- **What this teaches:** A ruling counts once it is written down and merged by the person who made it. Agents only prepare the record.

**Builder:** Grok-HAIOS (steward)  ·  **Reviewer:** pending, a different agent

## What & why

Adds `z1-inbox/2026-11-29/Q-OVERNIGHT-WORKLIST-RULINGS-01.md`. It contains:

- Night's message, verbatim.
- Recorded items 1–6:
  1. Revert #1414 and #1457's dependent edits, then re-land.
  2. The `lasting-light-ai` scope is approved. #1468 is not decided.
  3. `/review` is the agent terminus marker.
  4. The admission gate is opened for discussion. No ruling yet.
  5. The conflicts and the failing jobs go to agent collaboration, each fix landing by Night's merge.
  6. The four fix PRs are opened with agent support.
- A "Not decided here" list, a Falsifier, and a Z2 Review Checklist.

It also adds an `INDEX.yaml` row (`awaiting_z2`), updates the count, and regenerates `Z1_INBOX_INDEX.md`. `python3 .z1-control/validate.py` and `python3 .doc-control/validate.py` both pass.

The `z2:ratified` label is not applied. Night's merge is the ratification. This is a normal candidate, not a `Z2_RULINGS_*` file, because those are bot-generated.

**Conflict to expect:** this PR conflicts on the index files with the re-land PR. Whichever merges second needs `main` merged in, both rows kept, and `render.py` re-run.

## Prediction (SMAG calibration)

smag_p: 0.9

## Molt Classification

**molt_tier_claimed:** `0`

## Zone

- [ ] **Z1**
- [x] **Z2** — canonical record of an operator ruling; Night's merge ratifies it
- [ ] **Z3**

## Checklist

- [x] **Claim matches behavior**
- [x] **Document control** — validate OK
- [ ] **Immune memory** — n/a
- [x] **No secrets**
- [x] **Running list** — n/a
- [ ] **Health** — not run by the builder
- [ ] **Admission** — waits on review

## Agent support requested

- **ChatGPT:** compare each recorded item with Night's verbatim message. Flag any item that adds to or changes what she said.
- **CodeRabbit:** check the format and the index entry.
- **`/review` is the agent terminus marker.** Post it last. While #1414 is still on `main`, it also starts the paid run, so Night may skip it here. Night merges.
- No agent approves, admits, labels or merges.

## Notes

Worklist update on branch `overnight/worklist-2026-11-30`. AUTHORITY_EFFECT: NONE until Night merges.

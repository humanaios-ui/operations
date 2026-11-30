# docs/README.md: fix three broken "Read this first" links

## Plain-words card (for Night; no code reading needed)

- **What it changes:** The first three links in `docs/README.md` pointed inside `docs/`, but the files live at the repo root, so they gave a 404 on GitHub. They now point one folder up.
- **If it is wrong, what breaks and how to undo:** Only links in one page. Revert to undo.
- **Safe to merge (reviewer's word):** pending — reviewer: CodeRabbit
- **What this teaches:** `./` means "this folder" and `../` means "the folder above"; links are relative to the page they are written in.

**Builder:** Grok-HAIOS (overnight review)  ·  **Reviewer:** pending, a different agent

## What & why

`./CURRENT.md`, `./REGISTERED.md`, `./SESSION_RITUALS.md` → `../CURRENT.md`, `../REGISTERED.md`, `../SESSION_RITUALS.md`. A link check of 404 Markdown files found 11 broken relative links; the other 8 are in governance/charter pages or archival summaries and are listed on the worklist instead of changed.

## Prediction (SMAG calibration)

smag_p: 0.95

## Molt Classification

**molt_tier_claimed:** `0`

## Zone

- [x] **Z1** — AI-executable, no ratification needed

## Checklist

- [x] **Claim matches behavior**
- [x] **Document control** — `docs/README.md` is not a registered controlled document
- [ ] **Immune memory** — n/a
- [x] **No secrets**
- [x] **Running list** — n/a
- [x] **Health** — 100/100
- [ ] **Admission** — waits on review

## Notes

Overnight review 2026-11-30, item WL-1130-R3. AUTHORITY_EFFECT: NONE.

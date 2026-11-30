# workflow-path-validation: pass the PR title to the telemetry step as data

## Plain-words card (for Night; no code reading needed)

- **What it changes:** One CI workflow pasted each PR's title straight into a small Python script. A title with a double quote (`"`) breaks that script and turns the check red; a crafted title could run code inside the job. The title now arrives as data (an environment variable), which is GitHub's recommended pattern.
- **If it is wrong, what breaks and how to undo:** Only the telemetry file this check uploads. Validation itself is unchanged. Revert to undo.
- **Safe to merge (reviewer's word):** pending — reviewer: CodeRabbit
- **What this teaches:** Never paste outside text into a script; hand it over as a variable so it can only ever be text.

**Builder:** Grok-HAIOS (overnight review)  ·  **Reviewer:** pending, a different agent

## What & why

`.github/workflows/workflow-path-validation.yml`: adds `env: PR_TITLE: ${{ github.event.pull_request.title }}` to the telemetry step and reads `os.environ["PR_TITLE"]`. `actionlint` 1.7.12 no longer flags this file; `tools/workflow_path_validator.py` passes on it.

Same pattern still exists in `governance-files.yml` (line 99) and `mesh-sync-batch.yml` (lines 40, 113, 119). Those are governance-path workflows, so they are on the worklist for a decision rather than changed here. `mesh-sync-batch.yml` line 40 also has a logic bug (it pipes an assignment into `grep`, so the decision ID is always empty).

## Prediction (SMAG calibration)

smag_p: 0.80

## Molt Classification

**molt_tier_claimed:** `2` — `.github/workflows/` is a gate path. Tier 2 asks for a registry entry and an ADV run; neither is done here. Night/Z2 decides whether to require them or waive them for a quoting-only change.

## Zone

- [x] **Z1** — AI-executable, no ratification needed (Tier 2 paperwork open, see above)

## Checklist

- [x] **Claim matches behavior**
- [x] **Document control** — n/a
- [ ] **Immune memory** — candidate: "untrusted text pasted into a run script"
- [x] **No secrets**
- [x] **Running list** — n/a (no timer change)
- [x] **Health** — 100/100
- [ ] **Admission** — waits on review and the Tier 2 decision

## Notes

Overnight review 2026-11-30, item WL-1130-R4. AUTHORITY_EFFECT: NONE.

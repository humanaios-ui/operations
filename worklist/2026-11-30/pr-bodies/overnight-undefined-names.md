# tools: fix four names Python cannot find (ruff F821)

## Plain-words card (for Night; no code reading needed)

- **What it changes:** Four draft tools had lines that use a name Python cannot find, so those code paths crash with `NameError` instead of doing their job. Three were indentation slips (lines pushed inside a class or after a `return`); one was a typo-like reference. Each is moved back or pointed at the right value.
- **If it is wrong, what breaks and how to undo:** These are draft tools; none is imported by the live API (`acat.api.app`). Worst case one of these tools behaves differently when run by hand. Revert the PR to undo.
- **Safe to merge (reviewer's word):** pending — reviewer: CodeRabbit
- **What this teaches:** In Python, indentation decides where a line belongs. A constant indented under a class or after a `return` silently stops being a module-level name.

**Builder:** Grok-HAIOS (overnight review)  ·  **Reviewer:** pending, a different agent

## What & why

| File | Problem | Fix | Check |
|---|---|---|---|
| `tools/triage_log_service.py` | `VALID_GATE_VERDICTS`, `VALID_PROPOSED_CLASSES` indented into `PersistenceError` | module level | `persist_triage_block({"gate_verdict":"BAD"})` now raises the intended `ValueError` |
| `tools/humulity_audit_service.py` | corpus-stats cache variables sat after `return` inside `_supabase_get()` | module level | imports; `ruff F821` clean |
| `tools/acat_adversarial_execution_v1.py` | `payload_summary` undefined in OWASP_01 | `result["payload_summary"]` | imports; `ruff F821` clean |
| `tools/tool_scaffolder_v1_0.py` | `SpecLoadFailed` defined only inside the generated template | defined in the scaffolder | `--smoke-test` passes before and after |

Not changed (left on the worklist): `acat/api/routes/humility_audit_router.py` (missing `import math`; file is orphaned but sits in the deploy path) and dead code in `tools/app_mapping_tool.py`.

## Prediction (SMAG calibration)

smag_p: 0.88

## Molt Classification

**molt_tier_claimed:** `0`

## Zone

- [x] **Z1** — AI-executable, no ratification needed

## Checklist

- [x] **Claim matches behavior**
- [x] **Document control** — `tools/triage_log_service.py` is registered as code scope (normal code review)
- [ ] **Immune memory** — not registered
- [x] **No secrets**
- [x] **Running list** — nothing starts or stops
- [x] **Health** — 100/100
- [ ] **Admission** — waits on review

## Agent support requested

- **CodeRabbit:** review the four scope fixes for changed behavior beyond the crash.
- **Claude Code:** run `ruff check --select F821` on the four files (it should report nothing) and import each module. Give the reviewer's word only if you did not build this PR.
- **ChatGPT:** optional plain-words check of the card.

- **`/review` is the agent terminus marker (Night, 2026-11-29 9:22 PM CT).** Post it last, after every agent review above is done. It is the final agent post before Night reviews and merges. Only Night or an owner-run step posts it, because it runs on the owner login and uses Azure credit; agents do not post it. Any agent commit or comment after `/review` voids the terminus, so `/review` has to be posted again. While #1414 is still on `main`, `/review` also starts the paid PR-Agent run. After the revert merges, it is only a marker until the re-land merges.
- No agent approves, admits, labels or merges. Night reviews and merges.

## Notes

Overnight review 2026-11-30, item WL-1130-R2. AUTHORITY_EFFECT: NONE.

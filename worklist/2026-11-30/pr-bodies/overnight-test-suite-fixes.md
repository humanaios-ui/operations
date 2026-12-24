# Tests: two full-suite failures with obvious causes

## Plain-words card (for Night; no code reading needed)

- **What it changes:** Two test files only. Four system-graph tests opened a file in one machine's home folder (`/home/claude/...`), so they failed everywhere else; they now read the copy in the repo. A second test broke only when the whole suite runs together, because two experiments both have a helper named `score`; it now loads its own.
- **If it is wrong, what breaks and how to undo:** Only test results change; nothing that runs or deploys reads these files. Revert the PR to undo.
- **Safe to merge (reviewer's word):** pending — reviewer: CodeRabbit (or PR-Agent as advisory only; per Night's 2026-11-29 ruling item 2, a PR-Agent review does not fill this line)
- **What this teaches:** A test should find its files relative to itself (`Path(__file__).parent`), never by a fixed path on one computer.

**Builder:** Grok-HAIOS (overnight review)  ·  **Reviewer:** pending, a different agent

## What & why

- `test_phase3_integration.py`: `/home/claude/system_graph.json` → `REPO_ROOT / "system_graph.json"` (5 places). 28 of 28 pass (was 24 of 28).
- `tests/test_rrr_e0_license_gate_arm.py`: puts this pack's scorer in `sys.modules["score"]` while the arm loads, then restores the previous entry. Passes alone, in either order with `test_acat_r_memory_twin.py`, and under the CI command (`unittest discover`). The frozen pack itself is unchanged (`test_pack_still_frozen` passes).

Full local run after this branch: the only remaining failures are `tests/test_p34x_metamorphic.py::TestCorpusBaseline::test_corpus_clean_examples` (date-dependent, left for a decision, see worklist) and two files that need the optional `inspect_ai` package.

## Prediction (SMAG calibration)

smag_p: 0.90

## Molt Classification

**molt_tier_claimed:** `0`

## Zone

- [x] **Z1** — AI-executable, no ratification needed

## Checklist

- [x] **Claim matches behavior**
- [x] **Document control** — no controlled document touched
- [ ] **Immune memory** — not registered; not a new failure mode
- [x] **No secrets**
- [x] **Running list** — nothing starts or stops
- [x] **Health** — `python3 tools/repo_health.py`: 100/100
- [ ] **Admission** — waits on review

## Agent support requested

- **CodeRabbit:** review the two test fixes. Check that the `sys.modules` save and restore cannot leak between tests, and that `REPO_ROOT` resolves in CI.
- **Claude Code:** run `python -m pytest tests/test_rrr_e0_license_gate_arm.py test_phase3_integration.py` in both orders and report the results. Give the reviewer's word only if you did not build this PR.
- **ChatGPT:** optional plain-words check of the card.

- **`/review` is the agent terminus marker (Night, 2026-11-29 9:22 PM CT).** Post it last, after every agent review above is done. It is the final agent post before Night reviews and merges. Only Night or an owner-run step posts it, because it runs on the owner login and uses Azure credit; agents do not post it. Any agent commit or comment after `/review` voids the terminus, so `/review` has to be posted again. While #1414 is still on `main`, `/review` also starts the paid PR-Agent run. After the revert merges, it is only a marker until the re-land merges.
- No agent approves, admits, labels or merges. Night reviews and merges.

## Notes

Part of the 2026-11-30 overnight review (`worklist/2026-11-30/WORKLIST.md` on branch `overnight/worklist-2026-11-30`, item WL-1130-R1). AUTHORITY_EFFECT: NONE.

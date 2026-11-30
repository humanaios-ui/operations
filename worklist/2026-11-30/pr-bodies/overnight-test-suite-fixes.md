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

## Notes

Part of the 2026-11-30 overnight review (`worklist/2026-11-30/WORKLIST.md` on branch `overnight/worklist-2026-11-30`, item WL-1130-R1). AUTHORITY_EFFECT: NONE.

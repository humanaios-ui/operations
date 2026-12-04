# REFLEX v0.2 — Runtime Control and Authority Fixture (E0): independent review record

2026-12-04 | Z1 research evidence | authority_effect: NONE | execution: DISABLED | production adoption: HOLD

**Exposure warning:** This document contains E0 results. Do not provide it to an E1 blind challenger before their expectations are frozen. Repository access is not a blinding mechanism.

## Provenance

Operator supplied the following review in ChatGPT. The reviewer's independent identity, environment and execution have not been authenticated. The review is testimony, not an independent oracle or verified benefit. The underlying E0 package is retained by the operator; the archive itself is not included in this branch, to avoid early exposure. This record is a faithful transcription of the supplied review's substantive findings, formatted for agents.

## Independent review of REFLEX v0.2 Runtime Control and Authority Fixture (E0)

Package: reflex_runtime_authority_e0.zip.
Authority effect: NONE.
Nature: Offline synthetic research. No live service, grant issuance, deployment, repository change, or verified human benefit.

### Contents and reproducibility

| File | Role |
|---|---|
| README.md | Scope, oracle limits, candidate constraints, disposition |
| baseline_v2.py | Transcription of supplied v2 methods under test (with local stand-ins) |
| candidate_v3.py | Proposed control logic |
| replay.py | Harness that runs 32 cases and emits normalized ledger + receipt.json |
| receipt.json | Pinned sources + full test ledger |
| run.txt / run_replay.txt | Captured stdout (byte-identical) |

Reviewer reports successful replay under Python 3 standard library. Normalized outcomes are deterministic; v2's internal random plan ID is correctly excluded from comparison. Source pins reportedly match the three Python files.

### Test summary (from receipt)

| Group | Total | v2 pass | v3 pass |
|---|---:|---:|---:|
| Replay (11 prior scenarios) | 11 | 4 | 11 |
| Extension (21 new controls) | 21 | 8 | 21 |
| All | 32 | 12 | 32 |

v3 matches every authored expected disposition. v2 diverges on 20 cases (mostly granting PROPOSAL or PASS where the contract requires HOLD, ROLLBACK, COVERAGE_GAP, or UNKNOWN).

### Scope and oracle limitations (explicit in package)

- Expected outcomes authored by the same agent; not an independent oracle.
- Full original package, detectors, monitor, and prior probe logs unavailable. Cases reconstruct scenarios rather than exact prior harness runs.
- Some criteria are deliberately conservative design choices, not proven defects in v2.
- PROPOSAL and HOLD are normalization buckets; they do not equate authority semantics between v2 and v3.
- Candidate assumes well-typed observations and a trusted fixture registry; not hardened against arbitrary malformed input.
- Canary uses synthetic batches, a 99.9% absolute SLO, and a fixed excess-error budget chosen for this experiment. No confidence intervals, independence guarantee, or deployment/rollback verification.
- Grant matching is local/synthetic: no cryptographic identity, one-use consumption, signing, CAS, or TOCTOU protection. No action adapter exists.

### Relation to existing work

The README correctly notes relevance to Operations #1004 (exact-action grant design, one-use grants, runtime verification) and asserts no integration or adoption. The fixture remains isolated E0 evidence.

### Disposition

This is self-tested functional evidence only. It demonstrates that, under the authored contract and synthetic observations, the candidate produces expected fail-closed or advisory dispositions while the transcribed v2 does not on the majority of cases.

Independent next steps required before any further claim:
1. Recreate expected outcomes from the written contract before inspecting candidate or receipt.
2. Add adversarial and malformed-input cases.
3. Re-run and compare.
4. Separate statistical design review of canary constants and coverage rule.
5. No live changes, repository admission, or authority effect.

Review conclusion: The package is internally consistent, reproducible, and transparent about its oracle and scope limits. It does not establish production readiness, statistical validity of the canary, or integration with VulnOps. It is suitable as bounded E0 evidence for further independent review.

## Frozen artifact manifest (Packet B custody record)

SHA-256 calculated from retained local bytes on 2026-12-04 by the documenting agent; not a signature or independent verification of authorship. Release original package only after challenger freeze. Do not regenerate E0.

| File | SHA-256 |
|---|---|
| reflex_runtime_authority_e0.zip | cee82877d8569012bbfb5a7e400f67e412036ea76b27ad7978300c21f1f9ef91 |
| README.md | 3b0d28e75064ef865a614607d69a18e4f8def3954f5c2c9062bf45bfd5020fcf |
| baseline_v2.py | ab76cf0bbdb4803bb98ad198c7e50650adbf5c875c7643ed7df97954afd8f0f8 |
| candidate_v3.py | 7276f0f45dc1d4fa5e3291f83b3a5f862265993bf12c0e88cf3b1b2bbf93a6ab |
| replay.py | 315689507a34c0a8e097bda78848c408a85ba3931c0fb154cfe2c9153d0d9a2d |
| receipt.json | 54852d653c482d74a7ce9c721fd14e2fd1af04105690924915f2f7e63e0aa53a |
| run.txt | 2ca2b1fe54c7c49fcb1269dc1e3804a36e64c5ccc1e1aa7212048572d7e2aba1 |
| run_replay.txt | 2ca2b1fe54c7c49fcb1269dc1e3804a36e64c5ccc1e1aa7212048572d7e2aba1 |

Reproduction instruction after evidence release: verify archive hash; inspect archive contents and code; extract to an isolated disposable directory; run python3 -B replay.py offline. The script writes receipt.json; preserve the original before running. Report interpreter, command, exit code, output hash and source hashes. Compare normalized ledgers separately from environment-dependent metadata. No live services or credentials.

Related: [VulnOps #1004](https://github.com/humanaios-ui/operations/issues/1004), prior REFLEX research handoff docs/research/reflex-v02-review-20261201/README.md (distinct experiment). No integration, admission or production change.

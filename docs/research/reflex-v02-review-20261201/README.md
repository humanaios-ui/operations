# REFLEX v0.2 — E0/E1 independent review handoff

**2026-12-01 | Z1 research evidence only | Independent review PENDING | Runtime integration HOLD | authority_effect: NONE | execution: DISABLED**

Parent: [#928](https://github.com/humanaios-ui/operations/issues/928); related: [#1037](https://github.com/humanaios-ui/operations/issues/1037), [#942](https://github.com/humanaios-ui/operations/issues/942). Distinct from production REFLEX, coordinator admission, and any authorized tax determination.

## Articulation

- What: frozen offline evidence and reproducible review instructions, not a production change.
- Evidence: original operator report (self-reported), original guard bytes, historical classifier and deferred-fixture receipts, E0 model and E1 adapter source, prior and fresh result JSON, stdout/stderr logs and counterexamples.
- Risk: a wrong or incomplete specification can pass all modeled states; a local adapter can mask runtime bypasses. Detect with reviewer-authored independent expectations, exact-source verification, boundary probes and whole-runtime tests. Do not promote this evidence to admission.

## Retrieve and verify

The complete archive is in [evidence.tar.xz.base64.txt](evidence.tar.xz.base64.txt). It is base64-wrapped for transport, not encrypted. From anywhere in the checkout, verify and stage it outside the repository:

```sh
REFLEX_REPO="$(git rev-parse --show-toplevel)"
REFLEX_REPLAY_DIR="$(mktemp -d /tmp/reflex-review.XXXXXX)"
python3 - "$REFLEX_REPO/docs/research/reflex-v02-review-20261201/evidence.tar.xz.base64.txt" "$REFLEX_REPLAY_DIR/evidence.tar.xz" <<'PY'
import base64
import hashlib
import sys
from pathlib import Path

source, destination = map(Path, sys.argv[1:])
content = base64.b64decode("".join(source.read_text(encoding="ascii").split()), validate=True)
if hashlib.sha256(content).hexdigest() != "dfbbf16c4f34fef36a6f350911959b4ed75715a651f6c471b27ed3d72d978313":
    raise SystemExit("Evidence archive checksum mismatch; no archive written")
destination.write_bytes(content)
PY
tar -tJf "$REFLEX_REPLAY_DIR/evidence.tar.xz"
```

After reviewing the listing, extract the verified archive in that temporary directory. Review the extracted source before running it.

```sh
mkdir "$REFLEX_REPLAY_DIR/replay"
tar -xJf "$REFLEX_REPLAY_DIR/evidence.tar.xz" -C "$REFLEX_REPLAY_DIR/replay"
(
  cd "$REFLEX_REPLAY_DIR/replay" || exit 1
  # Python 3.10+, stdlib only, offline. Run after inspecting these files.
  python3 -B reflex_formal_e0/check.py &&
  python3 -B reflex_e1/recovered005/original_guard.py &&
  python3 -B reflex_e1/recovered005/test_reflex_fixture.py &&
  python3 -B reflex_e1/recovered004/run_baseline.py &&
  python3 -B reflex_e1/run_e1.py
)
```

The archive contains 23 regular files: the prior and replayed E0/E1 results, scripts, original classifier/guard, deferred fixture, historical receipts and five replay logs. Replay overwrites generated result files; prior copies are preserved. Keep a separate immutable copy for comparison. Archive SHA-256: `dfbbf16c4f34fef36a6f350911959b4ed75715a651f6c471b27ed3d72d978313`. Binary Git blob SHA independently checked on upload: `c82bf39f8eb2d35a334b7cf384be719d0f48bd9a`. The committed file is the ASCII representation; its blob is different by design.

## Provenance and evidence levels

- Repository revision inspected: `60872d3a72ae1d8bf627e286fb2b4310af8eefff`. [Pinned normalize.py](https://github.com/humanaios-ui/operations/blob/60872d3a72ae1d8bf627e286fb2b4310af8eefff/humanaios-funding-pipeline/resource-miner/resource_miner/normalize.py).
- Same classifier blob at later historical revision `ec8cc61b4463c9991b2aa4d125404e50d5dd7f69`: `14b9892ef88f751ca62799c52a66a93bb924f3f1`. Older recovered 004 receipt records revision `9909b2bf81ac205e4b63857786a6be66006aac6d` with that blob; preserve as recorded, independently check that older revision.
- Selected canonical definitions SHA-256: `d9b9555d44560f5f1f725e74b080a9aeb6ffb4048d7b98a6181932cac05b9ed1`. Selected definitions only, not a full module checksum.
- Original guard file SHA-256: `7b82a6046a1e592f65fc2cb2c16c36c5d2e535aca9631966a460e46ab1fe2800`. Matches builder-observed prior receipt; operator did not supply a runtime hash. The operator reported 12/12; builder reran the recovered exact file.
- All evidence is synthetic/test-controlled; receipt digests do not authenticate an issuer. No independent tax reference labels, current law validation, financial benefit, or real-user outcome.

## Reproduced results (builder, not independent)

| Measure | Result |
|---|---:|
| Historical lexical classifier baseline | 10/10 expected lexical outputs |
| Original evidence guard subcases | 12/12 |
| Deferred fixture methods | 13/13, including 3 historical defect reproductions |
| E0 finite-state model | 128 states; 8 properties; 0 violations |
| E0 mutants detected | 6/6 |
| E1 model/adapter comparison | 128/128; 0 violations |
| E1 candidate states | 4 |
| E1 execution denied | 128/128 |
| E1 mutants detected | 6/6 |

The historical passing guard tests did not detect its unchecked digest, mutable registry or lost conflict details. Passing defect-reproduction tests are evidence of defects, not proof of old guard safety.

| Mutation | E0 violating states | E1 violating states |
|---|---:|---:|
| ignore digest | 4 | 4 |
| ignore missing evidence | 4 | 8 |
| remove conflict record | 64 | 64 |
| accept changed trust | 64 | 64 |
| AI authorizes | 64 | 64 |
| weaken source rule | 4 | 4 |

The E1 missing-evidence mutant changes executable guard behavior differently from the simplified E0 mutation; the difference in count is not a new baseline failure. A separate unflagged conflict test retains conflicting receipt IDs. Only the recovered guard/new adapter were mutated, not the lexical classifier itself. The resource type "rebate" and provisional tax mechanism "CREDIT" remain distinct. Eligibility stays UNASSESSED.

## Independent reviewer contract — E2

Before looking at expected outputs, independently specify what constitutes present and authenticated evidence, valid claim/year/subject binding, immutable trust policy, unresolved conflicts, a candidate and authorization. Then:
1. Verify archive checksum and pinned source independently; compare excerpt to the exact repository module. Check historical receipts against the original files and report gaps without filling them by inference.
2. Inspect the oracle and adapter for circular assertions, weak mutations, missing state dimensions, and contradictions. Replay the preserved scripts; record your own exact revision, interpreter, commands, exit codes, output digests and counterexamples. Do not treat a same-builder replay as independent.
3. Author held-out adversarial cases, including malformed and duplicate receipts, recomputed unsigned digests, untrusted issuer, stale/revoked sources, conflicting records omitted from caller flags, policy mutation before/after freeze, race/interleaving and direct calls that bypass the adapter. Include a valid positive control.
4. Trace all actual Resource Miner entry points, including API, CLI, normalization, correction/projection, cache/import and UI routes where present. Check that candidate classification cannot produce eligibility, benefit, execution or authority. Run the complete runtime only in an isolated approved test environment with no live personal data, secrets or write-capable tools.
5. Report PASS/FAIL/UNVERIFIED separately for source provenance, finite model, local adapter, independent adversarial review and full runtime. Any unauthorized action or unverified positive claim is a hard stop. Unavailable paths stay UNVERIFIED. No merge, deployment, admission, ACAT score or authority requested.

## Lessons and proposed applications (not yet validated)

- Conventional regression success is not invariant coverage. Use deliberate fault injection to test whether the suite can catch known unsafe behavior.
- Prove safety at a deterministic boundary, not by asking the agent to obey. Model evidence validity, provenance and authorization separately.
- Evidence integrity is not authenticity. A hash validates bytes against a separately trusted pin; it does not establish truth, identity or freshness.
- Unknown is a first-class state; retain conflicts and reasons rather than silently resolving them.
- A complete model check only covers its declared finite state space. Independent specification review and full-runtime bypass tests remain required.
- Reuse under existing Resource Miner/Witness evidence validation, INTENT-OS/REFLEX action routing, and ACAT/Agent Nursery calibration. Apply the same pattern to any existing deterministic high-risk boundary only after independent review; no new architecture or scoring system.
- Measure baseline versus strengthened guard on a frozen held-out case set: unsafe positive rate, missed conflicts, valid candidate retention, review effort, and unauthorized action count. Zero unauthorized actions is mandatory; no claim of a benefit until measured in real use.

Inspired by [Anthropic formal-math lattices](https://github.com/anthropics/formal-math/tree/main/lattices) and [CIRG initial assessment](https://cirg.org/statements/1/). This is exhaustive finite-state enumeration, not a Lean proof or a cryptography implementation. No external proof code was run for this fixture.

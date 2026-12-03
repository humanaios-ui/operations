# E2 repair — isolated fixture, 2026-12-01

Review-only. Original archives remain unchanged. No production files are modified. No independent execution claimed. `authority_effect: NONE`.

From the directory containing this README, obtain the exact original `reflex_review_evidence.tar.xz` archive (SHA-256 `dfbbf16c4f34fef36a6f350911959b4ed75715a651f6c471b27ed3d72d978313`) from PR #1501. Inspect archive contents first, then extract in a fresh directory:

```sh
mkdir original
tar -xJf /path/to/reflex_review_evidence.tar.xz -C original
export PYTHONPATH="$PWD/original/reflex_e1/recovered005:$PWD/original/reflex_e1/recovered004"
python3 -B test_repaired_adapter.py
python3 -B mutation_replay.py
```

The adapter reuses recovered FrozenRun and pinned classifier definitions. The trusted harness selects one of three fixed synthetic contexts, each with a separate literal manifest pin. No caller-controlled pin becomes a trust root. Selection of the trusted context must not be exposed to an untrusted caller. Duplicate alias acceptance is retained as a historical fixture control, not a production policy. Conflict identifiers from caller and observed receipt disagreement are unioned; malformed conflict/text inputs return structured UNKNOWN. A changed registry is rejected against the fixed pin. The fixed-policy 128-state audit changes the source bytes for the digest-negative arm rather than approving a forged manifest; registry changes are tested against the fixed pin. Historical after-freeze mutation tests were replayed separately. Conflict IDs A/B are retained and observed IDs are added; this is a strengthened record contract, not exact equality to the old model's record. All four targeted regressions fail under their corresponding isolated source mutations. `summary.json` records run counts and file hashes. Logs preserve both earlier defect reproductions and repair results.

Remaining: separately authenticated trust policy and issuer, freshness/revocation, hostile concurrent mutation, real runtime bypasses, semantic tax truth, independent replay. Do not deploy or grant authority.

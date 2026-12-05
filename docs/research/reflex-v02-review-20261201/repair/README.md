# E2 repair — isolated fixture, 2026-12-01

Review-only. Original archives remain unchanged. No production files are modified. No independent execution claimed. `authority_effect: NONE`.

First decode, verify, and inspect the checked-in evidence archive using [Retrieve and verify](../README.md#retrieve-and-verify). Reuse `REFLEX_REPO` and `REFLEX_REPLAY_DIR` from that step in the same shell. Extract a clean copy under that temporary directory so the repair replay does not reuse files modified by the historical replay:

```sh
mkdir "$REFLEX_REPLAY_DIR/original"
tar -xJf "$REFLEX_REPLAY_DIR/evidence.tar.xz" -C "$REFLEX_REPLAY_DIR/original"
```

After reviewing the recovered sources and the repair scripts, run:

```sh
(
  cd "$REFLEX_REPO/docs/research/reflex-v02-review-20261201/repair" || exit 1
  PYTHONPATH="$REFLEX_REPLAY_DIR/original/reflex_e1/recovered005:$REFLEX_REPLAY_DIR/original/reflex_e1/recovered004"
  export PYTHONPATH
  python3 -B test_repaired_adapter.py && python3 -B mutation_replay.py
)
```

The adapter reuses recovered FrozenRun and pinned classifier definitions. The trusted harness selects one of three fixed synthetic contexts, each with a separate literal manifest pin. No caller-controlled pin becomes a trust root. Selection of the trusted context must not be exposed to an untrusted caller. Duplicate alias acceptance is retained as a historical fixture control, not a production policy. Conflict identifiers from caller and observed receipt disagreement are unioned; malformed conflict/text inputs return structured UNKNOWN. A changed registry is rejected against the fixed pin. The fixed-policy 128-state audit changes the source bytes for the digest-negative arm rather than approving a forged manifest; registry changes are tested against the fixed pin. Historical after-freeze mutation tests were replayed separately. Conflict IDs A/B are retained and observed IDs are added; this is a strengthened record contract, not exact equality to the old model's record. All four targeted regressions fail under their corresponding isolated source mutations. `summary.json` records run counts and file hashes. Logs preserve both earlier defect reproductions and repair results.

Remaining: separately authenticated trust policy and issuer, freshness/revocation, hostile concurrent mutation, real runtime bypasses, semantic tax truth, independent replay. Do not deploy or grant authority.

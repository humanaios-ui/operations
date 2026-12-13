# E5: bounded Azure checkpoint integration

Existing workstream #1004/#1006; mobile dependency #1084; verifier #1565.

This integration reuses E1 signature and scope validation and E3 conditional creation/readback. The SQLite reference remains for comparison. The Azure adapter makes a single pinned task's external record authoritative; local receipt database state does not establish whether the receipt is new.

The host must independently pin account/container/ledger, keys, scope, genesis hash and a validity horizon inside guaranteed locked retention. Explicit bootstrap is separate from intake. Missing or changed genesis, unknown provider errors, malformed records and expired horizons refuse. Conditional single-blob creation requires exact signed readback before a challenge-bound acknowledgement. The E3 observed 403 UnauthorizedBlobOverwrite and known 409/412 conflicts require verified existing bytes. Separate verifier observations use a third create-once record.

Single-task synthetic qualification only; not a general log or exactly-once execution guarantee. No credential values stored. Independent administration, externally trustworthy configuration and time, key lifecycle, retention and production ingress need qualification. Shared subscription does not establish split custody.

MacBook Pro author-side regression: 56 passed in 3.21s (18 new tests plus 38 existing, including one intentional E1 negative control). New source/test blobs d6ed1b277607f80150dcd9bc545ffdb3407841eb and d52c1cb9e6c09b4747b608b714c938de432e4ac5. Simulated Azure transport used; live policy readback is Locked, one day, but live E5 end-to-end execution has not been established. No automatic fallback, grant issuance, execution authority, deployment or enrollment. AUTHORITY_EFFECT=NONE. Existing admission and independent review remain binding.

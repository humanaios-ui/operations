# E1: externally anchored evidence receipt consumption (offline reference)

Parent #1004, existing PR #1006, mobile #1084, independent verifier #1565.
This extends the E0 workbench in place, not a second authority plane. E0 local-only code is preserved for regression comparison; it must not be used for live grants.

## Contract
A separately held authority database is the source of consumption state. It pins the issuer, worker, verifier and authority public keys, exact repository/head/task/input, ledger ID and signed method/path/result digest. It samples its clock within the transaction and commits before signing a challenge-bound reply. Each task/grant/nonce has a unique durable record. Recovery returns the existing receipt, never a new acceptance; unknown recovery is read-only. Worker cache may be lost or restored without changing authority state. No local fallback. Separate verifier observations must bind the exact consumed receipt and be recorded at or after acceptance. This is evidence intake, not a dispatch/execution guarantee.

## Author-run test evidence (2026-12-10)
Command: python -m pytest -q experiments/vulnops_worker_gateway_e0/test_anchored_receipts.py
Equivalent isolated two-file sandbox execution: 22 passed in 2.58s, including one intentional negative control proving that restoring the authority database itself can permit a new acceptance. Therefore 21 successful positive/negative safety and recovery controls plus one exposed residual risk. Tests include a separate-process authority and actual abrupt process exit after commit followed by restart using the same test key/database; no external service used. Local cache restore/copy/deletion, duplicate task with fresh grant, concurrent attempts, lost reply, failed insert, cache-write failure, authority unavailable/missing, locked expiry, tampered row, stale signed response, wrong keys, scope and observation checks. No independent reviewer or full CI result.

Exact tested blobs: anchored_receipts.py 3bf0345e0508b16576d49a5a37362e81470e3860 (SHA256 2f66cc6cc2e7b75fa8a1c8e4523b71d2b49f32f40896ec5c208dea66a3d9776e); test_anchored_receipts.py 6bb2b78c85f680aca8c37ca63974b9ef2e3d0542 (SHA256 91fca13eafba77e531dda2218514d7a160c87775cd8991a5dfc3268fa761b2ab). Uses pytest and cryptography with raw key serialization support (40+); tested with cryptography 46.0.4. Synthetic keys only.

## HOLD
Separate processes on one sandbox host are not independent production custody. Authority database rollback, malicious authority, authoritative key rotation/revocation, durable external checkpoint, actual trusted ingress, admission and verifier assignments remain unqualified. Production API integration and prior legacy VulnOps review findings are not closed. Do not deploy, enroll, mint live grants, enable feeds or dispatch. Authority effect NONE. Before enabling, bind the authority to a separately administered durable store with a rollback-resistant checkpoint and independently test its restore/replay behavior. No real provider calls or spending.

## Subsequent live-provider qualification (E3)

See [E3 Azure synthetic checkpoint custody](ANCHOR_E3_AZURE.md) and its preserved evidence archive. The bounded two-object live Azure test passed dual-local-rollback recovery. This does not change the offline E0/E1 runtime or resolve production integration, independent custody or review requirements.

# Trusted worker gateway — offline repair candidate

Parent: #1004; existing delivery: #1006; mobile dependency: #1084.

This is a synthetic workbench, not a new gateway service or a deployed worker.
The production CLI feed gate remains fail-closed pending independently authenticated
issuer and receipt custody. The adapter pins distinct Ed25519 keys and exact task
scope, binds method/path/body, consumes grants and nonces atomically in one SQLite
store, and binds the separate verifier observation to the accepted request and result.
It does not issue grants or attest execution.

Run: python -m pytest -q experiments/vulnops_worker_gateway_e0

Local author-side result: 16 passed. No live credentials, phone enrollment, dispatch,
or provider calls. The SQLite store is not rollback resistant; live transport and
trusted clock/registry, issuer enrollment and revocation, external custody anchor,
actual HTTP bounds, /decide binding, review of the pre-existing action APIs, and
independent exact-head acceptance remain required. Do not expose this workbench
as a live endpoint or treat a test signature as authorization.

## Subsequent live-provider qualification (E3)

See [E3 Azure synthetic checkpoint custody](ANCHOR_E3_AZURE.md) and its preserved evidence archive. The bounded two-object live Azure test passed dual-local-rollback recovery. This does not change the offline E0/E1 runtime or resolve production integration, independent custody or review requirements.

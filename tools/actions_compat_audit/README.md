# PR 1199 — offline compatibility audit (proposal, v0.1)

Repository: humanaios-ui/operations
PR: https://github.com/humanaios-ui/operations/pull/1199
Head: `29de59e581e0b0347a6562c19b2608b9d5174971`
Base: `cebb1846d92343fbbc304cf608b0c89d07acdcbd`
Authority effect: NONE. Independent verification required. No merge, deployment, spend or repository writes authorized by this artifact.

## Run offline

Use an existing Python 3.9+ environment with PyYAML. The experiment used PyYAML 6.0.3; it installed nothing. From this directory:

```sh
python audit_actions.py > local-report.json
python -m unittest -v test_audit_actions
python audit_actions.py --strict > strict-report.json
```

The recorded strict exit is 2, indicating unresolved static review conditions. Normal exit 0 means the report was produced, not that the PR is safe. Two ordinary report executions were byte-identical. Thirteen tests passed, including a temporary synthetic local Git repository test. No remote workflow was executed by this script.

## Reuse with local Git objects

```sh
python audit_actions.py --repo /path/to/operations --base BASE_SHA --head HEAD_SHA --snapshot snapshot.json --strict
```

Both commits must already be present; the script does not fetch or check out code. The snapshot contains the inspected action input contracts. Refresh those contracts against pinned upstream manifests for new action versions. An unknown target contract is flagged, not guessed. Add/delete/rename workflows and malformed or unsupported YAML require separate review. The Git mode only inspects changed workflow files; it lists other changed paths without reviewing them. For review of the actual PR, use the correct merge base and exact head.

## Evidence and scope

- `sources/`: all 25 complete head workflow files, verified against GitHub-reported full Git blob SHA-1 IDs.
- `snapshot.json`: exact PR refs, expected patch line positions and old/new action references, base blob prefixes, and ten observed action contracts across seven action identities. Contract input keys and required keys are transcribed from inspected upstream action manifests; manifest bytes are not bundled. Verify these independently, particularly mutable tags.
- `report.json`: machine-generated snapshot replay. All 25 reconstructed old files matched the abbreviated base blob IDs from the retrieved diff. Full base blob IDs were computed from the reconstructed bytes, not independently fetched. This is not equivalent to validating a local repository's commit tree.
- `test-results.txt`: self-test output. The tests are authored by the same reviewer and are not independent acceptance evidence.
- `proposed-odin-hardening.patch`: optional, separate follow-up only; applies against the captured head workflow. It is not included in the 47 changes audited and has not been applied or runtime-tested.

The scanner parses YAML with preserved scalar text and checks duplicate mapping keys, reference changes, input names and required inputs, selected checkout safety signals, permissions, runner labels, artifact missing-file behavior, conditional caching and scheduled writes. It does not run GitHub Actions, interpret arbitrary expressions, validate actual installed runner versions, resolve transitive or reusable actions, prove cache safety, audit complete scripts or upstream implementations, verify artifact contents, enforce policy, or replace a trusted reviewer. A SHA-shaped ref alone is not proof of trusted provenance. Runtime labels are not a runtime attestation. In Git mode the scanner checks parsed semantics, not comment-only changes. Its snapshot fixture verifies bytes and an inverse patch against base hash prefixes. It does not independently authenticate connector responses.

## Proposed repository placement — approval pending

Add the audit tool as `tools/actions_compat_audit/` with `audit_actions.py`, `test_audit_actions.py`, `snapshot.json`, `sources/`, and `README.md`. Keep `report.json` and `test-results.txt` as a reproducibility receipt. No CI integration, permissions expansion, protected branch edits, or automated admission is proposed. Use the existing independent reviewer and acceptance routes. The optional ODIN change should be a distinct proposal, not an unnoticed modification to this Dependabot PR.

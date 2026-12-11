# PROVENANCE-AUTHORITY-E0

Operator-requested synthetic extension of VHS-D1, Resource System #588, existing FLTA licensing research #1519, Witness/INTENT-OS #1143 and evidence replay #1002. All authority_effect=NONE; execution=DISABLED. No real artist, provider, credentials, external account, live ledger, catalog, release or deployment involved.

## Run offline

Requires Python 3.13 with cryptography (tested 46.0.4) and Node 22.16.0. No install or network required in the tested environment. Verify source integrity and replay:

```sh
sha256sum -c FROZEN.sha256
python replay.py > actual.json
cmp actual.json results.json
```

The three small unmodified source snapshots are local replay dependencies, not new production implementations. Their Git blob SHAs match exact connector-read source:
- FLTA `humanaios-ui/findlocaltattooartists@6ab4e0b2d1f96fe4882ba512e5749bede9e4a785:docs/prototypes/quarantine.mjs`, blob 9cdd5987341b4ca647ce43d9b08f1f5a1bee394c.
- operations `edae7f04e1175ebf1a1d92921a28c53e55f04c4c:humanaios-funding-pipeline/resource-miner/resource_miner/use_license_gate.py`, blob 2599eacf2bf43edcc249e967f65c83714a70e92a.
- operations same commit `tools/iew/witness_gate.py`, blob 193a32c0604f0708e0dd5ac6b3dd5189190f25d7.

## Specimen and method

One 89-byte fictional Lumen Vey lesson, the exact VHS 'space' lesson body, SHA-256 146d8b385c9084096219a66b06a054aaea7262335b510a2ef38d6dc80d421d8c. The deliberately altered P16 is a negative control. Freeze expected decision table and source file hashes before each run; author-designed oracle, not independently preregistered or blind. The second version adds signed challenge binding, consumed-challenge, wrong-key, mismatched asset and missing-response tests. Initial 18-case code and receipt preserved as replay-initial.py and results-initial.json. FROZEN-initial.sha256 records that initial replay.py under its original name; verify initial runner against renamed file manually. Public deterministic Ed25519 test keys are intentionally unsafe for production. Synthetic trust registry, fixed clock and revocation/nonce inputs are controlled by harness, not authenticated live observations. No atomic replay prevention, key custody, current live revocation, third-party source or legal ownership proven. Signature checks are real; trust and grants are fictional.

## Results and scope

22/22 expected decisions, 6 HOLD, 15 DENY, 1 ELIGIBLE_SYNTHETIC_ONLY. Deliberately unsafe self-supplied-hash-only arm: 21 false eligibility decisions; not a claim of an existing exploitable production gate. Exact FLTA quarantine gate returns QUARANTINE for all 22 internally byte-consistent unsigned draft manifests, never accepted. Exact Miner code-license gate returns ASK_FIRST for 22 lesson/robotics-use requests outside its known code-use vocabulary; two code-only controls show recorded MIT terms PROCEED and all-rights-reserved ASK_FIRST. This illustrates scope/recorded terms, not artistic permission. Exact Witness gate returns OUTCOME_MATCH 18 times and BLOCKED 4 times; no attestation or authority in any case. Observation envelope and trusted_context are supplied by the synthetic harness, not protected infrastructure. 66 domain projection records derive from one shared candidate verifier, not 66 independent tests or three independent implementations. Two output files compared byte-identical; 4 additional controls pass. The same signed packet in P08/P09 differs only in separately supplied observation context; P09 holds. A matching hash does not establish authorization, even when bytes match exactly. The live system integration gap remains untested. No evidence of real unauthorized ingestion. Benefit UNKNOWN. Same assistant authored and ran; independent review pending. Next: independent frozen replay and review; only then propose narrow authenticated issuer, grant, source, nonce and revocation verification adapter integration with existing trust boundaries. Do not relax VHS-D1 quarantine or grant eligibility on a fixture receipt. No new service or production authority.

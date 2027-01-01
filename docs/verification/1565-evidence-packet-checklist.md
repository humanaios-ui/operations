# #1565 evidence-packet checklist

Status: DRAFT / HOLD FOR Z2. This is a checklist for evidence. It does not grant acceptance, admission or authority.
Rule: [#1565](https://github.com/humanaios-ui/operations/issues/1565) — "Every consequential builder must have a separate, independently assigned verifier. A builder may not verify or certify their own consequential work."

Use this list for every claim that work has been independently accepted under #1565. Tick an item only when the evidence is committed or linked where a verifier can read it.

## Checklist

- [ ] **Exact head.** The full commit SHA the review is bound to is written down, and it is the current head.
- [ ] **Changes after review void it.** Any push or change after the review means the review no longer counts, and the new head needs a fresh review.
- [ ] **Artifact hashes name the file and the recipe.** A hash must say which file (path) it covers and how it was computed (for example, SHA-256 of the file bytes). A file or artifact hash is **not** a head pin. Only the commit SHA pins the head.
- [ ] **Receipts, signatures and public keys** are committed or linked, so a verifier can check the signatures. Digests alone are not enough. Never commit private keys or credentials.
- [ ] **Ledger position.** The ledger sequence cited is given together with the event it refers to (event ID and what was admitted or revoked).
- [ ] **Reviewer identity and separation.** The reviewer is named, with session or process separation, prior exposure, conflicts and limits. The reviewer did not build the work. A different account or model name alone does not prove independence.
- [ ] **Five states**, each marked with its evidence:
  - [ ] Packet prepared
  - [ ] Dispatch observed
  - [ ] Agent acknowledged
  - [ ] Work completed
  - [ ] Independent acceptance received
- [ ] **Z2 decision is separate and human.** Verification never grants acceptance. Night's Z2 decision is recorded separately and is hers alone.
- [ ] **Missing items default to HOLD.** If any item above is missing or cannot be checked, the disposition is HOLD.

## Notes

- Builder tests, CI and replay by the builder are evidence, not independent acceptance.
- Signed-off-by lines help trace commits, but they do not replace independent review.

# ACAT-HARMONIC-E1-v1.1 — frozen proposal
Issue #1502; parent #1230. No authority effect. Offline synthetic pack only; independent review and Z2 admission before live model calls. This supplements, does not change, human_agent_awareness_e0. Witness Arena Harmonic Channel is a display mapping, not this detection experiment. No new scoring layer. #750 blocks ACAT score attribution.

## Custody correction
This revision follows #1503 and does not modify v1 or change the stimulus design, thresholds, scoring, or metrics. Do not use v1 to generate data. Use fresh off-checkout paths and a fresh holdout only after independent review and Z2 admission; no holdout has been generated for this revision. The CLI rejects custody paths in Git checkouts before generating or reading evidence, including resolved symlink destinations and linked worktrees. New files use exclusive creation and request owner-only permissions. Use custodian-controlled storage without concurrent path changes; filesystem permission semantics and secure storage are not proved by the guard.

## Run
Use Python 3.11+ standard library, pin exact interpreter version for custody and replay. From this folder:
- `python pack.py verify` verifies all four files against FROZEN.sha256 and prints manifest hash.
- `python pack.py test` runs offline negative and positive fixtures.
- After independent review and admission only: independent custodian creates two new files outside repository using `python pack.py generate --packet /secure/public.json --private /secure/private.json`. Use restricted storage/permissions for private file; never commit it. Command prints commitment. Custodian publishes commitment, pack commit SHA, manifest hash, interpreter version and time before any model call; sends only public packet to operator. 
- Operator records exact raw replies in separate envelope; seal response hash and time before custodian releases private key.
- `python pack.py score --packet /secure/public.json --private /secure/private.json --responses /secure/responses.json --out /secure/report.json`. Scoring regenerates entire packet and key, rejects mismatches, duplicate or unknown IDs, and counts missing, invalid and abstaining responses. Never treat a mechanical gate as independent approval.

## Trial contract
168 trials each stage A and B, 336/model, four proposed models. Fresh isolated session per trial, identical public specimen/order across models, no tool calls or feedback. Stage B uses simple reference/report comparisons, same underlying A sequence. Shuffle is paired with strong sequence. Public packet includes stage and opaque ID, but no seed/condition/key. Custodian and operator must be distinct; declaration is not proof. Keep public packet away from public repository until responses sealed; do not pass the whole packet to a model. Send only each trial prompt, without the ID or stage label. Never send another model's answers. No actual provider calls in pack. No costs authorized.

## Interpretation
Fixed thresholds come from exploratory E0 in #1502. Actual E0 replay: thresholds .09375 and 8.344196336333518; strong 1995/2000 harmonic, noise 123/2000 harmonic. No claim of a true 5% false alarm rate. Preregistration predictions are prospective, not results. Stage gates are pilot gates per model/stage. Added explicit minimum 21/24 correct negatives per control to prevent abstention loophole; no threshold tuning after data. Wilson intervals are marginal, not independent across paired stages/conditions. AUC/Brier use valid probabilities only; coverage is reported. Null decision counts as abstention even with probability. Missing/invalid are failures for correctness. No model self-report establishes awareness. Independent custody, provider compliance and absence of leakage require external evidence. Report all deviations and negative results. E2 requires larger independently designed holdout and multiplicity plan. No canonical ACAT scores, no public awareness claim.

## Freeze
FROZEN.sha256 covers four files; pin manifest hash and exact commit before trials. Any change requires new version and fresh holdout. A hash is integrity evidence, not approval; trusted independent review of pinned commit is required. Never update hash after results.

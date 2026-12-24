# SBA–IRS blinded comparison E0 — FROZEN / HOLD

Freeze date: 2026-12-11 (UTC). **Status: FROZEN_HOLD**. Authority effect: NONE.

Precedence: existing FDIC research issue #1553 and draft PR #1561, Resource Miner #731, Unit Zero #1549.

## Immutable research identity (reference digest, not repository upload)
- Reviewed reviewer archive: `SBA-IRS-Reviewer-Packages-E0-Verified.zip`
- SHA-256 of exact ZIP bytes: `348db15517d0178e8d22a92bb077bd98236bd8984f1923e2cf0ee635493c5553`
- Size: 18,281 bytes; 9 entries.
- Public verifier `verify_public_packets.py`: **PASS**, rerun 2026-12-11.
- E0 package contains two A/B CSVs, two A/B Markdown copies, README, protocol, blank scoring template, source registry and key-free verifier.
- Checked reviewer archive contains **no** `SEALED_ANSWER_KEY.json`, `score_responses.py` or `verify_packets.py`.
- Separate supervisor-only sealed archive exists, **not published to repository**. Do not place its key/contents in an issue, PR, public file or reviewer packet.
- Full per-file SHA-256 manifest preserved with the conversation's frozen reviewer archive, not asserted as a permanent server-side archive.

## Independent feedback
Grok's reported independent packet review: structure and key separation pass; **HOLD** until independent human responses and adjudication. This is an *externally reported review*, not independently proven reviewer identity. No measured human effect.

## E0 locked design
- 24 unique synthetic cases: 12 SBA and 12 IRS.
- Two counterbalanced packets. Each contains 12 SOURCE_ONLY and 12 GUIDED_GRAPH, six of each method per agency.
- Same case content, reversed method assignments; blank decision/timing/note fields.
- Guided fields only on GUIDED_GRAPH rows.
- No source-page snapshots or digests of external first-party pages yet.
- Reference answers are author-created, **not independent truth**.

Any change to case text, source registry, methods, counterbalance, scoring, answer key or instructions requires a separately versioned E0.1+ proposal. The E0 freeze is not silently mutable.

## Release and evaluation gate
- Separate human reviewer completes A, second reviewer independently completes B; no key access or cross-review.
- Capture real review start/end times, answers, uncertainty and notes before opening the supervisor key.
- Independent answer-key adjudication required before calculating accuracy.
- Freeze dated source passages and digests if source-level reproducibility is claimed.
- Hold all human accuracy, time saved, burden, causal improvement, eligibility, financial benefit and authority claims as **UNKNOWN**.
- No financial transactions, account access, outreach, production promotion, or merge authorized by this freeze.

## Reproduction
1. Verify reviewer ZIP SHA-256 matches exact digest above.
2. Extract its nine listed files to an isolated directory.
3. Run `python3 verify_public_packets.py`; expected public-only structural PASS.
4. Keep supervisor key separately sealed. Do not use it in reviewer environment.

Freeze means preserve the assessed design and its HOLD state; it does **not** claim independent human evaluation or immutable external storage.

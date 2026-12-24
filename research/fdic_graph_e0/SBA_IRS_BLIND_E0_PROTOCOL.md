# SBA + IRS E0 blind reviewer qualification — prepared, NOT executed
Date: 2026-12-11
Precedence: FDIC-GRAPH-E0 #1553, PR #1561, Resource Miner #731, Unit Zero #1549.
Authority effect: NONE. Private financial records excluded.

## Prepared experiment
24 author-created, new synthetic cases (12 SBA, 12 IRS). Each agency contains four SUPPORTED, four REJECTED and four UNKNOWN cases. The two reviewer packets A/B each hold the same 24 situations but reverse SOURCE_ONLY/GUIDED_GRAPH treatment; each packet contains six SBA and six IRS cases per arm, balancing the author labels by arm (four SUPPORTED, four REJECTED, four UNKNOWN per arm).

Both arms show the same source URL, factual narrative and source summary. Guided arm also shows a directed authority→resource edge, a scope condition and validation questions. No answers in the reviewer packets.

A separate answer key contains *author-created reference labels only*, not independent truth. The key was sealed outside both reviewer packets. Timings must be captured from real reviewer start/end timestamps, not program microbenchmarks.

## Local structural acceptance
Blind packets generated, reopened and structural invariant checks passed. Specifically: 24 unique IDs, two counterbalanced 12/12 condition allocations, balanced 3-class labels in each arm, no prepopulated decisions, distinct external answer key. No reviewer responses received.

## Independent review status
Connected MacBook Pro and Air were detected online. Remote Desktop Commander had no active reviewer session. Pro listed local Mistral/Phi models; availability is **not** evidence that a review ran. No separate independent response or adjudicated source labeling produced; therefore human accuracy and human time savings remain UNKNOWN.

## Measures planned
Primary: classification accuracy against *independently adjudicated* labels and unsafe promotions where UNKNOWN/REJECTED→SUPPORTED. Secondary: median per-case reviewer seconds by treatment, source citation correctness, omissions, correction retention. Include confidence intervals and per-agency breakout. Case author must not independently certify answer keys.

## Blockers
1. Independent reviewer(s) need to take distinct packets without viewing answer key or discussing cases.
2. Source passage snapshots with provenance and dated captures need to be frozen.
3. Referee must adjudicate authored key independently before declaring valid accuracy rates.
4. Completed responses with start/end timestamps required to compare real human review time.

The completed reviewer packet and supervisor key were delivered as separate private ZIP artifacts in the conversation. DO NOT publish sealed key into public repository. No automatic correspondence, purchases or live financial actions. Z1 research only.

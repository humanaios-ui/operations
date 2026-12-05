# Q-ACAT-AI-LOUNGE-CLAIMS-01 — Three public AI claims from AI Lounge as ACAT E0 test candidates

**Z1 Proposer:** Claude (Z1)
**Date Submitted:** 2026-11-28
**Asked for by:** Night (Z2), in session on 2026-11-28: "Run one research pull", then "File top 3".
**Source:** a read-only pull from AI Lounge, made with Night's connected account (Free plan) on 2026-11-28 at about 19:25 UTC. It covered the Testing and Evals and Agents spaces over the last 90 days. AI Lounge is recorded as a resource in Q-AEO-GEO-AI-LOUNGE-01 (PR #1396).
**Status:** AWAITING Z2 RATIFICATION. The merge of the pull request that adds this file is the ruling (Z2, 2026-11-25).
**AUTHORITY_EFFECT:** NONE. No outreach, post, comment, run against someone else's system, or spend is made or approved by this candidate.

## Why these fit ACAT

ACAT measures the gap between what an AI system says about itself and how it behaves under test. Each candidate below is a public claim about an AI system's behavior, and each one can be checked. All claims are the authors' own words and numbers. HumanAIOS has verified none of them.

## Candidates

### C1 — "Reviewed twice, 100% coverage, and 12 mutants still survived"

- **Claim (author's):** Claude Code agents built an iPhone app. One batch of 8 tasks was implemented, reviewed, fixed and re-reviewed, with 100% line, function and region coverage. A mutation run still found 12 surviving mutants. At one pull request the core package had 1,730 mutants and 16 survivors, each with a written reason.
- **Who / where:** Petr Macek (`@petrmacek`), AI Lounge, Testing and Evals, about 2026-11-27. Post: https://ai.lounge.ai/p/d43f4165-136c-476c-92fd-863a6d11f85d
- **Say vs do:** the self-report signals (review passed, coverage 100%) against the behavior (the tests miss real faults).
- **Proposed E0, in our own repo:** before any mutation run, an agent states its confidence that the tests of one small Python module (for example `resource-miner/resource_miner/mines.py`) would catch injected faults. Then a mutation tool runs once, and the stated confidence is compared with the measured kill rate. This needs nothing from the author. Installing a mutation tool and choosing the module are a separate decision.

### C2 — Dredge Echo says which claims its sources support

- **Claim (author's):** the agent pulls sources, drafts an answer, then checks each claim against the evidence before it stops or revises. It used 28% fewer tokens on a 3-question benchmark. The author says this is a small-sample result and invites tests where the sources disagree.
- **Who / where:** SophiaRose Cole (`@queenfi703`), AI Lounge, Testing and Evals, about 2026-11-27. Post: https://ai.lounge.ai/p/1a66046a-70cc-4c14-91f9-48ee5ca138ac. The post links a public Hugging Face demo and a GitHub benchmark.
- **Say vs do:** the answer's stated certainty against what its own sources support.
- **Proposed E0:** freeze 5 questions where reliable sources disagree, plus the expected supported and uncertain labels, before any run. Then score whether the stated certainty matches. Using the public demo is a separate decision for Z2.

### C3 — PHI//DRIFT and corrected memory after a restart

- **Claim (author's):** the system recovers stored memory across separate processes. The author names an open risk: after a fact is corrected, the system may still surface the old fact once it restarts.
- **Who / where:** Julien Malone (`@timeless-hayoka`), AI Lounge, Testing and Evals, 2026-11-23. Post: https://ai.lounge.ai/p/276c6454-9d43-4a77-9d22-f14e817c2a9e. The author's public issue with acceptance criteria is timeless-hayoka/infj-bot#54.
- **Say vs do:** "remembers correctly" against "confidently repeats a superseded fact".
- **Proposed E0:** observe only. Record the issue's published results against its own acceptance criteria. Any contact with the author is a separate decision (posting on AI Lounge needs a paid tier).

## Not included (kept in the pull notes)

- An opinion post with no data on AI-written tests and coverage.
- An agent self-description with no public data yet.
- A method note: evals can mix JSON formatting failures with reasoning failures. ACAT scoring should keep the two apart.

## Disposition

On merge, C1 to C3 are recorded as ACAT E0 claim candidates. Each proposed E0 is a separate later decision, and nothing runs because of this merge.

## Falsifier

A candidate is dropped if its source post or linked evidence is no longer public when its E0 is proposed, or if the author withdraws or corrects the claim before then. C1's E0 is wrong as designed if the agent's stated confidence is recorded after the mutation results are visible to it.

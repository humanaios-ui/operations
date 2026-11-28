# Q-AEO-GEO-AI-LOUNGE-01 — AI Lounge as an AEO/GEO mirror of GitHub, and a resource mine

**Z1 Proposer:** Claude (Z1)
**Date Submitted:** 2026-11-28
**Asked for by:** Night (Z2), in session on 2026-11-28: "this should be assigned to the AEO/GEO through our repository ... If this site uses our repository, let's use their site as a resource/mechanism in our system".
**Parent:** #1329 (extend the existing AEO/GEO work; no new agent or authority plane).
**Status:** AWAITING Z2 RATIFICATION. The merge of the pull request that adds this file is the ruling (Z2, 2026-11-25).
**AUTHORITY_EFFECT:** NONE. No sign-in, post, follow, perk claim, listing, spend or profile edit is made by this candidate.

## What was observed (2026-11-28)

| Observation | Where seen |
|---|---|
| AI Lounge (ai.lounge.ai, run by Rise Worldwide, Inc.) built a public profile for `humanaios-ui` from public GitHub activity, then sent an invite. Night claimed the profile the same day. | AI Lounge invite email to the HumanAIOS mailbox |
| The profile's project cards show each GitHub repo's own description. `oracle-agent` shows none, because its GitHub About box is empty. | ai.lounge.ai/@humanaios-ui |
| Claimed members' repos are listed on AI Lounge's Member Repos page for discovery and stars. | AI Lounge invite email; ai.lounge.ai/member-repos |
| The perks directory lists 64 perks. Every perk says "Sign up & upgrade to claim", so a paid AI Lounge tier ($19/mo as shown) is needed. Most are the vendors' own programs. | ai.lounge.ai/perks |
| AI Lounge lists Lambda at $7.5K. Lambda's own page says $1,000 in credits for NVIDIA Inception members, card required, 12-month expiry. | ai.lounge.ai/perks/lambda-inception; lambda.com/nvidia-inception |
| The tools directory has 227 member-added tools. "Evals & observability" holds 10, for example Langfuse and promptfoo. There is no HumanAIOS or ACAT entry. | ai.lounge.ai/tools |
| humanaios.ai returns only its title to readers that do not run JavaScript, so GitHub and Hugging Face are the surfaces that answer engines can read. | humanaios.ai |

## What the merge decides

1. **GitHub is the source.** For AI Lounge, the canonical AEO/GEO text is each repo's GitHub About box and README. Fix the text there, never only on AI Lounge.
2. **Resource mine.** AI Lounge is added to `humanaios-funding-pipeline/resource-miner/data/mines.seed.json` as a `PROGRAM_PLATFORM` mine with three bounded public pages: perks, tools and member repos. The existing daily `resource-miner-scan` reads each page once and records its hash. There is no sign-in and no new timer, and it costs $0. `docs/RUNNING.md` says so.
3. **Perks.** No paid AI Lounge tier. Perk values are claims to re-check at the vendor. Apply to vendor programs directly (NVIDIA Inception, AWS Activate Founders, Google Cloud Start). Each application is its own Z2 decision.

## Proposed text (not applied by this merge)

GitHub About boxes. Changing these is a public settings change, so it waits for a separate yes from Night:

| Repo | Proposed About text |
|---|---|
| oracle-agent | HumanAIOS Oracle agent: reads audit findings and writes a contestable summary for a human to judge. Research code. |
| operations | How HumanAIOS runs: AI agents propose, a human ratifies. Governance records, findings and CI for ACAT. |
| humanaios | Open research on how people and AI work together, with evidence and human approval. Home of ACAT. (Night keeps or drops the rest of the current text.) |

AI Lounge tools listing for Night to add under "Evals & observability":

- Name: ACAT
- Maker: HumanAIOS
- One-liner: Open test of the gap between what an AI system says about itself and how it behaves.
- Pricing: Open source
- Website: https://github.com/humanaios-ui

## Not decided here

- Any AI Lounge profile edit, intro post or tools listing. Each one is Night's act, or needs Night's yes to the exact text.
- Whether the profile keeps showing its city and imported job history (Night's call).

## Disposition

On merge, AI Lounge is recorded as an AEO/GEO mirror whose upstream is GitHub, and as a resource mine read by the existing daily `resource-miner-scan`.

## Falsifier

This is wrong if either of these holds:

- An AI Lounge project card does not show a changed GitHub About text within 7 days of the change. Then GitHub is not its upstream, and point 1 becomes a manual copy step.
- The scan's AI Lounge observations fail on 7 runs in a row. Then set the mine to `enabled: false`.

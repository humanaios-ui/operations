# Q-AEO-GEO-PUBLIC-CANON-01 — one source for every public profile

**Z1 Proposer:** Claude (Z1)
**Date Submitted:** 2026-11-28
**Asked for by:** Night (Z2), in session on 2026-11-28: "This is exactly what I believe the AEO/GEO should be doing. It should fix the LinkedIn, Substack, GitHub, any public facing".
**Parent:** #1329 (extends the existing AEO/GEO work; no new agent or authority plane). Builds on Q-AEO-GEO-AI-LOUNGE-01 ("GitHub is the source").
**Status:** AWAITING Z2 RATIFICATION. The merge of the pull request that adds this file is the ruling (Z2, 2026-11-25).
**AUTHORITY_EFFECT:** NONE. No profile, site, post or setting is changed by this candidate. Nothing new runs.

## What the merge decides

1. `aeo-geo/PUBLIC_PROFILE_CANON.md` is the one source for HumanAIOS public words: name, role, one-liner, bio, about, company and ACAT lines, links, and the words that stay off.
2. AEO/GEO keeps every public surface matched to that file. A surface is fixed by changing the file first, then copying out.
3. Each copy-out to a public surface is a public post and waits for Night's yes to the exact text and place.

## What was observed (2026-11-28, read-only)

| Observation | Where seen |
|---|---|
| Three different dimension counts are public: 6, 11 and 12. | Hugging Face dataset card; lasting-light-ai.pages.dev; `acat-x` repo About |
| Two public pages claim an arXiv paper that is not public. | Hugging Face dataset card (arXiv:submit/7336774); humanaios.pages.dev header "ACAT v5.2 (arXiv)" |
| The Substack is named "Carly's Substack" with subtitle "My personal Substack". | humanaios.substack.com/about |
| humanaios.ai and the GitHub Pages site show bots only a title. The pages.dev sites, with stale numbers, are what web search returns first for "HumanAIOS ACAT". | page fetches; one web search |
| LinkedIn lists one job three times, and AI Lounge copies that list. | AI Lounge member profile |
| LinkedIn, X, ORCID and Zenodo could not be read by these tools. | fetch attempts |

## Proposed, not set up: a weekly drift check

| Field | Proposal |
|---|---|
| What | One GitHub Actions workflow in `operations`, Mondays 9 AM CT. It reads the public pages it can read without signing in: own repo About boxes, the GitHub profile, Substack about page, Hugging Face profile and org, humanaios.ai and the pages.dev sites. It checks that the source texts are there and the stay-off words ("arXiv", "peer-reviewed", "dimensions" with a number, "My personal Substack") are not. On drift it opens or updates one issue. It changes nothing. |
| Owner | Night (Z2). Built by Claude; reviewed by a different agent. |
| Purpose | Catch a public profile that drifts from the source before an answer engine copies it. |
| Cost cap | $0. Public repo, so Actions minutes are free. About 1 minute a week. |
| Off-date | 2027-03-01, the same as the Monday running-list check. |
| RUNNING.md row | `public-profile-drift-check` · Mondays 9 AM CT · reads public pages, opens one issue on drift, $0 · owner Night · stops 2027-03-01 |
| Not covered | LinkedIn and X block automated reads. Night checks them by eye after any change. |

A cheaper choice is to add the same check as one step of an existing daily timer, `haios-standing-audit`. That adds no new timer, but a failure there would hide among that job's other checks.

The merge does not set this up. It needs its own yes.

## Falsifier

This is wrong if, 30 days after Night says yes to a surface's text, that surface still differs from the source and no one has noticed, or if the source itself holds a claim that no public record backs. A surface Night has not yet said yes to does not count.

## Disposition

On merge, `aeo-geo/PUBLIC_PROFILE_CANON.md` is the source for HumanAIOS public words. No profile, site or job changes until Night says yes to that item.

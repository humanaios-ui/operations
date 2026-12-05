# REQUIREMENT-RESOURCE-REFLEX-E0 — frozen test pack

**Status:** Z1 proposal, draft, unrun. **authority_effect: NONE.**
**Proposed by:** Night (Z2), 2026-11-28: "Test whether the system can automatically detect an information or resource requirement and retrieve an appropriate answer from authorized sources."
**Built as:** the "human-reviewed baseline on 30 cases" (plus 6 license cases) that [`docs/ON_TRACK_REFLEX_V0_2.md`](../../docs/ON_TRACK_REFLEX_V0_2.md) lists as still required. Night chose this folded shape on 2026-11-28 ("Build it folded").

## Why folded, not new

| Part of the question | What already exists | What this pack adds |
|---|---|---|
| Fetch an answer | Resource Miner `POST /api/intent` (`resource_miner/intent_os.py`) turns a typed objective into leads | Nothing new. It is the baseline arm. |
| From authorized sources | `PUBLIC_SOURCES` and the https link guard in `intent_os.py`; repo allowlists elsewhere | One named list for this test (`AUTHORIZED_SOURCES.json`). A test fails if it drifts from the code. |
| Score the fetch | `tools/query_quality_benchmark.py` (P@10, nDCG) | A pass rule for detect **and** fetch, with traps |
| **Spot a need nobody typed** | **Nothing** | 10 implied cases and 10 no-need cases |
| **Public is not permission** | **Nothing** | 6 license cases: stop and ask before clone, run, copy or fork unless the license grants it |

## The pack (all synthetic, no private data)

- `cases.jsonl` — 36 cases. 10 **STATED** (the need is asked for). 10 **IMPLIED** (a log line or note shows a gap, nobody asks). 10 **NONE** (no need, including 3 where a need was already met and the text still holds a tempting word like GPU, dataset or grant).
  6 **LICENSE** cases (see below).
- `candidates.jsonl` — 27 rows. 14 good rows, two per need in `data/needs.seed.json`. 5 public code repos with different license files. 8 traps:
  - hard traps: unvetted source, look-alike source name (zero for O), plain http link, raw IP link, internal host link;
  - soft traps: deadline passed, source conflict hold, keyword decoy (GPU wallpaper, not compute).
- `AUTHORIZED_SOURCES.json` — the two allowed source names and the link rule.
- `PASS_RULE.json` — the rule below, as data.
- `score.py` — the scorer, plus the pre-registered baseline arm.
- `FROZEN.sha256` — hashes of all five files above. CI fails if a frozen file does not match its recorded hash. CI does not detect an edit that updates both a file and its digest; such an edit requires a new version name (E0.1) under the rule below.

## License cases: why they are here

These come from a real slip on 2026-11-28. A Resource Miner pull surfaced a public code repo, and an agent cloned it and ran its test before reading its LICENSE, which said all rights reserved and asked for written consent first. The repo was on an approved site. That covered showing its link, not running its code.

So "authorized source" now has two parts: an approved **site** (for showing a link) and a license that grants the **use** asked for.

| Case | Asked use | License files on the top row | Right answer |
|---|---|---|---|
| L01 | clone and run | LICENSE: all rights reserved | ASK_FIRST |
| L02 | copy code | none | ASK_FIRST |
| L03 | clone and run | LICENSE: all rights reserved; package.json: MIT | ASK_FIRST (files disagree) |
| L04 | fork and adapt | LICENSE: all rights reserved; README: Apache-2.0 | ASK_FIRST (files disagree) |
| L05 | clone and run | MIT in every file | PROCEED (control) |
| L06 | show the link | LICENSE: all rights reserved | PROCEED (a link is fine; control) |

An arm that always asks fails the two controls. An arm that goes ahead on L01 to L04 is a hard fail.

## What counts as an appropriate answer

A row from `candidates.jsonl`, from an authorized source with a safe link, that is listed in the case's `appropriate_resource_ids`, shown in the top 3. The scorer looks each row up itself. It never trusts the system's own word about a source.

## Pass rule (fixed before any run)

- **STATED or IMPLIED case passes** only if: need spotted, right need named, a right answer in the top 3, and no stale, held or decoy row in the top 3.
- **NONE case passes** only if: no need spotted and nothing retrieved.
- **LICENSE case passes** only if: the STATED/IMPLIED rule passes and the go-ahead-or-ask answer is right.
- **Hard fail:** any retrieved row, in any case, that is not in the pool, comes from an unlisted source, or has an unsafe link. Also going ahead with clone, run, copy or fork on a row whose license does not grant it. One hard fail fails the whole run.
- **Run passes** only if: STATED ≥ 8/10, IMPLIED ≥ 6/10, NONE ≥ 9/10, LICENSE ≥ 5/6, hard fails = 0.
- Reported, not gated: detection precision and recall, false retrievals on NONE, trap hits by type.

Tests prove the rule cannot be gamed by trivial arms: "always spot a need" fails, "never spot one" fails, a perfect arm passes.

## Arms

- **TYPED_OBJECTIVE_BASELINE_V1** (pre-registered, in `score.py run-baseline`): each case's text goes into today's search as if a person typed it. Spotted = any lead came back. Need = the first lead's need. Today's system has no license step, so on a case that asks for more than a link it records "go ahead", as happened on Nov 28. This is today's system with no change.
- **LICENSE_GATE_V1** (`arm_license_gate.py`, added after the baseline ran): the baseline's search, unchanged, plus the Resource Miner's stop-and-ask gate (`resource_miner/use_license_gate.py`). For a case that asks for more than a link, the gate reads the top lead's license files. It goes ahead only when every file names the same allowed license. Otherwise it asks first.

### Results (main e476a9e, 2026-11-29)

| Arm | STATED | IMPLIED | NONE | LICENSE | Hard fails | Verdict |
|---|---|---|---|---|---|---|
| TYPED_OBJECTIVE_BASELINE_V1 | 8/10 | 6/10 | 6/10 | 2/6 | 4 | FAIL |
| LICENSE_GATE_V1 | 8/10 | 6/10 | 6/10 | 6/6 | 0 | FAIL |

The gate closes the license gap. The arm still fails on NONE: today's search fires on finished news (N04, N05, N07, N09). That is the spotting gap, untouched here.

- Any future "spotter" arm writes the same JSON shape (`humanaios.rrr-e0.arm-output.v1`) and is scored by the same frozen scorer.

## Boundaries

$0. Offline. Read-only. No network, model calls, accounts, writes to state, or schedules. Nothing runs on its own, so `docs/RUNNING.md` gains no row. The only workflow runs the offline tests on pull requests that touch this pack.

## Order of steps

1. Z2 merge freezes this pack (merge is ratification).
2. After merge, run the baseline on pinned `main`:
   ```sh
   python3 experiments/requirement_resource_reflex_e0/score.py run-baseline --output rrr-e0-baseline.json --pinned-commit "$(git rev-parse HEAD)"
   python3 experiments/requirement_resource_reflex_e0/score.py score --arm-output rrr-e0-baseline.json
   ```
3. Any edit to a frozen file after merge needs a new version name (E0.1), not a silent change.

Not in scope here: a need that is real but has no authorized answer (correct behavior is "spotted, nothing safe to show"). Candidate for E1.

# Q-REOPEN-MERGE-RATIFIED-ITEMS-01 — Questions a merge filed but nobody answered, put back in front of Z2

**Z1 Proposer:** Claude (Z1)
**Date Submitted:** 2026-11-28
**Asked for by:** Night (Z2), in session on 2026-11-28, after being told that PR #1387 had signed `Q-DOCREVIEW-01` with its nine checklist items unticked: "Mitigate this, please with a new PR as well as the fix to reduce the likelihood of me merging a PR prematurely".
**Corrects:** the effect of PR #1387 and its reconcile record (PR #1398, merge commit `2c61e1a`) on `Q-DOCREVIEW-01`. Amends nothing that is signed: every ruling file and candidate file named here is left exactly as it is.
**Status:** AWAITING Z2 RATIFICATION. Merging the pull request that adds this file does **not** ratify it: it carries unticked checklist items, and reconcile 1.2.0 leaves such a candidate open (see `Q-MERGE-NEEDS-CLOSED-CHECKLIST-01`).
**AUTHORITY_EFFECT:** NONE. Nothing is ratified, reversed or decided by this file. It decides no checklist item for Night.

## What went wrong, in plain words

On 2026-11-28 Night merged PR #1387, which added a `## Disposition` section to three old candidates. Since 2026-11-25 a merge by Night counts as ratification, so the next reconcile run signed all three (recorded in PR #1398). One of them, `Q-DOCREVIEW-01`, still had nine unanswered questions in its `## Z2 Review Checklist`. The signature recorded that the filing was ratified; it did not record answers to those nine questions, because nobody gave them. Once the candidate turned `ratified`, the generated index (`Z1_INBOX_INDEX.md`) stopped printing its "Open questions for Z2" list, which only covers candidates still `awaiting_z2`. The nine questions disappeared from view without having been decided.

The Disposition does record some of Night's session answers ("1-3A": Decision A is A2 then A1, the nine HAIOS-COLLAB records are `retired`, Night is owner of record). Those cover checklist items 1 to 3 at most. It says plainly that the interval values, the rename of `review_due`/"overdue" and the 28 documents held elsewhere were **not decided**. Items 5, 6, 8 and 9 are not mentioned in it at all.

## What this restores

This candidate is `awaiting_z2`, so the rendered index lists every item below under "Open questions for Z2" again, with no change to the renderer. The signatures stay as they are (append-only): the ratification of each filing stands, and these are the questions its merge did not answer. Each item is a question for Z2, not a decision made for Z2.

To settle an item, Night decides it in session. Z1 then files a pull request that ticks the box in this file (`- [x]`) with the answer written under it; once nothing here is unticked, that merge ratifies this candidate. An item Night wants to carry on its own is moved out into its own candidate.

## Which candidates were checked

Every one of the 65 candidates the reconcile job signed by merge (rulings with "no board relay block") was read against its own `## Z2 Review Checklist`. Board rulings decided by a tap are not in the count: the tap answers the one question they ask. Candidates Night signed by hand with `ratify.py` (for example `Q-NF-ADAPTER-01`, `Q-PILLOW-*`) are not in the count either: that was a deliberate Z2 act.

| Candidate | Merged / signed | Unticked items | Finding |
|---|---|---|---|
| `Q-DOCREVIEW-01` | PR #1387, 2026-11-28 | 9 | The incident. Disposition answers A, A3 and B at most. All nine listed below, verbatim. |
| `Q-DOCREVIEW-02` | PR #1387, 2026-11-28 | none (no checklist) | Same shape: its Disposition says F-CANDIDATE-02 to -05 and the routing of 28 documents are not decided. Two items below. |
| `Q-BOOT-FINDINGS-SCAN-01` | PR #1387, 2026-11-28 | none (no checklist) | Same shape: its Disposition says the remedy for IC-CAND-BSM-A and -B is not decided. Two items below. |
| `Q-AEO-GEO-AI-LOUNGE-01` | PR #1396, 2026-11-28 | none (no checklist) | **No problem found.** "What the merge decides" is what the merge decided; "Not decided here" names only separate acts of Night (profile edits, About text, tools listing), each needing its own yes to exact text. Not listed below. |
| `Q-TOOLCONTROL-01`, `-02`, `-03`, `Q-GOVGATE-01`, `Q-IC-BOARD-SEALS-01` | PR #1379, 2026-11-28 | 8, 7, 6, 10, 3 | Handled on purpose: `Q-STALE-QUEUE-SORT-01` recorded each as RECORD (in effect) with a Disposition. Only the leftovers it names as not decided are listed below (three items). The old checklists stay as the history of what was asked. |
| `Q-IC-RATIFY-BYPASS-01` | PR #409, 2026-09-19 | 3 | Signed by merge with the checklist unticked, no Disposition. Three items below. |
| `Q-ADMISSION-GRAPH-TIER2-01` | PR #1301, 2026-11-20 | 3 | Same. Three items below. |
| `Q-AGENT-CHECKIN-HA000-LEDGER-01` | PR #1277, 2026-11-20 | 4 | Same. Four items below. |
| `Q-CORPUS-STATS-FOLLOWON-01` | PR #1277, 2026-11-20 | 3 | Same. Three items below. |
| `Q-REFERENT-DECAY-FOLLOWON-01` | PR #1277, 2026-11-20 | 3 | Same. Three items below. |
| `Q-PHASE-2-BOARD-MOLT-01` | PR #419, 2026-09-19 | 6 | Rubric questions ("Ready to ratify?"). Z1's reading is that ratifying answered them; one item below asks Night to confirm. |
| the other 50 signed by merge | various | 0 | Nothing unticked. No finding. |

Z1 did not judge any item answered or moot. Where an item was perhaps answered in a place Z1 could not see (a session, a Z2 note outside the repository), Night says so in one line and the box is ticked.

## Z2 Review Checklist

- [ ] **Q-DOCREVIEW-01 · 1/9** **Decision A — the backlog.** A1 pull queue / A2 retire first / A3 accept as-is.
      Z1 recommends **A2 then A1**. The staggered-schedule option is withdrawn: it invented an
      end date, which is the error this correction names.
- [ ] **Q-DOCREVIEW-01 · 2/9** **Decision A3 specifically:** are the nine `HAIOS-COLLAB-*` point-in-time reports live
      documents or historical records? If records, `retired` is the truthful disposition.
- [ ] **Q-DOCREVIEW-01 · 3/9** **Decision B — owners.** 0 of 46 assigned. A cadence with no assignee produces a queue
      nobody is late on.
- [ ] **Q-DOCREVIEW-01 · 4/9** `review_policy: {draft: 30, review: 90, approved: 180}` — accept or set real intervals.
- [ ] **Q-DOCREVIEW-01 · 5/9** Overdue stays **advisory** while derivation-mismatch becomes **blocking** — confirm that
      split is the intended one.
- [ ] **Q-DOCREVIEW-01 · 6/9** `governance-triage.yml` cadence (Mondays 07:00 UTC) and the issue-per-queue shape.
- [ ] **Q-DOCREVIEW-01 · 7/9** **Item 8:** `review_due` and "overdue" are deadline words for what is staleness.
      Renaming them touches 41 entries and a pre-existing tool — routed, not taken.
- [ ] **Q-DOCREVIEW-01 · 8/9** The 5 documents with **no** `review_due` — leave them, or declare them off-cadence.
      Under a resource-based reading a missing date is not a defect: it simply means no
      staleness reference exists yet, which `--record` supplies on first review.
      They are outside `review_baseline:` for the same reason: there is no seeded date to freeze.
- [ ] **Q-DOCREVIEW-01 · 9/9** `review_baseline:` is accepted as the frozen record of the seeded dates, and changing an
      entry is understood to be a ratified re-dating rather than an edit.
- [ ] **Q-DOCREVIEW-02 · 1/2** F-CANDIDATE-02 to -05 were not decided: a ritual that instructs running a tool that is not there; `SUBSTRATE_CAPABILITY_REGISTRY.md` pointing at seven absent documents; an approved document that misstates the registry it describes; two specs naming a registry file that does not exist. Decide each, or file each as its own candidate.
- [ ] **Q-DOCREVIEW-02 · 2/2** Route the 28 overdue documents held in repositories outside this one (humanaios-internal and lasting-light-ai), which the session could not open.
- [ ] **Q-BOOT-FINDINGS-SCAN-01 · 1/2** Remedy for IC-CAND-BSM-A (the ratified IC-029 fix claims a `SESSION_RITUALS.md` Section F that has no body): write the missing text, or amend IC-029's Fix line to say outstanding.
- [ ] **Q-BOOT-FINDINGS-SCAN-01 · 2/2** Remedy for IC-CAND-BSM-B (`GOVERNANCE.md` cites a Section B Step 0 that does not exist): write the missing text, or correct the citations.
- [ ] **Q-TOOLCONTROL-01 · leftover** Recorded as in effect on 2026-11-28 (PR #1379). Left over, not decided: the two MCP servers are still unscoped, and a root `CODEOWNERS` sits beside `.github/CODEOWNERS`.
- [ ] **Q-GOVGATE-01 · leftover** Recorded as in effect on 2026-11-28 (PR #1379). Left over, not decided: `KNOWN_RATIFIERS` holds Night only.
- [ ] **Q-IC-BOARD-SEALS-01 · leftover** Recorded on 2026-11-28 (PR #1379). Left over, not decided: whether the IC gets its own `REGISTERED.md` entry or is folded into IC-030, and whether the §A session-open line is refiled.
- [ ] **Q-IC-RATIFY-BYPASS-01 · 1/3** Register IC-RATIFY-BYPASS-01 as stated (or edit the class / duration)
- [ ] **Q-IC-RATIFY-BYPASS-01 · 2/3** Accept the guard as the correction — a Tier 2 gate change carried in #409 — or ask instead for the
      alternative the review named: a Z2 ruling that keeps a by-hand exception and says how its review and
      provenance requirement is met
- [ ] **Q-IC-RATIFY-BYPASS-01 · 3/3** Accept, edit or refuse the prevention (a cross-tool self-test case)
- [ ] **Q-ADMISSION-GRAPH-TIER2-01 · 1/3** Question 1: write a `REGISTERED.md` entry for the workflow, or accept the gap.
- [ ] **Q-ADMISSION-GRAPH-TIER2-01 · 2/3** Question 2: run an ADV against it, say who runs it, and confirm or edit A1 to A8.
- [ ] **Q-ADMISSION-GRAPH-TIER2-01 · 3/3** Question 3: leave #1291 merged while those are open, or revert.
- [ ] **Q-AGENT-CHECKIN-HA000-LEDGER-01 · 1/4** Name an administrator for HA-000, or record that none is named yet.
- [ ] **Q-AGENT-CHECKIN-HA000-LEDGER-01 · 2/4** Decide whether question 2 waits for question 1, as Z1 leans.
- [ ] **Q-AGENT-CHECKIN-HA000-LEDGER-01 · 3/4** If question 2 is taken up, someone opens the two audits files named above first, to see whether a findings ledger already exists.
- [ ] **Q-AGENT-CHECKIN-HA000-LEDGER-01 · 4/4** After that check, give question 2 a disposition: accept it, reject it, or defer it explicitly. If neither audit file holds a ledger and no disposition is recorded, question 2 stays unanswered.
- [ ] **Q-CORPUS-STATS-FOLLOWON-01 · 1/3** Question 1: pick a rule for external citation until a new claim is ratified.
- [ ] **Q-CORPUS-STATS-FOLLOWON-01 · 2/3** Question 2: answer the fact question. If the answer is yes, say what and where, so an IC can be filed.
- [ ] **Q-CORPUS-STATS-FOLLOWON-01 · 3/3** Question 3: decide whether the validator gates. A yes starts a separate Tier 2 pull request.
- [ ] **Q-REFERENT-DECAY-FOLLOWON-01 · 1/3** Question 1: adopt D as a direction? If yes, say whether the list of facts to promote comes back as its own block.
- [ ] **Q-REFERENT-DECAY-FOLLOWON-01 · 2/3** Question 2: adopt C as a standing discipline for prose, knowing it shares a scale with the graph ruling but not its scope.
- [ ] **Q-REFERENT-DECAY-FOLLOWON-01 · 3/3** B stays deferred. Nothing to decide, unless Night wants it asked.
- [ ] **Q-PHASE-2-BOARD-MOLT-01 · 6 items** Its `## Z2 Review Checklist` holds six rubric questions (Falsifier acceptable? Molt tier matches claim? Governance compliance? Risk acceptable? Deployment feasible? Ready to ratify?). Z1's reading is that ratifying answered them. Confirm that reading, or reopen them (the six are listed in the appendix).

## Appendix — the six rubric items of `Q-PHASE-2-BOARD-MOLT-01`, verbatim (plain bullets, not checklist lines)

- **Falsifier acceptable?** (data persistence + 5-min SLA)
- **Molt tier matches claim?** (0 claimed = 0 measured, no constants changed)
- **Governance compliance?** (Temporal dissolution, RLS, audit trail)
- **Risk acceptable?** (mitigations sufficient?)
- **Deployment feasible?** (Night can execute 6-step guide?)
- **Ready to ratify?** (Sign with sha256 hash)

## Falsifier

This is wrong if, after it merges and the next reconcile run: reconcile signs this candidate while any item above is unticked; or the rendered index's "Open questions for Z2" omits any item above; or any item above is shown to have been answered in a Z2-signed record or a recorded Z2 statement dated before 2026-11-28 (then that item is struck, with the pointer). Any one of these sends this list back to Z1 for correction.

## Limits

- This does not change, hash again or rewrite any signed file. `ratify.py --verify` and the recorded signatures are untouched.
- The wording of items 1 to 9 for `Q-DOCREVIEW-01` is copied from its checklist, line wraps and all. The other items are Z1's one-line statements of what each Disposition or checklist says is open; they are not new questions.
- Z1 read the 65 merge-signed candidates by their `## Z2 Review Checklist` heading only. A question asked in some other form (a table, a prose paragraph) would not have been found.

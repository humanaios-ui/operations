# Q-MERGE-NEEDS-CLOSED-CHECKLIST-01 — A merge ratifies a candidate only when its Z2 Review Checklist has no unticked item

**Z1 Proposer:** Claude (Z1)
**Date Submitted:** 2026-11-28
**Asked for by:** Night (Z2), in session on 2026-11-28: "Mitigate this, please with a new PR as well as the fix to reduce the likelihood of me merging a PR prematurely".
**Amends:** the `scope` row of `z1-inbox/2026-11-25/Z2_RULING_MERGE_RATIFIES_ALL_CANDIDATES.md` ("The merge of any pull request that carries an `awaiting_z2` candidate"). That ruling file is not edited. Read together, the two say: the merge ratifies a candidate, unless the candidate still asks questions.
**Status:** AWAITING Z2 RATIFICATION. The code in the same pull request takes effect when it merges, as any change to a gate does. This candidate asks Night to confirm the rule it implements. Merging does not ratify this file: it has an unticked item.
**AUTHORITY_EFFECT:** NONE. The rule only ever withholds a signature. It signs nothing and decides nothing.

## What this decides, in plain words

On 2026-11-25 Night ruled that a merge always ratifies. On 2026-11-28 that meant a merge signed `Q-DOCREVIEW-01` with nine questions still open. This candidate narrows the rule in one place:

1. **The reconcile job** (`tools/intent_os_reconcile_v1_0.py` 1.2.0) leaves a candidate `awaiting_z2` when its `## Z2 Review Checklist` has any unticked `- [ ]` line. It lists the candidate as LEFT-OPEN with each unticked line named, in the job summary and in the reconcile pull request. The index keeps printing those questions.
2. **A check on every pull request** (a step in `.github/workflows/z2_ratification_gate.yml`, using `--guard`) fails when a pull request turns a plain candidate `ratified` while items are unticked, and names each item. It warns, without failing, when a pull request files or edits a candidate that has open items, so the person about to merge is told the merge will file it and will not ratify it.
3. **To close a checklist:** tick each box (`- [x]`), with Night's answer written under it, in the candidate's own pull request; or move a question out into its own candidate. Either way the answer is Z2's, said in session or in review.

## What is not changed

- A board ruling decided by a tap on the Intent-OS board. The tap answers the one question its `## Ruling` section asks; its single checklist line is that question.
- A candidate with no `## Z2 Review Checklist`, or with every item ticked: signed on merge exactly as before (same signature, same files).
- Candidates Night signs by hand with `.z1-control/ratify.py`: that tool is untouched. The pull-request check does fail the index change it produces if items are unticked; tick them in the same pull request.
- Every signature already written. Nothing is re-signed or rewritten (append-only). `Q-REOPEN-MERGE-RATIFIED-ITEMS-01` puts the affected questions back in view.
- The constitution, policy JSON and `CLAUDE.md`. Not touched.

## Consequence to know before merging

A pull request that files several old candidates and writes a `## Disposition` section for each (the shape of `Q-STALE-QUEUE-SORT-01` and PR #1387) will no longer sign any candidate whose checklist is still unticked. Its author ticks the answered boxes in the same pull request, or the candidates stay open and visible. That is the intended friction.

## Z2 Review Checklist

- [ ] **Confirm the narrowing of the 2026-11-25 ruling:** a merge ratifies a plain candidate only when no `- [ ]` item remains in its `## Z2 Review Checklist`. Tap-decided board rulings are unaffected.

## Falsifier

This is wrong if, after it merges: the reconcile job signs a plain candidate whose checklist has an unticked item; or the pull-request check passes a pull request that turns such a candidate `ratified`; or the check fails a pull request that only files or edits an `awaiting_z2` candidate; or a board ruling decided by a tap is held back by it. Any one sends the rule back to Z1.

## Limits

- It reads the heading `## Z2 Review Checklist` and the `- [ ]` lines under it, the same way the index renderer does (`.z1-control/render.py`, `open_questions`). A question asked in another form is not seen.
- It cannot stop the merge itself. Whether the check is a *required* status check is a repository setting Z1 does not change: see the pull request description for the exact setting.
- The reconcile job runs after a merge, so it prevents the signature, not the merge. The pull-request check is what warns beforehand.

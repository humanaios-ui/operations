# PR Workflow & Findings Management Guide

**Purpose:** Standardize how we handle PR review findings and maintain quality gates  
**Applies to:** All PRs in humanaios-ui/operations  
**Last Updated:** 2026-12-14

---

## INTENT-OS consequential work: independent verification gate

For consequential INTENT-OS work and shared components that materially affect it, follow the Z2-ratified [Independent Verification Rule](../CLAUDE.md#intent-os-independent-verification-rule) and decision record [#1565](https://github.com/humanaios-ui/operations/issues/1565).

- Name the builder and a separate verifier before consequential work begins.
- The verifier must not have authored the candidate or corrective patch. Review the exact current head and relevant artifact digests in a fresh context.
- Only an explicit PASS for the exact head, with no unresolved material findings, clears the verification gate. FAIL, HOLD, UNKNOWN, incomplete evidence, stale review, or a changed head means VERIFICATION_PENDING / HOLD.
- A push after review invalidates the affected review. Re-run the independent review on the new exact head.
- Green CI and local checks are execution evidence, not independent verification and not merge readiness.
- The verifier cannot authorize a merge, release, deployment, or external action. Human approval and any action-specific authorization remain separate.

Work outside the scope of #1565, including unrelated PRs and purely cosmetic or typo-only edits, does not require a separate verifier under this rule. Record the #1565 verifier disposition as **N/A**; ordinary self-checks are not independent verification. All other applicable review, CI, admission, and human approval requirements remain in force.

## Quick Start: New PR with Findings

### 1. **Create Task for Each Finding (Session Start)**

When a PR arrives with N findings, immediately create tasks:

```bash
/task create "PR #342: Fix accuracy calculation logic (F-001)" "File: tools/smag_meta_feedback_v1_0.py. Issue: conditional returns same value. Priority: High"
/task create "PR #342: Correct tool ID allocation (F-002)" "File: tools-manifest.yaml. Issue: duplicate HAIOS-TOOL-163. Priority: High"
/task create "PR #342: Update Meta-SMAG documentation (F-003)" "File: audits/*.md. Issue: forecasts inflated. Priority: Medium"
```

This gives visible tracking and prevents losing work to context limits.

### 2. **Open PR Findings Doc** (Optional but Recommended)

Use the template at `.claude/PR_FINDINGS_TEMPLATE.md`:

```
cp .claude/PR_FINDINGS_TEMPLATE.md /tmp/pr-342-findings.md
# Open in your editor or publish as a Claude Doc for live tracking
```

Update as you fix each finding:
- Mark status: In Progress → Fixed
- Add CI validation notes
- Track blockers

### 3. **Fix Findings Systematically**

For each task:

```
1. Read the finding carefully (line numbers, context)
2. Reproduce the issue locally
3. Apply the fix (code or docs)
4. Run: ./scripts/verify_pr_readiness.sh
5. If green: record only that scripted checks passed; do not claim independent verification or merge readiness.
6. If red: Debug, fix root cause, re-run verify script before proceeding.
7. Commit with clear message naming the finding.
8. After the final corrective commit, follow section 4: push, confirm the remote PR head, and obtain the applicable independent review before the human merge decision.
```

**Example flow:**
```bash
# F-001: Fix accuracy calculation
cd /home/user/operations
python3 tools/smag_meta_feedback_v1_0.py --dry-run  # Reproduce
# ... edit tools/smag_meta_feedback_v1_0.py
./scripts/verify_pr_readiness.sh  # Validate
git add tools/smag_meta_feedback_v1_0.py
git commit -m "fix(meta-smag): correct accuracy calculation logic"
/task update task_xyz --status completed
```

### 4. **Verify Before Each Push**

```bash
# Run the scripted local checks only; other applicable gates remain separate.
./scripts/verify_pr_readiness.sh

# If green:
# Scripted checks passed only. A new push invalidates any prior exact-head verifier review.
git push -u origin branch-name

# If red:
# ... fix issues shown, re-run verify, re-commit
```

After the final successful commit and push, read back the current remote PR head SHA and confirm that it matches the intended commit. For consequential INTENT-OS work covered by #1565, request a separate review of that exact remote head and relevant artifact digests. Require explicit PASS with no unresolved material findings before the separate human merge decision; otherwise HOLD. Any later push invalidates the affected review and requires fresh verification. For work outside #1565, record N/A for that verifier field only. All other applicable CI, review, admission and human approval gates remain in force.

### 5. **Handoff: Summary for Z2**

Before merging, capture findings in the PR description or a Doc comment:

```markdown
## Findings Summary

| Finding | File | Status | Fix |
|---------|------|--------|-----|
| Accuracy calc logic | smag_meta_feedback_v1_0.py | ✓ Fixed | Rewrote conditional |
| Tool ID collision | tools-manifest.yaml | ✓ Fixed | Moved to 161 |
| Doc forecasts | audits/*.md | ✓ Fixed | Updated to ~4–5 |

**CI Status:** All required checks passing (execution evidence only).  
**Independent verifier (#1565):** For covered consequential work, record PASS on exact head <commit SHA> (report linked), or the actual non-PASS disposition. For work outside #1565 (including unrelated and purely cosmetic/typo-only work), record **N/A**.  
**Human decision:** pending / recorded separately.  
**Ready for merge:** For every PR, only after all applicable CI, review, admission, and separate human decision requirements are satisfied; otherwise HOLD. For consequential #1565-covered work, additionally require a separate exact-head verifier PASS with no unresolved material findings. For work outside #1565, this verifier field is N/A, not PASS.
```

---

## Verification Script

**Location:** `./scripts/verify_pr_readiness.sh`

**What it checks:**
- Tool manifest integrity (scan, validate, render)
- Document control integrity (scan, validate)
- Python linting (errors only)

**Usage:**
```bash
./scripts/verify_pr_readiness.sh          # Run all checks in this script only
./scripts/verify_pr_readiness.sh --verbose  # Show details
```

**Exit codes:**
- `0` = All checks in this script passed. This does **not** establish independent verification or merge readiness.
- `1` = A check failed, fix and retry

For consequential INTENT-OS work covered by #1565, merge readiness additionally requires a separate verifier PASS on the exact current head and relevant artifact digests, valid Coordinator admission, and the separate human decision. For work outside #1565, record the #1565 verifier disposition as N/A; all other applicable gates remain.

---

## Task Tracking Best Practices

### Create Upfront (Session Start)
- One task per finding
- Include file, line number, priority
- Group by category if helpful

### Update as You Go
- Mark as `in_progress` when starting
- Add notes for blockers or dependencies
- Mark as `completed` when fix is validated

### Merge Cleanup
- All tasks should be `completed` before merging
- If any remain open, that's a blocker signal

**Example Task Lifecycle:**
```
Created:     "PR #342: Fix accuracy calc"
In Progress: (after first commit)
Completed:   (after CI validates)
```

---

## Parallel Tracks (Future: Agent-Based)

For large PRs with independent fixes, consider parallel agents:

```
# Logic fixes (agent-1)
→ Fix accuracy calculation
→ Resolve tool ID collision

# Docs fixes (agent-2)
→ Update forecasts
→ Sync documentation

# Both run in parallel, merge results
```

When ready to implement, use `.claude/agents/` workflow or Workflow MCP tool.

---

## CI Validation Checkpoints

**Before each commit:**
```bash
./scripts/verify_pr_readiness.sh
```

**Before each push:**
```bash
git status                          # Verify clean
./scripts/verify_pr_readiness.sh    # Re-check
git push -u origin branch-name
```

**After push (automated):**
- GitHub Actions runs full CI suite
- Manifest integrity, quality, sonar, semgrep, Builder v1.7, etc.
- All must pass before merge

---

## Merge Strategy

**Default:** Merge commit (preserves history and authorship).

Merge execution is separate from readiness and requires a recorded human merge decision, all applicable CI, review and admission gates, and any required Z2 ratification. For consequential work covered by #1565, also require a separate exact-head verifier PASS with no unresolved material findings; otherwise HOLD. Outside #1565, record N/A for that verifier field only. A tool may execute a separately authorized merge; it must not infer permission from green CI, ratification, or verifier PASS alone.

Example merge commit message: `Merge pull request #XXX: [title]`. Record findings, CI evidence, applicable review and admission evidence, and the separate human decision.

---

## Troubleshooting

### "Manifest is stale"
```bash
python3 .tool-control/scan.py  # Regenerate
git add tools-manifest.yaml TOOLS_MANIFEST.md
git commit -m "chore: regenerate manifest"
```

### "TOOLS_MANIFEST.md is out of sync"
```bash
python3 .tool-control/render.py  # Regenerate
git add TOOLS_MANIFEST.md
git commit -m "chore: regenerate manifest docs"
```

### "Structural rule violations"
```bash
python3 .tool-control/validate.py  # Show all violations
# Fix each violation in tools-manifest.yaml (curated fields, not mechanical)
./scripts/verify_pr_readiness.sh  # Re-check
```

### "CI passed locally but fails on GitHub"
- Check network (proxy, CA bundle)
- Verify all files are committed (`git status`)
- Re-run verify script before pushing
- If GitHub-specific, check runner environment (Python version, dependencies)

---

## Related Files

- **Verification Script:** `scripts/verify_pr_readiness.sh`
- **Findings Template:** `.claude/PR_FINDINGS_TEMPLATE.md`
- **This Guide:** `.claude/PR_WORKFLOW_GUIDE.md`
- **Project Authority:** `CLAUDE.md` (Z-roles, governance)
- **Tool Manifest:** `tools-manifest.yaml` (canonical tool registry)
- **CI Workflows:** `.github/workflows/tool-manifest.yml`, etc.

---

## Contact & Escalation

**Questions about PR workflow?** → This guide  
**Questions about Z2 governance?** → `CLAUDE.md`  
**CI gate failures?** → Check `verify_pr_readiness.sh` output, then debug  
**Merge-blocking issues?** → Contact Z2 (Night)

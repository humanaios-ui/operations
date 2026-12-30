# ECC for Codex CLI

> **Repository visit reflex (pilot):** Follow the bounded ENTER/EXIT handoff in [AGENTS.md](../AGENTS.md). This is not an instruction to bypass admission or publish without permission.

This provides a repo-local ECC baseline for Codex CLI.

## Repo Skill

- Repo-generated Codex skill: `.agents/skills/operations/SKILL.md`
- Claude-facing companion skill: `.claude/skills/operations/SKILL.md`
- Keep user-specific credentials and private MCPs in `~/.codex/config.toml`, not in this repo.

## MCP Baseline

Treat `.codex/config.toml` as the default ECC-safe baseline for work in this repository.
The generated baseline enables GitHub, Context7, Exa, Memory, Playwright, and Sequential Thinking.

## Multi-Agent Support

- Explorer: read-only evidence gathering
- Reviewer: correctness, security, and regression review
- Docs researcher: API and release-note verification

## INTENT-OS consequential verification

For consequential INTENT-OS work, a Codex session may act as verifier only when it is a separate, fresh review context and did not author the candidate or corrective patch. Inspect the exact commit and artifact digests, independently challenge the builder's claims, and examine relevant negative cases. Record the session/process boundary, prior exposure, conflicts, findings, and limitations. A different model or account label alone is not proof of independence.

If this Codex session built the candidate, it must not certify that candidate. If no suitable separate verifier is available, record VERIFICATION_PENDING / HOLD. The verifier cannot authorize admission, merge, release, deployment, or external action. Follow [CLAUDE.md — INTENT-OS Independent Verification Rule](../CLAUDE.md#intent-os-independent-verification-rule).

## Workflow Files

No dedicated workflow command files were generated for this repo. If workflow command files are added later, use them as reusable task scaffolds for recurring repository workflows.
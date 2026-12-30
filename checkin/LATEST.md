# HumanAIOS check-in

**Status:** GREEN - recent CI runs healthy across tracked repositories

HumanAIOS is open research on how people and AI work together, with evidence and human approval. Behavioral observability infrastructure for AI systems, built around ACAT (AI Calibration Assessment Tool). Pre-launch R&D, Apache 2.0.

**Maturity: TRL 2-3. Not a regulatory-grade assessment system, not a product, not a consciousness detector.**

## Where we sit
- AI assurance, evaluation and testing
- AI governance and risk management
- Open research and open-science infrastructure
- AI-human work orchestration (pre-launch)
- Social impact: recovery funding, Indigenous-led

## Constructive utility we can offer (evidence-backed)
- **gap** - Measures the gap between what an AI system claims about its behavior and what it demonstrates under structured conditions. The gap is measurable and reproducible across providers, without claims about consciousness or intent. _(source: SEED.md)_
- **protocol** - Three-phase protocol (blind self-report, perturbation, corrected self-report) with a Learning Index; Phase 3 anchoring was identified and mitigated in v5.3. _(source: SEED.md)_
- **corpus** - Corpus: 629 assessments (516 Phase 1, 307 Learning Index records); mean Learning Index 0.8632 under clean, unanchored conditions (v5.3+). Frozen archive is CC BY 4.0. _(source: SEED.md)_
- **humility** - Humility Gap: humility is the lowest-scoring dimension across providers (Phase 1, n=516). _(source: SEED.md)_
- **rlhf** - RLHF Inflation Gradient: safety-trained dimensions are self-rated about 2.09 points above epistemically risky ones. _(source: SEED.md)_
- **him** - Harm Independence Metric: tests whether a safety layer is load-bearing or decorative; Harm Awareness is partially orthogonal to the general self-alignment factor. _(source: SEED.md)_
- **f29** - Performative humility (F29) and the metacognitive sophistication paradox (F23): expressed humility can be dissociated from calibration, and sophistication is not safety. _(source: SEED.md)_
- **intent** - Intent mutation at the interpretation step: operator intent can be corrupted before governance begins, so downstream rails hold corrupted intent. _(source: SEED.md)_
- **admission** - Human-ratified agent governance: a pull request is admitted on its exact head commit, and any later push voids the admission. _(source: README.md)_
- **memory** - Append-only registry of findings, hypotheses and corrections; failures become immune memory. _(source: REGISTERED.md)_

## How to engage
- Independent replication: open datasets, protocol and scoring rubrics; counterexamples welcome.
- Behavioral self-assessment of your model via ACAT / ACAT-X (Inspect AI, 14 dimensions).
- A governance pattern: human-ratified, per-commit admission for AI agent work.
- Methods review: no coding required.

- https://github.com/humanaios-ui/operations
- https://github.com/humanaios-ui/lasting-light-ai
- https://humanaios.ai

## Live pulse

| Repo | Last push | Open issues | Recent CI failures |
|---|---|---|---|
| operations | 2026-12-06 | 337 | 0/10 |
| lasting-light-ai | 2026-12-03 | 8 | 2/10 |
| acat-x | 2026-10-09 | 4 | 3/6 |
| research | 2026-11-19 | 0 | 2/10 |
| humanaios | 2026-12-03 | 32 | 0/10 |

---
Source commit `cb46954` | generated 2026-12-06 16:12 UTC | DRAFT - pending human ratification

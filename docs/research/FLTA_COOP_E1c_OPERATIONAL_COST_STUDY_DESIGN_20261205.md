# FLTA-COOP-E1c — Evidence-Backed Operational Cost Study Design

**Date:** 2026-12-05  
**Subject:** Operational cost study design for Path B (Minimum Viable Cooperation)  
**Status:** Study design. TRL 2–3. No implementation authority.  
**Authority effect:** NONE  

## Purpose

Replace the unverified $6,000 annual fixed-cost assumption with a measured, source-linked cost baseline for Path B (sharing selected existing resources without employment conversion). The study uses only already-available or exportable evidence and does not authorize any live changes.

## Scope

- Software / hosting / tooling costs of the existing FLTA stack.
- Incremental cost of adding a small cohort of artists (the five synthetic artists or a modest real group) under Path B.
- Operator / support capacity (time, not just dollars).
- Explicit exclusions: new services that do not yet exist (shared purchasing, insurance, payroll, etc.), full Path C conversion costs.

## Data sources already in hand or readily exportable

| Source | What it provides | Status |
|---|---|---|
| Gmail invoices/receipts | Actual billed amounts (Slack $18, Railway $5, Microsoft $0, GitHub Copilot $116.11, X subscription) | Collected |
| Repository evidence (`findlocaltattooartists`) | Architecture: Cloudflare Workers (landing + marketplace), Supabase, Resend/Postmark; no billing data in repo | Available |
| Cloudflare dashboard / usage export | Requests, CPU, Workers Paid vs Free, domain costs | Exportable by operator |
| Supabase dashboard / usage export | Database size, MAU, storage, egress, Free vs Pro | Exportable by operator |
| Railway / other receipts | Hobby-plan usage breakdown | Already in Gmail |
| Operator time log (new, lightweight) | Hours spent on onboarding, moderation, rights review, dispute handling | Not yet collected |

## Proposed study steps

1. **Invoice inventory (complete)**  
   Continue the Gmail search for a rolling 12-month window. Categorize each charge as:  
   - Direct FLTA infrastructure  
   - Shared HumanAIOS tooling  
   - Unrelated  

2. **Usage baseline (operator export)**  
   One-time export from Cloudflare and Supabase dashboards covering the last 30–90 days:  
   - Requests, CPU, storage, egress, MAU.  
   - Compare against free-tier limits and paid floors.  

3. **Incremental Path B model**  
   Using the same five synthetic artists (or a defined real cohort):  
   - Estimate added requests, storage, and moderation events.  
   - Project whether the addition stays inside free tiers or crosses into paid floors.  
   - Allocate shared infrastructure costs without double-counting.  

4. **Operator capacity measurement**  
   Lightweight time log for 2–4 weeks of actual or simulated Path B activity (onboarding, moderation, rights checks). Convert to dollar cost only if a rate is supplied; otherwise report hours.  

5. **Output**  
   A single evidence note containing:  
   - Measured annualized software/hosting cost range.  
   - Operator-hour range.  
   - Explicit list of remaining UNKNOWNs.  
   - Comparison against the original $6,000 assumption.  
   - No implementation recommendation.  

## Framing constraints

- All figures remain measured or explicitly projected from measured data.
- No claim that Path B is viable, that artists will participate, or that any legal structure is approved.
- Implementation authority: NONE.
- Findings stay unregistered until independent review.

Synthetic design only. No live changes made.

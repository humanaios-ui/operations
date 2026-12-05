# FLTA-COOP-E1c — Path B Incremental Cost Verification

**Date:** 2026-12-05  
**Subject:** Actual incremental cost of delivering Path B through existing FLTA infrastructure  
**Status:** Verification note. TRL 2–3. No implementation authority.  
**Authority effect:** NONE  

## Claim under examination

The prior model assumed $6,000 in annual fixed costs for Path B. That figure has not been verified against existing software, hosting resources, or available support capacity.

## Existing infrastructure (repository evidence)

From `humanaios-ui/findlocaltattooartists` (inspected 2026-12-05):

- Cloudflare Workers is the sole intended hosted target.
  - `flta-public-landing` (Coming Soon Worker).
  - Marketplace Worker (Astro application: search, profiles, booking requests, moderation).
  - Private review Worker (Cloudflare Access, D1, AI binding).
- External services: Supabase (auth/data/storage), Resend or Postmark (email).
- Canonical domain: findlocaltattooartists.com.
- Current scope: two cities, no payment processing, no CMS, artist self-signup + moderation queue.

No billing receipts, usage metrics, or cost baselines appear in `docs/cloudflare-consolidation-e0.md`, `docs/deploy.md`, `docs/production-readiness.md`, or Wrangler configs.

## Public pricing context (late 2026)

- Cloudflare Workers Free: 100,000 requests/day, 10 ms CPU. Workers Paid starts at $5/month minimum per account (includes 10 million requests/month + CPU).
- Supabase Free: 2 active projects, 500 MB database, ~50k monthly active users, 1 GB file storage, 5 GB egress. Pro starts at approximately $25/month.
- Email providers: free tiers or low per-message costs at low volume.

## Incremental cost assessment for Path B

Path B = share selected existing resources (discovery, booking request flow, portfolios, moderation) with additional artists without employment conversion.

For a small cohort on the current stack:

| Component | Likely incremental annual cost | Notes |
|---|---|---|
| Cloudflare Workers + domain | $0 – ~$60 | Free tier sufficient for low traffic; Paid floor $5/month if exceeded |
| Supabase | $0 – ~$300 | Free tier covers modest use; Pro ~$25/month if needed for production reliability |
| Email | $0 – low tens | Existing provider interface; volume-dependent |
| Shared purchasing / insurance / formal admin | Not present | Would be new services, not current infrastructure |
| Operator / support capacity | UNKNOWN | Onboarding, moderation, rights review, dispute handling — dominant real cost |

**Software/hosting incremental cost** for modest Path B usage is therefore likely near $0 or in the low hundreds per year, not $6,000. The $6k figure does not appear derived from measured usage of the existing Workers + Supabase + email stack.

## Binding constraints

1. Operator/support capacity (unquantified in repository).
2. Explicit definition of which resources are shared and under what legal form (still required).
3. IRS classification risk if the actual working relationship resembles employment.

## Status

- $6,000 assumption: **unverified** and likely high for infrastructure alone.
- Actual incremental software/hosting cost on existing FLTA stack: **low** under modest load; exact number requires Cloudflare/Supabase billing or usage export.
- No live infrastructure changes made. Implementation authority remains NONE.

Synthetic verification only. No live changes made.

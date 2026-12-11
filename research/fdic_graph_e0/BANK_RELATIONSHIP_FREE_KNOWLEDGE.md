# FDIC-GRAPH-E0 — Bank relationship and free business knowledge pilot
Status: Z1 RESEARCH CANDIDATE; no admission, release, or authority effect.
Owner: existing issue #1553. Related: #1549, #731, #588, #711.
Date: 2026-12-09. No private account information, Gmail content, balances, or identifiers.

## Question and bounded outcome
Can the existing Resource Miner recover a practical, zero-price business learning pathway by correctly linking a fintech service, the legally distinct bank(s), public FDIC identification, the customer's conditional deposit-insurance status, and free FDIC/SBA education?

This is a **public graph of documented relationships**, NOT proof of any person's account holdings, actual FDIC coverage or current bank financial health.

## Public-source graph (E0)
Nodes:
- FDIC (US federal deposit insurer / institution-data publisher)
- FDIC BankFind Suite (public bank-identification and history tool)
- FDIC Money Smart for Small Business / SBA (free curriculum)
- Mercury (nonbank business financial technology provider)
- Choice Financial Group (partner bank named by Mercury)
- Column N.A. (partner bank named by Mercury)
- Mercury Sweep Network (program/network; destination banks UNKNOWN for any specific account)
- Relay (nonbank business financial technology provider)
- Thread Bank (partner bank publicly named by Relay; verify dated current arrangements)
- Small-business owner (generic learner, not identified)

Edges (evidence classification):
1. MERCURY --PUBLICLY_NAMES_BANK_PARTNER--> CHOICE_FINANCIAL_GROUP; Mercury FAQ; CURRENT_PROVIDER_STATEMENT.
2. MERCURY --PUBLICLY_NAMES_BANK_PARTNER--> COLUMN_NA; Mercury FAQ; CURRENT_PROVIDER_STATEMENT.
3. MERCURY --DESCRIBES_SWEEP_PROGRAM--> SWEEP_NETWORK; Mercury FAQ; CURRENT_PROVIDER_STATEMENT.
4. RELAY --PUBLICLY_NAMES_BANK_PARTNER--> THREAD_BANK; Relay disclosures; PROVIDER_CLAIM_NEEDS_DATED_READBACK.
5. FDIC --PUBLISHES--> BANKFIND; FDIC first-party site; VERIFIED_RESOURCE.
6. FDIC_AND_SBA --PROVIDE_FREE_BUSINESS_CURRICULUM--> MONEY_SMART_SMALL_BUSINESS; FDIC/SBA first-party description; VERIFIED_RESOURCE.

**Rejected edges / negative examples:** mercury->owns->choice; relay->owns->thread; all Mercury balances->held at->Choice; all savings or investments->FDIC insured; 'up to $5m'->unconditionally insured; fintech bankruptcy->FDIC guaranteed; consumer mailbox receipt->LLC revenue. A directed marketing claim is not a regulatory certification.

## Knowledge recovered → tasks
1. Banking Services: choose a fictitious business cash workflow; identify named service, regulated bank, depositor, account title, source date. Evidence product = custody-path diagram. PASS only when unknown destinations stay UNKNOWN.
2. Recordkeeping: classify synthetic payout notice, wallet credit and bank settlement as distinct events. Evidence product = duplicate-free ledger with source IDs. PASS when notices are not counted as settled cash.
3. Financial Management / Budgeting: reconcile synthetic beginning balance + inflows - outflows; track credit offsets separately. Evidence product = cash vs liability report. PASS if $0 promotional invoice is not marked as cash saved absent a justified counterfactual.
4. Cash Flow: mark funds pending vs settled vs held vs spendable. Evidence product = time-based availability record.
5. Risk Management: compare bank failure, fintech failure, records failure and fraud as DIFFERENT incidents. Evidence product = response map; avoid overstating FDIC.
6. Taxes and Tax Planning: separate personal vs LLC owner and payment provenance; create review questions, no tax determination.

## Evaluation
Freeze 12 synthetic cases: 6 sound and 6 adversarial. Each case: question, first-party link, dated source excerpt, claim, evidence-supported edge, expected answer, and counterevidence.
Track:
- 0 unsupported ownership/custody/insurance promotions
- 0 personal-to-LLC income promotions
- 0 duplicated payment amounts after deterministic reconciliation
- 100% preservation of unknowns where source lacks account evidence
- reproducible results and correction receipts
- time to complete lesson vs unguided baseline
Success is not measured by number of graph nodes or resource links.

## Work boundaries
No public posting of private financial records; no account linking, payment, transfers, investment, credential collection or external outreach. No new tracker/service/database. Reuse existing Resource Miner/Project Desk/Work-Learn. This branch is research for independent review only. Nonbinding educational information, not banking, legal or tax advice.

## Exact public source roots
- https://mercury.com/faq (bank partners, sweep coverage wording; captured December 2026)
- https://banks.data.fdic.gov/bankfind-suite/bankfind (bank identity)
- https://api.fdic.gov/banks/docs/ (public API)
- https://www.fdic.gov/consumer-resource-center/money-smart-small-business (FDIC/SBA free curriculum)
- https://www.fdic.gov/resources/consumers/consumer-news/2023-06.html (fintech and deposit insurance education; recheck current guidance)
- https://www.fdic.gov/resources/deposit-insurance/ (primary insurance guidance)
- https://relayfi.com/ (provider; retrieve specific current program disclosures before promoting bank-partner edge)

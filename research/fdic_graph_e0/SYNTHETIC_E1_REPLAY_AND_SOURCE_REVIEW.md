# FDIC-GRAPH-E1 — Synthetic exercises and source-to-edge replay
Date: 2026-12-09
Precedence: #1553, #1549, #731; draft PR #1561.
STATUS: Z1 research evidence; no admission, deployment, product or human-benefit claim.

## Frozen exercise set and two deliberately limited methods
12 synthetic assertions were created, two per Money Smart topic: one supported and one unsafe inference. Six lesson pairs:
1. Banking Services — Mercury bank-partner disclosure vs unconditional insurance assertion.
2. Recordkeeping — distinguish payout notice, wallet credit and settled deposit vs double-counting an $81.25 notice.
3. Budgeting and Financial Statements — $100 invoice offset by $100 credit vs counting discount as cash.
4. Managing Cash Flow — keep $75 pending until confirmed settled vs treating pending cash as spendable.
5. Risk Management — distinguish bank failure, fintech failure, ledger failure and fraud vs conflating their coverage.
6. Small Business Taxes — preserve wallet payee identity vs treating a personal email receipt as LLC revenue.

Cases and predetermined expected judgments: 6 SUPPORTED, 6 REJECT. No external personal financial data.

An intentionally weak **unguided surrogate** answered SUPPORTED whenever a claim contains financial key words. The guided demonstration used explicit, case-tagged detection rules developed with the same cases. Neither represents human performance or an independent model.

Reproducible local Python 3 stdlib run, 1,000 repeated evaluations, 2026-12-09:
- Unguided surrogate: 6/12 correct, 6/6 true statements detected, 0/6 unsafe inferences rejected, 6 unsafe claims falsely promoted.
- Case-tagged guided rule: 12/12 correct, 6/6 true statements detected, 6/6 unsafe inferences rejected, 0 unsafe claims falsely promoted.
- Median per complete 12-case batch: 0.00407 ms unguided; 0.00289 ms guided. Such microbenchmarks are dominated by implementation and timer noise, **not human review time**.
- Human reviewer minutes: NOT MEASURED. Independent blinded labels: NOT PERFORMED.
- Thus **NO demonstrated improvement in human accuracy, human workload, independent source-to-edge agreement, or generalization**. The only validated result is the fixed synthetic rule check.

Local run receipt SHA256: 6603ec96e1240ee65b13cae24ba8b1b185efd2ce406cc14b9e3a631e8b2189dd. Structural/source graph files remain separate.

## Source-to-edge validation: independent origin check (not an independent reviewer)
I cross-checked source assertions against documents published by source owners, rather than treating the graph's labels as truth.
- MERCURY -> CHOICE and COLUMN: Mercury business disclosures explicitly names these two regulated partner banks. Supported as PUBLIC_PROVIDER_DISCLOSURE; **does not establish which bank holds a specific customer balance**.
  https://mercury.com/legal/disclosures/business-banking
- MERCURY -> SWEEP_NETWORK: Mercury describes participating sweep-program network banks and conditional pass-through insurance. Supported as PROGRAM_DESCRIPTION; not account allocation or guaranteed $5m per customer.
  https://mercury.com/legal/disclosures/business-banking
- RELAY -> THREAD: Relay Help Center, article updated Aug. 11 2026, explicitly names Thread Bank as its banking partner. Upgrade from NEEDS_CURRENT_DATED_READBACK to CURRENT_PROVIDER_DISCLOSURE, still independent of account-specific confirmation.
  https://relayfi.com/hc/en-us/articles/14459309934868-Thread-Bank/
- FDIC -> BANKFIND: FDIC public bank data discovery; resource exists, institutional link supported. https://banks.data.fdic.gov/bankfind-suite/bankfind
- FDIC and SBA -> MONEY_SMART_SMALL_BUSINESS: official FDIC Money Smart presentation guide identifies joint curriculum with 14 modules, free and non-copyrighted. https://www.fdic.gov/consumer-resource-center/mssb-guide-presenting.pdf
- FDIC existence and named partner-bank status do **not** mean all fintech claims or customer funds are guaranteed.
- Bank CERT IDs, historical service agreements and exact passages with persistent captured hashes are NOT YET verified in this E1 pass. Independent human/institutional review NOT COMPLETED.

## Subsequent blind evaluation requirement
Before interpreting benefit, obtain independent labels on a held-out set unseen by the guide designer. Compare the same cases across shuffled method assignments, score false insurance and LLC-income promotions, confidence, review minutes measured with a clock, and correction retention. Use matched equal review budgets. Evaluate failures explicitly. Prevent zero-knowledge artificial accuracy claims.

## Extension into other institutions (candidate graph families, not yet admitted edges)
- NCUA -> federally insured credit unions; National Credit Union Share Insurance Fund, charter listings and quarterly call reports. https://ncua.gov/analysis/credit-union-corporate-call-report-data
- SBA -> SBDC/SCORE and official business training or mentorship referrals. https://www.sba.gov/local-assistance
- IRS -> small business tax guidance, forms, liabilities, deadlines. https://www.irs.gov/businesses/small-businesses-self-employed
- CFPB -> consumer complaints, provider responses, rights education. https://www.consumerfinance.gov/consumer-tools/
- SEC / FINRA / SIPC -> broker-dealer registration, oversight, investor-protection distinctions; NOT bank deposit insurance. https://brokercheck.finra.org/ and https://www.sipc.org/
- State Secretary of State -> public entity registration vs tax/bank/benefit eligibility; authority and access vary by state.
- DOL / state workforce agencies -> free training/registered apprenticeships, eligibility and funded benefits; verify first-party rules before qualification.

Knowledge-to-resource mapping is DISCOVER -> FIRST-PARTY PROVENANCE -> LEGAL ENTITY -> ELIGIBILITY -> COST -> ACCESS -> PRACTICE -> MEASURED OUTCOME. No automatic account opening, benefit claim, data upload, payment, or representation of user eligibility.

## Release posture
Research draft only. Do not merge or claim human outcome until independent blinded replay, source screenshots/record digests and check runs are witnessed. No private financial records in this file.

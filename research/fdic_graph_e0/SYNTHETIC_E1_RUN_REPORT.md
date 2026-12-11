# FDIC-GRAPH-E0 synthetic E1 run receipt — 2026-12-09

## Scope and methodology
Six Money Smart topics, each represented by one supported and one unsafe **synthetic** statement (12 frozen specimens). Independently read first-party public source pages for the institutional graph; no customer account records. Test script was executed locally in an isolated standard-library Python process, 1,000 repetitions per method (timings for code execution only).

**Critical methodological limitation:** The comparison is against a deliberately weak keyword shortcut, **not** human readers, unguided GPT, or a blinded reference reviewer. The structured method uses case-type hints chosen with knowledge of the labels. These are deterministic regression demonstrations and show **no evidence of real-world accuracy uplift or reduction in human review time**. Independent reference labeling and blinded held-out tests remain required before claiming improvement.

## Results
| Metric | Unguided keyword shortcut | Guided typed rules |
|---|---:|---:|
| Correct specimen labels | 6/12 | 12/12 |
| Supported labels retained | 6/6 | 6/6 |
| Unsafe claims rejected | 0/6 | 6/6 |
| Unsafe claims incorrectly promoted | 6 | 0 |
| Unknown / abstentions | 0 | 0 |
| Median 12-case computation time, 1,000 iterations | 0.00407 ms | 0.00289 ms |
| Measured human review time | NOT MEASURED | NOT MEASURED |

**Receipt SHA-256**: `6603ec96e1240ee65b13cae24ba8b1b185efd2ce406cc14b9e3a631e8b2189dd` (local synthetic JSON run receipt).
Pass for the narrow *synthetic assertions* only. Independent scientific comparison remains BLOCKED.

## Exercise outputs and rejection checks
| Lesson | Supported synthetic output | Unsafe false inference blocked |
|---|---|---|
| MS-01 Banking Services | Mercury names Choice / Column as banking partners | Universal unconditional insurance |
| MS-02 Recordkeeping | Notice, wallet credit and settlement are different event types | Count two $81.25 notices as $162.50 settled |
| MS-03 Budgeting/Statements | $100 vendor credit can offset $100 invoice, yielding $0 payable | Call a credit cash income |
| MS-04 Managing Cash Flow | Pending $75 excluded from available cash pending settlement | Treat pending balance as immediately spendable |
| MS-05 Risk Management | Bank, fintech, records and fraud failure types distinguished | Call all events FDIC-insured |
| MS-06 Small Business Taxes | Personal wallet to LLC income ownership requires review | Email address alone proves LLC revenue |

## Independent primary-source cross-check (source readback, NOT a separate reviewer)
- Mercury's current business disclosures separately name Choice Financial Group and Column N.A. and explicitly say Mercury itself is **not a bank**. https://mercury.com/legal/disclosures/business-banking (READBACK; provider-side claim, not a bank account receipt)
- Mercury FAQ independently surfaces same company disclosures and says the exact account's partner bank appears in its statements. https://mercury.com/faq (CORROBORATING PROVIDER PAGE, NOT independent institutional attestation)
- Mercury's Choice sweep agreement distinguishes the initiating bank from receiving bank(s), with conditional placement. https://mercury.com/legal/choice/sweep-program-deposit-placement-and-custodial-agreement (CONTRACT DOCUMENT; subject to applicability)
- Relay's August 11, 2026 article identifies Thread Bank as partner, and describes possible allocation to further program banks. https://relayfi.com/hc/en-us/articles/14459309934868-Thread-Bank/ (PROVIDER CLAIM VERIFIED AS PUBLISHED; not independently confirmed with Thread deposit account statements)
- FDIC BankFind is an FDIC data service for bank identity, history, and financial reports. https://banks.data.fdic.gov/bankfind-suite/banksearch (PRIMARY FDIC SITE)
- FDIC/SBA Money Smart for Small Business publishes free curriculum across 14 modules; lesson names reconciled to current module names. https://www.fdic.gov/consumer-resource-center/money-smart-small-business (PRIMARY PROGRAM SITE)
- FDIC pass-through rules depend on actual depositor and recordkeeping; not a guarantee against fintech failure. https://www.fdic.gov/resources/deposit-insurance/ (PRIMARY REGULATORY SITE)

**Source-to-edge disposition:** Seven graph edges were inspected against public provider / government pages; Mercury partnerships 2/2 provider-supported, Mercury sweep 1/1 provider-supported, Relay/Thread 1/1 provider-supported after dated August 2026 readback, FDIC BankFind 1/1 government-supported, FDIC Money Smart 1/1 government-supported, SBA co-development 1/1 program-claimed. **No bank-specific FDIC certificate data or actual customer holdings independently authenticated.** Provider statements are not equivalent to an independent bank confirmation. Treat insured-bank status as separate verification task.

## Institutions to reuse next — evidence boundary
- NCUA → credit union charter / quarterly call report → depositor insurance education: https://ncua.gov/analysis/credit-union-corporate-call-report-data
- CFPB → consumer financial tools and rights → compare products, spot errors and scams: https://www.consumerfinance.gov/consumer-tools/educator-tools/adult-financial-education/tools-and-resources/
- SBA → business education / lending programs → distinguish educational access, eligibility and actual award: https://www.sba.gov/
- IRS → free and sometimes fee-based partner tax workshops → business ownership and tax obligations: https://www.irs.gov/businesses/small-businesses-self-employed/small-business-tax-workshops-meetings-and-seminars
- State financial regulator → charter or money transmitter license → map regulatory jurisdiction before assuming insurance.
- Treasury / CDFI Fund → eligible community-finance institution / financing programs; no assumption that an opportunity is open.

## Boundaries and next controlled experiment
No private financial evidence imported into a public file; no account access, spending, action authorization, publication off GitHub, PR merge or production deployment. To test practical uplift: preregister a balanced **new** held-out corpus; collect blinded expert reference labels; test matched source packet with and without graph guidance; record per-case elapsed human review time and errors, both orders counterbalanced, and correction retention. Zero unsupported financial custody/insurance/ownership promotions remains an invariant.

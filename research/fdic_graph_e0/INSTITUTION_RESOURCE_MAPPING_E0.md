# Institution Resource Mapping — E0 synthetic baseline
Date: 2026-12-09 | Status: Z1 RESEARCH; authority NONE | Precedence: #1553 #1549 #731 and PR #1561

## Institutions and primary source evidence
| Institution | Narrow source-backed edge | Primary source | Exclusions |
|---|---|---|---|
| NCUA | administers federal share insurance; publishes CU financial information | https://ncua.gov/consumers/share-insurance-coverage | Private-insured CUs, market losses and crypto are not automatically covered |
| SBA | lists SBDC and SCORE as small-business assistance partners | https://www.sba.gov/counseling/local-assistance/ | Doesn't guarantee grants or free access to all services |
| IRS | provides small-business education and tax workshops | https://www.irs.gov/businesses/small-businesses-self-employed/small-business-online-learning | Education isn't proof of compliance or deductibility |
| CFPB | routes qualifying consumer complaints and publishes a restricted complaint dataset | https://www.consumerfinance.gov/complaint/process/ | Response isn't a refund; database isn't a complete census |
| FINRA | provides free BrokerCheck background/registration search | https://brokercheck.finra.org/ | Allegations may be unproven; registration isn't a performance guarantee |
| SIPC | provides limited protection when a qualifying member brokerage fails | https://www.sipc.org/for-investors/introduction | No market loss guarantee, no general crypto/futures protection |
| State registration offices | state business registration processes vary; SBA lists responsible agencies | https://www.sba.gov/counseling/launch-your-business/state-registration-lookup/ | Registration doesn't establish tax compliance or benefit eligibility |
| DOL | supports no-cost apprenticeship discovery tools | https://www.dol.gov/index.php/agencies/odep/program-areas/apprenticeship | Discovery doesn't establish admission, wages or individual eligibility |

Primary sources were checked through public web retrieval on Dec 9, 2026. Source hash snapshots, independent adjudication and local state-by-state registration records are NOT yet supplied.

## Reproducible fixture test result
Implemented Python 3 stdlib E0 across **8 institutions**, each with 2 supported + 2 unsafe synthetic assertions = **32 total**. 1,500 timing repetitions.

- Weak baseline: generic institution-name acceptance, 16/32 correct, 16/16 unsafe statements incorrectly promoted.
- Guided case-specific allowlist: 32/32 correct on author-curated known claims, 0/16 unsafe promotions.
- Eight unseen false statements also rejected, **but unknown true paraphrases would likewise reject**: no generalization evidence.
- Median full-batch algorithm times: unguided **0.00197 ms**, guided **0.00341 ms**. Guided was slower at code runtime; neither measures human review time.
- Independent blinded judgment: **NOT RUN**.
- Human comprehension/accuracy and recovered human time: **NOT MEASURED**.
- Actual eligibility, financial benefits and cost recovery: **UNKNOWN**.

## Reproduction and checksums
Reproducible source: `run_e0.py` in the downloadable E0 packet (not embedded in this repository write).
Stored data SHA256:
- `cases.csv`: `3509924de888e814e35aa72065b6f91efcf082847de27c46dd560343b497e893`
- `evidence_graph.json`: `9bb037d6e88bff7f6f1df12cf4796db043bea26b1ab0356a43ccbe5a599a17ef`
- `metrics.json`: `18289406198200a70c3ab3559b5197e56dbd7f4b5a6fc2b8626b7bd966ecde56`

## Outcome
The E0 *schema and control pattern* ports across all eight institution categories with no semantic need for a new architecture. This is not evidence of system effectiveness on unseen material.

Next gate: frozen independently labeled held-out samples, equal review budgets, evidence-to-edge quotations and timestamped hashes, human timing, and actual resource conversion. No auto-authorization, account actions, tax assertions, benefits claims, promotion or merge.

## Privacy and precedence
PUBLIC-SAFE synthetic work only; absolutely no user financial records, personal account data, spending, or outreach. FDIC E0 remains parent; keep existing draft PR #1561 open.

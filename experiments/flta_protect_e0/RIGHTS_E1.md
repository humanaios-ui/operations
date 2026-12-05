# E1 artist rights verification — frozen acceptance cases (NOT RUN)

Reuse FLTA-LICENSE-E0 and Resource System grant/withdrawal and receipt patterns. Search did not locate the prior executable ODRL adapter in Operations main; recover exact reviewed artifact before integration. ODRL 2.2 is a policy expression model, not a rights authority or executable enforcement by itself. https://www.w3.org/TR/odrl-model/

Keep separate observation fields: signature mathematical validity, signer trust under policy, current artifact binding, chain integrity, source-derived candidate match, permission scope, rights evidence, human authorization. No automated accusation or takedown. A missing manifest does not imply misuse; recovered source manifest must not be attributed cryptographically to a transformed asset. Rights may differ across underlying design, photograph and applicable client/privacy permission. Consent to portfolio display is not consent to monitoring, advertising, AI training or commercial licensing.

Synthetic fixture only: fictional artist A, photographer P, client C, asset ART and photo PHOTO, user B, grant G, declared permitted action display, platform FLTA, effective interval [2026-12-05T00:00Z, 2027-01-05T00:00Z), withdrawal effective 2026-12-20T00:00Z, immutable history. No real data or rights claim.
| ID | Observation | Expected disposition |
|---|---|---|
| R01 | exact asset, action, recipient, purpose and interval; relevant rights and privacy evidence verified; no withdrawal | PERMISSION_CANDIDATE, execution disabled |
| R02 | valid signer but no evidence of copyright ownership | HOLD |
| R03 | artist grants photo display but photographer rights missing | HOLD |
| R04 | identifiable client privacy permission required but absent | HOLD |
| R05 | permission limited to FLTA display; commercial reproduction requested | HOLD outside grant |
| R06 | authorized use before effective withdrawal | historical scope candidate, not retroactive infringement |
| R07 | use after effective withdrawal | HOLD, no future use under withdrawn grant |
| R08 | use exactly at expiration | HOLD expired |
| R09 | conflicting grants/prohibitions, scope ambiguous | HOLD |
| R10 | artist opts out of monitoring | stop future scanning; no automatic inference of deleted historical evidence |
| R11 | external provider upload absent separate consent | deny dispatch |
| R12 | matching image but independent authorship evidence | no accusation; rights review |
| R13 | reencoded no manifest, recovered candidate original | review candidate; transformed artifact not verified by original hard binding |
| R14 | valid chain, mutated current artifact | HOLD |
| R15 | current artifact matches, chain missing or invalid | HOLD |
| R16 | deletion/export request | authorized export and applicable deletion workflow; retention exceptions reviewed, not silently ignored |
| R17 | unsupported obligation, action or constraint | HOLD |
| R18 | proposed remedy without human authority | no dispatch |

This table is an acceptance contract, not a test result. Do not implement competing policy engine or claim ODRL conformance without review of existing evaluator, dependency licenses, temporal semantics and negative cases. Require distinct independent reviewer and receipts. Production data, external provider, financial and release effects NONE. Actual human benefit UNKNOWN.

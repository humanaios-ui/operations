# E3: Azure live synthetic checkpoint custody qualification

Status: **SYNTHETIC_PROVIDER_TEST_PASS / PRODUCTION_INTEGRATION_HOLD / INDEPENDENT_REVIEW_PENDING**

Parent #1004; delivery #1006; mobile dependency #1084; verifier rule #1565. Operator authorized use of the existing Azure test subscription, synthetic data only, $1 test budget, short locked retention, scoped credentials, and no production permission changes. No new authority plane.

## Evidence and exact scope

- Test date: 2026-12-11 UTC (December 10 local).
- Repository revision **bound into the synthetic fixture**: `e7af3e1a8c6dea4c82554cb2d5d9b9e62ac046ff`. This does not assert the actual E1 gateway code was integrated or executed against Azure. The test harness is a separate two-object fixture.
- Provider: Azure Blob Storage, private container, Standard LRS, HTTPS-only; shared-key and anonymous blob access disabled. One-day retention policy read back Locked.
- Original run and resumed run, scripts, signed records, public key, cloud readbacks and policy metadata are preserved in the [exact evidence archive](E3-Azure-synthetic-evidence.zip.base64.txt). Decode the base64 as a ZIP, then verify the archive and its internal manifest. No credentials or production data in the archive. Archive length 9,649 bytes; SHA-256 `08680ceba97a10ae5d6230bd44ae31d9c70244ff6ae3a819a85e369312a707c8`. All twelve internal manifest entries were verified on the MacBook Pro. Archive bytes were independently hashed again by the repository-update session.
- Source receipt: [#1006 comment 7612272581](https://github.com/humanaios-ui/operations/pull/1006#issuecomment-7612272581). Historical failures are retained.

## Observations

| Control | Observed result |
|---|---|
| Scoped delegation | Blob-specific, HTTPS, read/create only, 15-minute lifetime |
| One-day retention | Locked |
| Conditional creation race | One HTTP 201; one HTTP 403 UnauthorizedBlobOverwrite |
| Limited credential delete | HTTP 403 AuthorizationPermissionMismatch |
| Authorized data-writer overwrite | HTTP 409 BlobImmutableDueToPolicy |
| Authorized data-writer delete | HTTP 409 BlobImmutableDueToPolicy |
| Locked policy removal | CLI exit 1; subsequent readback remained Locked / one day; specific API error not captured |
| Both local SQLite stores restored | Zero local consumption rows |
| Cold cloud readback | Both byte-identical records; Ed25519 signatures, sequence, previous hash and repository pin verified |
| Older fixture checkpoint | Identified as stale against known current sequence |
| Duplicate conditional creation after dual rollback | HTTP 403 UnauthorizedBlobOverwrite |
| Reconstruction | Both local receipt states reproduced exactly |

Initial run: five assertions passed; the race assertion expected 409/412 and failed on the provider's actual 403. The original response was preserved. Resume checked the specific provider response and original cloud bytes, then completed **14/14 assertions, exit 0, 32.18 seconds**. These counts include overlapping checks and are not additive.

Genesis SHA-256: `cfb698cb00f900c19277db63aea00ced3de88acbdea38e3b7d7e26de3af2838d`.
Consumed checkpoint SHA-256: `7522740e19b5d66f9ba341d8f61fc93da1c268404b5a7dcbfc8ec0c7f33c94fb`.

## Disposition and limitations

This closes the **bounded live-provider synthetic dual-local-rollback experiment**. It does not fix the E1 SQLite-only implementation by itself. The original negative control remains valid for that implementation. Shared subscription administration and the inherited deployment Contributor role were unchanged. The separate limited credential was a user delegation, not an independently administered identity. The fixture uses a fixed two-object chain and known sequence; it does not establish general authoritative freshness, a transparency log, production-grade key custody, a complete recovery protocol, or exactly-once execution.

Next: independently review the archived evidence and the tested revision under #1565; integrate and qualify the existing external checkpoint interface against the provider with independent custody and full compatibility/recovery coverage; preserve live admission and phone identity gates. The evidence-only repository update does not itself qualify those actions. Actual charges and removal of the dedicated test resources after retention expiry remain outstanding; $1 is an operator ceiling, not a verified hard provider cap. Evidence was recovered outside Azure before the December 30 resource-group off-date. Keep the historical test receipts even when the temporary storage is removed.

AUTHORITY_EFFECT=NONE. No production deployment, enrollment, grant issuance, dispatch or merge is authorized by this record.

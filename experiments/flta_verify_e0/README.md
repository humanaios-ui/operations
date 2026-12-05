# FLTA-VERIFY-E0 — Source review

**Proposed working label.** Retained under existing research (#1519, #1002, #928).  
**No new system, service, or authority.**  
authority_effect: NONE  
execution: DISABLED

## Source review finding (prior fixture)
The initial fixture evaluated pre-assigned booleans and always exited 0. It demonstrated a decision rule, not an evidence verifier.

## Strengthened scope
This revision:
- Inspects message text for delivery phrases (does not trust a pre-set flag).
- Authenticates receipts (rejects forged, stale, mismatched recipient/digest).
- Detects contradictory evidence.
- Exits nonzero when any unsupported claim is present.

## Mapping
| FLTA notification | Artist verification |
|-------------------|---------------------|
| Message sent | Identity claimed |
| Provider accepted | Identity published online |
| Recipient confirmed | Human testimony collected |
| Receipt authenticated | Claim independently corroborated |

A representation of an event is not proof that the event occurred.

## Run
```sh
python3 experiments/flta_verify_e0/verify_notice.py
```
Expected: nonzero exit while failure cases remain. Independent runtime replay pending. No live changes.

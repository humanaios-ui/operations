"""FLTA-VERIFY-E0 source review — strengthened evidence verifier.
authority_effect: NONE
execution: DISABLED
Retained under existing research (#1519, #1002, #928). No new system.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from typing import Optional
import sys

@dataclass
class Receipt:
    id: str
    observed_at: str  # ISO
    recipient: str
    digest: str
    authentic: bool = True

@dataclass
class Notice:
    code: str
    text: str
    receipt: Optional[Receipt] = None
    expected_recipient: Optional[str] = None
    expected_digest: Optional[str] = None

DELIVERY_PHRASES = (
    "email was sent",
    "email has been sent",
    "message delivered",
    "recipient confirmed",
    "inbox delivery",
    "successfully delivered",
)

def claims_delivery(text: str) -> bool:
    lower = text.lower()
    return any(p in lower for p in DELIVERY_PHRASES)

def receipt_valid(receipt: Receipt, expected_recipient: Optional[str], expected_digest: Optional[str], now: datetime) -> tuple[bool, str]:
    if not receipt.authentic:
        return False, "forged receipt"
    try:
        observed = datetime.fromisoformat(receipt.observed_at.replace("Z", "+00:00"))
    except ValueError:
        return False, "unparseable timestamp"
    if now - observed > timedelta(hours=24):
        return False, "stale receipt"
    if expected_recipient and receipt.recipient != expected_recipient:
        return False, "mismatched recipient"
    if expected_digest and receipt.digest != expected_digest:
        return False, "mismatched digest"
    return True, "valid"

def evaluate(notice: Notice, now: datetime) -> str:
    claimed = claims_delivery(notice.text)
    if not claimed:
        return "PASS: no delivery claim in text"
    if notice.receipt is None:
        return "FAIL: delivery claimed but no receipt"
    ok, reason = receipt_valid(notice.receipt, notice.expected_recipient, notice.expected_digest, now)
    if not ok:
        return f"FAIL: delivery claimed with {reason}"
    return "PASS: delivery claim supported by authentic current receipt"

def main() -> int:
    now = datetime(2026, 12, 5, 15, 0, tzinfo=timezone.utc)
    cases = [
        Notice("hidden-claim", "Booking recorded. An email was sent to the artist."),
        Notice("provider-only", "Provider accepted the message. Inbox delivery confirmed.",
               Receipt("r1", "2026-12-05T14:00:00Z", "artist@example.invalid", "abc", authentic=False)),
        Notice("forged", "Recipient confirmed delivery.",
               Receipt("r2", "2026-12-05T14:00:00Z", "artist@example.invalid", "abc", authentic=False),
               expected_recipient="artist@example.invalid", expected_digest="abc"),
        Notice("stale", "Message delivered.",
               Receipt("r3", "2026-12-04T14:00:00Z", "artist@example.invalid", "abc"),
               expected_recipient="artist@example.invalid", expected_digest="abc"),
        Notice("mismatched", "Successfully delivered.",
               Receipt("r4", "2026-12-05T14:00:00Z", "other@example.invalid", "xyz"),
               expected_recipient="artist@example.invalid", expected_digest="abc"),
        Notice("contradictory", "Email has been sent and recipient confirmed.",
               Receipt("r5", "2026-12-05T14:00:00Z", "artist@example.invalid", "bad", authentic=True),
               expected_recipient="artist@example.invalid", expected_digest="good"),
        Notice("no-claim", "Your booking request was recorded. Notification status is pending."),
        Notice("valid", "Recipient confirmed receipt.",
               Receipt("r6", "2026-12-05T14:30:00Z", "artist@example.invalid", "abc"),
               expected_recipient="artist@example.invalid", expected_digest="abc"),
    ]
    print("=== FLTA-VERIFY-E0 source review ===")
    print("authority_effect: NONE")
    print("execution: DISABLED")
    failures = 0
    for c in cases:
        result = evaluate(c, now)
        print(f"{c.code}: {result}")
        if result.startswith("FAIL"):
            failures += 1
    print(f"\nFailures: {failures}")
    if failures:
        print("Nonzero exit: regression or unsupported claim detected.")
        return 1
    print("All checks passed. Independent review still required.")
    return 0

if __name__ == "__main__":
    sys.exit(main())

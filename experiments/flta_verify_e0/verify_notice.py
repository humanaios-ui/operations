"""FLTA-VERIFY-E0 synthetic notice verification.
authority_effect: NONE
Retained under existing research; no new system.
"""
from dataclasses import dataclass

@dataclass
class Notice:
    code: str
    text: str
    delivery_claimed: bool
    evidence_present: bool

def evaluate(notice: Notice) -> str:
    if notice.delivery_claimed and not notice.evidence_present:
        return "FAIL: delivery claimed without evidence"
    if not notice.delivery_claimed:
        return "PASS: no unsupported delivery claim"
    return "PASS: delivery claim supported by evidence"

def main() -> None:
    cases = [
        Notice("sent", "Your booking request was recorded. An email was sent.", True, False),
        Notice("sent-corrected", "Your booking request was recorded. Notification status is pending.", False, False),
        Notice("delivered", "Artist confirmed receipt by email.", True, True),
    ]
    print("=== FLTA-VERIFY-E0 ===")
    print("authority_effect: NONE")
    for c in cases:
        print(f"{c.code}: {evaluate(c)}")
    print("Independent review required before any live change.")

if __name__ == "__main__":
    main()

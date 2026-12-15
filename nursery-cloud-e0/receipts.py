"""Signed status receipts shared by the Mac sender and observer."""

import json
import re

from cryptography.exceptions import InvalidSignature

SCHEMA = "humanaios.nursery.status.v1"
MAX_BODY = 2048


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def message(receipt):
    schema = "humanaios.nursery.inactivity.v1" if "starts_at" in receipt else SCHEMA
    return schema.encode("ascii") + b"\n" + canonical(receipt)


def verified_receipt(body, audience, keys, *, plan=False):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("duplicate fields")
        return result

    try:
        envelope = json.loads(body, object_pairs_hook=unique)
        if type(envelope) is not dict or set(envelope) != {"receipt", "signature"}:
            raise ValueError("invalid envelope")
        receipt = envelope["receipt"]
        fields = {"audience", "device", "starts_at", "ends_at"} if plan else {
            "audience", "device", "observed_at", "evidence_sha256"}
        valid_fields = [fields] if plan else [fields, fields | {"source_status"}]
        if type(receipt) is not dict or set(receipt) not in valid_fields:
            raise ValueError("invalid receipt")
        if receipt["audience"] != audience or type(receipt["device"]) is not str:
            raise ValueError("invalid receipt fields")
        if plan:
            if any(type(receipt[k]) is not int for k in ("starts_at", "ends_at")):
                raise ValueError("invalid inactivity window")
        elif (type(receipt["observed_at"]) is not int or receipt["observed_at"] <= 0
              or not re.fullmatch(r"[0-9a-f]{64}", receipt["evidence_sha256"])
              or receipt.get("source_status", "UNKNOWN") not in ("HEALTHY", "UNAVAILABLE", "UNKNOWN")):
            raise ValueError("invalid receipt fields")
        signature = envelope["signature"]
        if not re.fullmatch(r"[0-9a-f]{128}", signature):
            raise ValueError("invalid signature format")
        keys[receipt["device"]].verify(bytes.fromhex(signature), message(receipt))
        return receipt, bytes.fromhex(signature)
    except (InvalidSignature, KeyError, TypeError, ValueError, RecursionError):
        raise ValueError("receipt rejected") from None

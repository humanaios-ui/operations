"""Publish a signed status receipt for one completed Nursery evidence file."""

import argparse
import hashlib
import os
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from cryptography.hazmat.primitives.serialization import load_pem_private_key
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from receipts import canonical, message


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


def make_receipt(audience, device, observed_at, evidence, key):
    with evidence.open("rb") as stream:
        evidence_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    receipt = {"audience": audience, "device": device, "observed_at": observed_at,
               "evidence_sha256": evidence_hash}
    return canonical({"receipt": receipt, "signature": key.sign(message(receipt)).hex()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True, help="Observer HTTPS URL")
    parser.add_argument("--audience", required=True)
    parser.add_argument("--device", required=True)
    parser.add_argument("--observed-at", type=int, required=True, help="UTC Unix time from the completed receipt")
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--key", type=Path, required=True, help="Local Ed25519 signing key in PEM format")
    args = parser.parse_args()
    url = urlsplit(args.url)
    if (url.scheme != "https" or not url.hostname or url.username or url.password or url.query
            or url.fragment or url.path not in ("", "/")):
        parser.error("provide the observer's HTTPS origin")
    key = load_pem_private_key(args.key.read_bytes(), password=None)
    if not isinstance(key, Ed25519PrivateKey):
        parser.error("an Ed25519 key is required")
    body = make_receipt(args.audience, args.device, args.observed_at, args.evidence, key)
    request = Request(args.url.rstrip("/") + "/v1/receipts", data=body, headers={
        "Authorization": "Bearer " + os.environ["NURSERY_INGEST_TOKEN"],
        "Content-Type": "application/json",
    })
    with build_opener(NoRedirect).open(request, timeout=10) as response:
        print(response.read(512).decode("ascii"))


if __name__ == "__main__":
    main()

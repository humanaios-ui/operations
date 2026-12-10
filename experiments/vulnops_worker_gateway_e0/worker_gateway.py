"""Offline action-trust adapter candidate for #1004/#1006; no HTTP or execution.

Keys, task scope and database path must come from trusted host configuration,
never a request. A single local SQLite store is not rollback-proof. Until an
external custody anchor and reviewed ingress exist, this is workbench-only.
"""
import hashlib
import json
import re
import sqlite3
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


class WorkerRefusal(ValueError):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def digest(value):
    return hashlib.sha256(value).hexdigest()


def check(condition, reason):
    if not condition:
        raise WorkerRefusal(reason)


def verify(key, kind, payload, signature):
    check(type(signature) is bytes and len(signature) == 64, "SIGNATURE_FORMAT")
    try:
        Ed25519PublicKey.from_public_bytes(key).verify(
            signature, canonical(["humanaios.worker.e0", kind, payload]))
    except (InvalidSignature, ValueError) as exc:
        raise WorkerRefusal("SIGNATURE_INVALID") from exc


class EvidenceGateway:
    """One task, evidence only; all constructor arguments are host-side pins."""

    def __init__(self, db, scope, issuer_key, worker_key, verifier_key):
        keys = (issuer_key, worker_key, verifier_key)
        check(all(type(k) is bytes and len(k) == 32 for k in keys), "KEY_FORMAT")
        check(len(set(keys)) == 3, "ROLE_KEY_COLLISION")
        check(set(scope) == {"worker", "repo", "head", "task", "input_sha256"}, "SCOPE_FIELDS")
        check(all(type(v) is str and 0 < len(v) <= 256 for v in scope.values()), "SCOPE_VALUE")
        check(re.fullmatch(r"[0-9a-f]{40}", scope["head"]) is not None, "HEAD_FORMAT")
        check(re.fullmatch(r"[0-9a-f]{64}", scope["input_sha256"]) is not None, "INPUT_FORMAT")
        self.db = Path(db).resolve()
        self.scope = dict(scope)
        self.keys = keys

    def _connect(self):
        # Never create a fresh store as a fallback for a missing ledger.
        return sqlite3.connect(self.db.as_uri() + "?mode=rw", uri=True, timeout=5)

    @staticmethod
    def initialize(db):
        # Explicit one-time host operation, not reachable from submission.
        path = Path(db)
        with path.open("xb"):
            pass
        with sqlite3.connect(path) as con:
            con.execute("CREATE TABLE receipts (grant_id TEXT PRIMARY KEY, nonce TEXT UNIQUE NOT NULL, request_sha TEXT UNIQUE NOT NULL, result_sha TEXT NOT NULL, accepted_at INTEGER NOT NULL, observation_sha TEXT UNIQUE)")

    def accept(self, grant, grant_sig, request, request_sig, body, now):
        check(type(now) is int, "CLOCK_FORMAT")
        check(type(body) is bytes and len(body) <= 16384, "BODY_SIZE")
        check(type(grant) is dict and set(grant) == {"id", "scope", "issued", "expires"}, "GRANT_FIELDS")
        check(type(request) is dict and set(request) == {"grant_id", "nonce", "scope", "method", "path", "result_sha256"}, "REQUEST_FIELDS")
        check(type(grant["id"]) is str and re.fullmatch(r"[0-9a-f]{32}", grant["id"]) is not None, "GRANT_ID")
        check(type(request["nonce"]) is str and re.fullmatch(r"[0-9a-f]{64}", request["nonce"]) is not None, "NONCE_FORMAT")
        check(type(grant["issued"]) is int and type(grant["expires"]) is int, "GRANT_TIME_FORMAT")
        check(grant["issued"] <= now < grant["expires"] <= grant["issued"] + 900, "GRANT_TIME")
        check(grant["scope"] == self.scope == request["scope"], "SCOPE_MISMATCH")
        check(request["grant_id"] == grant["id"], "GRANT_MISMATCH")
        check(request["method"] == "POST" and request["path"] == "/worker/evidence", "ROUTE_MISMATCH")
        check(request["result_sha256"] == digest(body), "BODY_MISMATCH")
        verify(self.keys[0], "grant", grant, grant_sig)
        verify(self.keys[1], "request", request, request_sig)
        request_sha = digest(canonical(request))
        con = self._connect()
        try:
            with con:
                con.execute("INSERT INTO receipts (grant_id, nonce, request_sha, result_sha, accepted_at) VALUES (?, ?, ?, ?, ?)",
                            (grant["id"], request["nonce"], request_sha, digest(body), now))
        except sqlite3.IntegrityError as exc:
            raise WorkerRefusal("ALREADY_CONSUMED") from exc
        finally:
            con.close()
        return {"status": "EVIDENCE_ACCEPTED", "grant_id": grant["id"],
                "request_sha256": request_sha, "result_sha256": digest(body),
                "authority_effect": "NONE", "execution_verified": False}

    def observe(self, observation, signature, now):
        check(type(now) is int and type(observation) is dict, "OBSERVATION_FORMAT")
        check(set(observation) == {"grant_id", "request_sha256", "result_sha256", "observed_at"}, "OBSERVATION_FIELDS")
        check(type(observation["observed_at"]) is int and 0 <= now - observation["observed_at"] <= 900, "OBSERVATION_TIME")
        verify(self.keys[2], "observation", observation, signature)
        con = self._connect()
        try:
            with con:
                updated = con.execute("UPDATE receipts SET observation_sha=? WHERE grant_id=? AND request_sha=? AND result_sha=? AND accepted_at<=? AND observation_sha IS NULL",
                                      (digest(canonical(observation)), observation["grant_id"], observation["request_sha256"], observation["result_sha256"], observation["observed_at"]))
                check(updated.rowcount == 1, "OBSERVATION_UNBOUND_OR_USED")
        except sqlite3.IntegrityError as exc:
            raise WorkerRefusal("OBSERVATION_REPLAY") from exc
        finally:
            con.close()
        return {"status": "OBSERVATION_BOUND", "authority_effect": "NONE",
                "execution_verified": False}

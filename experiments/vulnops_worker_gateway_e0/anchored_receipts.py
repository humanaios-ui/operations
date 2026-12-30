"""#1004/#1006: reference external receipt authority; offline only.

The authority database and signing key must be in separate trusted custody.
Worker cache is disposable and does not provide authorization. No network listener,
issuer, enrollment, execution, production authority or provider dependency.
"""
from __future__ import annotations

import hashlib
import json
import re
import secrets
import sqlite3
import time
from pathlib import Path
from contextlib import closing

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


class Refused(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Refused(reason)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def digest(value):
    return hashlib.sha256(value).hexdigest()


def hex_of(value, n):
    return type(value) is str and re.fullmatch(rf"[0-9a-f]{{{n}}}", value) is not None


def message(kind, payload):
    return canonical(["humanaios.worker.anchor.e1", kind, payload])


def verify(key, kind, payload, signature):
    require(type(signature) is bytes and len(signature) == 64, "SIGNATURE_FORMAT")
    try:
        Ed25519PublicKey.from_public_bytes(key).verify(signature, message(kind, payload))
    except (InvalidSignature, ValueError) as exc:
        raise Refused("SIGNATURE_INVALID") from exc


def validate_scope(scope):
    require(type(scope) is dict and set(scope) == {"worker", "repo", "head", "task", "input_sha256"}, "SCOPE_FIELDS")
    require(all(type(v) is str and 0 < len(v) <= 256 for v in scope.values()), "SCOPE_VALUE")
    require(hex_of(scope["head"], 40) and hex_of(scope["input_sha256"], 64), "SCOPE_PIN")


def open_store(path):
    # A missing store is a failure; an empty ledger is not a fallback.
    con = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=rw", uri=True, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA synchronous=FULL")
    return con


class ReceiptAuthority:
    """Server-side engine. Constructor, clock and key inputs are trusted host state."""

    def __init__(self, db, ledger_id, scope, issuer_key, worker_key, verifier_key,
                 authority_key, sign, clock=time.time):
        validate_scope(scope)
        keys = (issuer_key, worker_key, verifier_key, authority_key)
        require(all(type(k) is bytes and len(k) == 32 for k in keys), "KEY_FORMAT")
        require(len(set(keys)) == 4, "ROLE_KEY_COLLISION")
        require(hex_of(ledger_id, 64), "LEDGER_ID")
        self.db, self.ledger_id, self.scope = Path(db), ledger_id, dict(scope)
        self.keys, self.sign, self.clock = keys, sign, clock
        self.config = digest(canonical([ledger_id, scope, [k.hex() for k in keys]]))
        probe = self.sign(message("key-probe", self.config))
        verify(authority_key, "key-probe", self.config, probe)

    def initialize(self):
        # Explicit operator-only bootstrap; submission and recovery do not call it.
        with self.db.open("xb"):
            pass
        con = open_store(self.db)
        try:
            with con:
                con.execute("CREATE TABLE metadata (config TEXT NOT NULL)")
                con.execute("INSERT INTO metadata VALUES (?)", (self.config,))
                con.execute("CREATE TABLE receipts (seq INTEGER PRIMARY KEY, task_key TEXT UNIQUE NOT NULL, grant_id TEXT UNIQUE NOT NULL, nonce TEXT UNIQUE NOT NULL, grant_sha TEXT NOT NULL, request_sha TEXT UNIQUE NOT NULL, result_sha TEXT NOT NULL, accepted_at INTEGER NOT NULL, prev_hash TEXT NOT NULL, receipt_hash TEXT UNIQUE NOT NULL, observation_sha TEXT UNIQUE)")
        finally:
            con.close()

    def _validate(self, grant, request, body, query, grant_sig, request_sig, query_sig):
        require(type(body) is bytes and len(body) <= 16384, "BODY_SIZE")
        require(type(grant) is dict and set(grant) == {"id", "scope", "issued", "expires"}, "GRANT_FIELDS")
        require(type(request) is dict and set(request) == {"grant_id", "nonce", "scope", "method", "path", "result_sha256"}, "REQUEST_FIELDS")
        require(hex_of(grant["id"], 32) and hex_of(request["nonce"], 64), "ID_FORMAT")
        require(type(grant["issued"]) is int and type(grant["expires"]) is int and 0 < grant["expires"] - grant["issued"] <= 900, "GRANT_WINDOW")
        require(grant["scope"] == self.scope == request["scope"], "SCOPE_MISMATCH")
        require(request["grant_id"] == grant["id"], "GRANT_MISMATCH")
        require(request["method"] == "POST" and request["path"] == "/worker/evidence", "ROUTE_MISMATCH")
        require(request["result_sha256"] == digest(body), "BODY_MISMATCH")
        require(type(query) is dict and set(query) == {"op", "challenge", "ledger_id", "grant_sha", "request_sha"}, "QUERY_FIELDS")
        require(query["op"] in ("consume", "recover") and hex_of(query["challenge"], 64), "QUERY_FORMAT")
        require(query["ledger_id"] == self.ledger_id and query["grant_sha"] == digest(canonical(grant)) and query["request_sha"] == digest(canonical(request)), "QUERY_BINDING")
        verify(self.keys[0], "grant", grant, grant_sig)
        verify(self.keys[1], "request", request, request_sig)
        verify(self.keys[1], "query", query, query_sig)

    def exchange(self, grant, request, body, query, grant_sig, request_sig, query_sig):
        self._validate(grant, request, body, query, grant_sig, request_sig, query_sig)
        # Task identity remains unique even if a fresh grant or nonce is presented.
        task_key = digest(canonical([self.scope["repo"], self.scope["task"]]))
        con = open_store(self.db)
        try:
            with con:
                con.execute("BEGIN IMMEDIATE")
                require([r[0] for r in con.execute("SELECT config FROM metadata")] == [self.config], "LEDGER_CONFIG_MISMATCH")
                row = con.execute("SELECT * FROM receipts WHERE task_key=? OR grant_id=? OR nonce=?", (task_key, grant["id"], request["nonce"])).fetchone()
                if row is not None:
                    require(row["task_key"] == task_key and row["grant_id"] == grant["id"] and row["nonce"] == request["nonce"] and row["grant_sha"] == query["grant_sha"] and row["request_sha"] == query["request_sha"] and row["result_sha"] == digest(body), "ALREADY_CONSUMED_CONFLICT")
                    status, receipt = "ALREADY_CONSUMED", self._receipt(row)
                elif query["op"] == "recover":
                    status, receipt = "NOT_FOUND", None
                else:
                    # Sample authoritative time *after* acquiring the write lock.
                    now = int(self.clock())
                    require(grant["issued"] <= now < grant["expires"], "GRANT_EXPIRED_OR_EARLY")
                    last = con.execute("SELECT seq, receipt_hash FROM receipts ORDER BY seq DESC LIMIT 1").fetchone()
                    seq, prev = (last[0] + 1, last[1]) if last else (1, "0" * 64)
                    receipt = {"seq": seq, "task_key": task_key, "grant_id": grant["id"], "nonce": request["nonce"], "grant_sha": query["grant_sha"], "request_sha": query["request_sha"], "result_sha": digest(body), "accepted_at": now, "prev_hash": prev}
                    receipt["receipt_hash"] = digest(canonical(receipt))
                    con.execute("INSERT INTO receipts (seq,task_key,grant_id,nonce,grant_sha,request_sha,result_sha,accepted_at,prev_hash,receipt_hash) VALUES (:seq,:task_key,:grant_id,:nonce,:grant_sha,:request_sha,:result_sha,:accepted_at,:prev_hash,:receipt_hash)", receipt)
                    status = "EVIDENCE_ACCEPTED"
            # A signed success is released only after the durable transaction commits.
            reply = {"ledger_id": self.ledger_id, "query": query, "status": status,
                     "receipt": receipt, "authority_effect": "NONE", "execution_verified": False}
            return reply, self.sign(message("reply", reply))
        finally:
            con.close()

    @staticmethod
    def _receipt(row):
        receipt = dict(row)
        receipt.pop("observation_sha")
        claimed = receipt.pop("receipt_hash")
        require(digest(canonical(receipt)) == claimed, "RECEIPT_CORRUPT")
        return dict(receipt, receipt_hash=claimed)

    def observe(self, observation, signature):
        require(type(observation) is dict and set(observation) == {"ledger_id", "grant_id", "receipt_hash", "result_sha", "observed_at"}, "OBSERVATION_FIELDS")
        require(observation["ledger_id"] == self.ledger_id and hex_of(observation["grant_id"], 32) and hex_of(observation["receipt_hash"], 64) and hex_of(observation["result_sha"], 64) and type(observation["observed_at"]) is int, "OBSERVATION_FORMAT")
        verify(self.keys[2], "observation", observation, signature)
        con = open_store(self.db)
        try:
            with con:
                con.execute("BEGIN IMMEDIATE")
                require([r[0] for r in con.execute("SELECT config FROM metadata")] == [self.config], "LEDGER_CONFIG_MISMATCH")
                row = con.execute("SELECT * FROM receipts WHERE grant_id=?", (observation["grant_id"],)).fetchone()
                require(row is not None and self._receipt(row)["receipt_hash"] == observation["receipt_hash"] and row["result_sha"] == observation["result_sha"] and row["observation_sha"] is None, "OBSERVATION_UNBOUND_OR_USED")
                now = int(self.clock())
                require(row["accepted_at"] <= observation["observed_at"] <= now <= observation["observed_at"] + 900, "OBSERVATION_TIME")
                con.execute("UPDATE receipts SET observation_sha=? WHERE grant_id=?", (digest(canonical(observation)), observation["grant_id"]))
            return {"status": "OBSERVATION_BOUND", "authority_effect": "NONE", "execution_verified": False}
        finally:
            con.close()


class AnchoredClient:
    """Worker-side adapter. No local grant consumption or offline fallback."""

    def __init__(self, cache, ledger_id, authority_key, worker_sign, transport):
        require(hex_of(ledger_id, 64), "LEDGER_ID")
        self.cache, self.ledger_id = Path(cache), ledger_id
        self.authority_key, self.worker_sign, self.transport = authority_key, worker_sign, transport

    def submit(self, grant, request, body, grant_sig, request_sig, *, recover=False):
        query = {"op": "recover" if recover else "consume", "challenge": secrets.token_hex(32),
                 "ledger_id": self.ledger_id, "grant_sha": digest(canonical(grant)), "request_sha": digest(canonical(request))}
        reply, signature = self.transport(grant, request, body, query, grant_sig, request_sig, self.worker_sign(message("query", query)))
        verify(self.authority_key, "reply", reply, signature)
        require(reply["query"] == query and reply["ledger_id"] == self.ledger_id and reply["authority_effect"] == "NONE" and reply["execution_verified"] is False, "REPLY_BINDING")
        status, receipt = reply["status"], reply["receipt"]
        require(status in ("EVIDENCE_ACCEPTED", "ALREADY_CONSUMED", "NOT_FOUND"), "REPLY_STATUS")
        require(not recover or status != "EVIDENCE_ACCEPTED", "RECOVERY_CANNOT_CONSUME")
        if status == "NOT_FOUND":
            require(recover and receipt is None, "REPLY_RECEIPT")
        else:
            require(type(receipt) is dict and receipt["grant_id"] == grant["id"] and receipt["request_sha"] == query["request_sha"] and receipt["grant_sha"] == query["grant_sha"] and receipt["result_sha"] == digest(body), "REPLY_RECEIPT")
            copy = dict(receipt)
            require(digest(canonical({k: v for k, v in copy.items() if k != "receipt_hash"})) == copy["receipt_hash"], "RECEIPT_CORRUPT")
            # Cache is convenience only. Its failure cannot undo external consumption.
            with closing(sqlite3.connect(self.cache)) as con, con:
                con.execute("CREATE TABLE IF NOT EXISTS receipts (grant_id TEXT PRIMARY KEY, response BLOB NOT NULL, signature BLOB NOT NULL)")
                con.execute("INSERT OR REPLACE INTO receipts VALUES (?,?,?)", (grant["id"], canonical(reply), signature))
        return reply

"""Single-task Azure checkpoint integration for the existing E1 evidence authority.

Only explicit, pinned bootstrap and create-once checkpoints. Synthetic testing
only; independent custody, retention horizon, admission and key lifecycle are
external prerequisites. No dispatch, grant issuance, or execution permission.
"""
import http.client
import json
import re
import time
from urllib.parse import parse_qs, quote

from anchored_receipts import (
    ReceiptAuthority, Refused, canonical, digest, hex_of, message, require, verify,
)

SLOTS = ("genesis", "receipt", "observation")
LIMIT = 32768
SCHEMA = "humanaios.worker.azure.e5"


class AzureBlobREST:
    """Exact blob-scoped read/create delegation; never logs credentials."""

    def __init__(self, account, container, ledger_id, sas_by_slot, max_requests=40):
        require(re.fullmatch(r"[a-z0-9]{3,24}", account), "AZURE_ACCOUNT")
        require(re.fullmatch(r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]", container), "AZURE_CONTAINER")
        require(hex_of(ledger_id, 64), "LEDGER_ID")
        require(set(sas_by_slot) == set(SLOTS), "AZURE_SLOTS")
        require(type(max_requests) is int and 1 <= max_requests <= 80, "REQUEST_LIMIT")
        self.host = account + ".blob.core.windows.net"
        self.namespace = f"{self.host}/{container}/e5/{ledger_id}"
        self.paths = {}
        self.remaining = max_requests
        import threading
        self.lock = threading.Lock()
        for slot, sas in sas_by_slot.items():
            require(type(sas) is str and 0 < len(sas) <= 4096 and "\n" not in sas and "\r" not in sas, "AZURE_DELEGATION")
            query = sas.removeprefix("?")
            try:
                fields = parse_qs(query, strict_parsing=True, keep_blank_values=True)
            except ValueError:
                raise Refused("AZURE_DELEGATION") from None
            require(all(len(v) == 1 for v in fields.values()), "AZURE_DELEGATION")
            require(fields.get("sr") == ["b"] and fields.get("spr") == ["https"]
                    and fields.get("sp") in (["rc"], ["cr"]) and bool(fields.get("sig", [""])[0]),
                    "AZURE_DELEGATION_SCOPE")
            path = f"/{container}/e5/{ledger_id}/{slot}.json"
            self.paths[slot] = quote(path, safe="/") + "?" + query

    def __call__(self, method, slot, body=None):
        require(method in ("GET", "PUT") and slot in SLOTS, "AZURE_REQUEST_SCOPE")
        require((method == "GET" and body is None) or
                (method == "PUT" and type(body) is bytes and len(body) <= LIMIT), "AZURE_REQUEST_BODY")
        with self.lock:
            require(self.remaining > 0, "AZURE_REQUEST_LIMIT")
            self.remaining -= 1
        headers = {"x-ms-version": "2023-11-03"}
        if method == "PUT":
            headers.update({"If-None-Match": "*", "x-ms-blob-type": "BlockBlob",
                            "Content-Type": "application/json"})
        con = http.client.HTTPSConnection(self.host, timeout=10)
        try:
            con.request(method, self.paths[slot], body=body, headers=headers)
            response = con.getresponse()
            code = response.getheader("x-ms-error-code", "")
            data = response.read(LIMIT + 1) if method == "GET" and response.status == 200 else b""
            require(len(data) <= LIMIT, "CHECKPOINT_TOO_LARGE")
            return response.status, code, data
        except (OSError, http.client.HTTPException):
            # No exception chaining: request paths can contain private delegation.
            raise Refused("AZURE_TRANSPORT_UNAVAILABLE") from None
        finally:
            con.close()


class AzureCheckpointStore:
    """The E3 observed conditional-write/readback contract."""

    def __init__(self, namespace, transport):
        require(type(namespace) is str and 0 < len(namespace) <= 512, "NAMESPACE")
        self.namespace, self.transport = namespace, transport

    def read(self, slot):
        require(slot in SLOTS, "CHECKPOINT_SLOT")
        status, code, data = self.transport("GET", slot, None)
        if status == 404 and code == "BlobNotFound":
            return None
        require(status == 200 and type(data) is bytes and 0 < len(data) <= LIMIT, "CHECKPOINT_READ_FAILED")
        return data

    def create(self, slot, data):
        require(slot in SLOTS and type(data) is bytes and 0 < len(data) <= LIMIT, "CHECKPOINT_WRITE_FORMAT")
        status, code, _ = self.transport("PUT", slot, data)
        if status == 201:
            return True
        if (status, code) in ((409, "BlobAlreadyExists"), (412, "ConditionNotMet"),
                              (403, "UnauthorizedBlobOverwrite")):
            return False
        raise Refused("CHECKPOINT_CREATE_FAILED")


def _signed(sign, kind, payload):
    return canonical({"payload": payload, "signature": sign(message(kind, payload)).hex()})


def genesis_payload(ledger_id, scope, keys, namespace, horizon):
    """Offline bootstrap data; its hash must be pinned independently."""
    require(type(horizon) is int and horizon > 0, "CHECKPOINT_HORIZON")
    return {"schema": SCHEMA, "ledger_id": ledger_id, "scope": scope,
            "config": digest(canonical([ledger_id, scope, [key.hex() for key in keys]])),
            "namespace": namespace, "horizon": horizon}


def make_genesis(sign, ledger_id, scope, keys, namespace, horizon):
    return _signed(sign, "azure-genesis", genesis_payload(ledger_id, scope, keys, namespace, horizon))


class AzureReceiptAuthority(ReceiptAuthority):
    """Existing E1 signed exchange, backed by immutable external task records."""

    def __init__(self, db, ledger_id, scope, issuer_key, worker_key, verifier_key,
                 authority_key, sign, *, store, genesis_sha, horizon, clock=time.time):
        super().__init__(db, ledger_id, scope, issuer_key, worker_key, verifier_key,
                         authority_key, sign, clock)
        require(hex_of(genesis_sha, 64), "GENESIS_PIN")
        require(type(horizon) is int and horizon > 0, "CHECKPOINT_HORIZON")
        self.store, self.genesis_sha, self.horizon = store, genesis_sha, horizon

    def initialize(self):
        raise Refused("EXPLICIT_EXTERNAL_BOOTSTRAP_REQUIRED")

    def _time(self):
        now = int(self.clock())
        require(0 <= now < self.horizon, "CHECKPOINT_HORIZON_EXPIRED")
        return now

    def _decode(self, data, kind):
        require(type(data) is bytes and 0 < len(data) <= LIMIT, "CHECKPOINT_MISSING")
        try:
            record = json.loads(data)
            require(type(record) is dict and set(record) == {"payload", "signature"}, "CHECKPOINT_FIELDS")
            require(canonical(record) == data and hex_of(record["signature"], 128), "CHECKPOINT_FORMAT")
            verify(self.keys[3], kind, record["payload"], bytes.fromhex(record["signature"]))
            return record["payload"]
        except (TypeError, KeyError, UnicodeError, json.JSONDecodeError, RecursionError):
            raise Refused("CHECKPOINT_FORMAT") from None

    def _genesis(self):
        self._time()
        data = self.store.read("genesis")
        require(data is not None and digest(data) == self.genesis_sha, "GENESIS_MISSING_OR_CHANGED")
        expected = genesis_payload(self.ledger_id, self.scope, self.keys, self.store.namespace, self.horizon)
        require(self._decode(data, "azure-genesis") == expected, "GENESIS_SCOPE")
        self._time()

    def _binding(self):
        return {"schema": SCHEMA, "ledger_id": self.ledger_id, "genesis_sha": self.genesis_sha,
                "scope": self.scope}

    def _receipt_from(self, data):
        payload = self._decode(data, "azure-receipt")
        require(type(payload) is dict and set(payload) == set(self._binding()) | {"receipt"}
                and all(payload[k] == v for k, v in self._binding().items()), "CHECKPOINT_SCOPE")
        r = payload["receipt"]
        fields = {"seq", "task_key", "grant_id", "nonce", "grant_sha", "request_sha", "result_sha",
                  "accepted_at", "prev_hash", "receipt_hash"}
        require(type(r) is dict and set(r) == fields, "RECEIPT_FIELDS")
        require(type(r["seq"]) is int and r["seq"] == 1 and r["prev_hash"] == self.genesis_sha
                and r["task_key"] == digest(canonical([self.scope["repo"], self.scope["task"]]))
                and hex_of(r["grant_id"], 32) and all(hex_of(r[k], 64) for k in
                    ("nonce", "grant_sha", "request_sha", "result_sha", "receipt_hash"))
                and type(r["accepted_at"]) is int and 0 <= r["accepted_at"] < self.horizon,
                "RECEIPT_BINDING")
        require(digest(canonical({k: v for k, v in r.items() if k != "receipt_hash"})) ==
                r["receipt_hash"], "RECEIPT_CORRUPT")
        return r

    def _match(self, receipt, grant, request, query, body):
        require(receipt["grant_id"] == grant["id"] and receipt["nonce"] == request["nonce"]
                and receipt["grant_sha"] == query["grant_sha"] and receipt["request_sha"] == query["request_sha"]
                and receipt["result_sha"] == digest(body)
                and grant["issued"] <= receipt["accepted_at"] < grant["expires"], "ALREADY_CONSUMED_CONFLICT")

    def exchange(self, grant, request, body, query, grant_sig, request_sig, query_sig):
        self._validate(grant, request, body, query, grant_sig, request_sig, query_sig)
        self._genesis()
        prior = self.store.read("receipt")
        if prior is not None:
            receipt = self._receipt_from(prior)
            self._match(receipt, grant, request, query, body)
            status = "ALREADY_CONSUMED"
        elif query["op"] == "recover":
            receipt, status = None, "NOT_FOUND"
        else:
            now = self._time()
            require(grant["issued"] <= now < grant["expires"] <= self.horizon, "GRANT_EXPIRED_OR_EARLY")
            receipt = {"seq": 1, "task_key": digest(canonical([self.scope["repo"], self.scope["task"]])),
                       "grant_id": grant["id"], "nonce": request["nonce"], "grant_sha": query["grant_sha"],
                       "request_sha": query["request_sha"], "result_sha": digest(body),
                       "accepted_at": now, "prev_hash": self.genesis_sha}
            receipt["receipt_hash"] = digest(canonical(receipt))
            data = _signed(self.sign, "azure-receipt", dict(self._binding(), receipt=receipt))
            created = self.store.create("receipt", data)
            stored = self.store.read("receipt")
            require(stored is not None, "CHECKPOINT_READBACK_MISSING")
            require(not created or stored == data, "CHECKPOINT_READBACK_MISMATCH")
            receipt = self._receipt_from(stored)
            self._match(receipt, grant, request, query, body)
            status = "EVIDENCE_ACCEPTED" if created else "ALREADY_CONSUMED"
            # A delayed network operation can consume the slot without a fresh
            # acceptance. The original receipt remains recoverable.
            if status == "EVIDENCE_ACCEPTED":
                require(self._time() < grant["expires"], "ACK_AFTER_GRANT_EXPIRY")
        self._time()
        reply = {"ledger_id": self.ledger_id, "query": query, "status": status,
                 "receipt": receipt, "authority_effect": "NONE", "execution_verified": False}
        return reply, self.sign(message("reply", reply))

    def observe(self, observation, signature):
        require(type(observation) is dict and set(observation) ==
                {"ledger_id", "grant_id", "receipt_hash", "result_sha", "observed_at"}, "OBSERVATION_FIELDS")
        require(observation["ledger_id"] == self.ledger_id and type(observation["observed_at"]) is int,
                "OBSERVATION_FORMAT")
        verify(self.keys[2], "observation", observation, signature)
        self._genesis()
        r = self._receipt_from(self.store.read("receipt"))
        require(observation["grant_id"] == r["grant_id"] and observation["receipt_hash"] == r["receipt_hash"]
                and observation["result_sha"] == r["result_sha"], "OBSERVATION_UNBOUND")
        data = _signed(self.sign, "azure-observation",
                       dict(self._binding(), observation=observation, verifier_signature=signature.hex()))
        existing = self.store.read("observation")
        if existing is None:
            now = self._time()
            require(r["accepted_at"] <= observation["observed_at"] <= now <=
                    observation["observed_at"] + 900, "OBSERVATION_TIME")
            created = self.store.create("observation", data)
            existing = self.store.read("observation")
        else:
            created = False
        require(existing is not None and existing == data, "OBSERVATION_CONFLICT")
        self._decode(existing, "azure-observation")
        self._time()
        return {"status": "OBSERVATION_BOUND" if created else "OBSERVATION_ALREADY_BOUND",
                "authority_effect": "NONE", "execution_verified": False}

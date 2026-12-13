from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import sqlite3
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from worker_gateway import EvidenceGateway, WorkerRefusal, canonical, digest


def setup(tmp_path):
    keys = [Ed25519PrivateKey.generate() for _ in range(3)]
    pubs = [k.public_key().public_bytes_raw() for k in keys]
    scope = {"worker": "synthetic-phone", "repo": "humanaios-ui/operations", "head": "a"*40,
             "task": "SOURCE-REVIEW-01", "input_sha256": "b"*64}
    db = tmp_path / "receipts.db"
    EvidenceGateway.initialize(db)
    gateway = EvidenceGateway(db, scope, *pubs)
    grant = {"id": "1"*32, "scope": scope, "issued": 100, "expires": 200}
    body = b"synthetic-result"
    request = {"grant_id": grant["id"], "nonce": "2"*64, "scope": scope,
               "method": "POST", "path": "/worker/evidence", "result_sha256": digest(body)}
    return gateway, keys, pubs, grant, request, body


def sign(key, kind, payload):
    return key.sign(canonical(["humanaios.worker.e0", kind, payload]))


def submit(gateway, keys, grant, request, body, now=150):
    return gateway.accept(grant, sign(keys[0], "grant", grant), request,
                          sign(keys[1], "request", request), body, now)


def test_accept_reopen_and_observe(tmp_path):
    gateway, keys, pubs, grant, request, body = setup(tmp_path)
    receipt = submit(gateway, keys, grant, request, body)
    assert receipt["authority_effect"] == "NONE" and not receipt["execution_verified"]
    reopened = EvidenceGateway(gateway.db, gateway.scope, *pubs)
    with pytest.raises(WorkerRefusal, match="ALREADY_CONSUMED"):
        submit(reopened, keys, grant, request, body)
    obs = {"grant_id": grant["id"], "request_sha256": receipt["request_sha256"],
           "result_sha256": receipt["result_sha256"], "observed_at": 151}
    assert reopened.observe(obs, sign(keys[2], "observation", obs), 152)["status"] == "OBSERVATION_BOUND"
    with pytest.raises(WorkerRefusal):
        reopened.observe(obs, sign(keys[2], "observation", obs), 152)


@pytest.mark.parametrize("change", ["wrong_issuer", "wrong_worker", "head", "route", "method", "body", "expired", "grant_id", "nonce", "extra", "oversize"])
def test_reject(tmp_path, change):
    gateway, keys, pubs, grant, request, body = setup(tmp_path)
    request = deepcopy(request)
    now = 150
    if change == "wrong_issuer": keys[0] = Ed25519PrivateKey.generate()
    if change == "wrong_worker": keys[1] = Ed25519PrivateKey.generate()
    if change == "head": request["scope"]["head"] = "c"*40
    if change == "route": request["path"] = "/decide"
    if change == "method": request["method"] = "GET"
    if change == "body": body += b"!"
    if change == "expired": now = 200
    if change == "grant_id": request["grant_id"] = "3"*32
    if change == "nonce": request["nonce"] = "bad"
    if change == "extra": request["authority"] = True
    if change == "oversize": body = b"x"*16385
    with pytest.raises(WorkerRefusal):
        submit(gateway, keys, grant, request, body, now)
    with sqlite3.connect(gateway.db) as con:
        assert con.execute("SELECT count(*) FROM receipts").fetchone() == (0,)


def test_distinct_and_rotated_keys(tmp_path):
    gateway, keys, pubs, grant, request, body = setup(tmp_path)
    with pytest.raises(WorkerRefusal, match="ROLE_KEY_COLLISION"):
        EvidenceGateway(gateway.db, gateway.scope, pubs[0], pubs[0], pubs[2])
    rotated = EvidenceGateway(gateway.db, gateway.scope, pubs[0], Ed25519PrivateKey.generate().public_key().public_bytes_raw(), pubs[2])
    with pytest.raises(WorkerRefusal, match="SIGNATURE_INVALID"):
        submit(rotated, keys, grant, request, body)


def test_observation_binding(tmp_path):
    gateway, keys, pubs, grant, request, body = setup(tmp_path)
    receipt = submit(gateway, keys, grant, request, body)
    obs = {"grant_id": "3"*32, "request_sha256": receipt["request_sha256"],
           "result_sha256": receipt["result_sha256"], "observed_at": 151}
    with pytest.raises(WorkerRefusal, match="OBSERVATION_UNBOUND_OR_USED"):
        gateway.observe(obs, sign(keys[2], "observation", obs), 152)
    obs["grant_id"] = grant["id"]
    with pytest.raises(WorkerRefusal, match="SIGNATURE_INVALID"):
        gateway.observe(obs, sign(keys[1], "observation", obs), 152)


def test_concurrent_consumption(tmp_path):
    gateway, keys, pubs, grant, request, body = setup(tmp_path)
    def run(_):
        try:
            return submit(gateway, keys, grant, request, body)["status"]
        except WorkerRefusal as exc:
            return str(exc)
    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(run, range(8)))
    assert outcomes.count("EVIDENCE_ACCEPTED") == 1
    assert outcomes.count("ALREADY_CONSUMED") == 7


def test_missing_store_not_recreated(tmp_path):
    gateway, keys, pubs, grant, request, body = setup(tmp_path)
    gateway.db.unlink()
    with pytest.raises(sqlite3.OperationalError):
        submit(gateway, keys, grant, request, body)
    assert not gateway.db.exists()

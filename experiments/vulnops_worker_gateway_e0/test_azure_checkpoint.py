from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import shutil
import sqlite3
import threading

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from anchored_receipts import AnchoredClient, Refused, digest, message
from azure_checkpoint import AzureCheckpointStore, AzureReceiptAuthority, make_genesis
from test_anchored_receipts import BODY, LEDGER, SCOPE, envelope, public


class FakeBlob:
    """Synthetic conditional-create service; no actual immutable custody claim."""

    def __init__(self):
        self.values = {}
        self.lock = threading.Lock()
        self.read_error = None
        self.put_error = None
        self.lose_reply = False
        self.puts = 0
        self.conflict = (403, "UnauthorizedBlobOverwrite")
        self.before_put = None

    def __call__(self, method, slot, data=None):
        with self.lock:
            if method == "GET":
                if self.read_error:
                    return (*self.read_error, b"")
                if slot not in self.values:
                    return 404, "BlobNotFound", b""
                return 200, "", self.values[slot]
            self.puts += 1
            if self.put_error:
                return (*self.put_error, b"")
            if slot in self.values:
                return (*self.conflict, b"")
            if self.before_put:
                self.before_put()
            self.values[slot] = data
            if self.lose_reply:
                raise Refused("SYNTHETIC_LOST_ACK")
            return 201, "", b""


@pytest.fixture
def integrated(tmp_path):
    keys = [Ed25519PrivateKey.generate() for _ in range(4)]
    clock = [150]
    blob = FakeBlob()
    store = AzureCheckpointStore("fixture/checkpoint/e5/" + LEDGER, blob)
    genesis = make_genesis(keys[3].sign, LEDGER, SCOPE, list(map(public, keys)), store.namespace, 1000)
    assert store.create("genesis", genesis)
    db = tmp_path / "authority.db"
    with sqlite3.connect(db) as con:
        con.execute("CREATE TABLE cache (x INTEGER)")
    def restart():
        authority = AzureReceiptAuthority(db, LEDGER, SCOPE, *map(public, keys), keys[3].sign,
                                          store=store, genesis_sha=digest(genesis), horizon=1000,
                                          clock=lambda: clock[0])
        client = AnchoredClient(tmp_path / "worker.db", LEDGER, public(keys[3]),
                                keys[1].sign, authority.exchange)
        return authority, client
    return keys, clock, blob, restart, db


def test_dual_restore(integrated, tmp_path):
    keys, _, blob, restart, db = integrated
    _, client = restart()
    with sqlite3.connect(client.cache) as con:
        con.execute("CREATE TABLE old (x INTEGER)")
    shutil.copyfile(db, tmp_path / "a-old.db")
    shutil.copyfile(client.cache, tmp_path / "w-old.db")
    args = envelope(keys)
    first = client.submit(*args)
    assert first["status"] == "EVIDENCE_ACCEPTED"
    shutil.copyfile(tmp_path / "a-old.db", db)
    shutil.copyfile(tmp_path / "w-old.db", client.cache)
    _, client = restart()
    second = client.submit(*args)
    assert second["status"] == "ALREADY_CONSUMED"
    assert second["receipt"] == first["receipt"]
    assert client.submit(*args, recover=True)["receipt"] == first["receipt"]
    assert blob.puts == 2  # genesis and a single successful consumption


def test_lost_provider_ack(integrated):
    keys, clock, blob, restart, _ = integrated
    _, client = restart()
    args = envelope(keys)
    blob.lose_reply = True
    with pytest.raises(Refused, match="LOST_ACK"):
        client.submit(*args)
    assert not client.cache.exists()
    blob.lose_reply = False
    clock[0] = 250
    _, client = restart()
    assert client.submit(*args, recover=True)["status"] == "ALREADY_CONSUMED"
    assert blob.puts == 2


def test_readonly_recovery_and_missing_genesis(integrated):
    keys, _, blob, restart, _ = integrated
    _, client = restart()
    assert client.submit(*envelope(keys), recover=True)["status"] == "NOT_FOUND"
    assert blob.puts == 1
    del blob.values["genesis"]
    with pytest.raises(Refused, match="GENESIS_MISSING_OR_CHANGED"):
        client.submit(*envelope(keys))
    assert blob.puts == 1


@pytest.mark.parametrize("error", [(403,"AuthorizationPermissionMismatch"), (404,"ContainerNotFound"),
                                   (429,"ServerBusy"), (503,"ServerBusy")])
def test_no_read_fallback(integrated, error):
    keys, _, blob, restart, _ = integrated
    _, client = restart()
    blob.read_error = error
    with pytest.raises(Refused, match="CHECKPOINT_READ_FAILED"):
        client.submit(*envelope(keys))
    assert blob.puts == 1


def test_unknown_write_status_refuses(integrated):
    keys, _, blob, restart, _ = integrated
    _, client = restart()
    blob.put_error = (403, "AuthorizationPermissionMismatch")
    with pytest.raises(Refused, match="CHECKPOINT_CREATE_FAILED"):
        client.submit(*envelope(keys))
    assert "receipt" not in blob.values


def test_concurrent_single_accept(integrated):
    keys, _, blob, restart, _ = integrated
    args = envelope(keys)
    def run(i):
        authority, client = restart()
        client.cache = client.cache.with_name(f"worker-{i}.db")
        return client.submit(*args)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(run, range(8)))
    assert sum(r["status"] == "EVIDENCE_ACCEPTED" for r in results) == 1
    assert all(r["receipt"] == results[0]["receipt"] for r in results)
    assert set(blob.values) == {"genesis", "receipt"}


def test_fresh_grant_same_task_refused(integrated):
    keys, _, blob, restart, _ = integrated
    _, client = restart()
    client.submit(*envelope(keys))
    args = envelope(keys, id="3"*32)
    with pytest.raises(Refused, match="ALREADY_CONSUMED_CONFLICT"):
        client.submit(*args)
    assert blob.puts == 2


def test_corrupt_checkpoint_refused(integrated):
    keys, _, blob, restart, _ = integrated
    _, client = restart()
    client.submit(*envelope(keys))
    blob.values["receipt"] = b'{}'
    with pytest.raises(Refused):
        client.submit(*envelope(keys), recover=True)
    assert blob.puts == 2


def test_expired_horizon_refuses_even_recovery(integrated):
    keys, clock, blob, restart, _ = integrated
    _, client = restart()
    client.submit(*envelope(keys))
    clock[0] = 1000
    with pytest.raises(Refused, match="HORIZON_EXPIRED"):
        client.submit(*envelope(keys), recover=True)
    assert blob.puts == 2


def test_delayed_commit_no_fresh_ack(integrated):
    keys, clock, blob, restart, _ = integrated
    _, client = restart()
    blob.before_put = lambda: clock.__setitem__(0, 200)
    with pytest.raises(Refused, match="ACK_AFTER_GRANT_EXPIRY"):
        client.submit(*envelope(keys))
    assert client.submit(*envelope(keys), recover=True)["status"] == "ALREADY_CONSUMED"


def test_observation_is_externally_anchored(integrated):
    keys, clock, blob, restart, _ = integrated
    authority, client = restart()
    r = client.submit(*envelope(keys))["receipt"]
    obs = {"ledger_id": LEDGER, "grant_id": r["grant_id"], "receipt_hash": r["receipt_hash"],
           "result_sha": r["result_sha"], "observed_at": clock[0]}
    sig = keys[2].sign(message("observation", obs))
    assert authority.observe(obs, sig)["status"] == "OBSERVATION_BOUND"
    authority, _ = restart()
    assert authority.observe(obs, sig)["status"] == "OBSERVATION_ALREADY_BOUND"
    changed = dict(obs, observed_at=149)
    with pytest.raises(Refused, match="OBSERVATION_CONFLICT"):
        authority.observe(changed, keys[2].sign(message("observation", changed)))
    assert blob.puts == 3


@pytest.mark.parametrize("response", [(403,"UnauthorizedBlobOverwrite"), (409,"BlobAlreadyExists"),
                                      (412,"ConditionNotMet")])
def test_conflict_without_record_never_accepted(integrated, response):
    keys, _, blob, restart, _ = integrated
    _, client = restart()
    blob.put_error = response
    with pytest.raises(Refused, match="CHECKPOINT_READBACK_MISSING"):
        client.submit(*envelope(keys))


def test_no_implicit_initialization(integrated):
    _, _, blob, restart, _ = integrated
    authority, _ = restart()
    with pytest.raises(Refused, match="EXPLICIT_EXTERNAL_BOOTSTRAP"):
        authority.initialize()
    assert blob.puts == 1

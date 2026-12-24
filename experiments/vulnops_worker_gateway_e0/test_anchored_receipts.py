from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import multiprocessing
import os
import shutil
import sqlite3
import threading

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from anchored_receipts import AnchoredClient, ReceiptAuthority, Refused, canonical, digest, message


LEDGER = "a" * 64
SCOPE = {"worker": "fixture-phone", "repo": "humanaios-ui/operations", "head": "b" * 40,
         "task": "SOURCE-REVIEW-01", "input_sha256": "c" * 64}
BODY = b"synthetic evidence"


def public(key):
    return key.public_key().public_bytes_raw()


def envelope(keys, **changes):
    grant = {"id": "1" * 32, "scope": deepcopy(SCOPE), "issued": 100, "expires": 200}
    grant.update(changes)
    request = {"grant_id": grant["id"], "nonce": "2" * 64, "scope": deepcopy(SCOPE), "method": "POST", "path": "/worker/evidence", "result_sha256": digest(BODY)}
    return grant, request, BODY, keys[0].sign(message("grant", grant)), keys[1].sign(message("request", request))


@pytest.fixture
def fixture(tmp_path):
    keys = [Ed25519PrivateKey.generate() for _ in range(4)]
    clock = [150]
    authority = ReceiptAuthority(tmp_path / "authority.db", LEDGER, SCOPE, *map(public, keys), keys[3].sign, lambda: clock[0])
    authority.initialize()
    client = AnchoredClient(tmp_path / "worker.db", LEDGER, public(keys[3]), keys[1].sign, authority.exchange)
    return keys, clock, authority, client


def count(authority):
    with sqlite3.connect(authority.db) as con:
        return con.execute("SELECT count(*) FROM receipts").fetchone()[0]


def test_restore_old_worker_database_and_recover(fixture, tmp_path):
    keys, _, authority, client = fixture
    with sqlite3.connect(client.cache) as con:
        con.execute("CREATE TABLE old_cache (x INTEGER)")
    shutil.copyfile(client.cache, tmp_path / "snapshot.db")
    args = envelope(keys)
    first = client.submit(*args)
    assert first["status"] == "EVIDENCE_ACCEPTED"
    shutil.copyfile(tmp_path / "snapshot.db", client.cache)
    second = client.submit(*args)
    assert second["status"] == "ALREADY_CONSUMED" and second["receipt"] == first["receipt"]
    client.cache.unlink()
    recovered = client.submit(*args, recover=True)
    assert recovered["receipt"] == first["receipt"] and count(authority) == 1


def test_copied_worker_database_other_key(fixture, tmp_path):
    keys, _, authority, client = fixture
    args = envelope(keys)
    client.submit(*args)
    copy = tmp_path / "copied.db"
    shutil.copyfile(client.cache, copy)
    impostor = AnchoredClient(copy, LEDGER, public(keys[3]), Ed25519PrivateKey.generate().sign, authority.exchange)
    with pytest.raises(Refused, match="SIGNATURE_INVALID"):
        impostor.submit(*args, recover=True)
    assert count(authority) == 1


def test_new_grant_same_task_after_rollback(fixture):
    keys, _, authority, client = fixture
    client.submit(*envelope(keys))
    client.cache.unlink()
    args = list(envelope(keys, id="3" * 32))
    args[1]["nonce"] = "4" * 64
    args[4] = keys[1].sign(message("request", args[1]))
    with pytest.raises(Refused, match="ALREADY_CONSUMED_CONFLICT"):
        client.submit(*args)
    assert count(authority) == 1


def test_lost_reply_after_commit_recover_even_after_expiry(fixture):
    keys, clock, authority, client = fixture
    args = envelope(keys)
    def lost(*values):
        authority.exchange(*values)
        raise ConnectionError("reply lost after commit")
    client.transport = lost
    with pytest.raises(ConnectionError):
        client.submit(*args)
    assert count(authority) == 1 and not client.cache.exists()
    clock[0] = 250
    client.transport = authority.exchange
    assert client.submit(*args, recover=True)["status"] == "ALREADY_CONSUMED"
    assert client.submit(*args)["status"] == "ALREADY_CONSUMED"
    assert count(authority) == 1


def test_failed_commit_leaves_no_record_and_retry_safe(fixture):
    keys, _, authority, client = fixture
    with sqlite3.connect(authority.db) as con:
        con.execute("CREATE TRIGGER abort_insert BEFORE INSERT ON receipts BEGIN SELECT RAISE(ABORT, 'synthetic write failure'); END")
    with pytest.raises(sqlite3.IntegrityError):
        client.submit(*envelope(keys))
    assert count(authority) == 0
    with sqlite3.connect(authority.db) as con:
        con.execute("DROP TRIGGER abort_insert")
    assert client.submit(*envelope(keys), recover=True)["status"] == "NOT_FOUND"
    assert client.submit(*envelope(keys))["status"] == "EVIDENCE_ACCEPTED"


def test_worker_cache_write_failure_does_not_reopen_grant(fixture, tmp_path):
    keys, _, authority, client = fixture
    args = envelope(keys)
    client.cache = tmp_path / "missing-parent" / "worker.db"
    with pytest.raises(sqlite3.OperationalError):
        client.submit(*args)
    assert count(authority) == 1
    client.cache = tmp_path / "recovered.db"
    assert client.submit(*args, recover=True)["status"] == "ALREADY_CONSUMED"


def test_unavailable_authority_never_falls_back_to_cache(fixture):
    keys, _, authority, client = fixture
    args = envelope(keys)
    client.submit(*args)
    def unavailable(*_):
        raise ConnectionError("authority unavailable")
    client.transport = unavailable
    with pytest.raises(ConnectionError):
        client.submit(*args)
    client.transport = authority.exchange
    authority.db.unlink()
    with pytest.raises(sqlite3.OperationalError):
        client.submit(*args)
    assert not authority.db.exists()


def test_concurrent_requests_one_commit(fixture):
    keys, _, authority, client = fixture
    args = envelope(keys)
    def run(i):
        c = AnchoredClient(client.cache.with_name(f"worker-{i}.db"), LEDGER, public(keys[3]), keys[1].sign, authority.exchange)
        return c.submit(*args)["status"]
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(run, range(8)))
    assert results.count("EVIDENCE_ACCEPTED") == 1 and results.count("ALREADY_CONSUMED") == 7
    assert count(authority) == 1


def test_expiry_at_locked_commit(fixture):
    keys, clock, authority, client = fixture
    waiting = threading.Event()
    original = authority._validate
    def validation(*args):
        original(*args)
        waiting.set()
    authority._validate = validation
    lock = sqlite3.connect(authority.db)
    lock.execute("BEGIN IMMEDIATE")
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            task = pool.submit(client.submit, *envelope(keys))
            try:
                assert waiting.wait(5)
                clock[0] = 200
            finally:
                lock.rollback()
            with pytest.raises(Refused, match="GRANT_EXPIRED_OR_EARLY"):
                task.result(timeout=10)
    finally:
        lock.close()
    assert count(authority) == 0


def test_tampered_authoritative_row_refused(fixture):
    keys, _, authority, client = fixture
    args = envelope(keys)
    client.submit(*args)
    with sqlite3.connect(authority.db) as con:
        con.execute("UPDATE receipts SET accepted_at=149")
    with pytest.raises(Refused, match="RECEIPT_CORRUPT"):
        client.submit(*args, recover=True)


def test_stale_signed_response_refused(fixture):
    keys, _, authority, client = fixture
    args = envelope(keys)
    saved = []
    def capture(*values):
        answer = authority.exchange(*values)
        saved.append(answer)
        return answer
    client.transport = capture
    client.submit(*args)
    client.transport = lambda *_: saved[0]
    with pytest.raises(Refused, match="REPLY_BINDING"):
        client.submit(*args)


def test_untrusted_authority_key_refused(fixture):
    keys, _, authority, client = fixture
    client.authority_key = public(Ed25519PrivateKey.generate())
    with pytest.raises(Refused, match="SIGNATURE_INVALID"):
        client.submit(*envelope(keys))
    assert count(authority) == 1  # No valid receipt at worker; committed at authority.


@pytest.mark.parametrize("change", ["body", "route", "head", "issuer", "expired", "ledger"])
def test_reject_unbound_requests(fixture, change):
    keys, clock, authority, client = fixture
    args = list(envelope(keys))
    if change == "body": args[2] = b"different"
    if change == "route": args[1]["path"] = "/decide"
    if change == "head": args[1]["scope"]["head"] = "d" * 40
    if change == "issuer": args[3] = Ed25519PrivateKey.generate().sign(message("grant", args[0]))
    if change == "expired": clock[0] = 200
    if change == "ledger": client.ledger_id = "d" * 64
    args[4] = keys[1].sign(message("request", args[1]))
    with pytest.raises(Refused):
        client.submit(*args)
    assert count(authority) == 0


def test_observation_exact_consumption_and_time(fixture):
    keys, clock, authority, client = fixture
    receipt = client.submit(*envelope(keys))["receipt"]
    obs = {"ledger_id": LEDGER, "grant_id": receipt["grant_id"], "receipt_hash": receipt["receipt_hash"], "result_sha": receipt["result_sha"], "observed_at": 149}
    with pytest.raises(Refused, match="OBSERVATION_TIME"):
        authority.observe(obs, keys[2].sign(message("observation", obs)))
    clock[0] = 250
    obs["observed_at"] = 250
    with pytest.raises(Refused, match="SIGNATURE_INVALID"):
        authority.observe(obs, keys[1].sign(message("observation", obs)))
    wrong = dict(obs, receipt_hash="f" * 64)
    with pytest.raises(Refused, match="OBSERVATION_UNBOUND_OR_USED"):
        authority.observe(wrong, keys[2].sign(message("observation", wrong)))
    signature = keys[2].sign(message("observation", obs))
    assert authority.observe(obs, signature)["status"] == "OBSERVATION_BOUND"
    with pytest.raises(Refused, match="OBSERVATION_UNBOUND_OR_USED"):
        authority.observe(obs, signature)


def serve(pipe, db, public_keys):
    key = Ed25519PrivateKey.generate()
    authority = ReceiptAuthority(db, LEDGER, SCOPE, *public_keys, public(key), key.sign, lambda: 150)
    authority.initialize()
    pipe.send(public(key))
    try:
        while True:
            args = pipe.recv()
            if args is None:
                break
            pipe.send(authority.exchange(*args))
    finally:
        pipe.close()


def test_separate_authority_process(tmp_path):
    ctx = multiprocessing.get_context("spawn")
    parent, child = ctx.Pipe()
    keys = [Ed25519PrivateKey.generate() for _ in range(3)]
    proc = ctx.Process(target=serve, args=(child, tmp_path / "remote.db", list(map(public, keys))))
    proc.start()
    child.close()
    try:
        assert parent.poll(10)
        authority_pub = parent.recv()
        def exchange(*args):
            parent.send(args)
            assert parent.poll(10)
            return parent.recv()
        client = AnchoredClient(tmp_path / "local.db", LEDGER, authority_pub, keys[1].sign, exchange)
        args = envelope(keys)
        first = client.submit(*args)
        client.cache.unlink()
        second = client.submit(*args, recover=True)
        assert first["receipt"] == second["receipt"] and second["status"] == "ALREADY_CONSUMED"
    finally:
        if proc.is_alive():
            parent.send(None)
        proc.join(5)
        if proc.is_alive():
            proc.terminate()
            proc.join(5)
        parent.close()
    assert proc.exitcode == 0


def test_authority_rollback_is_explicit_residual_risk(fixture, tmp_path):
    """A rollback of the *authority* is out of scope, not a claimed safety pass."""
    keys, _, authority, client = fixture
    shutil.copyfile(authority.db, tmp_path / "authority-old.db")
    client.submit(*envelope(keys))
    shutil.copyfile(tmp_path / "authority-old.db", authority.db)
    # This negative control proves why the independent store itself needs trusted custody.
    assert client.submit(*envelope(keys))["status"] == "EVIDENCE_ACCEPTED"


def crash_server(pipe, db, key_path, public_keys, crash):
    if key_path.exists():
        key = Ed25519PrivateKey.from_private_bytes(key_path.read_bytes())
    else:
        key = Ed25519PrivateKey.generate()
        with os.fdopen(os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
            f.write(key.private_bytes_raw())
            f.flush()
            os.fsync(f.fileno())
    authority = ReceiptAuthority(db, LEDGER, SCOPE, *public_keys, public(key), key.sign, lambda: 150)
    if not db.exists():
        authority.initialize()
    pipe.send(public(key))
    answer = authority.exchange(*pipe.recv())
    if crash:
        os._exit(73)  # Commit completed; no reply delivered.
    pipe.send(answer)
    pipe.close()


def test_process_crash_after_commit_and_restart(tmp_path):
    ctx = multiprocessing.get_context("spawn")
    keys = [Ed25519PrivateKey.generate() for _ in range(3)]
    db, key_path = tmp_path / "authority.db", tmp_path / "authority.key"
    args = envelope(keys)
    pinned = None
    for crash in (True, False):
        parent, child = ctx.Pipe()
        proc = ctx.Process(target=crash_server, args=(child, db, key_path, list(map(public, keys)), crash))
        proc.start()
        child.close()
        try:
            assert parent.poll(10)
            pub = parent.recv()
            if pinned is None:
                pinned = pub
            assert pub == pinned
            def exchange(*values):
                parent.send(values)
                assert parent.poll(10)
                return parent.recv()
            client = AnchoredClient(tmp_path / "worker.db", LEDGER, pinned, keys[1].sign, exchange)
            if crash:
                with pytest.raises(EOFError):
                    client.submit(*args)
                assert not client.cache.exists()
            else:
                assert client.submit(*args, recover=True)["status"] == "ALREADY_CONSUMED"
        finally:
            parent.close()
            proc.join(10)
            if proc.is_alive():
                proc.terminate()
                proc.join(5)
        assert proc.exitcode == (73 if crash else 0)
    with sqlite3.connect(db) as con:
        assert con.execute("SELECT count(*) FROM receipts").fetchone() == (1,)

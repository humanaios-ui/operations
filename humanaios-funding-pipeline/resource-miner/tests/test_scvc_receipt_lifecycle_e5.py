"""E5: adversarial local lifecycle replay, no production permissions or network.

Reuses E4 journal, native source projector, SCVC and Workspace envelope.
Actual subprocess kill and concurrent SQLite connections. Random fixture keys
and parent-owned checkpoint model separation, not independent production custody.
The existing SCVC v0.2 OIDC verifier is scoped to its own trusted-main workflow;
no caller-supplied test identity is accepted as GitHub provenance.
"""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import tempfile
from threading import Barrier
from time import perf_counter_ns
import unittest

from test_scvc_receipt_lifecycle_e4 import (
    Journal, event, sign, digest, canonical, hook, report, OLD, NEW, ROOT,
    OLD_COMMIT, NEW_COMMIT, VERSION,
)
from resource_miner import document_source_reflex as dsr

NOW = 1796569200
SCOPE = "operations:source-reflex:research"
CONTRACT = "E5-fixture-v1"
MAX_AGE = 60


def mac(key, payload):
    return hmac.new(key, canonical(payload).encode(), hashlib.sha256).hexdigest()


def signed(key, payload):
    return {"payload": deepcopy(payload), "mac": mac(key, payload)}


def check(key, envelope):
    if not isinstance(envelope, dict) or set(envelope) != {"payload", "mac"}:
        raise ValueError("envelope shape")
    if not isinstance(envelope["mac"], str) or not hmac.compare_digest(mac(key, envelope["payload"]), envelope["mac"]):
        raise ValueError("signature mismatch")
    return deepcopy(envelope["payload"])


def delivery(key, value, *, issued=NOW, expires=NOW+MAX_AGE):
    return signed(key, {"issuer": "fixture-issuer", "scope": SCOPE,
                       "contract": CONTRACT, "issued": issued, "expires": expires,
                       "nonce": value["event_id"], "event": value})


def accept(journal, key, envelope, now):
    body = check(key, envelope)
    if set(body) != {"issuer", "scope", "contract", "issued", "expires", "nonce", "event"}:
        raise ValueError("delivery shape")
    if (body["issuer"] != "fixture-issuer" or body["scope"] != SCOPE
            or body["contract"] != CONTRACT or type(body["issued"]) is not int
            or type(body["expires"]) is not int
            or not body["issued"] <= now < body["expires"]
            or not 0 < body["expires"] - body["issued"] <= MAX_AGE
            or body["nonce"] != body["event"]["event_id"]):
        raise ValueError("delivery scope or freshness")
    # E4 journal persists event identity and sequence; internal public fixture
    # MAC is not the origin check. Receiver-owned key verifies outer envelope.
    return journal.append(body["event"], sign(body["event"]))


def atomic(path, data):
    temp = path.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as f:
        f.write(canonical(data))
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, path)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def checkpoint(key, journal):
    seq, chain = journal.replay()["checkpoint"]
    return signed(key, {"scope": SCOPE, "contract": CONTRACT, "sequence": seq, "chain": chain})


def anchored_replay(key, journal, anchor):
    value = check(key, anchor)
    if set(value) != {"scope", "contract", "sequence", "chain"} or value["scope"] != SCOPE or value["contract"] != CONTRACT:
        raise ValueError("checkpoint scope")
    return journal.replay((value["sequence"], value["chain"]))


def manifest():
    # Declared bounded code dependency set, not proof of all runtime inputs.
    root = Path(dsr.__file__).parent
    paths = sorted(root.rglob("*.py")) + [
        ROOT / "tools/state_continuity_verification_v0_1.py",
        ROOT / "workspace_evidence_bus/tools/workspace_event.py",
        Path(__file__).resolve(),
        Path(__file__).with_name("test_scvc_receipt_lifecycle_e4.py"),
        Path(__file__).with_name("test_scvc_receipt_invalidation_e3.py"),
    ]
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def cache_key(snapshot, code, *, runtime=None, contract=CONTRACT, scope=SCOPE):
    return digest({"input": snapshot, "code": code,
                   "runtime": runtime or sys.version,
                   "contract": contract, "scope": scope})


def receipt(key, snapshot, code, output):
    return signed(key, {"key": cache_key(snapshot, code), "output": output})


def reuse(key, value, snapshot, code, *, now=NOW, **kwargs):
    # Current time is an explicit input. Matching a stale key is insufficient.
    if (type(now) is not int or type(snapshot.get("valid_from")) is not int
            or type(snapshot.get("valid_until")) is not int
            or not snapshot["valid_from"] <= now < snapshot["valid_until"]):
        raise ValueError("snapshot expired or not yet valid")
    body = check(key, value)
    if set(body) != {"key", "output"} or body["key"] != cache_key(snapshot, code, **kwargs):
        raise ValueError("cache dependency mismatch")
    return body["output"]


class E5Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root / "journal.db"
        self.j = Journal(self.path)
        self.addCleanup(lambda: self.j.close())
        self.key = secrets.token_bytes(32)
        self.witness_key = secrets.token_bytes(32)
        self.e = event(1, OLD, NEW)

    def test_concurrent_writers_same_event(self):
        barrier = Barrier(2)
        def writer():
            j = Journal(self.path)
            try:
                barrier.wait(timeout=5)
                return accept(j, self.key, delivery(self.key, self.e), NOW)
            finally:
                j.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(writer) for _ in range(2)]
            result = [f.result(timeout=10) for f in jobs]
        self.assertCountEqual(result, ["APPENDED", "DUPLICATE"])
        self.assertEqual(len(self.j.replay()["history"]), 1)

    def test_concurrent_conflicting_writers(self):
        barrier = Barrier(2)
        def writer(value):
            j = Journal(self.path)
            try:
                barrier.wait(timeout=5)
                try:
                    return accept(j, self.key, delivery(self.key, value), NOW)
                except ValueError:
                    return "REJECTED"
            finally:
                j.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(writer, value) for value in (self.e, event(1, OLD, OLD))]
            result = [f.result(timeout=10) for f in jobs]
        self.assertCountEqual(result, ["APPENDED", "REJECTED"])
        self.assertEqual(len(self.j.replay()["history"]), 1)

    def crash(self, commit):
        # Child process opens the existing DB, writes an event, then signals
        # exact transaction stage. Parent kills it with no graceful cleanup.
        script = """import sqlite3,sys,time
db=sqlite3.connect(sys.argv[1])
db.execute('BEGIN IMMEDIATE')
db.execute('INSERT INTO events VALUES (?,?,?)',(1,sys.argv[2],sys.argv[3]))
if sys.argv[4]=='commit': db.commit()
print('READY',flush=True)
time.sleep(30)
"""
        # Bounded readiness polling; no indefinite pipe read.
        import select
        proc = subprocess.Popen([sys.executable, "-c", script, str(self.path),
                                 canonical(self.e), sign(self.e), "commit" if commit else "pending"],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            self.assertTrue(select.select([proc.stdout], [], [], 8)[0])
            self.assertEqual(proc.stdout.readline().strip(), "READY")
            proc.kill()
            proc.communicate(timeout=5)
            self.assertNotEqual(proc.returncode, 0)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=5)
            proc.stdout.close()
            proc.stderr.close()
        self.j.close()
        self.j = Journal(self.path)

    @unittest.skipUnless(os.name == "posix", "POSIX subprocess crash fixture")
    def test_actual_process_crash_before_commit(self):
        self.crash(False)
        self.assertEqual(self.j.replay()["history"], [])
        self.assertEqual(accept(self.j, self.key, delivery(self.key, self.e), NOW), "APPENDED")

    @unittest.skipUnless(os.name == "posix", "POSIX subprocess crash fixture")
    def test_actual_process_crash_after_commit(self):
        self.crash(True)
        self.assertEqual(self.j.replay()["current"], NEW)
        self.assertEqual(accept(self.j, self.key, delivery(self.key, self.e), NOW), "DUPLICATE")

    def test_origin_expiry_scope_and_replay_across_reopen(self):
        good = delivery(self.key, self.e)
        bad = deepcopy(good)
        bad["payload"]["issuer"] = "forged"
        for candidate, when in ((bad, NOW), (delivery(secrets.token_bytes(32), self.e), NOW),
                                (good, NOW+MAX_AGE), (good, NOW-1),
                                (delivery(self.key, self.e, expires=NOW+61), NOW)):
            with self.assertRaises(ValueError):
                accept(self.j, self.key, candidate, when)
        self.assertEqual(self.j.replay()["history"], [])
        self.assertEqual(accept(self.j, self.key, good, NOW), "APPENDED")
        self.j.close()
        self.j = Journal(self.path)
        self.assertEqual(accept(self.j, self.key, good, NOW+1), "DUPLICATE")
        with self.assertRaises(ValueError):
            accept(self.j, self.key, good, NOW+MAX_AGE)

    def test_checkpoint_custody_separate_from_journal_process(self):
        accept(self.j, self.key, delivery(self.key, self.e), NOW)
        anchor = checkpoint(self.witness_key, self.j)
        anchor_path = self.root / "witness.json"
        atomic(anchor_path, anchor)
        # Worker receives journal path only; parent retains key and checkpoint.
        subprocess.run([sys.executable, "-c",
                        "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute('DELETE FROM events'); c.commit()",
                        str(self.path)], check=True, timeout=8)
        with self.assertRaises(ValueError):
            anchored_replay(self.witness_key, self.j, read(anchor_path))
        forged = checkpoint(self.key, self.j)
        with self.assertRaises(ValueError):
            anchored_replay(self.witness_key, self.j, forged)
        # Separate-process fixture is not independent administrative custody.
        self.assertEqual(self.j.replay()["current"], OLD)

    def test_cache_version_dependency_binding_and_forgery(self):
        code = manifest()
        snapshot = {"report": report(OLD, NEW), "revision": NEW_COMMIT,
                    "checkpoint": [1, digest(self.e)], "valid_from": NOW, "valid_until": NOW+MAX_AGE}
        output = hook(OLD, NEW)
        cached = receipt(self.key, snapshot, code, output)
        self.assertEqual(reuse(self.key, cached, snapshot, code), output)
        for when in (NOW-1, NOW+MAX_AGE):
            with self.assertRaises(ValueError):
                reuse(self.key, cached, snapshot, code, now=when)
        for field, value in (("revision", OLD_COMMIT), ("checkpoint", [0, None]),
                             ("valid_until", NOW)):
            changed = dict(snapshot, **{field: value})
            with self.assertRaises(ValueError):
                reuse(self.key, cached, changed, code)
        changed = deepcopy(snapshot)
        changed["report"]["bindings"] = []
        with self.assertRaises(ValueError):
            reuse(self.key, cached, changed, code)
        changed_code = dict(code)
        changed_code[next(iter(code))] = "0"*64
        with self.assertRaises(ValueError):
            reuse(self.key, cached, snapshot, changed_code)
        for kwargs in ({"runtime": "other"}, {"contract": "old"}, {"scope": "other"}):
            with self.assertRaises(ValueError):
                reuse(self.key, cached, snapshot, code, **kwargs)
        forged = deepcopy(cached)
        forged["payload"]["output"]["overall"] = "VERIFIED"
        with self.assertRaises(ValueError):
            reuse(self.key, forged, snapshot, code)

    def test_matched_local_lifecycle_cost(self):
        # Both arms read/authenticate the same source snapshots, bind fresh
        # dependency manifest, and return every result. Cache arm pays build,
        # signed receipt persistence/readback, invalidation and cleanup.
        # No actual remote acquisition, checkpoint service or human effort.
        first = self.e
        second = event(2, NEW, OLD, digest(first))
        snapshots = [{"report": report(OLD, OLD), "revision": OLD_COMMIT, "checkpoint": [0, None]},
                     {"report": report(OLD, NEW), "revision": NEW_COMMIT, "checkpoint": [1, digest(first)]},
                     {"report": report(OLD, OLD), "revision": OLD_COMMIT, "checkpoint": [2, digest(second)]}]
        for snapshot in snapshots:
            snapshot.update(valid_from=NOW, valid_until=NOW+MAX_AGE)
        sequence = [0]*12 + [1]*12 + [2]*12
        expected = [dsr.project_report(snapshots[i]["report"]) for i in sequence]
        def arm(caching):
            cache = self.root / "cache.json"
            outputs = []
            hits = misses = 0
            start = perf_counter_ns()
            journal = Journal(self.root / "benchmark.db")
            source_path = self.root / "source.json"
            anchor_path = self.root / "anchor.json"
            try:
                for i in range(3):
                    # One authenticated fixture publication and checkpoint per revision.
                    if i:
                        ev = (first, second)[i-1]
                        accept(journal, self.key, delivery(self.key, ev), NOW)
                    atomic(source_path, signed(self.witness_key, snapshots[i]))
                    atomic(anchor_path, checkpoint(self.witness_key, journal))
                    for _ in range(12):
                        source = check(self.witness_key, read(source_path))
                        state = anchored_replay(self.witness_key, journal, read(anchor_path))
                        if list(state["checkpoint"]) != source["checkpoint"]:
                            raise ValueError("checkpoint not bound")
                        if not source["valid_from"] <= NOW < source["valid_until"]:
                            raise ValueError("expired source")
                        code = manifest()
                        value = None
                        if caching and cache.exists():
                            try:
                                value = reuse(self.key, read(cache), source, code)
                                hits += 1
                            except ValueError:
                                pass
                        if value is None:
                            value = dsr.project_report(source["report"])
                            misses += 1
                            if caching:
                                atomic(cache, receipt(self.key, source, code, value))
                                value = reuse(self.key, read(cache), source, code)
                        outputs.append(value)
            finally:
                journal.close()
                for temporary in (cache, source_path, anchor_path, self.root / "benchmark.db"):
                    if temporary.exists():
                        temporary.unlink()
            elapsed = perf_counter_ns() - start
            self.assertEqual(outputs, expected)
            return {"ns": elapsed, "hits": hits, "recomputes": misses}
        samples = []
        for order in ((False, True), (True, False), (False, True)):
            row = {}
            for caching in order:
                row["cache" if caching else "full"] = arm(caching)
            samples.append(row)
        self.assertTrue(all(row["cache"]["hits"] == 33 and row["cache"]["recomputes"] == 3
                            and row["full"]["recomputes"] == 36 for row in samples))
        print("E5_COST", json.dumps({"requests_per_arm": 36, "samples": samples,
              "scope": "local publication, journal, checkpoint, signed read, manifest, output, cache persistence and cleanup",
              "remote_source_and_custody_cost": "UNKNOWN", "human_effort": "UNKNOWN"}, sort_keys=True))

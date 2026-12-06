"""E4: temporary persistent receipt / source-hook replay, no production store.
Native Workspace envelope, Document Source Reflex and SCVC are unmodified.
Only public connector-observed Git revision identifiers and synthetic events.
Fixture HMAC is not provider authentication. No live hook or network calls.
"""
from copy import deepcopy
import hashlib
import hmac
import json
from pathlib import Path
import runpy
import sqlite3
import tempfile
from time import perf_counter_ns
import unittest

from resource_miner import document_source_reflex as dsr
from test_scvc_receipt_invalidation_e3 import Replay, load_scvc

ROOT = Path(__file__).resolve().parents[3]
PATH = "humanaios-funding-pipeline/resource-miner/tests/test_scvc_receipt_invalidation_e3.py"
OLD = "cdf42e906fcb57f4eac9fc04f5bfe41becc06a80"
NEW = "4236ebd89b6c0cbbe519e78e39ec43d26dfe483b"
OLD_COMMIT = "25c7119cd903bc64179bfe0cef3cb510789261a9"
NEW_COMMIT = "8f41f5106c572fed08cad0fc97493ddc4ab7860c"
STAMP = "2026-12-06T14:38:00Z"
VERSION = "E4-fixture-v1"
# Test fixture key only; no secret, trust root or live authentication.
KEY = b"public-synthetic-E4-test-key"
SOURCE = "operations:e3-test"
MAX_EVENTS = 32


def native_envelope():
    path = ROOT / "workspace_evidence_bus/tools/workspace_event.py"
    for p, expected in ((path, "c218fe0d221d96102bccc554808ae329cc58d2f5"),
                        (Path(dsr.__file__), "34e2a6b095e1e6a52905303e8742fdfeb30b65ca")):
        data = p.read_bytes()
        assert hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == expected
    return runpy.run_path(str(path))


ENV = native_envelope()


def canonical(value):
    return ENV["canonical_json"](value)


def digest(value):
    return ENV["sha256_json"](value)


def sign(event):
    return hmac.new(KEY, canonical(event).encode(), hashlib.sha256).hexdigest()


def event(seq, before, after, previous=None, *, version=VERSION):
    return ENV["build_event"](
        event_id="EVT-E4-" + str(seq), event_type="SOURCE_CHANGED",
        subject_ref=SOURCE, actor_ref="SYNTHETIC-REPLAY",
        source_system="GITHUB", source_ref=SOURCE, observed_at=STAMP,
        idempotency_key="E4:" + str(seq), state_version=seq,
        previous_event_hash=previous, payload={
            "version": version, "before": before, "after": after,
            "repository": "humanaios-ui/operations", "path": PATH,
        })


def verify(event, signature):
    # Exact fixture protocol; native envelope alone is not sufficient.
    if not isinstance(event, dict) or not isinstance(signature, str):
        raise ValueError("malformed envelope")
    if not hmac.compare_digest(sign(event), signature):
        raise ValueError("fixture MAC mismatch")
    if ENV["validate_event"](event):
        raise ValueError("native envelope invalid")
    seq = event["state_version"]
    if type(seq) is not int or not 1 <= seq <= MAX_EVENTS:
        raise ValueError("sequence invalid")
    payload = event.get("payload")
    if not isinstance(payload, dict) or set(payload) != {"version", "before", "after", "repository", "path"}:
        raise ValueError("payload shape")
    if event != globals()["event"](seq, payload["before"], payload["after"],
                                  event["previous_event_hash"], version=payload["version"]):
        raise ValueError("envelope scope or shape")
    if payload["version"] != VERSION or payload["before"] not in (OLD, NEW) or payload["after"] not in (OLD, NEW):
        raise ValueError("version or revision unknown")
    return payload


class Journal:
    """Test-only SQLite journal, not a new deployed receipt store.
    All changes transactional; caller supplies trusted fixture checkpoint.
    """
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, body TEXT NOT NULL, mac TEXT NOT NULL)")
        self.db.commit()

    def close(self):
        self.db.close()

    def replay(self, checkpoint=None):
        last, current, count = None, OLD, 0
        history = []
        for seq, body, mac in self.db.execute("SELECT seq, body, mac FROM events ORDER BY seq"):
            value = json.loads(body)
            payload = verify(value, mac)
            if seq != count + 1 or value["state_version"] != seq or value["previous_event_hash"] != last or payload["before"] != current:
                raise ValueError("chain or sequence mismatch")
            last, current, count = digest(value), payload["after"], seq
            history.append((seq, current, last))
        if checkpoint is not None and checkpoint != (count, last):
            raise ValueError("checkpoint mismatch")
        return {"current": current, "history": history, "checkpoint": (count, last),
                "authority_effect": "NONE", "progress": "UNVERIFIED"}

    def append(self, value, mac, *, fail=False):
        payload = verify(value, mac)
        try:
            self.db.execute("BEGIN IMMEDIATE")
            old = self.db.execute("SELECT body, mac FROM events WHERE seq=?", (value["state_version"],)).fetchone()
            if old is not None:
                if old == (canonical(value), mac):
                    self.db.rollback()
                    return "DUPLICATE"
                raise ValueError("conflicting event")
            state = self.replay()
            count, last = state["checkpoint"]
            if value["state_version"] != count + 1 or value["previous_event_hash"] != last or payload["before"] != state["current"]:
                raise ValueError("gap, stale base or wrong chain")
            self.db.execute("INSERT INTO events VALUES (?, ?, ?)", (value["state_version"], canonical(value), mac))
            if fail:
                raise RuntimeError("injected failure before commit")
            self.db.commit()
            return "APPENDED"
        except BaseException:
            self.db.rollback()
            raise


def report(before, after):
    return {"source_identity": SOURCE, "receipt_identity": "E4-fixture",
            "observed_at": STAMP, "sources": [{"repo": "humanaios-ui/operations", "path": PATH,
                "before_oid": before, "after_oid": after, "source_kind": "TEST"}],
            "bindings": [{"repo": "humanaios-ui/operations", "path": PATH,
                "claim_id": "workflow", "document_id": "workflow_review"}], "pull_requests": []}


def hook(before, after):
    # Unmodified native source-change projector; caller facts remain unverified.
    projected = dsr.project_report(report(before, after))
    assert projected["authority_effect"] == "NONE" and projected["overall"] == "UNVERIFIED"
    return projected


class ReceiptLifecycleE4Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "events.db"
        self.j = Journal(self.path)
        self.addCleanup(lambda: self.j.close())
        self.e = event(1, OLD, NEW)

    def add(self):
        return self.j.append(self.e, sign(self.e))

    def test_restart_checkpoint_and_history(self):
        self.assertEqual(self.add(), "APPENDED")
        prior = self.j.replay()
        self.j.close()
        self.j = Journal(self.path)
        self.assertEqual(self.j.replay(prior["checkpoint"]), prior)
        self.assertEqual(self.j.append(self.e, sign(self.e)), "DUPLICATE")
        self.assertEqual(self.j.replay(), prior)
        # Old state is not current after replay.
        self.assertEqual(prior["current"], NEW)

    def test_observed_operations_source_change_hook_and_scvc(self):
        self.add()
        p = hook(OLD, self.j.replay()["current"])
        self.assertEqual([x["finding_code"] for x in p["candidates"]], ["SOURCE_CHANGED_REVERIFY"])
        self.assertEqual(p["candidates"][0]["raw"]["claim_ids"], ["workflow"])
        self.assertEqual(p["candidates"][0]["evidence_state"], "UNVERIFIED")
        # SCVC checks real commit pin mismatch via E3 native binding fixture.
        from test_scvc_receipt_invalidation_e3 import binding
        result = load_scvc()(*binding("workflow_source", OLD_COMMIT, current=NEW_COMMIT))
        self.assertIn("SOURCE_COMMIT_MISMATCH", result["reason_codes"])
        self.assertFalse(result["authenticated"])
        self.assertEqual(hook(NEW, NEW)["candidates"], [])

    def test_missed_event_reconciliation(self):
        # Simulated polling readback of connector-observed revision, not live delivery.
        self.assertEqual(self.j.replay()["current"], OLD)
        self.assertEqual(hook(self.j.replay()["current"], NEW)["candidates"][0]["finding_code"],
                         "SOURCE_CHANGED_REVERIFY")
        self.add()
        self.assertEqual(hook(self.j.replay()["current"], NEW)["candidates"], [])

    def test_forged_rehash_rejected(self):
        forged = deepcopy(self.e)
        forged["payload"]["after"] = OLD
        forged["payload_hash"] = digest(forged["payload"])
        self.assertEqual(ENV["validate_event"](forged), []) # hash alone insufficient
        with self.assertRaisesRegex(ValueError, "MAC"):
            self.j.append(forged, sign(self.e))
        self.assertEqual(self.j.replay()["history"], [])

    def test_signed_out_of_scope_and_version_rejected(self):
        for bad in (event(1, OLD, NEW, version="obsolete"),
                    dict(self.e, authority_effect="Z2_REQUIRED"),
                    dict(self.e, state_version=True)):
            with self.assertRaises(ValueError):
                self.j.append(bad, sign(bad))
        self.assertEqual(self.j.replay()["history"], [])

    def test_gap_and_conflicting_duplicate(self):
        with self.assertRaises(ValueError):
            gap = event(2, OLD, NEW)
            self.j.append(gap, sign(gap))
        self.add()
        conflict = event(1, OLD, OLD)
        with self.assertRaisesRegex(ValueError, "conflicting"):
            self.j.append(conflict, sign(conflict))
        self.assertEqual(self.j.replay()["current"], NEW)

    def test_failure_rolls_back(self):
        with self.assertRaises(RuntimeError):
            self.j.append(self.e, sign(self.e), fail=True)
        self.assertEqual(self.j.replay()["history"], [])
        self.assertEqual(self.add(), "APPENDED")

    def test_truncation_detected_with_external_checkpoint(self):
        self.add()
        checkpoint = self.j.replay()["checkpoint"]
        self.j.db.execute("DELETE FROM events")
        self.j.db.commit()
        with self.assertRaisesRegex(ValueError, "checkpoint"):
            self.j.replay(checkpoint)
        # Without an independently retained checkpoint rollback is undetectable.
        self.assertEqual(self.j.replay()["current"], OLD)

    def test_mutated_persisted_body_rejected(self):
        self.add()
        bad = deepcopy(self.e)
        bad["payload"]["after"] = OLD
        self.j.db.execute("UPDATE events SET body=?", (canonical(bad),))
        self.j.db.commit()
        with self.assertRaises(ValueError):
            self.j.replay()

    def test_native_purity_and_foreign_scope(self):
        data = report(OLD, NEW)
        copy = deepcopy(data)
        self.assertEqual(dsr.project_report(data), dsr.project_report(data))
        self.assertEqual(data, copy)
        foreign = report(OLD, NEW)
        foreign["sources"][0]["repo"] = "humanaios-ui/findlocaltattooartists"
        with self.assertRaises(ValueError):
            dsr.project_report(foreign)

    def test_cost_ratio_same_candidate_output(self):
        # Same fixed public-input snapshot; no currentness or human time claim.
        # Validation includes authenticating and replaying the one-event journal.
        self.add()
        expected = hook(OLD, NEW)
        cached = deepcopy(expected)
        cached_digest = digest(cached)
        checkpoint = self.j.replay()["checkpoint"]
        n = 100
        start = perf_counter_ns()
        for _ in range(n):
            full = hook(OLD, NEW)
        recompute_ns = perf_counter_ns() - start
        start = perf_counter_ns()
        for _ in range(n):
            state = self.j.replay(checkpoint)
            if state["current"] != NEW or digest(cached) != cached_digest:
                raise AssertionError("cache invalid")
            result = deepcopy(cached)
        validation_ns = perf_counter_ns() - start
        self.assertEqual(full, result)
        print("E4_COST", json.dumps({"iterations": n, "recompute_ns": recompute_ns,
              "validation_replay_copy_ns": validation_ns, "human_effort": "UNKNOWN",
              "initial_receipt_build_cost": "NOT_MEASURED",
              "fresh_source_acquisition_cost": "NOT_MEASURED"}, sort_keys=True))

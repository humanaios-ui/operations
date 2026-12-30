"""E6: bounded, advisory cost-based selection; no production selector.

Retain E5 local lifecycle, content-addressed dependencies and signed fixtures.
Compare native cheap source projection to a deliberately CPU-heavy deterministic
synthetic operation. Both arms satisfy identical local evidence requirements.
Independent administrative custody, live origin, full dependency closure, and
human benefit remain unknown. No advanced proof system or new infrastructure.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import secrets
from statistics import median
from time import perf_counter_ns
import tempfile
import unittest

from test_scvc_receipt_lifecycle_e4 import Journal, event, digest, OLD, NEW
from test_scvc_receipt_lifecycle_e5 import (
    NOW, MAX_AGE, OLD_COMMIT, NEW_COMMIT, accept, delivery, atomic, read,
    signed, check, checkpoint, anchored_replay, manifest, receipt, reuse,
)
from resource_miner import document_source_reflex as dsr
from test_scvc_receipt_lifecycle_e4 import report

REQUIRED = {"scope_permitted", "source_current", "source_warranted",
            "dependencies_bound", "equivalence_established", "no_conflict"}


def select_method(evidence, *, cache_valid, recompute_permitted, full_cost, reuse_cost):
    """Pure advisory rule over explicit caller-supplied bounded evidence.

    Does not authenticate inputs, execute operations, or grant authority.
    Costs are comparable observed batch nanoseconds or None.
    Reuse requires positively established lower cost. Ties default to recompute.
    """
    action, reason = "HOLD", "EVIDENCE_OR_SCOPE_UNKNOWN"
    if (isinstance(evidence, dict) and set(evidence) == REQUIRED
            and all(evidence[k] is True for k in REQUIRED)):
        if type(cache_valid) is not bool or type(recompute_permitted) is not bool:
            reason = "INVALID_CONTROL_STATE"
        elif not recompute_permitted:
            # A cheaper cached output cannot bypass a withheld operation scope.
            reason = "OPERATION_NOT_PERMITTED"
        elif (cache_valid and type(full_cost) is int and type(reuse_cost) is int
              and full_cost > 0 and 0 <= reuse_cost < full_cost):
            action, reason = "REUSE", "LOWER_MEASURED_COST"
        else:
            action, reason = "RECOMPUTE", "NO_WARRANTED_REUSE_ADVANTAGE"
    return {"selection": action, "reason": reason, "authority_effect": "NONE",
            "execution": "DISABLED", "progress": "UNVERIFIED"}


def facts():
    return dict.fromkeys(REQUIRED, True)


def compute(snapshot, kind):
    result = dsr.project_report(snapshot["report"])
    if kind == "cheap":
        return result
    if kind != "expensive":
        raise ValueError("unknown operation")
    # Fixed input, fixed iteration count; intentionally costly synthetic
    # deterministic workload, not representative of AI inference or FLTA.
    material = json.dumps(snapshot["report"], sort_keys=True,
                          separators=(",", ":")).encode()
    proof = hashlib.pbkdf2_hmac("sha256", material, b"E6-fixture", 40000).hex()
    return {"projection": result, "synthetic_digest": proof}


class E6Tests(unittest.TestCase):
    def test_selector_expected_decisions(self):
        for valid, permitted, full, cached, expected in (
            (True, True, 100, 20, "REUSE"),
            (True, True, 20, 100, "RECOMPUTE"),
            (True, True, 20, 20, "RECOMPUTE"),
            (False, True, 100, 20, "RECOMPUTE"),
            (True, True, None, 20, "RECOMPUTE"),
            (True, True, 100, None, "RECOMPUTE"),
            (True, True, True, 0, "RECOMPUTE"),
            (True, True, 100, -1, "RECOMPUTE"),
            (True, False, 100, 20, "HOLD"),
            (True, 1, 100, 20, "HOLD"),
        ):
            with self.subTest(expected=expected, full=full, cached=cached):
                out = select_method(facts(), cache_valid=valid,
                                    recompute_permitted=permitted, full_cost=full,
                                    reuse_cost=cached)
                self.assertEqual(out["selection"], expected)
                self.assertEqual(out["authority_effect"], "NONE")
                self.assertEqual(out["execution"], "DISABLED")
                self.assertEqual(out["progress"], "UNVERIFIED")

    def test_each_missing_false_or_nonboolean_evidence_holds(self):
        for field in REQUIRED:
            for bad in (False, None, 1, "true"):
                data = facts()
                data[field] = bad
                self.assertEqual(select_method(data, cache_valid=True,
                    recompute_permitted=True, full_cost=100, reuse_cost=1)["selection"], "HOLD")
            data = facts()
            del data[field]
            self.assertEqual(select_method(data, cache_valid=True,
                recompute_permitted=True, full_cost=100, reuse_cost=1)["selection"], "HOLD")

    def test_stale_cache_is_not_stale_source(self):
        key = secrets.token_bytes(32)
        snapshot = {"report": report(OLD, NEW), "revision": NEW_COMMIT,
                    "checkpoint": [1, "synthetic"], "valid_from": NOW,
                    "valid_until": NOW+MAX_AGE, "operation": "cheap"}
        code = manifest()
        code["E6-test"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        cached = receipt(key, snapshot, code, compute(snapshot, "cheap"))
        changed = dict(snapshot, revision=OLD_COMMIT)
        with self.assertRaises(ValueError):
            reuse(key, cached, changed, code)
        self.assertEqual(select_method(facts(), cache_valid=False,
            recompute_permitted=True, full_cost=100, reuse_cost=1)["selection"], "RECOMPUTE")
        with self.assertRaises(ValueError):
            reuse(key, cached, snapshot, code, now=NOW+MAX_AGE)
        unavailable = dict(facts(), source_current=False)
        self.assertEqual(select_method(unavailable, cache_valid=False,
            recompute_permitted=True, full_cost=100, reuse_cost=1)["selection"], "HOLD")

    def test_matched_cost_selection(self):
        key, witness = secrets.token_bytes(32), secrets.token_bytes(32)
        first = event(1, OLD, NEW)
        second = event(2, NEW, OLD, digest(first))
        def snapshot(kind, index):
            rows = [(OLD, OLD, OLD_COMMIT, [0, None]),
                    (OLD, NEW, NEW_COMMIT, [1, digest(first)]),
                    (OLD, OLD, OLD_COMMIT, [2, digest(second)])]
            before, after, rev, anchor = rows[index]
            return {"report": report(before, after), "revision": rev,
                    "checkpoint": anchor, "valid_from": NOW,
                    "valid_until": NOW+MAX_AGE, "operation": kind}

        def arm(kind, caching, count):
            outputs, hits, computations = [], 0, 0
            start = perf_counter_ns()
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                journal = Journal(root / "events.db")
                source_path, anchor_path, cache_path = (
                    root / "source.json", root / "anchor.json", root / "cache.json")
                try:
                    for i in range(3):
                        if i:
                            ev = (first, second)[i-1]
                            accept(journal, key, delivery(key, ev), NOW)
                        atomic(source_path, signed(witness, snapshot(kind, i)))
                        atomic(anchor_path, checkpoint(witness, journal))
                        for _ in range(count):
                            current = check(witness, read(source_path))
                            state = anchored_replay(witness, journal, read(anchor_path))
                            if (list(state["checkpoint"]) != current["checkpoint"]
                                    or state["current"] != current["report"]["sources"][0]["after_oid"]
                                    or not current["valid_from"] <= NOW < current["valid_until"]):
                                raise ValueError("source or checkpoint mismatch")
                            code = manifest()
                            code["E6-test"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
                            value = None
                            if caching and cache_path.exists():
                                try:
                                    value = reuse(key, read(cache_path), current, code)
                                    hits += 1
                                except ValueError:
                                    pass
                            if value is None:
                                value = compute(current, kind)
                                computations += 1
                                if caching:
                                    atomic(cache_path, receipt(key, current, code, value))
                                    value = reuse(key, read(cache_path), current, code)
                            outputs.append(value)
                finally:
                    journal.close()
            elapsed = perf_counter_ns() - start
            return {"ns": elapsed, "hits": hits, "recomputations": computations}, outputs

        results = {}
        for kind, count in (("cheap", 12), ("expensive", 6)):
            expected = [compute(snapshot(kind, i), kind)
                        for i in range(3) for _ in range(count)]
            samples = []
            for order in ((False, True), (True, False), (False, True)):
                sample = {}
                for caching in order:
                    metrics, output = arm(kind, caching, count)
                    self.assertEqual(output, expected)
                    self.assertEqual(metrics["recomputations"], 3 if caching else count*3)
                    self.assertEqual(metrics["hits"], count*3-3 if caching else 0)
                    sample["reuse" if caching else "full"] = metrics
                samples.append(sample)
            full = int(median(s["full"]["ns"] for s in samples))
            cached = int(median(s["reuse"]["ns"] for s in samples))
            # Conservative: reuse requires every paired sample to favor it.
            favorable = all(s["reuse"]["ns"] < s["full"]["ns"] for s in samples)
            chosen = select_method(facts(), cache_valid=True, recompute_permitted=True,
                                   full_cost=full if favorable else None,
                                   reuse_cost=cached if favorable else None)
            self.assertEqual(chosen["selection"], "REUSE" if favorable else "RECOMPUTE")
            results[kind] = {"requests_per_arm": count*3, "samples": samples,
                             "median_full_ns": full, "median_reuse_ns": cached,
                             "all_pairs_favor_reuse": favorable, "decision": chosen}
        print("E6_COST", json.dumps(results, sort_keys=True))
        # Cost conclusions are observed, not enforced by timing-dependent CI.
        # Explicit missing-evidence HOLD is independently tested above.

"""E3: test-only SCVC receipt invalidation and dependency replay (#677/#923).

Actual public connector observations, not signed source attestations:
FLTA #9 (id 6712051871, updated 2026-12-04T18:34:21Z) still declares
execution tracking under #1 (id 6635604195, updated 2026-12-01T03:29:46Z).
Issue change, access and alternative support are synthetic. The IBI workflow
revision pair was actually fetched at exact commits (see #677 experiment
record). No provider access, live writes, graph mutation or promotion.
SCVC is called unmodified; dependency index is an offline test specimen,
not a native receipt lifecycle or accepted production interface.
"""
from collections import defaultdict
from copy import deepcopy
import hashlib
from pathlib import Path
import runpy
import unittest

from test_on_track_native_e2 import native_report, progress, reflex

ROOT = Path(__file__).resolve().parents[3]
SCVC_PATH = ROOT / "tools/state_continuity_verification_v0_1.py"
SCVC_BLOB = "971e27ed5b28f8bb859797bf43271a3233df2cb8"
CONTRACT = "0d6fec753d77ab30cdad658258750839bcc8ec3a"
OLD = "340af10379fdc663931ea410c2187f86a8efb59d"
NEW = "186df30eb888cfaae09a5097965b80988c050891"
OLD_BLOB = "3e431eafb7d438ff9ca74ab6005a9250651630a0"
NEW_BLOB = "b9e66cf91bbd8603ddbdde9b7b83b651ec4a213e"
# Public source snapshots: inert strings; never execute workflow content.
OLD_CONTENT = "name: IBI review candidate replay\non:\n  push:\n    branches: [research/ibi-persistence-e0-20261205]\n    paths: ['.github/workflows/ibi-review-replay.yml', 'research/ibi/**', 'review/worker.mjs', 'review/worker.test.mjs']\npermissions:\n  contents: read\njobs:\n  replay:\n    runs-on: ubuntu-24.04\n    timeout-minutes: 5\n    steps:\n      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683\n        with:\n          persist-credentials: false\n      - uses: actions/setup-node@v4\n        with:\n          node-version: '22.23.5'\n      - run: node --test review/worker.test.mjs research/ibi/desk.test.mjs research/ibi/gap-map.test.mjs research/ibi/resource-market.test.mjs\n\n# Replay the expanded field-desk and linked-report route tests.\n\n# Final source and resource precedent reconciliation replay.\n\n# E1 aggregate evidence and route replay.\n\n# Public resource and Path B replay.\n"
NEW_CONTENT = "name: IBI review candidate replay\non:\n  push:\n    branches: [research/ibi-persistence-e0-20261205]\n    paths: ['.github/workflows/ibi-review-replay.yml', 'research/ibi/**', 'review/worker.mjs', 'review/worker.test.mjs']\npermissions:\n  contents: read\njobs:\n  replay:\n    runs-on: ubuntu-24.04\n    timeout-minutes: 5\n    steps:\n      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683\n        with:\n          persist-credentials: false\n      - uses: actions/setup-node@v4\n        with:\n          node-version: '22.23.5'\n      - name: Replay existing IBI tests and record machine effort\n        shell: bash\n        run: |\n          # Preserve the exact test set, exit status and read-only permissions.\n          # Only fixed numeric TAP counters enter the receipt; no raw diagnostics.\n          set -euo pipefail\n          tap=$(mktemp)\n          trap 'rm -f \"$tap\"' EXIT\n          status=0\n          node --test review/worker.test.mjs research/ibi/desk.test.mjs research/ibi/gap-map.test.mjs research/ibi/resource-market.test.mjs | tee \"$tap\" || status=$?\n          metric() {\n            awk -v key=\"$1\" -v kind=\"$2\" '\n              $1 == \"#\" && $2 == key && NF == 3 {\n                if ((kind == \"integer\" && $3 ~ /^[0-9]+$/) ||\n                    (kind == \"decimal\" && $3 ~ /^[0-9]+([.][0-9]+)?$/)) {\n                  value=$3; n++\n                }\n              }\n              END { if (n == 1) print value; else print \"UNKNOWN\" }\n            ' \"$tap\"\n          }\n          {\n            printf '## IBI replay — development burden observation\\n\\n'\n            printf '| Measure | Value |\\n|---|---|\\n'\n            printf '| Exact workflow head | %s |\\n' \"$GITHUB_SHA\"\n            printf '| Node runtime | %s |\\n' \"$(node --version)\"\n            printf '| Test process exit | %s |\\n' \"$status\"\n            printf '| Tests | %s |\\n' \"$(metric tests integer)\"\n            printf '| Passed | %s |\\n' \"$(metric pass integer)\"\n            printf '| Failed | %s |\\n' \"$(metric fail integer)\"\n            printf '| Skipped | %s |\\n' \"$(metric skipped integer)\"\n            printf '| Test harness duration (ms; machine only) | %s |\\n' \"$(metric duration_ms decimal)\"\n            printf '| Operator/reviewer/support active effort | UNKNOWN |\\n'\n            printf '| Maintenance and rework effort | UNKNOWN |\\n'\n            printf '| Net burden reduction / human benefit | UNKNOWN |\\n'\n            printf '\\nObservation only. No authority effect, automatic dispatch, or release acceptance. Compare the same test scope; machine duration is not human time.\\n'\n          } >> \"$GITHUB_STEP_SUMMARY\"\n          exit \"$status\"\n\n# Replay the expanded field-desk and linked-report route tests.\n\n# Final source and resource precedent reconciliation replay.\n\n# E1 aggregate evidence and route replay.\n\n# Public resource and Path B replay.\n"
SYN = {"child": "a"*40, "root": "b"*40, "alt": "c"*40, "other": "d"*40}
BOUND = {"SOURCE_BINDING_NOT_PROOF", "INDEPENDENT_RECONSTRUCTION_NOT_EXECUTED"}
DEPS = {
    "relation": (("child", "root"), ("alt", "root")),
    "relation_review": (("relation",),),
    "workflow": (("workflow_source",),),
    "workflow_review": (("workflow",),),
    "unrelated": (("other",),),
}


def load_scvc():
    data = SCVC_PATH.read_bytes()
    if hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() != SCVC_BLOB:
        raise AssertionError("SCVC source differs from pinned blob")
    return runpy.run_path(str(SCVC_PATH))["assess_hlks_session"]


def binding(name, pin, current=None, revoked=False, correction=False, contested=False):
    """Minimal synthetic VLR-shaped input, not full VLR schema validation.
    Real file commit pins only for workflow_source. Issue pins synthetic.
    """
    source, entity, event = "source:" + name, "entity:" + name, "obs:" + name
    vlr = {
        "schema_version": "humanaios.validated_learning_record.v1",
        "authority_effect": "NONE", "can_authorize": False,
        "source_commit": pin,
        "source_refs": [{"source_id": source, "source_commit": pin}],
        "observation_refs": [{"source_id": source, "observation_id": event}],
        "privacy_scope": {"owner_domain": "operations", "allowed_domains": ["operations"],
                          "purpose": "research", "data_classes": ["PUBLIC"],
                          "retention_until": "2026-12-31T00:00:00Z"},
        "revocation": {"state": "REVOKED" if revoked else "ACTIVE"},
        "validity_window": {"valid_from": "2026-12-01T00:00:00Z",
                            "expires_at": "2026-12-31T00:00:00Z"},
        "applicability": {"contract_refs": [{"commit": CONTRACT}]},
        "retrieval": {"state": "ELIGIBLE", "eligible_domains": ["operations"]},
    }
    graph = {
        "graph_id": "humanaios-cross-chat-longitudinal-evidence-graph",
        "status": "DERIVED_NON_CANONICAL",
        "sources": [{"id": source, "authority_effect": "NONE"}],
        "entities": [{"id": entity, "source_refs": [source], "hydration_state": "CONTESTED" if contested else "SOURCE_OBSERVED"}],
        "assertions": [],
        "events": [{"id": event, "entity_ref": entity, "source_ref": source,
                    "type": "hydration_observation", "authority_effect": "NONE"}],
    }
    if correction:
        graph["events"].append({"id": "correction:" + name, "entity_ref": entity,
                                "source_ref": source, "type": "correction",
                                "authority_effect": "NONE"})
    request = {"domain": "operations", "purpose": "research",
               "at": "2026-12-06T12:00:00Z", "source_commit": current or pin,
               "contract_commit": CONTRACT}
    return vlr, graph, entity, request


class Replay:
    """Finite acyclic dependency fixture; source reports retained separately.
    Only recompute explicit reverse dependencies. No authority-bearing output.
    """
    def __init__(self, assess, alternative=False):
        self.assess = assess
        self.history = defaultdict(list)
        self.source = {}
        self.claim = {}
        self.calls = []
        self.reverse = defaultdict(set)
        for claim, groups in DEPS.items():
            for group in groups:
                for dependency in group:
                    self.reverse[dependency].add(claim)
        for name, pin in {**SYN, "workflow_source": OLD}.items():
            if name == "alt" and not alternative:
                self.source[name] = "ABSENT"
            else:
                self.observe(name, pin)
        self.recompute(set(DEPS))

    def observe(self, name, pin, **kwargs):
        report = self.assess(*binding(name, pin, **kwargs))
        assert report["authority_effect"] == "NONE"
        assert report["authenticated"] is False
        assert report["can_authorize"] is False
        assert report["advisory_only"] is True
        self.history[name].append(deepcopy(report))
        # Structural binding only: candidate eligibility, NEVER source proof.
        reasons = set(report["reason_codes"])
        self.source[name] = (
            "BOUND_CANDIDATE" if report["status"] == "NOT_ESTABLISHED" and reasons == BOUND
            else "REVOKED" if report["status"] == "RECONSTRUCTION_DENIED"
            else "CONFLICT" if "UNRESOLVED_OR_CHAT_DERIVED_CLAIMS" in reasons
            else "REVIEW"
        )
        return report

    def recompute(self, affected):
        self.calls = []
        # DEPS is deliberately fixed in dependency order for this bounded test.
        for name, groups in DEPS.items():
            if name not in affected:
                continue
            values = [[self.source.get(dep, self.claim.get(dep, "MISSING"))
                       for dep in group] for group in groups]
            flat = [v for group in values for v in group]
            self.claim[name] = ("HOLD" if {"REVOKED", "CONFLICT"}.intersection(flat) else
                                "CANDIDATE" if any(all(v in ("BOUND_CANDIDATE", "CANDIDATE")
                                                       for v in group) for group in values)
                                else "HOLD")
            self.calls.append(name)

    def change(self, name, pin, **kwargs):
        if name not in self.source:
            raise ValueError("unknown source")
        report = self.observe(name, pin, **kwargs)
        impacted, frontier = set(), [name]
        while frontier:
            for claim in sorted(self.reverse.get(frontier.pop(), ())):
                if claim not in impacted:
                    impacted.add(claim)
                    frontier.append(claim)
        self.recompute(impacted)
        return report


class ScvcReceiptE3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assess = staticmethod(load_scvc())

    def test_actual_workflow_revision_invalidates_only_affected(self):
        # Connector observed different immutable Git file blobs at OLD and NEW.
        # No claim that commit pin alone proves content change in general.
        for content, expected in ((OLD_CONTENT, OLD_BLOB), (NEW_CONTENT, NEW_BLOB)):
            data = content.encode("utf-8")
            self.assertEqual(hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest(), expected)
        self.assertNotEqual(OLD_BLOB, NEW_BLOB)
        self.assertNotEqual(OLD_CONTENT, NEW_CONTENT)
        r = Replay(self.assess)
        old = deepcopy(r.history["workflow_source"][0])
        before = dict(r.claim)
        report = r.change("workflow_source", OLD, current=NEW)
        self.assertIn("SOURCE_COMMIT_MISMATCH", report["reason_codes"])
        self.assertEqual(r.calls, ["workflow", "workflow_review"])
        self.assertEqual(r.claim["workflow"], "HOLD")
        self.assertEqual(r.claim["workflow_review"], "HOLD")
        for name in ("relation", "relation_review", "unrelated"):
            self.assertEqual(r.claim[name], before[name])
        self.assertEqual(r.history["workflow_source"][0], old)
        self.assertEqual(len(r.history["workflow_source"]), 2)

    def test_synthetic_issue_change_and_transitive_review(self):
        r = Replay(self.assess)
        old = deepcopy(r.history["child"][0])
        report = r.change("child", SYN["child"], current="e"*40)
        self.assertIn("SOURCE_COMMIT_MISMATCH", report["reason_codes"])
        self.assertEqual(r.calls, ["relation", "relation_review"])
        self.assertEqual(r.claim["relation"], "HOLD")
        self.assertEqual(r.claim["relation_review"], "HOLD")
        self.assertEqual(r.claim["unrelated"], "CANDIDATE")
        self.assertEqual(r.history["child"][0], old)

    def test_independent_synthetic_support_retained(self):
        r = Replay(self.assess, alternative=True)
        alt = deepcopy(r.history["alt"])
        r.change("child", SYN["child"], current="e"*40)
        self.assertEqual(r.calls, ["relation", "relation_review"])
        self.assertEqual(r.claim["relation"], "CANDIDATE")
        self.assertEqual(r.history["alt"], alt)
        self.assertEqual(r.source["alt"], "BOUND_CANDIDATE")
        # Shared root is still required, alternative does not bypass it.
        r.change("root", SYN["root"], current="f"*40)
        self.assertEqual(r.claim["relation"], "HOLD")

    def test_revoked_source_does_not_silently_use_alternative(self):
        r = Replay(self.assess, alternative=True)
        report = r.change("child", SYN["child"], revoked=True)
        self.assertEqual(report["status"], "RECONSTRUCTION_DENIED")
        self.assertEqual(r.claim["relation"], "HOLD")
        self.assertEqual(r.claim["relation_review"], "HOLD")
        self.assertEqual(r.source["alt"], "BOUND_CANDIDATE")

    def test_contested_source_holds_even_with_independent_support(self):
        r = Replay(self.assess, alternative=True)
        alt = deepcopy(r.history["alt"])
        report = r.change("child", SYN["child"], contested=True)
        self.assertIn("UNRESOLVED_OR_CHAT_DERIVED_CLAIMS", report["reason_codes"])
        self.assertEqual(r.claim["relation"], "HOLD")
        self.assertEqual(r.claim["relation_review"], "HOLD")
        self.assertEqual(r.history["alt"], alt)
        self.assertEqual(r.calls, ["relation", "relation_review"])

    def test_correction_requires_review_not_historical_erasure(self):
        r = Replay(self.assess)
        old = deepcopy(r.history["child"][0])
        report = r.change("child", SYN["child"], correction=True)
        self.assertIn("CORRECTION_REPLAY_REQUIRED", report["reason_codes"])
        self.assertEqual(r.claim["relation"], "HOLD")
        self.assertEqual(r.history["child"][0], old)

    def test_scvc_never_promotes_and_native_scope_stays_closed(self):
        r = Replay(self.assess)
        report = r.change("workflow_source", OLD, current=NEW)
        self.assertEqual(report["status"], "NOT_ESTABLISHED")
        self.assertFalse(report["authenticated"])
        self.assertFalse(report["can_authorize"])
        self.assertEqual(report["authority_effect"], "NONE")
        with self.assertRaises(ValueError):
            reflex.build_report([], repo="humanaios-ui/findlocaltattooartists")
        view = progress.projection(native_report(), None)
        self.assertEqual(view["overall"], "UNVERIFIED")
        self.assertEqual(view["human_user_outcome"], "UNVERIFIED")
        self.assertFalse(view["merge_authority"])
        self.assertFalse(view["deployment_authority"])
        # No foreign claim mapped into native progress; no new route enabled.
        self.assertTrue(all("humanaios-ui/operations/" in row["url"]
                            for row in view["linked_work"]))

    def test_unrelated_source_not_recomputed_on_issue_change(self):
        r = Replay(self.assess)
        before = deepcopy(r.history["other"])
        r.change("child", SYN["child"], correction=True)
        self.assertNotIn("unrelated", r.calls)
        self.assertEqual(r.history["other"], before)
        self.assertEqual(r.claim["unrelated"], "CANDIDATE")

    def test_unknown_source_rejected(self):
        r = Replay(self.assess)
        prior = dict(r.claim)
        with self.assertRaises(ValueError):
            r.change("unknown", "a"*40)
        self.assertEqual(r.claim, prior)

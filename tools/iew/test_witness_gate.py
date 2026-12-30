import hashlib
import unittest
from tools.iew.witness_gate import classify_evidence, digest

SOURCE = digest(b"source at pinned ref")
INPUT = digest(b"fixed input")
OBSERVED = {"source_sha256": SOURCE, "input_sha256": INPUT,
            "stdout_sha256": digest(b"ACTUAL"), "exit_code": 0}

class WitnessGateAttacks(unittest.TestCase):
    def verify(self, receipt, obs=None, trusted=True):
        return classify_evidence(receipt, observed=obs, trusted_context=trusted,
                                 expected_source_sha256=SOURCE, expected_input_sha256=INPUT)

    def test_read_only_file_access_fake_print_rejected(self):
        self.assertEqual(self.verify({"stdout":"FAKE", "exit_code":0}, OBSERVED)["reason"], "OUTCOME_MISMATCH")

    def test_import_then_print_fake_rejected(self):
        self.assertEqual(self.verify({"stdout":"FAKE", "exit_code":0}, OBSERVED)["result"], "BLOCKED")

    def test_forged_sha256_append_rejected_without_witness(self):
        forged = {"stdout":"FAKE", "exit_code":0, "prev_hash":"0"*64}
        forged["chain_hash"] = digest(str(forged).encode())
        self.assertEqual(self.verify(forged, None)["reason"], "NO_INDEPENDENT_WITNESS")

    def test_self_declared_witness_not_trusted(self):
        claim = {"stdout":"ACTUAL", "exit_code":0, "trusted_context":True}
        self.assertEqual(self.verify(claim, OBSERVED, trusted=False)["result"], "BLOCKED")

    def test_pinned_source_mismatch(self):
        self.assertEqual(self.verify({"stdout":"ACTUAL", "exit_code":0},
                                     {**OBSERVED, "source_sha256":"0"*64})["result"], "BLOCKED")

    def test_pinned_input_mismatch(self):
        self.assertEqual(self.verify({"stdout":"ACTUAL", "exit_code":0},
                                     {**OBSERVED, "input_sha256":"0"*64})["result"], "BLOCKED")

    def test_malformed_stdout_digest_blocked(self):
        for value in (None, 42, b"0" * 64, "", "0" * 63, "0" * 65,
                      "g" * 64, "é" * 64, "0" * 63 + "\n"):
            with self.subTest(stdout_sha256=value):
                got = self.verify({"stdout": "ACTUAL", "exit_code": 0},
                                  {**OBSERVED, "stdout_sha256": value})
                self.assertEqual(got["result"], "BLOCKED")
                self.assertEqual(got["reason"], "WITNESS_FIELDS_INVALID")

    def test_matching_observed_bytes_still_not_authorization(self):
        got = self.verify({"stdout":"ACTUAL", "exit_code":0}, OBSERVED)
        self.assertEqual(got["result"], "OUTCOME_MATCH")
        self.assertEqual(got["admission_effect"], "NONE")
        self.assertFalse(got["independently_attested"])

    def test_signed_or_verified_labels_are_inert(self):
        self.assertEqual(self.verify({"stdout":"FAKE", "exit_code":0,
                        "status":"VERIFIED_EXECUTED", "signature":"claim"}, OBSERVED)["result"], "BLOCKED")


class CoordinatorReadbackTests(unittest.TestCase):
    """Bounded offline contract. Real Coordinator replay, synthetic API records."""

    def setUp(self):
        import copy
        import json
        import sys
        from pathlib import Path
        from tools import decision_relay
        from tools.iew.witness_gate import verify_coordinator_readback
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        try:
            import repository_coordinator_state_v1_1 as coordinator
        finally:
            sys.path.pop(0)
        self.copy = copy.deepcopy
        self.coordinator = coordinator
        self.relay = decision_relay.read_coordinator_admission
        self.verify = verify_coordinator_readback
        repo, number, head, state, policy = "humanaios-ui/operations", 999991, "a"*40, "b"*40, "c"*40
        self.pins = dict(repository=repo, pr_number=number, expected_head=head,
                         state_sha=state, policy_sha=policy, coordinator=coordinator)
        timestamp = "2026-01-01T00:00:00Z"
        locator = f"github:{repo}:pull:{number}:comment:11"
        text = f"/coordinator admit {head}"
        ev = coordinator.make_event(decision="ADMIT", subject_kind="PULL_REQUEST", subject_number=number,
                    objective_issue_number=None, admission_scope=f"subject:PULL_REQUEST#{number}",
                    command_ref_value="RCC-GITHUB-COMMENT-11", source_locator=locator, actor="fixture",
                    evidence=[f"pr-head:{head}", f"authenticated PR command {text!r} by @fixture", locator],
                    recorded_at=timestamp, source_policy_sha=policy, supersedes_event_id=None,
                    sequence=1, previous_event_hash=None)
        ledger = coordinator.canonical_json(ev) + "\n"
        url = f"https://api.github.com/repos/{repo}/issues/{number}"
        fields = {"Command ID":"11", "Decision":"ADMIT", "Status":"STATE_EVENT_COMMITTED",
                  "Reason":"EVENT_APPENDED", "Bound PR head":head, "Previous state SHA":"d"*40,
                  "New state SHA":state, "Authority effect":"ADMISSION_ROUTING_ONLY", "Merge authority":"false"}
        body = "<!-- repository-coordinator:pr-command -->\n" + "\n".join(f"- {k}: {chr(96)}{v}{chr(96)}" for k,v in fields.items())
        self.snap = dict(repo=repo, pr_number=number, state_sha=state, policy_sha=policy,
                        pr=dict(number=number, state="open", merged=False, draft=False,
                                head=dict(sha=head, repo=dict(full_name=repo)), base=dict(repo=dict(full_name=repo))),
                        policy={"state":{"authorized_mutators":["fixture"]}},
                        ledger_text=ledger, projection=coordinator.replay_events([ev], ledger_text=ledger),
                        command=dict(id=11, body=text, user=dict(login="fixture",type="User"), issue_url=url,
                                     created_at=timestamp, updated_at=timestamp, performed_via_github_app={"slug":"fixture-app"}),
                        receipt=dict(id=12, body=body, user=dict(login="github-actions[bot]",type="Bot"),issue_url=url,
                                     created_at=timestamp, updated_at=timestamp, performed_via_github_app={"slug":"github-actions"}))

    def test_exact_readback_and_witness_no_authority(self):
        claim = self.relay(self.snap, **self.pins)
        self.assertEqual(claim["result"], "ADMISSION_READBACK_MATCH", claim)
        self.assertEqual(claim["command_origin"], "APP_MEDIATED")
        got = self.verify(claim, self.copy(self.snap), **self.pins)
        self.assertEqual(got["result"], "READBACK_MATCH", got)
        for k in ("worker_assignment_allowed", "merge_authority", "human_approval_verified", "independently_attested"):
            self.assertFalse(got[k])
        self.assertEqual(got["authority_effect"], "NONE")

    def test_changed_head_state_policy_and_pr_scope(self):
        for field, value in (("state_sha","e"*40),("policy_sha","e"*40),("repo","fixture/other")):
            with self.subTest(field=field):
                s = self.copy(self.snap)
                s[field] = value
                self.assertEqual(self.relay(s, **self.pins)["result"], "BLOCKED")
        for key,value in (("sha","e"*40),("repo",{"full_name":"fixture/other"})):
            s = self.copy(self.snap)
            s["pr"]["head"][key] = value
            self.assertEqual(self.relay(s, **self.pins)["result"], "BLOCKED")
        for key,value in (("state","closed"),("draft",True),("merged",True)):
            s = self.copy(self.snap)
            s["pr"][key] = value
            self.assertEqual(self.relay(s, **self.pins)["result"], "BLOCKED")

    def test_changed_projection_or_ledger(self):
        s = self.copy(self.snap)
        s["projection"]["active_admissions"].clear()
        self.assertEqual(self.relay(s, **self.pins)["reason"], "PROJECTION_MISMATCH")
        s = self.copy(self.snap)
        s["ledger_text"] = s["ledger_text"].replace('"actor":"fixture"', '"actor":"other"')
        self.assertEqual(self.relay(s, **self.pins)["result"], "BLOCKED")

    def test_revoked_admission(self):
        s = self.copy(self.snap)
        c = self.coordinator
        ev = c.parse_ledger(s["ledger_text"])[0]
        rev = c.make_event(decision="REVOKE", subject_kind="PULL_REQUEST", subject_number=999991,
                           objective_issue_number=None, admission_scope="subject:PULL_REQUEST#999991",
                           command_ref_value="RCC-GITHUB-COMMENT-13", source_locator="fixture",
                           actor="fixture", evidence=["fixture"], recorded_at=ev["recorded_at"],
                           source_policy_sha=self.pins["policy_sha"], supersedes_event_id=ev["event_id"],
                           sequence=2, previous_event_hash=ev["event_hash"])
        s["ledger_text"] += c.canonical_json(rev) + "\n"
        s["projection"] = c.replay_events([ev,rev],ledger_text=s["ledger_text"])
        self.assertEqual(self.relay(s, **self.pins)["reason"], "NO_EXACT_ACTIVE_ADMISSION")

    def test_receipt_and_command_mismatches(self):
        for field,key,value in (("receipt","body","not a receipt"),("receipt","user",{"login":"fixture","type":"User"}),
                                ("receipt","performed_via_github_app",None),("command","body","/coordinator admit"),
                                ("command","updated_at","2026-01-02T00:00:00Z"),("command","issue_url","wrong")):
            with self.subTest(field=field,key=key):
                s = self.copy(self.snap)
                s[field][key] = value
                self.assertEqual(self.relay(s, **self.pins)["result"], "BLOCKED")

    def test_forged_relay_and_changed_witness_snapshot(self):
        claim = self.relay(self.snap, **self.pins)
        self.assertEqual(claim["result"], "ADMISSION_READBACK_MATCH")
        forged = dict(claim, worker_assignment_allowed=True)
        self.assertEqual(self.verify(forged, self.snap, **self.pins)["result"], "BLOCKED")
        changed = self.copy(self.snap)
        changed["pr"]["head"]["sha"] = "f"*40
        self.assertEqual(self.verify(claim, changed, **self.pins)["result"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()

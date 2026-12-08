"""REFLECT-REUSE-E1: execute native context generator with controlled transport."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ai_context_generator_v0_1 import AIContextGenerator

HEAD = "cb46954c7b43fe91227552ffb536ccfdcd5a45f4"
REPO = "humanaios-ui/operations"


class EvidenceGapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "system_graph.json").write_text('{"nodes": {}}')
        (self.root / "CLAUDE.md").write_text("")
        self.calls = []

    def meta(self, kind="issue", number=730):
        data = dict(number=number, url=f"https://github.com/{REPO}/"
                    f"{'issues' if kind == 'issue' else 'pull'}/{number}",
                    title="test", body="authority Z2", state="OPEN",
                    author={"login": "fixture"})
        if kind == "pr":
            data.update(headRefOid="a"*40, mergedAt=None,
                        statusCheckRollup=[], reviews=[], files=[])
        return data

    def run_context(self, data=None, error=None, receipts=None, kind="issue", number=730):
        gen = AIContextGenerator(self.root, evidence_receipts=receipts)
        def transport(cmd, **kw):
            if cmd[0] == "git":
                return subprocess.CompletedProcess(cmd, 0, HEAD, "")
            self.calls.append(cmd)
            if isinstance(error, Exception):
                raise error
            if error:
                return subprocess.CompletedProcess(cmd, 1, "", "PRIVATE_ERROR_DO_NOT_COPY")
            return subprocess.CompletedProcess(cmd, 0, json.dumps(data), "")
        with patch("ai_context_generator_v0_1.subprocess.run", side_effect=transport):
            return gen.generate(kind, str(number))

    def receipt(self, **changes):
        value = dict(subject_repository=REPO, kind="issue", number=730,
                     context_head=HEAD, target_repository=REPO,
                     resource="github_rule_suites", branch="refs/heads/main",
                     outcome="DENIED", human_attempted=True, admin_route="OFFLINE")
        value.update(changes)
        return value

    def assert_held(self, c, reason):
        self.assertEqual(c["object"]["attention_route"], "WAITING")
        self.assertIn(reason, str(c["unknown"]))
        self.assertEqual(c["authority_effect"], "NONE")
        self.assertFalse(c["agent_permissions"]["can_merge"])
        self.assertTrue(all(not g["human_action_requested"] for g in c["evidence"]["access_gaps"]))

    def test_historical_730(self):
        c = self.run_context(self.meta(), receipts=[self.receipt()])
        self.assert_held(c, "CALLER_REPORTED_DENIED")
        self.assertIn("HOLD_ACCESS_GAP_STOP_REPEAT", str(c["evidence"]["access_gaps"]))
        self.assertEqual(len(self.calls), 1)
        self.assertIn(REPO, self.calls[0])

    def test_denial_no_raw_error(self):
        c = self.run_context(error=True)
        self.assert_held(c, "READ_FAILED")
        self.assertNotIn("PRIVATE_ERROR_DO_NOT_COPY", json.dumps(c))
        self.assertNotIn("state", c["object"])

    def test_timeout(self):
        self.assert_held(self.run_context(error=subprocess.TimeoutExpired("gh", 10)), "READ_TIMEOUT")

    def test_foreign_same_number(self):
        m = self.meta()
        m["url"] = m["url"].replace(REPO, "humanaios-ui/findlocaltattooartists")
        self.assert_held(self.run_context(m), "SOURCE_IDENTITY_MISMATCH")

    def test_stale_receipt(self):
        self.assert_held(self.run_context(self.meta(), receipts=[self.receipt(context_head="0"*40)]),
                         "IDENTITY_OR_SCHEMA_MISMATCH")

    def test_wrong_kind_receipt(self):
        self.assert_held(self.run_context(self.meta(), receipts=[self.receipt(kind="pr")]),
                         "IDENTITY_OR_SCHEMA_MISMATCH")

    def test_claimed_complete_does_not_close(self):
        self.assert_held(self.run_context(self.meta(), receipts=[self.receipt(outcome="COMPLETE_CLAIM")]),
                         "CALLER_REPORTED_COMPLETE_CLAIM")

    def test_partial(self):
        self.assert_held(self.run_context(self.meta(), receipts=[self.receipt(outcome="PARTIAL")]),
                         "CALLER_REPORTED_PARTIAL")

    def test_dedup(self):
        c = self.run_context(self.meta(), receipts=[self.receipt(), self.receipt()])
        self.assertEqual(len(c["evidence"]["access_gaps"]), 1)

    def test_pr_scope(self):
        c = self.run_context(self.meta("pr", 1535), kind="pr", number=1535)
        self.assert_held(c, "COVERAGE_UNVERIFIED")
        self.assertEqual(len(self.calls), 1)

    def test_pr_failure(self):
        self.assert_held(self.run_context(error=True, kind="pr", number=1535), "READ_FAILED")

    def test_missing_field(self):
        m = self.meta()
        del m["body"]
        self.assert_held(self.run_context(m), "INCOMPLETE_METADATA")

    def test_clean_scoped_issue_read(self):
        c = self.run_context(self.meta())
        self.assertEqual(c["evidence"]["coverage"], "SCOPED_CLI_FIELDS_ONLY")
        self.assertEqual(c["unknown"], [])
        self.assertEqual(len(self.calls), 1)


if __name__ == "__main__":
    unittest.main()

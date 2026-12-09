#!/usr/bin/env python3
"""
Tests for AI Context Generator v0.1

Smoke tests verify the generator produces valid output conforming to schema.
"""

import json
import subprocess
import unittest
import tempfile
from unittest.mock import patch
from pathlib import Path

# Add tools to path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from ai_context_generator_v0_1 import AIContextGenerator


def has_gh_cli():
    """Check if GitHub CLI is available and authenticated."""
    try:
        result = subprocess.run(["gh", "--version"], capture_output=True, timeout=5)
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


class TestAIContextGenerator(unittest.TestCase):
    """Test AI Context Generator."""

    @classmethod
    def setUpClass(cls):
        """Initialize generator."""
        # Derive repo root from test file location: tests/ -> tools/ -> repo root
        repo_root = Path(__file__).parent.parent.parent
        cls.generator = AIContextGenerator(repo_root)

    @unittest.skipUnless(has_gh_cli(), "GitHub CLI not available")
    def test_smoke_context_for_issue(self):
        """Test generating context for issue (smoke test)."""
        context = self.generator.context_for_issue(640)

        # Verify schema fields
        self.assertEqual(context["schema"], "humanaios.ai-context.v1")
        self.assertIn("repository", context)
        self.assertIn("head_sha", context)
        self.assertIn("timestamp", context)
        self.assertIn("object", context)
        self.assertIn("agent_permissions", context)
        self.assertIn("evidence", context)

    @unittest.skipUnless(has_gh_cli(), "GitHub CLI not available")
    def test_smoke_context_for_pr(self):
        """Test generating context for PR (smoke test)."""
        context = self.generator.context_for_pr(594)

        # Verify schema fields
        self.assertEqual(context["schema"], "humanaios.ai-context.v1")
        self.assertEqual(context["object"]["type"], "pull_request")
        self.assertEqual(context["object"]["id"], "594")

    def test_smoke_context_for_file(self):
        """Test generating context for file (smoke test)."""
        context = self.generator.context_for_file("REGISTERED.md")

        self.assertEqual(context["schema"], "humanaios.ai-context.v1")
        self.assertEqual(context["object"]["type"], "file")
        self.assertEqual(context["object"]["id"], "REGISTERED.md")

        # Canonical files should have restricted permissions
        self.assertEmpty(context["agent_permissions"]["can_edit_files"])

    def test_smoke_context_for_process(self):
        """Test generating context for process (smoke test)."""
        context = self.generator.context_for_process("Q")

        self.assertEqual(context["schema"], "humanaios.ai-context.v1")
        self.assertEqual(context["object"]["type"], "process")
        self.assertEqual(context["object"]["id"], "Q")

    def test_agent_permissions_z1(self):
        """Test Z1 agent permissions are correct."""
        perms = self.generator._get_agent_permissions()

        self.assertEqual(perms["zone"], "Z1")
        self.assertFalse(perms["can_merge"])
        self.assertIn("Z2", perms["requires_authority"])
        self.assertIn("z1-inbox/**", perms["can_edit_files"])
        self.assertIn("REGISTERED.md", perms["cannot_edit_files"])

    def test_file_classification(self):
        """Test file type classification."""
        self.assertEqual(self.generator._classify_file("REGISTERED.md"), "CANONICAL")
        self.assertEqual(self.generator._classify_file("CLAUDE.md"), "CANONICAL")
        self.assertEqual(self.generator._classify_file("tools/foo.py"), "IMPLEMENTATION")
        self.assertEqual(self.generator._classify_file("tools/tests/test_foo.py"), "TEST")
        self.assertEqual(self.generator._classify_file("docs/README.md"), "DOCUMENTATION")

    def test_canonical_files_not_editable(self):
        """Test canonical files cannot be edited by Z1."""
        context = self.generator.context_for_file("REGISTERED.md")
        self.assertEmpty(context["agent_permissions"]["can_edit_files"])

        context = self.generator.context_for_file("CLAUDE.md")
        self.assertEmpty(context["agent_permissions"]["can_edit_files"])

    @unittest.skipUnless(has_gh_cli(), "GitHub CLI not available")
    def test_output_is_valid_json(self):
        """Test output is valid JSON."""
        context = self.generator.generate("issue", "640")
        json_str = json.dumps(context)
        parsed = json.loads(json_str)

        self.assertEqual(parsed["schema"], "humanaios.ai-context.v1")

    def assertEmpty(self, obj):
        """Assert object is empty (for brevity)."""
        self.assertEqual(len(obj), 0)


class TestAIContextSchema(unittest.TestCase):
    """Test schema validation."""

    def test_schema_file_exists(self):
        """Test schema file exists."""
        schema_path = Path.cwd() / "schemas" / "ai_context_v1.schema.json"
        self.assertTrue(schema_path.exists(), f"Schema not found at {schema_path}")

    def test_schema_is_valid_json(self):
        """Test schema is valid JSON."""
        schema_path = Path.cwd() / "schemas" / "ai_context_v1.schema.json"
        with open(schema_path) as f:
            schema = json.load(f)

        self.assertIn("$schema", schema)
        self.assertIn("properties", schema)
        self.assertIn("required", schema)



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

    def test_conflicting_receipts(self):
        c = self.run_context(self.meta(), receipts=[
            self.receipt(), self.receipt(admin_route="AVAILABLE_CLAIM")])
        self.assert_held(c, "CONFLICTING_CALLER_RECEIPTS")
        self.assertTrue(all(g["next_permitted_action"] == "VERIFY_CONFLICTING_RECEIPTS"
                            for g in c["evidence"]["access_gaps"]))

    def test_pr_scope(self):
        c = self.run_context(self.meta("pr", 1535), kind="pr", number=1535)
        self.assert_held(c, "COVERAGE_UNVERIFIED")
        self.assertEqual(len(self.calls), 1)

    def test_pr_failure(self):
        self.assert_held(self.run_context(error=True, kind="pr", number=1535), "READ_FAILED")

    def test_pr_blockers_and_reviewers_are_distinct_reported_labels(self):
        data = self.meta("pr", 1535)
        data["statusCheckRollup"] = [
            {"conclusion": "FAILURE", "name": "build"},
            {"conclusion": "FAILURE", "context": "lint"},
            {"conclusion": "FAILURE"},
        ]
        data["reviews"] = [
            {"state": "CHANGES_REQUESTED", "author": {"login": "reviewer-one"}},
            {"state": "CHANGES_REQUESTED", "author": {"login": "example[bot]"}},
            {"state": "CHANGES_REQUESTED", "author": None},
        ]
        context = self.run_context(data, kind="pr", number=1535)
        current = context["current_state"]
        self.assertEqual([b["description"] for b in current["blocking_conditions"]], [
            "Reported check failure: build", "Reported check failure: lint", "Reported check failure",
        ])
        self.assertEqual([r["raised_by"] for r in current["open_challenges"]], [
            "reviewer-one", "example[bot]", "unknown",
        ])
        self.assert_held(context, "COVERAGE_UNVERIFIED")
        self.assertEqual(len(self.calls), 1)

    def test_missing_field(self):
        m = self.meta()
        del m["body"]
        self.assert_held(self.run_context(m), "INCOMPLETE_METADATA")

    def test_clean_scoped_issue_read(self):
        c = self.run_context(self.meta())
        self.assertEqual(c["evidence"]["coverage"], "SCOPED_CLI_FIELDS_ONLY")
        self.assertEqual(c["unknown"], [])
        self.assertEqual(len(self.calls), 1)



def run_smoke_tests():
    """Run smoke test suite."""
    print("🔥 AI Context Generator Smoke Tests\n")

    suite = unittest.TestLoader().loadTestsFromTestCase(TestAIContextGenerator)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    exit(run_smoke_tests())

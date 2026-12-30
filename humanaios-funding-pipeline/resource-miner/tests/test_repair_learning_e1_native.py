"""REPAIR-LEARNING-E1: actual PR90 evidence, offline native boundary replay.

No live calls, graph edits, governance, dispatch or prompt mutation.
Pass means the specified observation/counterexample was reproduced, not that
native closed-loop acceptance passed. Frozen source bytes from public GitHub.
"""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from resource_miner.document_source_reflex import project_report
from resource_miner.feedback_replay_1002 import replay

ROOT = Path(__file__).resolve().parents[3]
PACKET = json.loads("{\"repository\":\"humanaios-ui/lasting-light-ai\",\"base\":\"78b866bd781807a10b082d87426e78b18f296554\",\"head\":\"f45e016284c593d832243db3e0fae941335e75b6\",\"merge\":\"85c91a535899d1b8bf1e6a92390e1e1cf5019288\",\"path\":\".github/workflows/framework-audit.yml\",\"old_blob\":\"077672457aef9a55b64ef072008200710f049cc5\",\"new_blob\":\"9891fb3bd0255ad8efea76164c2a779396ce999b\",\"old_text\":\"# FDS: F3-GitHub | Purpose: GitHub Actions workflow | Status: ACTIVE\\n---\\n# FDS: Framework Deployment System | Per-repo audit workflow\\n# Mode: State-based compliance (COMPLIANT or NON_COMPLIANT, no phase-based gating)\\n# Status: Deployed to all 31 HumanAIOS repositories\\n# Note: Per Q-TEMPORAL-DISSOLUTION-01, audit uses actual compliance state not calendar phases\\n---\\n\\nname: Framework Mapping Compliance Audit\\n\\n# Per-repo audit trigger for 31 HumanAIOS repositories\\n# Deploy to each repo at: .github/workflows/framework-audit.yml\\n# Purpose: Verify CLAUDE.md references FRAMEWORK_MAPPING.md and report compliance to operations\\n# Mode: State-based compliance check (no phase-based gating per Q-TEMPORAL-DISSOLUTION-01)\\n\\non:\\n  pull_request:\\n    branches: [main]\\n  push:\\n    branches: [main]\\n  schedule:\\n    - cron: '0 10 * * *'\\n  workflow_dispatch: {}\\n\\npermissions:\\n  contents: read\\n\\njobs:\\n  framework-audit:\\n    runs-on: ubuntu-latest\\n    steps:\\n      - uses: actions/checkout@v4\\n\\n      - name: Check FRAMEWORK_MAPPING.md reference\\n        id: audit\\n        run: |\\n          echo \\\"Auditing FRAMEWORK_MAPPING.md reference in CLAUDE.md...\\\"\\n          REPO_NAME=\\\"${{ github.repository }}\\\"\\n\\n          # Check if CLAUDE.md exists\\n          if [ ! -f \\\"CLAUDE.md\\\" ]; then\\n            echo \\\"status=missing-claude-md\\\" >> $GITHUB_OUTPUT\\n            echo \\\"⚠️  FRAMEWORK AUDIT WARNING — CLAUDE.md not found in repo\\\"\\n            echo \\\"Action: Create CLAUDE.md with Framework Reference section\\\"\\n            exit 0\\n          fi\\n\\n          # Extract Framework Reference section (from heading to next ## or EOF)\\n          # Then check if it contains literal \\\"FRAMEWORK_MAPPING.md\\\" reference\\n          if sed -n '/^## Framework Reference/,/^##[^#]/p' CLAUDE.md 2>/dev/null | \\\\\\n             grep -q 'FRAMEWORK_MAPPING.md'; then\\n            echo \\\"status=compliant\\\" >> $GITHUB_OUTPUT\\n            echo \\\"✅ FRAMEWORK AUDIT PASS — FRAMEWORK_MAPPING.md referenced in Framework Reference section\\\"\\n            exit 0\\n          else\\n            echo \\\"status=non-compliant\\\" >> $GITHUB_OUTPUT\\n            echo \\\"❌ FRAMEWORK AUDIT FAIL — FRAMEWORK_MAPPING.md reference missing in CLAUDE.md Framework Reference section\\\"\\n            echo \\\"\\\"\\n            echo \\\"Add to CLAUDE.md:\\\"\\n            echo \\\"## Framework Reference\\\"\\n            echo \\\"\\\"\\n            echo \\\"See [FRAMEWORK_MAPPING.md](https://github.com/humanaios-ui/operations/blob/main/FRAMEWORK_MAPPING.md)\\\"\\n            echo \\\"for Z-role definitions and 5-concept alignment (Graph/Loop/Context/Harness/Prompt).\\\"\\n            echo \\\"\\\"\\n            exit 1\\n          fi\\n\\n      - name: Report compliance to operations\\n        if: always()\\n        run: |\\n          echo \\\"Framework Compliance Report:\\\"\\n          echo \\\"Repo: ${{ github.repository }}\\\"\\n          echo \\\"Status: ${{ steps.audit.outputs.status }}\\\"\\n          echo \\\"Commit: ${{ github.sha }}\\\"\\n          echo \\\"Timestamp: $(date -u +%Y-%m-%dT%H:%M:%SZ)\\\"\\n          echo \\\"\\\"\\n          echo \\\"Compliance result:\\\"\\n          echo \\\"- Status: ${{ steps.audit.outputs.status }}\\\"\\n          echo \\\"- Repo: ${{ github.repository }}\\\"\\n          echo \\\"- Commit: ${{ github.sha }}\\\"\\n          echo \\\"\\\"\\n          echo \\\"This audit checks for presence of FRAMEWORK_MAPPING.md reference.\\\"\\n          echo \\\"No phase-based gating: all repos checked uniformly per Q-TEMPORAL-DISSOLUTION-01.\\\"\\n\\n      - name: Dispatch compliance event to operations\\n        if: always() && failure() && steps.audit.outputs.status != 'missing-claude-md'\\n        uses: actions/github-script@v7\\n        with:\\n          github-token: ${{ secrets.GITHUB_TOKEN }}\\n          # TODO: Replace GITHUB_TOKEN with cross-repo token (GitHub App installation token)\\n          # when dispatching to humanaios-ui/operations repository\\n          script: |\\n            const repo = context.repo.repo;\\n            const owner = context.repo.owner;\\n            const status = '${{ steps.audit.outputs.status }}';\\n            const sha = context.sha;\\n            const timestamp = new Date().toISOString();\\n\\n            try {\\n              await github.rest.repos.createDispatchEvent({\\n                owner: 'humanaios-ui',\\n                repo: 'operations',\\n                event_type: 'framework-audit-result',\\n                client_payload: {\\n                  source_repo: `${owner}/${repo}`,\\n                  compliance_status: status,\\n                  commit_sha: sha,\\n                  audit_timestamp: timestamp\\n                }\\n              });\\n              console.log(`✅ Dispatched compliance result to operations repo: ${status}`);\\n            } catch (error) {\\n              console.log(`⚠️  Dispatch to operations failed: ${error.message}`);\\n              console.log('Compliance result logged in CI workflow.');\\n            }\\n\\n      - name: Audit summary\\n        if: always()\\n        run: |\\n          echo \\\"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\\\"\\n          echo \\\"Framework Compliance Audit Complete\\\"\\n          echo \\\"Repo: ${{ github.repository }}\\\"\\n          echo \\\"Status: ${{ steps.audit.outputs.status }}\\\"\\n          echo \\\"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\\\"\\n\",\"new_text\":\"# FDS: F3-GitHub | Purpose: GitHub Actions workflow | Status: ACTIVE\\n# FDS: Framework Deployment System | Per-repo audit workflow\\n# Mode: State-based compliance (COMPLIANT or NON_COMPLIANT, no phase-based gating)\\n# Status: Deployed to all 31 HumanAIOS repositories\\n# Note: Per Q-TEMPORAL-DISSOLUTION-01, audit uses actual compliance state not calendar phases\\n\\nname: Framework Mapping Compliance Audit\\n\\n# Per-repo audit trigger for 31 HumanAIOS repositories\\n# Deploy to each repo at: .github/workflows/framework-audit.yml\\n# Purpose: Verify CLAUDE.md references FRAMEWORK_MAPPING.md and report compliance to operations\\n# Mode: State-based compliance check (no phase-based gating per Q-TEMPORAL-DISSOLUTION-01)\\n\\non:\\n  pull_request:\\n    branches: [main]\\n  push:\\n    branches: [main]\\n  # Schedule remains disabled until reactivation is explicitly reviewed.\\n  # schedule:\\n  #   - cron: '0 10 * * *'\\n  workflow_dispatch: {}\\n\\npermissions:\\n  contents: read\\n\\njobs:\\n  framework-audit:\\n    runs-on: ubuntu-latest\\n    steps:\\n      - uses: actions/checkout@v4\\n\\n      - name: Check FRAMEWORK_MAPPING.md reference\\n        id: audit\\n        run: |\\n          echo \\\"Auditing FRAMEWORK_MAPPING.md reference in CLAUDE.md...\\\"\\n\\n          # Check if CLAUDE.md exists\\n          if [ ! -f \\\"CLAUDE.md\\\" ]; then\\n            echo \\\"status=missing-claude-md\\\" >> $GITHUB_OUTPUT\\n            echo \\\"❌ FRAMEWORK AUDIT FAIL — CLAUDE.md not found in repo\\\"\\n            echo \\\"Action: Review the applicable framework reference requirement\\\"\\n            exit 1\\n          fi\\n\\n          # Extract Framework Reference section (from heading to next ## or EOF)\\n          # Then check if it contains literal \\\"FRAMEWORK_MAPPING.md\\\" reference\\n          if awk '\\n            /^## Framework Reference[[:space:]]*$/ { section=1; next }\\n            /^# / || /^## / { section=0 }\\n            section && index($0, \\\"FRAMEWORK_MAPPING.md\\\") { found=1 }\\n            END { exit(found ? 0 : 1) }\\n          ' CLAUDE.md; then\\n            echo \\\"status=compliant\\\" >> $GITHUB_OUTPUT\\n            echo \\\"✅ FRAMEWORK AUDIT PASS — FRAMEWORK_MAPPING.md referenced in Framework Reference section\\\"\\n            exit 0\\n          else\\n            echo \\\"status=non-compliant\\\" >> $GITHUB_OUTPUT\\n            echo \\\"❌ FRAMEWORK AUDIT FAIL — FRAMEWORK_MAPPING.md reference missing in CLAUDE.md Framework Reference section\\\"\\n            echo \\\"\\\"\\n            echo \\\"Add to CLAUDE.md:\\\"\\n            echo \\\"## Framework Reference\\\"\\n            echo \\\"\\\"\\n            echo \\\"See [FRAMEWORK_MAPPING.md](https://github.com/humanaios-ui/operations/blob/main/FRAMEWORK_MAPPING.md)\\\"\\n            echo \\\"for Z-role definitions and 5-concept alignment (Graph/Loop/Context/Harness/Prompt).\\\"\\n            echo \\\"\\\"\\n            exit 1\\n          fi\\n\\n      - name: Report compliance to operations\\n        if: always()\\n        run: |\\n          echo \\\"Framework Compliance Report:\\\"\\n          echo \\\"Repo: ${{ github.repository }}\\\"\\n          echo \\\"Status: ${{ steps.audit.outputs.status }}\\\"\\n          echo \\\"Commit: ${{ github.sha }}\\\"\\n          echo \\\"Timestamp: $(date -u +%Y-%m-%dT%H:%M:%SZ)\\\"\\n          echo \\\"\\\"\\n          echo \\\"Compliance result:\\\"\\n          echo \\\"- Status: ${{ steps.audit.outputs.status }}\\\"\\n          echo \\\"- Repo: ${{ github.repository }}\\\"\\n          echo \\\"- Commit: ${{ github.sha }}\\\"\\n          echo \\\"\\\"\\n          echo \\\"This audit checks for presence of FRAMEWORK_MAPPING.md reference.\\\"\\n          echo \\\"No phase-based gating: all repos checked uniformly per Q-TEMPORAL-DISSOLUTION-01.\\\"\\n\\n      # Cross-repository dispatch withheld: separate authorization and credentials required.\\n      # The audit result remains in this workflow log.\\n\\n      - name: Audit summary\\n        if: always()\\n        run: |\\n          echo \\\"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\\\"\\n          echo \\\"Framework Compliance Audit Complete\\\"\\n          echo \\\"Repo: ${{ github.repository }}\\\"\\n          echo \\\"Status: ${{ steps.audit.outputs.status }}\\\"\\n          echo \\\"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\\\"\\n\",\"body\":\"REPAIR-LEARNING-E0 bounded corrective specimen; refs humanaios-ui/operations#1002, #677, #641, #928 and LLAI #89. No authority effect, merge, deploy, schedule activation or cross-repo dispatch.\\n\\nP01: exact source 78b866bd781807a10b082d87426e78b18f296554, original blob 077672457aef9a55b64ef072008200710f049cc5. Reconstructed locally and verified exact Git blob. PyYAML 6.0.3 loads two documents. Existing shell audit incorrectly passes missing CLAUDE.md, a reference only in the following heading, and an unrelated heading with a matching prefix. Actual CLAUDE.md lookup returned 404; no compliance document manufactured.\\n\\nCandidate blob 9891fb3bd0255ad8efea76164c2a779396ce999b matches local verified bytes. Removed duplicated YAML separators, bounded the section search, fail closed on missing reference document. Previously inert cron remains disabled pending explicit review; cross-repo dispatch withheld (read-only authority; no token expansion). Existing PR/push/manual triggers remain, subject to repository approval. No change to ACAT or production website.\\n\\nLocal executed checks: single YAML mapping, required keys, read-only permissions, no active cron/dispatch; 6/6 shell fixtures (missing, valid, wrong section, wrong heading, no reference, nested heading); 3/3 targeted mutants detected (extra separator within mapping, missing-document pass, unscoped reference). First mutation inserted only a legal initial document marker, survived; corrected the mutation design to reproduce two documents, not the test expectation. PyYAML structural test is not actionlint or hosted Actions execution. No claim of compliance: actual absence of CLAUDE.md likely produces deliberate red audit; review applicable requirement rather than fabricate document.\\n\\nP03: reconcile LLAI #89 only after independent review and exact-head evidence. P04 candidate lesson: require a workflow parser AND an executed negative fixture; parse success does not establish the claimed control. Also distinguish restored capability from authorized activation. Test on held-out invalid workflows before retaining. Builder is not independent reviewer of own patch. Human and net benefit UNKNOWN.\",\"title\":\"[Draft] Restore framework-audit parsing and fail-closed evidence checks\",\"merged\":false,\"review_state\":\"MISSING\",\"run_id\":47732319717,\"job_id\":146344301835,\"job_conclusion\":\"failure\",\"log_excerpt\":[\"2026-12-07T01:57:19.7250390Z ❌ FRAMEWORK AUDIT FAIL — CLAUDE.md not found in repo\",\"2026-12-07T01:57:19.7262437Z ##[error]Process completed with exit code 1.\",\"2026-12-07T01:57:19.7536873Z Status: missing-claude-md\",\"2026-12-07T01:57:19.7538110Z Commit: 85c91a535899d1b8bf1e6a92390e1e1cf5019288\",\"2026-12-07T01:57:19.7564462Z - Status: missing-claude-md\",\"2026-12-07T01:57:19.7567547Z - Commit: 85c91a535899d1b8bf1e6a92390e1e1cf5019288\",\"2026-12-07T01:57:19.7721662Z Status: missing-claude-md\"],\"observation_time\":\"2026-12-07T02:23:00Z\",\"observatory_head\":\"69513d3ffbd21c74f8802a9e0581826d68bd67d6\",\"observatory_blob\":\"f39697452443c9ff730c2e95b7e5a6d0e313f94b\",\"observatory_excerpt\":[\"- **FAILURE · OBSERVED DEFECT** (VERIFIED\\\\_AT\\\\_REVISION; RECOMPUTE) — framework-audit.yml contain 2 YAML documents (extra \\\"---\\\" separator), which GitHub rejects as a workflow-file issue; 1 failed run(s) at the observed SHA started no jobs (.github/workflows/framework-audit.yml). actionlint reproduces: \\\"jobs\\\" and \\\"on\\\" missing in the first document. Not fixed by this observatory (out of scope); fix is a human-reviewed change.\",\"2. [Agent] Fix or retire the failing workflow file.\"],\"claude_lookup\":\"404_AT_HEAD_AND_MERGE_CHECKOUT\",\"provenance\":\"connector-read public source and hosted log; frozen by test author; not signed or independently authenticated\"}")
PINS = {
    "tools/ai_context_generator_v0_1.py": "15301a55083c186a41f11b0974b09c1496935f49",
    "chat_graph/build_longitudinal_graph.py": "9cfe049e3b1f9e9ad8d095fbb6cc326134abc0b1",
    "humanaios-funding-pipeline/resource-miner/resource_miner/document_source_reflex.py": "34e2a6b095e1e6a52905303e8742fdfeb30b65ca",
    "humanaios-funding-pipeline/resource-miner/resource_miner/feedback_replay_1002.py": "b768fb43af7cec8222394f37f5b3962cf2b6942b",
}


def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def report(bind=False, changed=True):
    p = PACKET
    return {
        "source_identity": "llai-pr90-workflow",
        "receipt_identity": "e1-frozen-connector-observation",
        "observed_at": p["observation_time"],
        "sources": [{"repo": p["repository"], "path": p["path"],
                     "before_oid": p["old_blob"],
                     "after_oid": p["new_blob"] if changed else p["old_blob"],
                     "source_kind": "WORKFLOW"}],
        # This explicit mapping is an author-supplied candidate, not a
        # discovered/admitted graph edge. The observatory excerpt supports it.
        "bindings": [{"repo": p["repository"], "path": p["path"],
                      "claim_id": "llai89-workflow-defect",
                      "document_id": "llai89-systems-analysis"}] if bind else [],
        # CI failure observed on the PR merge checkout. It is not a direct
        # head-execution receipt or an admission receipt.
        "pull_requests": [{"repo": p["repository"], "number": 90,
                           "head_oid": p["head"], "merged": p["merged"],
                           "ci_status": "UNKNOWN", "coderabbit_status": "MISSING",
                           "human_approval": "UNKNOWN", "admission_status": "UNKNOWN",
                           "receipt_head": None}],
    }


class RepairLearningE1(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for path, pin in PINS.items():
            if blob((ROOT / path).read_bytes()) != pin:
                raise AssertionError("native source drift: " + path)
        cls.router = load("native_router_e1", "tools/ai_context_generator_v0_1.py")
        cls.graph = load("native_graph_e1", "chat_graph/build_longitudinal_graph.py")

    def test_01_source_and_hosted_failure_not_same_as_old_parse_failure(self):
        p = PACKET
        self.assertEqual(blob(p["old_text"].encode()), p["old_blob"])
        self.assertEqual(blob(p["new_text"].encode()), p["new_blob"])
        self.assertNotEqual(p["old_blob"], p["new_blob"])
        self.assertEqual(p["job_conclusion"], "failure")
        self.assertTrue(any("CLAUDE.md not found in repo" in x for x in p["log_excerpt"]))
        self.assertTrue(any("Status: missing-claude-md" in x for x in p["log_excerpt"]))
        self.assertTrue(any(p["merge"] in x for x in p["log_excerpt"]))
        self.assertTrue(p["observatory_excerpt"])
        self.assertNotEqual(p["merge"], p["head"])
        # Do not turn the merge-checkout log into exact-head admission.
        print("E1_SOURCE old parse defect -> executed missing-claude-md; merge checkout", p["merge"])

    def test_02_native_router_has_conflicting_outputs_and_wrong_scope(self):
        p = PACKET
        gen = self.router.AIContextGenerator(repo_root=ROOT)
        raw = {"body": p["body"], "title": p["title"], "state": "OPEN", "merged": False}
        route = gen._infer_attention_route(raw)
        # Only transport is mocked; the real classifier/blocker code executes.
        rollup = {"statusCheckRollup": [{"name": "framework-audit", "conclusion": "FAILURE"}]}
        def frozen_gh(args, **kwargs):
            self.assertEqual(args[:3], ["gh", "pr", "view"])
            self.assertEqual(args[3], "90")
            self.assertNotIn("--repo", args)
            self.assertEqual(kwargs["cwd"], ROOT)
            return SimpleNamespace(returncode=0, stdout=json.dumps(rollup))
        with patch.object(self.router.subprocess, "run", side_effect=frozen_gh):
            blockers = gen._extract_blockers_for_pr(90)
        self.assertEqual(route, "NEEDS_HUMAN")  # actual prose "authority effect"
        self.assertEqual(blockers[0]["required_actor"], "AGENT")
        self.assertEqual(gen._graph_nodes_for_pr(90), [])
        self.assertEqual(gen._unknowns_for_pr(90), [])
        print("E1_ROUTER", json.dumps({"route": route, "blockers": blockers,
            "scope": "operations cwd; no repo-qualified input", "next_task_derived": False}))

    def test_03_native_graph_foreign_identity_counterexample(self):
        p = PACKET
        source = {"graph_name": "E1 minimal derived index", "nodes": [
            {"id": "llai-pr90", "type": "PR", "label": p["title"]}], "edges": []}
        overlay = {"work_items": {"90": {"kind": "pull_request", "repository": p["repository"],
                   "head_sha": p["head"], "state": "open", "merged": False}},
                   "node_bindings": {"llai-pr90": [90]}, "observed_on": "2026-12-07"}
        graph = self.graph.build(source, overlay, hashlib.sha256(json.dumps(source).encode()).hexdigest())
        self.assertEqual(self.graph.validate(graph), [])
        observed = next(s for s in graph["sources"] if s["type"] == "github_work_item_observation")
        self.assertEqual(observed["observed"]["repository"], p["repository"])
        self.assertEqual(observed["locator"], "https://github.com/humanaios-ui/operations/pull/90")
        self.assertNotEqual(observed["locator"], "https://github.com/" + p["repository"] + "/pull/90")
        self.assertEqual(graph["status"], "DERIVED_NON_CANONICAL")
        print("E1_GRAPH", json.dumps({"actual_repo": p["repository"], "emitted_locator": observed["locator"],
            "validator_errors": [], "cross_repo_binding": "REJECT_CANDIDATE"}))

    def test_04_truth_maintenance_maps_only_explicit_bindings(self):
        unbound = project_report(report())
        bound = project_report(report(bind=True))
        unchanged = project_report(report(bind=True, changed=False))
        def findings(x): return {v["finding_code"]: v for v in x["candidates"]}
        self.assertIn("SOURCE_CHANGE_UNMAPPED", findings(unbound))
        self.assertIn("SOURCE_CHANGED_REVERIFY", findings(bound))
        self.assertIn("MISSING_VERIFICATION", findings(bound))
        self.assertNotIn("SOURCE_CHANGED_REVERIFY", findings(unchanged))
        self.assertEqual(findings(bound)["SOURCE_CHANGED_REVERIFY"]["raw"]["dependent_document_ids"],
                         ["llai89-systems-analysis"])
        self.assertEqual(bound, project_report(report(bind=True)))
        for output in (unbound, bound, unchanged):
            self.assertEqual(output["overall"], "UNVERIFIED")
            self.assertEqual(output["authority_effect"], "NONE")
            self.assertFalse(output["merge_authority"])
        print("E1_TRUTH", json.dumps({"unbound": sorted(findings(unbound)), "bound": sorted(findings(bound)),
            "unchanged": sorted(findings(unchanged)),
            "next_steps": findings(bound)["SOURCE_CHANGED_REVERIFY"]["raw"]["smallest_next_steps"],
            "binding_origin": "test author; not discovered"}))

    def test_05_feedback_replay_refuses_non_resource_specimen(self):
        # Actual API contract refuses raw workflow observations, rather than
        # inventing a job URL, resource id, 404, or shared approval.
        with self.assertRaisesRegex(ValueError, "Unexpected experiment fixture"):
            replay(Path("/not-read-e1"), PACKET)
        print("E1_FEEDBACK domain mismatch: resource-source-404 replay does not admit PR repair")

    def test_06_no_automatic_end_to_end_promotion(self):
        p = PACKET
        first = project_report(report())
        repeat = project_report(copy.deepcopy(report()))
        self.assertEqual(first, repeat)
        self.assertFalse(first["merge_authority"])
        self.assertEqual(first["authority_effect"], "NONE")
        self.assertEqual(first["overall"], "UNVERIFIED")
        print("E1_DISPOSITION HOLD_NATIVE_LOOP; next specific task from human/analyst interpretation, not native output; no dispatch")

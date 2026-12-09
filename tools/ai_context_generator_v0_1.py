#!/usr/bin/env python3
"""
AI Context Generator v0.1 — Builder v1.7 compliant
HumanAIOS — Machine-readable state projection for AI agents

Generates queryable, machine-readable context from canonical repository sources.
Reads: REGISTERED.md, CLAUDE.md, system_graph.json, GitHub API
Produces: JSON conforming to schemas/ai_context_v1.schema.json

Usage (CLI):
    python tools/ai_context_generator_v0_1.py --issue 640
    python tools/ai_context_generator_v0_1.py --pr 594
    python tools/ai_context_generator_v0_1.py --file tools/coordinator.py
    python tools/ai_context_generator_v0_1.py --smoke-test

Usage (library):
    from tools.ai_context_generator_v0_1 import AIContextGenerator
    gen = AIContextGenerator()
    context = gen.context_for_issue(640)
"""

import json
import argparse
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import re
import sys

TOOL_NAME = "ai_context_generator"
TOOL_VERSION = "0.1.0"
TOOL_CATEGORY = "diagnostic_tool"
TOOL_SESSION = "Z1"
TOOL_ZONE = "humanaios-ui/operations"


class SpecLoadFailed(Exception):
    """Raised when canonical sources cannot be loaded."""
    pass


class AIContextGenerator:
    """Generate AI context from canonical repository sources."""

    def __init__(self, repo_root: Optional[Path] = None, evidence_receipts=None):
        if repo_root is None:
            repo_root = self._find_repo_root()
        self.repo_root = repo_root
        self.registered_md = repo_root / "REGISTERED.md"
        self.claude_md = repo_root / "CLAUDE.md"
        self.system_graph = repo_root / "system_graph.json"
        self.intent_graph = repo_root / "INTENT_GRAPH.md"

        self._registered_cache = None
        self._claude_cache = None
        self._graph_cache = None
        if evidence_receipts is not None and (not isinstance(evidence_receipts, list) or len(evidence_receipts) > 50):
            raise ValueError("Expected at most 50 explicit evidence receipts")
        self._external_receipts = evidence_receipts or []
        self._reads = {}
        self._gaps = {}

    @staticmethod
    def _find_repo_root() -> Path:
        """Find repository root by looking for .git directory."""
        current = Path.cwd()
        while current != current.parent:
            if (current / ".git").exists():
                return current
            current = current.parent
        raise SpecLoadFailed("Repository root not found (.git directory)")

    def generate(self, obj_type: str, obj_id: str) -> Dict[str, Any]:
        """Generate AI context for an object (issue, PR, file, process)."""
        if obj_type == "issue":
            return self.context_for_issue(int(obj_id))
        elif obj_type == "pr":
            return self.context_for_pr(int(obj_id))
        elif obj_type == "file":
            return self.context_for_file(obj_id)
        elif obj_type == "process":
            return self.context_for_process(obj_id)
        else:
            raise ValueError(f"Unknown object type: {obj_type}")

    def context_for_issue(self, issue_number: int) -> Dict[str, Any]:
        """Generate context for a GitHub issue."""
        self._start_evidence("issue", issue_number)
        issue_meta = self._fetch_github_issue(issue_number)

        context = {
            "schema": "humanaios.ai-context.v1",
            "repository": "humanaios-ui/operations",
            "head_sha": self._context_head,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "object": {
                "type": "issue",
                "id": str(issue_number),
                "title": issue_meta.get("title", ""),
                "state": issue_meta.get("state", "open"),
                "coordinator_lane": self._infer_lane(issue_meta),
                "attention_route": self._infer_attention_route(issue_meta),
            },
            "current_state": {
                "blocking_conditions": self._extract_blockers_for_issue(issue_number),
                "open_challenges": self._extract_challenges_for_issue(issue_number),
                "contradictions": self._extract_contradictions_for_issue(issue_number),
            },
            "agent_permissions": self._get_agent_permissions(),
            "evidence": {
                "relevant_files": self._relevant_files_for_issue(issue_number),
                "graph_nodes": self._graph_nodes_for_issue(issue_number),
                "prior_sessions": self._prior_sessions_for_issue(issue_number),
                "custody": self._custody_for_issue(issue_meta),
            },
            "resolution_tests": self._resolution_tests_for_issue(issue_number),
            "unknown": self._unknowns_for_issue(issue_number),
        }

        return self._finish_evidence(context, "issue", issue_number)

    def context_for_pr(self, pr_number: int) -> Dict[str, Any]:
        """Generate context for a GitHub PR."""
        self._start_evidence("pr", pr_number)
        pr_meta = self._fetch_github_pr(pr_number)

        context = {
            "schema": "humanaios.ai-context.v1",
            "repository": "humanaios-ui/operations",
            "head_sha": self._context_head,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "object": {
                "type": "pull_request",
                "id": str(pr_number),
                "title": pr_meta.get("title", ""),
                "state": "merged" if pr_meta.get("merged", False) else pr_meta.get("state", "open"),
                "coordinator_lane": self._infer_lane(pr_meta),
                "attention_route": self._infer_attention_route(pr_meta),
            },
            "current_state": {
                "blocking_conditions": self._extract_blockers_for_pr(pr_number),
                "open_challenges": self._extract_challenges_for_pr(pr_number),
                "contradictions": self._extract_contradictions_for_pr(pr_number),
            },
            "agent_permissions": self._get_agent_permissions(),
            "evidence": {
                "relevant_files": self._relevant_files_for_pr(pr_number),
                "graph_nodes": self._graph_nodes_for_pr(pr_number),
                "prior_sessions": self._prior_sessions_for_pr(pr_number),
                "custody": self._custody_for_pr(pr_meta),
            },
            "resolution_tests": self._resolution_tests_for_pr(pr_number),
            "unknown": self._unknowns_for_pr(pr_number),
        }

        return self._finish_evidence(context, "pr", pr_number)

    def context_for_file(self, file_path: str) -> Dict[str, Any]:
        """Generate context for a file in the repository."""
        file_type = self._classify_file(file_path)

        context = {
            "schema": "humanaios.ai-context.v1",
            "repository": "humanaios-ui/operations",
            "head_sha": self._get_head_sha(),
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "object": {
                "type": "file",
                "id": file_path,
                "coordinator_lane": "CONTROL_PLANE" if file_type == "CANONICAL" else "ACTIVE",
                "attention_route": "INFORMATIONAL",
            },
            "current_state": {
                "blocking_conditions": [],
                "open_challenges": [],
                "contradictions": self._extract_contradictions_for_file(file_path),
            },
            "agent_permissions": self._get_agent_permissions_for_file(file_path),
            "evidence": {
                "relevant_files": self._related_files(file_path),
                "graph_nodes": self._graph_nodes_for_file(file_path),
                "custody": {"author": "unknown"},
            },
            "resolution_tests": [],
            "unknown": [],
        }

        return context

    def context_for_process(self, process_id: str) -> Dict[str, Any]:
        """Generate context for a process (from system_graph.json)."""
        graph = self._load_graph()
        process_node = graph.get("nodes", {}).get(process_id)

        if not process_node:
            raise ValueError(f"Process {process_id} not found in graph")

        context = {
            "schema": "humanaios.ai-context.v1",
            "repository": "humanaios-ui/operations",
            "head_sha": self._get_head_sha(),
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "object": {
                "type": "process",
                "id": process_id,
                "title": process_node.get("name", ""),
                "coordinator_lane": "CONTROL_PLANE" if process_node.get("zone") in ["Z1", "Z2"] else "ACTIVE",
            },
            "current_state": {
                "blocking_conditions": [],
                "open_challenges": [],
                "contradictions": [],
            },
            "agent_permissions": self._get_agent_permissions(),
            "evidence": {
                "relevant_files": [{"path": process_node.get("implementation"), "type": "IMPLEMENTATION"}],
                "graph_nodes": [process_id],
                "custody": {"author": process_node.get("zone", "unknown")},
            },
            "resolution_tests": [],
            "unknown": [],
        }

        return context

    # Helper methods

    def _get_head_sha(self) -> str:
        """Get current HEAD SHA (full 40-char hash)."""
        try:
            result = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=self.repo_root,
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except Exception:
            pass
        raise SpecLoadFailed("Cannot determine HEAD SHA; git rev-parse failed")

    def _start_evidence(self, kind, number):
        self._reads = {}
        self._gaps = {}
        self._subject = (kind, number)
        self._context_head = self._get_head_sha()

    def _gap(self, resource, target, reason, action):
        key = (resource, target, reason, action)
        self._gaps[key] = {
            "repository": TOOL_ZONE, "kind": self._subject[0],
            "number": self._subject[1], "context_head": self._context_head,
            "target_repository": target, "resource": resource,
            "reason": reason, "evidence_state": "UNKNOWN",
            "next_permitted_action": action, "authority_effect": "NONE",
            "execution": "DISABLED", "human_action_requested": False,
        }

    def _read_view(self, kind, number):
        # Cache only within one context generation, not across revisions.
        key = (kind, number)
        if key in self._reads:
            return self._reads[key]
        fields = "number,url,title,state,body,author"
        if kind == "pr":
            fields += ",mergedAt,headRefOid,statusCheckRollup,reviews,files"
        resource = "github_" + kind + "_view"
        failure = None
        try:
            result = subprocess.run(
                ["gh", kind, "view", str(number), "--repo", TOOL_ZONE,
                 "--json", fields], cwd=self.repo_root, capture_output=True,
                text=True, timeout=10,
            )
            if result.returncode != 0:
                failure = "READ_FAILED"
            else:
                data = json.loads(result.stdout)
                path = "issues" if kind == "issue" else "pull"
                expected = f"https://github.com/{TOOL_ZONE}/{path}/{number}"
                if (not isinstance(data, dict) or type(data.get("number")) is not int
                        or data["number"] != number or data.get("url") != expected):
                    failure = "SOURCE_IDENTITY_MISMATCH"
                elif (not isinstance(data.get("title"), str)
                      or not isinstance(data.get("body"), str)
                      or not isinstance(data.get("state"), str)
                      or data["state"].lower() not in
                      ({"open", "closed"} if kind == "issue" else {"open", "closed", "merged"})
                      or not isinstance(data.get("author"), dict)):
                    failure = "INCOMPLETE_METADATA"
                elif kind == "pr" and (
                    not isinstance(data.get("headRefOid"), str)
                    or not re.fullmatch(r"[a-f0-9]{40}", data["headRefOid"])
                    or any(not isinstance(data.get(f), list) for f in
                           ("statusCheckRollup", "reviews", "files"))
                    or any(not isinstance(item, dict) for f in
                           ("statusCheckRollup", "reviews", "files") for item in data[f])
                ):
                    failure = "INCOMPLETE_PR_EVIDENCE"
                else:
                    data["state"] = data["state"].lower()
                    data["merged"] = kind == "pr" and data["state"] == "merged"
                    self._reads[key] = data
                    if kind == "pr":
                        # gh view is a bounded snapshot; array presence is not proof of
                        # complete pagination or exact-head review/check provenance.
                        self._gap("github_pr_coverage", TOOL_ZONE,
                                  "COVERAGE_UNVERIFIED", "VERIFY_SCOPED_PR_EVIDENCE")
                    return data
        except subprocess.TimeoutExpired:
            failure = "READ_TIMEOUT"
        except OSError:
            failure = "CLI_UNAVAILABLE"
        except (ValueError, TypeError):
            failure = "INVALID_RESPONSE"
        # Do not expose stderr, credential hints, or untrusted raw error text.
        self._gap(resource, TOOL_ZONE, failure or "READ_FAILED",
                  "CHECK_EXISTING_READ_RESOURCE")
        self._reads[key] = {"title": "", "state": "unknown", "body": "",
                            "author": {"login": "unknown"}, "merged": False}
        return self._reads[key]

    def _finish_evidence(self, context, kind, number):
        # Optional caller-supplied coverage receipts are non-authorizing data.
        # Do not let a claimed success erase an observed access gap.
        reported = {}
        for receipt in self._external_receipts:
            fields = {"subject_repository", "kind", "number", "context_head",
                      "target_repository", "resource", "branch", "outcome",
                      "human_attempted", "admin_route"}
            if (not isinstance(receipt, dict) or set(receipt) != fields
                    or receipt.get("subject_repository") != TOOL_ZONE
                    or receipt.get("kind") != kind
                    or type(receipt.get("number")) is not int
                    or receipt.get("number") != number
                    or receipt.get("context_head") != self._context_head
                    or receipt.get("target_repository") not in
                    (TOOL_ZONE, "humanaios-ui/lasting-light-ai")
                    or receipt.get("resource") != "github_rule_suites"
                    or receipt.get("branch") != "refs/heads/main"
                    or receipt.get("outcome") not in
                    ("DENIED", "PARTIAL", "COMPLETE_CLAIM", "MISSING", "FAILED")
                    or type(receipt.get("human_attempted")) is not bool
                    or receipt.get("admin_route") not in ("UNKNOWN", "OFFLINE", "AVAILABLE_CLAIM")):
                self._gap("external_receipt", TOOL_ZONE, "IDENTITY_OR_SCHEMA_MISMATCH",
                          "VERIFY_RECEIPT_SCOPE")
                continue
            outcome = receipt["outcome"]
            target = receipt["target_repository"]
            reported.setdefault(target, set()).add((outcome, receipt["human_attempted"], receipt["admin_route"]))
            action = "VERIFY_CALLER_RECEIPT"
            if outcome == "DENIED":
                if receipt["admin_route"] == "AVAILABLE_CLAIM":
                    action = "VERIFY_EXISTING_ADMIN_READ_RESOURCE"
                elif receipt["human_attempted"]:
                    action = "HOLD_ACCESS_GAP_STOP_REPEAT"
                else:
                    action = "CHECK_EXISTING_ADMIN_READ_RESOURCE"
            self._gap("github_rule_suites", receipt["target_repository"],
                      "CALLER_REPORTED_" + outcome, action)
        for target, variants in reported.items():
            if len(variants) > 1:
                for gap in self._gaps.values():
                    if gap["resource"] == "github_rule_suites" and gap["target_repository"] == target:
                        gap["next_permitted_action"] = "VERIFY_CONFLICTING_RECEIPTS"
                self._gap("github_rule_suites", target, "CONFLICTING_CALLER_RECEIPTS",
                          "VERIFY_CONFLICTING_RECEIPTS")
        context["unknown"] = [f'{g["resource"]}: {g["reason"]} ({g["target_repository"]})'
                              for g in self._gaps.values()]
        context["evidence"]["access_gaps"] = list(self._gaps.values())
        context["evidence"]["coverage"] = "PARTIAL" if self._gaps else "SCOPED_CLI_FIELDS_ONLY"
        context["authority_effect"] = "NONE"
        # A failed read cannot create a human decision or imply readiness.
        # Preserve the pre-existing heuristic as a labeled advisory hint.
        if self._gaps:
            obj = context["object"]
            obj["unverified_route_hint"] = obj.get("attention_route")
            obj["attention_route"] = "WAITING"
            if obj.get("state") == "unknown":
                obj.pop("state", None)
        return context

    def _fetch_github_issue(self, issue_number: int) -> Dict[str, Any]:
        return self._read_view("issue", issue_number)

    def _fetch_github_pr(self, pr_number: int) -> Dict[str, Any]:
        return self._read_view("pr", pr_number)

    def _infer_lane(self, meta: Dict[str, Any]) -> str:
        """Infer repository coordinator lane from object metadata."""
        state = meta.get("state", "open").lower()

        if state == "closed" or meta.get("merged"):
            return "WORKBENCH"

        body = meta.get("body", "").lower()
        if "admission" in body:
            return "ADMISSION_REVIEW"
        if "control" in body:
            return "CONTROL_PLANE"

        return "ADMISSION_REVIEW"

    def _infer_attention_route(self, meta: Dict[str, Any]) -> str:
        """Infer attention route from object metadata."""
        body = meta.get("body", "").lower()

        if "authority" in body or "z2" in body:
            return "NEEDS_HUMAN"
        if "external" in body:
            return "EXTERNAL_DEPENDENCY"
        if "ci" in body and "fail" in body:
            return "AGENT_ACTIONABLE"

        return "INFORMATIONAL"

    def _load_registered(self) -> str:
        """Load REGISTERED.md (cached)."""
        if self._registered_cache is None:
            if not self.registered_md.exists():
                raise SpecLoadFailed(f"REGISTERED.md not found at {self.registered_md}")
            self._registered_cache = self.registered_md.read_text()
        return self._registered_cache

    def _load_claude(self) -> str:
        """Load CLAUDE.md (cached)."""
        if self._claude_cache is None:
            if not self.claude_md.exists():
                raise SpecLoadFailed(f"CLAUDE.md not found at {self.claude_md}")
            self._claude_cache = self.claude_md.read_text()
        return self._claude_cache

    def _load_graph(self) -> Dict[str, Any]:
        """Load system_graph.json (cached)."""
        if self._graph_cache is None:
            if not self.system_graph.exists():
                raise SpecLoadFailed(f"system_graph.json not found at {self.system_graph}")
            self._graph_cache = json.loads(self.system_graph.read_text())
        return self._graph_cache

    def _extract_blockers_for_issue(self, issue_number: int) -> List[Dict[str, Any]]:
        """Extract blocking conditions from issue description."""
        blockers = []
        try:
            issue_meta = self._fetch_github_issue(issue_number)
            body = issue_meta.get("body", "")

            if "authority_required" in body.lower():
                blockers.append({
                    "type": "DECISION_AUTHORITY",
                    "description": "Z2 ratification required",
                    "required_actor": "Z2",
                    "status": "OPEN",
                })

            if "ci" in body.lower() and ("fail" in body.lower() or "red" in body.lower()):
                blockers.append({
                    "type": "CI_FAILURE",
                    "description": "CI checks failing",
                    "required_actor": "AGENT",
                    "status": "OPEN",
                })
        except SpecLoadFailed:
            return []

        return blockers

    def _extract_blockers_for_pr(self, pr_number: int) -> List[Dict[str, Any]]:
        blockers = []
        for check in self._fetch_github_pr(pr_number).get("statusCheckRollup", []):
            if check.get("conclusion") != "FAILURE":
                continue
            name = check.get("name") or check.get("context")
            label = "".join(c for c in name[:120] if c.isprintable()).strip() if isinstance(name, str) else ""
            description = f"Reported check failure: {label}" if label else "Reported check failure"
            blockers.append({"type": "CI_FAILURE", "description": description,
                             "required_actor": "AGENT", "status": "OPEN"})
        return blockers

    def _extract_challenges_for_issue(self, issue_number: int) -> List[Dict[str, Any]]:
        """Extract open challenges from issue."""
        return []

    def _extract_challenges_for_pr(self, pr_number: int) -> List[Dict[str, Any]]:
        challenges = []
        for review in self._fetch_github_pr(pr_number).get("reviews", []):
            if review.get("state") != "CHANGES_REQUESTED":
                continue
            author = review.get("author")
            login = author.get("login") if isinstance(author, dict) else None
            if not isinstance(login, str) or not re.fullmatch(r"[A-Za-z0-9-]{1,39}(?:\[bot\])?", login):
                login = "unknown"
            challenges.append({"description": "Reported changes requested; current scope unverified",
                               "raised_by": login})
        return challenges

    def _extract_contradictions_for_issue(self, issue_number: int) -> List[str]:
        """Extract known contradictions for issue."""
        return []

    def _extract_contradictions_for_pr(self, pr_number: int) -> List[str]:
        """Extract known contradictions for PR."""
        return []

    def _extract_contradictions_for_file(self, file_path: str) -> List[str]:
        """Extract contradictions related to file."""
        contradictions = []
        try:
            intent_graph = self._load_graph()
            if file_path in str(intent_graph):
                contradictions.append(f"See INTENT_GRAPH.md for {file_path} contradictions")
        except SpecLoadFailed:
            pass
        return contradictions

    def _relevant_files_for_issue(self, issue_number: int) -> List[Dict[str, Any]]:
        """Find files relevant to an issue."""
        files = []
        files.append({
            "path": "REGISTERED.md",
            "type": "CANONICAL",
            "reason": "Governance and findings registry"
        })
        files.append({
            "path": "CLAUDE.md",
            "type": "CANONICAL",
            "reason": "Authority model and governance"
        })
        return files

    def _relevant_files_for_pr(self, pr_number: int) -> List[Dict[str, Any]]:
        return [{"path": f["path"], "type": self._classify_file(f["path"])}
                for f in self._fetch_github_pr(pr_number).get("files", [])[:5]
                if isinstance(f.get("path"), str)]

    def _graph_nodes_for_issue(self, issue_number: int) -> List[str]:
        """Find relevant graph nodes for issue."""
        nodes = []
        try:
            graph = self._load_graph()
            issue_meta = self._fetch_github_issue(issue_number)
            title = issue_meta.get("title", "").lower()

            for node_id, node in graph.get("nodes", {}).items():
                if node.get("name", "").lower() in title:
                    nodes.append(node_id)
        except SpecLoadFailed:
            pass
        return nodes[:5]

    def _graph_nodes_for_pr(self, pr_number: int) -> List[str]:
        """Find relevant graph nodes for PR."""
        return []

    def _graph_nodes_for_file(self, file_path: str) -> List[str]:
        """Find relevant graph nodes for file."""
        nodes = []
        try:
            graph = self._load_graph()
            for node_id, node in graph.get("nodes", {}).items():
                if file_path in node.get("implementation", ""):
                    nodes.append(node_id)
        except SpecLoadFailed:
            pass
        return nodes

    def _prior_sessions_for_issue(self, issue_number: int) -> List[Dict[str, Any]]:
        """Find prior sessions that worked on this issue."""
        return []

    def _prior_sessions_for_pr(self, pr_number: int) -> List[Dict[str, Any]]:
        """Find prior sessions that worked on this PR."""
        return []

    def _custody_for_issue(self, meta: Dict[str, Any]) -> Dict[str, Any]:
        """Extract custody information from issue."""
        return {
            "author": meta.get("author", {}).get("login", "unknown"),
            "observers": [],
        }

    def _custody_for_pr(self, meta: Dict[str, Any]) -> Dict[str, Any]:
        """Extract custody information from PR."""
        return {
            "author": meta.get("author", {}).get("login", "unknown"),
            "reviewers": [],
        }

    def _resolution_tests_for_issue(self, issue_number: int) -> List[Dict[str, Any]]:
        """Extract resolution tests from issue."""
        tests = []
        try:
            issue_meta = self._fetch_github_issue(issue_number)
            body = issue_meta.get("body", "")

            if "acceptance criteria" in body.lower():
                tests.append({
                    "description": "Acceptance criteria met",
                    "type": "MANUAL",
                })
        except SpecLoadFailed:
            pass
        return tests

    def _resolution_tests_for_pr(self, pr_number: int) -> List[Dict[str, Any]]:
        """Extract resolution tests for PR."""
        return [
            {
                "description": "CI passes on current head",
                "type": "AUTOMATED",
                "evidence": "gh pr checks <pr_number>",
            },
            {
                "description": "All review comments resolved",
                "type": "MANUAL",
                "evidence": "gh pr view <pr_number> --json reviews",
            },
        ]

    def _unknowns_for_issue(self, issue_number: int) -> List[str]:
        return [g["reason"] for g in self._gaps.values()
                if g["kind"] == "issue" and g["number"] == issue_number]

    def _unknowns_for_pr(self, pr_number: int) -> List[str]:
        return [g["reason"] for g in self._gaps.values()
                if g["kind"] == "pr" and g["number"] == pr_number]

    def _get_agent_permissions(self) -> Dict[str, Any]:
        """Get AI agent permissions from CLAUDE.md."""
        try:
            self._load_claude()
        except SpecLoadFailed:
            pass

        return {
            "zone": "Z1",
            "can_edit_files": [
                "z1-inbox/**",
                "tools/**",
                "tests/**",
                "docs/**",
            ],
            "cannot_edit_files": [
                "REGISTERED.md",
                "CLAUDE.md",
                ".github/CODEOWNERS",
                "INTENT_GRAPH.md",
            ],
            "can_merge": False,
            "requires_authority": ["Z2", "CI_PASS"],
        }

    def _get_agent_permissions_for_file(self, file_path: str) -> Dict[str, Any]:
        """Get AI agent permissions specific to a file."""
        perms = self._get_agent_permissions()

        if file_path in perms["cannot_edit_files"]:
            perms["can_edit_files"] = []

        return perms

    def _related_files(self, file_path: str) -> List[Dict[str, Any]]:
        """Find files related to a given file."""
        related = []

        if "tools/" in file_path and "test" not in file_path:
            test_path = file_path.replace("tools/", "tools/tests/test_").replace(".py", ".py")
            related.append({
                "path": test_path,
                "type": "TEST",
                "reason": "Test file for this implementation",
            })

        return related

    def _classify_file(self, file_path: str) -> str:
        """Classify file type."""
        if file_path in ["REGISTERED.md", "CLAUDE.md", "INTENT_GRAPH.md", ".github/CODEOWNERS"]:
            return "CANONICAL"
        elif "test" in file_path.lower():
            return "TEST"
        elif "tools/" in file_path and file_path.endswith(".py"):
            return "IMPLEMENTATION"
        elif file_path.endswith(".md"):
            return "DOCUMENTATION"
        elif ".github/" in file_path:
            return "CONFIGURATION"
        else:
            return "CONFIGURATION"


def run_smoke_test() -> int:
    """Smoke test the generator (Builder v1.7 contract)."""
    print("🔥 AI Context Generator Smoke Test\n")
    try:
        gen = AIContextGenerator()
        print(f"✓ Generator initialized")
        print(f"✓ Repository root: {gen.repo_root}")
        print(f"✓ TOOL_NAME: {TOOL_NAME}")
        print(f"✓ TOOL_VERSION: {TOOL_VERSION}")
        print(f"✓ TOOL_CATEGORY: {TOOL_CATEGORY}")
        return 0
    except Exception as e:
        print(f"✗ Smoke test failed: {e}")
        return 1


def write_report(result: Dict[str, Any]) -> str:
    """Write formatted report of context generation (Builder v1.7 contract)."""
    return json.dumps(result, indent=2)


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="AI Context Generator — Builder v1.7 compliant"
    )
    parser.add_argument("--issue", type=str, help="GitHub issue number")
    parser.add_argument("--pr", type=str, help="GitHub PR number")
    parser.add_argument("--file", type=str, help="File path in repository")
    parser.add_argument("--process", type=str, help="Process ID from system_graph.json")
    parser.add_argument("--smoke-test", action="store_true", help="Run smoke tests")
    parser.add_argument("--input", type=str, help="Input (compatibility)")
    parser.add_argument("--evidence-receipts", type=Path, help="Optional local public-safe JSON coverage receipts")

    args = parser.parse_args()

    if args.smoke_test:
        return run_smoke_test()

    if not any([args.issue, args.pr, args.file, args.process]):
        parser.print_help()
        return 1

    try:
        receipts = None
        if args.evidence_receipts:
            with args.evidence_receipts.open("rb") as handle:
                data = handle.read(65537)
            if len(data) > 65536:
                raise ValueError("Evidence receipt input exceeds bound")
            receipts = json.loads(data)
        generator = AIContextGenerator(evidence_receipts=receipts)

        if args.issue:
            context = generator.context_for_issue(int(args.issue))
        elif args.pr:
            context = generator.context_for_pr(int(args.pr))
        elif args.file:
            context = generator.context_for_file(args.file)
        elif args.process:
            context = generator.context_for_process(args.process)

        report = write_report(context)
        print(report)
        return 0

    except SpecLoadFailed as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    exit(main())

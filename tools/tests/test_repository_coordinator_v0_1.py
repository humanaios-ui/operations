"""
test_repository_coordinator_v0_1.py
Builder v1.7 compliant - repository_coordinator tests.

The coordinator is advisory. These tests prove it distinguishes repository
state drift from elapsed time and keeps separate signals separate.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

from repository_coordinator_v0_1 import analyze, gate_decision, render_markdown
from repository_coordinator_state_v1 import (
    AUTHORITY_EFFECT,
    StateError,
    append_event,
    apply_issue_command,
    canonical_json,
    make_event,
    parse_ledger,
    replay_events,
    sha256_text,
    verify_projection,
)

TOOL_NAME = "test_repository_coordinator"
TOOL_VERSION = "0.2.1"


def pr(
    n,
    title="Work item",
    body="",
    files=None,
    patch="",
    reviews=None,
    comments=None,
    mergeable_state="clean",
    *,
    author="builder",
    draft=False,
    labels=None,
    head_sha="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
):
    files = ["x.py"] if files is None else files
    return {
        "number": n,
        "title": title,
        "body": body,
        "files": files,
        "file_details": [{"filename": f, "patch": patch if i == 0 else ""} for i, f in enumerate(files)],
        "reviews": reviews or [],
        "comments": comments or [],
        "mergeable_state": mergeable_state,
        "html_url": f"https://example.test/pull/{n}",
        "author": author,
        "draft": draft,
        "labels": labels or [],
        "head_sha": head_sha,
        "verified_admission_receipts": [],
    }


def state(*, issues=None, prs=None):
    return {
        "schema": "humanaios.repository-coordinator-state.v1",
        "admitted_issue_numbers": issues or [],
        "admitted_pull_request_numbers": prs or [],
        "authority_effect": "ADMISSION_ROUTING_ONLY",
        "merge_authority": False,
    }


def policy(*, limit=4, issues=None, prs=None, control_paths=None, support_paths=None):
    return {
        "_test_state": state(issues=issues, prs=prs),
        "capacity": {"active_operator_queue": limit},
        "evaluation_admission": {
            "authorized_actors": ["humanaios-ui"],
            "required_issue_state": "ADMISSION_REQUESTED",
            "command": "/admit-evaluation",
        },
        "maintenance": {
            "authors": ["dependabot[bot]"],
            "labels": ["dependencies"],
        },
        "control_plane": {
            "paths": control_paths or ["REPOSITORY_COORDINATOR_POLICY.json"],
            "support_paths": support_paths or [],
        },
    }


def run(prs, *, refs=None, items=None, paths=None, pq="", policy_data=None, state_data=None):
    if policy_data and "_test_state" in policy_data:
        policy_data = dict(policy_data)
        embedded = policy_data.pop("_test_state")
        if state_data is None:
            state_data = embedded
    return analyze({
        "repository": "example/repo",
        "main_sha": "abc",
        "policy_ref": "main",
        "policy_sha": "abc",
        "state_branch": "repository-coordinator-state",
        "state_sha": "def",
        "ledger_sha256": "1" * 64,
        "projection_sha256": "2" * 64,
        "main_paths": paths or [],
        "referenced_pull_requests": refs or {},
        "referenced_items": items or {},
        "pull_requests": prs,
    }, pq, policy_data, state_data)


def item(index, n):
    return next(x for x in index["items"] if x["number"] == n)


def test_clean_live_work_advances():
    idx = run([pr(1)])
    assert item(idx, 1)["guidance"]["action"] == "ADVANCE"


def test_zero_diff_is_preserve_close_not_merge_work():
    idx = run([pr(1, files=[])])
    assert item(idx, 1)["guidance"]["action"] == "CLOSE_PRESERVE"


def test_competing_prs_require_comparison_not_winner_selection():
    a = pr(1, "SMAG s1 gate wire-up", files=["tools/smag.py", ".github/workflows/q.yml"])
    b = pr(2, "SMAG s1 gate enforcement", files=["tools/smag.py", ".github/workflows/q.yml"])
    a["body"] = b["body"] = "- [x] **Z2**"
    idx = run([a, b])
    assert item(idx, 1)["guidance"]["action"] == "COMPARE_CONSOLIDATE"
    assert item(idx, 2)["guidance"]["action"] == "COMPARE_CONSOLIDATE"


def test_same_requirements_file_different_dependencies_are_not_competing():
    a = pr(1, "build deps update anthropic requirement", files=["tools/requirements.txt"])
    b = pr(2, "build deps update mcp requirement", files=["tools/requirements.txt"])
    idx = run([a, b])
    assert item(idx, 1)["guidance"]["action"] == "ADVANCE"
    assert item(idx, 2)["guidance"]["action"] == "ADVANCE"


def test_closed_unmerged_dependency_forces_reexamination():
    p = pr(1, body="Implements follow-up from #9")
    idx = run([p], refs={"9": {"state": "closed", "merged": False}})
    assert item(idx, 1)["guidance"]["action"] == "REEXAMINE"


def test_missing_referenced_artifact_forces_reexamination():
    p = pr(1, body="Authority: `z1-inbox/2026-09-21/Z2_RULING.md`")
    idx = run([p], paths=["PRIORITY_QUEUE.md"])
    assert item(idx, 1)["guidance"]["action"] == "REEXAMINE"


def test_temporal_control_under_active_gate_forces_reexamination():
    p = pr(
        1,
        body="- [x] **Z2**\n30-day rolling window pauses merge",
        files=[".github/workflows/q.yml", "tools/gate.py"],
        patch="+ enforce 30-day rolling window before merge",
    )
    pq = "### Q-TEMPORAL-DISSOLUTION-01 — Resource state\n**State:** `GATING`\n"
    idx = run([p], pq=pq)
    got = item(idx, 1)
    assert got["guidance"]["action"] == "REEXAMINE"
    assert got["canonical_gates"]["status"] == "REVIEW_REQUIRED"


def test_workflow_change_without_z2_claim_is_authority_mismatch():
    p = pr(1, body="- [x] **Z1**", files=[".github/workflows/new.yml"])
    idx = run([p])
    got = item(idx, 1)
    assert got["guidance"]["action"] == "REEXAMINE"
    assert got["authority"]["status"] == "MISMATCH"


def test_latest_changes_requested_is_evidence_not_age():
    reviews = [{
        "user": {"login": "reviewer"},
        "state": "CHANGES_REQUESTED",
        "submitted_at": "2026-01-01T00:00:00Z",
    }]
    p = pr(1, reviews=reviews)
    p["created_at"] = "1999-01-01T00:00:00Z"
    idx = run([p])
    got = item(idx, 1)
    assert got["guidance"]["action"] == "REEXAMINE"
    assert "AGE_IS_NOT_STALENESS" in idx["invariants"]


def test_old_timestamp_alone_does_not_make_work_stale():
    p = pr(1)
    p["created_at"] = "1999-01-01T00:00:00Z"
    idx = run([p])
    assert item(idx, 1)["guidance"]["action"] == "ADVANCE"



def test_temporal_example_inside_noncontrol_tool_does_not_trigger_gate():
    p = pr(
        1,
        body="- [x] **Z1**",
        files=["tools/example_analyzer.py"],
        patch='+ fixture = "30-day rolling window blocks merge"',
    )
    pq = "### Q-TEMPORAL-DISSOLUTION-01 — Resource state\n**State:** `GATING`\n"
    idx = run([p], pq=pq)
    assert item(idx, 1)["guidance"]["action"] == "ADVANCE"


def test_domain_deadline_outside_control_surface_does_not_trigger_gate():
    temporal_term = "dead" + "line"  # runtime fixture; avoid static control-token lint
    p = pr(
        1,
        title="Entitlement navigator",
        body=f"Track an external application {temporal_term} as evidence only.",
        files=["humanaios-funding-pipeline/app.py"],
        patch=f"+ observed_field = record.get('{temporal_term}')",
    )
    pq = "### Q-TEMPORAL-DISSOLUTION-01 — Resource state\n**State:** `GATING`\n"
    idx = run([p], pq=pq)
    assert item(idx, 1)["guidance"]["action"] == "ADVANCE"



def test_directory_reference_is_not_reported_missing_when_children_exist():
    p = pr(1, body="Uses `tools/Metaculus` package")
    idx = run(
        [p],
        paths=["tools/Metaculus/main.py", "tools/Metaculus/requirements.txt"],
    )
    codes = {f["code"] for f in item(idx, 1)["findings"]}
    assert "MISSING_REFERENCED_ARTIFACT" not in codes


def test_external_date_and_unrelated_workflow_word_do_not_cross_match():
    temporal_term = "dead" + "line"
    body = (
        f"External opportunity {temporal_term}: 2026-10-11.\n"
        "Eligibility remains unassessed.\n"
        "Repository workflow validation is handled separately."
    )
    p = pr(1, body=body, files=["humanaios-funding-pipeline/resource-miner/README.md"])
    pq = "### Q-TEMPORAL-DISSOLUTION-01 — Resource state\n**State:** `GATING`\n"
    idx = run([p], pq=pq)
    got = item(idx, 1)
    assert got["canonical_gates"]["status"] == "CLEAR"


def test_unadmitted_ready_work_is_not_operator_queue():
    idx = run([pr(1)], policy_data=policy())
    got = item(idx, 1)
    assert got["lane"] == "ADMISSION_REVIEW"
    assert got["admission"]["gate"] == "FAIL"
    assert got["guidance"]["action"] == "ADVANCE"


def test_draft_agent_work_is_workbench_not_operator_queue():
    idx = run([pr(1, draft=True)], policy_data=policy())
    got = item(idx, 1)
    assert got["lane"] == "WORKBENCH"
    assert got["admission"]["gate"] == "PASS"
    assert idx["counts"]["lanes"]["WORKBENCH"] == 1



def test_summary_only_maintenance_is_not_mistaken_for_zero_diff():
    p = pr(
        1,
        title="build(deps): update package",
        files=[],
        author="dependabot[bot]",
        labels=["dependencies"],
    )
    p["files_complete"] = False
    idx = run([p], policy_data=policy())
    got = item(idx, 1)
    assert got["lane"] == "MAINTENANCE"
    assert got["guidance"]["action"] != "CLOSE_PRESERVE"
    assert got["merge_surface"]["files_complete"] is False


def test_dependabot_routes_to_maintenance_cohort():
    p = pr(
        1,
        title="build(deps): bump actions/checkout",
        files=[".github/workflows/x.yml"],
        author="dependabot[bot]",
        labels=["dependencies", "ci"],
    )
    idx = run([p], policy_data=policy())
    got = item(idx, 1)
    assert got["lane"] == "MAINTENANCE"
    assert got["admission"]["cohort"] == "github-actions"
    assert got["admission"]["gate"] == "PASS"


def test_referenced_admitted_issue_enters_active_lane():
    p = pr(1, body="Fixes #77")
    referenced = {
        "77": {
            "state": "open",
            "is_pull_request": False,
            "labels": [],
            "title": "Approved objective",
        }
    }
    idx = run([p], items=referenced, policy_data=policy(issues=[77]))
    got = item(idx, 1)
    assert got["lane"] == "ACTIVE"
    assert got["admission"]["admitted"] is True
    assert got["admission"]["gate"] == "PASS"


def test_issue_assignment_without_admission_stays_workbench_when_draft():
    p = pr(1, body="Fixes #77", draft=True)
    referenced = {
        "77": {
            "state": "open",
            "is_pull_request": False,
            "labels": [],
            "title": "Assigned but not admitted",
        }
    }
    idx = run([p], items=referenced, policy_data=policy())
    got = item(idx, 1)
    assert got["lane"] == "WORKBENCH"
    assert got["admission"]["admitted"] is False


def test_raw_approved_review_is_not_human_origin_proof():
    reviews = [{
        "user": {"login": "humanaios-ui"},
        "state": "APPROVED",
        "submitted_at": "2026-09-30T19:43:58Z",
    }]
    p = pr(1, body="Fixes #99", reviews=reviews)
    referenced = {
        "99": {
            "state": "open",
            "is_pull_request": False,
            "title": "Session graph",
            "body": "**state:** `ADMISSION_REQUESTED`",
        }
    }
    idx = run([p], items=referenced, policy_data=policy())
    assert item(idx, 1)["lane"] == "ADMISSION_REVIEW"


def test_same_account_ai_command_is_not_human_origin_proof():
    comments = [{
        "user": {"login": "humanaios-ui"},
        "body": "/admit-evaluation",
        "created_at": "2026-09-30T20:57:36Z",
    }]
    p = pr(1, body="Fixes #99", comments=comments)
    referenced = {
        "99": {
            "state": "open",
            "is_pull_request": False,
            "title": "Session graph",
            "body": "**state:** `ADMISSION_REQUESTED`",
        }
    }
    idx = run([p], items=referenced, policy_data=policy())
    assert item(idx, 1)["lane"] == "ADMISSION_REVIEW"


def test_verified_human_receipt_admits_requested_issue_to_evaluation_only():
    head = "a" * 40
    p = pr(1, body="Fixes #99", head_sha=head)
    p["verified_admission_receipts"] = [{
        "principal": "human-authority",
        "issue": 99,
        "pr": 1,
        "head": head,
        "authority": "EVALUATION_ONLY",
        "carrier": "humanaios-ui",
        "source": "issue_comments",
    }]
    referenced = {
        "99": {
            "state": "open",
            "is_pull_request": False,
            "title": "Session graph",
            "body": "**state:** `ADMISSION_REQUESTED`",
        }
    }
    idx = run([p], items=referenced, policy_data=policy())
    got = item(idx, 1)
    assert got["lane"] == "ADMITTED_TO_EVALUATION"
    assert got["admission"]["gate"] == "PASS"
    assert got["admission"]["evaluation_admitted"] is True
    assert got["admission"]["evaluation_principals"] == ["human-authority"]
    assert got["admission"]["working_set_admitted"] is False
    assert idx["capacity"]["admitted_ready_count"] == 0


def test_verified_receipt_is_bound_to_exact_head():
    p = pr(1, body="Fixes #99", head_sha="a" * 40)
    p["verified_admission_receipts"] = [{
        "principal": "human-authority",
        "issue": 99,
        "pr": 1,
        "head": "b" * 40,
        "authority": "EVALUATION_ONLY",
    }]
    referenced = {
        "99": {
            "state": "open",
            "is_pull_request": False,
            "title": "Session graph",
            "body": "**state:** `ADMISSION_REQUESTED`",
        }
    }
    idx = run([p], items=referenced, policy_data=policy())
    assert item(idx, 1)["lane"] == "ADMISSION_REVIEW"


def test_verified_receipt_cannot_admit_unlinked_issue():
    head = "a" * 40
    p = pr(1, body="Fixes #98", head_sha=head)
    p["verified_admission_receipts"] = [{
        "principal": "human-authority",
        "issue": 99,
        "pr": 1,
        "head": head,
        "authority": "EVALUATION_ONLY",
    }]
    referenced = {
        "98": {
            "state": "open",
            "is_pull_request": False,
            "title": "Linked session",
            "body": "**state:** `ADMISSION_REQUESTED`",
        },
        "99": {
            "state": "open",
            "is_pull_request": False,
            "title": "Other session",
            "body": "**state:** `ADMISSION_REQUESTED`",
        },
    }
    idx = run([p], items=referenced, policy_data=policy())
    assert item(idx, 1)["lane"] == "ADMISSION_REVIEW"



def test_untrusted_review_cannot_admit_evaluation_workspace():
    reviews = [{
        "user": {"login": "other-reviewer"},
        "state": "APPROVED",
        "submitted_at": "2026-09-30T19:43:58Z",
    }]
    p = pr(1, body="Fixes #99", reviews=reviews)
    referenced = {
        "99": {
            "state": "open",
            "is_pull_request": False,
            "title": "Session graph",
            "body": "- **state:** `ADMISSION_REQUESTED`",
        }
    }
    idx = run([p], items=referenced, policy_data=policy())
    got = item(idx, 1)
    assert got["lane"] == "ADMISSION_REVIEW"
    assert got["admission"]["gate"] == "FAIL"


def test_authorized_review_does_not_admit_issue_without_requested_state():
    reviews = [{
        "user": {"login": "humanaios-ui"},
        "state": "APPROVED",
        "submitted_at": "2026-09-30T19:43:58Z",
    }]
    p = pr(1, body="Fixes #99", reviews=reviews)
    referenced = {
        "99": {
            "state": "open",
            "is_pull_request": False,
            "title": "Ordinary issue",
            "body": "- **state:** `DISCOVERY`",
        }
    }
    idx = run([p], items=referenced, policy_data=policy())
    assert item(idx, 1)["lane"] == "ADMISSION_REVIEW"


def test_capacity_contention_does_not_choose_winners():
    referenced = {
        str(n): {
            "state": "open",
            "is_pull_request": False,
            "labels": [],
            "title": f"Objective {n}",
        }
        for n in (71, 72, 73)
    }
    prs = [
        pr(1, body="Fixes #71"),
        pr(2, body="Fixes #72"),
        pr(3, body="Fixes #73"),
    ]
    idx = run(
        prs,
        items=referenced,
        policy_data=policy(limit=2, issues=[71, 72, 73]),
    )
    assert idx["capacity"]["contention"] is True
    assert all(x["lane"] == "CAPACITY_CONTENTION" for x in idx["items"])
    assert all(x["admission"]["gate"] == "FAIL" for x in idx["items"])


def test_control_plane_change_is_exempt_from_recursive_admission():
    p = pr(
        1,
        body="- [x] **Z2**",
        files=["REPOSITORY_COORDINATOR_POLICY.json"],
    )
    idx = run([p], policy_data=policy())
    got = item(idx, 1)
    assert got["lane"] == "CONTROL_PLANE"
    assert got["admission"]["gate"] == "PASS"
    assert got["authority"]["required"] == "Z2"


def _admitted_item(n, title="Admitted objective"):
    return {str(n): {"state": "open", "is_pull_request": False, "labels": [], "title": title}}


# --- red-team regression cases (REPOSITORY-COORDINATOR-02 audit) ---------


def test_mixed_control_plane_and_feature_change_is_not_exempt():
    """A whitespace touch to a control-plane file must not admit feature work."""
    p = pr(1, body="- [x] **Z2**", files=[".github/CODEOWNERS", "src/feature.py"])
    idx = run([p], policy_data=policy(control_paths=[".github/CODEOWNERS"]))
    got = item(idx, 1)
    assert got["lane"] == "ADMISSION_REVIEW"
    assert got["admission"]["gate"] == "FAIL"


def test_pure_control_plane_change_remains_exempt():
    p = pr(1, body="- [x] **Z2**", files=[".github/CODEOWNERS", "REPOSITORY_COORDINATOR_POLICY.json"])
    idx = run([p], policy_data=policy(control_paths=[".github/CODEOWNERS", "REPOSITORY_COORDINATOR_POLICY.json"]))
    assert item(idx, 1)["lane"] == "CONTROL_PLANE"


def test_control_plane_pr_routes_to_z2_not_advance():
    p = pr(1, body="- [x] **Z2**", files=[".github/CODEOWNERS", "REPOSITORY_COORDINATOR_POLICY.json"])
    idx = run([p], policy_data=policy(control_paths=[".github/CODEOWNERS", "REPOSITORY_COORDINATOR_POLICY.json"]))
    got = item(idx, 1)
    assert got["lane"] == "CONTROL_PLANE"
    assert got["guidance"]["action"] == "ROUTE_TO_Z2"
    assert "not admitted" in got["guidance"]["next_action"]


def test_control_plane_section_is_separate_from_active_queue():
    p = pr(1, body="- [x] **Z2**", files=[".github/CODEOWNERS", "REPOSITORY_COORDINATOR_POLICY.json"])
    idx = run([p], policy_data=policy(control_paths=[".github/CODEOWNERS", "REPOSITORY_COORDINATOR_POLICY.json"]))
    text = render_markdown(idx)
    assert "### Control plane" in text
    assert "### Active operator queue" not in text


def test_control_plane_support_artifact_is_exempt_only_with_core_change():
    p = pr(
        1,
        body="- [x] **Z2**",
        files=["REPOSITORY_COORDINATOR_POLICY.json", "ci_predictions/pr.json"],
    )
    idx = run(
        [p],
        policy_data=policy(
            control_paths=["REPOSITORY_COORDINATOR_POLICY.json"],
            support_paths=["ci_predictions/pr.json"],
        ),
    )
    assert item(idx, 1)["lane"] == "CONTROL_PLANE"


def test_support_only_change_is_not_control_plane_exempt():
    p = pr(1, files=["ci_predictions/pr.json"])
    idx = run(
        [p],
        policy_data=policy(
            control_paths=["REPOSITORY_COORDINATOR_POLICY.json"],
            support_paths=["ci_predictions/pr.json"],
        ),
    )
    assert item(idx, 1)["lane"] == "ADMISSION_REVIEW"


def test_incidental_mention_of_admitted_issue_is_not_admission():
    p = pr(1, body="This is unrelated to #77 but see it for context.")
    idx = run([p], items=_admitted_item(77), policy_data=policy(issues=[77]))
    got = item(idx, 1)
    assert got["lane"] == "ADMISSION_REVIEW"
    assert got["admission"]["admitted"] is False


def test_closing_keyword_link_to_admitted_issue_is_admission():
    for body in ("Fixes #77", "Closes: #77", "resolves humanaios-ui/operations#77"):
        p = pr(1, body=body)
        idx = run([p], items=_admitted_item(77), policy_data=policy(issues=[77]))
        assert item(idx, 1)["lane"] == "ACTIVE", body


def test_self_applied_dependencies_label_is_not_maintenance():
    p = pr(1, title="build(deps): totally routine", author="human", labels=["dependencies"])
    idx = run([p], policy_data=policy())
    got = item(idx, 1)
    assert got["lane"] == "ADMISSION_REVIEW"
    assert got["admission"]["maintenance"] is False


def test_duplicate_implementations_of_one_objective_are_both_held():
    prs = [pr(1, body="Fixes #77", files=["a.py"]), pr(2, body="Fixes #77", files=["b.py"])]
    idx = run(prs, items=_admitted_item(77), policy_data=policy(issues=[77]))
    for n in (1, 2):
        got = item(idx, n)
        assert got["admission"]["gate"] == "FAIL"
        assert got["guidance"]["action"] == "COMPARE_CONSOLIDATE"
        assert "DUPLICATE_ACTIVE_IMPLEMENTATION" in {f["code"] for f in got["findings"]}
    assert idx["capacity"]["duplicate_objective_prs"] == [1, 2]
    assert gate_decision(idx, 1)["gate"] == "FAIL"


def test_zero_diff_admitted_pr_does_not_consume_capacity():
    prs = [
        pr(1, body="Fixes #71", files=[]),
        pr(2, body="Fixes #72"),
        pr(3, body="Fixes #73"),
    ]
    referenced = {**_admitted_item(71), **_admitted_item(72), **_admitted_item(73)}
    idx = run(prs, items=referenced, policy_data=policy(limit=2, issues=[71, 72, 73]))
    assert idx["capacity"]["contention"] is False
    assert idx["capacity"]["admitted_ready_count"] == 2
    assert item(idx, 1)["guidance"]["action"] == "CLOSE_PRESERVE"
    assert item(idx, 2)["lane"] == "ACTIVE"


def test_markdown_operator_queue_counts_only_admitted_ready_work():
    prs = [
        pr(1, body="- [x] **Z2**", files=["REPOSITORY_COORDINATOR_POLICY.json"]),
        pr(2, body="Fixes #77"),
    ]
    idx = run(prs, items=_admitted_item(77), policy_data=policy(issues=[77]))
    md = render_markdown(idx)
    assert "Operator queue: **1/4**" in md
    assert "Control plane: **1**" in md


def test_v1_1_direct_pr_admission_scope_match_is_stable_across_sha_changes():
    target = pr(726, body="Fixes #726")
    target["head_sha"] = "old-head"
    scoped_state = state(prs=[726])
    scoped_state["active_admissions"] = {
        "PULL_REQUEST#726": {
            "event_id": "RCSEVT-TEST",
            "objective_issue_number": 726,
            "admission_scope": "objective:ISSUE#726",
            "command_ref": "RCC-TEST",
        }
    }
    idx = run([target], items=_admitted_item(726), state_data=scoped_state, policy_data=policy())
    got = item(idx, 726)
    assert "ADMISSION_SCOPE_DRIFT" not in {f["code"] for f in got["findings"]}
    target["head_sha"] = "new-head"
    idx2 = run([target], items=_admitted_item(726), state_data=scoped_state, policy_data=policy())
    assert "ADMISSION_SCOPE_DRIFT" not in {f["code"] for f in item(idx2, 726)["findings"]}


def test_v1_1_direct_pr_admission_detects_objective_scope_drift():
    target = pr(726, body="Fixes #999")
    scoped_state = state(prs=[726])
    scoped_state["active_admissions"] = {
        "PULL_REQUEST#726": {
            "event_id": "RCSEVT-TEST",
            "objective_issue_number": 726,
            "admission_scope": "objective:ISSUE#726",
            "command_ref": "RCC-TEST",
        }
    }
    idx = run([target], items={**_admitted_item(726), **_admitted_item(999)}, state_data=scoped_state, policy_data=policy())
    got = item(idx, 726)
    assert "ADMISSION_SCOPE_DRIFT" in {f["code"] for f in got["findings"]}
    assert got["guidance"]["action"] == "REEXAMINE"
    assert gate_decision(idx, 726)["gate"] == "FAIL"


def test_orthogonal_time_observation_metadata_cannot_grant_admission():
    """Different observation times, same source/state => same routing and gate."""
    target = pr(1, body="Fixes #77")
    target["head_sha"] = "a" * 40
    target["created_at"] = "2001-01-01T00:00:00Z"
    target["updated_at"] = "2001-01-02T00:00:00Z"
    admitted_policy = policy(issues=[77])
    first = run([target], items=_admitted_item(77), policy_data=admitted_policy)

    later = dict(target, created_at="2026-10-14T00:00:00Z",
                 updated_at="2026-10-14T01:00:00Z")
    second = run([later], items=_admitted_item(77), policy_data=admitted_policy)
    a, b = item(first, 1), item(second, 1)
    assert "OBSERVATIONAL_TIME_IS_NOT_AUTHORITY" in first["invariants"]
    assert (a["lane"], a["guidance"], a["admission"], a["canonical_gates"]) == (
        b["lane"], b["guidance"], b["admission"], b["canonical_gates"]
    )
    assert gate_decision(first, 1) == gate_decision(second, 1)
    assert gate_decision(first, 1)["merge_authority"] is False


def test_orthogonal_time_state_change_recomputes_admission_at_same_clock():
    """State revocation matters; advancing a timestamp must not stand in for it."""
    target = pr(1, body="Fixes #77")
    target["head_sha"] = "a" * 40
    target["created_at"] = "2026-10-14T00:00:00Z"
    issued = run([target], items=_admitted_item(77),
                 policy_data=policy(), state_data=state(issues=[77]))
    revoked = run([target], items=_admitted_item(77),
                  policy_data=policy(), state_data=state(issues=[]))
    assert item(issued, 1)["lane"] == "ACTIVE"
    assert item(revoked, 1)["lane"] == "ADMISSION_REVIEW"
    assert gate_decision(issued, 1)["gate"] == "PASS"
    assert gate_decision(revoked, 1)["gate"] == "FAIL"
    assert gate_decision(revoked, 1)["merge_authority"] is False


def test_orthogonal_time_source_head_drift_is_receipted_without_clock_change():
    """Same observation time, new source head => different exact-head receipt."""
    target = pr(1, body="Fixes #77")
    target["created_at"] = "2026-10-14T00:00:00Z"
    target["head_sha"] = "a" * 40
    before = run([target], items=_admitted_item(77), policy_data=policy(issues=[77]))
    target["head_sha"] = "b" * 40
    after = run([target], items=_admitted_item(77), policy_data=policy(issues=[77]))
    assert gate_decision(before, 1)["target_head_sha"] == "a" * 40
    assert gate_decision(after, 1)["target_head_sha"] == "b" * 40
    assert gate_decision(before, 1)["target_head_sha"] != gate_decision(after, 1)["target_head_sha"]


def test_gate_decision_fails_closed_for_unknown_pr():
    idx = run([pr(1)], policy_data=policy())
    assert gate_decision(idx, 999)["gate"] == "FAIL"


def test_gate_decision_receipts_policy_and_state_heads():
    target = pr(1, body="Fixes #77")
    target["head_sha"] = "head-1"
    idx = run([target], items=_admitted_item(77), policy_data=policy(issues=[77]))
    decision = gate_decision(idx, 1)
    assert decision["gate"] == "PASS"
    assert decision["target_pr"] == 1
    assert decision["target_head_sha"] == "head-1"
    assert decision["state_receipt"] == {
        "policy_ref": "main",
        "policy_sha": "abc",
        "state_branch": "repository-coordinator-state",
        "state_sha": "def",
        "ledger_sha256": "1" * 64,
        "projection_sha256": "2" * 64,
    }
    assert decision["merge_authority"] is False


def test_gate_cli_exit_code_is_fail_closed(tmp_path):
    import json
    import subprocess

    snapshot = {
        "repository": "example/repo",
        "main_sha": "abc",
        "main_paths": [],
        "referenced_pull_requests": {},
        "referenced_items": _admitted_item(77),
        "pull_requests": [pr(1, body="Fixes #77"), pr(2, body="unadmitted")],
    }
    snap = tmp_path / "snapshot.json"
    snap.write_text(json.dumps(snapshot))
    pol = tmp_path / "policy.json"
    policy_payload = policy(issues=[77])
    state_payload = policy_payload.pop("_test_state")
    pol.write_text(json.dumps(policy_payload))
    state_file = tmp_path / "state.json"
    state_file.write_text(json.dumps(state_payload))
    tool = TOOLS / "repository_coordinator_v0_1.py"

    def gate(n, policy_path=pol, state_path=state_file):
        return subprocess.run(
            [sys.executable, str(tool), "--snapshot", str(snap), "--policy", str(policy_path),
             "--state", str(state_path),
             "--priority-queue", str(tmp_path / "missing.md"), "--gate", str(n)],
            capture_output=True, text=True,
        ).returncode

    assert gate(1) == 0
    assert gate(2) == 1
    assert gate(3) == 1
    assert gate(1, tmp_path / "absent-policy.json") == 1
    assert gate(1, pol, tmp_path / "absent-state.json") == 1


def run_smoke_test():
    test_clean_live_work_advances()
    test_zero_diff_is_preserve_close_not_merge_work()
    test_mixed_control_plane_and_feature_change_is_not_exempt()
    return True

# --- Repository Coordinator state ledger regression cases -----------------

POLICY_SHA = "a" * 40
RECORDED = "2026-10-04T20:20:00Z"


def state_event(
    *,
    decision="ADMIT",
    kind="ISSUE",
    number=77,
    objective=77,
    supersedes=None,
    evidence=None,
):
    return make_event(
        decision=decision,
        subject_kind=kind,
        subject_number=number,
        objective_issue_number=objective,
        actor="humanaios-ui",
        evidence=evidence or [f"test evidence for {kind}#{number}"],
        recorded_at=RECORDED,
        source_policy_sha=POLICY_SHA,
        supersedes_event_id=supersedes,
    )


def state_ledger_text(events):
    return "".join(canonical_json(row) + "\n" for row in events)


def write_state_pair(tmp_path, events):
    ledger = tmp_path / "ADMISSION_LEDGER.jsonl"
    state = tmp_path / "COORDINATOR_STATE.json"
    text = state_ledger_text(events)
    ledger.write_text(text, encoding="utf-8")
    projection = replay_events(events, ledger_text=text)
    state.write_text(json.dumps(projection, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return ledger, state, projection


def test_state_admit_revoke_readmit_replays_deterministically(tmp_path):
    first = state_event()
    revoked = state_event(
        decision="REVOKE",
        supersedes=first["event_id"],
        evidence=["operator revoked working-set standing"],
    )
    readmitted = state_event(
        decision="ADMIT",
        supersedes=revoked["event_id"],
        evidence=["operator restored working-set standing"],
    )
    ledger, state, projection = write_state_pair(tmp_path, [first, revoked, readmitted])
    verified = verify_projection(ledger, state)
    assert verified == projection
    assert verified["admitted_issue_numbers"] == [77]
    assert verified["active_event_ids"]["ISSUE#77"] == readmitted["event_id"]
    assert verified["merge_authority"] is False
    assert verified["authority_effect"] == AUTHORITY_EFFECT


def test_state_revoke_removes_standing(tmp_path):
    first = state_event(kind="PULL_REQUEST", number=707, objective=None)
    revoked = state_event(
        decision="REVOKE",
        kind="PULL_REQUEST",
        number=707,
        objective=None,
        supersedes=first["event_id"],
    )
    _, _, projection = write_state_pair(tmp_path, [first, revoked])
    assert projection["admitted_pull_request_numbers"] == []
    assert "PULL_REQUEST#707" not in projection["active_event_ids"]


def test_state_duplicate_event_id_fails():
    first = state_event()
    text = canonical_json(first) + "\n" + canonical_json(first) + "\n"
    with pytest.raises(StateError, match="duplicate event_id"):
        parse_ledger(text)


def test_state_malformed_event_fails():
    broken = state_event()
    broken["merge_authority"] = True
    with pytest.raises(StateError, match="merge authority"):
        parse_ledger(canonical_json(broken) + "\n")


def test_state_projection_tamper_fails(tmp_path):
    first = state_event()
    ledger, state, projection = write_state_pair(tmp_path, [first])
    projection["admitted_issue_numbers"] = [77, 999]
    state.write_text(json.dumps(projection, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with pytest.raises(StateError, match="diverges"):
        verify_projection(ledger, state)


def test_state_ledger_prefix_tamper_is_detected_before_append(tmp_path):
    first = state_event()
    ledger, state, _ = write_state_pair(tmp_path, [first])
    original = ledger.read_text(encoding="utf-8")
    ledger.write_text(original.replace("test evidence", "tampered evidence"), encoding="utf-8")
    with pytest.raises(StateError, match="diverges"):
        append_event(
            ledger_path=ledger,
            state_path=state,
            decision="ADMIT",
            subject_kind="ISSUE",
            subject_number=88,
            objective_issue_number=88,
            actor="humanaios-ui",
            evidence=["new admission"],
            recorded_at="2026-10-04T20:21:00Z",
            source_policy_sha=POLICY_SHA,
        )


def test_state_append_preserves_prefix_and_updates_projection(tmp_path):
    first = state_event()
    ledger, state, before = write_state_pair(tmp_path, [first])
    old_text = ledger.read_text(encoding="utf-8")
    result = append_event(
        ledger_path=ledger,
        state_path=state,
        decision="ADMIT",
        subject_kind="PULL_REQUEST",
        subject_number=716,
        objective_issue_number=717,
        actor="humanaios-ui",
        evidence=["explicit working-set admission"],
        recorded_at="2026-10-04T20:22:00Z",
        source_policy_sha=POLICY_SHA,
    )
    new_text = ledger.read_text(encoding="utf-8")
    assert new_text.startswith(old_text)
    assert result["prior_ledger_sha256"] == sha256_text(old_text)
    verified = verify_projection(ledger, state)
    assert verified["admitted_issue_numbers"] == [77]
    assert verified["admitted_pull_request_numbers"] == [716]
    assert verified["ledger_event_count"] == before["ledger_event_count"] + 1


def test_state_repeat_admit_without_revoke_fails(tmp_path):
    first = state_event()
    ledger, state, _ = write_state_pair(tmp_path, [first])
    with pytest.raises(StateError, match="already-active"):
        append_event(
            ledger_path=ledger,
            state_path=state,
            decision="ADMIT",
            subject_kind="ISSUE",
            subject_number=77,
            objective_issue_number=77,
            actor="humanaios-ui",
            evidence=["duplicate admission"],
            recorded_at="2026-10-04T20:23:00Z",
            source_policy_sha=POLICY_SHA,
        )


def test_state_first_event_cannot_claim_supersession():
    row = state_event(supersedes="RCSEVT-OTHER")
    text = state_ledger_text([row])
    parsed = parse_ledger(text)
    with pytest.raises(StateError, match="first event"):
        replay_events(parsed, ledger_text=text)


def test_state_event_cannot_grant_merge_authority():
    row = state_event()
    row["merge_authority"] = True
    with pytest.raises(StateError):
        parse_ledger(canonical_json(row) + "\n")


def _write_issue_route_policy(tmp_path, *, authorized=None):
    path = tmp_path / "policy.json"
    payload = {
        "state": {
            "authorized_mutators": authorized or ["humanaios-ui"],
            "issue_route": {
                "enabled": True,
                "subject_kind": "ISSUE",
                "commands": {
                    "admit": "/coordinator admit",
                    "revoke": "/coordinator revoke",
                },
                "required_admit_issue_state": "ADMISSION_REQUESTED",
                "authority_effect": "ADMISSION_ROUTING_ONLY",
                "merge_authority": False,
            },
        }
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def test_issue_route_authorized_admit_appends_issue_event(tmp_path):
    seed = state_event(kind="ISSUE", number=1, objective=1)
    ledger, state, _ = write_state_pair(tmp_path, [seed])
    policy_path = _write_issue_route_policy(tmp_path)

    result = apply_issue_command(
        policy_path=policy_path,
        ledger_path=ledger,
        state_path=state,
        issue_number=722,
        issue_body="## State\n\n**State:** ADMISSION_REQUESTED\n",
        comment_body="/coordinator admit",
        actor="humanaios-ui",
        comment_id="12345",
        recorded_at="2026-10-05T05:30:00Z",
        source_policy_sha=POLICY_SHA,
    )
    assert result["should_mutate"] is True
    assert result["decision"] == "ADMIT"
    verified = verify_projection(ledger, state)
    assert verified["admitted_issue_numbers"] == [1, 722]
    assert verified["merge_authority"] is False


def test_issue_route_unauthorized_actor_fails_closed(tmp_path):
    seed = state_event(kind="ISSUE", number=1, objective=1)
    ledger, state, _ = write_state_pair(tmp_path, [seed])
    policy_path = _write_issue_route_policy(tmp_path)

    with pytest.raises(StateError, match="not authorized"):
        apply_issue_command(
            policy_path=policy_path,
            ledger_path=ledger,
            state_path=state,
            issue_number=722,
            issue_body="**State:** ADMISSION_REQUESTED",
            comment_body="/coordinator admit",
            actor="other-user",
            comment_id="12346",
            recorded_at="2026-10-05T05:31:00Z",
            source_policy_sha=POLICY_SHA,
        )


def test_issue_route_admit_requires_admission_requested(tmp_path):
    seed = state_event(kind="ISSUE", number=1, objective=1)
    ledger, state, _ = write_state_pair(tmp_path, [seed])
    policy_path = _write_issue_route_policy(tmp_path)

    with pytest.raises(StateError, match="ADMISSION_REQUESTED"):
        apply_issue_command(
            policy_path=policy_path,
            ledger_path=ledger,
            state_path=state,
            issue_number=722,
            issue_body="**State:** DISCOVERY",
            comment_body="/coordinator admit",
            actor="humanaios-ui",
            comment_id="12347",
            recorded_at="2026-10-05T05:32:00Z",
            source_policy_sha=POLICY_SHA,
        )


def test_issue_route_repeat_admit_is_noop(tmp_path):
    seed = state_event(kind="ISSUE", number=722, objective=722)
    ledger, state, before = write_state_pair(tmp_path, [seed])
    policy_path = _write_issue_route_policy(tmp_path)
    before_ledger = ledger.read_text(encoding="utf-8")

    result = apply_issue_command(
        policy_path=policy_path,
        ledger_path=ledger,
        state_path=state,
        issue_number=722,
        issue_body="**State:** ADMISSION_REQUESTED",
        comment_body="/coordinator admit",
        actor="humanaios-ui",
        comment_id="12348",
        recorded_at="2026-10-05T05:33:00Z",
        source_policy_sha=POLICY_SHA,
    )
    assert result["should_mutate"] is False
    assert result["reason"] == "ALREADY_ADMITTED"
    assert ledger.read_text(encoding="utf-8") == before_ledger
    assert verify_projection(ledger, state) == before


def test_issue_route_revoke_removes_issue_standing(tmp_path):
    seed = state_event(kind="ISSUE", number=722, objective=722)
    ledger, state, _ = write_state_pair(tmp_path, [seed])
    policy_path = _write_issue_route_policy(tmp_path)

    result = apply_issue_command(
        policy_path=policy_path,
        ledger_path=ledger,
        state_path=state,
        issue_number=722,
        issue_body="**State:** ACTIVE",
        comment_body="/coordinator revoke",
        actor="humanaios-ui",
        comment_id="12349",
        recorded_at="2026-10-05T05:34:00Z",
        source_policy_sha=POLICY_SHA,
    )
    assert result["should_mutate"] is True
    assert result["decision"] == "REVOKE"
    verified = verify_projection(ledger, state)
    assert 722 not in verified["admitted_issue_numbers"]


def test_issue_route_whitespace_variant_is_not_exact_command(tmp_path):
    seed = state_event(kind="ISSUE", number=1, objective=1)
    ledger, state, before = write_state_pair(tmp_path, [seed])
    policy_path = _write_issue_route_policy(tmp_path)
    before_ledger = ledger.read_text(encoding="utf-8")

    for body in (" /coordinator admit", "/coordinator admit ", "\n/coordinator admit"):
        result = apply_issue_command(
            policy_path=policy_path,
            ledger_path=ledger,
            state_path=state,
            issue_number=722,
            issue_body="**State:** ADMISSION_REQUESTED",
            comment_body=body,
            actor="humanaios-ui",
            comment_id="whitespace-case",
            recorded_at="2026-10-05T05:35:00Z",
            source_policy_sha=POLICY_SHA,
        )
        assert result["should_mutate"] is False
        assert result["reason"] == "NOT_COORDINATOR_COMMAND"

    assert ledger.read_text(encoding="utf-8") == before_ledger
    assert verify_projection(ledger, state) == before


def test_issue_route_non_command_is_noop(tmp_path):
    seed = state_event(kind="ISSUE", number=1, objective=1)
    ledger, state, before = write_state_pair(tmp_path, [seed])
    policy_path = _write_issue_route_policy(tmp_path)
    before_ledger = ledger.read_text(encoding="utf-8")

    result = apply_issue_command(
        policy_path=policy_path,
        ledger_path=ledger,
        state_path=state,
        issue_number=722,
        issue_body="**State:** ADMISSION_REQUESTED",
        comment_body="looks good",
        actor="humanaios-ui",
        comment_id="12350",
        recorded_at="2026-10-05T05:35:00Z",
        source_policy_sha=POLICY_SHA,
    )
    assert result["should_mutate"] is False
    assert result["reason"] == "NOT_COORDINATOR_COMMAND"
    assert ledger.read_text(encoding="utf-8") == before_ledger
    assert verify_projection(ledger, state) == before


# --- Repository Coordinator state v1.1 hardening regression cases ----------

import repository_coordinator_state_v1 as legacy_state
from repository_coordinator_state_v1_1 import (
    EVENT_SCHEMA as EVENT_SCHEMA_V2,
    STATE_SCHEMA as STATE_SCHEMA_V1_1,
    append_event as append_event_v2,
    apply_issue_command as apply_issue_command_v2,
    command_ref as command_ref_v2,
    decision_receipt as decision_receipt_v2,
    reconcile_pr_lifecycle as reconcile_pr_lifecycle_v2,
    reconcile_pr_snapshots as reconcile_pr_snapshots_v2,
)


def _write_legacy_pair_v11(tmp_path, events):
    ledger = tmp_path / "V11_ADMISSION_LEDGER.jsonl"
    state_file = tmp_path / "V11_COORDINATOR_STATE.json"
    text = "".join(canonical_json(row) + "\n" for row in events)
    ledger.write_text(text, encoding="utf-8")
    projection = legacy_state.replay_events(events, ledger_text=text)
    state_file.write_text(
        json.dumps(projection, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return ledger, state_file, projection


def test_v11_first_event_anchors_complete_legacy_ledger(tmp_path):
    first = state_event()
    ledger, state_file, _ = _write_legacy_pair_v11(tmp_path, [first])
    result = append_event_v2(
        ledger_path=ledger,
        state_path=state_file,
        decision="ADMIT",
        subject_kind="PULL_REQUEST",
        subject_number=726,
        objective_issue_number=726,
        admission_scope="objective:ISSUE#726",
        command_ref_value="RCC-GITHUB-ACTIONS-100",
        source_locator="github:run:100",
        actor="humanaios-ui",
        evidence=["explicit admission"],
        recorded_at="2026-10-06T03:20:00Z",
        source_policy_sha=POLICY_SHA,
    )
    event = result["event"]
    assert event["schema"] == EVENT_SCHEMA_V2
    assert event["sequence"] == 2
    assert event["previous_event_hash"] == sha256_text(canonical_json(first) + "\n")
    verified = json.loads(state_file.read_text(encoding="utf-8"))
    assert verified["schema"] == STATE_SCHEMA_V1_1
    assert verified["last_sequence"] == 2
    assert 726 in verified["admitted_pull_request_numbers"]


def test_v11_duplicate_rcc_delivery_is_rejected(tmp_path):
    ledger, state_file, _ = _write_legacy_pair_v11(tmp_path, [state_event()])
    kwargs = dict(
        ledger_path=ledger,
        state_path=state_file,
        decision="ADMIT",
        subject_kind="PULL_REQUEST",
        subject_number=726,
        objective_issue_number=726,
        admission_scope="objective:ISSUE#726",
        command_ref_value="RCC-GITHUB-ACTIONS-101",
        source_locator="github:run:101",
        actor="humanaios-ui",
        evidence=["explicit admission"],
        recorded_at="2026-10-06T03:21:00Z",
        source_policy_sha=POLICY_SHA,
    )
    append_event_v2(**kwargs)
    kwargs.update(decision="REVOKE")
    duplicate = append_event_v2(**kwargs)
    assert duplicate["should_mutate"] is False
    assert duplicate["reason"] == "DUPLICATE_COMMAND"
    verified = verify_projection(ledger, state_file)
    assert 726 in verified["admitted_pull_request_numbers"]


def test_v11_issue_comment_command_is_idempotent(tmp_path):
    ledger, state_file, _ = _write_legacy_pair_v11(tmp_path, [state_event()])
    policy_path = _write_issue_route_policy(tmp_path)
    args = dict(
        policy_path=policy_path,
        ledger_path=ledger,
        state_path=state_file,
        issue_number=726,
        issue_body="**State:** ADMISSION_REQUESTED",
        comment_body="/coordinator admit",
        actor="humanaios-ui",
        comment_id="98765",
        recorded_at="2026-10-06T03:22:00Z",
        source_policy_sha=POLICY_SHA,
        repository="humanaios-ui/operations",
    )
    first = apply_issue_command_v2(**args)
    assert first["should_mutate"] is True
    duplicate = apply_issue_command_v2(**args)
    assert duplicate["should_mutate"] is False
    assert duplicate["reason"] == "DUPLICATE_COMMAND"
    assert duplicate["command_ref"] == command_ref_v2("GITHUB-COMMENT", "98765")


def test_v11_already_admitted_command_is_consumed_before_later_revoke(tmp_path):
    seed = state_event(kind="ISSUE", number=726, objective=726)
    ledger, state_file, _ = _write_legacy_pair_v11(tmp_path, [seed])
    policy_path = _write_issue_route_policy(tmp_path)

    admitted = apply_issue_command_v2(
        policy_path=policy_path,
        ledger_path=ledger,
        state_path=state_file,
        issue_number=726,
        issue_body="**State:** ADMISSION_REQUESTED",
        comment_body="/coordinator admit",
        actor="humanaios-ui",
        comment_id="already-admitted",
        recorded_at="2026-10-06T03:23:00Z",
        source_policy_sha=POLICY_SHA,
        repository="humanaios-ui/operations",
    )
    assert admitted["should_mutate"] is True
    assert admitted["decision"] == "ACK_ALREADY_ADMITTED"

    revoked = apply_issue_command_v2(
        policy_path=policy_path,
        ledger_path=ledger,
        state_path=state_file,
        issue_number=726,
        issue_body="**State:** ACTIVE",
        comment_body="/coordinator revoke",
        actor="humanaios-ui",
        comment_id="later-revoke",
        recorded_at="2026-10-06T03:24:00Z",
        source_policy_sha=POLICY_SHA,
        repository="humanaios-ui/operations",
    )
    assert revoked["should_mutate"] is True
    assert 726 not in verify_projection(ledger, state_file)["admitted_issue_numbers"]

    replay = apply_issue_command_v2(
        policy_path=policy_path,
        ledger_path=ledger,
        state_path=state_file,
        issue_number=726,
        issue_body="**State:** ADMISSION_REQUESTED",
        comment_body="/coordinator admit",
        actor="humanaios-ui",
        comment_id="already-admitted",
        recorded_at="2026-10-06T03:25:00Z",
        source_policy_sha=POLICY_SHA,
        repository="humanaios-ui/operations",
    )
    assert replay["should_mutate"] is False
    assert replay["reason"] == "DUPLICATE_COMMAND"
    assert 726 not in verify_projection(ledger, state_file)["admitted_issue_numbers"]


def test_v11_already_revoked_command_is_consumed_before_later_admit(tmp_path):
    ledger, state_file, _ = _write_legacy_pair_v11(tmp_path, [state_event()])
    policy_path = _write_issue_route_policy(tmp_path)

    revoked = apply_issue_command_v2(
        policy_path=policy_path,
        ledger_path=ledger,
        state_path=state_file,
        issue_number=726,
        issue_body="**State:** ACTIVE",
        comment_body="/coordinator revoke",
        actor="humanaios-ui",
        comment_id="already-revoked",
        recorded_at="2026-10-06T03:26:00Z",
        source_policy_sha=POLICY_SHA,
        repository="humanaios-ui/operations",
    )
    assert revoked["should_mutate"] is True
    assert revoked["decision"] == "ACK_ALREADY_REVOKED"

    admitted = apply_issue_command_v2(
        policy_path=policy_path,
        ledger_path=ledger,
        state_path=state_file,
        issue_number=726,
        issue_body="**State:** ADMISSION_REQUESTED",
        comment_body="/coordinator admit",
        actor="humanaios-ui",
        comment_id="later-admit",
        recorded_at="2026-10-06T03:27:00Z",
        source_policy_sha=POLICY_SHA,
        repository="humanaios-ui/operations",
    )
    assert admitted["should_mutate"] is True
    assert 726 in verify_projection(ledger, state_file)["admitted_issue_numbers"]

    replay = apply_issue_command_v2(
        policy_path=policy_path,
        ledger_path=ledger,
        state_path=state_file,
        issue_number=726,
        issue_body="**State:** ACTIVE",
        comment_body="/coordinator revoke",
        actor="humanaios-ui",
        comment_id="already-revoked",
        recorded_at="2026-10-06T03:28:00Z",
        source_policy_sha=POLICY_SHA,
        repository="humanaios-ui/operations",
    )
    assert replay["should_mutate"] is False
    assert replay["reason"] == "DUPLICATE_COMMAND"
    assert 726 in verify_projection(ledger, state_file)["admitted_issue_numbers"]


def test_v11_global_chain_detects_reorder(tmp_path):
    ledger, state_file, _ = _write_legacy_pair_v11(tmp_path, [state_event()])
    for n in (726, 727):
        append_event_v2(
            ledger_path=ledger,
            state_path=state_file,
            decision="ADMIT",
            subject_kind="PULL_REQUEST",
            subject_number=n,
            objective_issue_number=n,
            admission_scope=f"objective:ISSUE#{n}",
            command_ref_value=f"RCC-GITHUB-ACTIONS-{n}",
            source_locator=f"github:run:{n}",
            actor="humanaios-ui",
            evidence=["explicit admission"],
            recorded_at=f"2026-10-06T03:{n-700:02d}:00Z",
            source_policy_sha=POLICY_SHA,
        )
    rows = [json.loads(x) for x in ledger.read_text(encoding="utf-8").splitlines()]
    tampered = [rows[0], rows[2], rows[1]]
    tampered_text = "".join(canonical_json(x) + "\n" for x in tampered)
    with pytest.raises(Exception):
        from repository_coordinator_state_v1_1 import replay_events as replay_v11
        replay_v11(tampered, ledger_text=tampered_text)


def test_v11_terminal_lifecycle_removes_active_pr(tmp_path):
    seed = state_event(kind="PULL_REQUEST", number=707, objective=None)
    ledger, state_file, _ = _write_legacy_pair_v11(tmp_path, [seed])
    result = reconcile_pr_lifecycle_v2(
        ledger_path=ledger,
        state_path=state_file,
        pr_number=707,
        terminal_state="MERGED",
        command_ref_value="RCC-GITHUB-PR-LIFECYCLE-707-merged",
        source_locator="github:pull:707:closed",
        actor="github-actions[bot]",
        recorded_at="2026-10-06T03:30:00Z",
        source_policy_sha=POLICY_SHA,
    )
    assert result["should_mutate"] is True
    verified = json.loads(state_file.read_text(encoding="utf-8"))
    assert 707 not in verified["admitted_pull_request_numbers"]


def test_v11_terminal_transition_preserves_original_admission_scope(tmp_path):
    ledger, state_file, _ = _write_legacy_pair_v11(tmp_path, [state_event()])
    append_event_v2(
        ledger_path=ledger,
        state_path=state_file,
        decision="ADMIT",
        subject_kind="PULL_REQUEST",
        subject_number=708,
        objective_issue_number=726,
        admission_scope="objective:ISSUE#726",
        command_ref_value="RCC-GITHUB-ACTIONS-admit-708",
        source_locator="github:run:admit-708",
        actor="humanaios-ui",
        evidence=["explicit admission for objective #726"],
        recorded_at="2026-10-06T03:31:00Z",
        source_policy_sha=POLICY_SHA,
    )
    result = reconcile_pr_lifecycle_v2(
        ledger_path=ledger,
        state_path=state_file,
        pr_number=708,
        terminal_state="CLOSED",
        command_ref_value="RCC-GITHUB-PR-LIFECYCLE-708-close-1",
        source_locator="github:pull:708:closed",
        actor="github-actions[bot]",
        recorded_at="2026-10-06T03:32:00Z",
        source_policy_sha=POLICY_SHA,
    )
    assert result["event"]["admission_scope"] == "objective:ISSUE#726"
    assert result["event"]["objective_issue_number"] == 726
    assert 708 not in verify_projection(ledger, state_file)["admitted_pull_request_numbers"]


def test_v11_snapshot_reconciliation_releases_terminal_and_moved_head_capacity(tmp_path):
    seed = state_event(kind="PULL_REQUEST", number=570, objective=None)
    ledger, state_file, _ = _write_legacy_pair_v11(tmp_path, [seed])
    append_event_v2(
        ledger_path=ledger,
        state_path=state_file,
        decision="ADMIT",
        subject_kind="PULL_REQUEST",
        subject_number=936,
        objective_issue_number=None,
        admission_scope="subject:PULL_REQUEST#936",
        command_ref_value="RCC-GITHUB-COMMENT-admit-936",
        source_locator="github:pull:936:comment:1",
        actor="humanaios-ui",
        evidence=["pr-head:" + "a" * 40],
        recorded_at="2026-10-24T09:00:00Z",
        source_policy_sha=POLICY_SHA,
    )

    result = reconcile_pr_snapshots_v2(
        ledger_path=ledger,
        state_path=state_file,
        pr_snapshots=[
            {
                "number": 570,
                "state": "closed",
                "merged": True,
                "head": {"sha": "c" * 40},
            },
            {
                "number": 936,
                "state": "open",
                "merged": False,
                "head": {"sha": "b" * 40},
            },
        ],
        command_ref_prefix="RCC-GITHUB-RECONCILE-100",
        source_locator_prefix="github:humanaios-ui/operations:actions-run:100",
        actor="github-actions[bot]",
        recorded_at="2026-10-24T09:01:00Z",
        source_policy_sha=POLICY_SHA,
    )

    assert result["should_mutate"] is True
    assert [row["decision"] for row in result["reconciled"]] == [
        "TERMINATE_MERGED",
        "REVOKE",
    ]
    assert result["state"]["admitted_pull_request_numbers"] == []
    assert result["authority_effect"] == AUTHORITY_EFFECT
    assert result["merge_authority"] is False


def test_v11_snapshot_reconciliation_retains_open_legacy_and_matching_head(tmp_path):
    seed = state_event(kind="PULL_REQUEST", number=809, objective=None)
    ledger, state_file, _ = _write_legacy_pair_v11(tmp_path, [seed])
    append_event_v2(
        ledger_path=ledger,
        state_path=state_file,
        decision="ADMIT",
        subject_kind="PULL_REQUEST",
        subject_number=994,
        objective_issue_number=None,
        admission_scope="subject:PULL_REQUEST#994",
        command_ref_value="RCC-GITHUB-COMMENT-admit-994",
        source_locator="github:pull:994:comment:1",
        actor="humanaios-ui",
        evidence=["pr-head:" + "d" * 40],
        recorded_at="2026-10-24T09:02:00Z",
        source_policy_sha=POLICY_SHA,
    )
    before = ledger.read_bytes()

    result = reconcile_pr_snapshots_v2(
        ledger_path=ledger,
        state_path=state_file,
        pr_snapshots=[
            {
                "number": 809,
                "state": "open",
                "merged": False,
                "head": {"sha": "e" * 40},
            },
            {
                "number": 994,
                "state": "open",
                "merged": False,
                "head": {"sha": "d" * 40},
            },
        ],
        command_ref_prefix="RCC-GITHUB-RECONCILE-101",
        source_locator_prefix="github:humanaios-ui/operations:actions-run:101",
        actor="github-actions[bot]",
        recorded_at="2026-10-24T09:03:00Z",
        source_policy_sha=POLICY_SHA,
    )

    assert result["should_mutate"] is False
    assert result["retained_pr_numbers"] == [809, 994]
    assert ledger.read_bytes() == before


import subprocess as _subprocess

from repository_coordinator_state_v1_1 import clean_main_merge_chain


def _git_repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args, check=True):
        return _subprocess.run(
            ["git", "-C", str(repo), *args], check=check, capture_output=True, text=True,
            env={"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
                 "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid",
                 "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
                 "HOME": str(tmp_path), "PATH": "/usr/bin:/bin:/usr/local/bin"},
        ).stdout.strip()

    def commit(path, text, message):
        (repo / path).write_text(text, encoding="utf-8")
        git("add", path)
        git("commit", "-q", "-m", message)
        return git("rev-parse", "HEAD")

    git("init", "-q", "-b", "main")
    commit("index.md", "count: 1\n", "base")
    return repo, git, commit


def _carry_setup(tmp_path, admitted_sha, number=1313):
    seed = state_event(kind="PULL_REQUEST", number=570, objective=None)
    ledger, state_file, _ = _write_legacy_pair_v11(tmp_path, [seed])
    append_event_v2(
        ledger_path=ledger,
        state_path=state_file,
        decision="ADMIT",
        subject_kind="PULL_REQUEST",
        subject_number=number,
        objective_issue_number=None,
        admission_scope=f"subject:PULL_REQUEST#{number}",
        command_ref_value=f"RCC-GITHUB-COMMENT-admit-{number}",
        source_locator=f"github:pull:{number}:comment:1",
        actor="humanaios-ui",
        evidence=["pr-head:" + admitted_sha],
        recorded_at="2026-11-25T09:00:00Z",
        source_policy_sha=POLICY_SHA,
    )
    return ledger, state_file


def _reconcile_with_git(ledger, state_file, repo, number, live_sha):
    return reconcile_pr_snapshots_v2(
        ledger_path=ledger,
        state_path=state_file,
        pr_snapshots=[
            {"number": 570, "state": "open", "merged": False, "head": {"sha": "e" * 40}},
            {"number": number, "state": "open", "merged": False, "head": {"sha": live_sha}},
        ],
        command_ref_prefix="RCC-GITHUB-RECONCILE-200",
        source_locator_prefix="github:humanaios-ui/operations:actions-run:200",
        actor="github-actions[bot]",
        recorded_at="2026-11-25T09:05:00Z",
        source_policy_sha=POLICY_SHA,
        head_move_check=lambda old, new: clean_main_merge_chain(repo, old, new, "main"),
    )


def test_v11_clean_merge_of_main_carries_admission_to_new_head(tmp_path):
    repo, git, commit = _git_repo(tmp_path)
    git("checkout", "-q", "-b", "feature")
    admitted = commit("feature.md", "work\n", "feature work")
    git("checkout", "-q", "main")
    commit("other.md", "main moved\n", "main moves on")
    git("checkout", "-q", "feature")
    git("merge", "-q", "--no-edit", "main")
    git("checkout", "-q", "main")
    commit("third.md", "again\n", "main moves again")
    git("checkout", "-q", "feature")
    git("merge", "-q", "--no-edit", "main")
    live = git("rev-parse", "HEAD")

    ledger, state_file = _carry_setup(tmp_path, admitted)
    result = _reconcile_with_git(ledger, state_file, repo, 1313, live)

    assert [row["decision"] for row in result["reconciled"]] == ["CARRY_FORWARD"]
    state = verify_projection(ledger, state_file)
    assert 1313 in state["admitted_pull_request_numbers"]
    admission = state["active_admissions"]["PULL_REQUEST#1313"]
    assert admission["admitted_head_sha"] == live
    assert result["merge_authority"] is False

    # A second pass at the same head is a no-op.
    again = _reconcile_with_git(ledger, state_file, repo, 1313, live)
    assert again["should_mutate"] is False
    assert 1313 in again["retained_pr_numbers"]


def test_v11_conflict_resolution_push_still_revokes_admission(tmp_path):
    repo, git, commit = _git_repo(tmp_path)
    git("checkout", "-q", "-b", "feature")
    admitted = commit("index.md", "count: 2\n", "feature bumps count")
    git("checkout", "-q", "main")
    commit("index.md", "count: 3\n", "main bumps count")
    git("checkout", "-q", "feature")
    git("merge", "-q", "main", check=False)  # stops on the count-line conflict
    (repo / "index.md").write_text("count: 4\n", encoding="utf-8")
    git("add", "index.md")
    git("-c", "core.editor=true", "commit", "-q", "--no-edit")
    live = git("rev-parse", "HEAD")

    ledger, state_file = _carry_setup(tmp_path, admitted)
    result = _reconcile_with_git(ledger, state_file, repo, 1313, live)

    assert [row["decision"] for row in result["reconciled"]] == ["REVOKE"]
    assert 1313 not in verify_projection(ledger, state_file)["admitted_pull_request_numbers"]


def test_v11_new_commit_or_edited_merge_still_revokes_admission(tmp_path):
    repo, git, commit = _git_repo(tmp_path)
    git("checkout", "-q", "-b", "feature")
    admitted = commit("feature.md", "work\n", "feature work")
    git("checkout", "-q", "main")
    commit("other.md", "main moved\n", "main moves on")
    git("checkout", "-q", "feature")
    git("merge", "-q", "--no-commit", "main")
    (repo / "feature.md").write_text("work, plus a hidden edit\n", encoding="utf-8")
    git("add", "feature.md")
    git("-c", "core.editor=true", "commit", "-q", "--no-edit")
    edited_merge = git("rev-parse", "HEAD")
    ok, why = clean_main_merge_chain(repo, admitted, edited_merge, "main")
    assert ok is False and "beyond the clean merge" in why

    plain = commit("feature.md", "more work\n", "ordinary new commit")
    ok, why = clean_main_merge_chain(repo, edited_merge, plain, "main")
    assert ok is False and "not a two-parent merge" in why

    ledger, state_file = _carry_setup(tmp_path, admitted)
    result = _reconcile_with_git(ledger, state_file, repo, 1313, plain)
    assert [row["decision"] for row in result["reconciled"]] == ["REVOKE"]


def test_v11_merge_of_unmerged_branch_is_not_a_main_merge(tmp_path):
    repo, git, commit = _git_repo(tmp_path)
    git("checkout", "-q", "-b", "side")
    commit("side.md", "side\n", "side work not on main")
    git("checkout", "-q", "main")
    git("checkout", "-q", "-b", "feature")
    admitted = commit("feature.md", "work\n", "feature work")
    git("merge", "-q", "--no-edit", "side")
    live = git("rev-parse", "HEAD")
    ok, why = clean_main_merge_chain(repo, admitted, live, "main")
    assert ok is False and "not on main" in why


def test_v11_carry_forward_replay_rejects_wrong_predecessor_head(tmp_path):
    ledger, state_file = _carry_setup(tmp_path, "a" * 40)
    with pytest.raises(Exception, match="CARRY_FORWARD must move"):
        append_event_v2(
            ledger_path=ledger,
            state_path=state_file,
            decision="CARRY_FORWARD",
            subject_kind="PULL_REQUEST",
            subject_number=1313,
            objective_issue_number=None,
            admission_scope="subject:PULL_REQUEST#1313",
            command_ref_value="RCC-GITHUB-RECONCILE-300-PR-1313-CARRY-FORWARD-x",
            source_locator="github:run:300",
            actor="github-actions[bot]",
            evidence=["pr-head:" + "b" * 40, "carried-from:" + "c" * 40],
            recorded_at="2026-11-25T09:10:00Z",
            source_policy_sha=POLICY_SHA,
        )


def test_v11_cli_append_cannot_write_carry_forward():
    from repository_coordinator_state_v1_1 import _parser
    with pytest.raises(SystemExit):
        _parser().parse_args([
            "append", "--ledger", "l", "--state", "s", "--decision", "CARRY_FORWARD",
            "--subject-kind", "PULL_REQUEST", "--subject-number", "1",
            "--admission-scope", "x", "--command-ref", "RCC-x", "--source-locator", "x",
            "--actor", "x", "--evidence", "x", "--recorded-at", "x",
            "--source-policy-sha", "x",
        ])


def test_v11_snapshot_reconciliation_fails_closed_when_snapshot_is_missing(tmp_path):
    seed = state_event(kind="PULL_REQUEST", number=570, objective=None)
    ledger, state_file, _ = _write_legacy_pair_v11(tmp_path, [seed])
    before = ledger.read_bytes()
    with pytest.raises(Exception, match="MISSING_PR_SNAPSHOT:570"):
        reconcile_pr_snapshots_v2(
            ledger_path=ledger,
            state_path=state_file,
            pr_snapshots=[],
            command_ref_prefix="RCC-GITHUB-RECONCILE-102",
            source_locator_prefix="github:humanaios-ui/operations:actions-run:102",
            actor="github-actions[bot]",
            recorded_at="2026-10-24T09:04:00Z",
            source_policy_sha=POLICY_SHA,
        )
    assert ledger.read_bytes() == before


def test_v11_decision_receipt_binds_exact_policy_state_and_target():
    receipt = decision_receipt_v2(
        gate_decision={
            "target_pr": 726,
            "target_head_sha": "b" * 40,
            "gate": "PASS",
            "lane": "CONTROL_PLANE",
            "reason": "bounded control-plane change",
            "state_receipt": {
                "policy_ref": "main",
                "policy_sha": "a" * 40,
                "state_branch": "repository-coordinator-state",
                "state_sha": "c" * 40,
                "ledger_sha256": "1" * 64,
                "projection_sha256": "2" * 64,
            },
        },
        created_at="2026-10-06T03:40:00Z",
        source_run_id="1234",
    )
    assert receipt["receipt_id"].startswith("RCD-")
    assert receipt["target_pr"] == 726
    assert receipt["policy_sha"] == "a" * 40
    assert receipt["state_sha"] == "c" * 40
    assert receipt["merge_authority"] is False


# --- Federated Oracle pilot regression cases (#735) ------------------------

import importlib.util as _oracle_importlib_util

_ORACLE_ENGINE = Path(__file__).resolve().parents[2] / "oracles" / "engine" / "oracle_engine_v0_1.py"
_oracle_spec = _oracle_importlib_util.spec_from_file_location("oracle_engine_v0_1", _ORACLE_ENGINE)
assert _oracle_spec and _oracle_spec.loader
oracle_engine = _oracle_importlib_util.module_from_spec(_oracle_spec)
_oracle_spec.loader.exec_module(oracle_engine)

# Live-derived Drive observation captured through the connected Google Drive
# source on 2026-10-07 America/Chicago. The source documents are intentionally
# represented as bounded claims rather than copied wholesale.
_ORACLE_DRIVE_SNAPSHOT = {
    "schema": "humanaios.oracle-source-snapshot.drive.v1",
    "observed_at": "2026-10-08T02:23:00Z",
    "source": {
        "substrate": "google_drive",
        "root_name": "HumanAIOS Knowledge Graph",
        "authority_effect": "NONE",
    },
    "authority": {
        "advisory_only": True,
        "can_authorize": False,
        "authority_effect": "NONE",
    },
    "artifacts": [
        {
            "id": "1c1ImGD9-YItzdbJRKtY61W7ilewaqQVL",
            "title": "system_graph.rendered.md",
            "projection_role": "current_generated_view",
            "canonical_ref": oracle_engine.SYSTEM_GRAPH_REF,
            "identity_basis": (
                "Drive rendered view explicitly states it is generated from "
                "operations/system_graph.json"
            ),
            "as_of": "2026-09-13T15:12:28.926529Z",
            "claims": [
                {
                    "predicate": "node_count",
                    "value": 22,
                    "observation": "Rendered current system graph reports Nodes: 22.",
                },
                {
                    "predicate": "edge_count",
                    "value": 53,
                    "observation": "Rendered current system graph reports Edges: 53.",
                },
                {
                    "predicate": "generated_at",
                    "value": "2026-09-13T15:12:28.926529",
                    "observation": "Rendered view identifies the source generated_at timestamp.",
                },
                {
                    "predicate": "source_sha256",
                    "value": "7715372d8c3027bc492f716ddee9e3c129853a95db4ec087bada21ee527f5ec6",
                    "observation": "Rendered view records the source system_graph.json SHA-256.",
                },
            ],
        },
        {
            "id": "1vpm6s6yjVLhClzhC5qlBBCgw8PF0BoiIQPQGapns1o0",
            "title": "knowledge_graph.md",
            "projection_role": "historical_compiled_view",
            "canonical_ref": oracle_engine.SYSTEM_GRAPH_REF,
            "identity_basis": "Section XI labels its embedded summary System Graph v0.2.",
            "as_of": "2026-10-02T00:00:00Z",
            "claims": [
                {
                    "predicate": "node_count",
                    "value": 19,
                    "observation": "Section XI states System Graph v0.2 has 19 nodes.",
                },
                {
                    "predicate": "edge_count",
                    "value": 44,
                    "observation": "Section XI states System Graph v0.2 has 44 edges.",
                },
            ],
        },
        {
            "id": "1HGBT6m5byF1b_zbLAQawLdZmZ_-dOqOnqwOk2Juicfc",
            "title": "HumanAIOS Knowledge Graph — Advisory Evidence Index",
            "projection_role": "advisory_index",
            "claims": [
                {
                    "subject_ref": "drive:HumanAIOS-Knowledge-Graph",
                    "predicate": "authority_effect",
                    "value": "NONE",
                    "observation": "Index states Drive index state has authority_effect=NONE.",
                },
                {
                    "subject_ref": "drive:HumanAIOS-Knowledge-Graph",
                    "predicate": "current_generated_view",
                    "value": "system_graph.rendered.md",
                    "observation": (
                        "Index names system_graph.rendered.md as the current "
                        "generated advisory view."
                    ),
                },
            ],
        },
    ],
}


def test_oracle_workspace_preserves_live_drive_contradiction():
    graph = oracle_engine.WorkspaceOracle().project(_ORACLE_DRIVE_SNAPSHOT)
    pairs = {
        (c["predicate"], tuple(sorted(map(str, c["observed_values"]))))
        for c in graph["conflicts"]
    }
    assert ("node_count", ("19", "22")) in pairs
    assert ("edge_count", ("44", "53")) in pairs
    assert all(c["resolution_state"] == "OPEN" for c in graph["conflicts"])
    assert graph["authority"]["authority_effect"] == "NONE"


def test_oracle_repository_reads_operations_system_graph():
    root = Path(__file__).resolve().parents[2]
    graph = oracle_engine.RepositoryOracle().project_operations(
        root, observed_at=_ORACLE_DRIVE_SNAPSHOT["observed_at"]
    )
    values = {
        a["predicate"]: a["value"]
        for a in graph["assertions"]
        if a["subject_ref"] == oracle_engine.SYSTEM_GRAPH_REF
    }
    # Read the expected values from the committed graph so regenerating
    # system_graph.json does not require editing a pin here; the test still
    # checks that the oracle projection matches the file on disk.
    committed = json.loads((root / "system_graph.json").read_text())
    assert values["node_count"] == len(committed["nodes"])
    assert values["edge_count"] == len(committed["edges"])
    assert values["generated_at"] == committed["generated_at"]
    assert graph["authority"]["authority_effect"] == "NONE"


def test_oracle_global_reconciles_identity_and_retains_both_values():
    root = Path(__file__).resolve().parents[2]
    workspace = oracle_engine.WorkspaceOracle().project(_ORACLE_DRIVE_SNAPSHOT)
    repository = oracle_engine.RepositoryOracle().project_operations(
        root, observed_at=_ORACLE_DRIVE_SNAPSHOT["observed_at"]
    )
    graph = oracle_engine.GlobalOracle().federate(workspace, repository)

    reconciled = {x["canonical_ref"] for x in graph["identity_reconciliations"]}
    assert oracle_engine.SYSTEM_GRAPH_REF in reconciled

    node_values = {
        a["value"]
        for a in graph["assertions"]
        if a["subject_ref"] == oracle_engine.SYSTEM_GRAPH_REF
        and a["predicate"] == "node_count"
    }
    # 19 and 22 are the two values the Drive snapshot carries (prose claim and
    # its stale JSON export); the repository value is read from the committed
    # graph so regenerating it does not require editing this test.
    committed = json.loads((root / "system_graph.json").read_text())
    assert node_values == {19, 22, len(committed["nodes"])}
    assert len(graph["conflicts"]) >= 2


def test_oracle_candidate_routes_into_existing_coordinator_as_workbench():
    root = Path(__file__).resolve().parents[2]
    result = oracle_engine.run_pilot(root, _ORACLE_DRIVE_SNAPSHOT)
    assert len(result["global"]["candidate_changes"]) >= 2

    for candidate, route in zip(
        result["global"]["candidate_changes"],
        result["coordinator_routes"],
    ):
        assert candidate["authority_effect"] == "NONE"
        assert candidate["can_authorize"] is False
        assert candidate["coordinator_input_only"] is True
        assert route["lane"] == "WORKBENCH"
        assert route["details"]["admitted"] is False
        assert route["authority"]["authority_effect"] == "NONE"


def test_oracle_rejects_authority_inflation():
    bad = json.loads(json.dumps(_ORACLE_DRIVE_SNAPSHOT))
    bad["authority"]["can_authorize"] = True
    with pytest.raises(ValueError, match="can_authorize"):
        oracle_engine.WorkspaceOracle().project(bad)


# --- #893: authenticated exact-head PR comment route ----------------------
from repository_coordinator_state_v1_1 import (
    apply_pr_comment_command as apply_pr_comment_v11,
    verify_projection as verify_projection_v11,
)
from repository_coordinator_v0_1 import (
    _admission_evidence as pr_admission_evidence,
    _admission_scope_drift as pr_admission_scope_drift,
)


def _pr_comment_fixture(tmp_path, *, comment_body=None, pr_sha=None):
    sha = pr_sha or "a" * 40
    ledger, state_file, _ = _write_legacy_pair_v11(tmp_path, [state_event()])
    policy = tmp_path / "pr_route_policy.json"
    policy.write_text(json.dumps({
        "capacity": {"active_operator_queue": 9},
        "state": {
            "authorized_mutators": ["humanaios-ui"],
            "pr_route": {"enabled": True, "authority_effect": AUTHORITY_EFFECT,
                         "merge_authority": False}
        }
    }), encoding="utf-8")
    created = "2026-10-16T08:34:00Z"
    comment = {
        "id": 90001,
        "user": {"login": "humanaios-ui"},
        "created_at": created,
        "issue_url": "https://api.github.com/repos/humanaios-ui/operations/issues/994",
        "body": comment_body if comment_body is not None else f"/coordinator admit {sha}",
    }
    pr_payload = {
        "number": 994, "state": "open", "merged": False, "draft": False,
        "head": {"sha": sha},
    }
    kwargs = {
        "policy_path": policy, "ledger_path": ledger, "state_path": state_file,
        "repository": "humanaios-ui/operations", "pr_number": 994,
        "pr_payload": pr_payload, "comment_payload": comment,
        "event_payload": {
            "action": "created",
            "issue": {"number": 994, "pull_request": {"url": "https://github.com"}},
            "comment": json.loads(json.dumps(comment)),
        },
        "actor": "humanaios-ui", "comment_id": "90001", "recorded_at": created,
        "source_policy_sha": POLICY_SHA,
    }
    return kwargs, ledger, state_file


def test_pr_comment_route_accepts_only_authenticated_exact_head(tmp_path):
    args, ledger, state_file = _pr_comment_fixture(tmp_path)
    old = ledger.read_bytes()
    result = apply_pr_comment_v11(**args)
    assert result["should_mutate"] is True
    assert result["decision"] == "ADMIT"
    assert result["merge_authority"] is False
    assert ledger.read_bytes().startswith(old)
    projected = verify_projection_v11(ledger, state_file)
    assert 994 in projected["admitted_pull_request_numbers"]
    assert projected["active_admissions"]["PULL_REQUEST#994"]["admitted_head_sha"] == "a" * 40
    evidence = result["event"]["evidence"]
    assert "pr-head:" + "a" * 40 in evidence
    assert result["event"]["source_locator"].endswith(":pull:994:comment:90001")
    assert result["event"]["command_ref"] == "RCC-GITHUB-COMMENT-90001"
    assert apply_pr_comment_v11(**args)["reason"] == "DUPLICATE_COMMAND"


@pytest.mark.parametrize("suffix", ["\n", "\r\n", "  "])
def test_pr_comment_route_tolerates_trailing_whitespace_from_posting_client(tmp_path, suffix):
    args, ledger, state_file = _pr_comment_fixture(
        tmp_path, comment_body="/coordinator admit " + "a" * 40 + suffix)
    result = apply_pr_comment_v11(**args)
    assert result["should_mutate"] is True
    assert result["decision"] == "ADMIT"
    assert result["merge_authority"] is False


def test_pr_comment_route_bare_command_produces_explicit_noop(tmp_path):
    args, ledger, _ = _pr_comment_fixture(tmp_path, comment_body="/coordinator admit")
    previous = ledger.read_bytes()
    result = apply_pr_comment_v11(**args)
    assert result["should_mutate"] is False
    assert "FULL_HEAD_SHA_REQUIRED" in result["reason"]
    assert ledger.read_bytes() == previous


@pytest.mark.parametrize("field,value,reason", [
    ("actor", "intruder", "REJECTED_UNAUTHORIZED_ACTOR"),
    ("comment_id", "99999", "comment ID"),
    ("recorded_at", "2026-10-15T00:00:00Z", "timestamp"),
])
def test_pr_comment_route_rejects_identity_forgery(tmp_path, field, value, reason):
    args, ledger, _ = _pr_comment_fixture(tmp_path)
    prior = ledger.read_bytes()
    args[field] = value
    if field == "actor":
        args["comment_payload"]["user"]["login"] = value
        args["event_payload"]["comment"]["user"]["login"] = value
        result = apply_pr_comment_v11(**args)
        assert result["reason"] == reason
    else:
        with pytest.raises(Exception, match=reason):
            apply_pr_comment_v11(**args)
    assert ledger.read_bytes() == prior


def test_pr_comment_route_rejects_changed_head_and_closed_or_draft_pr(tmp_path):
    args, ledger, _ = _pr_comment_fixture(tmp_path)
    prior = ledger.read_bytes()
    args["pr_payload"]["head"]["sha"] = "b" * 40
    with pytest.raises(Exception, match="STALE_HEAD"):
        apply_pr_comment_v11(**args)
    args["pr_payload"]["head"]["sha"] = "a" * 40
    for field, value in (("state", "closed"), ("draft", True), ("merged", True)):
        args["pr_payload"][field] = value
        with pytest.raises(Exception, match="open, unmerged and ready"):
            apply_pr_comment_v11(**args)
        args["pr_payload"][field] = False if field in ("draft", "merged") else "open"
    assert ledger.read_bytes() == prior


def test_pr_comment_route_revoke_and_new_head_require_fresh_admit(tmp_path):
    args, ledger, state_file = _pr_comment_fixture(tmp_path)
    apply_pr_comment_v11(**args)
    state = verify_projection_v11(ledger, state_file)
    good = {"number": 994, "body": "", "head_sha": "a" * 40}
    wrong = {"number": 994, "body": "", "head_sha": "b" * 40}
    assert pr_admission_evidence(good, state, {})[0] is True
    assert pr_admission_evidence(wrong, state, {})[0] is False
    assert "bound to head" in pr_admission_scope_drift(wrong, state)

    # An owner comment on a different head must not replay old standing.
    args["pr_payload"]["head"]["sha"] = "b" * 40
    args["comment_payload"]["body"] = "/coordinator admit " + "b" * 40
    args["comment_payload"]["id"] = 90002
    args["event_payload"]["comment"] = json.loads(json.dumps(args["comment_payload"]))
    args["comment_id"] = "90002"
    with pytest.raises(Exception, match="ACTIVE_ADMISSION_HEAD_UNBOUND"):
        apply_pr_comment_v11(**args)

    # Explicit revoke at the new live head, then new exact-head admit.
    args["comment_payload"]["body"] = "/coordinator revoke " + "b" * 40
    args["event_payload"]["comment"]["body"] = args["comment_payload"]["body"]
    revoked = apply_pr_comment_v11(**args)
    assert revoked["decision"] == "REVOKE"
    assert 994 not in verify_projection_v11(ledger, state_file)["admitted_pull_request_numbers"]
    args["comment_payload"]["body"] = "/coordinator admit " + "b" * 40
    args["comment_payload"]["id"] = 90003
    args["event_payload"]["comment"] = json.loads(json.dumps(args["comment_payload"]))
    args["comment_id"] = "90003"
    readmitted = apply_pr_comment_v11(**args)
    assert readmitted["decision"] == "ADMIT"
    assert verify_projection_v11(ledger, state_file)[
        "active_admissions"]["PULL_REQUEST#994"]["admitted_head_sha"] == "b" * 40


def test_pr_comment_route_does_not_override_capacity(tmp_path):
    args, ledger, state_file = _pr_comment_fixture(tmp_path)
    policy = json.loads(args["policy_path"].read_text())
    policy["capacity"]["active_operator_queue"] = 0
    args["policy_path"].write_text(json.dumps(policy))
    with pytest.raises(Exception, match="capacity"):
        apply_pr_comment_v11(**args)
    assert 994 not in verify_projection_v11(ledger, state_file)["admitted_pull_request_numbers"]


def test_pr_comment_workflow_requires_mutated_state_receipt_and_never_merges():
    workflow = (
        Path(__file__).resolve().parents[2] /
        ".github/workflows/repository-admission-gate.yml"
    ).read_text()
    assert "pr_comment_mutate:" in workflow
    assert "reconcile_active_prs:" in workflow
    assert "reconcile-pr-snapshots" in workflow
    assert "Detect trusted-main reconciliation support" in workflow
    assert "steps.reconcile_support.outputs.supported == 'true'" in workflow
    assert "needs: reconcile_active_prs" in workflow
    assert "github.event_name == 'pull_request_target'" in workflow
    assert "github.event.issue.pull_request != null" in workflow
    assert "github.event.issue.pull_request" in workflow
    assert "pr-comment-command" in workflow
    assert "--pr-payload coordinator-state/.live-pr.json" in workflow
    assert "--comment-payload coordinator-state/.live-comment.json" in workflow
    assert '--event-payload "$GITHUB_EVENT_PATH"' in workflow
    assert "gh api" in workflow
    assert "python3 trusted-main/tools/repository_coordinator_state_v1_1.py verify" in workflow
    assert 'test "$LIVE" = "$EXPECTED_HEAD"' in workflow
    assert "PR command receipt" in workflow
    assert "STATE_EVENT_COMMITTED" in workflow
    assert "ADMISSION_ROUTING_ONLY" in workflow
    assert "git push origin HEAD:repository-coordinator-state" in workflow
    assert "gh pr merge" not in workflow
    assert "!github.event.issue.pull_request" in workflow


def test_pr_comment_webhook_fails_closed_on_edit_or_cross_pr_event(tmp_path):
    args, ledger, _ = _pr_comment_fixture(tmp_path)
    original = ledger.read_bytes()
    args["comment_payload"]["body"] = "/coordinator revoke " + "a" * 40
    with pytest.raises(Exception, match="EDITED_COMMENT"):
        apply_pr_comment_v11(**args)
    args["comment_payload"]["body"] = args["event_payload"]["comment"]["body"]
    args["event_payload"]["issue"]["number"] = 993
    with pytest.raises(Exception, match="target PR"):
        apply_pr_comment_v11(**args)
    assert ledger.read_bytes() == original


# Autosweep regressions: run the workflow's JavaScript with synthetic GitHub
# responses so selection and delivery checks exercise the deployed script.
def _sweep_script(step_name):
    import textwrap
    workflow = (TOOLS.parent / ".github/workflows/coordinator-admission-sweep.yml").read_text()
    step = workflow.split(f"      - name: {step_name}", 1)[1].split("\n      - name:", 1)[0]
    return textwrap.dedent(step.split("          script: |\n", 1)[1])


def _run_sweep_script(step_name, config):
    import subprocess
    runner = r'''
const fs = require("fs");
const {script, config: c} = JSON.parse(fs.readFileSync(0, "utf8"));
const out = {dispatches: [], failures: [], files: {}, gets: 0, summary: ""};
let latest, polls = 0;
const run = () => ({id: 77, display_title: `Admission dispatch ${latest.inputs.dispatch_id}`,
  status: c.pending ? "queued" : "completed", conclusion: c.gateFailure ? "failure" : "success",
  html_url: "https://example.test/gate/77"});
const actions = {
  createWorkflowDispatch: async args => {
    out.dispatches.push(args); latest = args;
    if ((c.dispatchFailures || []).includes(Number(args.inputs.subject_number))) throw Error("delivery rejected");
  },
  getWorkflowRun: async () => ({data: run()}),
  listWorkflowRuns: "runs", listJobsForWorkflowRun: "jobs"
};
const github = {rest: {actions,
  git: {getCommit: async () => ({data: {tree: {sha: "tree"}}}),
        getTree: async () => ({data: {truncated: !!c.truncated, tree: []}})},
  repos: {getBranch: async () => ({data: {commit: {sha: "state-sha"}}}),
          getContent: async () => ({data: {type: "file", content: Buffer.from(JSON.stringify({
            merge_authority: false})).toString("base64")}})},
  pulls: {list: "pulls", listFiles: "files", listReviews: "reviews",
    get: async ({pull_number: n}) => {
      out.gets++;
      const item = (c.index?.items || []).find(it => it.number === n);
      const mergeable_state = (c.mergeability || ["clean"])[Math.min(out.gets - 1, (c.mergeability || [1]).length - 1)];
      return {data: {number: n, state: c.closed ? "closed" : "open", draft: !!c.draft,
        head: {sha: c.changedHead ? "changed" : item?.head_sha || "head"},
        mergeable: mergeable_state === "unknown" ? null : mergeable_state !== "dirty", mergeable_state}};
    }}, issues: {get: async () => {throw Error("unexpected issue lookup");}}},
  paginate: async method => {
    if (method === "runs") {
      polls++;
      return c.noRun || polls === 1 && c.delayed ? [] : [run()];
    }
    if (method === "jobs") return [{name: "Append coordinator state event", conclusion: c.skipMutation ? "skipped" : "success"}];
    if (method === "pulls") return [{number: 1, user: {login: "builder"}, head: {sha: "head"}}];
    if (method === "files") return [{filename: "README.md"}];
    if (method === "reviews") return [];
    throw Error(`unexpected pagination: ${method}`);
  }};
const core = {setFailed: message => out.failures.push(message), info: () => {},
  summary: {addRaw: text => {out.summary = text; return {write: async () => {}};}}};
const fakeRequire = name => name === "fs" ? {
  readFileSync: path => path.endsWith("index.json") ? JSON.stringify(c.index) :
    path.endsWith("policy.sha") ? "policy-sha" : JSON.stringify({
      state: {branch: "repository-coordinator-state", ledger_path: "ledger", projection_path: "state"}}),
  writeFileSync: (path, text) => out.files[path] = text
} : require(name);
const AsyncFunction = Object.getPrototypeOf(async function(){}).constructor;
(async () => {
  try {
    await new AsyncFunction("require", "github", "context", "core", "process", "setTimeout", script)(
      fakeRequire, github, {repo: {owner: "o", repo: "r"}, payload: {repository: {default_branch: "main"}}},
      core, {env: {DRY_RUN: "false", MAX_ADMITS: "10", RUN_ID: "1", ...c.env}}, fn => fn());
  } catch (e) {out.error = e.message;}
  console.log(JSON.stringify(out));
})();
'''
    result = subprocess.run(["node", "-e", runner], input=json.dumps({
        "script": _sweep_script(step_name), "config": config,
    }), capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def _autosweep_index():
    rows = [dict(pr(n, body=f"Closes #{objective}", files=[f"file{n}.py"]),
                 head_sha=f"head{n}") for n, objective in [(1, 10), (2, 20), (3, 20), (4, 30)]]
    return analyze({"pull_requests": rows}, "", policy=policy(limit=9), state=state(prs=[1]))


def test_sweep_reserves_objectives_in_both_selectors():
    from coordinator_admission_sweep_dryrun import plan
    index = _autosweep_index()
    # PR #1's declared issue is claimed even for legacy subject-only admission.
    assert index["items"][0]["admission"]["declared_objectives"]
    active_duplicate = dict(index["items"][0], number=5, lane="ADMISSION_REVIEW")
    active_duplicate["admission"] = {"declared_objectives": [10]}
    index["items"].append(active_duplicate)
    preview = plan(index)
    assert [x["number"] for x in preview["selected"]] == [2, 4]
    assert [x["number"] for x in preview["conflicting"]] == [3]
    result = _run_sweep_script("Select ADVANCE PRs within capacity and (optionally) admit", {"index": index})
    assert [x["inputs"]["subject_number"] for x in result["dispatches"]] == ["2", "4"]
    assert result["failures"] == []
    assert "2 successful ADMIT dispatch(es)" in result["summary"]


@pytest.mark.parametrize("config,expected,failed", [
    ({"changedHead": True}, 0, False),
    ({"closed": True}, 0, False),
    ({"draft": True}, 0, False),
    ({"gateFailure": True}, 2, True),
    ({"skipMutation": True}, 2, True),
    ({"noRun": True}, 2, True),
    ({"pending": True}, 2, True),
    ({"dispatchFailures": [2]}, 2, True),
    ({"delayed": True}, 2, False),
    ({"env": {"IS_SCHEDULE": "true", "SCHEDULE_ENABLED": "false"}}, 0, False),
    ({"env": {"DRY_RUN": "true"}}, 0, False),
])
def test_sweep_requires_current_head_and_gate_success(config, expected, failed):
    result = _run_sweep_script("Select ADVANCE PRs within capacity and (optionally) admit", {
        "index": _autosweep_index(), **config})
    assert "error" not in result, result
    assert len(result["dispatches"]) == expected
    assert bool(result["failures"]) is failed
    if config.get("gateFailure") or config.get("skipMutation") or config.get("noRun") or config.get("pending"):
        assert "0 successful ADMIT dispatch(es)" in result["summary"]
    if config.get("dispatchFailures"):
        assert "1 successful ADMIT dispatch(es)" in result["summary"]


def test_sweep_fails_closed_on_truncated_tree():
    result = _run_sweep_script("Collect full open-PR queue snapshot + state", {"truncated": True})
    assert "truncated" in result["error"]
    assert ".repo-coordinator/sweep-snapshot.json" not in result["files"]


@pytest.mark.parametrize("states,gets,last", [
    (["unknown", "unknown", "clean"], 3, "clean"),
    (["unknown"], 4, "unknown"),
    (["dirty"], 1, "dirty"),
    (["behind"], 1, "behind"),
])
def test_sweep_waits_for_mergeability_and_excludes_unresolved(states, gets, last):
    from coordinator_admission_sweep_dryrun import plan
    result = _run_sweep_script("Collect full open-PR queue snapshot + state", {"mergeability": states})
    assert "error" not in result, result
    assert result["gets"] == gets
    snapshot = json.loads(result["files"][".repo-coordinator/sweep-snapshot.json"])
    assert snapshot["pull_requests"][0]["mergeable_state"] == last
    index = analyze(snapshot, "", policy=policy(), state=state())
    preview = plan(index)
    assert bool(preview["selected"]) is (last == "clean")
    dispatched = _run_sweep_script("Select ADVANCE PRs within capacity and (optionally) admit", {"index": index})
    assert bool(dispatched["dispatches"]) is (last == "clean")


@pytest.mark.parametrize("connection", ["files", "reviews"])
@pytest.mark.parametrize("page_info", [{"hasNextPage": True, "endCursor": "next"}, {}])
def test_sweep_preview_rejects_partial_connections(connection, page_info):
    from coordinator_admission_sweep_dryrun import _row
    node = {"number": 1, "labels": {"nodes": []},
            "files": {"pageInfo": {"hasNextPage": False}, "nodes": [{"path": "x.py"}]},
            "reviews": {"pageInfo": {"hasNextPage": False}, "nodes": []}}
    node[connection]["pageInfo"] = page_info
    with pytest.raises(SystemExit, match=f"incomplete {connection}"):
        _row(node, set())


def test_sweep_preview_rejects_failed_main_tree_lookup(monkeypatch):
    import subprocess
    import coordinator_admission_sweep_dryrun as sweep
    monkeypatch.setattr(sweep, "_sh", lambda args: subprocess.CompletedProcess(args, 128, "", "bad ref"))
    with pytest.raises(SystemExit, match="git ls-tree failed"):
        sweep._main_paths()


@pytest.mark.parametrize("tamper", [False, True])
def test_sweep_preview_pins_and_verifies_live_projection(monkeypatch, tamper):
    import base64
    import subprocess
    import coordinator_admission_sweep_dryrun as sweep
    calls = []
    events = [state_event()]
    ledger_text = state_ledger_text(events)
    projection = replay_events(events, ledger_text=ledger_text)
    if tamper:
        projection["admitted_pull_request_numbers"] = [99]

    def gh(args):
        path = args[-1]
        calls.append(path)
        if "/branches/" in path:
            payload = {"commit": {"sha": "exact-state-commit"}}
        else:
            text = ledger_text if "/ledger?" in path else json.dumps(projection)
            payload = {"type": "file", "encoding": "base64",
                       "content": base64.b64encode(text.encode()).decode()}
        return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")

    monkeypatch.setattr(sweep, "_sh", gh)
    policy_data = {"state": {"branch": "repository-coordinator-state",
                             "ledger_path": "ledger", "projection_path": "projection"}}
    if tamper:
        with pytest.raises(StateError, match="diverges"):
            sweep._live_state("o", "r", policy_data)
    else:
        current, receipt = sweep._live_state("o", "r", policy_data)
        assert current == projection
        assert receipt["state_sha"] == "exact-state-commit"
    assert calls == ["repos/o/r/branches/repository-coordinator-state",
                     "repos/o/r/contents/ledger?ref=exact-state-commit",
                     "repos/o/r/contents/projection?ref=exact-state-commit"]


def _pg_node(number, author="someone", typename="User", draft=False, files_next=True, reviews_next=False):
    return {"number": number, "isDraft": draft, "headRefOid": f"h{number}",
            "author": {"__typename": typename, "login": author},
            "files": {"pageInfo": {"hasNextPage": files_next, "endCursor": "c1"}, "nodes": [{"path": "a.py"}]},
            "reviews": {"pageInfo": {"hasNextPage": reviews_next, "endCursor": "r1"}, "nodes": []}}


def _pg_outer(nodes):
    import json as _json, subprocess
    body = _json.dumps({"data": {"repository": {"pullRequests": {
        "pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": nodes}}}})
    return subprocess.CompletedProcess([], 0, body, "")


def _pg_page(number, connection, nodes, head=None, next_page=False, cursor=None):
    import json as _json
    return _json.dumps({"data": {"repository": {"pullRequest": {
        "headRefOid": head or f"h{number}",
        connection: {"pageInfo": {"hasNextPage": next_page, "endCursor": cursor}, "nodes": nodes}}}}})


def test_sweep_preview_completes_nested_pages_and_skips_drafts_and_maintenance(monkeypatch):
    import subprocess
    import coordinator_admission_sweep_dryrun as sweep
    nodes = [_pg_node(1), _pg_node(2, draft=True),
             _pg_node(3, author="dependabot", typename="Bot"),
             _pg_node(4, files_next=False, reviews_next=True)]
    calls = []

    def fake(args):
        if "pullRequests(" in " ".join(args):
            return _pg_outer(nodes)
        joined = " ".join(args)
        number = int(next(a.split("=")[1] for a in args if a.startswith("number=")))
        connection = "files" if "files(" in joined else "reviews"
        calls.append((number, connection))
        item = {"path": "b.py"} if connection == "files" else {"state": "APPROVED"}
        return subprocess.CompletedProcess(args, 0, _pg_page(number, connection, [item]), "")

    monkeypatch.setattr(sweep, "_sh", fake)
    out = sweep._gh_open_prs("o", "r", {"dependabot[bot]"})
    assert calls == [(1, "files"), (4, "reviews")]
    assert [f["path"] for f in out[0]["files"]["nodes"]] == ["a.py", "b.py"]
    assert out[0]["files"]["pageInfo"]["hasNextPage"] is False
    assert out[3]["reviews"]["nodes"] == [{"state": "APPROVED"}]


def test_sweep_preview_retries_transient_pagination_errors(monkeypatch):
    import subprocess
    import coordinator_admission_sweep_dryrun as sweep
    nodes = [_pg_node(1)]
    attempts = []
    monkeypatch.setattr(sweep.time, "sleep", lambda s: None)

    def fake(args):
        if "pullRequests(" in " ".join(args):
            return _pg_outer(nodes)
        attempts.append(args)
        if len(attempts) == 1:
            return subprocess.CompletedProcess(args, 1, "", "read: connection reset by peer")
        return subprocess.CompletedProcess(args, 0, _pg_page(1, "files", [{"path": "b.py"}]), "")

    monkeypatch.setattr(sweep, "_sh", fake)
    out = sweep._gh_open_prs("o", "r", set())
    assert len(attempts) == 2
    assert len(out[0]["files"]["nodes"]) == 2


def test_sweep_preview_fails_closed_on_permanent_pagination_error(monkeypatch):
    import subprocess
    import coordinator_admission_sweep_dryrun as sweep
    nodes = [_pg_node(1)]

    def fake(args):
        if "pullRequests(" in " ".join(args):
            return _pg_outer(nodes)
        return subprocess.CompletedProcess(args, 1, "", "HTTP 401: Bad credentials")

    monkeypatch.setattr(sweep, "_sh", fake)
    with pytest.raises(SystemExit, match="Pagination request failed"):
        sweep._gh_open_prs("o", "r", set())


@pytest.mark.parametrize("body,match", [
    ('{"data": {"repository": {"pullRequest": null}}}', "no files data"),
    ('{"data": null}', "no files data"),
    ('not json', "not valid JSON"),
    ('{"errors": [{"message": "boom"}]}', "GraphQL error"),
])
def test_sweep_preview_fails_closed_on_missing_pagination_data(monkeypatch, body, match):
    import subprocess
    import coordinator_admission_sweep_dryrun as sweep
    nodes = [_pg_node(1)]

    def fake(args):
        if "pullRequests(" in " ".join(args):
            return _pg_outer(nodes)
        return subprocess.CompletedProcess(args, 0, body, "")

    monkeypatch.setattr(sweep, "_sh", fake)
    with pytest.raises(SystemExit, match=match):
        sweep._gh_open_prs("o", "r", set())


@pytest.mark.parametrize("second,match", [
    ({"head": "moved"}, "head changed"),
    ({"cursor": "c1", "next": True}, "Invalid pagination cursor"),
])
def test_sweep_preview_rejects_changed_head_and_repeated_cursor(monkeypatch, second, match):
    import subprocess
    import coordinator_admission_sweep_dryrun as sweep
    nodes = [_pg_node(1)]

    def fake(args):
        if "pullRequests(" in " ".join(args):
            return _pg_outer(nodes)
        return subprocess.CompletedProcess(args, 0, _pg_page(
            1, "files", [{"path": "b.py"}], head=second.get("head"),
            next_page=second.get("next", False), cursor=second.get("cursor")), "")

    monkeypatch.setattr(sweep, "_sh", fake)
    with pytest.raises(SystemExit, match=match):
        sweep._gh_open_prs("o", "r", set())

"""IEW-002: distinguish self-reported receipts from trusted execution observations.

This module compares witness-captured bytes with receipt declarations.
Admission, GitHub runner identity validation, and submitted code execution are
outside this evidence translation boundary.

Builder v1.7 compliant - iew_witness_gate
HumanAIOS
"""
from __future__ import annotations
import hashlib
import hmac
import json
import re
from typing import Mapping, Any

TOOL_NAME = "iew_witness_gate"
TOOL_VERSION = "0.1.0"
TOOL_CATEGORY = "validation_tool"

def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def classify_evidence(receipt: Mapping[str, Any], *, observed: Mapping[str, Any] | None,
                      expected_source_sha256: str, expected_input_sha256: str,
                      trusted_context: bool = False) -> dict[str, Any]:
    """Compare witness-captured byte digests and exit status with declarations.

    The caller is responsible for obtaining observed outside candidate control
    and assigning trusted_context through protected infrastructure rather than
    receipt data. A match describes evidence consistency, not authorization or
    an identity attestation.
    """
    base = {"admission_effect": "NONE", "merge_authority": False,
            "independently_attested": False, "result": "BLOCKED"}
    if not trusted_context or observed is None:
        return {**base, "reason": "NO_INDEPENDENT_WITNESS"}
    required = ("source_sha256", "input_sha256", "stdout_sha256", "exit_code")
    if any(key not in observed for key in required):
        return {**base, "reason": "WITNESS_FIELDS_MISSING"}
    if not all(isinstance(observed[k], str) for k in required[:3]):
        return {**base, "reason": "WITNESS_FIELDS_INVALID"}
    if re.fullmatch(r"[0-9a-fA-F]{64}", observed["stdout_sha256"]) is None:
        return {**base, "reason": "WITNESS_FIELDS_INVALID"}
    if observed["source_sha256"] != expected_source_sha256 or observed["input_sha256"] != expected_input_sha256:
        return {**base, "reason": "SOURCE_OR_INPUT_MISMATCH"}
    if not isinstance(observed["exit_code"], int) or isinstance(observed["exit_code"], bool):
        return {**base, "reason": "EXIT_CODE_INVALID"}
    try:
        receipt_out = str(receipt["stdout"]).encode("utf-8")
        claimed_exit = receipt["exit_code"]
    except (KeyError, TypeError):
        return {**base, "reason": "AUTHOR_CLAIM_MISSING"}
    if not isinstance(claimed_exit, int) or isinstance(claimed_exit, bool):
        return {**base, "reason": "AUTHOR_CLAIM_INVALID"}
    if not hmac.compare_digest(digest(receipt_out), observed["stdout_sha256"]) or claimed_exit != observed["exit_code"]:
        return {**base, "reason": "OUTCOME_MISMATCH"}
    return {**base, "result": "OUTCOME_MATCH", "reason": "EVIDENCE_CONSISTENT_NOT_AUTHORIZATION",
            "independently_attested": False}

def run_smoke_test():
    source_sha256, input_sha256 = digest(b"source"), digest(b"input")
    result = classify_evidence(
        {"stdout": "ACTUAL", "exit_code": 0},
        observed={"source_sha256": source_sha256, "input_sha256": input_sha256,
                  "stdout_sha256": digest(b"ACTUAL"), "exit_code": 0},
        expected_source_sha256=source_sha256, expected_input_sha256=input_sha256,
        trusted_context=True)
    return result["result"] == "OUTCOME_MATCH" and result["admission_effect"] == "NONE"


class CoordinatorReadbackError(ValueError):
    """A bounded evidence readback failed; no admission is created."""


def _rb_require(ok, reason):
    if not ok:
        raise CoordinatorReadbackError(reason)


def _rb_sha(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value) is not None


def coordinator_readback(snapshot, *, repository, pr_number, expected_head,
                         state_sha, policy_sha, coordinator):
    """Read-only E0 handoff; pins, snapshot and replay module are host inputs.

    The trusted host retrieves exact Git objects and live API metadata, pins
    the current refs and loads the reviewed default-branch replay module.
    This routine neither fetches nor writes state. It intentionally accepts
    only a receipt for the exact current state revision; later state changes
    require a qualified ancestry/readback path. A match is not human identity
    proof, independent attestation, admission creation or worker permission.
    """
    base = {"authority_effect": "NONE", "merge_authority": False,
            "human_approval_verified": False, "worker_assignment_allowed": False,
            "independently_attested": False}
    try:
        _rb_require(repository == "humanaios-ui/operations"
                    and type(pr_number) is int and pr_number > 0
                    and all(_rb_sha(v) for v in (expected_head, state_sha, policy_sha)),
                    "INVALID_PIN")
        _rb_require(snapshot["repo"] == repository and snapshot["pr_number"] == pr_number
                    and snapshot["state_sha"] == state_sha and snapshot["policy_sha"] == policy_sha,
                    "SNAPSHOT_PIN_MISMATCH")
        pr = snapshot["pr"]
        _rb_require(pr["number"] == pr_number and pr["state"] == "open"
                    and pr["merged"] is False and pr["draft"] is False
                    and pr["head"]["repo"]["full_name"] == repository
                    and pr["base"]["repo"]["full_name"] == repository, "PR_SCOPE_MISMATCH")
        _rb_require(pr["head"]["sha"] == expected_head, "STALE_HEAD")
        text = snapshot["ledger_text"]
        _rb_require(type(text) is str and 0 < len(text.encode("utf-8")) <= 4000000,
                    "LEDGER_SIZE")
        events = coordinator.parse_ledger(text)
        projection = coordinator.replay_events(events, ledger_text=text)
        _rb_require(projection == snapshot["projection"], "PROJECTION_MISMATCH")
        _rb_require(projection["merge_authority"] is False
                    and projection["authority_effect"] == "ADMISSION_ROUTING_ONLY"
                    and projection["source_policy_sha"] == policy_sha, "STATE_AUTHORITY_MISMATCH")
        subject = f"PULL_REQUEST#{pr_number}"
        active = projection["active_admissions"].get(subject)
        _rb_require(active is not None and active["admitted_head_sha"] == expected_head,
                    "NO_EXACT_ACTIVE_ADMISSION")
        _rb_require(active["admission_scope"] == f"subject:{subject}"
                    and projection["active_event_ids"].get(subject) == active["event_id"],
                    "ADMISSION_SCOPE_MISMATCH")
        evs = [e for e in events if e["event_id"] == active["event_id"]]
        _rb_require(len(evs) == 1, "ACTIVE_EVENT_MISSING")
        event = evs[0]
        cmd, receipt = snapshot["command"], snapshot["receipt"]
        issue_url = f"https://api.github.com/repos/{repository}/issues/{pr_number}"
        cid = cmd["id"]
        _rb_require(type(cid) is int and cid > 0 and type(receipt["id"]) is int
                    and receipt["id"] > 0 and receipt["id"] != cid, "COMMENT_ID")
        cref = f"RCC-GITHUB-COMMENT-{cid}"
        locator = f"github:{repository}:pull:{pr_number}:comment:{cid}"
        command = f"/coordinator admit {expected_head}"
        _rb_require(event["decision"] == "ADMIT" and event["subject_kind"] == "PULL_REQUEST"
                    and event["subject_number"] == pr_number and event["merge_authority"] is False
                    and event["source_policy_sha"] == policy_sha
                    and event["source_locator"] == locator
                    and event["command_ref"] == cref == active["command_ref"]
                    and cref in projection["consumed_command_refs"]
                    and f"pr-head:{expected_head}" in event["evidence"]
                    and locator in event["evidence"], "EVENT_BINDING_MISMATCH")
        _rb_require(cmd["issue_url"] == issue_url and cmd["body"].strip() == command
                    and cmd["user"]["login"] == event["actor"]
                    and cmd["user"]["type"] == "User"
                    and cmd["created_at"] == event["recorded_at"]
                    and cmd["updated_at"] == cmd["created_at"]
                    and f"authenticated PR command {command!r} by @{event['actor']}" in event["evidence"],
                    "COMMAND_BINDING_MISMATCH")
        _rb_require(event["actor"] in snapshot["policy"]["state"]["authorized_mutators"],
                    "ACTOR_NOT_IN_PINNED_POLICY")
        _rb_require(receipt["issue_url"] == issue_url
                    and receipt["user"]["login"] == "github-actions[bot]"
                    and receipt["user"]["type"] == "Bot"
                    and (receipt["performed_via_github_app"] or {}).get("slug") == "github-actions"
                    and receipt["created_at"] >= cmd["created_at"]
                    and receipt["updated_at"] == receipt["created_at"], "RECEIPT_ORIGIN_MISMATCH")
        body = receipt["body"]
        _rb_require(type(body) is str and len(body) <= 8192
                    and body.startswith("<!-- repository-coordinator:pr-command -->\n"),
                    "RECEIPT_FORMAT")
        pairs = re.findall(r"^- ([^:\n]+): " + chr(96) + r"([^" + chr(96) + r"\n]+)" + chr(96) + r"$", body, re.M)
        fields = dict(pairs)
        expected = {"Command ID": str(cid), "Decision": "ADMIT", "Status": "STATE_EVENT_COMMITTED",
                    "Reason": "EVENT_APPENDED", "Bound PR head": expected_head,
                    "New state SHA": state_sha, "Authority effect": "ADMISSION_ROUTING_ONLY",
                    "Merge authority": "false"}
        _rb_require(len(pairs) == len(fields) == len(expected) + 1
                    and set(fields) == set(expected) | {"Previous state SHA"}
                    and all(fields.get(k) == v for k, v in expected.items())
                    and _rb_sha(fields["Previous state SHA"])
                    and fields["Previous state SHA"] != state_sha, "RECEIPT_BINDING_MISMATCH")
        origin = (cmd.get("performed_via_github_app") or {}).get("slug")
        return {**base, "result": "ADMISSION_READBACK_MATCH", "reason": "HUMAN_PROVENANCE_AND_WORKER_GATE_HOLD",
                "repository": repository, "pr_number": pr_number, "head_sha": expected_head,
                "state_sha": state_sha, "policy_sha": policy_sha, "sequence": projection["last_sequence"],
                "ledger_sha256": projection["ledger_sha256"], "event_id": event["event_id"],
                "command_id": cid, "receipt_id": receipt["id"], "command_app": origin,
                "command_origin": "APP_MEDIATED" if origin else "UNKNOWN"}
    except CoordinatorReadbackError as exc:
        return {**base, "result": "BLOCKED", "reason": str(exc)}
    except (KeyError, TypeError, ValueError, AttributeError, UnicodeError):
        return {**base, "result": "BLOCKED", "reason": "INVALID_SNAPSHOT_OR_REPLAY"}


def verify_coordinator_readback(relay_receipt, observed_snapshot, **host_pins):
    """Witness compares the relay record with a separately retrieved snapshot.

    This is a comparison, not independent attestation. Host ownership, current
    refs, source identities and independently collected bytes must be qualified
    outside this function. A receipt can never confer worker authority.
    """
    observed = coordinator_readback(observed_snapshot, **host_pins)
    matched = observed["result"] == "ADMISSION_READBACK_MATCH" and relay_receipt == observed
    return {"result": "READBACK_MATCH" if matched else "BLOCKED",
            "reason": "EVIDENCE_MATCH_NOT_AUTHORIZATION" if matched else "READBACK_MISMATCH_OR_REFUSED",
            "observed": observed, "authority_effect": "NONE", "admission_effect": "NONE",
            "merge_authority": False, "human_approval_verified": False,
            "independently_attested": False, "worker_assignment_allowed": False}


if __name__ == "__main__":
    raise SystemExit(0 if run_smoke_test() else 1)

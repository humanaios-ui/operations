from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .normalize import stable_resource_id

ALLOWED_OBSERVATION_TYPES = {"CURRENTNESS", "OWNERSHIP", "USER_DISPOSITION"}
ALLOWED_SOURCE_KINDS = {
    "PRIMARY_SOURCE",
    "HUMAN_ATTESTED",
    "SYSTEM_RECEIPT",
    "REPOSITORY_EVIDENCE",
}
OWNERSHIP_SOURCE_KINDS = {"HUMAN_ATTESTED", "SYSTEM_RECEIPT", "REPOSITORY_EVIDENCE"}
CLOSED_STATES = {"CLOSED", "EXPIRED", "NOT_AVAILABLE"}
WATCH_STATES = {"NOT_CURRENTLY_OPEN", "PAUSED", "UPCOMING"}


def _read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    p = Path(path)
    if not p.exists():
        return []
    return [
        json.loads(line)
        for line in p.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _write_jsonl(path: str | Path, rows: list[dict[str, Any]]) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )


def validate_receipt(receipt: dict[str, Any]) -> None:
    required = ("receipt_id", "resource_id", "observed_at", "observation_type", "source_kind")
    for key in required:
        if not str(receipt.get(key) or "").strip():
            raise ValueError(f"State receipt missing {key}")

    observation_type = str(receipt["observation_type"]).upper()
    source_kind = str(receipt["source_kind"]).upper()
    if observation_type not in ALLOWED_OBSERVATION_TYPES:
        raise ValueError(f"Unsupported observation_type: {observation_type}")
    if source_kind not in ALLOWED_SOURCE_KINDS:
        raise ValueError(f"Unsupported source_kind: {source_kind}")
    if str(receipt.get("authority_effect") or "NONE").upper() != "NONE":
        raise ValueError("State reconciliation cannot grant authority")

    if observation_type == "CURRENTNESS":
        if source_kind != "PRIMARY_SOURCE":
            raise ValueError("CURRENTNESS transition requires PRIMARY_SOURCE evidence")
        if not str(receipt.get("to_status") or "").strip():
            raise ValueError("CURRENTNESS receipt missing to_status")

    if observation_type == "OWNERSHIP":
        if source_kind not in OWNERSHIP_SOURCE_KINDS:
            raise ValueError("OWNERSHIP transition requires user/system/repository evidence")
        if str(receipt.get("to_resource_state") or "").upper() != "ALREADY_ACQUIRED":
            raise ValueError("OWNERSHIP receipt must establish ALREADY_ACQUIRED")

    if observation_type == "USER_DISPOSITION":
        if source_kind != "HUMAN_ATTESTED":
            raise ValueError("USER_DISPOSITION requires HUMAN_ATTESTED evidence")
        if str(receipt.get("to_disposition") or "").upper() not in {"PASS", "PURSUE"}:
            raise ValueError("USER_DISPOSITION must be PASS or PURSUE")


def _append_receipt(row: dict[str, Any], receipt_id: str) -> None:
    ids = list(row.get("state_receipt_ids") or [])
    if receipt_id not in ids:
        ids.append(receipt_id)
    row["state_receipt_ids"] = ids


def _is_older_currentness(row: dict[str, Any], receipt: dict[str, Any]) -> bool:
    last = str(row.get("last_verified_at") or "")
    observed = str(receipt.get("observed_at") or "")
    return bool(last and observed and observed < last)


def _legacy_opportunity_id(row: dict[str, Any]) -> bool:
    url = row.get("canonical_url")
    return bool(row.get("opportunity_id") and (
        not url or row.get("resource_id") == stable_resource_id(str(url))
    ))


def apply_receipt(row: dict[str, Any], receipt: dict[str, Any]) -> dict[str, Any]:
    validate_receipt(receipt)
    if str(row.get("resource_id") or "") != str(receipt["resource_id"]):
        raise ValueError("Receipt resource_id does not match candidate")

    target = str(receipt.get("opportunity_id") or "")
    bound = str(row.get("opportunity_id") or "")
    if target and target != bound:
        raise ValueError("Receipt opportunity_id does not match candidate")
    if _legacy_opportunity_id(row) and not target:
        raise ValueError("Legacy opportunity receipt requires opportunity_id")

    out = dict(row)
    receipt_id = str(receipt["receipt_id"])
    if receipt_id in set(out.get("state_receipt_ids") or []):
        return out

    observation_type = str(receipt["observation_type"]).upper()

    if observation_type == "CURRENTNESS":
        if _is_older_currentness(out, receipt):
            _append_receipt(out, receipt_id)
            return out

        to_status = str(receipt["to_status"]).upper()
        out["status"] = to_status
        out["last_verified_at"] = receipt["observed_at"]

        if to_status in CLOSED_STATES:
            out["route"] = "ARCHIVE"
            out["next_operation"] = "NONE"
        elif to_status in WATCH_STATES:
            out["route"] = "WATCH"
            out["next_operation"] = "MONITOR"
        else:
            # Currentness may reopen a candidate, but it cannot override an
            # explicit human PASS disposition or establish eligibility/authority.
            if str(out.get("user_disposition") or "UNSET").upper() == "PASS":
                out["route"] = "ARCHIVE"
                out["next_operation"] = "NONE"
            else:
                out["next_operation"] = "VERIFY_ELIGIBILITY"

    elif observation_type == "OWNERSHIP":
        out["resource_state"] = "ALREADY_ACQUIRED"
        # Keep the discovery object visible but remove it from the pursuit
        # frontier. The next operation belongs to resource management.
        out["route"] = "WATCH"
        out["next_operation"] = "MANAGE"
        if receipt.get("observed_at"):
            out["last_verified_at"] = max(
                str(out.get("last_verified_at") or ""),
                str(receipt["observed_at"]),
            )

    elif observation_type == "USER_DISPOSITION":
        disposition = str(receipt.get("to_disposition") or "").upper()
        out["user_disposition"] = disposition
        if disposition == "PASS":
            # Human preference is neither ineligibility nor stale currentness.
            # Preserve source status/eligibility while removing this resource
            # from the active pursuit frontier.
            out["route"] = "ARCHIVE"
            out["next_operation"] = "NONE"
        elif disposition == "PURSUE":
            # Re-admit to the controller without claiming eligibility. The next
            # scan/routing pass may refine priority from current need evidence.
            out["route"] = "VERIFY_NOW"
            out["next_operation"] = "VERIFY_ELIGIBILITY"

    _append_receipt(out, receipt_id)
    return out


def _priority_score(row: dict[str, Any]) -> float:
    scores = [
        float(match.get("score") or 0.0)
        for match in row.get("need_matches", []) or []
    ]
    scores.extend(
        float(match.get("score") or 0.0)
        for match in row.get("requirement_matches", []) or []
        if str(match.get("gap_status") or "").upper() == "CONFIRMED"
    )
    return max(scores, default=0.0)


def _priority_key(row: dict[str, Any]) -> tuple[Any, ...]:
    route_order = {"VERIFY_NOW": 0, "WATCH": 1, "ARCHIVE": 2}
    return (
        route_order.get(str(row.get("route") or ""), 3),
        -_priority_score(row),
        str(row.get("deadline") or "9999-12-31"),
        str(row.get("title") or "").lower(),
    )


def reconcile_rows(
    rows: list[dict[str, Any]],
    receipts: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    # Index row positions, not mutable row identities: historical collisions
    # must remain visible even when a receipt cannot safely be applied.
    reconciled = [dict(row) for row in rows]
    by_id: dict[str, list[int]] = {}
    for index, row in enumerate(reconciled):
        by_id.setdefault(str(row.get("resource_id") or ""), []).append(index)
    audit: list[dict[str, Any]] = []

    for receipt in sorted(receipts, key=lambda r: (str(r.get("observed_at") or ""), str(r.get("receipt_id") or ""))):
        validate_receipt(receipt)
        resource_id = str(receipt["resource_id"])
        indices = by_id.get(resource_id, [])
        target = str(receipt.get("opportunity_id") or "")
        result = None
        if not indices:
            result = "RESOURCE_NOT_IN_SNAPSHOT"
        elif target:
            indices = [i for i in indices if str(reconciled[i].get("opportunity_id") or "") == target]
            if not indices:
                result = "OPPORTUNITY_ID_MISMATCH"
            elif len(indices) != 1:
                result = "AMBIGUOUS_RESOURCE_ID"
        elif len(indices) != 1:
            result = "AMBIGUOUS_RESOURCE_ID"
        elif _legacy_opportunity_id(reconciled[indices[0]]):
            result = "OPPORTUNITY_ID_REQUIRED"
        if result:
            audit.append({
                "receipt_id": receipt["receipt_id"],
                "resource_id": resource_id,
                "result": result,
            })
            continue
        index = indices[0]
        row = reconciled[index]

        before = {
            "status": row.get("status"),
            "resource_state": row.get("resource_state", "CANDIDATE"),
            "route": row.get("route"),
            "next_operation": row.get("next_operation", "VERIFY"),
        }
        updated = apply_receipt(row, receipt)
        reconciled[index] = updated
        after = {
            "status": updated.get("status"),
            "resource_state": updated.get("resource_state", "CANDIDATE"),
            "route": updated.get("route"),
            "next_operation": updated.get("next_operation", "VERIFY"),
        }
        audit.append({
            "receipt_id": receipt["receipt_id"],
            "resource_id": resource_id,
            "result": "APPLIED" if before != after else "NO_STATE_CHANGE",
            "before": before,
            "after": after,
        })

    # State transitions can change pursuit priority. Re-sort after reconciliation
    # so WATCH/ARCHIVE candidates do not remain ahead of VERIFY_NOW work merely
    # because they were ranked before currentness/ownership evidence arrived.
    reconciled.sort(key=_priority_key)
    return reconciled, audit


def reconcile_snapshot(
    snapshot_path: str | Path,
    receipts_path: str | Path,
    out_path: str | Path | None = None,
    audit_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    rows = _read_jsonl(snapshot_path)
    receipts = _read_jsonl(receipts_path)
    reconciled, audit = reconcile_rows(rows, receipts)
    _write_jsonl(out_path or snapshot_path, reconciled)
    if audit_path:
        _write_jsonl(audit_path, audit)
    return audit

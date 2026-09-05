# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy
import hashlib
import json

PHASE21_ROLLBACK_VERSION = "PHASE21_ROLLBACK/v1"
_ALLOWED_TARGET_MODES = ("MOCK", "CANARY")


def _canonical_json(value) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _fingerprint(value) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def build_rollback_evidence(
    *,
    rollback_id: str,
    reason: str,
    affected_scope: list[str],
    target_mode: str,
    authorized_by: str,
    authorization_id: str,
    evidence_refs: list[str],
    requested_at: str,
) -> dict:
    if not str(rollback_id or "").strip():
        raise ValueError("rollback_id_required")
    if not str(reason or "").strip():
        raise ValueError("rollback_reason_required")
    if not affected_scope:
        raise ValueError("affected_scope_required")
    if target_mode not in _ALLOWED_TARGET_MODES:
        raise ValueError("rollback_target_must_be_mock_or_canary")
    if not str(authorized_by or "").strip():
        raise ValueError("authorized_by_required")
    if not str(authorization_id or "").strip():
        raise ValueError("authorization_id_required")
    if not evidence_refs:
        raise ValueError("evidence_refs_required")
    if not str(requested_at or "").strip():
        raise ValueError("requested_at_required")

    payload = {
        "version": PHASE21_ROLLBACK_VERSION,
        "rollback_id": str(rollback_id),
        "reason": str(reason),
        "affected_scope": [str(x) for x in affected_scope],
        "target_mode": target_mode,
        "authorized_by": str(authorized_by),
        "authorization_id": str(authorization_id),
        "evidence_refs": [str(x) for x in evidence_refs],
        "requested_at": str(requested_at),
        "automatic_execution": False,
        "execution_authority": "NONE",
        "approval_authority": "HUMAN_ONLY",
    }
    payload["fingerprint"] = _fingerprint(payload)
    return deepcopy(payload)


def evaluate_post_rollback_readiness(evidence: dict) -> dict:
    item = deepcopy(dict(evidence or {}))
    actual_fingerprint = item.pop("fingerprint", None)
    if not actual_fingerprint:
        return {
            "state": "BLOCKED",
            "rollback_required": True,
            "reason": "ROLLBACK_FINGERPRINT_MISSING",
        }

    if actual_fingerprint != _fingerprint(item):
        return {
            "state": "BLOCKED",
            "rollback_required": True,
            "reason": "ROLLBACK_FINGERPRINT_MISMATCH",
        }

    required_scalars = (
        "rollback_id",
        "reason",
        "target_mode",
        "authorized_by",
        "authorization_id",
        "requested_at",
    )
    if any(not item.get(key) for key in required_scalars):
        return {
            "state": "BLOCKED",
            "rollback_required": True,
            "reason": "ROLLBACK_EVIDENCE_INCOMPLETE",
        }

    if not item.get("affected_scope") or not item.get("evidence_refs"):
        return {
            "state": "BLOCKED",
            "rollback_required": True,
            "reason": "ROLLBACK_EVIDENCE_INCOMPLETE",
        }

    if item.get("target_mode") not in _ALLOWED_TARGET_MODES:
        return {
            "state": "BLOCKED",
            "rollback_required": True,
            "reason": "INVALID_ROLLBACK_TARGET",
        }

    if item.get("automatic_execution") is not False:
        return {
            "state": "BLOCKED",
            "rollback_required": True,
            "reason": "AUTOMATIC_ROLLBACK_FORBIDDEN",
        }

    if item.get("execution_authority") != "NONE":
        return {
            "state": "BLOCKED",
            "rollback_required": True,
            "reason": "ROLLBACK_EXECUTION_AUTHORITY_FORBIDDEN",
        }

    if item.get("approval_authority") != "HUMAN_ONLY":
        return {
            "state": "BLOCKED",
            "rollback_required": True,
            "reason": "HUMAN_APPROVAL_REQUIRED",
        }

    return {
        "state": "READY",
        "rollback_required": False,
        "reason": "ROLLBACK_EVIDENCE_VALID",
        "target_mode": item["target_mode"],
        "rollback_id": item["rollback_id"],
        "authorization_id": item["authorization_id"],
        "execution_authority": "NONE",
        "approval_authority": "HUMAN_ONLY",
    }

# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy

PHASE21_RETRY_POLICY_VERSION = "PHASE21_RETRY_POLICY/v1"


def evaluate_retry(
    *,
    original_request: dict,
    current_authorization: dict,
    kill_switch_state: dict,
    attempt_count: int,
    max_attempts: int,
) -> dict:
    request = deepcopy(dict(original_request or {}))
    auth = deepcopy(dict(current_authorization or {}))
    kill = deepcopy(dict(kill_switch_state or {}))

    original_mode = request.get("mode")
    original_auth_id = request.get("authorization_id")
    lineage_refs = deepcopy(request.get("lineage_refs") or [])

    if not original_mode or not original_auth_id:
        return {
            "allowed": False,
            "reason": "ORIGINAL_RETRY_CONTEXT_INCOMPLETE",
        }

    if not lineage_refs:
        return {
            "allowed": False,
            "reason": "LINEAGE_REQUIRED",
        }

    if int(max_attempts) <= 0:
        return {
            "allowed": False,
            "reason": "MAX_RETRY_ATTEMPTS_REQUIRED",
        }

    if int(attempt_count) >= int(max_attempts):
        return {
            "allowed": False,
            "reason": "MAX_RETRY_ATTEMPTS_REACHED",
        }

    if kill.get("active") is True or kill.get("state") == "KILLED":
        return {
            "allowed": False,
            "reason": "KILL_SWITCH_ACTIVE",
        }

    if request.get("idempotency_status") == "IDEMPOTENCY_CONFLICT":
        return {
            "allowed": False,
            "reason": "IDEMPOTENCY_CONFLICT",
        }

    if auth.get("authorized") is not True or auth.get("state") != "AUTHORIZED":
        return {
            "allowed": False,
            "reason": "AUTHORIZATION_NOT_VALID",
        }

    if auth.get("authorization_id") != original_auth_id:
        return {
            "allowed": False,
            "reason": "RETRY_AUTHORIZATION_ID_MISMATCH",
        }

    if auth.get("authorized_mode") != original_mode:
        return {
            "allowed": False,
            "reason": "RETRY_AUTHORITY_MISMATCH",
        }

    return {
        "allowed": True,
        "reason": "RETRY_ALLOWED",
        "mode": original_mode,
        "authorization_id": original_auth_id,
        "lineage_refs": lineage_refs,
        "attempt_count": int(attempt_count),
        "max_attempts": int(max_attempts),
        "execution_authority": "NONE",
        "approval_authority": "HUMAN_ONLY",
    }

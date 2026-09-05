# -*- coding: utf-8 -*-
from __future__ import annotations
from copy import deepcopy

PHASE21_LIVE_READINESS_VERSION = "PHASE21_LIVE_READINESS/v1"

_REQUIRED = (
    "mode",
    "human_authorization",
    "channel_allowlist",
    "provider_capability",
    "canary_policy",
    "kill_switch",
    "rollback",
    "idempotency",
    "lineage_valid",
    "audit_chain_valid",
    "data_safe",
)

def _blocked(reason: str) -> dict:
    return {
        "version": PHASE21_LIVE_READINESS_VERSION,
        "ready": False,
        "state": "BLOCKED",
        "reason": reason,
        "execution_authority": "NONE",
        "approval_authority": "HUMAN_ONLY",
    }

def evaluate_live_readiness(inputs: dict) -> dict:
    item = deepcopy(dict(inputs or {}))

    if any(key not in item for key in _REQUIRED):
        return _blocked("READINESS_INPUT_INCOMPLETE")

    auth = item["human_authorization"]
    if auth.get("state") != "AUTHORIZED" or auth.get("authorized") is not True:
        return _blocked("AUTHORIZATION_INVALID")

    if item["channel_allowlist"].get("allowed") is not True:
        return _blocked("CHANNEL_NOT_ALLOWED")

    provider = item["provider_capability"]
    if provider.get("ready") is not True or provider.get("state") != "READY":
        return _blocked("PROVIDER_NOT_READY")

    if item["canary_policy"].get("allowed") is not True:
        return _blocked("CANARY_POLICY_BLOCKED")

    kill = item["kill_switch"]
    if kill.get("active") is True or kill.get("state") == "KILLED":
        return _blocked("KILL_SWITCH_ACTIVE")

    if item["rollback"].get("state") != "READY":
        return _blocked("ROLLBACK_NOT_READY")

    if item["idempotency"].get("status") == "IDEMPOTENCY_CONFLICT":
        return _blocked("IDEMPOTENCY_CONFLICT")

    if item["lineage_valid"] is not True:
        return _blocked("LINEAGE_INVALID")

    if item["audit_chain_valid"] is not True:
        return _blocked("AUDIT_CHAIN_INVALID")

    if item["data_safe"] is not True:
        return _blocked("DATA_NOT_SAFE")

    return {
        "version": PHASE21_LIVE_READINESS_VERSION,
        "ready": True,
        "state": "READY",
        "reason": "ALL_LIVE_READINESS_GATES_PASS",
        "mode": item["mode"],
        "execution_authority": "NONE",
        "approval_authority": "HUMAN_ONLY",
    }

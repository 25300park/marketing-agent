# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy
from datetime import datetime
import hashlib
import json

PHASE21_CANARY_POLICY_VERSION = "PHASE21_CANARY_POLICY/v1"


def _canonical_json(value) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _fingerprint(value) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _parse_iso(value: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("iso_timestamp_required")
    return datetime.fromisoformat(value)


def build_canary_policy(
    *,
    max_attempts: int,
    allowed_channels: list[str],
    allowed_scope_ids: list[str],
    start_at: str,
    end_at: str,
    rate_limit: int,
    budget_ceiling: float,
    auto_promote_to_live: bool,
    evidence_refs: list[str],
) -> dict:
    if int(max_attempts) <= 0:
        raise ValueError("max_attempts_must_be_positive")
    if int(rate_limit) <= 0:
        raise ValueError("rate_limit_must_be_positive")
    if float(budget_ceiling) <= 0:
        raise ValueError("budget_ceiling_must_be_positive")
    if bool(auto_promote_to_live):
        raise ValueError("auto_promote_to_live_forbidden")
    if not allowed_channels:
        raise ValueError("allowed_channels_required")
    if not allowed_scope_ids:
        raise ValueError("allowed_scope_ids_required")
    if not evidence_refs:
        raise ValueError("evidence_refs_required")

    start_dt = _parse_iso(start_at)
    end_dt = _parse_iso(end_at)
    if end_dt <= start_dt:
        raise ValueError("invalid_canary_window")

    payload = {
        "version": PHASE21_CANARY_POLICY_VERSION,
        "max_attempts": int(max_attempts),
        "allowed_channels": [str(x) for x in allowed_channels],
        "allowed_scope_ids": [str(x) for x in allowed_scope_ids],
        "start_at": str(start_at),
        "end_at": str(end_at),
        "rate_limit": int(rate_limit),
        "budget_ceiling": float(budget_ceiling),
        "auto_promote_to_live": False,
        "evidence_refs": [str(x) for x in evidence_refs],
    }
    payload["fingerprint"] = _fingerprint(payload)
    return deepcopy(payload)


def evaluate_canary_request(
    policy: dict,
    *,
    attempt_count: int,
    attempts_in_window: int,
    requested_cost: float,
    now_iso: str,
    requested_channel: str,
    requested_scope: str,
) -> dict:
    item = deepcopy(dict(policy or {}))
    actual_fingerprint = item.pop("fingerprint", None)
    if not actual_fingerprint or actual_fingerprint != _fingerprint(item):
        return {"allowed": False, "reason": "CANARY_POLICY_FINGERPRINT_MISMATCH"}

    if item.get("auto_promote_to_live") is not False:
        return {"allowed": False, "reason": "AUTO_PROMOTION_FORBIDDEN"}

    if int(item.get("max_attempts", 0)) <= 0:
        return {"allowed": False, "reason": "MAX_ATTEMPTS_REQUIRED"}

    if int(item.get("rate_limit", 0)) <= 0:
        return {"allowed": False, "reason": "RATE_LIMIT_REQUIRED"}

    if float(item.get("budget_ceiling", 0)) <= 0:
        return {"allowed": False, "reason": "BUDGET_CEILING_REQUIRED"}

    if not item.get("evidence_refs"):
        return {"allowed": False, "reason": "CANARY_EVIDENCE_MISSING"}

    try:
        start_dt = _parse_iso(item["start_at"])
        end_dt = _parse_iso(item["end_at"])
        now_dt = _parse_iso(now_iso)
    except Exception:
        return {"allowed": False, "reason": "INVALID_TIMESTAMP"}

    if end_dt <= start_dt:
        return {"allowed": False, "reason": "INVALID_CANARY_WINDOW"}

    if now_dt < start_dt:
        return {"allowed": False, "reason": "CANARY_WINDOW_NOT_STARTED"}

    if now_dt >= end_dt:
        return {"allowed": False, "reason": "CANARY_WINDOW_EXPIRED"}

    if requested_channel not in item.get("allowed_channels", []):
        return {"allowed": False, "reason": "CHANNEL_NOT_ALLOWED"}

    if requested_scope not in item.get("allowed_scope_ids", []):
        return {"allowed": False, "reason": "SCOPE_NOT_ALLOWED"}

    if int(attempt_count) >= int(item["max_attempts"]):
        return {"allowed": False, "reason": "MAX_ATTEMPTS_REACHED"}

    if int(attempts_in_window) >= int(item["rate_limit"]):
        return {"allowed": False, "reason": "RATE_LIMIT_REACHED"}

    if float(requested_cost) > float(item["budget_ceiling"]):
        return {"allowed": False, "reason": "BUDGET_CEILING_EXCEEDED"}

    return {
        "allowed": True,
        "reason": "CANARY_POLICY_VALID",
        "max_attempts": item["max_attempts"],
        "rate_limit": item["rate_limit"],
        "budget_ceiling": item["budget_ceiling"],
        "external_delivery": "NO_EXTERNAL_DELIVERY",
        "auto_promote_to_live": False,
    }

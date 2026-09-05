# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy
import hashlib
import json

PHASE21_BUDGET_RATE_VERSION = "PHASE21_BUDGET_RATE/v1"


def _canonical_json(value) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _fingerprint(value) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def build_budget_rate_policy(
    *,
    budget_ceiling: float,
    rate_ceiling: int,
    window_seconds: int,
    evidence_refs: list[str],
    policy_version: str,
) -> dict:
    if float(budget_ceiling) <= 0:
        raise ValueError("budget_ceiling_must_be_positive")
    if int(rate_ceiling) <= 0:
        raise ValueError("rate_ceiling_must_be_positive")
    if int(window_seconds) <= 0:
        raise ValueError("window_seconds_must_be_positive")
    if not evidence_refs:
        raise ValueError("evidence_refs_required")
    if not str(policy_version or "").strip():
        raise ValueError("policy_version_required")

    payload = {
        "version": PHASE21_BUDGET_RATE_VERSION,
        "budget_ceiling": float(budget_ceiling),
        "rate_ceiling": int(rate_ceiling),
        "window_seconds": int(window_seconds),
        "evidence_refs": [str(x) for x in evidence_refs],
        "policy_version": str(policy_version),
        "execution_authority": "NONE",
        "approval_authority": "HUMAN_ONLY",
        "self_raise_allowed": False,
    }
    payload["fingerprint"] = _fingerprint(payload)
    return deepcopy(payload)


def evaluate_budget_rate_policy(
    policy: dict,
    *,
    requested_cost: float,
    attempts_in_window: int,
) -> dict:
    item = deepcopy(dict(policy or {}))
    actual_fingerprint = item.pop("fingerprint", None)

    if not actual_fingerprint or actual_fingerprint != _fingerprint(item):
        return {
            "allowed": False,
            "reason": "BUDGET_RATE_FINGERPRINT_MISMATCH",
            "execution_authority": "NONE",
        }

    if float(item.get("budget_ceiling", 0)) <= 0:
        return {
            "allowed": False,
            "reason": "BUDGET_CEILING_REQUIRED",
            "execution_authority": "NONE",
        }

    if int(item.get("rate_ceiling", 0)) <= 0:
        return {
            "allowed": False,
            "reason": "RATE_CEILING_REQUIRED",
            "execution_authority": "NONE",
        }

    if int(item.get("window_seconds", 0)) <= 0:
        return {
            "allowed": False,
            "reason": "RATE_WINDOW_REQUIRED",
            "execution_authority": "NONE",
        }

    if not item.get("evidence_refs"):
        return {
            "allowed": False,
            "reason": "BUDGET_RATE_EVIDENCE_REQUIRED",
            "execution_authority": "NONE",
        }

    if item.get("self_raise_allowed") is not False:
        return {
            "allowed": False,
            "reason": "SELF_RAISE_FORBIDDEN",
            "execution_authority": "NONE",
        }

    if float(requested_cost) > float(item["budget_ceiling"]):
        return {
            "allowed": False,
            "reason": "BUDGET_CEILING_EXCEEDED",
            "execution_authority": "NONE",
        }

    if int(attempts_in_window) >= int(item["rate_ceiling"]):
        return {
            "allowed": False,
            "reason": "RATE_CEILING_REACHED",
            "execution_authority": "NONE",
        }

    return {
        "allowed": True,
        "reason": "BUDGET_RATE_POLICY_VALID",
        "budget_ceiling": item["budget_ceiling"],
        "rate_ceiling": item["rate_ceiling"],
        "window_seconds": item["window_seconds"],
        "execution_authority": "NONE",
        "approval_authority": "HUMAN_ONLY",
    }

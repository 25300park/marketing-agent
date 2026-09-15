# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import re

from src.foundations.phase21_live_mode_contracts import LIVE_MODES

PHASE21_PROVIDER_CAPABILITY_VERSION = "PHASE21_PROVIDER_CAPABILITY/v1"

_PROVIDER_HEALTH_STATES = (
    "HEALTHY",
    "DEGRADED",
    "BLOCKED",
    "UNKNOWN",
)

_OPAQUE_CREDENTIAL_REF = re.compile(r"^credref:[A-Za-z0-9._:-]{3,128}$")


def _canonical_json(value) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _fingerprint(value) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _validate_credential_ref(value: str) -> str:
    value = str(value or "")
    if not _OPAQUE_CREDENTIAL_REF.fullmatch(value):
        raise ValueError("opaque_credential_ref_required")
    return value


def build_provider_capability(
    *,
    provider: str,
    environment: str,
    supported_modes: list[str],
    credential_ref: str,
    health_state: str,
    evidence_refs: list[str],
) -> dict:
    modes = [str(x) for x in (supported_modes or [])]
    if any(mode not in LIVE_MODES for mode in modes):
        raise ValueError("unsupported_mode")
    if health_state not in _PROVIDER_HEALTH_STATES:
        raise ValueError("unknown_health_state")

    payload = {
        "version": PHASE21_PROVIDER_CAPABILITY_VERSION,
        "provider": str(provider or ""),
        "environment": str(environment or ""),
        "supported_modes": modes,
        "credential_ref": _validate_credential_ref(credential_ref),
        "health_state": str(health_state or ""),
        "evidence_refs": [str(x) for x in (evidence_refs or [])],
    }
    payload["fingerprint"] = _fingerprint(payload)
    return deepcopy(payload)


def evaluate_provider_capability(record: dict, requested_mode: str) -> dict:
    item = deepcopy(dict(record or {}))

    if requested_mode not in LIVE_MODES:
        return {
            "ready": False,
            "state": "UNKNOWN",
            "reason": "UNKNOWN_REQUESTED_MODE",
        }

    actual_fingerprint = item.pop("fingerprint", None)
    if not actual_fingerprint or actual_fingerprint != _fingerprint(item):
        return {
            "ready": False,
            "state": "BLOCKED",
            "reason": "PROVIDER_FINGERPRINT_MISMATCH",
        }

    required = (
        "provider",
        "environment",
        "credential_ref",
        "health_state",
    )
    if any(not item.get(key) for key in required):
        return {
            "ready": False,
            "state": "BLOCKED",
            "reason": "PROVIDER_CAPABILITY_INCOMPLETE",
        }

    if not item.get("evidence_refs"):
        return {
            "ready": False,
            "state": "BLOCKED",
            "reason": "PROVIDER_EVIDENCE_MISSING",
        }

    try:
        _validate_credential_ref(item["credential_ref"])
    except ValueError:
        return {
            "ready": False,
            "state": "BLOCKED",
            "reason": "INVALID_CREDENTIAL_REFERENCE",
        }

    health = item.get("health_state")
    if health == "UNKNOWN":
        return {
            "ready": False,
            "state": "UNKNOWN",
            "reason": "PROVIDER_HEALTH_UNKNOWN",
        }

    if health == "DEGRADED":
        return {
            "ready": False,
            "state": "DEGRADED",
            "reason": "PROVIDER_HEALTH_DEGRADED",
        }

    if health == "BLOCKED":
        return {
            "ready": False,
            "state": "BLOCKED",
            "reason": "PROVIDER_HEALTH_BLOCKED",
        }

    if requested_mode not in item.get("supported_modes", []):
        return {
            "ready": False,
            "state": "BLOCKED",
            "reason": "MODE_NOT_SUPPORTED",
        }

    return {
        "ready": True,
        "state": "READY",
        "reason": "PROVIDER_CAPABILITY_READY",
        "provider": item["provider"],
        "environment": item["environment"],
        "requested_mode": requested_mode,
        "credential_ref": item["credential_ref"],
        "evidence_refs": deepcopy(item["evidence_refs"]),
    }

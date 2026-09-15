# -*- coding: utf-8 -*-
from __future__ import annotations
from copy import deepcopy
from datetime import datetime
import hashlib
import json
from src.foundations.phase21_live_mode_contracts import LIVE_MODES

PHASE21_HUMAN_AUTHORIZATION_VERSION = "PHASE21_HUMAN_AUTHORIZATION/v1"
AUTHORIZATION_STATES = (
    "NOT_REQUESTED", "PENDING", "AUTHORIZED", "REJECTED",
    "EXPIRED", "REVOKED", "UNKNOWN",
)

def _canonical_json(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def _fingerprint(value) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()

def _parse_iso(value: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("iso_timestamp_required")
    return datetime.fromisoformat(value)

def build_human_authorization(*, authorization_id: str, authorized_by: str,
                              authorized_mode: str, authorized_channels: list[str],
                              authorized_providers: list[str], issued_at: str,
                              expires_at: str, evidence_refs: list[str],
                              authorization_scope: str = "DELIVERY") -> dict:
    payload = {
        "version": PHASE21_HUMAN_AUTHORIZATION_VERSION,
        "authorization_id": str(authorization_id or ""),
        "authorized_by": str(authorized_by or ""),
        "authorization_scope": str(authorization_scope or ""),
        "authorized_mode": str(authorized_mode or ""),
        "authorized_channels": [str(x) for x in (authorized_channels or [])],
        "authorized_providers": [str(x) for x in (authorized_providers or [])],
        "issued_at": str(issued_at or ""),
        "expires_at": str(expires_at or ""),
        "evidence_refs": [str(x) for x in (evidence_refs or [])],
        "revoked_at": None,
    }
    payload["fingerprint"] = _fingerprint(payload)
    return deepcopy(payload)

def validate_human_authorization(record: dict, now_iso: str) -> dict:
    item = deepcopy(dict(record or {}))
    required_scalar = (
        "authorization_id", "authorized_by", "authorization_scope",
        "authorized_mode", "issued_at", "expires_at", "fingerprint",
    )
    if any(not item.get(key) for key in required_scalar):
        return {"state": "UNKNOWN", "authorized": False,
                "reason": "REQUIRED_AUTHORIZATION_FIELD_MISSING"}
    if item.get("authorized_mode") not in LIVE_MODES:
        return {"state": "UNKNOWN", "authorized": False,
                "reason": "UNKNOWN_AUTHORIZED_MODE"}
    if not item.get("authorized_channels") or not item.get("authorized_providers"):
        return {"state": "UNKNOWN", "authorized": False,
                "reason": "AUTHORIZATION_SCOPE_MISSING"}
    if not item.get("evidence_refs"):
        return {"state": "UNKNOWN", "authorized": False,
                "reason": "AUTHORIZATION_EVIDENCE_MISSING"}

    revoked_at = item.get("revoked_at")
    if revoked_at:
        try:
            revoked_dt = _parse_iso(revoked_at)
            now_dt = _parse_iso(now_iso)
        except Exception:
            return {"state": "UNKNOWN", "authorized": False,
                    "reason": "INVALID_TIMESTAMP"}
        if revoked_dt <= now_dt:
            return {"state": "REVOKED", "authorized": False,
                    "reason": "AUTHORIZATION_REVOKED"}

    try:
        issued_dt = _parse_iso(item["issued_at"])
        expires_dt = _parse_iso(item["expires_at"])
        now_dt = _parse_iso(now_iso)
    except Exception:
        return {"state": "UNKNOWN", "authorized": False,
                "reason": "INVALID_TIMESTAMP"}

    if expires_dt <= issued_dt:
        return {"state": "UNKNOWN", "authorized": False,
                "reason": "INVALID_AUTHORIZATION_WINDOW"}
    if now_dt < issued_dt:
        return {"state": "PENDING", "authorized": False,
                "reason": "AUTHORIZATION_NOT_YET_EFFECTIVE"}
    if now_dt >= expires_dt:
        return {"state": "EXPIRED", "authorized": False,
                "reason": "AUTHORIZATION_EXPIRED"}

    fingerprint_payload = deepcopy(item)
    actual_fingerprint = fingerprint_payload.pop("fingerprint", "")
    expected_fingerprint = _fingerprint(fingerprint_payload)
    if actual_fingerprint != expected_fingerprint:
        return {"state": "UNKNOWN", "authorized": False,
                "reason": "AUTHORIZATION_FINGERPRINT_MISMATCH"}

    return {
        "state": "AUTHORIZED",
        "authorized": True,
        "reason": "AUTHORIZATION_VALID",
        "authorization_id": item["authorization_id"],
        "authorized_mode": item["authorized_mode"],
        "authorized_channels": deepcopy(item["authorized_channels"]),
        "authorized_providers": deepcopy(item["authorized_providers"]),
        "evidence_refs": deepcopy(item["evidence_refs"]),
    }

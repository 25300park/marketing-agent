# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy
from datetime import datetime
import hashlib
import json

from src.foundations.phase21_live_mode_contracts import LIVE_MODES

PHASE21_CHANNEL_ALLOWLIST_VERSION = "PHASE21_CHANNEL_ALLOWLIST/v1"
MODE_RANK = {"MOCK": 0, "CANARY": 1, "LIVE": 2}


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


def build_allowlist_entry(
    *,
    channel: str,
    provider: str,
    environment: str,
    mode_ceiling: str,
    content_classes: list[str],
    scope_ids: list[str],
    effective_at: str,
    expires_at: str,
    evidence_refs: list[str],
    version: str,
) -> dict:
    payload = {
        "contract_version": PHASE21_CHANNEL_ALLOWLIST_VERSION,
        "channel": str(channel or ""),
        "provider": str(provider or ""),
        "environment": str(environment or ""),
        "mode_ceiling": str(mode_ceiling or ""),
        "content_classes": [str(x) for x in (content_classes or [])],
        "scope_ids": [str(x) for x in (scope_ids or [])],
        "effective_at": str(effective_at or ""),
        "expires_at": str(expires_at or ""),
        "evidence_refs": [str(x) for x in (evidence_refs or [])],
        "version": str(version or ""),
    }
    payload["fingerprint"] = _fingerprint(payload)
    return deepcopy(payload)


def is_delivery_allowed(
    entry: dict | None,
    *,
    requested_mode: str,
    channel: str,
    provider: str,
    now_iso: str,
    content_class: str,
    scope_id: str,
) -> dict:
    if not entry:
        return {"allowed": False, "reason": "ALLOWLIST_REQUIRED"}

    item = deepcopy(dict(entry))
    actual_fingerprint = item.pop("fingerprint", None)
    if not actual_fingerprint or actual_fingerprint != _fingerprint(item):
        return {"allowed": False, "reason": "ALLOWLIST_FINGERPRINT_MISMATCH"}

    required = (
        "channel",
        "provider",
        "environment",
        "mode_ceiling",
        "effective_at",
        "expires_at",
        "version",
    )
    if any(not item.get(k) for k in required) or not item.get("evidence_refs"):
        return {"allowed": False, "reason": "ALLOWLIST_INCOMPLETE"}

    if requested_mode not in LIVE_MODES or item["mode_ceiling"] not in LIVE_MODES:
        return {"allowed": False, "reason": "UNKNOWN_MODE"}

    if item["channel"] != channel:
        return {"allowed": False, "reason": "CHANNEL_NOT_ALLOWED"}

    if item["provider"] != provider:
        return {"allowed": False, "reason": "PROVIDER_NOT_ALLOWED"}

    if content_class not in item.get("content_classes", []):
        return {"allowed": False, "reason": "CONTENT_CLASS_NOT_ALLOWED"}

    if scope_id not in item.get("scope_ids", []):
        return {"allowed": False, "reason": "SCOPE_NOT_ALLOWED"}

    try:
        effective_at = _parse_iso(item["effective_at"])
        expires_at = _parse_iso(item["expires_at"])
        now = _parse_iso(now_iso)
    except Exception:
        return {"allowed": False, "reason": "INVALID_TIMESTAMP"}

    if expires_at <= effective_at:
        return {"allowed": False, "reason": "INVALID_ALLOWLIST_WINDOW"}

    if now < effective_at:
        return {"allowed": False, "reason": "ALLOWLIST_NOT_EFFECTIVE"}

    if now >= expires_at:
        return {"allowed": False, "reason": "ALLOWLIST_EXPIRED"}

    if MODE_RANK[requested_mode] > MODE_RANK[item["mode_ceiling"]]:
        return {"allowed": False, "reason": "MODE_CEILING_EXCEEDED"}

    return {
        "allowed": True,
        "reason": "ALLOWLIST_VALID",
        "channel": item["channel"],
        "provider": item["provider"],
        "mode_ceiling": item["mode_ceiling"],
        "version": item["version"],
        "evidence_refs": deepcopy(item["evidence_refs"]),
    }

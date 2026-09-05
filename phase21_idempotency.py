# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy
import hashlib
import json

PHASE21_IDEMPOTENCY_VERSION = "PHASE21_IDEMPOTENCY/v1"


def _canonical_json(value) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _sha256(value) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def canonical_delivery_identity(request: dict) -> str:
    item = deepcopy(dict(request or {}))

    required = (
        "mode",
        "channel",
        "provider",
        "campaign_id",
        "scope_id",
        "authorization_id",
        "content_identity",
    )
    if any(not item.get(key) for key in required):
        raise ValueError("DELIVERY_IDENTITY_INCOMPLETE")

    canonical = {
        "mode": str(item["mode"]),
        "channel": str(item["channel"]),
        "provider": str(item["provider"]),
        "campaign_id": str(item["campaign_id"]),
        "scope_id": str(item["scope_id"]),
        "authorization_id": str(item["authorization_id"]),
        "content_identity": str(item["content_identity"]),
    }
    return _sha256(canonical)


class IdempotencyRegistry:
    def __init__(self):
        self._entries = {}

    def register_delivery_attempt(
        self,
        *,
        idempotency_key: str,
        request_fingerprint: str,
    ) -> dict:
        key = str(idempotency_key or "")
        fingerprint = str(request_fingerprint or "")

        if not key:
            raise ValueError("IDEMPOTENCY_KEY_REQUIRED")
        if len(fingerprint) != 64:
            raise ValueError("REQUEST_FINGERPRINT_REQUIRED")

        existing = self._entries.get(key)
        if existing is not None:
            if existing["request_fingerprint"] != fingerprint:
                return {
                    "accepted": False,
                    "status": "IDEMPOTENCY_CONFLICT",
                    "idempotency_key": key,
                    "logical_delivery_id": existing["logical_delivery_id"],
                }
            return {
                "accepted": True,
                "status": "IDEMPOTENT_REPLAY",
                "idempotency_key": key,
                "logical_delivery_id": existing["logical_delivery_id"],
                "request_fingerprint": existing["request_fingerprint"],
            }

        logical_delivery_id = "P21D-" + _sha256({
            "idempotency_key": key,
            "request_fingerprint": fingerprint,
        })[:24].upper()

        record = {
            "version": PHASE21_IDEMPOTENCY_VERSION,
            "idempotency_key": key,
            "request_fingerprint": fingerprint,
            "logical_delivery_id": logical_delivery_id,
        }
        self._entries[key] = deepcopy(record)

        return {
            "accepted": True,
            "status": "REGISTERED",
            **deepcopy(record),
        }

    def list_entries(self) -> list[dict]:
        return [
            deepcopy(self._entries[key])
            for key in sorted(self._entries)
        ]

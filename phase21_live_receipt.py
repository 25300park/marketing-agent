# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy
import hashlib
import json

PHASE21_LIVE_RECEIPT_VERSION = "PHASE21_LIVE_RECEIPT/v1"


def _canonical_json(value) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _fingerprint(value) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


class LiveReceiptStore:
    def __init__(self):
        self._records = {}
        self._idempotency_index = {}

    def _build_identity(self, payload: dict) -> str:
        identity = {
            "campaign_id": payload["campaign_id"],
            "scope_id": payload["scope_id"],
            "mode": payload["mode"],
            "channel": payload["channel"],
            "provider": payload["provider"],
            "authorization_id": payload["authorization_id"],
            "idempotency_key": payload["idempotency_key"],
        }
        return _fingerprint(identity)

    def create_live_receipt(
        self,
        *,
        campaign_id: str,
        scope_id: str,
        mode: str,
        channel: str,
        provider: str,
        authorization_id: str,
        idempotency_key: str,
        requested_at: str,
        completed_at: str,
        external_delivery: str,
        provider_reference,
        safety_policy_version: str,
        lineage_refs: list[str],
        evidence_refs: list[str],
    ) -> dict:
        payload = {
            "version": PHASE21_LIVE_RECEIPT_VERSION,
            "campaign_id": str(campaign_id),
            "scope_id": str(scope_id),
            "mode": str(mode),
            "channel": str(channel),
            "provider": str(provider),
            "authorization_id": str(authorization_id),
            "idempotency_key": str(idempotency_key),
            "requested_at": str(requested_at),
            "completed_at": str(completed_at),
            "external_delivery": str(external_delivery),
            "provider_reference": provider_reference,
            "safety_policy_version": str(safety_policy_version),
            "lineage_refs": [str(x) for x in (lineage_refs or [])],
            "evidence_refs": [str(x) for x in (evidence_refs or [])],
            "execution_authority": "NONE",
            "approval_authority": "HUMAN_ONLY",
        }

        required_scalars = (
            "campaign_id",
            "scope_id",
            "mode",
            "channel",
            "provider",
            "authorization_id",
            "idempotency_key",
            "requested_at",
            "completed_at",
            "external_delivery",
            "safety_policy_version",
        )
        if any(not payload[k] for k in required_scalars):
            raise ValueError("LIVE_RECEIPT_INCOMPLETE")
        if not payload["lineage_refs"] or not payload["evidence_refs"]:
            raise ValueError("LIVE_RECEIPT_EVIDENCE_REQUIRED")

        logical_identity = self._build_identity(payload)
        content_fingerprint = _fingerprint(payload)

        existing_receipt_id = self._idempotency_index.get(payload["idempotency_key"])
        if existing_receipt_id:
            existing = self._records[existing_receipt_id]
            if existing["logical_identity"] != logical_identity:
                raise ValueError("IDEMPOTENCY_CONFLICT")
            if existing["content_fingerprint"] != content_fingerprint:
                raise ValueError("IDEMPOTENCY_CONFLICT")
            return deepcopy(existing)

        receipt_id = "P21R-" + logical_identity[:24].upper()

        record = deepcopy(payload)
        record["receipt_id"] = receipt_id
        record["logical_identity"] = logical_identity
        record["content_fingerprint"] = content_fingerprint
        record["fingerprint"] = _fingerprint(record)

        self._records[receipt_id] = deepcopy(record)
        self._idempotency_index[payload["idempotency_key"]] = receipt_id
        return deepcopy(record)

    def get_live_receipt(self, receipt_id: str):
        value = self._records.get(str(receipt_id))
        return deepcopy(value) if value is not None else None

    def list_live_receipts(self) -> list[dict]:
        return [deepcopy(self._records[k]) for k in sorted(self._records)]

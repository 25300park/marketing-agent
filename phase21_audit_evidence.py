# -*- coding: utf-8 -*-
from __future__ import annotations

from copy import deepcopy
import hashlib
import json

PHASE21_AUDIT_EVIDENCE_VERSION = "PHASE21_AUDIT_EVIDENCE/v1"


def _canonical_json(value) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _fingerprint(value) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


class AuditEvidenceStore:
    def __init__(self):
        self._records = []
        self._by_event_id = {}

    def _normalize_event(self, event: dict) -> dict:
        event = deepcopy(dict(event or {}))
        required = ("event_id", "timestamp", "event_type")
        if any(not event.get(k) for k in required):
            raise ValueError("AUDIT_EVENT_INCOMPLETE")
        if not event.get("evidence_refs"):
            raise ValueError("AUDIT_EVIDENCE_REQUIRED")
        if "payload" not in event:
            raise ValueError("AUDIT_PAYLOAD_REQUIRED")
        return {
            "version": PHASE21_AUDIT_EVIDENCE_VERSION,
            "event_id": str(event["event_id"]),
            "timestamp": str(event["timestamp"]),
            "event_type": str(event["event_type"]),
            "payload": deepcopy(event["payload"]),
            "evidence_refs": [str(x) for x in event["evidence_refs"]],
        }

    def append_audit_evidence(self, event: dict) -> dict:
        normalized = self._normalize_event(event)
        existing = self._by_event_id.get(normalized["event_id"])

        if existing is not None:
            comparison = deepcopy(existing)
            comparison.pop("previous_fingerprint", None)
            comparison.pop("fingerprint", None)
            if comparison != normalized:
                raise ValueError("AUDIT_EVENT_CONFLICT")
            return deepcopy(existing)

        previous_fingerprint = (
            self._records[-1]["fingerprint"]
            if self._records
            else None
        )

        record = deepcopy(normalized)
        record["previous_fingerprint"] = previous_fingerprint
        record["fingerprint"] = _fingerprint(record)

        self._records.append(deepcopy(record))
        self._by_event_id[record["event_id"]] = deepcopy(record)
        return deepcopy(record)

    def list_audit_evidence(self) -> list[dict]:
        return deepcopy(self._records)

    def _debug_copy_records(self) -> list[dict]:
        return deepcopy(self._records)

    def verify_audit_chain(self, records_override=None) -> dict:
        records = deepcopy(
            self._records if records_override is None else records_override
        )

        previous = None
        for index, record in enumerate(records):
            actual_fingerprint = record.get("fingerprint")
            body = deepcopy(record)
            body.pop("fingerprint", None)

            if body.get("previous_fingerprint") != previous:
                return {
                    "valid": False,
                    "reason": "AUDIT_CHAIN_LINK_MISMATCH",
                    "failed_index": index,
                }

            expected = _fingerprint(body)
            if actual_fingerprint != expected:
                return {
                    "valid": False,
                    "reason": "AUDIT_FINGERPRINT_MISMATCH",
                    "failed_index": index,
                }

            previous = actual_fingerprint

        return {
            "valid": True,
            "reason": "AUDIT_CHAIN_VALID",
            "event_count": len(records),
        }

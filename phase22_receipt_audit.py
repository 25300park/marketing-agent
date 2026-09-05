import copy
import hashlib
import json


_SENSITIVE_KEYS = {
    "authorization",
    "token",
    "secret",
    "password",
    "cookie",
    "set-cookie",
}


def _redact(value):
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            key_text = str(key)
            if key_text.lower() in _SENSITIVE_KEYS:
                result[key] = "[REDACTED]"
            else:
                result[key] = _redact(item)
        return result
    if isinstance(value, list):
        return [_redact(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_redact(item) for item in value)
    return value


def _fingerprint(payload):
    canonical = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_delivery_receipt(delivery: dict, result: dict, recorded_at: str) -> dict:
    delivery = dict(delivery or {})
    result = dict(result or {})

    receipt = {
        "delivery_intent_id": delivery.get("delivery_intent_id"),
        "campaign_id": delivery.get("campaign_id"),
        "content_id": delivery.get("content_id"),
        "provider": result.get("provider", delivery.get("provider")),
        "channel": result.get("channel", delivery.get("channel")),
        "asset_id": delivery.get("asset_id"),
        "authorization_id": delivery.get("authorization_id"),
        "credential_ref": delivery.get("credential_ref"),
        "idempotency_key": delivery.get("idempotency_key"),
        "content_fingerprint": delivery.get("content_fingerprint"),
        "policy_fingerprint": delivery.get("policy_fingerprint"),
        "status": result.get("status"),
        "provider_reference": result.get("provider_reference"),
        "provider_url": result.get("provider_url"),
        "external_delivery": result.get("external_delivery"),
        "execution_authority": "NONE",
        "recorded_at": recorded_at,
        "result_evidence": _redact(result),
    }

    receipt["fingerprint"] = _fingerprint(receipt)
    return receipt


def verify_receipt_integrity(receipt: dict) -> dict:
    receipt = dict(receipt or {})
    supplied = receipt.get("fingerprint")
    if not supplied:
        return {
            "valid": False,
            "reason": "RECEIPT_FINGERPRINT_MISSING",
        }

    body = dict(receipt)
    body.pop("fingerprint", None)
    expected = _fingerprint(body)

    if supplied != expected:
        return {
            "valid": False,
            "reason": "RECEIPT_FINGERPRINT_MISMATCH",
        }

    return {
        "valid": True,
        "reason": "RECEIPT_INTEGRITY_VALID",
    }


class ImmutableReceiptStore:
    def __init__(self):
        self._receipts = {}

    @property
    def count(self):
        return len(self._receipts)

    def append(self, receipt: dict) -> dict:
        candidate = copy.deepcopy(dict(receipt or {}))
        receipt_id = candidate.get("delivery_intent_id")
        if not receipt_id:
            return {
                "appended": False,
                "reason": "RECEIPT_ID_REQUIRED",
            }

        existing = self._receipts.get(receipt_id)
        if existing is None:
            integrity = verify_receipt_integrity(candidate)
            if not integrity.get("valid"):
                return {
                    "appended": False,
                    "reason": integrity.get("reason"),
                }
            self._receipts[receipt_id] = candidate
            return {
                "appended": True,
                "reason": "RECEIPT_APPENDED",
                "receipt": copy.deepcopy(candidate),
            }

        if existing == candidate:
            return {
                "appended": False,
                "reason": "RECEIPT_ALREADY_EXISTS",
                "receipt": copy.deepcopy(existing),
            }

        return {
            "appended": False,
            "reason": "IMMUTABLE_RECEIPT_CONFLICT",
            "receipt": copy.deepcopy(existing),
        }


class AppendOnlyAuditLog:
    def __init__(self):
        self._events = []

    @property
    def count(self):
        return len(self._events)

    def append(self, event_type: str, subject_id: str, payload: dict, recorded_at: str) -> dict:
        previous_hash = self._events[-1]["event_hash"] if self._events else None
        event = {
            "sequence": len(self._events) + 1,
            "event_type": str(event_type),
            "subject_id": str(subject_id),
            "payload": _redact(copy.deepcopy(payload or {})),
            "recorded_at": recorded_at,
            "previous_hash": previous_hash,
            "execution_authority": "NONE",
        }
        event["event_hash"] = _fingerprint(event)
        self._events.append(event)
        return {
            "appended": True,
            "reason": "AUDIT_EVENT_APPENDED",
            "event": copy.deepcopy(event),
        }

    def list_events(self):
        return copy.deepcopy(self._events)

    def verify_chain(self) -> dict:
        previous_hash = None

        for index, event in enumerate(self._events):
            current = copy.deepcopy(event)
            supplied_hash = current.pop("event_hash", None)

            if current.get("previous_hash") != previous_hash:
                return {
                    "valid": False,
                    "reason": "AUDIT_CHAIN_TAMPER_DETECTED",
                    "index": index,
                }

            expected_hash = _fingerprint(current)
            if supplied_hash != expected_hash:
                return {
                    "valid": False,
                    "reason": "AUDIT_CHAIN_TAMPER_DETECTED",
                    "index": index,
                }

            previous_hash = supplied_hash

        return {
            "valid": True,
            "reason": "AUDIT_CHAIN_VALID",
        }

# -*- coding: utf-8 -*-
"""Phase 8-3 canonical normalization and SHA-256 fingerprints."""

import hashlib
import json
import math


def _normalize(value):
    if isinstance(value, dict):
        return {
            str(key): _normalize(value[key])
            for key in sorted(value.keys(), key=lambda x: str(x))
        }
    if isinstance(value, list):
        return [_normalize(item) for item in value]
    if isinstance(value, tuple):
        return [_normalize(item) for item in value]
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            raise ValueError("non_finite_number_forbidden")
        return value
    if value is None or isinstance(value, (str, int, bool)):
        return value
    raise ValueError(f"unsupported_determinism_type:{type(value).__name__}")


def canonicalize_decision_payload(payload):
    normalized = _normalize(dict(payload or {}))
    return json.dumps(
        normalized,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def decision_fingerprint(payload):
    canonical = canonicalize_decision_payload(payload)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

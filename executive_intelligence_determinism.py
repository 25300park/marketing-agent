# -*- coding: utf-8 -*-
from __future__ import annotations

import hashlib
import json
from copy import deepcopy


DETERMINISM_VERSION = "EXECUTIVE_INTELLIGENCE_DETERMINISM/v1"


def _normalize(value):
    if isinstance(value, dict):
        return {
            str(key): _normalize(child)
            for key, child in sorted(
                value.items(),
                key=lambda item: str(item[0]),
            )
        }

    if isinstance(value, list):
        return [
            _normalize(item)
            for item in value
        ]

    if isinstance(value, tuple):
        return [
            _normalize(item)
            for item in value
        ]

    if isinstance(value, str):
        return value.strip()

    return value


def canonicalize(payload):
    normalized = _normalize(
        deepcopy(payload)
    )

    return json.dumps(
        normalized,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def build_intelligence_fingerprint(payload):
    canonical = canonicalize(payload)

    return hashlib.sha256(
        canonical.encode("utf-8")
    ).hexdigest()


def verify_determinism(payload_a, payload_b):
    fingerprint_a = build_intelligence_fingerprint(
        payload_a
    )

    fingerprint_b = build_intelligence_fingerprint(
        payload_b
    )

    return {
        "deterministic": fingerprint_a == fingerprint_b,
        "fingerprint_a": fingerprint_a,
        "fingerprint_b": fingerprint_b,
    }

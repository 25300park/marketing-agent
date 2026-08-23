# -*- coding: utf-8 -*-
from __future__ import annotations

import hashlib
import json
from copy import deepcopy


DETERMINISM_VERSION = "EXECUTIVE_KPI_DETERMINISM/v1"


def _normalize(value, parent_key=None):
    if isinstance(value, dict):
        return {
            str(key): _normalize(
                child,
                parent_key=str(key),
            )
            for key, child in sorted(
                value.items(),
                key=lambda item: str(item[0]),
            )
        }

    if isinstance(value, list):
        normalized = [
            _normalize(
                item,
                parent_key=parent_key,
            )
            for item in value
        ]

        if parent_key == "source_refs":
            return sorted(
                {
                    str(item).strip()
                    for item in normalized
                    if str(item or "").strip()
                }
            )

        return normalized

    if isinstance(value, tuple):
        normalized = [
            _normalize(
                item,
                parent_key=parent_key,
            )
            for item in value
        ]

        if parent_key == "source_refs":
            return sorted(
                {
                    str(item).strip()
                    for item in normalized
                    if str(item or "").strip()
                }
            )

        return normalized

    if isinstance(value, str):
        return value.strip()

    return value


def canonicalize_kpi_result(payload):
    normalized = _normalize(
        deepcopy(payload)
    )

    return json.dumps(
        normalized,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def build_kpi_fingerprint(payload):
    canonical = canonicalize_kpi_result(
        payload
    )

    return hashlib.sha256(
        canonical.encode("utf-8")
    ).hexdigest()


def verify_kpi_determinism(
    payload_a,
    payload_b,
):
    fingerprint_a = build_kpi_fingerprint(
        payload_a
    )

    fingerprint_b = build_kpi_fingerprint(
        payload_b
    )

    return {
        "deterministic": (
            fingerprint_a == fingerprint_b
        ),
        "fingerprint_a": fingerprint_a,
        "fingerprint_b": fingerprint_b,
    }

# -*- coding: utf-8 -*-
from __future__ import annotations

import hashlib
import json
from copy import deepcopy


LINEAGE_FIELDS = (
    "lineage_id",
    "source_phase",
    "source_domain",
    "source_record_id",
    "source_evidence_id",
    "source_fingerprint",
    "source_status",
    "observed_at",
    "captured_at",
    "lineage_status",
)

LINEAGE_STATUSES = (
    "VALID",
    "MISSING",
    "BROKEN",
    "MISMATCH",
    "UNKNOWN",
)


def _canonical_json(value):
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def build_source_fingerprint(
    *,
    source_phase,
    source_domain,
    source_record_id,
    source_evidence_id,
    source_payload,
):
    payload = {
        "source_phase": str(source_phase or "").strip(),
        "source_domain": str(source_domain or "").strip(),
        "source_record_id": str(source_record_id or "").strip(),
        "source_evidence_id": str(source_evidence_id or "").strip(),
        "source_payload": deepcopy(source_payload),
    }

    canonical = _canonical_json(payload)

    return hashlib.sha256(
        canonical.encode("utf-8")
    ).hexdigest()


def build_lineage(
    *,
    source_phase,
    source_domain,
    source_record_id,
    source_evidence_id,
    source_payload,
    source_status,
    observed_at,
    captured_at,
):
    phase = str(source_phase or "").strip()
    domain = str(source_domain or "").strip()
    record_id = str(source_record_id or "").strip()
    evidence_id = str(source_evidence_id or "").strip()

    fingerprint = build_source_fingerprint(
        source_phase=phase,
        source_domain=domain,
        source_record_id=record_id,
        source_evidence_id=evidence_id,
        source_payload=source_payload,
    )

    lineage_seed = {
        "source_phase": phase,
        "source_domain": domain,
        "source_record_id": record_id,
        "source_evidence_id": evidence_id,
        "source_fingerprint": fingerprint,
    }

    lineage_id = hashlib.sha256(
        _canonical_json(lineage_seed).encode("utf-8")
    ).hexdigest()

    return {
        "lineage_id": lineage_id,
        "source_phase": phase,
        "source_domain": domain,
        "source_record_id": record_id,
        "source_evidence_id": evidence_id,
        "source_fingerprint": fingerprint,
        "source_status": str(source_status or "").strip(),
        "observed_at": str(observed_at or "").strip(),
        "captured_at": str(captured_at or "").strip(),
        "lineage_status": "UNKNOWN",
    }


def validate_lineage(
    lineage,
    *,
    source_payload,
    source_exists,
):
    result = deepcopy(lineage)

    source_phase = str(
        result.get("source_phase") or ""
    ).strip()

    source_record_id = str(
        result.get("source_record_id") or ""
    ).strip()

    source_fingerprint = str(
        result.get("source_fingerprint") or ""
    ).strip()

    if not source_phase or not source_record_id:
        result["lineage_status"] = "MISSING"
        return result

    if not source_exists:
        result["lineage_status"] = "BROKEN"
        return result

    if not source_fingerprint or source_payload is None:
        result["lineage_status"] = "UNKNOWN"
        return result

    expected_fingerprint = build_source_fingerprint(
        source_phase=result.get("source_phase"),
        source_domain=result.get("source_domain"),
        source_record_id=result.get("source_record_id"),
        source_evidence_id=result.get("source_evidence_id"),
        source_payload=source_payload,
    )

    if expected_fingerprint != source_fingerprint:
        result["lineage_status"] = "MISMATCH"
        return result

    result["lineage_status"] = "VALID"
    return result
